"""События волн за месяц: откаты и «ещё идёт», признаки-изменения, исходы, дорожки. PREREG_MOMENT.md. Аргумент: ГГГГ-ММ"""
import sys, io, os, zipfile, time, math, json, collections, calendar, threading, warnings; MO = sys.argv[1]; warnings.simplefilter("ignore"); os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np, pandas as pd, requests, re
from concurrent.futures import ThreadPoolExecutor
from numba import njit
Y, M = map(int, MO.split("-")); ND = calendar.monthrange(Y, M)[1]; T0 = calendar.timegm((Y, M, 1, 0, 0, 0)); N = ND*1440; A = "https://data.binance.vision/data/futures/um/"; TL = threading.local(); STB = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "USDE", "USD1", "BTCDOM", "XAUT", "PAXG", "EUR", "DEFI", "FOOTBALL", "BLUEBIRD"}
def ses():
    if not hasattr(TL, "s"): TL.s = requests.Session(); TL.s.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=4))
    return TL.s
def zget(u, **k):
    for a in range(4):
        try:
            r = ses().get(u, timeout=60)
            if r.status_code == 404: return None
            if r.status_code == 200: z = zipfile.ZipFile(io.BytesIO(r.content)); return z.read(z.namelist()[0])
        except Exception: pass
        time.sleep(1+2*a)
def ls(p):
    o, m = [], ""
    while True:
        t = ses().get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params={"prefix": p, "delimiter": "/", "marker": m}, timeout=40).text; x = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:]; o += x
        if "<IsTruncated>true" not in t or not x: return o
        m = x[-1]
