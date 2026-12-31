"""ЖИВЫЕ МИНУТЫ. Смотрит весь рынок Gate каждые ~3 секунды, пишет прогноз ДО исхода и сверяет через 1, 5, 10 и 15 минут по настоящим лучшим ценам стакана.
Только открытые данные (Gate, OKX, Hyperliquid, Hypurrscan), без ключей и сделок. Правила и срок решения: PREREG.md. Ветка claude/minutes-live.
Голоса: «обязан» — человек дал роботу Hyperliquid задание купить или продать к сроку; «отставание» — другая биржа ушла, робот-арбитражёр подтянет Gate; «вынос» — цена улетела за минуту, ждём назад.
Голос говорит вслух, только когда его СВЕЖИЙ живой доход после издержек уверенно больше нуля. Иначе пишет в тени и молчит."""
import collections, glob, io, json, math, os, random, statistics, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
import requests
G, OK, HL, HS = "https://api.gateio.ws/api/v4/futures/usdt", "https://www.okx.com/api/v5", "https://api.hyperliquid.xyz/info", "https://api.hypurrscan.io/twap/*"
BR, DIR = "claude/minutes-live", "minutes/log"; HZ = (1, 5, 10, 15); FEE = .001; STEP = 3.0; COOL = 900; HALF = 3 * 86400; START, END = 1798675200, 1800489600          # 31.12.2026 … 21.01.2027
SEC = int(os.environ.get("SEC", "19500")); PART = os.environ.get("GITHUB_RUN_ID", "0") + "-" + os.environ.get("PART", "0")
# что голос приносил на истории после издержек, % за 1/5/10/15 минут (step2/hand2, step2/hl_twap): с этого он начинает и быстро забывает
PRIOR = {"отставание 0,5%": (-.28, -.27, -.25, -.25), "отставание 1%": (-.24, -.11, -.07, .01), "отставание 2%": (-.12, -.49, -.76, -.77), "обязан 5–20%": (-.20, -.15, -.15, -.16), "обязан от 20%": (-.18, -.12, -.10, -.10), "вынос": (-.29, -.28, -.33, -.28)}
WHO = {"отставание": "робот-арбитражёр: подтянет Gate к другой бирже", "обязан": "человек с заданием на Hyperliquid", "вынос": "толпа, которую вынесло"}
N0 = 40
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor research"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=12, pool_maxsize=12)); EX = ThreadPoolExecutor(6)

def js(u, **p):
    try: r = S.get(u, params=p, timeout=8); return r.json() if r.status_code == 200 else None
    except Exception: return None
def post(b):
    try: r = S.post(HL, json=b, timeout=8); return r.json() if r.status_code == 200 else None
    except Exception: return None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

# ───────────── рынок ─────────────
def gate(crypto):
    o = {}
    for x in js(f"{G}/tickers") or []:
        c = x.get("contract", "")[:-5]; b, a = f(x.get("highest_bid")), f(x.get("lowest_ask"))
        if c in crypto and 0 < b < a and a / b < 1.01 and f(x.get("volume_24h_quote")) >= 3e5: o[c] = (b, a, f(x["volume_24h_quote"]))
    return o
def okx():
    o = {}
    for x in (js(f"{OK}/market/tickers", instType="SWAP") or {}).get("data") or []:
        if x["instId"].endswith("-USDT-SWAP"): b, a = f(x["bidPx"]), f(x["askPx"]); b and a and o.__setitem__(x["instId"][:-10], ((a + b) / 2, f(x["volCcy24h"]) * f(x["last"])))
    return o
def hl(): return {(k[1:] if k[0] == "k" and k[1:].isupper() else k): f(v) * (1e-3 if k[0] == "k" and k[1:].isupper() else 1) for k, v in (post({"type": "allMids"}) or {}).items() if k[0] not in "@#" and ":" not in k}

