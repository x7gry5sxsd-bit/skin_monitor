"""ЖИВОЙ МОЗГ «КУДА». Слушает потоки Gate, просыпается от бури, называет ситуацию до исхода, спрашивает, кто вынужден, и говорит «вверх», «вниз» или «не знаю». Каждой буре — паспорт.
Открытые данные, без ключей и сделок. Правила: PREREG_LIVE.md. Голоса и числа: service/voices.json (проверены на истории, step2/PREREG_WHERE.md)."""
import asyncio, collections, json, math, os, pickle, random, signal, statistics, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
try: import orjson; loads = orjson.loads
except ImportError: loads = json.loads
G = "https://api.gateio.ws/api/v4/futures/usdt"; WS = "wss://fx-ws.gateio.ws/v4/ws/usdt"; BR, ST = "claude/where-live", "claude/where-state"; SEC = int(os.environ.get("SEC", "19800")); HERE = os.path.dirname(os.path.abspath(__file__)); STATE = "state/where2.pkl"
CAP, LIQ, BAR, COOL, COST, STAKE, WAIT = 7800, 5e5, .015, 900, .004, .05, 1.0                       # секунд памяти; оборот; буря; пауза монеты; издержки; доля счёта; секунда на вход
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=20)); EX = ThreadPoolExecutor(10); NOTE = collections.Counter(); GO = [1]; lk = threading.Lock(); nx = [0.]; f = lambda x: float(x or 0); lg = lambda x: math.log(max(x, 1e-9))
VO = json.load(open(os.path.join(HERE, "voices.json"))); FN = VO["признаки"]; STAB = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "USDE", "USD1", "BTCDOM", "XAUT", "PAXG", "EUR"}
SN = ("рынок тянет всех", "шорты закрываются", "лонги закрываются", "взлёт без покупателей", "обвал без продавцов", "никого нет", "новые покупатели", "новые продавцы")
WHO = {(0, 1): "весь рынок: монета идёт за всеми", (0, -1): "весь рынок; дальше покупать придётся тем, кто шортил на панике и фиксирует прибыль", (1, 1): "шорты уже выкупили своё; кончатся они — покупать некому", (2, -1): "лонги продают вынужденно, а самые упрямые ещё сидят", (3, 1): "никто не вынужден: цену подняли без рыночных покупок", (4, -1): "никто не вынужден: цену опустили без рыночных продаж", (5, 1): "почти никого: цену сдвинула горстка сделок", (5, -1): "почти никого: цену сдвинула горстка сделок", (6, 1): "новые покупатели: они станут заперты, если рост встанет", (7, -1): "новые продавцы: они станут заперты, если падение встанет"}
def js(path, **p):
    for _ in range(3):
        with lk: z = max(0, nx[0]-time.time()); nx[0] = max(nx[0], time.time())+.05
        time.sleep(z)
        try:
            r = S.get(path if path.startswith("http") else f"{G}/{path}", params=p, timeout=12)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
            NOTE[f"ответ {r.status_code}"] += 1; time.sleep(2)
        except Exception as e: NOTE[type(e).__name__] += 1; time.sleep(.5)

# ───────────── органы чувств ─────────────
class Feed:
    KEYS = ("p", "ix", "oi", "b", "s", "k", "lu", "ll")                                          # середина, индекс, позиции; покупки и продажи в $, число сделок; ликвидации шортов и лонгов в $
    def __init__(z, coins, mult):
        z.N = coins; z.i = {c: k for k, c in enumerate(coins)}; z.mult = mult; n = len(coins); z.t0 = int(time.time())-CAP+600; z.A = {k: np.full((n, CAP), np.nan if k in ("p", "ix", "oi") else 0., np.float64 if k in ("p", "ix") else np.float32) for k in z.KEYS}; z.cur = np.full((3, n), np.nan); z.bid, z.ask, z.fr, z.vol, z.tr = (np.full(n, np.nan) for _ in range(5)); z.last = -1; z.cool = np.zeros(n); z.got = 0; z.seen = time.time(); z.mb = {}; z.h7 = {}; z.st = collections.defaultdict(dict); z.off = 0.; z.fire = []; z.heard = z.cand = None; z.born = z.tr0 = time.time()                                   # tr0: с какой секунды слышу сделки
    def j(z, t=None): return int(t or time.time())-z.t0
    def roll(z):
        if z.j() < CAP-120: return
        k = 600; z.t0 += k; z.last -= k
        for n, a in z.A.items(): a[:, :-k] = a[:, k:].copy(); a[:, -k:] = np.nan if n in ("p", "ix", "oi") else 0
    def tick(z):
        """закрыть секунду: в ней последнее известное"""
        z.roll(); j = z.j()
        if j-1 > z.last:
            for r, k in enumerate(("p", "ix", "oi")): z.A[k][:, max(z.last+1, 0):j] = z.cur[r][:, None]
            z.last = j-1
        return z.last
    def quote(z, c, b, a, ms):
        i = z.i.get(c)
        if i is None or b <= 0 or a <= 0: return
        z.bid[i], z.ask[i] = b, a; x = .5*(math.log(b)+math.log(a)); z.cur[0][i] = x; z.look(i, x, ms, a/b-1)
    def trade(z, c, size, px, t, ms):
        i = z.i.get(c); j = z.j(t)
        if i is None or px <= 0 or not size or not 0 <= j < CAP: return
        v = abs(size)*z.mult.get(c, 1.)*px; z.A["b" if size > 0 else "s"][i, j] += v; z.A["k"][i, j] += 1; z.tr[i] = math.log(px)
    def liq(z, c, size, px, t):
        i = z.i.get(c); j = z.j(t)
        if i is not None and 0 <= j < CAP: z.A["lu" if size > 0 else "ll"][i, j] += abs(size)*z.mult.get(c, 1.)*px    # размер > 0: выкупили шорт
    def ticker(z, x):
        i = z.i.get(x["contract"][:-5])
        if i is None: return
        if f(x.get("index_price")) > 0: z.cur[1][i] = math.log(f(x["index_price"]))
        if f(x.get("total_size")) > 0: z.cur[2][i] = f(x["total_size"])
        z.fr[i] = f(x.get("funding_rate")); z.vol[i] = f(x.get("volume_24h_quote"))
    def look(z, i, x, ms, spread):
        """проснуться: за 5 минут от 1,5%"""
        j = z.last-299
        if j < 0: return
        b = z.A["p"][i, j]
        if time.time()-z.born < 330 or not np.isfinite(z.cur[2][i]): return                       # первые пять минут только слушаю: сделок и позиций за прошлое ещё нет
        if abs(x-b) >= BAR and time.time()-z.cool[i] >= COOL and spread < .006 and abs(x-z.tr[i]) < .006: z.cool[i] = time.time(); z.fire.append((i, x-b, ms, time.time()))
