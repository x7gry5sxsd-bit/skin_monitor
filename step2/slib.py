"""Панель Binance (часы) и журнал входов. Правила — PREREG_STORY.md."""
import sys; sys.path.insert(0, "step2")
from lib import *
import glob
from numba import njit
from scipy.stats import rankdata
F_ = ("o", "h", "l", "c", "q", "n", "tb", "oi", "lsr", "top", "prem"); T0 = ts(2025, 1, 1); SPLIT = (ts(2026, 1, 1)-T0)//3600
def panel():
    D = {}
    for f in sorted(glob.glob("data/**/*.npz", recursive=True)):
        z = np.load(f)
        for s in z.files:
            a = z[s]
            if np.isfinite(a[3]).sum() >= 24*45: D[s[:-4]] = a
    nm = sorted(D); X = np.stack([D[s] for s in nm]); P = {k: X[:, i].astype(np.float64) for i, k in enumerate(F_)}; print("монет", len(nm), "часов", X.shape[2], "ОИ есть %.0f%%" % (100*np.isfinite(P["oi"]).sum()/np.isfinite(P["c"]).sum()), flush=True); return nm, P
def roll(a, w, f="sum"):
    z = np.nan_to_num(a); c = np.cumsum(z, 1); r = np.full_like(a, np.nan); r[:, w:] = c[:, w:]-c[:, :-w]; return r/w if f == "mean" else r
def lag(a, k): r = np.full_like(a, np.nan); r[:, k:] = a[:, :-k]; return r
def fwd(a, k): r = np.full_like(a, np.nan); r[:, :-k] = a[:, k:]; return r
@njit(cache=False)
def ledger(p, c, q, b, oi, K=720):
    """→ 8 рядов: боль лонгов, боль шортов, заперты лонги, заперты шорты (доля всех позиций), средний вход лонгов и шортов к цене, перевес нетерпеливых лонгов, доля вошедших за сутки"""
    N = len(p); R = np.full((8, N), np.nan); L = np.zeros(K); S = np.zeros(K); E = np.ones(K); last = np.nan; seen = 0
    for h in range(N):
        if not (np.isfinite(p[h]) and np.isfinite(oi[h]) and oi[h] > 0 and np.isfinite(c[h])): continue
        i = h % K; L[i] = 0.0; S[i] = 0.0; E[i] = p[h]; x = b[h] if np.isfinite(b[h]) else 0.5; x = min(max(x, 0.0), 1.0); tl, ts_ = L.sum(), S.sum(); tot = tl+ts_
        if tot <= 0 or not np.isfinite(last): L[i] = oi[h]*x; S[i] = oi[h]*(1-x); last = oi[h]; seen = h; continue
        f = min(0.5, 0.1*(q[h]/p[h])/oi[h]) if np.isfinite(q[h]) else 0.0; L *= 1-f; S *= 1-f; L[i] += f*tot*x; S[i] += f*tot*(1-x); d = oi[h]-(L.sum()+S.sum())
        if d >= 0: L[i] += d*x; S[i] += d*(1-x)
        else:
            tl, ts_ = L.sum(), S.sum(); a, z = -d*(1-x), -d*x
            if a > 0.95*tl: z += a-0.95*tl; a = 0.95*tl
            if z > 0.95*ts_: z = 0.95*ts_
            if tl > 0: L *= 1-a/tl
            if ts_ > 0: S *= 1-z/ts_
        last = oi[h]
        if h-seen < 168: continue
        tl, ts_ = L.sum(), S.sum(); pl = ps = ql = qs = el = es = nw = 0.0
        for j in range(K):
            age = (h-j) % K
            if L[j]+S[j] <= 0: continue
            el += L[j]*E[j]; es += S[j]*E[j]
            if age < 24: nw += L[j]+S[j]
            if E[j]*0.95 > c[h]:
                pl += L[j]
                if age <= 168: ql += L[j]
            if E[j]*1.05 < c[h]:
                ps += S[j]
                if age <= 168: qs += S[j]
        t = tl+ts_; R[0, h] = pl/tl; R[1, h] = ps/ts_; R[2, h] = ql/t; R[3, h] = qs/t; R[4, h] = el/tl/c[h]-1; R[5, h] = es/ts_/c[h]-1; R[6, h] = (tl-ts_)/t; R[7, h] = nw/t
    return R
def build():
    nm, P = panel(); p = (P["o"]+P["h"]+P["l"]+P["c"])/4; b = P["tb"]/np.where(P["q"] > 0, P["q"], np.nan); W = np.stack([ledger(p[i], P["c"][i], P["q"][i], b[i], P["oi"][i]) for i in range(len(nm))]); print("журнал входов посчитан", flush=True)
    c = P["c"]; lc = np.log(c); r1 = lc-lag(lc, 1); s7 = np.sqrt(np.maximum(roll(r1**2, 168, "mean"), 1e-9)*24); q7 = roll(P["q"], 168, "mean"); age = np.cumsum(np.isfinite(c), 1); ok = (q7*24 >= 5e6) & (age >= 720) & np.isfinite(c)
    return nm, P, W, dict(lc=lc, r1=r1, s7=s7, q7=q7, ok=ok, b=b)
def market(lc, ok, h):
    f = fwd(lc, h)-lc; m = np.full(lc.shape[1], np.nan)
    for t in range(lc.shape[1]):
        v = f[ok[:, t], t]; v = v[np.isfinite(v)]
        if len(v) >= 40: m[t] = np.median(v)
    return f, m
def ic(p, y, g, mn=30):
    o = []
    for d in np.unique(g):
        k = (g == d) & np.isfinite(p) & np.isfinite(y)
        if k.sum() >= mn: o.append(np.corrcoef(rankdata(p[k]), rankdata(y[k]))[0, 1])
    o = np.array(o); return o
tt = lambda v: float(np.mean(v)/(np.std(v, ddof=1)/math.sqrt(len(v)))) if len(v) > 3 and np.std(v) > 0 else float("nan")
