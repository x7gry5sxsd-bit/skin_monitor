"""Адвокат дьявола для голосов вниз. PREREG_WHERE.md, раздел 6. Аргумент: ГГГГ-ММ"""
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

W7 = 7*1440; EV = []
for s in big:
    X = K[s]; c = lc[s].astype(float); q = np.nan_to_num(X[3]).astype(float); cq = np.cumsum(q); q24 = cq-np.concatenate([np.zeros(1440), cq[:-1440]]); r5 = c-np.concatenate([np.full(5, np.nan), c[:-5]]); last = -99
    for t in np.where((np.abs(r5) >= .015) & (q24 >= 3e6))[0]:
        if t < 1500 or t-last < 15 or t+245 >= N: continue
        last = t; EV.append((s, int(t), 1 if r5[t] > 0 else -1))
print("бурь", len(EV), "за %.0f с" % (time.time()-t_), flush=True)
DAYS = collections.defaultdict(set)
for s, t, d in EV: [DAYS[s].add(x//1440) for x in (t-1445, t) if x >= 0]
def met(a):
    s, d = a; b = zget(f"{A}daily/metrics/{s}/{s}-metrics-{MO}-{d+1:02d}.zip")
    if b is None: return a, None
    x = pd.read_csv(io.BytesIO(b)); t = pd.to_datetime(x["create_time"]).astype("int64").to_numpy(); t = t//(10**9 if t[0] > 1e17 else 10**6 if t[0] > 1e14 else 10**3 if t[0] > 1e11 else 1); k = ((t-T0)//300).astype(int); return a, (k, x[["sum_open_interest", "count_long_short_ratio", "sum_toptrader_long_short_ratio", "sum_taker_long_short_vol_ratio"]].to_numpy(float))

J = [(s, d) for s, v in DAYS.items() for d in sorted(v)]; print("монето-суток", len(J), flush=True)
with ThreadPoolExecutor(28) as p: ME = dict(p.map(met, J))
N5 = N//5; MT = {}
for (s, d), v in ME.items():
    if v is None: continue
    if s not in MT: MT[s] = np.full((4, N5), np.nan)
    k, x = v; g = (k >= 0) & (k < N5); MT[s][:, k[g]] = x[g].T
ES = sorted({e[0] for e in EV}); PR = {}
def prem(s): x = kl(s, "premiumIndexKlines"); return s, None if x is None else x[2]
with ThreadPoolExecutor(16) as p: PR = dict(p.map(prem, ES))
def fnd(s):
    b = zget(f"{A}monthly/fundingRate/{s}/{s}-fundingRate-{MO}.zip")
    if b is None: return s, None
    L = [l.split(",") for l in b.decode().split("\n") if l[:1].isdigit()]; return s, np.array([[(float(x[0])/1e3-T0)/60, float(x[1] or 8), float(x[2])] for x in L])
with ThreadPoolExecutor(16) as p: FD = dict(p.map(fnd, ES))
print("позиции", len(MT), "премия", sum(v is not None for v in PR.values()), "фандинг", sum(v is not None for v in FD.values()), "за %.0f с" % (time.time()-t_), flush=True); GT = {}; GK = ("long_liq_usd", "short_liq_usd", "open_interest_usd", "lsr_account", "top_lsr_size", "long_taker_size", "short_taker_size", "long_users", "short_users"); gl = threading.Lock(); gn = [0., 0]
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
    JG = sorted({(s, x//480) for s, t, d in EV for x in (t-10, t) if x >= 0 and T0+x*60 > time.time()-177*86400})
    with ThreadPoolExecutor(12) as p: GG = list(p.map(gate, JG))
    for (s, h_), v in GG:
        if not v: continue
        if s not in GT: GT[s] = np.full((len(GK), N5), np.nan)
        for x in v:
            k = (int(x["time"])-T0)//300
            if 0 <= k < N5: GT[s][:, k] = [float(x.get(g) or 0) for g in GK]
    print("Gate запросов", len(JG), "монет", len(GT), "за %.0f с" % (time.time()-t_), flush=True)
@njit
def race(h, l, t, c0, w, lim):
    """что раньше: +w или −w; обе в минуту — 0"""
    for k in range(t+1, min(t+1+lim, len(h))):
        if not np.isfinite(h[k]): continue
        a = h[k] >= c0+w; b = l[k] <= c0-w
        if a and b: return 0, k-t
        if a: return 1, k-t
        if b: return -1, k-t
    return 0, lim
FN = ["ход1", "ход5", "ход15до", "ход60до", "ход240до", "ход1440до", "размах5", "рынок5", "рынок60", "растут", "биткоин5", "покупки1", "покупки5", "покупки60до", "оборот5", "оборот/сутки", "крупность", "поз5", "поз15", "поз60", "поз1440", "лонги/шорты", "лонги/шорты60", "крупные60", "премия", "премия5", "фандинг", "верх1440", "низ1440", "верх7", "низ7", "ликв лонгов", "ликв шортов", "час", "бурь рядом"]
ROW = []; OUT = []; rng = np.random.default_rng(Y*100+M); byt = collections.Counter(t//5 for _, t, _ in EV); BC = np.stack([lc[s] for s in big]).astype(np.float32); lg = lambda x: math.log(max(x, 1e-9)); HL = {}
def ff(c, k):
    for i in range(k, max(k-6, -1), -1):
        if np.isfinite(c[i]): return float(c[i])
    return np.nan
for s, t, d in EV:
    X = K[s]; c = lc[s]; q, n, bq = X[3], X[4], X[5]; S_ = lambda v, a, b: float(np.nansum(v[max(a, 0):b])); t1 = t+1; at = lambda k: ff(c, k) if k >= 0 else np.nan; x0 = at(t); r = lambda w: x0-at(t-w); sh = lambda a, b: S_(bq, a, b)/max(S_(q, a, b), 1)
    if s not in HL: HL[s] = (np.log(X[0]).astype(float), np.log(X[1]).astype(float))
    h, l = HL[s]; w = np.diff(c[max(t-1440, 0):t-4:5]); sg = float(np.sqrt(np.nanmean(w**2)))+1e-5; v5, v60 = S_(q, t1-5, t1), S_(q, t1-65, t1-5)/12+1; F = [r(1), r(5), at(t-5)-at(t-20), at(t-5)-at(t-65), at(t-5)-at(t-245), at(t-5)-at(t-1445), sg, mk[t]-mk[t-5], mk[t]-mk[t-60], br[t], ff(btc, t)-ff(btc, t-5), sh(t, t1), sh(t1-5, t1), sh(t1-65, t1-5), lg(v5/v60), lg(v5/max(S_(q, t1-1440, t1), 1)), lg((v5+1)/(S_(n, t1-5, t1)+1))-lg((v60*12+1)/(S_(n, t1-65, t1-5)+1))]
    k = (t1*60)//300; m = MT.get(s); g = lambda i, a: m[i, a] if 0 <= a < N5 else np.nan
    if m is not None and k < N5:
        with np.errstate(all="ignore"): o = np.log(m[0]) if False else None; L = lambda i, a, b: float(np.log(g(i, a))-np.log(g(i, b))); F += [L(0, k, k-1), L(0, k, k-3), L(0, k, k-12), L(0, k, k-288), float(np.log(g(1, k))), L(1, k, k-12), L(2, k, k-12)]
    else: F += [np.nan]*7
    p = PR.get(s); F += [ff(p, t), ff(p, t)-ff(p, t-5)] if p is not None else [np.nan]*2; f = FD.get(s); z = f[f[:, 0] <= t+.5] if f is not None and len(f) else []; F.append(float(z[-1, 2]) if len(z) else np.nan)
    F += [float(np.nanmax(h[t-1445:t-5])-x0), float(x0-np.nanmin(l[t-1445:t-5])), float(np.nanmax(h[max(t-W7, 0):t-5])-x0), float(x0-np.nanmin(l[max(t-W7, 0):t-5]))] if t >= 1450 else [np.nan]*4
    G_ = GT.get(s); kg = k-1; F += [float(G_[0, kg]/max(G_[2, kg], 1)), float(G_[1, kg]/max(G_[2, kg], 1))] if G_ is not None and 0 <= kg < N5 else [np.nan]*2; F += [(t//60) % 24, float(byt[t//5])]; ROW.append(F)
    j = rng.integers(len(big)); cj = BC[j]; o = [at(t+a)-x0 if t+a < N else np.nan for a in (1, 5, 15, 60, 240)]; o += [ff(cj, t+a)-ff(cj, t) for a in (5, 15, 60, 240)]
    for w_ in (.015, .03, .05): o += list(race(h, l, t, x0, w_, 240))
    OUT.append([T0+t1*60, NM.index(s), d]+o)

HERE = os.path.dirname(os.path.abspath(__file__)); LG = open(HERE+"/out/where_an2/log.txt").read().split("\n"); MD = json.loads(next(x for x in LG if x.startswith("@@"))[2:]); FU = json.loads(next(x for x in LG if x.startswith("@F"))[2:]); X_ = np.array(ROW, float); X_[~np.isfinite(X_)] = np.nan; O = np.array(OUT, float); d = O[:, 2]; XS = X_.copy(); IX = {n: i for i, n in enumerate(FN)}
for n in ("ход1", "ход5", "ход15до", "ход60до", "ход240до", "ход1440до", "рынок5", "рынок60", "биткоин5", "премия", "премия5", "фандинг"): XS[:, IX[n]] *= d
for n in ("покупки1", "покупки5", "покупки60до", "растут"): XS[:, IX[n]] = (XS[:, IX[n]]-.5)*d
u = d < 0
for a, b in (("верх1440", "низ1440"), ("верх7", "низ7")): XS[u, IX[a]], XS[u, IX[b]] = X_[u, IX[b]], X_[u, IX[a]]
XS = XS[:, [IX[n] for n in FU]]; Fq = {n: X_[:, i] for i, n in enumerate(FN)}; SIT = np.full(len(d), -1); ab = np.abs(Fq["ход5"])
for i, m in enumerate((Fq["рынок5"]*d >= ab/3, (d > 0) & (Fq["поз5"] <= -.005), (d < 0) & (Fq["поз5"] <= -.005), (d > 0) & (Fq["покупки5"] <= .5), (d < 0) & (Fq["покупки5"] >= .5), Fq["оборот5"] < math.log(3), d > 0, d < 0)): SIT[(SIT < 0) & m] = i
TP, SL = (.05, .10, .20, 9.), (.10, .20, .40); SGA = np.array([0.]*len(big)); DL5 = {s: np.diff(lc[s][::5]) for s in big}; rg = np.random.default_rng(9); R_ = []
@njit
def sim(h, l, c, t, lim, tp, sl):
    """шорт от закрытия минуты t: → ход цены, минут"""
    p = c[t]; up = p*(1+sl); dn = p*(1-tp); last = p
    for k in range(t+1, min(t+1+lim, len(c))):
        if not np.isfinite(c[k]): continue
        if h[k] >= up: return max(up, last)/p-1, k-t
        if l[k] < dn: return -tp, k-t
        last = c[k]
    return last/p-1, lim
def allb(s, t):
    X = K[s]; c = X[2].astype(float)
    if not np.isfinite(c[t]): return None
    f = FD.get(s); fu = lambda m: 0. if f is None or not len(f) else float(f[(f[:, 0] > t) & (f[:, 0] <= t+m), 2].sum()); o = []
    for tp in TP:
        for sl in SL: r, m = sim(X[0].astype(float), X[1].astype(float), c, t, 240, tp, sl); o.append(-r-.004+fu(m))
    r, m = sim(X[0].astype(float), X[1].astype(float), c, t, 240, 9., 99.); return [-r-.004+fu(240)]+o
BI = {s: i for i, s in enumerate(big)}; TS = np.array([e[1] for e in EV]); stm = collections.defaultdict(list); [stm[e[0]].append(e[1]) for e in EV]; SD5 = {}
def sgd(s, day):
    if (s, day) not in SD5: a = lc[s][max(day*1440-1440, 0):day*1440+1:5]; SD5[s, day] = float(np.sqrt(np.nanmean(np.diff(a)**2))) if np.isfinite(a).sum() > 100 else np.nan
    return SD5[s, day]
miss = [s for s in big if s not in FD]
with ThreadPoolExecutor(16) as p: FD.update(dict(p.map(fnd, miss)))
for key, z in MD.items():
    i, e, hz = map(int, key.split("|"))
    if hz != 240 or not z["ok"]: continue
    g = np.where((SIT == i) & (d == e))[0]; P = np.nan_to_num(np.clip((XS[g]-np.array(z["m"]))/np.array(z["s"]), -4, 4))@np.array(z["w"])+z["b"]; busy = {}
    for a, pr in zip(g, P):
        if abs(pr) < z["c"] or np.sign(pr)*e > 0: continue
        s, t, _ = EV[a]
        if t < busy.get(s, -1) or t+242 >= N: continue
        busy[s] = t+241; A_ = allb(s, t+1)
        if A_ is None: continue
        dy = t//1440; v = sgd(s, dy); cs = [x for x in big if x != s and np.isfinite(sgd(x, dy)) and abs(sgd(x, dy)/max(v, 1e-9)-1) <= .2 and np.isfinite(lc[x][t+1])]; B_ = allb(cs[rg.integers(len(cs))], t+1) if cs else None
        C_ = None; ts = [x for x in rg.integers(t-3*1440, t-1440, 12) if x >= 0 and np.isfinite(lc[s][x])] if t > 3*1440 else []; C_ = allb(s, int(ts[0])) if ts else None; nb = [float("nan")]*13; R_.append([T0+t*60, i, e, abs(pr), NM.index(s)]+A_+(B_ or nb)+(C_ or nb))
os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/chk_{MO}.npz", R=np.array(R_, float).reshape(-1, 5+39), NM=np.array(NM)); print("сделок", len(R_), "за %.0f с" % (time.time()-t_))
