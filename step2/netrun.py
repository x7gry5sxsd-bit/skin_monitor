"""Общее для прогонов сетей: загрузка дня монеты, погода, тревога, сторона, наборы."""
import numpy as np, gzip, math, os, itertools
import net as X, netwx as W
KAP = (.15, .3, .6, 1.2); HOLD = (600, 3000, 18000)
CFG = [(imp, w, kap, h, al, sg) for imp in (0, 1) for w, kap in [(0, 0.)]+[(w, k) for w in (1, 2, 3) for k in KAP] for h in HOLD for al in (0, 1) for sg in (0, 1)]+[(q, w, kap, h, al, 0) for q in (2, 3) for w, kap in ((1, 0.), (2, 0.), (2, .7), (3, 0.)) for h in HOLD for al in (0, 1)]      # вид: 0 — в очередь, 1 — на шаг лучше, 2 и 3 — сеть поодаль на 0,5 и 1 ожидаемого размаха. погода: 0 — без, 1 — обычный размах за сутки, 2 — прогноз, 3 — идеальное знание
def ff(a):
    i = np.maximum.accumulate(np.where(np.isfinite(a), np.arange(len(a)), 0)); return a[i]
def btc_grid(O, t0):
    """цена биткоина на конец каждой 0,1 с по последней сделке Gate"""
    w = (O[:, 0] >= t0-60) & (O[:, 0] < t0+86400); o = O[w]; g = np.full(X.DS, np.nan); k = np.clip(((o[:, 0]-t0)*10).astype(int), 0, X.DS-1); g[k] = np.log(o[:, 1]); return ff(np.where(np.isfinite(g), g, np.nan)) if len(o) else None
def lagd(x, k): y = np.zeros(len(x)); y[k:] = x[k:]-x[:-k]; return np.nan_to_num(y)
def day(files, tr, R, BR, mod, t0, tm0, trad, bg, fund, deep=False):
    """files — 24 файла; tr — сделки месяца; R, BR — признаки по минутам от tm0"""
    g = X.day_book(files, t0, deep=deep)
    if g is None or (g["BB"] >= 0).mean() < .3: return None
    tt, tp, tq = X.day_trades(tr, t0, g); wd = (tr[:, 0] >= t0) & (tr[:, 0] < t0+86400); rb = X.metronome(tr[wd, 0]); i = np.arange(1440)+(t0-tm0)//60-1; f = W.feats({k: v[i] for k, v in R.items()}, {k: v[i] for k, v in BR.items()}, t0+60*np.arange(1440), trad)
    v = g["BB"] >= 0; mid = np.where(v, (g["BB"]+g["BA"])/2.+g["lo"], np.nan); lm = ff(np.log(mid)); 
    if not np.isfinite(lm).all(): lm = np.where(np.isfinite(lm), lm, lm[np.isfinite(lm)][0])
    W0 = R["W0"][i]; Wp = np.expm1(mod.predict(f)); m1 = lm[::10]; n = len(m1); up = np.array([np.max(np.abs(m1[60*q:60*q+300]-m1[60*q])) if 60*q < n else 0 for q in range(1440)])*1e4
    al = np.abs(lagd(lm, 30))*1e4 >= .5*np.repeat(np.maximum(W0, 5), 600); sg = np.zeros(X.DS, np.int8); im = g["SB"]/(g["SB"]+g["SA"]+1e-9); sg[v & (im >= .8)] = 1; sg[v & (im <= .2)] = -1; 
    if bg is not None and not trad:
        d = lagd(bg, 50)*1e4; bw = np.repeat(np.maximum(BR["W0"][i], 3), 600); al |= np.abs(d) >= .5*bw; q = np.abs(d) >= .25*bw; sg[q] = np.sign(d[q]).astype(np.int8)
    ft = np.array([int((a-t0)*10) for a, r in fund if t0 <= a < t0+86400], np.int64); fr = np.array([r for a, r in fund if t0 <= a < t0+86400], float)
    g.update(tt=tt, tp=tp, tq=tq, WW=[np.zeros(1440), W0, Wp, up], AL=al, SG=sg, FT=ft, FR=fr, lm=lm, v=v, trad=trad, rb=rb); return g
