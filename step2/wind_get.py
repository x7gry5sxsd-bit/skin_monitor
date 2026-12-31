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
def trades(a, d):
    b = z(f"{base(a)}/daily/aggTrades/{sym(a)}/{sym(a)}-aggTrades-{dd(d)}.zip", True)
    if b is None: return None
    x = pd.read_csv(io.BytesIO(b), header=None, usecols=[1, 2, 5, 6], low_memory=False)
    if not str(x.iloc[0, 1]).replace(".", "").isdigit(): x = x.iloc[1:]
    t = x[5].astype(np.int64).values; t = t//1000 if t[0] > 1e14 else t; t = t/1e3-(T0+d*86400); p = x[1].astype(float).values; v = p*x[2].astype(float).values; s = np.where(x[6].astype(str).str.lower().values == "true", -1., 1.); o = np.argsort(t, kind="stable"); t, p, v, s = t[o], p[o], v[o], s[o]; f = np.diff(s) != 0; u = (s[1:]*np.diff(np.log(p)))[f]; hs = float(np.clip(np.median(u)/2, 0, .003)) if f.sum() > 50 else 0.; return t, np.log(p)-s*hs, v*s, v
def grid(t, x, n, k): g = np.full(n, np.nan); j = np.clip((t*k).astype(np.int64), 0, n-1); g[j] = x; return pd.Series(g).ffill().values
ET = lambda d: 14400 if "2026-03-08" <= dd(d) < "2026-11-01" else 18000
DL = (-60, -30, -10, -5, -2, -1, .1, .2, .5, 1, 2, 3, 5, 10, 20, 30, 60, 120, 300, 600, 900); EO = (-1800, -900, -300, -60, -30, -10, -5, -1, 0, 1, 2, 3, 5, 10, 20, 30, 60, 120, 300, 600, 900, 1800, 3600); K4 = (5, 30, 120, 600)
def day(d):
    n1 = 86400; P = np.full((len(AS), n1), np.nan); F_ = np.zeros((len(AS), n1), np.float32); Vv = np.zeros((len(AS), n1), np.float32); P10 = {}
    for i, a in enumerate(AS):
        r = trades(a, d)
        if r is None or len(r[0]) < 300: continue
        t, p, sv, v = r; P[i] = grid(t, p, n1, 1); j = np.clip(t.astype(int), 0, n1-1); F_[i] = np.bincount(j, sv, n1); Vv[i] = np.bincount(j, v, n1)
        if i < 8 or i >= NC: P10[i] = grid(t, p, n1*10, 10).astype(np.float64)
    live = np.isfinite(P).mean(1) > .9; j0 = PRE+d*1440; Sm = np.array([Lf.scale(LC[i], j0) if np.isfinite(LC[i, j0-1441:j0+1]).all() else np.nan for i in range(len(AS))]); bb, g = betas(d); g = g*live[NC:]; rng = np.random.default_rng(y*10000+m*100+d); out = dict(d=d, live=live, S=Sm, b=bb, g=g)
    # 1–2. порывы
    EV, RS = [], []
    for i in [k for k in P10 if (k == 0 or k >= NC) and live[k]]:
        p = P10[i]; r = np.r_[np.full(10, 0), p[10:]-p[:-10]]; r = np.nan_to_num(r); q = pd.Series(r[::10]**2).rolling(3600, min_periods=900).mean().shift(2).values; s = np.repeat(np.sqrt(q), 10)[:len(r)]; ok = np.where(np.abs(r) >= np.maximum(5*s, 3e-4))[0]; nx = 36000
        for k in ok:
            if k < nx or k > 864000-9100: continue
            nx = k+3000; dr = np.sign(r[k]); b0 = k-10; row = np.full((len(AS), len(DL)), np.nan, np.float32)
            for a in range(len(AS)):
                if not live[a]: continue
                if a in P10: q_ = P10[a]; row[a] = [q_[k+int(round(x*10))]-q_[b0] if x > 0 else q_[b0]-q_[b0+int(x*10)] for x in DL]
                else:
                    k1 = k//10-1; row[a] = [P[a, min(k1+1+int(np.ceil(x)), n1-1)]-P[a, k1] if x > 0 else P[a, k1]-P[a, k1+int(x)] for x in DL]
            EV.append((T0+d*86400+k/10, i, dr, abs(r[k]), s[k])); RS.append(row*dr)
    out["ev"] = np.array(EV, np.float64); out["rs"] = np.array(RS, np.float32)
    # 5. открытие и новости
    E = np.full((5, len(AS), len(EO)), np.nan, np.float32); et = ET(d)
    for q, h in enumerate((8.5, 9.5, 10, 14, 16)):
        s = int(h*3600)+et
        for u, o in enumerate(EO):
            if 0 <= s+o < n1: E[q, :, u] = P[:, s+o-1]-P[:, s-1]                                             # P[s-1] — последняя цена до удара часов
    out["et"] = E
    # 6. запоздание: связь секундных ходов с BTC, QQQ, SOXL, XAU при сдвиге 0…30 секунд, Нью-Йорк и остальное
    r = np.nan_to_num(np.diff(P, axis=1, prepend=P[:, :1])); r = np.clip(r, -.003, .003); us = np.zeros(n1, bool); us[int(9.5*3600)+et:16*3600+et] = time.gmtime(T0+d*86400).tm_wday < 5; L = np.zeros((2, 4, len(AS), 36), np.float32)
    for w, msk in enumerate((us, ~us)):
        if msk.sum() < 3600: continue
        ii = np.where(msk)[0]; ii = ii[(ii > 40) & (ii < n1-40)]
        for q, a in enumerate((0, NC, NC+2, NC+10)): x = r[a, ii]; x = (x-x.mean())/(x.std()+1e-12); L[w, q] = np.stack([((r[:, ii+k]-r[:, ii+k].mean(1, keepdims=True))/(r[:, ii+k].std(1, keepdims=True)+1e-12)@x)/len(ii) for k in range(-5, 31)], 1)
    out["lag"] = L
    # 3, 4, 7. случайные секунды: сторона
    cs = np.nan_to_num(np.cumsum(F_, 1, dtype=np.float64)); cv = np.cumsum(Vv, 1, dtype=np.float64); s1 = Sm/np.sqrt(60); hod = (n1//86400)*0
    def feats(s, i):
        """i — номера монет; всё до секунды s включительно. → (имена, матрица)"""
        F = {}; o = np.ones(len(i)); mk = live[:NC].copy(); mk[:2] = False
        for k in K4:
            q = np.sqrt(k); d_ = P[:, s]-P[:, s-k]; d_ = np.where(np.isfinite(d_), d_, 0); rc = d_[i]; M_ = d_[:NC][mk].mean(); We = g@d_[NC:]; F[f"С монета {k}"] = rc/(s1[i]*q); F[f"С BTC {k}"] = o*d_[0]/(s1[0]*q); F[f"С ETH {k}"] = o*d_[1]/(s1[1]*q); F[f"С рынок {k}"] = o*M_/(s1[0]*q); F[f"С не дошло BTC {k}"] = (bb[i]*d_[0]-rc)/(s1[i]*q)
            F[f"В ветер {k}"] = We[i]/(s1[i]*q); F[f"В не дошло {k}"] = (We[i]-rc)/(s1[i]*q); F[f"В не дошло до BTC {k}"] = o*(We[0]-d_[0])/(s1[0]*q)
            for n_, a in (("QQQ", 0), ("SOXL", 2), ("MSTR", 6), ("XAU", 10), ("CL", 12), ("EUR", 13)): F[f"В {n_} {k}"] = o*d_[NC+a]/(s1[NC+a]*q) if live[NC+a] and np.isfinite(s1[NC+a]) else o*np.nan
        for k in (5, 30, 300):
            f = lambda a: (cs[a, s]-cs[a, s-k])/(cv[a, s]-cv[a, s-k]+1); F[f"С поток BTC {k}"] = o*f(0); F[f"С поток монеты {k}"] = f(i); F[f"В поток QQQ {k}"] = o*f(NC); F[f"В поток SOXL {k}"] = o*f(NC+2); F[f"В поток MSTR {k}"] = o*f(NC+6)
        w = P[:, s-600:s+1:10]; rv = np.sqrt(np.nanmean(np.diff(w, axis=1)**2, 1)*6)/Sm; F["С буря"] = np.log(rv[i]+1e-3); F["С буря BTC"] = o*np.log(rv[0]+1e-3); F["В буря QQQ"] = o*np.log(rv[NC]+1e-3); F["В буря XAU"] = o*np.log(rv[NC+10]+1e-3); F["С бета"] = bb[i]; F["С S"] = np.log(Sm[i]); h = ((s-et) % 86400)/3600; F["С час Нью-Йорка"] = o*h; F["С выходной"] = o*(time.gmtime(T0+d*86400).tm_wday >= 5); return list(F), np.stack(list(F.values()), 1).astype(np.float32)
    ix = np.where(live[:NC] & np.isfinite(Sm[:NC]))[0]; X, Y, K = [], [], []; NM = None
    for s in np.sort(rng.integers(3600, n1-940, 600)):
        if not np.isfinite(P[ix, s-601]).all(): continue
        NM, x = feats(s, ix); y_ = np.stack([P[ix, s+e+60*h]-P[ix, s+e] for e, h in ((0, 1), (1, 1), (2, 1), (5, 1), (10, 1), (30, 1), (2, 5), (2, 15), (10, 5), (10, 15))], 1); X.append(x); Y.append(y_); K.append(np.c_[np.full(len(ix), T0+d*86400+s), ix, Sm[ix]])
    out["X"], out["Y"], out["K"], out["N"] = np.concatenate(X), np.concatenate(Y).astype(np.float32), np.concatenate(K), NM
    # 8. рывки монет и ветер за спиной
    Q_ = []
    for i in ix:
        n60 = np.convolve((Vv[i] > 0).astype(float), np.ones(60))[:n1]; 
        for s, dr, a in Lf.find(P[i], n60, np.full(n1, Sm[i]), last=n1-940):
            w = g[i]; f = lambda k: float(np.nan_to_num(P[NC:, s]-P[NC:, s-k])@w)*dr/(s1[i]*math.sqrt(k)); h = lambda k: bb[i]*(P[0, s]-P[0, s-k])*dr/(s1[i]*math.sqrt(k)); fu = P[i, s+2:s+903]*dr-P[i, s+2]*dr; Q_.append((T0+d*86400+s, i, dr, dr*(P[i, s]-P[i, a]), Sm[i], f(60), f(600), h(60), h(600), fu[60], fu[300], fu[900], np.nanmax(fu), int(us[s])))
    out["st"] = np.array(Q_, np.float64); return out
def safe(d):
    try: return day(d)
    except Exception as e:
        import traceback; return f"{dd(d)}: {traceback.format_exc()[-400:]}"
days = list(range(nd)) if not ND else list(range(3, 3+ND)); t1 = time.time(); O = []
with mp.get_context("fork").Pool(4, maxtasksperchild=2) as pool:
    for r in pool.imap_unordered(safe, days, 1):
        if isinstance(r, str): print("сбой", r, flush=True); continue
        O.append(r); print(dd(r["d"]), "живы", int(r["live"].sum()), "порывов", len(r["ev"]), "строк", len(r["X"]), "рывков", len(r["st"]), round(time.time()-t1), "с", flush=True)
O.sort(key=lambda r: r["d"]); os.makedirs("data", exist_ok=True); c = lambda k: np.concatenate([o[k] for o in O if len(o[k])])
np.savez_compressed(f"data/w{mm}.npz", ev=c("ev"), rs=c("rs"), et=np.stack([o["et"] for o in O]), lag=np.stack([o["lag"] for o in O]), day=np.array([T0//86400+o["d"] for o in O]), X=c("X"), Y=c("Y"), K=c("K"), N=np.array(O[0]["N"]), st=c("st"), b=np.stack([o["b"] for o in O]), g=np.stack([o["g"] for o in O]), S=np.stack([o["S"] for o in O]), live=np.stack([o["live"] for o in O]), A=np.array(AS), DL=np.array(DL), EO=np.array(EO)); print("готово", os.path.getsize(f"data/w{mm}.npz")//1e6, "МБ", round(time.time()-t_), "с")
