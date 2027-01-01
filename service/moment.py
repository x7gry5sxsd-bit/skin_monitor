"""СЕЙЧАС В МОМЕНТЕ. Каждую минуту весь рынок Gate: какая монета в буре, что у неё меняется прямо сейчас, какая константа включилась, вверх, вниз или ждём. Бумага, открытые данные, без ключей, без ИИ, без сделок.
Решение — только на событии «откат»: волна отдала четверть. Мнение меняет сломанная причина, а не дёрнувшаяся цена. Учится на исходах, старое забывает. Правила — PREREG_MOMENT.md, разделы 3–4."""
import collections, json, math, os, pickle, random, signal, subprocess, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mcore as C
G = "https://api.gateio.ws/api/v4/futures/usdt"; BR, ST = "claude/moment-live", "claude/moment-state"; SEC = int(os.environ.get("SEC", "19800")); STATE = "state/moment.pkl"; HERE = os.path.dirname(os.path.abspath(__file__)); B0 = json.load(open(os.path.join(HERE, "brain.json")))
NL, COST, LIQ, KEEP, MAXS, STAKE = 1700, .004, 3e6, 4000, 45, .02                                 # минут в памяти монеты; издержки; оборот; событий; бурь за круг; доля счёта на бумаге
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=20)); EX = ThreadPoolExecutor(12); NOTE = collections.Counter(); GO = [1]; f = lambda x: float(x or 0); lock = threading.Lock(); gate_n = [0.]
STAB = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "USDE", "USD1", "BTCDOM", "XAUT", "PAXG", "EUR"}
def js(path, **p):
    for k in range(3):
        with lock: z = max(0, gate_n[0]-time.time()); gate_n[0] = max(gate_n[0], time.time())+.055
        time.sleep(z)
        try:
            r = S.get(f"{G}/{path}", params=p, timeout=12)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
            NOTE[f"ответ {r.status_code}"] += 1; time.sleep(2 if r.status_code == 429 else .5)
        except Exception as e: NOTE[type(e).__name__] += 1; time.sleep(.5)
    return None