def run(g, c, U, QM, LAT=3, R=None, flee=0, W_=None, AL=None, k0=0, k1=X.DS, smin=5., jump=False):
    imp, w, kap, h, al, sg = c; R = np.zeros((9000, 9)) if R is None else R
    ww = g["WW"][w] if W_ is None else W_; op = np.ones(1440, np.bool_); dd = np.zeros(1440); kk = kap
    if imp >= 2: dd = ww*(.5 if imp == 2 else 1.); op = (ww <= kap*g["WW"][1]) if kap > 0 else op; kk = 0.
    n, qt = X.sim(g["BB"], g["BA"], g["SB"], g["SA"], g["lo"], g["tick"], g["tt"], g["tp"], g["tq"], ww, op, dd, g["AL"] if AL is None else AL, g["SG"], g["FT"], g["FR"], U/QM, imp == 1, kk, h, al, sg, LAT, flee, smin, R, k0, k1, jump); R[:, 7] *= QM; return R[:min(n, len(R))], qt
def fisher(g, QM):
    """средний рыбак: каждое исполнение чужой лимитной заявки. → по часу и виду [n, $, ширина·$, ход против через 10, 60, 300 с·$]; вид 0 — уровень устоял, 1 — уровень пробит"""
    tt, tp, tq = g["tt"], g["tp"], g["tq"]; o = np.zeros((24, 2, 6))
    if not len(tt): return o
    s = np.sign(tq); key = np.concatenate([[True], (np.diff(tt) != 0) | (np.diff(s) != 0)]); gi = np.cumsum(key)-1; k = tt[key]; s = s[key]; q = np.bincount(gi, np.abs(tq)); px = np.bincount(gi, np.abs(tq)*tp)/q+g["lo"]; pv = np.maximum(k-1, 0); m0 = np.exp(g["lm"][pv]); ok = g["v"][pv]; far = np.bincount(gi, (tp*np.sign(tq)))*0
    ext = np.zeros(len(k)); np.maximum.at(ext, gi, np.where(tq > 0, tp-g["BA"][np.maximum(tt-1, 0)], g["BB"][np.maximum(tt-1, 0)]-tp).astype(float)); usd = q*px*g["tick"]*QM; h = 1e4*s*(px/m0-1); ok &= np.abs(h) < 500
    for a, w in ((0, ext <= 0), (1, ext > 0)):
        z = ok & w; hh = k[z]//36000; u = usd[z]
        o[:, a, 0] += np.bincount(hh, minlength=24); o[:, a, 1] += np.bincount(hh, u, 24); o[:, a, 2] += np.bincount(hh, u*h[z], 24)
        for j, d in enumerate((100, 600, 3000)): o[:, a, 3+j] += np.bincount(hh, u*1e4*s[z]*(g["lm"][np.minimum(k[z]+d, X.DS-1)]-g["lm"][pv[z]]), 24)
    return o

LAD = [(4, w, kap, h, al, pl) for pl in (1, 2) for w, kap in ((0, 0.), (1, .3), (1, .6), (2, .3), (2, .6), (3, .3), (3, .6)) for h in (600, 3000, 18000) for al in (0, 1)]      # сеть поставлена заранее на 1 или 2 шага позади лучшей цены и не двигается
def run4(g, c, U, QM, LAT=3, W_=None, AL=None, smin=5.):
    _, w, kap, h, al, pl = c; R = np.zeros((9000, 9)); n, qt = X.sim4(g["DB"], g["DA"], pl, g["BB"], g["BA"], g["SB"], g["SA"], g["lo"], g["tick"], g["tt"], g["tp"], g["tq"], g["WW"][w] if W_ is None else W_, np.ones(1440, np.bool_), np.zeros(1440), g["AL"] if AL is None else AL, g["SG"], g["FT"], g["FR"], U/QM, 0, kap, h, al, 0, LAT, 0, smin, R, 0, X.DS); R[:, 7] *= QM; return R[:min(n, len(R))], qt