def turnover(crypto, now):
    """Обычный оборот монеты в минуту на Binance из открытого суточного архива (как в расчёте): среднее трёх последних выложенных дней."""
    def one(c):
        v = []
        for k in range(2, 7):
            for s in (c, "1000" + c):
                try: r = S.get(f"https://data.binance.vision/data/futures/um/daily/klines/{s}USDT/1d/{s}USDT-1d-{time.strftime('%Y-%m-%d', time.gmtime(now - k * 86400))}.zip", timeout=15)
                except Exception: continue
                if r.status_code == 200: z = zipfile.ZipFile(io.BytesIO(r.content)); v.append(f(z.read(z.namelist()[0]).decode().splitlines()[-1].split(",")[7])); break
            if len(v) == 3: break
        return c, sum(v) / len(v) / 1440 if v else None
    with ThreadPoolExecutor(12) as e: return {c: v for c, v in e.map(one, crypto) if v}

class Market:
    """Последние 20 минут середины цены Gate и чужой биржи."""
    def __init__(z): z.m = collections.defaultdict(lambda: collections.deque(maxlen=420)); z.g = collections.defaultdict(lambda: collections.deque(maxlen=60)); z.q = {}; z.lead = {}; z.vol = {}; z.bn = {}
    def add(z, t, Q, O, H):
        z.q = Q
        for c, (b, a, v) in Q.items():
            p = (a + b) / 2; z.m[c].append((t, p)); y = O.get(c, (0, 0))[0] or H.get(c, 0); z.vol[c] = v + O.get(c, (0, 0))[1]
            if y and abs(math.log(y / p)) < .3:
                g = math.log(y / p); d = z.g[c]; z.lead[c] = (t, g - statistics.median(x for _, x in d) if len(d) >= 15 else None, "OKX" if O.get(c) else "Hyperliquid")
                if not d or t - d[-1][0] >= 15: d.append((t, g))
    def back(z, c, w):
        d = z.m.get(c)
        if not d or d[-1][0] - d[0][0] < w: return None
        t = d[-1][0] - w; return next((p for u, p in reversed(d) if u <= t), None)
    def sigma(z, c):
        """ожидаемый ход за 10 минут по прошлым 20"""
        d = list(z.m.get(c) or [])[::20]; r = [math.log(b[1] / a[1]) for a, b in zip(d, d[1:])]; return math.sqrt(sum(x * x for x in r) / len(r) * 10) if len(r) >= 8 else None

# ───────────── голоса ─────────────
def gaps(M, t):
    for c, (u, e, who) in M.lead.items():
        if u == t and e is not None and abs(e) >= .005 and c in M.q: k = "2%" if abs(e) >= .02 else "1%" if abs(e) >= .01 else "0,5%"; yield dict(c=c, s=1 if e > 0 else -1, г=f"отставание {k}", сила=round(abs(e), 5), кто=who)
def bursts(M, t):
    for c in M.q:
        p = M.back(c, 60); s = M.sigma(c)
        if p and s is not None: r = math.log(M.m[c][-1][1] / p); abs(r) >= max(.015, 2.5 * s / math.sqrt(10)) and (yield dict(c=c, s=-1 if r > 0 else 1, г="вынос", сила=round(abs(r), 5), кто=f"минута {r * 100:+.1f}%"))
def tasks(M, t, names, seen, L=None):
    """новые открытые задания Hyperliquid"""
    for x in (js(HS) if L is None else L) or []:
        h = x.get("hash"); w = (x.get("action") or {}).get("twap") or {}; a = w.get("a")
        if not h or h in seen: continue
        seen.add(h)
        if x.get("error") or x.get("ended") or t - x["time"] / 1e3 > 240 or a is None or a >= len(names): continue
        c = names[a]; c = c[1:] if c[0] == "k" and c[1:].isupper() else c; m = max(int(w.get("m") or 0), 1)
        if c not in M.q or m < 5: continue
        n = f(w["s"]) * (M.q[c][0] if names[a] == c else M.q[c][0] * 1000); base = M.bn.get(c)
        if not base: continue                                                    # без оборота Binance доля другая, чем в расчёте: такой прогноз не пишу
        d = n / m / max(base, 1)
        if d >= .05: yield dict(c=c, s=1 if w["b"] else -1, г="обязан от 20%" if d >= .2 else "обязан 5–20%", сила=round(d, 3), м="binance", кто=f"{x['user'][:6]}…: {'купить' if w['b'] else 'продать'} на {n:,.0f} $ за {m} мин".replace(",", " "), до=int(x["time"] / 1e3 + m * 60))

