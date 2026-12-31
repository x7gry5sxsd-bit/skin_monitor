"""Месяц: случайные монето-дни Binance по секундам → первый шаг бури, признаки и исходы. leaf_get.py ГОД-МЕСЯЦ. Правила — PREREG_LEAF.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import numpy, requests, pandas as pd; sys.path = _p
from lib import *
import leaf as Q, calendar, multiprocessing as mp, warnings; warnings.simplefilter("ignore")
V = "https://data.binance.vision/data/futures/um"; SP = "https://data.binance.vision/data/spot"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64)); mm = sys.argv[1]; PER = int(os.environ.get("PER", "130")); y, m = map(int, mm.split("-")); nd = calendar.monthrange(y, m)[1]; last = mm == "2026-12"; nd = 29 if last else nd; T0 = ts(y, m, 1) if "ts" in globals() else calendar.timegm((y, m, 1, 0, 0, 0)); PRE = 2880; T = nd*1440+PRE
NON = {"TQQQ", "AMC", "HK0700", "HK0992", "HK1810", "HK0625", "LYTE", "STXX", "COPPER", "NATGAS", "FLEX", "BBX", "CRWD", "FWDI", "BNC", "ANTHROPIC", "BTCDOM", "USDC"}
tf = {x["name"][:-5] for x in get(f"{G}/futures/usdt/contracts") or [] if x.get("contract_type")}; O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); sy = sorted(s for s in O["bn_fut_symbols"] if s.endswith("USDT") and s[:-4] not in tf and s[:-4] not in NON); DAYS = [f"{mm}-{d:02d}" for d in range(1, nd+1)]; dd = lambda k: time.strftime("%Y-%m-%d", time.gmtime(T0+k*86400))
def z(u, raw=False):
    for k in range(5):
        try:
            r = S.get(u, timeout=90)
            if r.status_code == 200: f = zipfile.ZipFile(io.BytesIO(r.content)); b = f.read(f.namelist()[0]); return b if raw else b.decode().splitlines()
            if r.status_code in (403, 404): return None
        except Exception: pass
        time.sleep(1+k)
def one(s):
    A = {k: np.full(T, np.nan, np.float32) for k in ("c", "h", "l")}; A.update({k: np.zeros(T, np.float32) for k in ("q", "n")}); got = 0; us = [f"{V}/daily/klines/{s}/1m/{s}-1m-{dd(k)}.zip" for k in ((-2, -1) if not last else range(-2, nd))]
    x0 = z(f"{V}/monthly/klines/{s}/1m/{s}-1m-{mm}.zip") if not last else None
    if not last and x0 is None: return None
    for u in [None]*(x0 is not None)+us:
        x = x0 if u is None else z(u)
        if x is None: continue
        a = np.array([[float(v) for v in l.split(",")[:11]] for l in x if l[0].isdigit()]); j = ((a[:, 0]//1000-T0)//60).astype(int)+PRE; k = (j >= 0) & (j < T); j, a = j[k], a[k]; got += len(j)
        for n_, i in (("h", 2), ("l", 3), ("c", 4), ("q", 7), ("n", 8)): A[n_][j] = a[:, i]
    return A if got > 4*1440 and A["q"].sum()/(got/1440) > 1e6 else None
t_ = time.time(); R = {}
with ThreadPoolExecutor(12) as ex:
    for s, a in zip(sy, ex.map(one, sy)):
        if a is not None: R[s] = a
nm = sorted(R); print(mm, "монет", len(nm), "за", round(time.time()-t_), "с", flush=True)
def ff(a): ix = np.where(np.isfinite(a), np.arange(a.shape[1]), 0); np.maximum.accumulate(ix, 1, out=ix); return a[np.arange(len(a))[:, None], ix]
C = np.stack([R[s]["c"] for s in nm]); live = np.isfinite(C); LC = np.log(ff(C)); LH = np.where(live, np.log(np.stack([R[s]["h"] for s in nm])), LC); LL = np.where(live, np.log(np.stack([R[s]["l"] for s in nm])), LC); QV = np.stack([R[s]["q"] for s in nm]); NT = np.stack([R[s]["n"] for s in nm]); R.clear(); first = np.where(live.any(1), live.argmax(1), T); liq = QV[:, :].sum(1) > 0
with np.errstate(all="ignore"): dl = np.diff(LC, axis=1, prepend=np.nan); MK1 = np.nan_to_num(np.nanmean(np.clip(np.where(live, dl, np.nan), -.05, .05), 0)); CM = np.cumsum(MK1)
rng = np.random.default_rng(y*100+m); JOB = []
for d in range(nd):
    a, b = PRE+(d-1)*1440, PRE+d*1440; q = QV[:, a:b].sum(1); n = NT[:, a:b].sum(1); v = np.nanstd(np.diff(LC[:, a:b:5], axis=1), axis=1); ok = (first <= b-2880) & (q >= 3e6) & (n < 2.5e6) & live[:, b-30:b].any(1) & np.isfinite(v)
    i = np.where(ok)[0]
    if len(i) < 20: continue
    w = np.clip(v[i], np.quantile(v[i], .1), np.quantile(v[i], .95)); JOB += [(int(k), d) for k in rng.choice(i, min(PER, len(i)), replace=False, p=w/w.sum())]
def big(k):
    """BTC и ETH по секундам: спот"""
    o = {}
    for c in ("BTC", "ETH"):
        x = z(f"{SP}/daily/klines/{c}USDT/1s/{c}USDT-1s-{dd(k)}.zip", True); p = np.full(86400, np.nan)
        if x: f = pd.read_csv(io.BytesIO(x), header=None, usecols=[0, 4]); t = f[0].values.astype(np.int64); t = t//1000000 if t[0] > 1e14 else t//1000; j = t-(T0+k*86400); g = (j >= 0) & (j < 86400); p[j[g]] = np.log(f[4].values[g])
        o[c] = pd.Series(p).ffill().bfill().values.astype(np.float32) if np.isfinite(p).any() else None
    return o
with ThreadPoolExecutor(6) as ex: BIG = list(ex.map(big, range(nd)))
IB, IE = nm.index("BTCUSDT"), nm.index("ETHUSDT")
def work(J):
    i, d = J; s = nm[i]; b = z(f"{V}/daily/aggTrades/{s}/{s}-aggTrades-{dd(d)}.zip", True)
    if b is None: return None
    x = pd.read_csv(io.BytesIO(b), header=None, usecols=[1, 2, 5, 6], low_memory=False)
    if not str(x.iloc[0, 1]).replace(".", "").isdigit(): x = x.iloc[1:]
    t = x[5].astype(np.int64).values/1e3-(T0+d*86400); p = x[1].astype(float).values; v = p*x[2].astype(float).values; sd = np.where(x[6].astype(str).str.lower().values == "true", -1., 1.); o = np.argsort(t, kind="stable"); t, p, v, sd = t[o], p[o], v[o], sd[o]; j = np.clip(t.astype(int), 0, 86399)
    f = np.diff(sd) != 0; u = (sd[1:]*np.diff(np.log(p)))[f]; hs = float(np.clip(np.median(u)/2, 0, .003)) if f.sum() > 50 else 0.; lp = np.log(p)-sd*hs; P = np.full(86400, np.nan); P[j] = lp; P = pd.Series(P).ffill().bfill().values          # в секунде остаётся последняя сделка
    A = dict(p=P, b=np.bincount(j, v*(sd > 0), 86400), s=np.bincount(j, v*(sd < 0), 86400), n=np.bincount(j, minlength=86400).astype(float), x=np.zeros(86400)); np.maximum.at(A["x"], j, v)
    off = PRE+d*1440; oi = np.full(T, np.nan); ls = oi.copy(); a0 = off-1445
    for k in (d-1, d):
        for l in z(f"{V}/daily/metrics/{s}/{s}-metrics-{dd(k)}.zip") or []:
            q = l.split(",")
            if not q[0].startswith("20"): continue
            u = (calendar.timegm(time.strptime(q[0], "%Y-%m-%d %H:%M:%S"))-T0)//60+1+PRE
            if 0 <= u < T:
                try: oi[u] = math.log(float(q[2])); ls[u] = math.log(float(q[6]))
                except Exception: pass
    oi, ls = pd.Series(oi).ffill().values, pd.Series(ls).ffill().values; fr = np.full(T, np.nan)
    M = dict(lc=LC[i], lh=LH[i], ll=LL[i], q=QV[i], oi=oi, lsr=ls, fr=FR.get(s, fr), off=off); Sm = np.repeat([Q.scale(LC[i], off+k-1) for k in range(1440)], 60); n60 = np.convolve(A["n"], np.ones(60))[:86400]
    DP = None; w = z(f"{V}/daily/bookDepth/{s}/{s}-bookDepth-{dd(d)}.zip", True)
    if w:
        try: g = pd.read_csv(io.BytesIO(w)); g["t"] = (pd.to_datetime(g["timestamp"]).astype("datetime64[s]").astype("int64")-(T0+d*86400)).values; g["percentage"] = g["percentage"].astype(float); DP = g.pivot_table(index="t", columns="percentage", values="notional", aggfunc="last").sort_index()
        except Exception: DP = None
    def dep(u, dr, lag=3):
        o = {f"С {k}": np.nan for k in ("перевес 1", "перевес 2", "перевес 5", "впереди 1", "меняется")}
        if DP is None: return o
        k = DP.index.searchsorted(u-lag, "right")-1
        if k < 0 or u-DP.index[k] > 120: return o
        r = DP.iloc[k]; f_ = lambda c: float(r.get(c, np.nan))
        for c in (1, 2, 5): o[f"С перевес {c}"] = np.log((f_(dr*c)+1)/(f_(-dr*c)+1))
        o["С впереди 1"] = np.log((f_(dr*1.)+1)/(np.nanmean(QV[i][off+u//60-1440:off+u//60])+1))
        if k >= 4: o["С меняется"] = np.log((f_(dr*1.)+1)/(float(DP.iloc[max(k-10, 0):k][dr*1.].mean())+1)) if dr*1. in DP.columns else np.nan
        return o
    B = {}
    for c, k, h in (("btc", "BTC", IB), ("eth", "ETH", IE)):
        if BIG[d][k] is not None: B[c] = BIG[d][k]
    ev = Q.find(P, n60, Sm, last=86400-1300); mem = []; out = []
    nr = np.random.default_rng(i*1000+d); ps = [(int(u), 1 if P[u] > P[u-60] else -1, int(u-60)) for u in nr.integers(960, 86400-1300, len(ev)) if P[u] != P[u-60]]
    for real, E in ((1, ev), (0, ps)):
        for u, dr, a in E:
            if a < 1: continue
            j0 = off+a//60-1; Sg = Q.scale(LC[i], j0); jm = off+u//60-1; bb = dict(B, btcS=Q.scale(LC[IB], jm), ethS=Q.scale(LC[IE], jm)); mk = {"рынок 5": (CM[j0]-CM[j0-5])/bb["btcS"], "рынок 60": (CM[j0]-CM[j0-60])/bb["btcS"], "BTC 900": (LC[IB, j0]-LC[IB, j0-15])/bb["btcS"]/4, "BTC 14400": (LC[IB, j0]-LC[IB, j0-240])/bb["btcS"]/15, "час": u/3600}
            F = Q.pre(A, M, a, u, dr, Sg, mk, (len([1 for q in mem if q[0] < u-300]), np.mean([q[1] for q in mem if q[0] < u-300][-5:]) if any(q[0] < u-300 for q in mem) else np.nan)); F.update(Q.step(A, M, a, u, dr, Sg, bb)); F.update(dep(a, dr))
            row = list(F.values()); Y = []; Z = []
            for t in Q.TAU:
                Z += list((Q.after(A, M, a, u, t, dr, Sg, bb) if t else {}).values()) if t else []
                for dl_ in ((2, 10) if t == 0 else (2,)):
                    e = u+t+dl_; x = dr*(P[e:e+901]-P[e]); k = Sg*np.sqrt(15); iu, id_ = np.where(x >= k)[0], np.where(x <= -k)[0]; iu, id_ = iu[0] if len(iu) else 9999, id_[0] if len(id_) else 9999; Y += [x[60], x[300], x[900], np.sign(id_-iu), (CM[off+(e+900)//60-1]-CM[off+e//60-1])*dr]
            # конец бури: через 5, 15, 30 минут после шага
            Es = []
            for c in (300, 900, 1800):
                e = u+c
                if e+900 >= 86400: Es += [np.nan]*9; continue
                rv = lambda a_, b_: np.log(np.sqrt(np.mean(np.diff(P[a_:b_+1:10])**2)*6+1e-10)/Sg); vq = lambda a_, b_: np.log((A["b"][a_:b_].sum()+A["s"][a_:b_].sum()+1)/(b_-a_)/((np.nanmean(M["q"][j0-1439:j0+1])+1)/60)+1e-3); w_ = dr*(P[u:e+1]-P[a]); ex = w_.max()
                Es += [rv(e-300, e), rv(e-60, e), rv(u, u+300), vq(e-300, e), vq(e-60, e), vq(u, u+300), w_[-1]/ex if ex > 0 else np.nan, rv(e, e+900), float((dr*(P[e+1:e+901]-P[a])).max() > ex)]
            if real: mem.append((u, dr*(P[u+302]-P[u+2])/(Sg*np.sqrt(5))))
            out.append((row, Z, Y, Es, (T0+d*86400+u, i, dr, real, Sg, hs)))
    return out, list(F) if out else None
# фандинг: ставка на начало каждой минуты
FR = {}
def fund(s):
    f = np.full(T, np.nan)
    if last:
        c = s[:-4]; c = c if get(f"{G}/futures/usdt/contracts/{c}_USDT") else c.replace("1000000", "").replace("1000", "").replace("1M", ""); E = [(int(x["t"]), float(x["r"])) for x in get(f"{G}/futures/usdt/funding_rate", contract=f"{c}_USDT", limit=1000, **{"from": T0-172800, "to": T0+nd*86400}) or []]
    else: E = [(int(p[0])//1000, float(p[2])) for p in (l.split(",") for l in z(f"{V}/monthly/fundingRate/{s}/{s}-fundingRate-{mm}.zip") or []) if p[0].isdigit()]
    for t, r in sorted(E): j = (t-T0)//60+PRE; 0 <= j < T and f.__setitem__(slice(j, None), r)
    return s, f
with ThreadPoolExecutor(8) as ex: FR = dict(ex.map(fund, sorted({nm[i] for i, _ in JOB})))
print("монето-дней", len(JOB), "готово к сделкам за", round(time.time()-t_), "с", flush=True)
def safe(J):
    try: return work(J)
    except Exception as e: return repr(e)[:200]
X, Zs, Y, Es, K = [], [], [], [], []; F = None; bad = collections.Counter(); t1 = time.time()
with mp.get_context("fork").Pool(4, maxtasksperchild=60) as pool:
    for n, r in enumerate(pool.imap_unordered(safe, JOB, 1)):
        if isinstance(r, str) or r is None: bad[r or "нет архива"] += 1; continue
        o, f = r; F = F or f
        for a, b, c, d, e in o: X.append(a); Zs.append(b); Y.append(c); Es.append(d); K.append(e)
        if n % 200 == 0: print(n, "событий", len(X), round(time.time()-t1), "с", dict(bad), flush=True)
os.makedirs("data", exist_ok=True); print("событий", len(X), "сбои", bad.most_common(5)); np.savez_compressed(f"data/l{mm}.npz", X=np.array(X, np.float32), Z=np.array(Zs, np.float32), Y=np.array(Y, np.float32), E=np.array(Es, np.float32), K=np.array(K, np.float64), F=np.array(F), S=np.array([s[:-4] for s in nm]))