# ───────────── рынок ─────────────
class Market:
    def __init__(z): z.P = {}; z.mk = {}; z.br = {}; z.T = {}; z.sg = {}; z.world = {}; z.no = set(); z.tn = 0; z.K = {}; z.D = collections.defaultdict(dict); z.hz = 0
    def names(z):
        d = js("contracts") or []; z.no = {x["name"][:-5] for x in d if x.get("contract_type") or x.get("in_delisting")}; z.mult = {x["name"][:-5]: f(x.get("quanto_multiplier")) or 1. for x in d}; z.tn = time.time()
    def tick(z, now):
        """раз в минуту: середины всех монет → ход рынка и доля растущих"""
        if now-z.tn > 6*3600: z.names()
        d = js("tickers")
        if not d: return False
        m = int(now)//60*60; z.T = {}
        for x in d:
            c = x["contract"][:-5]; b, a = f(x.get("highest_bid")), f(x.get("lowest_ask"))
            if c in z.no or c in STAB or not x["contract"].endswith("_USDT") or b <= 0 or a <= 0: continue
            z.T[c] = (b, a, f(x.get("volume_24h_quote")), f(x.get("funding_rate"))); z.P.setdefault(c, {})[m] = math.log((a*b)**.5)
        L = z.liquid(); r, u = [], []
        for c in L:
            p = z.P[c]
            if m-60 in p: r.append(min(max(p[m]-p[m-60], -.05), .05))
            if m-300 in p: u.append(p[m] > p[m-300])
        last = max(z.mk) if z.mk else None; z.mk[m] = (z.mk[last] if last else 0.)+(float(np.mean(r)) if len(r) > 40 else 0.); z.br[m] = float(np.mean(u)) if len(u) > 40 else .5
        for v in (*z.P.values(), z.mk, z.br):
            for k in [k for k in v if k < m-NL*60]: v.pop(k)
        return True
    def liquid(z): return [c for c, v in z.T.items() if v[2] >= LIQ]
    def warm(z, now):
        """первый запуск: минуты за 3 часа, чтобы не ждать"""
        m = int(now)//60*60; L = z.liquid(); q = list(EX.map(lambda c: js("candlesticks", contract=c+"_USDT", interval="1m", limit=200), L))
        for c, k in zip(L, q):
            for x in k or []:
                if int(x["t"])+60 <= m: z.P[c].setdefault(int(x["t"])+60, math.log(f(x["c"])))
        for i in range(190, 0, -1):
            t = m-i*60; r = [z.P[c][t]-z.P[c][t-60] for c in L if t in z.P[c] and t-60 in z.P[c]]; u = [z.P[c][t] > z.P[c][t-300] for c in L if t in z.P[c] and t-300 in z.P[c]]; z.mk[t] = z.mk.get(t-60, 0.)+(float(np.mean(np.clip(r, -.05, .05))) if len(r) > 40 else 0.); z.br[t] = float(np.mean(u)) if len(u) > 40 else .5
        z.mk[m] = z.mk.get(m-60, 0.)
    def hours(z, now):
        """раз в 6 часов: обычный часовой ход за неделю и доля хора за 30 суток"""
        if now-z.hz < 6*3600: return
        z.hz = now; L = [c for c in z.liquid()]; K = dict(zip(L, EX.map(lambda c: js("candlesticks", contract=c+"_USDT", interval="1h", limit=170), L))); K4 = dict(zip(L, EX.map(lambda c: js("candlesticks", contract=c+"_USDT", interval="4h", limit=181), L))); ref = [{int(x["t"]): math.log(f(x["c"])) for x in K4.get(c) or []} for c in ("BTC", "ETH")]
        for c in L:
            h = [math.log(f(x["c"])) for x in (K.get(c) or [])[:-3]]
            if len(h) > 24: z.sg[c] = math.sqrt(np.mean(np.diff(h)**2))
            v = {int(x["t"]): math.log(f(x["c"])) for x in K4.get(c) or []}; t = sorted(set(v) & set(ref[0]) & set(ref[1]))
            if len(t) > 150: y = np.diff([v[k] for k in t]); m = (np.diff([ref[0][k] for k in t])+np.diff([ref[1][k] for k in t]))/2; be = np.cov(y, m)[0, 1]/max(m.var(), 1e-12); se = max(y.var()-be**2*m.var(), 1e-12); k = be**2*1e-4; z.world[c] = "хор" if k/(k+se) >= .5 else "солист" if k/(k+se) < .25 else "подпевает"
    def near(z, now):
        """кто похож на бурю по минутным серединам"""
        m = int(now)//60*60; o = []
        for c in z.liquid():
            p = [v for k, v in z.P[c].items() if k > m-7200]
            if len(p) > 20 and c in z.sg: R = max(p)-min(p); 
            else: continue
            if R >= .034 and R >= 2.6*z.sg[c]: o.append((R/z.sg[c], c))
        return [c for _, c in sorted(o, reverse=True)[:MAXS]]
    def load(z, c, now):
        """минутные свечи, 5-минутная статистика и стакан монеты"""
        m = int(now)//60*60; K = z.K.setdefault(c, {"k": {}, "s": {}, "t": 0}); first = now-K["t"] > 1800; k = js("candlesticks", contract=c+"_USDT", interval="1m", limit=1690 if first else 40) or []; s = js("contract_stats", contract=c+"_USDT", interval="5m", limit=100 if not first else 100, **({"from": m-NL*60} if first else {})) or []
        if first: s += js("contract_stats", contract=c+"_USDT", interval="5m", limit=100, **{"from": m-490*60}) or []
        b = js("order_book", contract=c+"_USDT", limit=100)
        for x in k:
            if int(x["t"])+60 <= now: K["k"][int(x["t"])] = (f(x["h"]), f(x["l"]), f(x["c"]), f(x["sum"]))
        for x in s: K["s"][int(x["time"])] = x
        if b and b.get("bids") and b.get("asks"): mid = (f(b["bids"][0]["p"])+f(b["asks"][0]["p"]))/2; u = z.mult.get(c, 1.); z.D[c][m-60] = (sum(f(x["p"])*f(x["s"])*u for x in b["asks"] if f(x["p"]) <= mid*1.01), sum(f(x["p"])*f(x["s"])*u for x in b["bids"] if f(x["p"]) >= mid*.99))
        for v in (K["k"], K["s"], z.D[c]):
            for q in [q for q in v if q < m-NL*60]: v.pop(q)
        K["t"] = now; return len(K["k"]) > 130
    def arrays(z, c, now):
        """→ массивы, как на истории; последняя минута — только что закрытая"""
        K = z.K[c]; e = int(now)//60*60; N = NL-(-(e//60) % 5) if False else NL; t0 = (e-N*60)//300*300; N = (e-t0)//60; X = np.full((6, N), np.nan); N5 = N//5+1
        for t, v in K["k"].items():
            i = (t-t0)//60
            if 0 <= i < N: X[0, i], X[1, i], X[2, i], X[3, i] = math.log(v[0]) if v[0] > 0 else np.nan, math.log(v[1]) if v[1] > 0 else np.nan, math.log(v[2]) if v[2] > 0 else np.nan, v[3]
        m = np.full((3, N5), np.nan); A = np.full((9, N5), np.nan)
        for t, x in K["s"].items():
            i = (t-t0)//300
            if 0 <= i < N5:
                A[:, i] = [f(x.get(k)) for k in ("long_liq_usd", "short_liq_usd", "open_interest_usd", "lsr_account", "top_lsr_size", "long_taker_size", "short_taker_size", "long_users", "short_users")]; a, b = A[5, i], A[6, i]
                if a+b > 0: X[5, i*5:i*5+5] = X[3, i*5:i*5+5]*a/(a+b)
                if i+1 < N5 and t+300 <= now: m[:, i+1] = f(x.get("open_interest")) or np.nan, A[3, i] or np.nan, A[4, i] or np.nan
        g = lambda D, fill: np.array([D.get(t0+(i+1)*60, np.nan) for i in range(N)]); mk = g(z.mk, 0); br = g(z.br, .5); p = z.P.get("BTC", {}); bt = g(p, 0)
        def ff(v):
            i = np.where(np.isfinite(v), np.arange(len(v)), 0); np.maximum.accumulate(i, out=i); v = v[i]; k = np.where(np.isfinite(v))[0]; v[:k[0] if len(k) else len(v)] = v[k[0]] if len(k) else 0.; return v
        D = z.D[c]; dep = lambda j, a, b: float(np.nanmean([D[t0+i*60][j] for i in range(max(a, 0), max(b, 1)) if t0+i*60 in D] or [np.nan])); N5 = N//5; return X, ff(mk), ff(bt), ff(br), m[:, :max(N5, 1)], A[:, :max(N5, 1)], dep, N, t0
