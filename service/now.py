"""СЛУЖБА «СЕЙЧАС». 1, 5 и 15 минут без остановки: каждую минуту весь рынок Gate, каждую секунду — первый шаг бури. Пишет ДО исхода и сверяет сама.
Голоса: «буря» — качнёт ли монету (метеоролог), «сторона» — общая картина, «первый шаг» — куда дальше после рывка (трейдер). Рядом счёт приборов: стакан, покупки, роботы, OKX, Hyperliquid, новости.
Открытые данные, без ключей и сделок. Правила: PREREG_NOW.md. Прежняя служба (claude/forecast-live) идёт отдельно и не меняется."""
import asyncio, collections, glob, json, math, os, pickle, random, re, signal, subprocess, sys, threading, time, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import serve as V, front as Q, leaf as Lf, wind as Wi
G, HZ, S, js, f, lg, sg, NOTE = V.G, (1, 5, 15), V.S, V.js, V.f, V.lg, V.sg, V.NOTE; BR, ST = "claude/now-live", "claude/now-state"; SEC = int(os.environ.get("SEC", "19800")); PART = V.PART; STATE = "state/now.pkl"; START, END = 1798675200, 1800489600; CAP, KEEPS = 4 * 3600, 3 * 3600
HERE = os.path.dirname(os.path.abspath(__file__)); STORM = json.load(open(os.path.join(HERE, "storm.json"))) if os.path.exists(os.path.join(HERE, "storm.json")) else None; QQ = np.linspace(0, 1, 201)
NAME = {1: "минуту", 5: "5 минут", 15: "15 минут"}; EX = ThreadPoolExecutor(16); LOCK = threading.RLock(); BIG = (1, 1.5, 2, 3, 4); BAR0, BAR1 = .025, .04
n1 = lambda a, d=1: f"{a:.{d}f}".replace(".", ",").replace("-", "−")
def times(a): return f"в {n1(a) if a < 9.5 else f'{a:.0f}'} раза" if a < 9.5 or 2 <= round(a) % 10 <= 4 and not 12 <= round(a) % 100 <= 14 else f"в {a:.0f} раз"

# ───────────── простые слова вместо приборов ─────────────
def plain(g, N, x, h):
    v = lambda n: float(x[N.index(n)]); w = 15 if h <= 15 else 60; r, r15 = math.exp(v("А 60/сутки")), math.exp(v("А 15/сутки"))
    if g == "А": k = max(r, r15); return (f"последние {'15 минут' if r15 > r else 'полчаса-час'} монету качает {times(k)} сильнее обычного" if k >= 1.3 else "монета притихла, качает слабее обычного" if k < .8 else "монету качает как обычно")
    if g == "Б": m = v(f"Б ход {w}"); return f"за {w} минут монета почти не двигалась" if abs(m) < .2 else f"за {w} минут монета {'выросла' if m > 0 else 'упала'} {'сильно' if abs(m) > 1.5 else 'заметно' if abs(m) > .7 else 'чуть-чуть'} ({n1(abs(m))} обычного хода)"
    if g == "В": k = math.exp(v("В оборот 60")); return f"торгуют {times(k)} больше обычного" if k >= 1.3 else "торгуют меньше обычного" if k < .8 else "торгуют как обычно"
    if g == "Д": k = 100 * (math.exp(v("Д позиции 1440")) - 1); return "данных о позициях нет" if not math.isfinite(k) else f"за сутки открытых позиций стало {'больше' if k > 0 else 'меньше'} на {n1(abs(k), 0)}%"
    if g == "Е": k = v("Е ставка") / 10; return "ставка фандинга спокойная" if abs(k) < .02 else f"{'лонги' if k > 0 else 'шорты'} платят {n1(abs(k), 2)}% за удержание: их слишком много"
    if g == "Ж": return f"весь рынок: за час растут {100 * v('Ж доля растущих 60'):.0f}% монет"
    if g == "З": k = v("З не дошло 15"); return "похожие монеты ушли " + ("вверх, эта отстала" if k > .5 else "вниз, эта ещё нет" if k < -.5 else "так же")
    return "час дня, когда рынок обычно оживает или затихает"
V.say = plain

# ───────────── секунды ─────────────
class Secs:
    """Последние часы по секундам: середина цены, рыночные покупки и продажи в $, число сделок, самая крупная, верх и низ сделок."""
    def __init__(z, coins, mult): z.N = coins; z.ix = {c: i for i, c in enumerate(coins)}; z.mult = mult; z.t0 = int(time.time()) // 60 * 60 - KEEPS; z.A = {k: np.full((len(coins), CAP), np.nan if k in "p" else 0., np.float64 if k == "p" else np.float32) for k in ("p", "b", "s", "n", "x")}; z.hi = np.full((len(coins), CAP), -np.inf); z.lo = np.full((len(coins), CAP), np.inf); z.cur = np.full(len(coins), np.nan); z.hs = np.zeros(len(coins)); z.last = z.now(); z.tape = [collections.deque(maxlen=4000) for _ in coins]; z.begin = time.time(); z.got = 0; z.seen = 0.
    def now(z): return int(time.time()) - z.t0
    def roll(z):
        if z.now() + 120 < CAP: return
        k = 3600
        for a in list(z.A.values()): a[:, :-k] = a[:, k:].copy(); a[:, -k:] = np.nan if a is z.A["p"] else 0
        z.hi[:, :-k] = z.hi[:, k:].copy(); z.hi[:, -k:] = -np.inf; z.lo[:, :-k] = z.lo[:, k:].copy(); z.lo[:, -k:] = np.inf; z.t0 += k; z.last -= k
    def trade(z, c, t, p, size):
        i = z.ix.get(c)
        if i is None or p <= 0 or not size: return
        j = int(t) - z.t0
        if not 0 <= j < CAP or z.now() - j > 30: return
        v = abs(size) * z.mult[c] * p; A = z.A; A["b" if size > 0 else "s"][i, j] += v; A["n"][i, j] += 1; A["x"][i, j] = max(A["x"][i, j], v); z.hi[i, j] = max(z.hi[i, j], p); z.lo[i, j] = min(z.lo[i, j], p); z.cur[i] = math.log(p) - (z.hs[i] if size > 0 else -z.hs[i]); z.tape[i].append((t, size, v)); z.got += 1; z.seen = time.time()
    def mid(z, T):
        for c, a in T.items():
            i = z.ix.get(c)
            if i is not None: z.cur[i] = math.log(a[0]); z.hs[i] = a[1] / 2
    def tick(z):
        """закрывает секунды: в каждой стоит последняя известная середина"""
        j = z.now()
        if j - 1 > z.last: z.A["p"][:, z.last + 1:j] = z.cur[:, None]; z.last = j - 1
        return z.last