# ───────────── учёба ─────────────
class Mind:
    """Свежий доход каждого голоса на каждом сроке. Старое забывается наполовину за 3 суток."""
    def __init__(z): z.v = collections.defaultdict(list)
    def learn(z, g):
        for h in HZ:
            q = (g.get("и") or {}).get(str(h))
            if q: z.v[g["г"], h].append((g["t"], q[0], q[1], g["c"]))
    def see(z, k, h, now):
        V = z.v[k, h][-3000:]; w = [.5 ** ((now - t) / HALF) for t, *_ in V]; n = sum(w); p = PRIOR[k][HZ.index(h)] / 100; m = (N0 * p + sum(a * v[1] for a, v in zip(w, V))) / (N0 + n)
        if len(V) < 5: return m, None, len(V)
        a = sum(x * v[1] for x, v in zip(w, V)) / n; B = collections.defaultdict(float)
        for x, v in zip(w, V): B[int(v[0] // 3600)] += x * (v[1] - a)
        return m, math.sqrt(sum(x * x for x in B.values())) / n, len(V)
    def best(z, k, now):
        """лучший срок и говорит ли голос вслух: свежий доход минус погрешность больше нуля и сверено от 30"""
        R = [(h, *z.see(k, h, now)) for h in HZ]; h, m, e, n = max(R, key=lambda r: r[1] - (r[2] or 0)); return h, m, bool(e is not None and n >= 30 and m - e > 0)
def tval(V):
    if len(V) < 8: return None
    m = sum(x for _, x in V) / len(V); B = collections.defaultdict(float)
    for t, x in V: B[int(t // 3600)] += x - m
    k = len(B); s = math.sqrt(sum(b * b for b in B.values()) * k / (k - 1)) / len(V) if k > 3 else 0; return round(m / s, 1) if s else None
def table(D):
    o = []
    for k in PRIOR:
        for h in HZ:
            V = [(g["t"], *g["и"][str(h)], g["c"]) for g in D if g["г"] == k and (g.get("и") or {}).get(str(h))]
            if not V: continue
            n = [v[1] for v in V]; r = [v[2] for v in V]; u = [v[3] for v in V]; o.append({"голос": k, "мин": h, "n": len(V), "монет": len({v[4] for v in V}), "верно": round(sum(x > 0 for x in r) / max(sum(x != 0 for x in r), 1), 3), "ход": round(sum(r) / len(r), 5), "остаётся": round(sum(n) / len(n), 5), "t": tval([(v[0], v[1]) for v in V]), "пустышка": round(sum(u) / len(u), 5), "худший": round(min(n), 4)})
    return o
def verdict(D, now):
    """Записано 31.12.2026. Считаются только прогнозы, сказанные вслух, на обещанном сроке."""
    V = [(g["t"], g["и"][str(g["h"])][0], g["и"][str(g["h"])][2], g["c"]) for g in D if g.get("вслух") and (g.get("и") or {}).get(str(g["h"]))]; n = len(V); e = {"сказано": n, "решение": "21.01.2027 или 400 прогнозов", "итог": "идёт"}
    if n: x = sorted(v[1] for v in V); by = collections.Counter(); [by.__setitem__(v[3], by[v[3]] + v[1]) for v in V]; b = by.most_common(1)[0][0]; y = [v[1] for v in V if v[3] != b]; m = sum(x) / n; e.update(остаётся=round(m, 5), t=tval([(v[0], v[1]) for v in V]), монет=len(by), без_лучшей=round(sum(y) / len(y), 5) if y else None, без_лучшего_1=round(sum(x[:-max(1, n // 100)]) / max(n - max(1, n // 100), 1), 5), пустышка=round(sum(v[2] for v in V) / n, 5))
    if n >= 400 or now >= END: e["итог"] = "работает" if n >= 200 and (e.get("t") or 0) >= 2.5 and e["монет"] >= 30 and e["остаётся"] > 0 and (e["без_лучшей"] or 0) > 0 and e["без_лучшего_1"] > 0 and e["пустышка"] < e["остаётся"] else "не работает"
    return e

# ───────────── допуск в Telegram (31.12.2026, 12:45 Мск) ─────────────
# Правила экзамена и голос «вслух» не тронуты. Отдельно решаю, кого показывать владельцу: одного удачного часа мало.
RULE = {"дней": 5, "движений": 60, "вверх": 15, "вниз": 15, "t": 2.5}
def admit(D):
    """Все прогнозы голоса из одной четверти часа — одно движение рынка. → {голос: счёт по движениям на каждом сроке и можно ли в Telegram}"""
    o = {}
    for k in PRIOR:
        for h in HZ:
            V = [(int(g["t"] // 900), *g["и"][str(h)][:2], g["s"]) for g in D if g["г"] == k and (g.get("и") or {}).get(str(h))]
            if not V: continue
            B = collections.defaultdict(list); [B[v[0]].append(v) for v in V]; e = [sum(v[1] for v in b) for b in B.values()]; n = len(V); se = math.sqrt(sum(x * x for x in e)) or 1e-9; up = sum(sum(v[2] * v[3] for v in b) > 0 for b in B.values()); w = sum(v[2] > 0 for v in V); r = {"n": n, "сбылось": w, "движений": len(B), "дней": len({b // 96 for b in B}), "вверх": up, "вниз": len(B) - up, "t": round(sum(e) / se, 1)}
            r["тг"] = int(r["дней"] >= RULE["дней"] and r["движений"] >= RULE["движений"] and up >= RULE["вверх"] and r["вниз"] >= RULE["вниз"] and r["t"] >= RULE["t"]); o[f"{k}|{h}"] = r
    return o

# ───────────── прогноз и сверка ─────────────
def new(x, M, mind, t, last):
    k = (x["c"], x["г"].split()[0])
    if t - last.get(k, 0) < COOL: return None
    last[k] = t; b, a, _ = M.q[x["c"]]; h, m, loud = mind.best(x["г"], t); s = M.sigma(x["c"]); return dict(x, t=round(t, 1), px=float(f"{(a + b) / 2:.6g}"), h=h, жду=round(m, 5), цена_круга=round(a / b - 1 + FEE, 5), размах=None if s is None else round(s, 5), вслух=int(loud), rnd=random.choice((1, -1)), и={})
def follow(P, M, t):
    """вход — первая цена стакана не раньше 2 с после прогноза; выход — по встречной цене в срок. → [доход после издержек, ход середины, то же со случайной стороной]"""
    done = []
    for g in P:
        q = M.q.get(g["c"]); 
        if q and "вход" not in g and t - g["t"] >= 2: g["вход"] = [q[0], q[1], round(t - g["t"], 1)]
        if q and "вход" in g:
            b, a, _ = g["вход"]
            for h in HZ:
                if str(h) not in g["и"] and t >= g["t"] + g["вход"][2] + h * 60:
                    if t - (g["t"] + g["вход"][2] + h * 60) > 45: g["и"][str(h)] = None; continue
                    d = {s: (q[0] / a - 1 if s > 0 else 1 - q[1] / b) - FEE for s in (1, -1)}; g["и"][str(h)] = [round(d[g["s"]], 5), round(g["s"] * ((q[0] + q[1]) / (a + b) - 1), 5), round(d[g["rnd"]], 5)]
        if len(g["и"]) == 4 or t - g["t"] > 1200: done.append(g)
    return done
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True).returncode
def read_all():
    o = []
    for n in sorted(glob.glob(f"{DIR}/*.jsonl")):
        for l in open(n, encoding="utf-8"):
            try: g = json.loads(l)
            except Exception: continue
            if g["г"].startswith("обязан") and g.get("м") != "binance": continue                # первые часы 31.12 долю считал без оборота Binance: в счёт не идут
            o.append(g)
    return o
def save(NEW, P, D, M, mind, t, note):
    os.makedirs(DIR, exist_ok=True)
    if NEW:
        with open(f"{DIR}/{time.strftime('%Y-%m-%d', time.gmtime(t))}_{PART}.jsonl", "a", encoding="utf-8") as h: h.writelines(json.dumps(g, ensure_ascii=False) + "\n" for g in NEW)
        NEW.clear()
    now = {"t": int(t), "монет": len(M.q), "начало": START, "всего": len(D), "экзамен": verdict(D, t), "голоса": table(D), "допуск": admit(D), "сейчас": sorted((g for g in P), key=lambda g: (-g["вслух"], -g["t"]))[:40], "итоги": [g for g in D if g.get("и")][-60:], "говорят": {k: dict(zip(("мин", "жду", "вслух"), mind.best(k, t))) for k in PRIOR}, "сбои": note}
    json.dump(now, open("minutes/now.json", "w", encoding="utf-8"), ensure_ascii=False); sh("git add minutes; git commit -qm 'живые минуты'")
    for _ in range(5):
        if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}") == 0: return True
        sh("git rebase --abort"); time.sleep(random.random() * 4 + 1)
    return False
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); D = read_all(); mind = Mind(); [mind.learn(g) for g in D]; M = Market(); P, NEW, last, seen = [], [], {}, set(); end = time.time() + SEC; note = collections.Counter(); crypto = {}; names = []; tc = tt = ts = 0; task = None; first = True; [last.__setitem__((g["c"], g["г"].split()[0]), g["t"]) for g in D[-2000:]]; print("прошлых прогнозов", len(D), flush=True)
    while time.time() < end:
        t0 = time.time()
        if t0 - tc > 3600 or not crypto:
            C = js(f"{G}/contracts"); C and crypto.clear(); crypto.update({x["name"][:-5]: 1 for x in C or [] if not x.get("contract_type") and not x.get("in_delisting")}); names = [x["name"] for x in (post({"type": "meta"}) or {}).get("universe", [])] or names; tc = t0 if C else 0
        a, b, c = EX.submit(gate, crypto), EX.submit(okx), EX.submit(hl); Q, O, H = a.result(), b.result(), c.result(); t = time.time()
        for n, v in (("Gate", Q), ("OKX", O), ("Hyperliquid", H)): note[n] += not v
        if len(Q) < 40: time.sleep(5); continue
        if not M.bn: M.bn = turnover(list(Q), t); print('оборот Binance', len(M.bn), 'монет', flush=True)
        M.add(t, Q, O, H); X = list(gaps(M, t)) + list(bursts(M, t)); loud = False
        if t - tt > 90 and task is None: task = EX.submit(js, HS); tt = t
        if task and task.done():
            L = task.result(); task = None; note["Hypurrscan"] += L is None
            if L and first: seen |= {x["hash"] for x in L if t - x["time"] / 1e3 > 240}; first = False
            X += list(tasks(M, t, names, seen, L or []))
        for x in X:
            g = new(x, M, mind, t, last)
            if g: P.append(g); loud |= bool(g["вслух"])
        for g in follow(P, M, t): P.remove(g); D.append(g); NEW.append(g); mind.learn(g)
        if loud or t - ts > 300: save(NEW, P, D, M, mind, t, dict(note)); ts = t; print(time.strftime("%H:%M:%S", time.gmtime(t)), "монет", len(Q), "ждут", len(P), "сверено", len(D), dict(note), flush=True)
        time.sleep(max(0, STEP - (time.time() - t0)))
    save(NEW, [], D, M, mind, time.time(), dict(note))
if __name__ == "__main__": main()