# ───────────── мозг ─────────────
class Brain:
    """Монетка по расстояниям плюс голоса изменений. Голос «больше обычного / меньше обычного» учит только поправку сверх монетки; старое весит вдвое меньше через H суток; ошибается — доверие падает само."""
    def __init__(z, d):
        b = B0[str(d)]; z.n = b["имена"]; z.H = b["H"]; z.lam = b["lam"]; z.med = np.array(b["медианы"], float); z.A = np.array(b["A"], float); z.b = np.array(b["b"], float); z.day = None; z.new = []; z.xs = collections.deque(maxlen=6000); z.tr = collections.deque(maxlen=3000); z.trust = .5; z.fit()
    def fit(z): L = np.full(len(z.b), z.lam*.24); L[-1] = 20*.24; u = z.b/(np.diag(z.A)+L); k = float(u@z.b)/max(float(u@z.A@u), 1e-9); z.w = u*min(max(k, 0.), 1.)
    def vec(z, F): return np.array([F.get(n, np.nan) for n in z.n], float)
    def vote(z, x): return np.append(np.where(np.isfinite(x), np.where(x > z.med, 1., -1.), 0.), 1.)
    def ask(z, x, q):
        """→ (шанс разворота с доверием, шанс без доверия, голоса)"""
        v = z.vote(x); s = float(v@z.w); l = math.log(q/(1-q)); g = lambda a: 1/(1+math.exp(-max(-20, min(20, a)))); return g(l+z.trust*s), g(l+s), v
    def learn(z, x, v, q, raw, y, t): z.new.append((np.asarray(v, float), q, float(y))); z.xs.append((t, np.asarray(x, float))); z.tr.append((t, raw-q, y-q))
    def night(z, now, days=1.):
        """ночью прошлое слабеет, день добавляется, медианы и доверие пересчитываются"""
        dec = .5**(days/z.H); z.A *= dec; z.b *= dec
        for v, q, y in z.new: z.A += np.outer(v, v)*q*(1-q); z.b += v*(y-q)
        n = len(z.new); z.new = []; z.fit(); X = [x for t, x in z.xs if t > now-30*86400]
        if len(X) >= 300: m = np.nanmedian(np.array(X), 0); z.med = np.where(np.isfinite(m), m, z.med)
        T = [(a, b) for t, a, b in z.tr if t > now-7*86400]; c = 400*.015**2; z.trust = min(1., max(0., (.5*c+sum(a*b for a, b in T))/(c+sum(a*a for a, _ in T)))); return n