async def feed(D, W, stop):
    import websockets
    while time.time() < stop:
        try:
            async with websockets.connect("wss://fx-ws.gateio.ws/v4/ws/usdt", ping_interval=15, max_size=None, open_timeout=20) as w:
                for k in range(0, len(D.N + W.N), 40): await w.send(json.dumps({"time": int(time.time()), "channel": "futures.trades", "event": "subscribe", "payload": [c + "_USDT" for c in (D.N + W.N)[k:k + 40] if c != "EUR"]}))
                while time.time() < stop:
                    m = json.loads(await asyncio.wait_for(w.recv(), 40))
                    if m.get("channel") == "futures.trades" and m.get("event") == "update":
                        with LOCK:
                            for x in m["result"]: (W if x["contract"][:-5] in W.ix else D).trade(x["contract"][:-5], f(x.get("create_time_ms") or x["create_time"] * 1000) / 1e3, f(x["price"]), f(x["size"]))
        except Exception as e: NOTE["лента сделок оборвалась"] += 1; print("лента:", repr(e)[:120], flush=True); await asyncio.sleep(3)

# ───────────── приборы, которые смотрят на сторону ─────────────
class Eyes:
    """Каждый прибор раз в 5 минут говорит «вверх» или «вниз» по тем монетам, где он громкий. Сверка — середина цены через 1, 5, 15 минут."""
    NAMES = ("стакан", "покупки 1 мин", "покупки 5 мин", "роботы", "OKX ушла", "Hyperliquid: задания", "новости")
    def __init__(z): z.wait = []; z.sum = {}; z.tasks = {}; z.seen = set(); z.names = []; z.news = collections.deque(maxlen=400); z.nt = 0; z.loud = {}
    def book(z, c):
        r = js(f"{G}/order_book", 1, contract=f"{c}_USDT", limit=50)
        if not r or not r.get("bids") or not r.get("asks"): return None
        b, a = [(f(x["p"]), f(x["s"])) for x in r["bids"]], [(f(x["p"]), f(x["s"])) for x in r["asks"]]; m = (b[0][0] + a[0][0]) / 2; w = max(4 * (a[0][0] / b[0][0] - 1), .003); B, A = sum(p * s for p, s in b if p >= m * (1 - w)), sum(p * s for p, s in a if p <= m * (1 + w)); return math.log((B + 1) / (A + 1))
    def hyper(z, T):
        now = time.time()
        if not z.names:
            try: z.names = [x["name"] for x in S.post("https://api.hyperliquid.xyz/info", json={"type": "meta"}, timeout=10).json()["universe"]]
            except Exception: return
        for x in js("https://api.hypurrscan.io/twap/*", 1) or []:
            h = x.get("hash"); w = (x.get("action") or {}).get("twap") or {}; a = w.get("a")
            if not h or h in z.seen or a is None or a >= len(z.names): continue
            z.seen.add(h); c = z.names[a]; k = 1000 if c[0] == "k" and c[1:].isupper() else 1; c = c[1:] if k == 1000 else c; m = max(int(w.get("m") or 0), 1)
            if x.get("error") or x.get("ended") or c not in T or x["time"] / 1e3 + m * 60 < now: continue
            z.tasks[h] = (c, (1 if w["b"] else -1) * f(w["s"]) * T[c][0] * k / m, x["time"] / 1e3 + m * 60)
        z.tasks = {h: v for h, v in z.tasks.items() if v[2] > now}
    def read(z, coins):
        """заголовки: монета названа своим тикером. Сторону новости сам не сочиняю: беру ту, куда цена пошла после неё"""
        U = ("https://cointelegraph.com/rss", "https://www.coindesk.com/arc/outboundfeeds/rss/", "https://decrypt.co/feed", "https://www.theblock.co/rss.xml"); C = [c for c in coins if len(c) >= 3 and c not in ("ONE", "GAS", "NOT", "WIN", "GAME", "MOVE", "OPEN", "CAT", "ME", "HOT", "FLOW", "MASK", "SAFE", "ID", "SUN", "PUMP", "TRUMP", "TRUST", "TRUTH", "LAYER", "BAN", "UB", "O")]
        for u in U:
            try:
                for i in ET.fromstring(S.get(u, timeout=12).content).iter("item"):
                    t = i.findtext("title") or ""
                    if any(t == x[1] for x in z.news): continue
                    z.news.append((time.time() if z.nt else 0, t, [c for c in C if re.search(rf"(?<![A-Za-z]){re.escape(c)}(?![A-Za-z])", t)]))
            except Exception: NOTE["новости не ответили"] += 1
        z.nt = time.time()
    def say(z, D, T, gap, books, j):
        A = D.A; o = {}; N = len(D.N); v24 = np.array([T.get(c, (0,) * 5)[4] for c in D.N]) / 1440 + 1; full = time.time() - D.begin
        with np.errstate(all="ignore"):
            o["стакан"] = np.array([0 if books.get(c) is None or abs(books[c]) < .8 else np.sign(books[c]) for c in D.N])
            for w, k in ((60, "покупки 1 мин"), (300, "покупки 5 мин")):
                b, s = A["b"][:, j - w + 1:j + 1].sum(1), A["s"][:, j - w + 1:j + 1].sum(1); q = (b - s) / (b + s + 1e-9); o[k] = np.where((np.abs(q) >= .6) & (b + s >= v24 * w / 60) & (full >= w), np.sign(q), 0)
        rb = np.zeros(N)
        for i, d in enumerate(D.tape):
            if full < 600 or not d: continue
            C = collections.defaultdict(list); [C[x[1]].append(x[0]) for x in d if x[0] >= time.time() - 600]; q = 0
            for sz, tt in C.items():
                if len(tt) >= 8 and -sz not in C: e = np.diff(tt); q += np.sign(sz) * len(tt) if e.mean() > 3 and e.std() < .5 * e.mean() else 0
            rb[i] = np.sign(q)
        o["роботы"] = rb; g = np.nan_to_num(gap); o["OKX ушла"] = np.where(np.abs(g) >= .002, np.sign(g), 0); net = collections.Counter()
        for c, u, _ in z.tasks.values(): net[c] += u
        o["Hyperliquid: задания"] = np.array([np.sign(net[c]) if abs(net[c]) >= .1 * v24[i] else 0 for i, c in enumerate(D.N)]); nw = np.zeros(N)
        for t, _, cc in z.news:
            for c in cc:
                i = D.ix.get(c); a = int(t) - D.t0
                if i is not None and 60 <= time.time() - t < 1800 and 0 <= a < j: r = D.A["p"][i, j] - D.A["p"][i, a]; nw[i] = np.sign(r) if abs(r) > .002 else 0
        o["новости"] = nw; z.loud = {k: v for k, v in o.items()}; t = D.t0 + j
        for h in HZ: z.wait.append((t, h, {k: v.astype(np.int8) for k, v in o.items()}, D.A["p"][:, j].astype(np.float32), list(D.N)))
    def settle(z, D):
        keep = []; j = D.last
        for t, h, o, p, N in z.wait:
            e = t + h * 60 - D.t0
            if e > j: keep.append((t, h, o, p, N)); continue
            if e < 0 or N != D.N: continue
            r = D.A["p"][:, e] - p; ok = np.isfinite(r); mk = np.nanmedian(r)
            for k, s in o.items():
                w = ok & (s != 0) & (r != 0)
                if not w.any(): continue
                C = z.sum.setdefault(f"{k}|{h}", {}); a = C.setdefault(int(t // 900), [0, 0, 0., 0.]); a[0] += int(w.sum()); a[1] += int((np.sign(r[w]) == s[w]).sum()); a[2] += float((s[w] * r[w]).sum()); a[3] += float((s[w] * (r[w] - mk)).sum())
        z.wait = keep
    def table(z):
        o = []
        for k in z.NAMES:
            for h in HZ:
                C = z.sum.get(f"{k}|{h}")
                if not C: continue
                a = np.array(list(C.values()), float); n = a[:, 0].sum(); d = a[:, 1] - a[:, 0] / 2; q = a[:, 3] - a[:, 0] * a[:, 3].sum() / n; o.append({"прибор": k, "мин": h, "n": int(n), "движений": len(a), "верно": round(a[:, 1].sum() / n, 4), "ход": round(a[:, 2].sum() / n, 6), "против рынка": round(a[:, 3].sum() / n, 6), "t": round(float(d.sum() / math.sqrt((d ** 2).sum() + 1e-9)), 1) if len(a) >= 20 else None})
        return o

# ───────────── счёт ─────────────
RULE = dict(дней=5, движений=60, вверх=15, вниз=15, разница=.05, t=2.5); PROVED = {"буря": "история: 29 дней декабря 2026 и два месяца 2024", "затишье": "история: 29 дней декабря 2026 и два месяца 2024"}
class Score:
    """Движение — все прогнозы голоса, начатые в одной четверти часа: их качнул один рынок. Погрешность считаю по движениям."""
    def __init__(z): z.C = {}; z.B = {}
    def key(z, g): return f"{g['г']}|{g['h']}|{'слабый' if g['слабый'] else 'ясный'}"
    def add(z, g):
        a = z.C.setdefault(z.key(g), {}).setdefault(g["t"] // 900, [0, 0, 0., 0., 0]); a[0] += 1; a[1] += g["верно"]; a[2] += g["p"]; a[3] += g["обычно"]; a[4] = g.get("btc", 0) or a[4]; b = z.B.setdefault(f"{g['г']}|{g['h']}|{int(g['p'] * 10)}", [0, 0]); b[0] += 1; b[1] += g["верно"]
    def such(z, g): return z.B.get(f"{g['г']}|{g['h']}|{int(g['p'] * 10)}", [0, 0])
    def row(z, k):
        C = z.C.get(k) or {}; v, h, c = k.split("|"); o = {"голос": v, "мин": int(h), "вид": c, "n": 0}
        if C:
            a = np.array(list(C.values()), float); n = a[:, 0].sum(); d, u = a[:, 1] - a[:, 2], a[:, 1] - a[:, 3]; se = math.sqrt((d ** 2).sum() + 1e-9) / n; o.update(n=int(n), движений=len(a), дней=len({t // 96 for t in C}), обещала=round(a[:, 2].sum() / n, 4), сбылось=round(a[:, 1].sum() / n, 4), обычно=round(a[:, 3].sum() / n, 4), погрешность=round(se, 4), t=round(float(u.sum() / math.sqrt((u ** 2).sum() + 1e-9)), 1), вверх=int((a[:, 4] > 0).sum()), вниз=int((a[:, 4] < 0).sum()))
        o.update(dict(zip(("тг", "статус", "почему"), z.gate(o)))); return o
    def gate(z, o):
        """Кого пускать в Telegram. Записано 31.12.2026 до первого прогноза."""
        n, m = o["n"], o.get("движений", 0); miss = o.get("сбылось", 0) - o.get("обещала", 0)
        if o["вид"] == "слабый": return False, "слабый", "слабый прогноз: только страница"
        if o["голос"] in PROVED:
            if m >= 20 and (miss < -.10 or miss < -2 * o["погрешность"]): return False, "гипотеза", f"вживую сбывается реже обещанного на {n1(-100 * miss, 0)} п.п.: замолчал"
            return True, "проверено", PROVED[o["голос"]]
        r = RULE; ok = n and o["дней"] >= r["дней"] and m >= r["движений"] and o["вверх"] >= r["вверх"] and o["вниз"] >= r["вниз"] and abs(miss) <= r["разница"] and o["t"] >= r["t"]
        return (True, "проверено", "доказал себя вживую") if ok else (False, "гипотеза", f"копит счёт: дней {o.get('дней', 0)} из {r['дней']}, движений рынка {m} из {r['движений']}")
    def table(z): return [z.row(k) for k in sorted(z.C, key=lambda k: (k.split("|")[0], int(k.split("|")[1]), k.split("|")[2]))]
    def days(z):
        """итог по дням (Мск): сколько обещала, сколько сбылось"""
        o = {}
        for k, C in z.C.items():
            for t, a in C.items(): q = o.setdefault(time.strftime("%Y-%m-%d", time.gmtime(t * 900 + 10800)), {}).setdefault(k, [0, 0, 0., 0]); q[0] += a[0]; q[1] += a[1]; q[2] += a[2]; q[3] += 1
        return {d: {k: [a[0], a[1], round(a[2], 1), a[3]] for k, a in v.items()} for d, v in sorted(o.items())[-5:]}

# ───────────── служба ─────────────
class Now:
    def __init__(z, B, D, mind, W=None): z.B, z.D, z.mind, z.W = B, D, mind, W; z.wi = Wi.Wind(js, G, f); z.blow = {}; z.desk = V.Desk(); z.eyes = Eyes(); z.sc = Score(); z.pub, z.done, z.new, z.cool, z.said, z.steps, z.todo = [], [], [], {}, collections.deque(maxlen=60), {}, []; z.M = None; z.T = {}; z.n = 0; z.leaf = None; z.dirty = False; z.cyc = None; z.ev = 0; z.storm = {}; z.cand = []; z.born = int(time.time())
        # модель первого шага: появится после проверки на истории
    def model(z):
        try: z.leaf = pickle.load(open(os.path.join(HERE, "leaf.pkl"), "rb"))
        except Exception as e: print("первый шаг без модели:", repr(e)[:80])
        for v, n in (("волна", "wave.pkl"), ("ветер", "wind.pkl")):
            try: z.wi.mods[v] = pickle.load(open(os.path.join(HERE, n), "rb"))
            except Exception as e: print(v, "без модели:", repr(e)[:80])
    def put(z, **g):
        """запись прогноза; одна монета в одном голосе и сроке — один прогноз за раз"""
        k = (g["г"], g["c"], g["h"])
        if g["t"] < z.cool.get(k, 0): return
        z.cool[k] = g["t"] + max(g["h"], 5) * 60 if g["г"] != "первый шаг" else g["t"] + 600; g.update(id=f"{ {'ветер': 'в', 'волна': 'в2'}.get(g['г'], g['г'][0]) }{g['t']}-{g['c']}-{g['h']}", до=g["t"] + g["h"] * 60); r = z.sc.row(z.sc.key(g)); b = z.sc.such(g); g.update(таких=b[0], сбылось=b[1], движений=r.get("движений", 0), статус=r["статус"], тг=0)
        if r["тг"] and z.big(g): z.said.append((g["t"], g["h"], g["c"])); g["тг"] = 1
        with LOCK: z.pub.append(g); z.n += 1; z.dirty |= bool(g["тг"])
    def big(z, g):
        """Telegram: только редкое и крупное. Буря — от планки, с вероятностью от 70%; сторона — когда её голос доказан. Монета раз в 3 часа, за сутки не больше восьми."""
        t = g["t"]; day = lambda u: (u + 10800) // 86400
        if g["г"] == "затишье" or g["p"] < (.7 if g["г"] == "буря" else .55): return False
        if g["г"] == "буря":
            old = [x for x in z.cand if x[1] == g["c"] and t - x[0] < 10800]
            if g["ход_жду"] < BAR0 or any(x[2] >= g["ход_жду"] for x in old): return False
            z.cand = [x for x in z.cand if t - x[0] < 7 * 86400 and x not in old] + [(t, g["c"], g["ход_жду"])]      # у монеты за три часа остаётся одна, самая сильная
            if g["ход_жду"] < z.bar(t): return False
        elif max(abs(g["lo"] / g["px"] - 1), abs(g["hi"] / g["px"] - 1)) < .01: return False            # сторона на доли процента владельцу не помогает
        return sum(day(x[0]) == day(t) for x in z.said) < 8 and all(not (x[2] == g["c"] and t - x[0] < 10800) for x in z.said)
    def bar(z, t):
        """планка сама держит около шести сообщений в день: шестая по силе буря за сутки в среднем за последнюю неделю"""
        d = (t - z.born) / 86400
        if d < 2: return BAR1
        q = sorted((x[2] for x in z.cand), reverse=True); k = int(6 * min(d, 7)); return max(BAR0, q[k - 1] if len(q) >= k else BAR0)
    def px(z, c): i = z.D.ix.get(c); return None if i is None or not np.isfinite(z.D.cur[i]) else math.exp(z.D.cur[i])
    def minute(z, m, T, O):
        t0 = time.time(); B, D = z.B, z.D; B.minute(m, T, O); z.desk.settle(B, z.mind)
        y = np.log(B.A["ok"][:, max(B.t - 30, 0):B.t + 1] / B.A["mid"][:, max(B.t - 30, 0):B.t + 1])
        with np.errstate(all="ignore"): gap = np.where(np.isfinite(y).sum(1) >= 10, y[:, -1] - np.nanmedian(y[:, :-1], 1), np.nan) if y.shape[1] > 10 else np.full(len(B.N), np.nan)
        M, tt, ok = B.mat(); now_ = M["t0"] + tt * 60; mind = z.mind
        if mind.nb is None or now_ - mind.nbt > 6 * 3600: mind.nb = Q.neighbors(M, tt, ok); mind.nbt = now_
        o, ok, N, X, s1 = mind.see(B, gap); L = M["lc"]; C = np.r_[0, np.cumsum(np.nan_to_num(np.clip(np.diff(L[:, -300:], axis=1), -.05, .05)[ok].mean(0)))]; bi = B.ix["BTC"]; bs = Q.scale(M, tt)
        z.M = dict(M=M, end=tt, S=bs, mk={"рынок 5": (C[-1] - C[-6]) / bs[bi], "рынок 60": (C[-1] - C[-61]) / bs[bi], "BTC 900": (L[bi, -1] - L[bi, -16]) / bs[bi] / 4, "BTC 14400": (L[bi, -1] - L[bi, -241]) / bs[bi] / 15}, ok=ok)
        spread = np.array([T[c][1] if c in T else 1. for c in B.N]); g = ok & (spread < .004) & np.isfinite(D.cur); t = int(time.time())
        for h in HZ:
            a = o[h]; sh = a["sh"]
            if STORM:                                                                       # метеоролог: качнёт ли
                q0 = np.array(STORM[str(h)]); best = {}
                for k in BIG:
                    p = np.where(g, 1 - np.interp(k * sh / a["s"], q0, QQ), 0); bs_ = STORM[f"обычно {h}"][str(k)]
                    for i in np.argsort(-p)[:6]:
                        if p[i] >= max(.6, 1.6 * bs_) and sh[i] * k > max(3 * spread[i], .003): best[i] = (k, float(min(p[i], .95)), bs_)
                for i, (k, p, b) in sorted(best.items(), key=lambda x: -x[1][1] / x[1][2])[:3]:
                    px = math.exp(D.cur[i]); e = k * float(sh[i]); z.put(г="буря", c=B.N[i], h=h, s=0, t=t, p=round(p, 3), обычно=b, px=px, ход_жду=round(math.expm1(e), 5), lo=px * math.exp(-e), hi=px * math.exp(e), отмена=None, слабый=0, почему=mind.why(N, X, i, h, None))
                if h == 15:                                                                # буря выдохлась: монета недавно штормила, а теперь удержится в обычном ходе
                    p = np.where(g, np.interp(sh / a["s"], q0, QQ), 0)
                    for i in np.argsort(-p):
                        if p[i] >= .75 and t - z.storm.get(B.N[i], 0) < 3 * 3600: px = math.exp(D.cur[i]); e = float(sh[i]); z.put(г="затишье", c=B.N[i], h=h, s=0, t=t, p=round(float(min(p[i], .95)), 3), обычно=round(1 - STORM["обычно 15"]["1"], 3), px=px, ход_жду=round(math.expm1(e), 5), lo=px * math.exp(-e), hi=px * math.exp(e), отмена=None, слабый=0, почему="недавняя буря выдохлась: " + mind.why(N, X, i, h, None))
            p = np.where(g, a["p"], np.nan)
            for up in (1, 0):                                                                # общая картина: сторона
                q = np.where(np.isfinite(p), p if up else 1 - p, -1); i = int(np.argmax(q))
                if q[i] < .52: continue
                px = math.exp(D.cur[i]); Z = a["C"]["z"]; s = a["s"][i]; r = sorted((Z[120] * s, Z[180] * s) if up else (Z[20] * s, Z[80] * s)); z.put(г="сторона", c=B.N[i], h=h, s=1 if up else -1, t=t, p=round(float(q[i]), 3), обычно=.5, px=px, lo=px * math.exp(r[0]), hi=px * math.exp(r[1]), отмена=px * math.exp((Z[20] if up else Z[180]) * s), слабый=int(q[i] < .55), почему=mind.why(N, X, i, h, up))
        if z.W is not None and time.time() - z.wi.at > 6 * 3600:
            try: z.wi.fit(B, int(time.time()), z.W.N)
            except Exception as e: NOTE["ветер: чувствительность не посчитал"] += 1; z.wi.at = time.time() - 6 * 3600 + 600; print("ветер:", repr(e)[:200], flush=True)
        z.cyc = round(time.time() - t0, 1)
        if m % 15 == z.rnd(m): z.desk.write(B, mind, o, ok, N, X, m, gap, spread, False); z.desk.pub, z.desk.done, z.desk.new = [], [], []
        if m % 5 == 0:
            books = dict(EX.map(lambda c: (c, z.eyes.book(c)), B.N)); z.eyes.hyper(T); time.time() - z.eyes.nt > 240 and z.eyes.read(B.N)
            with LOCK: z.eyes.say(D, T, gap, books, D.last)
    def gust(z):
        """штурман: ветер снаружи. Каждые 5 секунд: кто дует и до кого не дошло"""
        D, W, w = z.D, z.W, z.wi; j = D.last
        if W is None or z.M is None or w.g is None or time.time() - D.begin < 640 or W.last != j: return
        ix = np.where(z.M["ok"] & np.isfinite(D.cur) & np.isfinite(D.A["p"][:, j - 601]))[0]; Sm = z.M["S"]; F, dw = w.feats(D, W, j, Sm, ix); e = F["В ветер 120"]; r_ = F["С монета 120"]; st = (np.abs(e) >= .5) & (r_ * np.sign(e) < .5 * np.abs(e)) & (r_ * np.sign(e) > -.5 * np.abs(e)); un = np.where(st, e, 0); o = np.argsort(un)       # ветер толкает хотя бы на полхода, а монета почти стоит
        z.blow = {"дует": [{"имя": Wi.RU[c], "код": c, "минута": round(float(W.A["p"][a, j] - W.A["p"][a, j - 60]), 5), "десять": round(float(dw[600][a]), 5)} for a, c in enumerate(Wi.WIND) if w.live[a]], "ждут вверх": [D.N[ix[i]] for i in o[::-1][:8] if un[i] > 0], "ждут вниз": [D.N[ix[i]] for i in o[:8] if un[i] < 0], "сила": round(float(np.median(e)), 2)}
        t = D.t0 + j; sp = np.array([z.T[D.N[i]][1] if D.N[i] in z.T else 1. for i in ix])
        for vo, h, (mod, xs, ys, z80, th), nm in [(v, h, q, m_["N"]) for v, m_ in w.mods.items() for h, q in m_["h"].items()]:
            X = np.stack([F[n] for n in nm], 1).astype(np.float32); p = np.interp(mod.predict_proba(X)[:, 1], xs, ys); q = np.maximum(p, 1 - p); q = np.where(sp < .002, q, 0)
            for i in np.argsort(-q)[:2]:
                if q[i] < th: break
                k = ix[i]; up = p[i] >= .5; go = 1 if up else -1; px = math.exp(D.cur[k]); s = Sm[k] * math.sqrt(h); r = sorted((z80[0] * s * go, z80[1] * s * go)); z.put(г=vo, c=D.N[k], h=h, s=go, t=t, p=round(float(q[i]), 3), обычно=.5, px=px, lo=px * math.exp(r[0]), hi=px * math.exp(r[1]), отмена=px * math.exp(-go * z80[1] * s), слабый=int(q[i] < .55), почему=w.why(k, dw, D, j, up) if vo == "ветер" else w.wave(k, D, j, F, i))
    def rnd(z, m): return random.Random(m // 15).randrange(1, 14)
    def second(z):
        """трейдер: первый шаг. Ловлю на каждой секунде, говорю через τ секунд"""
        D = z.D; j = D.last
        if z.M is None or time.time() - D.begin < 1000 or z.leaf is None: return
        P = D.A["p"]; S_ = z.M["S"]; r = P[:, j] - P[:, j - 60]; thr = np.maximum(3 * S_, .004)
        for i in np.where(np.abs(r) >= thr)[0]:
            if j + D.t0 < z.steps.get(D.N[i], 0) + 900 or not z.M["ok"][i] or D.A["n"][i, j - 59:j + 1].sum() < 10: continue
            d = 1 if r[i] > 0 else -1; x = d * P[i, j - 60:j + 1]; a = min(j - int(np.argmin(x[::-1])), j - 1); z.steps[D.N[i]] = j + D.t0; z.ev += 1; z.todo.append((D.N[i], d, a + D.t0, j + D.t0))
        rest = []
        for c, d, a, s in z.todo:
            tau = z.leaf["τ"]
            if j + D.t0 < s + tau: rest.append((c, d, a, s)); continue
            try: z.leap(c, d, a - D.t0, s - D.t0, tau)
            except Exception as e: NOTE["первый шаг: сбой"] += 1; print("шаг", c, repr(e)[:150], flush=True)
        z.todo = rest
    def leap(z, c, d, a, s, tau):
        D = z.D; i = D.ix[c]; W = z.M; M = W["M"]; off = (D.t0 - M["t0"]) // 60; k = a // 60 - 1 + off - W["end"]; off -= max(k, 0); m = {x: M[x][i] for x in ("lc", "lh", "ll", "q", "oi", "fr")}; m["off"] = off; A = {x: D.A[x][i] for x in ("p", "b", "s", "n", "x")}; Sg = float(W["S"][i]); bi, ei = D.ix["BTC"], D.ix["ETH"]; B = {"btc": D.A["p"][bi], "eth": D.A["p"][ei], "btcS": float(W["S"][bi]), "ethS": float(W["S"][ei])}; H = [g for g in z.hist(c)]
        F = Lf.pre(A, m, a, s, d, Sg, dict(W["mk"], час=(D.t0 + s) % 86400 / 3600), (len(H), float(np.mean(H[-5:])) if H else np.nan)); F.update(Lf.step(A, m, a, s, d, Sg, B)); tau and F.update(Lf.after(A, m, a, s, tau, d, Sg, B)); x = np.array([[F.get(n, np.nan) for n in z.leaf["F"]]], np.float32); t = int(time.time()); mv = math.expm1(A["p"][s] - A["p"][a]) * 100
        for h, (mod, xs, ys, z80) in z.leaf["h"].items():
            p = float(np.interp(mod.predict_proba(x)[0, 1], xs, ys)); go = d if p >= .5 else -d; q = max(p, 1 - p); px = math.exp(D.cur[i]); w = Sg * math.sqrt(h); r = sorted((z80[0] * w * go, z80[1] * w * go))
            z.put(г="первый шаг", c=c, h=h, s=go, t=t, p=round(q, 3), обычно=.5, px=px, lo=px * math.exp(r[0]), hi=px * math.exp(r[1]), отмена=px * math.exp(-go * z80[1] * w), слабый=int(q < .55), шаг=[d, round(Sg, 6)], почему=f"за {s - a} с цена {'прыгнула' if d > 0 else 'рухнула'} на {n1(abs(mv))}%; " + ("после таких рывков чаще идёт дальше" if go == d else "такие рывки чаще возвращаются, но если полетит дальше, то сильнее") + z.tell(F))
    def tell(z, F):
        o = []; b = F.get("Ш btc 60", 0)
        if abs(b) >= 2: o.append("биткоин шёл " + ("туда же" if b > 0 else "в другую сторону"))
        if F.get("Ш рывок", 0) > .6: o.append("почти всё сделал один удар")
        if F.get("Я ход", 0) < -.3: o.append("часть уже вернулась")
        return ("; " + ", ".join(o)) if o else ""
    def hist(z, c): return [g["шаг_ход"] for g in z.done[-600:] if g["c"] == c and g["г"] == "первый шаг" and g["h"] == 5 and "шаг_ход" in g and time.time() - g["t"] < 86400]
    def settle(z):
        D = z.D; keep = []; j = D.last; bi = D.ix["BTC"]
        for g in z.pub:
            i = D.ix.get(g["c"]); a, e = g["t"] - D.t0, g["до"] - D.t0
            if i is None or a < 1: g.update(верно=None, нет="не сверила: новая часть записи"); z.done.append(g); z.new.append(g); continue
            if g["г"] in ("буря", "затишье"):
                w = slice(a + 1, min(j, e) + 1); hi, lo = max(D.hi[i, w].max(initial=-np.inf), np.exp(np.nanmax(D.A["p"][i, w], initial=-99))), min(D.lo[i, w].min(initial=np.inf), np.exp(np.nanmin(D.A["p"][i, w], initial=99))); up, dn = hi >= g["hi"], lo <= g["lo"]
                if (up or dn):
                    g.update(верно=int(g["г"] == "буря"), куда=1 if up else -1, дошло=D.t0 + j)
                    if g["г"] == "буря": z.storm[g["c"]] = D.t0 + j
                elif j >= e: g["верно"] = int(g["г"] == "затишье")
                else: keep.append(g); continue
            else:
                p = math.exp(D.A["p"][i, min(j, e)]); (not g.get("отменён")) and j < e and g["отмена"] and (p < g["отмена"] if g["s"] > 0 else p > g["отмена"]) and g.update(отменён=D.t0 + j)
                if j < e: keep.append(g); continue
                if g["г"] in ("волна", "ветер"): g["вход"] = float(f"{math.exp(D.A['p'][i, min(j, a + 2)]):.6g}")          # раньше чем через 2 секунды никто не успеет
                r = p / g.get("вход", g["px"]) - 1; g["верно"] = None if abs(r) < 1e-9 else int(r * g["s"] > 0)
            u = min(j, e); q = math.exp(D.A["p"][i, u]); g.update(конец=q, ход=round(q / g.get("вход", g["px"]) - 1, 5), сверено=D.t0 + u, btc=int(np.sign(D.A["p"][bi, u] - D.A["p"][bi, a])))
            if g.get("шаг") and g["h"] == 5: g["шаг_ход"] = round(g["ход"] * g["шаг"][0] / (g["шаг"][1] * math.sqrt(5)), 3)
            if g["верно"] is not None: z.sc.add(g)
            z.done.append(g); z.new.append(g); z.dirty |= bool(g.get("тг"))
        z.pub = keep; z.done = z.done[-1500:]; z.eyes.settle(D)
    def dump(z):
        r5 = lambda g: {k: (float(f"{v:.6g}") if k in ("px", "lo", "hi", "отмена", "конец") and v is not None else v) for k, v in g.items()}; now = int(time.time()); return {"t": now, "версия": "сейчас 2", "монет": len(z.D.N), "начало": START, "решение": END, "написано": z.n, "шагов": z.ev, "сделок_в_ленте": z.D.got, "лента_молчит": max(0, round(now - z.D.seen)) if z.D.seen else None, "круг_секунд": z.cyc, "сейчас": [r5(g) for g in sorted(z.pub, key=lambda g: (g["h"], g["слабый"], -g["p"]))], "итоги": [r5(g) for g in [x for x in z.done[:-160] if x.get("тг")][-60:] + z.done[-160:]], "таблица": z.sc.table(), "приборы": z.eyes.table(), "дни": z.sc.days(), "планка": round(z.bar(now), 4), "сегодня_в_тг": sum((x[0] + 10800) // 86400 == (now + 10800) // 86400 for x in z.said), "громко": {k: [z.D.N[i] + ("↑" if v[i] > 0 else "↓") for i in np.where(v != 0)[0][:12]] for k, v in z.eyes.loud.items()}, "ветер": z.blow, "новости": [x[1][:140] for x in list(z.eyes.news)[-40:] if x[0] and x[2]], "сбои": dict(NOTE)}
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
class Post:
    """Свежая запись — одна заметка в отдельной ветке, история не растёт. Полный журнал — раз в 20 минут в основной ветке."""
    def __init__(z): z.busy = threading.Lock(); sh(f"rm -rf /tmp/st && git clone -q --depth 1 --branch {BR} $(git remote get-url origin) /tmp/st && cd /tmp/st && git config --local --add http.https://github.com/.extraheader \"$(cd {os.getcwd()} && git config --get-regexp 'http.*extraheader' | head -1 | cut -d' ' -f2-)\" && git config user.name research-bot && git config user.email research-bot@users.noreply.github.com && git checkout -q --orphan st && git rm -rfq .")
    def live(z, d):
        if not z.busy.acquire(False): return
        def go():
            try:
                json.dump(d, open("/tmp/st/now.json", "w", encoding="utf-8"), ensure_ascii=False); r = sh(f"cd /tmp/st && git add now.json && (git commit -q --amend -m now || git commit -q -m now) && git push -q -f origin HEAD:{ST}")
                if r.returncode: NOTE["запись не ушла"] += 1; print("push:", r.stderr[-200:], flush=True)
            finally: z.busy.release()
        EX.submit(go)
    def log(z, X):
        if not X: return
        os.makedirs("log", exist_ok=True)
        with open(f"log/{time.strftime('%Y-%m-%d', time.gmtime())}_{PART}.jsonl", "a", encoding="utf-8") as h: h.writelines(json.dumps(g, ensure_ascii=False) + "\n" for g in X)
        sh("git add log; git commit -qm 'сейчас: журнал'")
        for _ in range(4):
            if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
            sh("git rebase --abort"); time.sleep(3)
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time() + SEC; mind = V.Mind(); C = js(f"{G}/contracts", 5) or []; crypto = {x["name"][:-5]: f(x.get("quanto_multiplier")) or 1. for x in C if not x.get("contract_type") and not x.get("in_delisting")}; T = V.tick(crypto); coins = sorted((c for c in T if T[c][4] >= V.VMIN or c in ("BTC", "ETH")), key=lambda c: -T[c][4])[:V.NMAX]; coins = sorted(set(coins) | {"BTC", "ETH"}); D = Secs(coins, crypto); D.mid(T); wm = {x["name"][:-5]: f(x.get("quanto_multiplier")) or 1. for x in C if x.get("contract_type") and x["name"][:-5] in Wi.WIND and not x.get("in_delisting")}; wm["EUR"] = 1.; allm = {**crypto, **wm}; W = Secs(Wi.WIND, {**{c: 1. for c in Wi.WIND}, **wm}); W.t0, W.last = D.t0, D.last; print("ветры:", sorted(wm), flush=True); threading.Thread(target=lambda: asyncio.run(feed(D, W, end)), daemon=True).start(); t0 = int(time.time()); B = V.Bars(coins, t0); B.boot(t0); z = Now(B, D, mind, W); z.model(); post = Post()
    try: s = pickle.load(open(STATE, "rb")); mind.B, mind.T, mind.GAP = s["B"], s["T"], s["GAP"]; z.sc.C, z.sc.B, z.eyes.sum, z.done, z.n, z.ev = s["C"], s["P"], s["eyes"], s["done"], s["n"], s["ev"]; z.storm = s.get("storm") or {}; z.cand = s.get("cand") or []; z.born = s.get("born") or z.born; z.said.extend(s.get("said") or []); [g.update(верно=None, нет="не сверила: сменилась часть записи") for g in s["pub"]]; z.done += s["pub"]; print("продолжаю:", z.n, "прогнозов")
    except Exception as e: print("с нуля:", repr(e)[:100])
    z.sc.C, z.sc.B, seen, L_ = {}, {}, set(), []                                              # счёт всегда собираю заново из журнала: при смене части ничего не теряется и не считается дважды
    for n in sorted(glob.glob("log/*.jsonl")):
        for l in open(n, encoding="utf-8"):
            try: g = json.loads(l)
            except Exception: continue
            if g.get("id") in seen: continue
            seen.add(g["id"]); L_.append(g); g.get("верно") is not None and z.sc.add(g)
    L_ += [g for g in z.done if g["id"] not in seen]; [z.sc.add(g) for g in z.done if g["id"] not in seen and g.get("верно") is not None]; z.done = sorted(L_, key=lambda g: g["до"])[-1500:]; z.n = max(z.n, len(L_)); print("из журнала:", len(seen))
    for m in range(t0 // 60, int(time.time()) // 60): B.minute(m, {}, {})
    def keep(): os.makedirs("state", exist_ok=True); pickle.dump(dict(B=mind.B, T=mind.T, GAP=mind.GAP, C=z.sc.C, P=z.sc.B, eyes=z.eyes.sum, done=z.done[-600:], n=z.n, ev=z.ev, storm=z.storm, cand=z.cand, born=z.born, said=list(z.said), pub=z.pub), open(STATE + ".n", "wb")); os.replace(STATE + ".n", STATE)
    print("монет", len(coins), "готово", flush=True); last = int(time.time()) // 60 - 1; job = tk = None; tp = tl = tt = 0; tk_t = 0
    def bye(*a): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye); go = True
    while time.time() < end and go:
      try:
        now = time.time(); m = int(now) // 60 - 1
        if tk and tk.done(): x = tk.result(); tk = None; x and (D.mid(x), W.mid(x), setattr(z, "T", x)); tk_t = time.time()
        if tk is None and now - tt >= 2: tk = EX.submit(V.tick, allm); tt = now
        with LOCK:
            D.roll(); D.tick(); W.roll(); W.tick(); z.settle(); z.second()
            if int(now) % 5 == 0: z.gust()
        if job and job.done():
            if job.exception(): NOTE["круг: сбой"] += 1; print("круг:", repr(job.exception())[:300], flush=True)
            job = None
        if job is None and m > last and now % 60 >= 1.2 and z.T: last = m; job = EX.submit(lambda m=m: z.minute(m, dict(z.T), V.okx()))
        if (z.dirty and now - tp >= 8) or now - tp >= 45: tp = now; z.dirty = False; post.live(z.dump())
        if now - tl >= 1200: tl = now; X, z.new = z.new, []; keep(); EX.submit(post.log, X); print(time.strftime("%H:%M:%S", time.gmtime()), "написано", z.n, "шагов", z.ev, "лента", D.got, "круг", z.cyc, dict(NOTE), flush=True)
        time.sleep(max(0.05, 1 - (time.time() - now)))
      except KeyboardInterrupt: print("останавливают: сохраняю", flush=True); go = False
    keep(); post.log(z.new); post.live(z.dump()); time.sleep(8)
if __name__ == "__main__": main()
