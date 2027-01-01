"""Часы под водой: деньги. PREREG_HEAR.md"""
from hear_a import *
Z = load(("y22", "old", "new")); A = collections.defaultdict(list); W_ = collections.defaultdict(list); ns = len(SN); rg = np.random.default_rng(4)
for e, z in Z.items():
    c, T, P = build(z, 24, (23-760) % 24); cf = z["cf"].astype(float); N = c.shape[1]
    for k, t in enumerate(T):
        if t+170 >= N or (z["T0"]//3600+t) % 24 != 23: continue
        S = snap(z, t); r14, r30 = c[:, t]-c[:, t-336], c[:, t]-c[:, t-720]; g = np.where(z["ok"][:, t] & np.isfinite(P[:, k, 3]) & np.isfinite(r30) & np.isfinite(c[:, t+1]))[0]
        if len(g) < 40: continue
        y = time.gmtime(z["T0"]+t*3600).tm_year; u, o = P[g, k, 3], P[g, k, 4]; SC = {"часы воды": rkc(o)-rkc(u), "ход 14 суток": rkc(r14[g]), "ход 30 суток": rkc(r30[g]), "случайная": rg.random(len(g))}
        for w in (72, 168):
            f = np.expm1(c[g, t+1+w]-c[g, t+1])-(cf[g, t+2+w]-cf[g, t+2]); f = np.where(np.isfinite(f), f, 0.)
            for nm, s in SC.items(): x = rkc(s); A[nm, w, y].append((t//168, f[x > .4].mean()-.004, -f[x < -.4].mean()-.004))
        X = np.nan_to_num(np.column_stack([np.stack([rkc(S[g, j]) for j in range(ns)], 1), rkc(r14[g]), rkc(r30[g]), np.ones(len(g))])); Q = np.linalg.qr(X)[0]
        for nm, v in (("под водой", u), ("над водой", o)):
            a = rkc(v); a = a-Q@(Q.T@a)
            for w in (72, 168): q = (c[g, t+1+w]-c[g, t+1]); q = np.clip(np.nan_to_num(q-np.nanmean(q))/z["s7"][g, t], -6, 6); W_[nm, w, y].append((t//168, (a*(q-q.mean())).sum()/(a**2).sum()))
def wk(L, j): d = collections.defaultdict(list); [d[x[0]].append(x[j]) for x in L]; m = np.array([np.mean(v) for v in d.values()]); return m.mean(), m.mean()/m.std(ddof=1)*math.sqrt(len(m))
Y = (2022, 2023, 2024, 2025, 2026)
print("СВЕРХ СНИМКА И ХОДОВ 14 И 30 СУТОК, наклон и t"); 
for nm in ("под водой", "над водой"):
    for w in (72, 168): v = [wk(W_[nm, w, y], 1) for y in Y]; print("  %s, %d ч: %s | вместе t %.1f" % (nm, w, " ".join("%d %+.3f (%.1f)" % (y, *x) for y, x in zip(Y, v)), sum(x[1] for x in v)/math.sqrt(5)))
print("ДЕНЬГИ на сделку, после 0,4% и фандинга: вверх верхние 10% / вниз нижние 10% / обе поровну (t)")
for nm in ("часы воды", "ход 14 суток", "ход 30 суток", "случайная"):
    for w in (72, 168):
        o = []; tt_ = []
        for y in Y: L = [(a, b, c_, (b+c_)/2) for a, b, c_ in A[nm, w, y]]; h = wk(L, 3); tt_.append(h[1]/math.sqrt(1 if w == 72 else 1)); o.append("%d %+.2f / %+.2f / %+.2f%% (%.1f)" % (y, 100*wk(L, 1)[0], 100*wk(L, 2)[0], 100*h[0], h[1]))
        print("  %-14s %3d ч: %s | вместе t %.1f" % (nm, w, " | ".join(o), sum(tt_)/math.sqrt(5)))
print("конец")