SAY = json.load(open(os.path.join(HERE, "words.json")))                                           # имя признака → (слова, когда больше; слова, когда меньше)
def words(n, v): return SAY.get(n, [n+": больше обычного", n+": меньше обычного"])[0 if v > 0 else 1]
def reasons(B, v, side, k=3):
    """какие изменения сильнее всех тянут в сторону решения: side 1 — разворот, −1 — дальше"""
    o = [i for i in np.argsort(-(v*B.w*side)) if i < len(B.n)]; return [(B.n[i], float(v[i]), round(float(v[i]*B.w[i]), 3)) for i in o[:k] if v[i]*B.w[i]*side > 0 and i < len(B.n)]
def consts(c, d, X, m, e, b, R, sg, mk, hour, world):
    """какие законы включились прямо сейчас"""
    o = []; q = np.nan_to_num(X[3]); v = q[max(e-5, 0):e+1].mean()/max(np.median(q[max(e-120, 0):max(e-20, 1)]), 1)
    if v >= 3: o.append(f"сдача громкая: у крайней точки оборот в {v:.0f} раз больше обычного".replace(".", ","))
    L = np.log(m[1]); k, j = (e+1)//5, b//5
    if 0 <= j < k < len(L) and np.isfinite(L[k]-L[j]) and d*(L[k]-L[j]) < -.02: o.append("толпа против цены: пока цена шла " + ("вверх, лонгов к шортам стало меньше" if d > 0 else "вниз, лонгов к шортам стало больше"))
    P = np.log(np.where(m[0] > 0, m[0], np.nan))
    if d < 0 and 0 <= j < k < len(P) and P[k]-P[j] < -.03: o.append(f"волна вниз сжигает позиции: их уже меньше на {100*(1-math.exp(P[k]-P[j])):.0f}%")
    a = d*(mk[e]-mk[b])/R
    if a > .35: o.append(f"ходят вместе: {100*min(a, 1):.0f}% волны сделал весь рынок")
    o.append("буря тянет бурю: следующий час обычно вдвое беспокойнее спокойного, сила падает вдвое за 45 минут")
    if hour in (0, 1, 13, 14, 15, 16): o.append("час, когда рынок качает сильнее")
    return o[:3]
# ───────────── круг ─────────────
M = Market(); B = {}; Z = dict(open=[], done=[], seen={}, view=[], start=int(time.time()), days={}, q=[], n=0, acc={"мозг": 100., "случайная": 100., "обратная": 100.}, btc0=None)
def coin(px, край, R, d):
    """монетка по расстояниям: шанс сначала дойти до половины волны, а не до крайней точки"""
    hw = .5*R; l = d*(math.log(край)-math.log(px)); return min(max(l/hw, .02), .98)
def expect(p, q, R): hw = .5*R; W, L = hw*(1-q), hw*q; return p*W-(1-p)*L-COST, (1-p)*L-p*W-COST
def event(c, now, e, d, R, F, t0, край):
    """откат случился: признаки запоминаю, решение — на следующем круге по цене, которую дадут"""
    return dict(id=f"{c}-{int(now)//60}", c=c, t=int(now), d=d, R=round(R, 4), x=[None if not np.isfinite(v) else round(float(v), 5) for v in B[d].vec(F)], точка=t0+e*60, край=край, мир=M.world.get(c), рынок=None if not np.isfinite(F["рынок за волну/волна"]) else round(float(F["рынок за волну/волна"]), 3), ждёт=1)
