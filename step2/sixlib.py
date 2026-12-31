"""Новички: признаки и исходы. Правила — PREREG_SIX.md. ERA=new (2025–2026) или old (2023–2024)."""
import os, sys; sys.path.insert(0, "step2")
import slib
from slib import *
from numpy.lib.stride_tricks import sliding_window_view as sw
ERA = os.environ.get("ERA", "new"); OLD = ERA != "new"; Y1_ = {"new": 2025, "old": 2023, "y22": 2022, "y20": 2020}[ERA]
if OLD: slib.T0 = T0 = ts(Y1_, 1, 1)
else: T0 = slib.T0
END = ts(2022, 1, 1) if ERA == "y20" else ts(2023, 1, 1) if ERA == "y22" else ts(2025, 1, 1) if OLD else ts(2026, 12, 1); NF = (END-T0)//3600; SP = (ts(2026, 1, 1)-T0)//3600
@njit(cache=False)
def ledger2(p, c, q, b, oi, K=720):
    """→ приток часа (доля позиций, открытых за час) и доля шортов среди вошедших за сутки"""
    N = len(p); R = np.full((2, N), np.nan); L = np.zeros(K); S = np.zeros(K); last = np.nan
    for h in range(N):
        if not (np.isfinite(p[h]) and np.isfinite(oi[h]) and oi[h] > 0 and np.isfinite(c[h])): continue
        i = h % K; L[i] = 0.0; S[i] = 0.0; x = b[h] if np.isfinite(b[h]) else 0.5; x = min(max(x, 0.0), 1.0); tl, ts_ = L.sum(), S.sum(); tot = tl+ts_
        if tot <= 0 or not np.isfinite(last): L[i] = oi[h]*x; S[i] = oi[h]*(1-x); last = oi[h]; continue
        f = min(0.5, 0.1*(q[h]/p[h])/oi[h]) if np.isfinite(q[h]) else 0.0; L *= 1-f; S *= 1-f; L[i] += f*tot*x; S[i] += f*tot*(1-x); d = oi[h]-(L.sum()+S.sum())
        if d >= 0: L[i] += d*x; S[i] += d*(1-x)
        else:
            tl, ts_ = L.sum(), S.sum(); a, z = -d*(1-x), -d*x
            if a > 0.95*tl: z += a-0.95*tl; a = 0.95*tl
            if z > 0.95*ts_: z = 0.95*ts_
            if tl > 0: L *= 1-a/tl
            if ts_ > 0: S *= 1-z/ts_
        last = oi[h]; R[0, h] = (f*tot+max(d, 0.0))/oi[h]; l = s = 0.0
        for a_ in range(24): j = (h-a_) % K; l += L[j]; s += S[j]
        R[1, h] = s/(l+s) if l+s > 0 else np.nan
    return R
