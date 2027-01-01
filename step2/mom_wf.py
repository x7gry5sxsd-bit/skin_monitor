"""Мозг день за днём: голоса изменений, память H, доверие, деньги. PREREG_MOMENT.md, раздел 3"""
import sys; from two_lib import *
fetch(int(sys.argv[1]), "scan-*", "mo"); FS = sorted(f for f in glob.glob("mo/**/mom_*.npz", recursive=True) if f[-11:-4] >= "2026-07"); Z = [np.load(f) for f in FS]; FN = sorted({str(x) for z in Z for x in z["FN"]}); X0 = np.concatenate([np.stack([z["X"][:, list(z["FN"]).index(n)] if n in z["FN"] else np.full(len(z["X"]), np.nan) for n in FN], 1) for z in Z]); O0 = np.concatenate([z["O"] for z in Z]); HS = (1, 3, 7, 14, 30, 60, 9999); CNT = 0
def ct(x, d): u, iv = np.unique(d, return_inverse=True); s = np.bincount(iv, x-x.mean()); return x.mean()/max(math.sqrt((s**2).sum())/len(x), 1e-12) if len(x) > 5 else 0.
def sig(x): return 1/(1+np.exp(-np.clip(x, -30, 30)))
def brain(X, y, tK, tm, H, kind="голоса", lam=60.):
    """по порядку суток: утром знает только исходы, закрытые до полуночи. → p для каждого события"""
    day = (tK//86400).astype(int); D = np.unique(day); p = np.full(len(y), np.nan); R = np.full(X.shape, 0.)
    K = X.shape[1]; n1 = np.zeros((2, K)); n0 = np.zeros((2, K)); tot = np.zeros(2); w = np.zeros(K); G = np.eye(K)*0; ab = np.array([1., 0.]); q = .5**(1/H); med = np.zeros(K); S = []; PV = []
    for i, dd in enumerate(D):
        now = dd*86400; td = day == dd; old = (day >= dd-min(int(4*H)+3, 200)) & (tK+tm*60 < now) & (day < dd)
        if old.sum() < 150 or i < 10:
            continue
        W = .5**((now-tK[old])/86400/H); Xo = X[old]; yo = y[old]; med = np.nanmedian(Xo[-6000:], 0); B = np.where(np.isfinite(Xo), np.where(Xo > med, 1., -1.), 0.); Bt = np.where(np.isfinite(X[td]), np.where(X[td] > med, 1., -1.), 0.); pr = np.average(yo, weights=W); neff = W.sum()**2/(W**2).sum()
        if kind == "голоса":
            v = np.zeros(K)
            for s in (1., -1.): a = ((B == s)*W[:, None]); m1 = (a*yo[:, None]).sum(0); m = a.sum(0); ps = (m1+lam*pr)/(m+lam); v += s*(np.log(ps/(1-ps))-math.log(pr/(1-pr)))/2
            So, St = B@v, Bt@v; k = np.average(So*(yo-pr), weights=W)/max(np.average(So**2, weights=W)*pr*(1-pr), 1e-9); k = min(max(k, 0), 1)*.7; p[td] = sig(math.log(pr/(1-pr))+k*St)
        else:
            RR = B; A_ = (RR*(W[:, None]*pr*(1-pr))).T@RR+np.eye(K)*lam*pr*(1-pr); b = RR.T@(W*(yo-pr)); w = np.linalg.solve(A_, b); p[td] = sig(math.log(pr/(1-pr))+Bt@w)
    return p
def ll(y, p): p = np.clip(p, .01, .99); return -(y*np.log(p)+(1-y)*np.log(1-p))
def auc(y, p): r = rankdata(p); n = y.sum(); return (r[y > 0].sum()-n*(n+1)/2)/max(n*(len(y)-n), 1)
def alien(y, d, rg):
    D = np.unique(d); o = y.copy(); I = {a: np.where(d == a)[0] for a in D}
    for k in range(0, len(D), 7):
        P = D[k:k+7]
        for a, b in zip(P, rg.permutation(P)): i, j = I[a], I[b]; o[i] = y[j][np.arange(len(i))*len(j)//len(i)]
    return o
def money(g, p, O, cut, lab, thr=0., show=True, rv=False):
    """вход, если ожидание после 0,4% больше нуля"""
    global CNT; CNT += 1; W = (O[:, 28], O[:, 29]); win = .25*O[:, 3]; e1, e2 = p*win-(1-p)*win-.004, (1-p)*win-p*win-.004; s = np.where(e1 > np.maximum(e2, thr), 1, np.where(e2 > thr, -1, 0)); k = g & np.isfinite(p) & (s != 0) & (O[:, 7] > 1) & np.isfinite(W[0]) & np.isfinite(W[1]); 
    if k.sum() < 15:
        if show: print("    %-34s сделок %d" % (lab, k.sum()))
        return 0., 0., k.sum()
    x = np.where(s == 1, W[0], W[1])[k]; z = np.where(s == 1, W[1], W[0])[k]-.004; x = x-.004; rn = np.where(s == 1, O[:, 30], -O[:, 30])[k]-.004; bt = np.where(s == 1, O[:, 31], -O[:, 31])[k]-.004; d = (O[k, 0]//86400).astype(int)
    if show: print("    %-34s сделок %4d (против волны %d), в сутки %.1f, верно %.0f%%, остаток %+.3f%% (t %+.1f), без лучшей %+.3f%%, худшая %+.1f%% | обратная %+.3f%% | случайная монета %+.3f%% | биткоин %+.3f%%" % (lab, k.sum(), (s[k] == 1).sum(), k.sum()/len(np.unique((O[g, 0]//86400).astype(int))), 100*(x > -.004).mean(), 100*x.mean(), ct(x, d), 100*np.sort(x)[:-1].mean(), 100*x.min(), 100*z.mean(), 100*rn.mean(), 100*bt.mean()))
    return 100*x.mean(), ct(x, d), k.sum()
rg = np.random.default_rng(2)
for kd, kn in ((0, "ОТКАТ"), (1, "ЕЩЁ ИДЁТ")):
    for d in (1, -1, 0):
        q = (O0[:, 4] == kd) & (O0[:, 6] != 0) & ((O0[:, 2] == d) if d else True); o = np.argsort(O0[q, 0], kind="stable"); X, O = X0[q][o], O0[q][o]; y = (O[:, 6] > 0).astype(float); day = (O[:, 0]//86400).astype(int); D = np.unique(day); cut = D[int(len(D)*2/3)]; ok = np.isfinite(X).mean(0) > .3; X = X[:, ok]; print("\n== %s, %s: событий %d, суток %d, признаков %d ==" % (kn, {1: "вершина", -1: "дно", 0: "вместе"}[d], len(y), len(D), ok.sum())); BEST = []
        for kind in ("голоса", "вес вместе"):
            for H in HS:
                p = brain(X, y, O[:, 0], O[:, 7], H, kind); f = np.isfinite(p); a, b = f & (day < cut), f & (day >= cut); pr = np.array([y[day < x].mean() if (day < x).any() else .5 for x in day]); g1, g2 = (ll(y[a], pr[a])-ll(y[a], p[a])), (ll(y[b], pr[b])-ll(y[b], p[b])); CNT += 1; BEST.append((g1.mean(), kind, H, p)); print("  %-10s память %4s сут: польза учёба %+.5f (t %+.1f) AUC %.3f | проверка %+.5f (t %+.1f) AUC %.3f" % (kind, H if H < 999 else "вся", g1.mean(), ct(g1, day[a]), auc(y[a], p[a]), g2.mean(), ct(g2, day[b]), auc(y[b], p[b])))
        g1, kind, H, p = max(BEST, key=lambda b: b[0]); f = np.isfinite(p); b = f & (day >= cut); print("  выбрано по учёбе: %s, память %s. ДЕНЬГИ на последней трети:" % (kind, H)); [money(b, p, O, cut, f"ожидание больше {100*t:.1f}%", t) for t in (0., .002, .005)]; money(f & (day < cut), p, O, cut, "то же на учёбе"); A_ = []
        for _ in range(10): ya = alien(y, day, rg); pa = brain(X, ya, O[:, 0], O[:, 7], H, kind); A_.append((auc(ya[b], np.nan_to_num(pa[b], nan=.5)), *money(b, pa, O, cut, "", show=False)))
        print("    чужое будущее, 10 раз: AUC %.3f…%.3f; остаток %s" % (min(x[0] for x in A_), max(x[0] for x in A_), " ".join("%+.2f(%d)" % (x[1], x[3]) for x in A_)))
        cf = np.abs(p-.5); st = O[:, 3]/O[:, 5]; rk = rankdata(O[b, 3])/b.sum(); pc = ((p[b] > .5) == (y[b] > 0)).astype(float); print("    БУРЯ И СТОРОНА: верно по пятым частям размера волны:", " ".join("%.1f%%" % (100*pc[(rk > k/5) & (rk <= (k+1)/5)].mean()) for k in range(5)), "| верхняя против нижней t %+.1f" % ((lambda u, v: (u.mean()-v.mean())/max(math.sqrt((u.mean()/max(ct(u, day[b][rk > .8]), 1e-9))**2+(v.mean()/max(ct(v, day[b][rk <= .2]), 1e-9))**2), 1e-9))(pc[rk > .8], pc[rk <= .2])))
        for lo in (.55, .6, .65): k = b & (np.maximum(p, 1-p) >= lo); print("    уверен от %d%%: %d, верно %.1f%%" % (100*lo, k.sum(), 100*((p[k] > .5) == (y[k] > 0)).mean() if k.any() else 0))
print("\nпроверок", CNT, "конец")