def backfill(F, coins=None):
    """прошлое, которого не слышал: минуты за сутки, часы за неделю, позиции и толпа по 5 минут"""
    def one(c):
        m = js("candlesticks", contract=c+"_USDT", interval="1m", limit=1500) or []; h = js("candlesticks", contract=c+"_USDT", interval="1h", limit=169) or []; s = js("contract_stats", contract=c+"_USDT", interval="5m", limit=300) or []; return c, m, h, s
    for c, m, h, s in EX.map(one, coins or F.N):
        F.mb[c] = collections.OrderedDict((int(x["t"]), (f(x["c"]), f(x["h"]), f(x["l"]), f(x.get("sum")))) for x in m[:-1] if f(x["c"]) > 0); F.h7[c] = [(int(x["t"]), f(x["h"]), f(x["l"])) for x in h]; F.st[c].update({int(x["time"]): (f(x.get("open_interest")), f(x.get("lsr_account")), f(x.get("top_lsr_size"))) for x in s})
        i = F.i[c]
        for x in m[-125:-1]:                                                                     # чтобы буря была видна сразу, а не через пять минут
            a = F.j(int(x["t"])+60)
            if 0 <= a < CAP and f(x["c"]) > 0: q = F.A["p"][i, max(a-60, 0):a]; q[~np.isfinite(q)] = math.log(f(x["c"]))
def minute(F, now):
    """раз в минуту: своя минута в память суток"""
    m = int(now)//60*60-60; a = F.j(m)
    if a < 0: return
    P = np.exp(F.A["p"][:, a:a+60]); v = (F.A["b"][:, a:a+60]+F.A["s"][:, a:a+60]).sum(1)
    for i, c in enumerate(F.N):
        x = P[i][np.isfinite(P[i])]; M = F.mb.setdefault(c, collections.OrderedDict())
        if len(x): M[m] = (float(x[-1]), float(x.max()), float(x.min()), float(v[i]))
        while len(M) > 1500: M.popitem(last=False)
def stats(F):
    """раз в 5 минут: позиции и толпа биржи; заодно сверяю, все ли сделки услышал"""
    own = ex = bo = be = 0.
    for c, s in zip(F.N, EX.map(lambda c: js("contract_stats", contract=c+"_USDT", interval="5m", limit=3), F.N)):
        for x in s or []:
            t = int(x["time"]); F.st[c][t] = (f(x.get("open_interest")), f(x.get("lsr_account")), f(x.get("top_lsr_size"))); a = F.j(t)
            if t >= F.tr0+60 and t+300 <= time.time()-5 and 0 <= a and a+300 <= F.last: i = F.i[c]; z = F.mult.get(c, 1.)*float(np.exp(F.cur[0][i])); b_, s_ = float(F.A["b"][i, a:a+300].sum()), float(F.A["s"][i, a:a+300].sum()); own += b_+s_; bo += b_; ex += (f(x.get("long_taker_size"))+f(x.get("short_taker_size")))*z; be += f(x.get("long_taker_size"))*z
        for k in sorted(F.st[c])[:-320]: F.st[c].pop(k)
    if ex: F.heard = [round(own/ex, 3), round(bo/max(own, 1), 3), round(be/ex, 3)]