def base():
    nm, P, W, Q = build(); p = (P["o"]+P["h"]+P["l"]+P["c"])/4; G2 = np.stack([ledger2(p[i], P["c"][i], P["q"][i], Q["b"][i], P["oi"][i]) for i in range(len(nm))]); N = P["c"].shape[1]
    V = "https://data.binance.vision/data/futures/um/monthly/fundingRate"; MO = [f"{y}-{m:02d}" for y in ((2020, 2021) if ERA == "y20" else (2022,) if ERA == "y22" else (2023, 2024) if OLD else (2025, 2026)) for m in range(1, 13)]; MO = [] if os.environ.get("NOFUND") else MO if OLD else MO[:-1]; FU = np.zeros((len(nm), N))
    def fz(a):
        b = get(f"{V}/{nm[a[0]]}USDT/{nm[a[0]]}USDT-fundingRate-{a[1]}.zip", raw=True, tries=4)
        if not b: return None
        f = zipfile.ZipFile(io.BytesIO(b)); return a[0], [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines()]
    n = 0
    for r in pmap(fz, [(i, m) for i in range(len(nm)) for m in MO], 32):
        if not r: continue
        n += 1
        for x in r[1]:
            if x[0].isdigit():
                h = (int(x[0])//1000+60)//3600-T0//3600
                if 0 < h <= N: FU[r[0], h-1] += float(x[2])
    print("файлов фандинга", n, flush=True); cf = np.concatenate([np.zeros((len(nm), 1)), np.cumsum(FU, 1)], 1); return nm, P, W, Q, G2, cf
FN = ["1 приток ускоряется", "2 возраст вспышки", "3 взлёт за 30 дней", "4 в убытке сверху", "5 сезон взлётов", "6 счета лонг/шорт", "7 толпа за сутки", "8 премия", "9 шорты в боли", "10 шорты среди новых", "11 крупные минус толпа", "12 ОИ/капитализация", "13 оборот/капитализация", "14 доля в обращении", "15 капитализация", "16 ход на доллар", "17 ход суток", "18 ход недели", "19 к максимуму 30 дн", "20 размер сделки", "21 рыночные покупки", "22 рост ОИ", "23 размах", "24 возраст монеты"]
SG = [1, -1, -1, -1, 1, -1, -1, -1, 1, 1, 1, 1, 1, -1, -1, 1, 1, 1, 1, -1, 1, 1, 1, -1]                      # направление «взлёт вероятнее», записано до расчёта
def score(W7, s7, ok, t):
    k = np.where(ok[:, t] & np.isfinite(W7[:, t]) & np.isfinite(s7[:, t]))[0]; m = len(k)
    return (k, rankdata(rankdata(W7[k, t])/m+rankdata(s7[k, t])/m)/m) if m >= 60 else (k, None)
def rows(nm, P, W, Q, G2, cf, T, top=.9):
    lc, ok, s7, q7 = Q["lc"], Q["ok"], Q["s7"], Q["q7"]; N = lc.shape[1]; loi, ls, lt_ = np.log(P["oi"]), np.log(P["lsr"]), np.log(P["top"]); cs_ = lambda a: np.concatenate([np.zeros((len(nm), 1)), np.cumsum(np.nan_to_num(a), 1)], 1); cq, ctb, cn, cp, cg = cs_(P["q"]), cs_(P["tb"]), cs_(P["n"]), cs_(P["prem"]), cs_(G2[:, 0])
    w24 = roll(G2[:, 0], 24, "mean"); b0 = lag(roll(G2[:, 0], 720, "mean"), 72); act = w24 > 2*b0; AGE = np.zeros(lc.shape, np.float32); a = np.zeros(len(nm))
    for t in range(N): a = np.where(act[:, t], a+1, 0); AGE[:, t] = a
    r24 = np.expm1(lc-lag(lc, 24)); x30 = np.full_like(lc, np.nan); x30[:, 720:] = np.nanmax(sw(np.nan_to_num(r24, nan=-1), 648, 1), -1)[:, :N-720]                  # окна t−720…t−73
    mx = np.full_like(lc, np.nan); mx[:, 719:] = np.nanmax(sw(np.nan_to_num(np.log(P["h"]), nan=-1e9), 720, 1), -1); age = np.cumsum(np.isfinite(lc), 1); amh = roll(abs(Q["r1"]), 168)/(q7*168)
    CG = json.load(open("step2/out/cg/cg.json")); cg_ = [CG.get(re_.lstrip("0123456789") if re_[:4] == "1000" else re_) for re_ in nm]; sup = np.array([x["circ"] if x and x["circ"] and x["px"] else np.nan for x in cg_], float); fl = np.array([x["circ"]/x["tot"] if x and x["circ"] and x["tot"] else np.nan for x in cg_], float); mul = np.array([1000. if c[:4] == "1000" else 1. for c in nm])
    I, H, SC = [], [], []
    for t in T:
        k, sc = score(W[:, 7], s7, ok, t)
        if sc is None: continue
        z = sc > top; I += list(k[z]); H += [t]*z.sum(); SC += list(sc[z])
    I, t, SC = np.array(I), np.array(H), np.array(SC); S_ = lambda C, a, b=0: C[I, t+1-b]-C[I, t+1-a]; big = {}
    for h in np.unique(t): v = r24[ok[:, h], h]; big[h] = np.nanmean(v >= .25) if len(v) else 0
    vol24 = S_(cq, 24); mc = sup[I]*P["c"][I, t]/mul[I]
    X = np.column_stack([np.log((S_(cg, 6)/6+1e-5)/(S_(cg, 24, 6)/18+1e-5)), AGE[I, t], x30[I, t], W[I, 0, t], [big[h] for h in t], ls[I, t], ls[I, t]-ls[I, t-24], S_(cp, 24)/24*1e4, W[I, 1, t], G2[I, 1, t], lt_[I, t]-ls[I, t], np.log(P["oi"][I, t]*P["c"][I, t]/mc), np.log(vol24/mc), fl[I], np.log(mc), np.log(amh[I, t]), r24[I, t], np.expm1(lc[I, t]-lc[I, t-168]), lc[I, t]-mx[I, t], np.log((vol24+1)/(S_(cn, 24)+1))-np.log((S_(cq, 168)+1)/(S_(cn, 168)+1)), S_(ctb, 24)/vol24-.5, loi[I, t]-loi[I, t-24], s7[I, t], np.log(age[I, t])]).astype(float)
    X[~np.isfinite(X)] = np.nan; return I, t, SC, X
def pay(P, lc, cf, I, t, h, side, stop=None, slip=.05, d=1, cost=.004):
    """Сырой доход: вход по закрытию часа t+d, выход через h. Стоп — по максимуму (минимуму) часа, исполнение на slip хуже."""
    o = np.full(len(I), np.nan); hit = np.zeros(len(I), bool); N = lc.shape[1]
    for j, (i, a) in enumerate(zip(I, t)):
        a = a+d; b = a+h
        if b >= N or not np.isfinite(lc[i, a]): continue
        e = b
        while e > a and not np.isfinite(lc[i, e]): e -= 1
        if e <= a: continue
        r = side*np.expm1(lc[i, e]-lc[i, a])
        if stop:
            z = P["h"][i, a+1:e+1]/P["c"][i, a]-1 if side < 0 else 1-P["l"][i, a+1:e+1]/P["c"][i, a]; u = np.where(z >= stop)[0]
            if len(u): e = a+1+u[0]; r = -(stop+slip); hit[j] = True
        o[j] = r-side*(cf[i, e+1]-cf[i, a+1])-cost
    return o, hit
def auc(v, y):
    k = np.isfinite(v); v, y = v[k], y[k]; r = rankdata(v); n1 = y.sum(); n0 = len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 > 4 and n0 > 4 else np.nan
def auct(v, y, d):
    k = np.isfinite(v)
    if y[k].sum() < 8: return np.nan, np.nan, int(y[k].sum())
    b, t = slope_t(rankdata(v[k])/k.sum(), y[k].astype(float), d[k]); return auc(v, y), t, int(y[k].sum())
def boot(f, d, n=400):
    """f(индексы) → число; пересборка по суткам. → (оценка, оценка/разброс)"""
    u = np.unique(d); g = {x: np.where(d == x)[0] for x in u}; r = np.random.default_rng(0); z = [f(np.concatenate([g[x] for x in r.choice(u, len(u))])) for _ in range(n)]; e = f(np.arange(len(d))); return e, e/np.nanstd(z)
def money(lab, v, d, w=None):
    k = np.isfinite(v); v, d = 100*v[k], d[k]; w = np.ones(len(v)) if w is None else w[k]/w[k].mean()
    if len(v) < 25: return f"   {lab}: мало ({len(v)})"
    v = v*w; u = collections.defaultdict(float)
    for a, b in zip(v, d): u[b] += a
    top = sorted(u, key=lambda x: -u[x])[:5]; h = d < np.median(d); return "   %s: n %d, суток %d | сырой итог %+.2f%%, медиана %+.2f%%, t %.2f, в плюсе %.0f%%, половины %+.2f/%+.2f, без 5 дней %+.2f, худший %+.0f%%" % (lab, len(v), len(u), v.mean(), np.median(v), ct(v, d), 100*(v > 0).mean(), v[h].mean(), v[~h].mean(), v[~np.isin(d, top)].mean(), v.min())
