"""Месяц ветра: сделки монет, индексов, акций, металлов и нефти на Binance по секундам. wind_get.py ГОД-МЕСЯЦ. Правила — PREREG_WIND.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import numpy, requests, pandas as pd; sys.path = _p
from lib import *
import leaf as Lf, calendar, multiprocessing as mp, warnings; warnings.simplefilter("ignore")
V = "https://data.binance.vision/data/futures/um"; SP = "https://data.binance.vision/data/spot"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64)); mm = sys.argv[1]; ND = int(os.environ.get("ND", "0")); y, m = map(int, mm.split("-")); nd = calendar.monthrange(y, m)[1]; last = mm == "2026-12"; nd = 29 if last else nd; T0 = calendar.timegm((y, m, 1, 0, 0, 0)); PRE = 8*1440; T = nd*1440+PRE
WIND = ["QQQ", "SPY", "SOXL", "NVDA", "TSLA", "MU", "MSTR", "COIN", "CRCL", "EWY", "XAU", "XAG", "CL", "EUR"]; NW = len(WIND)
CO = json.load(open("step2/wind_coins.json")); COIN = ["BTC", "ETH"]+[c for c in CO if c not in ("BTC", "ETH")]; AS = COIN+WIND; NC = len(COIN); dd = lambda k: time.strftime("%Y-%m-%d", time.gmtime(T0+k*86400)); sym = lambda a: a+"USDT"
def z(u, raw=False):
    for k in range(5):
        try:
            r = S.get(u, timeout=120)
            if r.status_code == 200: f = zipfile.ZipFile(io.BytesIO(r.content)); b = f.read(f.namelist()[0]); return b if raw else b.decode().splitlines()
            if r.status_code in (403, 404): return None
        except Exception: pass
        time.sleep(1+k)
base = lambda a: SP if a == "EUR" else V
def kl(a):
    """минутные закрытия с запасом 8 дней"""
    c = np.full(T, np.nan); us = [f"{base(a)}/daily/klines/{sym(a)}/1m/{sym(a)}-1m-{dd(k)}.zip" for k in range(-8, 0 if not last else nd)]+([] if last else [f"{base(a)}/monthly/klines/{sym(a)}/1m/{sym(a)}-1m-{mm}.zip"])
    for u in us:
        for l in z(u) or []:
            if not l[0].isdigit(): continue
            p = l.split(",", 5); t = int(p[0]); t = t//1000000 if t > 1e14 else t//1000; j = (t-T0)//60+PRE
            if 0 <= j < T: c[j] = float(p[4])
    return pd.Series(np.log(c)).ffill().values
t_ = time.time()
with ThreadPoolExecutor(12) as ex: LC = np.stack(list(ex.map(kl, AS)))
print(mm, "минуты", LC.shape, "есть:", [a for a, c in zip(AS, LC) if np.isfinite(c).mean() > .5].__len__(), "нет:", [a for a, c in zip(AS, LC) if np.isfinite(c).mean() <= .5], round(time.time()-t_), "с", flush=True)
R1 = np.nan_to_num(np.clip(np.diff(LC, axis=1, prepend=LC[:, :1]), -.03, .03))
def betas(d):
    """чувствительность по пяти минутам за прошлые 7 дней: к BTC (одна) и ко всем ветрам сразу (гребневая)"""
    a, b = PRE+(d-7)*1440, PRE+d*1440; x = R1[:, a:b].reshape(len(AS), -1, 5).sum(2); W, C = x[NC:], x[:NC]; bb = (C@C[0])/(C[0]@C[0]+1e-12); ok = W.std(1) > 1e-6; s = W.std(1)+1e-12; Z_ = W/s[:, None]*ok[:, None]; A = Z_@Z_.T+.1*Z_.shape[1]*np.eye(NW); g = np.linalg.solve(A, Z_@C.T).T/s*ok; return bb.astype(np.float32), g.astype(np.float32)
MIDF = 1.
def trades(a, d):
    b = z(f"{base(a)}/daily/aggTrades/{sym(a)}/{sym(a)}-aggTrades-{dd(d)}.zip", True)
    if b is None: return None
    x = pd.read_csv(io.BytesIO(b), header=None, usecols=[1, 2, 5, 6], low_memory=False)
    if not str(x.iloc[0, 1]).replace(".", "").isdigit(): x = x.iloc[1:]
    t = x[5].astype(np.int64).values; t = t//1000 if t[0] > 1e14 else t; t = t/1e3-(T0+d*86400); p = x[1].astype(float).values; v = p*x[2].astype(float).values; s = np.where(x[6].astype(str).str.lower().values == "true", -1., 1.); o = np.argsort(t, kind="stable"); t, p, v, s = t[o], p[o], v[o], s[o]; f = np.diff(s) != 0; u = (s[1:]*np.diff(np.log(p)))[f]; hs = float(np.clip(np.median(u)/2, 0, .003)) if f.sum() > 50 else 0.; trades.hs = hs; return t, np.log(p)-s*hs*MIDF, v*s, v
def grid(t, x, n, k): g = np.full(n, np.nan); j = np.clip((t*k).astype(np.int64), 0, n-1); g[j] = x; return pd.Series(g).ffill().values
ET = lambda d: 14400 if "2026-03-08" <= dd(d) < "2026-11-01" else 18000
DL = (-60, -30, -10, -5, -2, -1, .1, .2, .5, 1, 2, 3, 5, 10, 20, 30, 60, 120, 300, 600, 900); EO = (-1800, -900, -300, -60, -30, -10, -5, -1, 0, 1, 2, 3, 5, 10, 20, 30, 60, 120, 300, 600, 900, 1800, 3600); K4 = (5, 30, 120, 600)
def day(d):
    n1 = 86400; P = np.full((len(AS), n1), np.nan); F_ = np.zeros((len(AS), n1), np.float32); Vv = np.zeros((len(AS), n1), np.float32); P10 = {}; TK, HS, SD = {}, {}, {}
    for i, a in enumerate(AS):
        r = trades(a, d)
        if r is None or len(r[0]) < 300: continue
        t, p, sv, v = r; P[i] = grid(t, p, n1, 1)
        if i < NC: b_ = sv > 0; f = np.diff(b_.astype(int)) != 0; TK[i] = (t, p, 0); HS[i] = 0; SD[i] = (t[b_], p[b_]+trades.hs, t[~b_], p[~b_]-trades.hs)
        j = np.clip(t.astype(int), 0, n1-1); F_[i] = np.bincount(j, sv, n1); Vv[i] = np.bincount(j, v, n1)
        if i < 8 or i >= NC: P10[i] = grid(t, p, n1*10, 10).astype(np.float64)
    live = np.isfinite(P).mean(1) > .9; j0 = PRE+d*1440; Sm = np.array([Lf.scale(LC[i], j0) if np.isfinite(LC[i, j0-1441:j0+1]).all() else np.nan for i in range(len(AS))]); bb, g = betas(d); g = g*live[NC:]; rng = np.random.default_rng(y*10000+m*100+d); out = dict(d=d, live=live, S=Sm, b=bb, g=g)
    et = ET(d); ix = np.where(live[:NC] & np.isfinite(Sm[:NC]))[0]; Y, K = [], []
    for s in np.sort(rng.integers(3600, n1-940, 600)):
        if not np.isfinite(P[ix, s-601]).all(): continue
        row = np.full((len(ix), 13), np.nan)
        for q, i in enumerate(ix):
            t, p, v = TK[i]; h_ = HS[i]; tb, pb, ts, ps = SD[i]; f = lambda T_, X, a: (X[k], T_[k]-a) if (k := np.searchsorted(T_, a)) < len(T_) and T_[k]-a < 60 else (np.nan, np.nan); a = s+3; m0, w0 = f(t, p, a); b0, _ = f(tb, pb, a); s0, _ = f(ts, ps, a); row[q, 0] = w0
            for z_, h in enumerate((1, 5, 15)): m1, _ = f(t, p, a+60*h); b1, _ = f(tb, pb, a+60*h); s1_, _ = f(ts, ps, a+60*h); row[q, 1+4*z_:5+4*z_] = m1-m0, s1_-b0, s0-b1, P[i, s+2+60*h]-P[i, s+2]
        Y.append(row); K.append(np.c_[np.full(len(ix), T0+d*86400+s), ix, Sm[ix]])
    return dict(d=d, Y=np.concatenate(Y).astype(np.float32), K=np.concatenate(K), live=live, ev=[])
def safe(d):
    try: return day(d)
    except Exception as e:
        import traceback; return f"{dd(d)}: {traceback.format_exc()[-400:]}"
days = list(range(nd)) if not ND else list(range(3, 3+ND)); t1 = time.time(); O = []
with mp.get_context("fork").Pool(4, maxtasksperchild=2) as pool:
    for r in pool.imap_unordered(safe, days, 1):
        if isinstance(r, str): print("сбой", r, flush=True); continue
        O.append(r); print(dd(r["d"]), "живы", int(r["live"].sum()), "строк", len(r["Y"]), round(time.time()-t1), "с", flush=True)
O.sort(key=lambda r: r["d"]); os.makedirs("data", exist_ok=True); c = lambda k: np.concatenate([o[k] for o in O if len(o[k])])
np.savez_compressed(f"data/y{mm}.npz", Y=c("Y"), K=c("K")); print("готово", os.path.getsize(f"data/y{mm}.npz")//1e6, "МБ", round(time.time()-t_), "с")