def start(g, now):
    """через минуту: монетка от настоящей цены, голоса, решение"""
    x = M.T.get(g["c"]); d = g["d"]
    if not x: return False
    mid = (x[0]*x[1])**.5; q = coin(mid, g["край"], g["R"], d)
    if q <= .02 or q >= .98: return False                                                # уже дошла до границы: решать нечего
    g["xs"] = g.pop("x"); p, raw, v = B[d].ask(np.array([np.nan if a is None else a for a in g["xs"]], float), q); a1, a2 = expect(p, q, g["R"]); s = -d if a1 > max(a2, 0) else d if a2 > 0 else 0; side = 1 if s == -d or not s and p >= q else -1; w = s or -d; px = x[0] if w < 0 else x[1]; dn = g["край"]*math.exp(-.5*g["R"]*d)
    g.update(ждёт=0, t1=int(now), px=px, половина=dn, q=round(q, 4), p=round(p, 4), raw=round(raw, 4), v=[int(a) for a in v], s=s, жду=round(max(a1, a2), 5), почему=reasons(B[d], v, side), спред=round(x[1]/x[0]-1, 5), ставка=x[3], худшее=0., лучшее=0.); pool = [c for c in M.liquid() if c != g["c"]]; r = random.choice(pool); g["случ"] = [r, M.T[r][0] if w < 0 else M.T[r][1]]; g["отмена"], g["цель"] = (g["край"], dn) if w == -d else (dn, g["край"]); return True
def close(g, now):
    """→ True, если исход известен"""
    K = M.K.get(g["c"], {}).get("k", {}); d = g["d"]; x = M.T.get(g["c"]); y = 0; end = now-g["t"] >= C.LIM*60; s = g["s"] or -d
    for t in sorted(t for t in K if g["t1"] <= t < now-59 and t > g.get("смотрел", 0)):
        h, l, c, _ = K[t]; g["смотрел"] = t; far = h if d > 0 else l; back = l if d > 0 else h; w, u = s*(l/g["px"]-1) if s > 0 else s*(h/g["px"]-1), s*(h/g["px"]-1) if s > 0 else s*(l/g["px"]-1); g["худшее"] = round(min(g["худшее"], w), 5); g["лучшее"] = round(max(g["лучшее"], u), 5)
        a, b = d*far >= d*g["край"], d*back <= d*g["половина"]
        if a or b: y = (1 if d*c < d*(g["край"]+g["половина"])/2 else -1) if a and b else -1 if a else 1; g["исход_px"] = c; break
    if not y and not end: return False
    if not y and not x: return now-g["t"] > C.LIM*60+1800
    g["разворот"] = y; lim = g["край"] if y < 0 else g["половина"] if y > 0 else (x[1] if s < 0 else x[0]); o = lim
    if y and s*(lim-g["px"]) < 0: o = min(lim, g["исход_px"]) if s > 0 else max(lim, g["исход_px"])                              # отмена исполняется по худшей из двух цен
    r = s*(o/g["px"]-1)-COST-max(0., s*(g["ставка"] if np.isfinite(g["ставка"]) else 0.)); g["выход"] = o; g["t2"] = int(now); g["итог"] = round(r, 5); q = M.T.get(g["случ"][0]); g["случайная"] = round(s*((q[1] if s < 0 else q[0])/g["случ"][1]-1)-COST, 5) if q else None
    if y: g["верно"] = int((g["p"] >= .5) == (y > 0)); g["сверх"] = round(((y > 0)-g["q"])*(1 if g["raw"] >= g["q"] else -1), 4); B[d].learn([np.nan if a is None else a for a in g["xs"]], g["v"], g["q"], g["raw"], float(y > 0), g["t2"])
    g.pop("xs", None)
    return True