# ───────────── понять: те же признаки, что на истории ─────────────
def passport(F, i, now):
    c = F.N[i]; A = F.A; j = F.last; p = A["p"]; x0 = F.cur[0][i]; M = F.mb.get(c) or {}; t = int(now)
    def at(sec):
        """цена sec секунд назад: из секунд, а дальше из минут"""
        k = j+1-sec
        if k >= 0 and np.isfinite(p[i, k]): return float(p[i, k])
        b = (t-sec)//60*60-60
        for q in range(b, b-600, -60):
            if q in M: return math.log(M[q][0])
        return np.nan
    def su(k, a, b): u, w = max(j+1-a, 0), j+1-b; return float(A[k][i, u:w].sum()) if w > u else 0.
    full = lambda a: now-F.tr0 >= a; sh = lambda a, b: su("b", a, b)/max(su("b", a, b)+su("s", a, b), 1)
    K = sorted(M)[-1440:]; cl = np.log([M[k][0] for k in K]) if K else np.array([]); w = np.diff(cl[:-5:5]) if len(cl) > 100 else np.array([np.nan]); sg = float(np.sqrt(np.mean(w**2)))+1e-5; r5 = x0-at(300); v5 = su("b", 300, 0)+su("s", 300, 0); v60 = (su("b", 3900, 300)+su("s", 3900, 300))/12+1 if full(3900) else sum(M[k][3] for k in K[-65:-5])/12+1; d24 = sum(M[k][3] for k in K)+1
    with np.errstate(all="ignore"):
        q = F.cur[0]; R5 = q-p[:, j-299] if j >= 299 else np.full(len(q), np.nan); R60 = q-p[:, j-3599] if j >= 3599 else np.full(len(q), np.nan); ok = np.isfinite(R5); m5 = float(np.mean(np.clip(R5[ok], -.25, .25))) if ok.sum() > 20 else 0.; o6 = np.isfinite(R60); m60 = float(np.mean(np.clip(R60[o6], -.5, .5))) if o6.sum() > 20 else 0.
    st = F.st.get(c) or {}; KS = sorted(st); oi = F.cur[2][i]
    def oi_(sec):
        k = j+1-sec
        if k >= 0 and np.isfinite(A["oi"][i, k]): return float(A["oi"][i, k])
        z = [a for a in KS if a <= t-sec+150]; return st[z[-1]][0] if z and t-sec-z[-1] < 1200 else np.nan
    lo = lambda a, b: float(math.log(a/b)) if a > 0 and b > 0 and np.isfinite(a) and np.isfinite(b) else np.nan; cr = lambda n, sec: (lambda z: st[z[-1]][n] if z else np.nan)([a for a in KS if a <= t-sec]); ix = F.cur[1][i]; ix5 = A["ix"][i, j-299] if j >= 299 else np.nan; u = range(-1445, -5); hi = [M[k][1] for k in K[:-5]]; lw = [M[k][2] for k in K[:-5]]; H7 = [x for x in F.h7.get(c) or [] if x[0]+3600 <= t-300]; h1, l1 = (math.log(max(hi)), math.log(min(lw))) if hi else (np.nan, np.nan); h7, l7 = (max(math.log(max(x[1] for x in H7)), h1), min(math.log(min(x[2] for x in H7)), l1)) if H7 and hi else (np.nan, np.nan); bt = F.i.get("BTC"); n5, n60 = su("k", 300, 0), su("k", 3900, 300)
    V = {"ход1": x0-at(60), "ход5": r5, "ход15до": at(300)-at(1200), "ход60до": at(300)-at(3900), "ход240до": at(300)-at(14700), "ход1440до": at(300)-at(86100), "размах5": sg, "рынок5": m5, "рынок60": m60, "растут": float(np.mean(R5[ok] > 0)) if ok.any() else .5, "биткоин5": float(R5[bt]) if bt is not None else 0., "покупки1": sh(60, 0), "покупки5": sh(300, 0), "покупки60до": sh(3900, 300) if full(3900) else np.nan, "оборот5": lg(v5/v60), "оборот/сутки": lg(v5/d24), "крупность": lg((v5+1)/(n5+1))-lg((v60*12+1)/(n60+1)) if full(3900) else np.nan,
         "поз5": lo(oi, oi_(300)), "поз15": lo(oi, oi_(900)), "поз60": lo(oi, oi_(3600)), "поз1440": lo(oi, oi_(86000)), "лонги/шорты": lg(cr(1, 0)) if cr(1, 0) > 0 else np.nan, "лонги/шорты60": lo(cr(1, 0), cr(1, 3600)), "крупные60": lo(cr(2, 0), cr(2, 3600)), "премия": x0-ix, "премия5": (x0-ix)-(at(300)-ix5), "фандинг": F.fr[i], "верх1440": h1-x0, "низ1440": x0-l1, "верх7": h7-x0, "низ7": x0-l7,
         "ликв шортов": su("lu", 300, 0)/max(v5, 1), "ликв лонгов": su("ll", 300, 0)/max(v5, 1)}
    return {k: float(v) if np.isfinite(v) else None for k, v in V.items()}
def situation(V, d):
    g = lambda n: V[n] if V.get(n) is not None else float("nan"); ab = abs(g("ход5"))
    for i, m in enumerate((g("рынок5")*d >= ab/3, d > 0 and g("поз5") <= -.005, d < 0 and g("поз5") <= -.005, d > 0 and g("покупки5") <= .5, d < 0 and g("покупки5") >= .5, g("оборот5") < math.log(3), d > 0, d < 0)):
        if m: return i
SIGN = ("ход1", "ход5", "ход15до", "ход60до", "ход240до", "ход1440до", "рынок5", "рынок60", "биткоин5", "премия", "премия5", "фандинг"); CENT = ("покупки1", "покупки5", "покупки60до", "растут"); SWAP = {"верх1440": "низ1440", "низ1440": "верх1440", "верх7": "низ7", "низ7": "верх7"}
def vec(V, d):
    o = []
    for n in FN: x = V.get(SWAP.get(n, n) if d < 0 else n); o.append(np.nan if x is None else x*d if n in SIGN else (x-.5)*d if n in CENT else x)
    return np.array(o, float)