SY = sorted(s for s in (p.split("/")[-2] for p in ls("data/futures/um/monthly/klines/")) if s.endswith("USDT") and s[:-4] not in STB); print(MO, "символов", len(SY), flush=True)
KC = ["t", "o", "h", "l", "c", "v", "ct", "q", "n", "bv", "bq", "x"]
def kl(s, kind="klines"):
    b = zget(f"{A}monthly/{kind}/{s}/1m/{s}-1m-{MO}.zip"); P = []
    if b is not None: P = [b]
    elif MO == "2026-12": P = [x for x in (zget(f"{A}daily/{kind}/{s}/1m/{s}-1m-{MO}-{d:02d}.zip") for d in range(1, ND+1)) if x]
    if not P: return None
    d = pd.concat([pd.read_csv(io.BytesIO(x), header=0 if x[:4] == b"open" else None, names=KC, usecols=[0, 2, 3, 4, 7, 8, 10]) for x in P]); t = d["t"].to_numpy(float); t = t/(1e3 if t[0] < 1e14 else 1e6); k = ((t-T0)//60).astype(int); g = (k >= 0) & (k < N); X = np.full((6, N), np.nan, np.float32)
    for a, c in enumerate(("h", "l", "c", "q", "n", "bq")): X[a, k[g]] = d[c].to_numpy(float)[g]
    return X
t_ = time.time()
with ThreadPoolExecutor(20 if MO != "2026-12" else 28) as p: K = {s: x for s, x in zip(SY, p.map(kl, SY)) if x is not None and np.isfinite(x[2]).sum() > 3000}
print("монет", len(K), "за %.0f с" % (time.time()-t_), flush=True)
lc = {s: np.log(x[2]) for s, x in K.items()}; btc = lc["BTCUSDT"]; NM = list(K); VD = np.array([np.nansum(x[3])/max(np.isfinite(x[2]).sum(), 1)*1440 for x in K.values()]); big = [s for s, v in zip(NM, VD) if v >= 3e6]
MR = np.zeros(N, np.float32); CN = np.zeros(N, np.float32); UP = np.zeros(N, np.float32)
for s in big: r = np.diff(lc[s], prepend=np.nan); g = np.isfinite(r); MR[g] += np.clip(r[g], -.05, .05); CN[g] += 1; r5 = lc[s]-np.concatenate([np.full(5, np.nan), lc[s][:-5]]); UP += np.nan_to_num(r5 > 0)
mk = np.cumsum(MR/np.maximum(CN, 1)); br = UP/np.maximum(CN, 1)                                                          # рынок: средний ход; доля растущих за 5 минут
@njit
def find(h, l, c, sg, q24, W=120, RM=.04, SM=3.):
    """→ [(минута события, крайняя точка, начало волны, сторона, R, вид)]"""
    n = len(c); o = []; fired = {1: -1, -1: -1}; lastgo = {1: -99, -1: -99}
    for t in range(1500, n-1):
        if not np.isfinite(c[t]) or q24[t] < 3e6 or not np.isfinite(sg[t]): continue
        a = t-W
        for d in (1, -1):
            e = a; ev = -1e18                                                        # крайняя точка за W минут
            for k in range(a, t+1):
                x = h[k] if d > 0 else -l[k]
                if x >= ev and np.isfinite(x): ev = x; e = k
            b = e; bv = 1e18
            for k in range(a, e+1):
                x = l[k] if d > 0 else -h[k]
                if x <= bv and np.isfinite(x): bv = x; b = k
            R = ev-bv
            if b >= e or R < RM or R < SM*sg[t]: continue
            x = d*c[t]
            if e == t and x >= ev-.1*R:
                if t-lastgo[d] >= 10: o.append((t, e, b, d, R, 1.)); lastgo[d] = t
            elif e != t and fired[d] != e and x <= ev-.25*R:
                fired[d] = e; o.append((t, e, b, d, R, 0.))
    return o
@njit
def first(h, l, c, t, d, up, dn, lim):
    """что раньше: цена дошла до up (по ходу волны) или dn (назад) → (1 назад, −1 дальше, 0 ничего), минута"""
    for k in range(t+1, min(t+1+lim, len(c))):
        if not np.isfinite(c[k]): continue
        a = (h[k] if d > 0 else -l[k]) >= up; b = (l[k] if d > 0 else -h[k]) <= dn
        if a and b: return (1 if d*c[k] < (up+dn)/2 else -1), k-t
        if a: return -1, k-t
        if b: return 1, k-t
    return 0, lim
EV = []
for s in big:
    X = K[s]; h, l, c, q = np.log(X[0]), np.log(X[1]), lc[s], np.nan_to_num(X[3]); r = np.nan_to_num(np.diff(c, prepend=np.nan)); r = np.clip(r, -.2, .2); c60 = np.abs(np.cumsum(r)-np.concatenate([np.zeros(60), np.cumsum(r)[:-60]])); cs = np.cumsum(c60**2); W7 = 7*1440; i = np.arange(N); a = np.maximum(i-W7, 60); b = np.maximum(i-180, 61); sg = np.sqrt(np.maximum(cs[b]-cs[a], 0)/np.maximum(b-a, 1)); sg[:1500] = np.nan; cq = np.cumsum(q, dtype=float); q24 = cq-np.concatenate([np.zeros(1440), cq[:-1440]])
    for e in find(h.astype(float), l.astype(float), c.astype(float), sg, q24): EV.append((s, *e, float(sg[int(e[0])])))
print("событий", len(EV), "откатов", sum(e[6] == 0 for e in EV), "за %.0f с" % (time.time()-t_), flush=True)
# ── позиции и толпа Binance, стакан, Gate: только для монет и суток с событиями ──
DAYS = collections.defaultdict(set)
for e in EV: [DAYS[e[0]].add(x//1440) for x in (int(e[1])-300, int(e[1]), min(int(e[1])+60, N-1)) if x >= 0]
def met(a):
    s, d = a; b = zget(f"{A}daily/metrics/{s}/{s}-metrics-{MO}-{d+1:02d}.zip")
    if b is None: return a, None
    x = pd.read_csv(io.BytesIO(b)); t = pd.to_datetime(x["create_time"]).astype("int64").to_numpy(); t = t//(10**9 if t[0] > 1e17 else 10**6 if t[0] > 1e14 else 10**3 if t[0] > 1e11 else 1); k = ((t-T0)//300).astype(int); return a, (k, x[["sum_open_interest", "count_long_short_ratio", "sum_toptrader_long_short_ratio", "sum_taker_long_short_vol_ratio"]].to_numpy(float))
def dep(a):
    s, d = a; b = zget(f"{A}daily/bookDepth/{s}/{s}-bookDepth-{MO}-{d+1:02d}.zip")
    if b is None: return a, None
    try: x = pd.read_csv(io.BytesIO(b)); p = x["percentage"].to_numpy(float); t = pd.to_datetime(x["timestamp"]).to_numpy().astype("datetime64[s]").astype(np.int64); k = (t-T0)//60; o = np.full((4, 1440), np.nan, np.float32); [o.__setitem__((j, k[p == v]-d*1440), x["notional"].to_numpy(float)[p == v]) for j, v in enumerate((1, -1, 3, -3))]; return a, o
    except Exception: return a, None
J = [(s, d) for s, v in DAYS.items() for d in sorted(v)]; print("монето-суток", len(J), flush=True)
with ThreadPoolExecutor(24) as p: ME = dict(p.map(met, J))
print("позиции", sum(v is not None for v in ME.values()), "за %.0f с" % (time.time()-t_), flush=True); N5 = N//5; MT = {}
for (s, d), v in ME.items():
    if v is None: continue
    if s not in MT: MT[s] = np.full((4, N5), np.nan)
    k, x = v; g = (k >= 0) & (k < N5); MT[s][:, k[g]] = x[g].T
with ThreadPoolExecutor(16) as p: DP = dict(p.map(dep, J))
print("стакан", sum(v is not None for v in DP.values()), "за %.0f с" % (time.time()-t_), flush=True); GT = {}; GK = ("long_liq_usd", "short_liq_usd", "open_interest_usd", "lsr_account", "top_lsr_size", "long_taker_size", "short_taker_size", "long_users", "short_users"); gl = threading.Lock(); gn = [0., 0]
def gate(a):
    """Gate по 5 минут за полсуток монеты; строка с временем T описывает [T, T+5)"""
    s, h = a; c = s[:-4]; c = c[4:] if c.startswith("1000") and c != "1000" else c
    for w in range(4):
        with gl: z = max(0, gn[0]-time.time()); gn[0] = max(gn[0], time.time())+.07
        time.sleep(z)
        try:
            r = ses().get("https://api.gateio.ws/api/v4/futures/usdt/contract_stats", params={"contract": c+"_USDT", "interval": "5m", "limit": 100, "from": T0+h*28800}, timeout=20)
            if r.status_code == 400: return a, None
            if r.status_code == 200: return a, r.json()
        except Exception: pass
        time.sleep(3)
    return a, None
if T0+ND*86400 > time.time()-176*86400:
    JG = sorted({(e[0], x//480) for e in EV for x in (int(e[1])-120, min(int(e[1])+60, N-1)) if x >= 0 and T0+x*60 > time.time()-177*86400})
    with ThreadPoolExecutor(12) as p: GG = list(p.map(gate, JG))
    for (s, h), v in GG:
        if not v: continue
        if s not in GT: GT[s] = np.full((len(GK), N5), np.nan)
        for x in v:
            k = (int(x["time"])-T0)//300
            if 0 <= k < N5: GT[s][:, k] = [float(x.get(g) or 0) for g in GK]
    print("Gate запросов", len(JG), "монет", len(GT), "за %.0f с" % (time.time()-t_), flush=True)
# ── признаки ──
RNG = np.random.default_rng(M+Y); FN = []; ROW = []; TR = []; OUT = []
def ms(v, a, b): x = v[max(a, 0):max(b, 0)]; return float(np.nansum(x))
for s, t, e, b, d, R, kind, sg in EV:
    t, e, b = int(t), int(e), int(b); X = K[s]; c = lc[s]; h, l = np.log(X[0]), np.log(X[1]); q, n, bq = np.nan_to_num(X[3]), np.nan_to_num(X[4]), np.nan_to_num(X[5]); F = {}
    if t+2 >= N or not np.isfinite(c[t]): continue
    at = lambda k: c[k] if np.isfinite(c[k]) else c[max(0, k-5):k+1][np.isfinite(c[max(0, k-5):k+1])][-1] if np.isfinite(c[max(0, k-5):k+1]).any() else np.nan
    bs = lambda a, z: (ms(bq, a, z)/max(ms(q, a, z), 1)-.5)*d if ms(q, a, z) > 0 else np.nan                # доля покупок по ходу волны
    vm = lambda a, z: ms(q, a, z)/max(z-a, 1)+1; rt = lambda a, z: d*(at(z)-at(a)); lg = lambda x: math.log(max(x, 1e-9)); E = e+1; dur = e-b; t1 = t+1; pb = t-e
    F["волна/обычный час"] = R/max(sg, 1e-6); F["волна, мин"] = lg(dur+1); F["доля последних 10 мин в волне"] = rt(e-10, e)/R; F["ускорение: 10 мин против прошлых 20"] = (rt(e-10, e)/10-rt(e-30, e-10)/20)*10/R; F["скорость отката к волне"] = lg(.25*R/max(pb, 1))-lg(R/max(dur, 1)); F["минут от крайней точки"] = lg(pb+1)
    F["оборот: 5 мин у точки против прошлых 30"] = lg(vm(E-5, E))-lg(vm(E-35, E-5)); F["оборот: 15 мин против часа до"] = lg(vm(E-15, E))-lg(vm(E-75, E-15)); F["оборот против суток назад"] = lg(vm(E-30, E))-lg(vm(E-30-1440, E-1440)); F["оборот отката против волны"] = lg(vm(E, t1))-lg(vm(E-10, E)) if pb > 0 else np.nan
    im = lambda a, z: lg(abs(rt(a, z-1))+1e-4)-.5*lg(ms(q, a, z)+1); F["усилие и результат: 10 мин против прошлых 30"] = im(E-10, E)-im(E-40, E-10); F["оборот растёт, цена нет"] = (lg(vm(E-10, E))-lg(vm(E-30, E-10)))-(lg(max(rt(e-10, e)/10, 1e-6))-lg(max(rt(e-30, e-10)/20, 1e-6)))
    F["покупки по ходу: 10 мин против прошлых 30"] = bs(E-10, E)-bs(E-40, E-10); F["покупки по ходу: 3 мин против прошлых 15"] = bs(E-3, E)-bs(E-18, E-3); F["покупки по ходу у точки"] = bs(E-5, E); F["покупки в откате против волны"] = bs(E, t1)-bs(E-10, E) if pb > 0 else np.nan; F["крупность сделок: 10 мин против прошлых 30"] = lg((ms(q, E-10, E)+1)/(ms(n, E-10, E)+1))-lg((ms(q, E-40, E-10)+1)/(ms(n, E-40, E-10)+1))
    hh = (h if d > 0 else -l)[max(e-20, 0):E]; F["новых крайних точек за 20 мин"] = float((hh[1:] >= np.fmax.accumulate(hh)[:-1]).sum()) if len(hh) > 1 else np.nan; rn = h[e]-l[e]; F["хвост у точки"] = (d*((h if d > 0 else l)[e]-c[e]))/max(rn, 1e-6)
    F["рынок по ходу: 10 мин"] = d*(mk[e]-mk[max(e-10, 0)])/max(sg, 1e-6); F["рынок сломался: откат против 10 мин до"] = d*((mk[t]-mk[e])/max(pb, 1)*10-(mk[e]-mk[max(e-10, 0)]))/max(sg, 1e-6); F["рынок за волну/волна"] = d*(mk[e]-mk[b])/R; F["биткоин: 5 мин против прошлых 15"] = d*((btc[t]-btc[max(t-5, 0)])*3-(btc[max(t-5, 0)]-btc[max(t-20, 0)]))/max(sg, 1e-6); F["доля растущих: сейчас против 15 мин назад"] = d*(br[t]-br[max(t-15, 0)])
    m = MT.get(s); k5 = (E*60)//300; kt = (t1*60)//300                                                    # последний закрытый замер: k−1
    if m is not None:
        o = np.log(np.where(m[0] > 0, m[0], np.nan)); L, TP = np.log(m[1]), np.log(m[2]); g = lambda v, a, z: (v[z]-v[a]) if 0 <= a < N5 and 0 <= z < N5 else np.nan; kb = (b*60)//300
        F["позиции за волну"] = g(o, kb, k5); F["позиции: 10 мин против прошлых 20"] = g(o, k5-2, k5)-g(o, k5-6, k5-2)/2; F["позиции в откате"] = g(o, k5, kt) if kt > k5 else np.nan; F["позиции против суток назад"] = g(o, k5-288, k5); F["толпа по ходу за волну"] = d*g(L, kb, k5); F["толпа по ходу: 15 мин против прошлых 30"] = d*(g(L, k5-3, k5)-g(L, k5-9, k5-3)/2); F["толпа в откате"] = d*g(L, k5, kt) if kt > k5 else np.nan; F["крупные по ходу: 15 мин против прошлых 30"] = d*(g(TP, k5-3, k5)-g(TP, k5-9, k5-3)/2); F["крупные против толпы за волну"] = d*(g(TP, kb, k5)-g(L, kb, k5))
    G = GT.get(s)
    if G is not None:
        fo, ag = (1, 0) if d > 0 else (0, 1); w = lambda v, a, z: float(np.nansum(G[v][max(a, 0):max(z, 0)])) if z > a and np.isfinite(G[2][max(a, 0):max(z, 0)]).any() else np.nan; oi = np.nanmedian(G[2][max(k5-12, 0):k5]) if k5 > 0 else np.nan
        F["ликвидации по ходу: 10 мин к позициям"] = lg(w(fo, k5-2, k5)/oi+1e-6) if oi > 0 else np.nan; F["ликвидации по ходу: 10 мин против прошлых 20"] = lg(w(fo, k5-2, k5)/2+50)-lg(w(fo, k5-6, k5-2)/4+50); F["ликвидации против хода в откате"] = lg(w(ag, k5, kt)/oi+1e-6) if oi > 0 and kt > k5 else np.nan; U = np.log(np.maximum(G[7]+G[8], 1)); F["люди Gate: 15 мин против прошлых 30"] = (U[k5-1]-U[k5-4])-(U[k5-4]-U[k5-10])/2 if k5 >= 10 else np.nan; u = np.log(np.maximum(G[7], 1)/np.maximum(G[8], 1)); F["люди Gate по ходу: 15 мин"] = d*(u[k5-1]-u[k5-4]) if k5 >= 4 else np.nan
    Dp = [DP.get((s, x)) for x in (max(E-35, 0)//1440, t//1440)]
    if Dp[0] is not None and Dp[1] is not None:
        i1, i2 = (0, 1) if d > 0 else (1, 0); dv = lambda j, a, z: np.nanmean([DP[(s, x//1440)][j, x % 1440] if DP.get((s, x//1440)) is not None else np.nan for x in range(max(a, 0), max(z, 1))]); f1, f2, g1, g2 = dv(i1, t-3, t1), dv(i1, e-40, e-10), dv(i2, t-3, t1), dv(i2, e-40, e-10); F["стена впереди: сейчас против 30 мин назад"] = lg(f1/f2) if f1 > 0 and f2 > 0 else np.nan; F["опора сзади: сейчас против 30 мин назад"] = lg(g1/g2) if g1 > 0 and g2 > 0 else np.nan; F["стакан: перевес сейчас минус было"] = lg(f1/g1)-lg(f2/g2) if min(f1, f2, g1, g2) > 0 else np.nan; e1, e2 = dv(i1, e-3, E), dv(i2, e-3, E); F["стакан у точки: перевес минус было"] = lg(e1/e2)-lg(f2/g2) if min(e1, e2, f2, g2) > 0 else np.nan
    # исходы
    ext = d*(h if d > 0 else l)[e]; x0 = d*c[t]; up = ext if kind == 0 else ext+.25*R; dn = ext-.5*R if kind == 0 else ext-.25*R; y, tm = first(h.astype(float), l.astype(float), c.astype(float), t, d, up, dn, 240); p0 = at(t+1); fw = [float(d*(at(min(t+1+z, N-1))-p0)) if t+1+z < N else np.nan for z in (5, 10, 15, 30, 60, 240)]; z = slice(t+2, min(t+242, N)); hi, lo = (np.nanmax(h[z]), np.nanmin(l[z])) if t+10 < N else (np.nan, np.nan); mxf, mnf = (d*(hi-p0), d*(lo-p0)) if d > 0 else (d*(lo-p0), d*(hi-p0))
    f5 = [bs(t+1, t+6), lg(vm(t+1, t+6))-lg(vm(t-4, t1)), d*(mk[min(t+6, N-1)]-mk[t])/max(sg, 1e-6), bs(t+1, t+11), lg(vm(t+1, t+11))-lg(vm(t-9, t1)), d*(mk[min(t+11, N-1)]-mk[t])/max(sg, 1e-6)]
    if m is not None and kt+2 < N5: f5 += [o[kt+1]-o[kt], d*(L[kt+1]-L[kt]), o[kt+2]-o[kt], d*(L[kt+2]-L[kt])]
    else: f5 += [np.nan]*4
    k = min(t+tm, N-1); bx = (up if y < 0 else dn) if y else d*at(k); pa = -(max(bx, d*at(k))-d*p0) if y < 0 else -(bx-d*p0); pw = (bx-d*p0) if y < 0 else (min(bx, d*at(k))-d*p0); z0 = big[RNG.integers(len(big))]; rr = float(lc[z0][k]-lc[z0][t+1]); ROW.append(F); OUT.append([T0+(t+1)*60, NM.index(s), d, R, kind, sg, y, tm, *fw, mxf, mnf, t-e, e-b, *f5, pa, pw, -d*rr, -d*float(btc[k]-btc[t+1])])
    if kind == 0 and e >= 90 and e+60 < N:                                               # дорожки по 5 минут от −60 до +30 вокруг крайней точки
        g5 = range(e-59, e+32, 5); tr = [[lg(vm(a, a+5))-lg(vm(e-120, e-60)) for a in g5], [bs(a, a+5) for a in g5], [d*(at(min(a+4, N-1))-at(a-1))/R for a in g5], [d*(mk[min(a+4, N-1)]-mk[a-1])/R for a in g5]]
        for v, sd in ((o, 0), (L, 1), (TP, 1)) if m is not None else (): tr.append([(d if sd else 1)*(v[min((a+5)//5, N5-1)]-v[a//5]) for a in g5])
        if m is None: tr += [[np.nan]*19]*3
        if G is not None: tr += [[lg((np.nan_to_num(G[fo][a//5]))/max(oi, 1)+1e-6) if oi == oi else np.nan for a in g5], [lg((np.nan_to_num(G[ag][a//5]))/max(oi, 1)+1e-6) if oi == oi else np.nan for a in g5]]
        else: tr += [[np.nan]*19]*2
        if Dp[0] is not None and Dp[1] is not None: tr += [[(lambda u, v: lg(u/v) if u > 0 and v > 0 else np.nan)(dv(i1, a, a+5), dv(i2, a, a+5)) for a in g5]]
        else: tr += [[np.nan]*19]
        TR.append((len(ROW)-1, np.array(tr, np.float32)))
FN = sorted({k for r in ROW for k in r}); XF = np.array([[r.get(k, np.nan) for k in FN] for r in ROW], np.float32); os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/mom_{MO}.npz", FN=np.array(FN), X=XF, O=np.array(OUT, float), NM=np.array(NM), TI=np.array([a for a, _ in TR]), TR=np.array([b for _, b in TR]), T0=T0, mk=mk.astype(np.float32), btc=btc.astype(np.float32))
O = np.array(OUT, float)
for kd, nm in ((0, "откат"), (1, "ещё идёт")):
    for d in (1, -1): g = (O[:, 4] == kd) & (O[:, 2] == d); print(nm, "вершина" if d > 0 else "дно", g.sum(), "назад %.1f%%, дальше %.1f%%, ничего %.1f%%; волна медиана %.1f%%; через час по ходу волны %+.3f%%, через 4 часа %+.3f%%; суток %d" % (100*(O[g, 6] == 1).mean(), 100*(O[g, 6] == -1).mean(), 100*(O[g, 6] == 0).mean(), 100*np.median(O[g, 3]), 100*np.nanmean(O[g, 12]), 100*np.nanmean(O[g, 13]), len(set(O[g, 0]//86400))))
print("заполнено:", {k: "%.0f%%" % (100*np.isfinite(XF[:, a]).mean()) for a, k in enumerate(FN)}); print("конец за %.0f с" % (time.time()-t_))