def round_(now):
    """один круг: рынок → бури → мнение о каждой → события → исходы"""
    if not M.tick(now): NOTE["тикеры не ответили"] += 1; return
    M.hours(now); L = M.near(now); own = {g["c"] for g in Z["open"]}; live = [c for c in dict.fromkeys(L+sorted(own)) if c in M.T]; ok = dict(zip(live, EX.map(lambda c: M.load(c, now), live))); view = []
    for g in [g for g in Z["open"] if g["ждёт"]]:
        if now-g["t"] > 150 or not start(g, now): Z["open"].remove(g)
    for c in L:
        if not ok.get(c): continue
        try: X, mk, bt, br, m, A, dep, N, t0 = M.arrays(c, now); wv = C.wave(X[0], X[1], X[2], N-1, M.sg[c])
        except Exception as e: NOTE["счёт "+type(e).__name__] += 1; continue
        for e, b, d, R in wv:
            st = C.stage(X[2], N-1, e, d, R, X[0], X[1]); F = C.feat(X, mk, bt, br, m, A, dep, N-1, e, b, d, R, M.sg[c]); край = math.exp(X[0][e] if d > 0 else X[1][e]); t_ = M.T[c]; mid = (t_[0]*t_[1])**.5; key = f"{c}|{d}"; et = t0+e*60
            if st == "идёт": hw = .25*R; q = min(max((d*(math.log(край)-math.log(mid))+hw)/(.5*R), .02), .98)                       # «ещё идёт»: четверть назад против четверти дальше
            else: q = coin(mid, край, R, d)
            p, raw, v = B[d].ask(B[d].vec(F), q); w = reasons(B[d], v, 1 if raw >= q else -1); view.append(dict(c=c, d=d, R=round(R, 4), стадия=st, мин=N-1-e, p=round(p, 3), q=round(q, 3), меняется=[words(n, x) for n, x, _ in w], законы=consts(c, d, X, m, e, b, R, M.sg[c], mk, time.gmtime(now).tm_hour, M.world.get(c)), мир=M.world.get(c), px=mid, край=край, жду=round(max(expect(p, q, R)), 4)))
            if st == "откат" and abs(Z["seen"].get(key, 0)-et) > 60: Z["seen"][key] = et; Z["open"].append(event(c, now, e, d, R, F, t0, край)); Z["n"] += 1
    for g in [g for g in Z["open"] if not g["ждёт"]]:
        if close(g, now):
            Z["open"].remove(g)
            if "итог" in g: book(g)
    Z["view"] = sorted(view, key=lambda x: (x["стадия"] != "откат", x["мин"], -x["R"]))[:40]; Z["now"] = int(now); Z["btc0"] = Z["btc0"] or M.T["BTC"][0]
def book(g):
    Z["done"].append(g); Z["done"] = Z["done"][-KEEP:]; day = time.strftime("%Y-%m-%d", time.gmtime(g["t2"])); D = Z["days"].setdefault(day, dict(n=0, верно=0, сделок=0, плюс=0, итог=0., случ=0., всех=0))
    if "верно" in g: D["n"] += 1; D["верно"] += g["верно"]
    D["всех"] += 1
    if g["s"]:
        D["сделок"] += 1; D["плюс"] += g["итог"] > 0; D["итог"] += g["итог"]; D["случ"] += g.get("случайная") or 0; Z["acc"]["мозг"] *= 1+STAKE*g["итог"]; Z["acc"]["случайная"] *= 1+STAKE*(g.get("случайная") or 0); Z["acc"]["обратная"] *= 1+STAKE*(-g["итог"]-2*COST)
def question(now):
    """ночью: какой голос чаще всего звучал в промахах последних трёх дней — вопрос, его счёт начинается завтра"""
    best = None
    for d in (1, -1):
        Q = [g for g in Z["done"] if g["t2"] > now-3*86400 and "сверх" in g and g["d"] == d]
        if len(Q) < 60: continue
        V = np.array([g["v"] for g in Q], float); w = -np.array([g["сверх"] for g in Q], float)
        for i, n in enumerate(B[d].n):
            for s in (1, -1):
                k = V[:, i] == s
                if 20 <= k.sum() <= len(Q)-20:
                    t = (w[k].mean()-w[~k].mean())/math.sqrt(max(w.var(), .05)*(1/k.sum()+1/(~k).sum()))
                    if t > 1.5 and (best is None or t > best["сила"]): best = dict(t=int(now), d=d, признак=n, знак=s, слова=words(n, s), случаев=int(k.sum()), сила=round(float(t), 1))
    if best: Z["q"] = (Z["q"]+[best])[-30:]
    return best
