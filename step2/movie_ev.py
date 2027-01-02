"""Кино бурь: 30 минут до и 30 после, исходы от каждой минуты. PREREG_MOVIE.md. Аргумент: ГГГГ-ММ"""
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
    d = pd.concat([pd.read_csv(io.BytesIO(x), header=0 if x[:4] == b"open" else None, names=KC, usecols=[0, 1, 2, 3, 4, 5, 7, 8, 10]) for x in P]); t = d["t"].to_numpy(float); t = t/(1e3 if t[0] < 1e14 else 1e6); k = ((t-T0)//60).astype(int); g = (k >= 0) & (k < N); X = np.full((8, N), np.nan, np.float32)
    for a, c in enumerate(("h", "l", "c", "q", "n", "bq", "o", "v")): X[a, k[g]] = d[c].to_numpy(float)[g]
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
print("позиции", len(MT), "премия", sum(v is not None for v in PR.values()), "фандинг", sum(v is not None for v in FD.values()), "за %.0f с" % (time.time()-t_), flush=True); 

PRE, POST, LIM = 30, 30, 240; WS = (.02, .03, .05); E5 = {s: lc[s][4::5] for s in big}; rng = np.random.default_rng(Y*100+M); DY = ND+1
# кто эта монета: обычный размах и связь с рынком за прошлые сутки, на каждый час
mk5 = mk[4::5]; SG = {}; CR = {}; VO_ = {}
for s in big:
    c5 = np.diff(E5[s], prepend=np.nan); m5 = np.diff(mk5, prepend=np.nan); g = np.isfinite(c5) & np.isfinite(m5); a, b = np.where(g, np.clip(c5, -.1, .1), 0.), np.where(g, m5, 0.); cs = lambda x: np.concatenate([[0.], np.cumsum(x.astype(float))]); A2, B2, AB, NN = cs(a*a), cs(b*b), cs(a*b), cs(g); H = np.arange(0, len(c5)+1, 12); lo = np.maximum(H-288, 0); n_ = np.maximum(NN[H]-NN[lo], 1)
    va, vb, ab = (A2[H]-A2[lo])/n_, (B2[H]-B2[lo])/n_, (AB[H]-AB[lo])/n_; SG[s] = np.where(n_ > 100, np.sqrt(va), np.nan); CR[s] = np.where(n_ > 100, ab/np.sqrt(va*vb+1e-18), np.nan); q = np.nan_to_num(K[s][3]).astype(float); cq = cs(q); HM = np.minimum(H*5, N); VO_[s] = (cq[HM]-cq[np.maximum(HM-1440, 0)])
SGM = np.stack([SG[s] for s in big])
@njit
def sim(o, h, l, c, t0, px, w, lim, ft, fr):
    """вход в начале минуты t0 по px → итог лонга и шорта (ход + фандинг, без издержек), минуты"""
    up = px*(1+w); dn = px*(1-w); rl = np.nan; rs = np.nan; ml = lim; ms = lim; last = px; fu = 0.
    for k in range(t0, min(t0+lim, len(c))):
        for q in range(len(ft)):
            if ft[q] > k-1 and ft[q] <= k and k > t0: fu += fr[q]
        if not np.isfinite(c[k]): continue
        a = h[k] >= up; b = l[k] <= dn
        if k == t0: a = c[k] >= up; b = c[k] <= dn                       # в минуту входа — только её конец
        if a or b:
            hi = max(up, o[k]) if k > t0 else c[k]; lo = min(dn, o[k]) if k > t0 else c[k]
            if np.isnan(rl): rl = (lo/px-1 if b else w)-fu; ml = k-t0
            if np.isnan(rs): rs = (1-hi/px if a else w)+fu; ms = k-t0
            return rl, rs, ml, ms
        last = c[k]
    return last/px-1-fu, 1-last/px+fu, lim, lim
NO = np.zeros(0); CHN = ["ход", "размах", "оборот", "покупки", "сделки", "рынок", "биткоин", "растут", "премия", "премия_ход", "позиции", "лонги", "где закрылась", "от бури"]; STN = ["сторона", "размах5", "оборот24", "связь", "ход15до", "ход60до", "ход240до", "ход1440до", "верх1440", "низ1440", "лонги/шорты", "поз60", "поз1440", "фандинг", "до фандинга", "час_s", "час_c", "рынок1440"]+[f"сит{i}" for i in range(8)]
OC = ["л2", "ш2", "м2", "л3", "ш3", "м3", "л5", "ш5", "м5", "r5", "r15", "r60", "r240", "сл3", "сш3", "сл5", "сш5"]; C_ = []; S_ = []; O_ = []; I_ = []
def ffill(c): i = np.where(np.isfinite(c), np.arange(len(c)), 0); np.maximum.accumulate(i, out=i); return c[i]
mr = np.diff(mk, prepend=0).astype(np.float32); cb = ffill(btc.astype(float)); rb = np.diff(cb, prepend=cb[0]); BYS = collections.defaultdict(list); [BYS[s].append((t, d)) for s, t, d in EV]; t_ = time.time()
for s, L in BYS.items():
    X = K[s]; h, l, c, q, n, bq, o, v = (x.astype(float) for x in X); c_ = ffill(np.log(c)); q0, n0 = np.nan_to_num(q), np.nan_to_num(n); vw = np.where(v > 0, q/np.maximum(v, 1e-12), np.nan); cq, cn = np.concatenate([[0.], np.cumsum(q0)]), np.concatenate([[0.], np.cumsum(n0)]); pm = PR.get(s); pm = ffill(pm.astype(float)) if pm is not None else np.full(N, np.nan); m = MT.get(s); fd = FD.get(s); fd = fd if fd is not None and len(fd) else np.zeros((0, 3)); i0 = big.index(s); ro = o/np.where(v > 0, vw, np.nan) if False else None
    for t, d in L:
        t1 = t+1; a, b = t1-1-PRE, t1+POST; H = t//60
        sg = SG[s][H]
        if a < 1445 or b+LIM+2 >= N or not np.isfinite(sg) or sg <= 0: continue
        sg = max(sg, 3e-4); s1 = sg/math.sqrt(5); z = np.arange(a, b); r = c_[z]-c_[z-1]; ok = np.isfinite(c[z]); rg_ = np.where(ok, np.log(np.maximum(h[z], 1e-12)/np.maximum(l[z], 1e-12)), 0.); qa = (cq[t1-5]-cq[max(t1-1445, 0)])/1440+1; na = (cn[t1-5]-cn[max(t1-1445, 0)])/1440+.1; with_ = q0[z] > 0
        F = np.zeros((len(CHN), len(z)), np.float32); F[0] = np.clip(r/s1, -25, 25); F[1] = np.clip(rg_/s1, 0, 40); F[2] = np.log((q0[z]+.02*qa)/qa); F[3] = np.where(with_, bq[z]/np.maximum(q0[z], 1e-9)-.5, 0); F[4] = np.log((n0[z]+.02*na)/na)-F[2]; F[5] = np.clip(mr[z]*1e3, -20, 20); F[6] = np.clip(rb[z]*1e3, -20, 20); F[7] = br[z]-.5; F[8] = np.clip(pm[z]*100, -5, 5); F[9] = np.clip((pm[z]-pm[z-1])*1e3, -20, 20); k5 = ((z+1)*60)//300; kb = max((t1-5)*60//300, 0); g = k5 < N5
        if m is not None:
            with np.errstate(all="ignore"): F[10] = np.clip(100*np.log(m[0][np.minimum(k5, N5-1)]/m[0][kb]), -30, 30); F[11] = np.clip(10*np.log(m[1][np.minimum(k5, N5-1)]/m[1][kb]), -10, 10)
        else: F[10:12] = np.nan
        F[12] = np.where(ok & (h[z] > l[z]), (c[z]-l[z])/np.maximum(h[z]-l[z], 1e-12)-.5, 0); F[13] = np.clip((c_[z]-c_[t-5])/sg, -40, 40)
        x0 = c_[t]; at = lambda w: c_[t]-c_[max(t-w, 0)]; hh, ll = np.nanmax(h[t-1445:t-5]), np.nanmin(l[t-1445:t-5]); kk = t1*60//300; L_ = lambda i, u, w: float(np.log(m[i, u]/m[i, w])) if m is not None and 0 <= w and u < N5 and m[i, u] > 0 and m[i, w] > 0 else np.nan; nf = fd[fd[:, 0] > t+.5]; pf = fd[fd[:, 0] <= t+.5]; s5 = float(np.sum(bq[t1-5:t1]))/max(float(np.sum(q0[t1-5:t1])), 1) if np.isfinite(bq[t1-5:t1]).any() else .5; s5 = float(np.nansum(bq[t1-5:t1]))/max(float(q0[t1-5:t1].sum()), 1); v5, v60 = q0[t1-5:t1].sum(), q0[t1-65:t1-5].sum()/12+1; oi5 = L_(0, kk, kk-1); m5 = mk[t]-mk[t-5]; r5 = at(5); st = -1
        for i, y in enumerate((m5*d >= abs(r5)/3, d > 0 and oi5 <= -.005, d < 0 and oi5 <= -.005, d > 0 and s5 <= .5, d < 0 and s5 >= .5, math.log(max(v5, 1e-9)/v60) < math.log(3), d > 0, d < 0)):
            if y: st = i; break
        hr = ((T0+t1*60) % 86400)/86400*2*math.pi; ST = [d, math.log(sg), math.log(VO_[s][H]+1), CR[s][H], (c_[t-5]-c_[t-20])/sg, (c_[t-5]-c_[t-65])/sg, (c_[t-5]-c_[t-245])/sg, (c_[t-5]-c_[t-1445])/sg, (math.log(hh)-x0)/sg, (x0-math.log(ll))/sg, math.log(m[1, kk]) if m is not None and kk < N5 and m[1, kk] > 0 else np.nan, 100*L_(0, kk, kk-12), 100*L_(0, kk, kk-288), 1e4*float(pf[-1, 2]) if len(pf) else 0., (float(nf[0, 0])-t)/60 if len(nf) else 4., math.sin(hr), math.cos(hr), (mk[t]-mk[t-1440])*100]+[1. if i == st else 0. for i in range(8)]
        # соперник: монета с таким же размахом
        cs_ = np.where(np.abs(SGM[:, H]/sg-1) <= .25)[0]; cs_ = cs_[cs_ != i0]; j = big[rng.choice(cs_)] if len(cs_) else None; ho, hi_, lo_, co, qo, vo = (K[j][6], K[j][0], K[j][1], K[j][2], K[j][3], K[j][7]) if j else (None,)*6
        Q = np.full((POST+1, len(OC)), np.nan, np.float32); ff_ = fd[(fd[:, 0] > t) & (fd[:, 0] < t+300)]
        for mm in range(POST+1):
            e = t1+mm; px = vw[e]
            if not np.isfinite(px): continue
            row = []
            for w in WS: rl, rs, ml, ms = sim(o, h, l, c, e, px, w, LIM, ff_[:, 0], ff_[:, 2]); row += [rl, rs, ml]
            lp = math.log(px); row += [c_[e+u]-lp for u in (5, 15, 60, 240-1)]
            if j and vo[e] > 0:
                pj = float(qo[e]/vo[e])
                for w in (.03, .05): rl, rs, ml, ms = sim(ho, hi_, lo_, co, e, pj, w, LIM, NO, NO); row += [rl, rs]
            else: row += [np.nan]*4
            Q[mm] = row
        C_.append(F.astype(np.float16)); S_.append(ST); O_.append(Q.astype(np.float16)); I_.append((T0+t1*60, i0, d, st, sg))
os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/mov_{MO}.npz", C=np.stack(C_), S=np.array(S_, np.float32), O=np.stack(O_), I=np.array(I_, float), NM=np.array(big), CHN=np.array(CHN), STN=np.array(STN), OC=np.array(OC)); C = np.stack(C_); O = np.stack(O_); print("кино", C.shape, O.shape, "за %.0f с" % (time.time()-t_), "пустых кадров", {n: round(float(np.isnan(C[:, i]).mean()), 3) for i, n in enumerate(CHN) if np.isnan(C[:, i]).any()}, "исходов пустых %.3f" % np.isnan(O[:, :, 3]).mean(), "бесконечных", int(np.isinf(C).sum()), flush=True); print("проверка: средний лонг/шорт ±3%% на минуте 0: %+.3f%% / %+.3f%%; верх раньше %.1f%%" % (100*np.nanmean(O[:, 0, 3]), 100*np.nanmean(O[:, 0, 4]), 100*np.nanmean(O[:, 0, 3] > .029)), "размер", os.path.getsize(f"give/mov_{MO}.npz")//10**6, "МБ")