def decide(V, sit, d, c, B):
    """→ (сторона, шанс, голос, громкость) или «не знаю»"""
    for k, v in VO["голоса"].items():
        if v["ситуация"] != sit or v["ход"] != d: continue
        if v.get("вид") == "рынок":
            if V["рынок5"] is not None and V["рынок5"]*d >= v["порог"] and c in v["монеты"]: return v["сторона"], B.chance(k), k, abs(V["рынок5"])/v["порог"]
            continue
        p = float(np.nan_to_num(np.clip((vec(V, d)-np.array(v["m"]))/np.array(v["s"]), -4, 4))@np.array(v["w"]))+v["b"]
        if abs(p) >= v["c"] and np.sign(p)*d == v["сторона"]: return v["сторона"], B.chance(k), k, abs(p)/v["c"]
    return 0, None, None, None

# ───────────── решить, следить, учиться ─────────────
class Brain:
    def __init__(z): z.P = []; z.T = []; z.done = collections.deque(maxlen=4000); z.pas = collections.deque(maxlen=20000); z.acc = {"мозг": 100., "случайная": 100., "обратная": 100.}; z.by = {}; z.q = []; z.lat = collections.deque(maxlen=2000); z.start = int(time.time()); z.day = None; z.line = None; z.n = 0; z.side = {}
    def chance(z, k):
        """честный шанс голоса: история весит 100 случаев, дальше говорит жизнь (четверти часа, не монеты)"""
        v = VO["голоса"][k]; w = z.quarters(k); return round((100*v["верно"]+sum(w))/(100+len(w)), 3)
    def quarters(z, k):
        q = collections.defaultdict(list); [q[g["t"]//900].append(1. if g["верно"] else 0.) for g in z.done if g["голос"] == k]; return [sum(x)/len(x) for x in q.values()]
    def busy(z, c): return any(g["c"] == c for g in z.T)
def wake(F, B, i, r5, ms, seen, now):
    """от бури до решения"""
    c = F.N[i]; d = 1 if r5 > 0 else -1; V = passport(F, i, now); sit = situation(V, d); s, p, k, loud = decide(V, sit, d, c, B)
    if s and B.busy(c): s, p, k, loud = 0, None, None, None
    done = time.time(); x = dict(id=f"{c}-{int(now)}", c=c, t=int(now), d=d, ход=round(r5, 4), ситуация=sit, кто=WHO.get((sit, d), "—"), s=s, p=p, голос=k, громкость=round(loud, 2) if loud else None, x0=float(F.cur[0][i]), V={a: None if b is None else float(f"{b:.4g}") for a, b in V.items()}, мс=round(1e3*(done+F.off-ms/1e3)) if ms else None, счёт_мс=round(1e3*(done-seen), 1), сторона=B.side.get(c, 0)); B.P.append(x); B.n += 1
    if x["мс"] is not None and 0 <= x["мс"] < 60000: B.lat.append(x["мс"])
    if s:
        v = VO["голоса"][k]; g = dict(id=x["id"], c=c, t=int(now), d=d, s=s, p=p, голос=k, ситуация=sit, кто=x["кто"], после=done+WAIT, срок=v["срок"], тейк_=v["тейк"], стоп_=v["стоп"], oi0=F.cur[2][i], край=x["x0"]); B.T.append(g)
    return x
def vola(F, c): M = F.mb.get(c) or {}; K = sorted(M)[-1440:]; z = np.diff(np.log([M[k][0] for k in K[::5]])) if len(K) > 100 else np.array([np.nan]); return float(np.sqrt(np.mean(z**2)))
def enter(F, B, g, now):
    i = F.i.get(g["c"]); s = g["s"]
    if i is None or not np.isfinite(F.bid[i]): return
    px = F.ask[i] if s > 0 else F.bid[i]; g.update(px=float(px), t1=round(now, 1), тейк=float(px*(1+s*g["тейк_"])) if g["тейк_"] else None, стоп=float(px*(1-s*g["стоп_"])), T=now+60*g["срок"], худшее=0., ставка=float(np.nan_to_num(F.fr[i]))); v = vola(F, g["c"]); L = [c for c in F.N if c != g["c"] and abs(vola(F, c)/max(v, 1e-9)-1) <= .25 and np.isfinite(F.bid[F.i[c]])]; L = L or [c for c in F.N if c != g["c"] and np.isfinite(F.bid[F.i[c]])]
    if L: r = random.choice(L); q = F.i[r]; g["случ"] = [r, float(F.ask[q] if s > 0 else F.bid[q]), None]
def out(F, c, s, px, tp, sl, end, t, T):
    """цена выхода по настоящим заявкам или None"""
    i = F.i.get(c)
    if i is None or not np.isfinite(F.bid[i]): return None
    q = float(F.bid[i] if s > 0 else F.ask[i]); r = s*(q/px-1)
    if r <= -sl: return q, "стоп"
    if tp and r >= tp: return px*(1+s*tp), "тейк"
    if t >= T: return q, "срок"
def follow(F, B, now):
    """каждую секунду: вход, тейк, стоп, срок; жива ли причина"""
    for g in [g for g in B.T if "px" not in g and now >= g["после"]]:
        enter(F, B, g, now)
        if "px" not in g: B.T.remove(g)
    for g in list(B.T):
        if "px" not in g: continue
        i = F.i.get(g["c"]); s = g["s"]; r = g.get("случ")
        if r and r[2] is None:
            e = out(F, r[0], s, r[1], g["тейк_"], g["стоп_"], None, now, g["T"])
            if e: r[2] = round(s*(e[0]/r[1]-1)-COST, 5)
        if i is None:
            if now > g["T"]+600: B.T.remove(g)
            continue
        q = float(F.bid[i] if s > 0 else F.ask[i]); g["сейчас"] = q; g["худшее"] = round(min(g["худшее"], s*(q/g["px"]-1)), 5); oi = F.cur[2][i]
        if "сломалась" not in g and s < 0 and g["d"] > 0 and oi > g["oi0"]*1.02 and F.cur[0][i] > g["край"]+.005: g["сломалась"] = [int(now), q, "пришли новые покупатели: позиции растут вместе с ценой"]
        if "сломалась" not in g and s < 0 and g["d"] < 0 and F.cur[0][i] > g["край"]+.02: g["сломалась"] = [int(now), q, "падение отыграли"]
        e = out(F, g["c"], s, g["px"], g["тейк_"], g["стоп_"], None, now, g["T"])
        if e and (not r or r[2] is not None or e[1] != "срок" or now > g["T"]+5): close(B, g, e, now)
def close(B, g, e, now):
    fu = abs(g["ставка"])*(1 if g["s"]*g["ставка"] > 0 else -1)*(now-g["t1"])/28800; raw = g["s"]*(e[0]/g["px"]-1); g.update(выход=e[0], почему=e[1], t2=int(now), итог=round(raw-COST-fu, 5), обратная=round(-raw-COST+fu, 5), верно=int(raw > 0))
    if g.get("сломалась"): g["если_бы_вышел"] = round(g["s"]*(g["сломалась"][1]/g["px"]-1)-COST, 5)
    g["случайная"] = g["случ"][2] if g.get("случ") else None; B.T.remove(g); B.done.append({k: v for k, v in g.items() if k not in ("после", "край", "oi0")})
    for k, v in (("мозг", g["итог"]), ("обратная", g["обратная"]), ("случайная", g["случайная"])): B.acc[k] *= 1+STAKE*(v or 0)
def settle(F, B, now):
    """паспорта: куда ушла цена через 5, 15, 60 минут и 4 часа"""
    o = []
    for x in B.P:
        i = F.i.get(x["c"])
        for h in (5, 15, 60, 240):
            k = f"r{h}"
            if k not in x and now >= x["t"]+60*h:
                a = F.j(x["t"]+60*h); y = F.A["p"][i, a] if i is not None and 0 <= a <= F.last else np.nan; x[k] = round(float(y)-x["x0"], 5) if np.isfinite(y) and now-x["t"]-60*h < 1800 else None
        if "r240" in x: o.append(x)
    for x in o: B.P.remove(x); B.pas.append(x)
    return o
def table(B, since=0):
    """счёт по ситуациям: четверть часа — один случай"""
    Q = collections.defaultdict(lambda: collections.defaultdict(list)); o = []
    for x in list(B.pas)+B.P:
        if x["t"] >= since and x.get("r15") is not None: Q[x["ситуация"], x["d"]][x["t"]//900].append((x["r5"] or 0, x["r15"], x.get("r60")))
    for (s, d), q in sorted(Q.items()):
        m = [(np.mean([a[0] for a in v]), np.mean([a[1] for a in v]), np.mean([a[2] for a in v if a[2] is not None]) if any(a[2] is not None for a in v) else None) for v in q.values()]; y = [a[2] for a in m if a[2] is not None]; o.append(dict(ситуация=SN[s], ход=d, бурь=sum(map(len, q.values())), четвертей=len(m), вверх15=round(float(np.mean([a[1] > 0 for a in m])), 3), ср15=round(float(np.mean([a[1] for a in m])), 5), вверх60=round(float(np.mean([a > 0 for a in y])), 3) if y else None, ср60=round(float(np.mean(y)), 5) if y else None))
    return o
def exam(B):
    """доказал: 200 разных четвертей часа за 7 дней, верных больше, чем у случайной, деньги > 0 при t ≥ 2,5"""
    o = {}
    for k in VO["голоса"]:
        V = [g for g in B.done if g["голос"] == k]; q = collections.defaultdict(list); [q[g["t"]//900].append(g) for g in V]; D = collections.defaultdict(list); [D[a//96].append(float(np.mean([g["итог"] for g in v]))) for a, v in q.items()]; m = [x for v in D.values() for x in v]; n = len(m); a = sum(m)/n if n else 0.; se = math.sqrt(sum(sum(x-a for x in v)**2 for v in D.values()))/n if n else 0.; rw = [g["случайная"] for g in V if g.get("случайная") is not None]; w = [float(np.mean([g["верно"] for g in v])) for v in q.values()]; t = a/se if se > 0 else 0.
        o[k] = dict(четвертей=n, суток=len(D), сделок=len(V), верно=round(sum(w)/n, 3) if n else None, обещал=round(sum(g["p"] for g in V)/len(V), 3) if V else None, остаток=round(a, 5), t=round(t, 1), случайная=round(sum(rw)/len(rw), 5) if rw else None, случ_в_плюсе=round(sum(x > 0 for x in rw)/len(rw), 3) if rw else None, доказан=bool(n >= 200 and len(D) >= 7 and a > 0 and t >= 2.5 and rw and a > sum(rw)/len(rw) and sum(w)/n > .5+.5/math.sqrt(n)))
    return o
def night(B, now):
    """раз в сутки: чем «ушла вверх» отличалась от «ушла вниз» внутри ситуации; один вопрос; строка дня"""
    day = int(now)//86400
    if B.day is None: B.day = day
    if day == B.day or now % 86400 < 600: return None
    B.day = day; X = [x for x in list(B.pas)+B.P if x.get("r15")]; best = None; Y = [x for x in X if x["t"] >= now-3*86400]
    for key in {(x["ситуация"], x["d"]) for x in Y}:
        Z = [x for x in Y if (x["ситуация"], x["d"]) == key]
        if len({x["t"]//900 for x in Z}) < 40: continue
        for n in Z[0]["V"]:
            a = [x["V"][n] for x in Z if x["r15"] > 0 and x["V"].get(n) is not None]; b = [x["V"][n] for x in Z if x["r15"] < 0 and x["V"].get(n) is not None]
            if min(len(a), len(b)) < 15: continue
            u = np.argsort(np.argsort(a+b))+1; U = (u[:len(a)].sum()-len(a)*(len(a)+1)/2)/(len(a)*len(b)); t = (U-.5)/math.sqrt((len(a)+len(b)+1)/(12*len(a)*len(b)))
            if abs(t) > 2.5 and (best is None or abs(t) > abs(best["сила"])) and not any(q["признак"] == n and q["ситуация"] == key[0] and q["ход"] == key[1] for q in B.q): best = dict(t=int(now), ситуация=key[0], ход=key[1], признак=n, порог=float(np.median(a+b)), вверх_если="больше" if t > 0 else "меньше", сила=round(float(t), 1))
    if best: B.q = (B.q+[best])[-40:]
    T = table(B, now-86400); E = [g for g in B.done if g["t2"] >= now-86400]; top = max(T, key=lambda r: r["четвертей"]) if T else None; hit = [r for r in T if r["четвертей"] >= 8]; good = max(hit, key=lambda r: abs(r["вверх15"]-.5)) if hit else None; miss = collections.Counter(g["голос"] for g in E if not g["верно"]).most_common(1); right = collections.Counter(g["голос"] for g in E if g["верно"]).most_common(1)
    B.line = dict(день=time.strftime("%Y-%m-%d", time.gmtime(now-3600)), главная=top and [top["ситуация"], top["ход"], top["бурь"]], видно=good and [good["ситуация"], good["ход"], good["вверх15"], good["четвертей"]], сделок=len(E), верно=sum(g["верно"] for g in E), прав=right and VO["голоса"][right[0][0]]["имя"] or None, обманулся=miss and VO["голоса"][miss[0][0]]["имя"] or None, итог=round(sum(g["итог"] for g in E)/len(E), 5) if E else None, вопрос=best); return B.line
def answers(B):
    """мысли ночи считаю только на бурях после их рождения"""
    o = []
    for q in B.q[-8:]:
        Z = [x for x in list(B.pas)+B.P if x["t"] > q["t"] and x.get("r15") and (x["ситуация"], x["d"]) == (q["ситуация"], q["ход"]) and x["V"].get(q["признак"]) is not None]; h = collections.defaultdict(list)
        for x in Z: u = (x["V"][q["признак"]] > q["порог"]) == (q["вверх_если"] == "больше"); h[x["t"]//900].append((1. if u else -1.)*x["r15"])
        m = [float(np.mean(v)) for v in h.values()]; n = len(m); o.append(dict(q, имя=SN[q["ситуация"]], четвертей=n, верно=round(sum(x > 0 for x in m)/n, 3) if n else None, ход15=round(sum(m)/n, 5) if n else None))
    return o
def view(F, B, now):
    L = sorted(B.lat); j = F.last; Q = lambda c: F.cur[0][F.i[c]] if c in F.i else np.nan; S_ = [dict({k: x[k] for k in ("id", "c", "t", "d", "ход", "кто", "s", "p", "голос", "мс")}, ситуация=SN[x["ситуация"]], сейчас=round(float(Q(x["c"])-x["x0"]), 4) if np.isfinite(Q(x["c"])) else None) for x in sorted(B.P, key=lambda x: -x["t"])[:25]]; pub = lambda g: {k: v for k, v in g.items() if k not in ("после", "край", "oi0", "тейк_", "стоп_")} | {"имя": VO["голоса"][g["голос"]]["имя"], "отменит": VO["голоса"][g["голос"]]["отменит"]}
    return dict(t=int(now), начало=B.start, монет=len(F.N), бурь=B.n, сутки=sum(x["t"] > now-86400 for x in list(B.pas)+B.P), задержка=dict(медиана=L[len(L)//2], худшие=L[int(.95*(len(L)-1))], n=len(L)) if L else None, бури=S_, открытые=[pub(g) for g in B.T if "px" in g][::-1][:30], закрытые=[pub(g) for g in list(B.done)[-40:]][::-1], ситуации=table(B), экзамен={k: dict(v, имя=VO["голоса"][k]["имя"], сторона=VO["голоса"][k]["сторона"], история=VO["голоса"][k]["история"]) for k, v in exam(B).items()}, счета={k: round(v, 3) for k, v in B.acc.items()}, сторона=rival(B), вопросы=answers(B), день=B.line, сбои=dict(NOTE), пульс=F.got, проверка=health(B), услышал=F.heard, свечи=F.cand)
def health(B):
    """органы чувств целы? доля пустых и середина каждого признака на последних 300 бурях (в ветке записи, на страницу не идёт)"""
    X = (list(B.pas)+B.P)[-300:]; o = {}
    for n in (X[0]["V"] if X else ()): v = [x["V"].get(n) for x in X]; w = sorted(a for a in v if a is not None); o[n] = [round(1-len(w)/len(v), 2), float(f"{w[len(w)//2]:.3g}") if w else None]
    return o
def rival(B):
    """голос «сторона» на тех же бурях: куда показывал и что вышло за 5 минут"""
    q = collections.defaultdict(list); [q[x["t"]//900].append(x["сторона"]*x["r5"]) for x in list(B.pas)+B.P if x.get("сторона") and x.get("r5")]; m = [float(np.mean(v)) for v in q.values()]; return dict(четвертей=len(m), верно=round(sum(x > 0 for x in m)/len(m), 3), ход5=round(sum(m)/len(m), 5)) if m else None

# ───────────── жизнь ─────────────
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
def post(o):
    sh("mkdir -p /tmp/st"); open("/tmp/st/where.json", "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False, default=float).replace("NaN", "null")); t = sh("rm -f /tmp/st/ix; GIT_INDEX_FILE=/tmp/st/ix git update-index --add --cacheinfo 100644,$(git hash-object -w /tmp/st/where.json),where.json && GIT_INDEX_FILE=/tmp/st/ix git write-tree").stdout.strip(); c = sh(f"git commit-tree {t} -m 'куда'").stdout.strip(); NOTE["запись не ушла"] += sh(f"git push -q -f origin {c}:refs/heads/{ST}").returncode != 0
def save(F, B): os.makedirs("state", exist_ok=True); pickle.dump(dict(B=B.__dict__, N=F.N, t0=F.t0, A=F.A, last=F.last, tr0=F.tr0), open(STATE+".n", "wb")); os.replace(STATE+".n", STATE)
def journal(X, D):
    if not X and not D: return
    os.makedirs("log", exist_ok=True); n = f"{time.strftime('%Y-%m-%d', time.gmtime())}_{os.environ.get('GITHUB_RUN_ID', '0')}-{os.environ.get('PART', 'p0')}"
    for k, v in (("паспорта", X), ("сделки", D)):
        if v: open(f"log/{n}_{'pass' if k == 'паспорта' else 'deal'}.jsonl", "a", encoding="utf-8").writelines(json.dumps(x, ensure_ascii=False, default=float)+"\n" for x in v)
    sh("git add log; git commit -qm 'куда: паспорта бурь'")
    for _ in range(4):
        if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
        sh("git rebase --abort"); time.sleep(3)
def clock():
    o = []
    for _ in range(5): a = time.time(); r = js("https://api.gateio.ws/api/v4/spot/time"); b = time.time(); r and o.append((b-a, r["server_time"]/1e3-(a+b)/2))
    return min(o)[1] if o else 0.
def universe():
    C = {x["name"][:-5]: f(x.get("quanto_multiplier")) or 1. for x in js("contracts") or [] if x["name"].endswith("_USDT") and not x.get("contract_type") and not x.get("in_delisting")}; T = {x["contract"][:-5]: f(x.get("volume_24h_quote")) for x in js("tickers") or []}; return sorted(c for c in C if c not in STAB and (T.get(c, 0) >= LIQ or c in ("BTC", "ETH"))), C
def handle(F, m):
    ch, R = m.get("channel"), m.get("result")
    if m.get("event") == "subscribe": NOTE["отказ "+str(ch)] += bool(m.get("error")); return
    if m.get("event") not in ("update", "all") or not R: return
    F.got += 1; F.seen = time.time()
    if ch == "futures.book_ticker": F.quote(R["s"][:-5], f(R.get("b")), f(R.get("a")), R.get("t"))
    elif ch == "futures.trades":
        for x in R: F.trade(x["contract"][:-5], f(x["size"]), f(x["price"]), f(x.get("create_time_ms") or x["create_time"]*1e3)/1e3, 0)
    elif ch == "futures.tickers": [F.ticker(x) for x in R]
    elif ch == "futures.public_liquidates":
        for x in R if isinstance(R, list) else [R]: F.liq(x["contract"][:-5], f(x["size"]), f(x["price"]), f(x.get("time_ms") or x["time"])/(1e3 if f(x.get("time_ms") or x["time"]) > 1e11 else 1))
async def listen(F, B):
    import websockets
    while GO[0]:
        try:
            async with websockets.connect(WS, ping_interval=15, max_size=None, open_timeout=20, max_queue=None) as w:
                C = [c+"_USDT" for c in F.N]
                for ch in ("futures.book_ticker", "futures.trades", "futures.tickers"):
                    for k in range(0, len(C), 30): await w.send(json.dumps({"time": int(time.time()), "channel": ch, "event": "subscribe", "payload": C[k:k+30]}))
                await w.send(json.dumps({"time": int(time.time()), "channel": "futures.public_liquidates", "event": "subscribe", "payload": ["!all"]}))
                while GO[0]:
                    handle(F, loads(await asyncio.wait_for(w.recv(), 40)))
                    while F.fire:
                        i, r, ms, seen = F.fire.pop(0)
                        try: x = wake(F, B, i, r, ms, seen, time.time()); print(time.strftime("%H:%M:%S", time.gmtime()), x["c"], f"{100*r:+.1f}%", SN[x["ситуация"]], {1: "ВВЕРХ", -1: "ВНИЗ", 0: "не знаю"}[x["s"]], x["p"] or "", f"{x['мс']} мс", flush=True)
                        except Exception as e: NOTE["решение "+type(e).__name__] += 1; print("решение:", repr(e)[:200], flush=True)
        except Exception as e: NOTE["поток оборвался"] += 1; print("поток:", repr(e)[:120], flush=True); await asyncio.sleep(2)
def candles_match(F):
    """оборот минут: свой против биржи"""
    a = b = 0.
    for c in ("BTC", "ETH", "SOL", "DOGE", "XRP"):
        if c in F.i:
            for x in js("candlesticks", contract=c+"_USDT", interval="1m", limit=6) or []:
                j = F.j(int(x["t"]))
                if int(x["t"]) >= F.tr0+60 and 0 <= j and j+60 <= F.last-3: i = F.i[c]; a += float((F.A["b"][i, j:j+60]+F.A["s"][i, j:j+60]).sum()); b += f(x.get("sum"))
    if b: F.cand = round(a/b, 3)
def rivals(B):
    """голос «сторона» соседней службы «Сейчас»: 5 минут"""
    sh("git fetch -q --depth 1 origin claude/now-state"); r = sh("git show FETCH_HEAD:now.json").stdout
    try: B.side = {g["c"]: g["s"] for g in json.loads(r)["сейчас"] if g["г"] == "сторона" and g["h"] == 5 and time.time()-g["t"] < 300}
    except Exception: NOTE["«сторона» не прочитана"] += 1
async def live(F, B, end):
    L = asyncio.get_running_loop(); m = int(time.time())//60; n5 = m//5; tp = tj = time.time(); nd = B.done[-1]["t2"] if B.done else 0; X = []; busy = set()
    def bg(k, fn, *a):
        if k not in busy: busy.add(k); L.run_in_executor(EX2, lambda: (run_(fn, *a), busy.discard(k)))
    while time.time() < end and GO[0]:
        await asyncio.sleep(max(.05, 1.02-time.time() % 1)); now = time.time(); F.tick()
        try:
            follow(F, B, now)
            if int(now)//60 != m:
                m = int(now)//60; minute(F, now); X += settle(F, B, now); night(B, now); bg("сторона", rivals, B)
                if m//5 != n5: n5 = m//5; bg("позиции", stats, F); bg("свечи", candles_match, F)
                if now-tp > 55: tp = now; o = view(F, B, now); bg("запись", post, o)
                if m % 5 == 0: save(F, B)
                if m % 15 == 0: print(time.strftime("%H:%M", time.gmtime()), "бурь", B.n, "паспортов", len(B.pas), "сделок открыто", len(B.T), "закрыто", len(B.done), "сообщений", F.got, dict(NOTE), flush=True)
                if now-tj > 3600: tj = now; D = [g for g in B.done if g["t2"] > nd]; nd = max([nd]+[g["t2"] for g in D]); bg("журнал", journal, X, D); X = []; save(F, B); F.off = await L.run_in_executor(EX2, clock)
            if now-F.seen > 90: NOTE["тишина в потоке"] += 1; F.seen = now
        except Exception as e: NOTE["секунда "+type(e).__name__] += 1; print("секунда:", repr(e)[:200], flush=True)
    GO[0] = 0; D = [g for g in B.done if g["t2"] > nd]; save(F, B); journal(X, D); post(view(F, B, time.time()))
EX2 = ThreadPoolExecutor(4)
GL = threading.Lock()                                                                             # git один на всех
def run_(fn, *a):
    try:
        if fn is stats: return fn(*a)
        with GL: fn(*a)
    except Exception as e: NOTE["фон "+type(e).__name__] += 1; print("фон:", repr(e)[:200], flush=True)
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time()+SEC; B = Brain(); old = None
    signal.signal(signal.SIGTERM, lambda *a: GO.__setitem__(0, 0)); signal.signal(signal.SIGINT, lambda *a: GO.__setitem__(0, 0))
    try: old = pickle.load(open(STATE, "rb")); B.__dict__.update(old["B"]); print("продолжаю: бурь", B.n, "сделок", len(B.done))
    except Exception as e: print("с нуля:", repr(e)[:80])
    N, mult = universe(); N = sorted(set(N) | {g["c"] for g in B.T if g["c"] in mult} | {x["c"] for x in B.P if x["c"] in mult}); F = Feed(N, mult); F.off = clock(); print("монет", len(N), "часы", round(F.off, 3), flush=True)
    if old:
        k = F.t0-old["t0"]
        for c in N:
            if c in old["N"] and 0 <= k < CAP:
                a, b = F.i[c], old["N"].index(c)
                for n in Feed.KEYS: v = old["A"][n][b, k:]; v = v[:max(old["last"]+1-k, 0)]; F.A[n][a, :len(v)] = v
        if 0 <= k < CAP and F.j()+k-old["last"] < 120: F.born, F.tr0 = 0, old.get("tr0", F.tr0)                                # перерыв меньше двух минут: слух не терял
    backfill(F); rivals(B); F.last = F.j()-1; print("готов за", round(time.time()-end+SEC), "с", flush=True)
    async def go(): t = asyncio.create_task(listen(F, B)); await live(F, B, end); t.cancel()
    asyncio.run(go())
if __name__ == "__main__": main()