def night(now):
    d = int(now)//86400; n = 0
    if Z.get("день") is None: Z["день"] = d
    if d > Z["день"] and now % 86400 > 300: n = sum(b.night(now, d-Z["день"]) for b in B.values()); Z["день"] = d; question(now); print("ночь: выучил", n, "исходов; доверие", {k: round(b.trust, 2) for k, b in B.items()}, flush=True)
def answers():
    """ответ на вопрос из промахов: насколько хуже монетки мозг там, где голос звучит, и там, где нет — только случаи после рождения вопроса"""
    o = []
    for q in Z["q"][-8:]:
        b = B[q["d"]]
        if q["признак"] not in b.n: continue
        i = b.n.index(q["признак"]); G_ = [g for g in Z["done"] if g["t"] > q["t"] and "сверх" in g and g["d"] == q["d"]]; u = [g["сверх"] for g in G_ if g["v"][i] == q["знак"]]; v = [g["сверх"] for g in G_ if g["v"][i] != q["знак"]]; m = lambda x: round(sum(x)/len(x), 4) if x else None
        o.append(dict(q, с_ним=[len(u), m(u)], без=[len(v), m(v)], ответ="копим случаи" if len(u) < 60 or len(v) < 60 else "да" if m(u) < m(v)-.05 else "нет"))
    return o
