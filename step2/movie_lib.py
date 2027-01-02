"""Кино бурь: загрузка, деньги, t. PREREG_MOVIE.md"""
import sys, os, glob, math, time, collections, warnings; warnings.simplefilter("ignore")
import numpy as np
from two_lib import fetch
COST, WS = .004, (.02, .03, .05); SN = ["рынок тянет всех", "шорты закрываются", "лонги закрываются", "взлёт без покупателей", "обвал без продавцов", "никого нет", "новые покупатели", "новые продавцы"]
def load(run, a, b, d="mv"):
    if not glob.glob(d+"/**/mov_*.npz", recursive=True): fetch(int(run), "scan-*", d)
    FS = sorted((f for f in glob.glob(d+"/**/mov_*.npz", recursive=True) if a <= f[-11:-4] <= b), key=lambda f: f[-11:-4]); C, S, O, I, M, NM = [], [], [], [], [], {}
    for f in FS:
        z = np.load(f); i = z["I"].copy(); nm = [NM.setdefault(str(x), len(NM)) for x in z["NM"]]; i[:, 1] = [nm[int(k)] for k in i[:, 1]]; C.append(z["C"]); S.append(z["S"]); O.append(z["O"]); I.append(i); M += [f[-11:-4]]*len(i); CHN, STN, OC = ([str(x) for x in z[k]] for k in ("CHN", "STN", "OC"))
    D = dict(C=np.concatenate(C), S=np.concatenate(S), O=np.concatenate(O), I=np.concatenate(I), M=np.array(M), CHN=CHN, STN=STN, OC=OC); o = np.argsort(D["I"][:, 0], kind="stable")
    for k in ("C", "S", "O", "I", "M"): D[k] = D[k][o]
    D["t"] = D["I"][:, 0]; D["coin"] = D["I"][:, 1].astype(int); D["d"] = D["I"][:, 2]; D["sit"] = D["I"][:, 3].astype(int); D["sg"] = D["I"][:, 4]; D["aft"] = (D["C"][:, CHN.index("от бури"), 30:61].astype(np.float32)-D["C"][:, CHN.index("от бури"), 30:31].astype(np.float32))*D["sg"][:, None]; return D
def gross(D, W): j = WS.index(W)*3; return D["O"][:, :, j].astype(np.float32), D["O"][:, :, j+1].astype(np.float32), D["O"][:, :, j+2].astype(np.float32)
def tt(x, t):
    """четверть часа — один случай, t по суткам → среднее, t, четвертей, суток"""
    g = np.isfinite(x); x, t = x[g], t[g]
    if len(x) < 20: return np.nan, 0., len(x), 0
    u, iv = np.unique((t//900).astype(np.int64), return_inverse=True); m = np.bincount(iv, x)/np.bincount(iv); _, jv = np.unique(u//96, return_inverse=True); s = np.bincount(jv, m-m.mean()); return m.mean(), m.mean()/max(math.sqrt((s**2).sum())/len(m), 1e-12), len(u), len(s)
def trades(D, side, W, one=True):
    """side: событие × минута (−1, 0, 1), первая ненулевая минута — вход. Одна монета — одна сделка → список (событие, минута, сторона, чистыми, вход, выход)"""
    L, S, Mn = gross(D, W); m = np.argmax(side != 0, 1); g = np.where(side[np.arange(len(side)), m] != 0)[0]; m = m[g]; s = side[g, m]; r = np.where(s > 0, L[g, m], S[g, m]); en = D["t"][g]+60*m; ex = en+60*(Mn[g, m]+1); k = np.isfinite(r); g, m, s, r, en, ex = (a[k] for a in (g, m, s, r, en, ex))
    if one:
        o = np.argsort(en, kind="stable"); last = {}; keep = np.zeros(len(g), bool); cn = D["coin"][g]
        for i in o:
            if en[i] >= last.get(cn[i], 0): keep[i] = True; last[cn[i]] = ex[i]
        g, m, s, r, en, ex = (a[keep] for a in (g, m, s, r, en, ex))
    return dict(i=g, m=m, s=s, r=r, net=r-COST, en=en, ex=ex)
def rep(D, T, W, lab, al=0, rg=None, full=False):
    x, en = T["net"], T["en"]
    if len(x) < 30: print("  %-44s мало: %d" % (lab, len(x)), flush=True); return None
    a = tt(x, en); q = tt((T["r"] > 0).astype(float), en); j = D["OC"].index({.03: "сл3", .05: "сл5"}.get(W, "сл3")); rl, rs = D["O"][T["i"], T["m"], j].astype(float), D["O"][T["i"], T["m"], j+1].astype(float); rn = np.where(T["s"] > 0, rl, rs)-COST; rv = -T["r"]-COST; b = tt(rn, en); day = (en//86400).astype(int); u, iv = np.unique(day, return_inverse=True); ds = np.bincount(iv, x); nb = (x.sum()-np.sort(ds)[-5:].sum())/max(len(x)-np.isin(iv, np.argsort(ds)[-5:]).sum(), 1); A = []
    if al:
        mo = D["M"][T["i"]]; rg = rg or np.random.default_rng(1); DI = collections.defaultdict(list); [DI[k].append(n) for n, k in enumerate((D["t"]//86400).astype(int))]; L, S, _ = gross(D, W); dm = {k: D["M"][v[0]] for k, v in DI.items()}; ks = np.array(sorted(DI)); km = np.array([dm[k] for k in ks])
        for _ in range(al):
            mp = {}
            for mm in np.unique(km): p = ks[km == mm]; mp.update(zip(p, rg.permutation(p)))
            o = np.array([rg.choice(DI[mp[int(D["t"][i]//86400)]]) for i in T["i"]]); y = np.where(T["s"] > 0, L[o, T["m"]], S[o, T["m"]])-COST; A.append(tt(y, en)[1])
    print("  %-44s n %6d чет. %5d сут. %4d | верно %.1f%% (по четв. %.1f) | деньги %+.2f%% (t %+.1f)%s | обратная %+.2f, случайная %+.2f | без 5 лучших дней %+.2f | худшая %.0f%% | мин. входа %.0f, вверх %.0f%%" % (lab, len(x), a[2], a[3], 100*(T["r"] > 0).mean(), 100*q[0], 100*a[0], a[1], ", чужое до %.1f" % max(A) if A else "", 100*tt(rv, en)[0], 100*b[0], 100*nb, 100*x.min(), np.median(T["m"]), 100*(T["s"] > 0).mean()), flush=True); return dict(m=a[0], t=a[1], n=len(x), al=max(A) if A else None, nb=nb, rnd=b[0])
def at_minute(side1, m, n=31): z = np.zeros((len(side1), n), np.int8); z[:, m] = side1; return z