def exam():
    """стрелка доказана: ≥10 суток, ≥100 решений в ≥60 разных часах, остаток > 0 при t ≥ 2,5 по суткам и лучше случайной монеты"""
    V = [g for g in Z["done"] if g["s"]]; n = len(V); dd = collections.defaultdict(list); [dd[g["t"]//86400].append(g["итог"]) for g in V]; r = [g["итог"] for g in V]; m = sum(r)/n if n else 0.; se = math.sqrt(sum(sum(x-m for x in v)**2 for v in dd.values()))/n if n else 0.; z = [g["случайная"] for g in V if g.get("случайная") is not None]; h = len({g["t"]//3600 for g in V}); t = m/se if se > 0 else 0.; zz = sum(z)/len(z) if z else 0.; return dict(решений=n, суток=len(dd), часов=h, остаток=round(m, 5), t=round(t, 2), случайная=round(zz, 5), доказана=bool(n >= 100 and len(dd) >= 10 and h >= 60 and m > 0 and t >= 2.5 and m > zz))
def public(g): return {k: v for k, v in g.items() if k not in ("v", "xs", "смотрел", "исход_px", "raw")} | {"почему": [words(n, x) for n, x, _ in g["почему"]]}
def corner():
    """отдельная догадка, записанная до первой живой записи: взлёт от 20% в одиночку (рынок дал меньше пятой части) чаще монетки разворачивается. Счёт только с живых случаев"""
    X = [g for g in Z["done"] if g["d"] == 1 and g["R"] >= .2 and g.get("рынок") is not None and g["рынок"] < .2 and "разворот" in g and g["разворот"]]; n = len(X)
    return dict(n=n, суток=len({g["t"]//86400 for g in X}), назад=sum(g["разворот"] > 0 for g in X), монетка=round(sum(g["q"] for g in X), 1), деньги=round(sum((1-g["выход"]/g["px"])-COST for g in X)/n, 4) if n else None)
def view(now):
    D = sorted(Z["days"].items())[-10:]; X = [g for g in Z["done"] if "сверх" in g and g["t2"] > now-7*86400]; V = [g for g in X if g["s"]]; names = lambda b: [dict(имя=words(b.n[i], 1), вес=round(float(b.w[i]*b.trust), 4)) for i in np.argsort(-abs(b.w[:-1]))[:5]]
    return dict(t=int(now), начало=Z["start"], монет=len(M.liquid()), бурь=len({x["c"] for x in Z["view"]}), событий=Z["n"], память={"вершина": B[1].H, "дно": B[-1].H}, доверие={"вершина": round(B[1].trust, 2), "дно": round(B[-1].trust, 2)}, бури=Z["view"], открытые=[public(g) for g in Z["open"] if not g["ждёт"]][-40:], закрытые=[public(g) for g in Z["done"][-40:]][::-1], дни=[dict(день=k, **v) for k, v in D],
                неделя=dict(n=len(X), верно=sum(g["верно"] for g in X), монетка=round(sum(max(g["q"], 1-g["q"]) for g in X), 1), сверх=round(sum(g["сверх"] for g in X)/len(X), 4) if X else None, стрелок=len(V), плюс=sum(g["итог"] > 0 for g in V)), счета={k: round(v, 3) for k, v in Z["acc"].items()} | {"биткоин": round(100*M.T["BTC"][0]/Z["btc0"], 3) if Z["btc0"] and "BTC" in M.T else 100.}, экзамен=exam(), угол=corner(), вопросы=answers(), голоса={"вершина": names(B[1]), "дно": names(B[-1])}, сбои=dict(NOTE))
# ───────────── запись ─────────────
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
def post(o):
    sh("mkdir -p /tmp/st"); open("/tmp/st/moment.json", "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False)); t = sh("rm -f /tmp/st/ix; GIT_INDEX_FILE=/tmp/st/ix git update-index --add --cacheinfo 100644,$(git hash-object -w /tmp/st/moment.json),moment.json && GIT_INDEX_FILE=/tmp/st/ix git write-tree").stdout.strip(); c = sh(f"git commit-tree {t} -m 'в моменте'").stdout.strip(); NOTE["запись не ушла"] += sh(f"git push -q -f origin {c}:refs/heads/{ST}").returncode != 0
def save(): os.makedirs("state", exist_ok=True); open(STATE+".n", "wb").write(pickle.dumps(dict(Z=Z, B={k: v.__dict__ for k, v in B.items()}, P=M.P, mk=M.mk, br=M.br))); os.replace(STATE+".n", STATE)
def journal(X):
    if not X: return
    os.makedirs("log", exist_ok=True); open(f"log/{time.strftime('%Y-%m-%d', time.gmtime())}_{os.environ.get('GITHUB_RUN_ID', '0')}-{os.environ.get('PART', 'p0')}.jsonl", "a", encoding="utf-8").writelines(json.dumps(g, ensure_ascii=False)+"\n" for g in X); sh("git add log; git commit -qm 'в моменте: журнал'")
    for _ in range(4):
        if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
        sh("git rebase --abort"); time.sleep(3)
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time()+SEC; B.update({1: Brain(1), -1: Brain(-1)})
    def bye(*a): GO[0] = 0
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye); M.names()
    try: x = pickle.load(open(STATE, "rb")); Z.update(x["Z"]); [B[k].__dict__.update(x["B"][k]) for k in B]; M.P, M.mk, M.br = x["P"], x["mk"], x["br"]; print("продолжаю: событий", Z["n"], "закрыто", len(Z["done"]))
    except Exception as e: print("с нуля:", repr(e)[:80])
    M.tick(time.time())
    if len(M.mk) < 150 or max(k for k in M.mk) - sorted(M.mk)[-min(150, len(M.mk))] > 4*3600: M.warm(time.time())
    tp = tl = 0; wrote = len(Z["done"]); total = [0]; nd = Z["done"][-1]["t2"] if Z["done"] else 0
    while time.time() < end and GO[0]:
        time.sleep(max(0, 60-(time.time()-4) % 60)); now = time.time()
        try: round_(now); night(now)
        except Exception as e: NOTE["круг "+type(e).__name__] += 1; print("круг:", repr(e)[:200], flush=True)
        if now-tp > 170: tp = now; post(view(now)); save(); print(time.strftime("%H:%M", time.gmtime()), "бурь", len({x["c"] for x in Z["view"]}), "событий", Z["n"], "открыто", len(Z["open"]), "закрыто", len(Z["done"]), "круг %.0f с" % (time.time()-now), dict(NOTE), flush=True)
        if now-tl > 3600: tl = now; X = [g for g in Z["done"] if g["t2"] > nd]; nd = max([nd]+[g["t2"] for g in X]); journal(X)
    X = [g for g in Z["done"] if g["t2"] > nd]; save(); journal(X); post(view(time.time()))
if __name__ == "__main__": main()
