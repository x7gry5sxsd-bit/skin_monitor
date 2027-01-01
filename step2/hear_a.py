"""Проверка А и Б: музыка против снимка. Закрытое 2025–26 — только при HEAR_OPEN. PREREG_HEAR.md"""
from hear_lib import *
from numba import prange
PN = ("надежды лонгов", "надежды шортов", "ход разом", "под водой, ч", "над водой, ч", "ответ на плохое", "ответ на хорошее", "отклик толпы", "покупают падение", "оборот второго визита", "ускорение")
@njit(cache=False, parallel=True)
def path(c, q, tb, L, s7, rb, T, W=336):
    """признаки пути на каждом T (час закрытия). c, L — логарифмы"""
    M = len(c); R = np.full((M, len(T), 11), np.nan)
    for i in prange(M):
        for k in range(len(T)):
            t = T[k]; a = t-W+1; s = s7[i, t]; bad = 0
            for j in range(a-1, t+1): bad += not np.isfinite(c[i, j])
            if bad > 0 or not s > 0: continue
            x = c[i]; u = .5*s; mx = a; mn = a
            for j in range(a, t+1):
                if x[j] > x[mx]: mx = j
                if x[j] < x[mn]: mn = j
            for side in range(2):                                                        # 0: лонги от максимума вниз, 1: шорты от минимума вверх
                d = 1. if side == 0 else -1.; p = mx if side == 0 else mn; lo = d*x[p]; hi = lo; n = 0; on = False
                for j in range(p, t+1):
                    v = d*x[j]
                    if v < lo:
                        if on: n += 1; on = False
                        lo = v; hi = v
                    else:
                        if v > hi: hi = v
                        if hi-lo >= u: on = True
                R[i, k, side] = n
            r7 = x[t]-x[t-168]; sg = 1. if r7 > 0 else -1.; b1 = b2 = b3 = 0.
            for j in range(t-167, t+1):
                v = sg*(x[j]-x[j-1])
                if v > b1: b3 = b2; b2 = b1; b1 = v
                elif v > b2: b3 = b2; b2 = v
                elif v > b3: b3 = v
            R[i, k, 2] = sg*(b1+b2+b3)/s                                                   # ход трёх сильнейших часов со знаком
            o = W; w = W
            for j in range(t, a-1, -1):
                if x[j] >= x[t]+s: o = t-j; break
            for j in range(t, a-1, -1):
                if x[j] <= x[t]-s: w = t-j; break
            R[i, k, 3] = o; R[i, k, 4] = w
            sx = sy = xx = xy = 0.; n = 0                                                   # привычка к биткоину
            for j in range(a, t-71): z = rb[j]; y = x[j]-x[j-1]; sx += z; sy += y; xx += z*z; xy += z*y; n += 1
            be = (xy-sx*sy/n)/max(xx-sx*sx/n, 1e-12); dn = up = 0.
            for j in range(t-71, t+1):
                y = x[j]-x[j-1]-be*rb[j]
                if rb[j] < 0: dn += y
                else: up += y
            R[i, k, 5] = dn/s; R[i, k, 6] = up/s
            def_ = np.zeros(2)
            for g in range(2):
                A, B = (a, t-71) if g == 0 else (t-71, t+1); sx = sy = xx = xy = 0.; n = 0
                for j in range(A, B):
                    y = L[i, j]-L[i, j-1]; z = x[j]-x[j-1]
                    if np.isfinite(y): sx += z; sy += y; xx += z*z; xy += z*y; n += 1
                def_[g] = (xy-sx*sy/n)/max(xx-sx*sx/n, 1e-12) if n > 30 else np.nan
            R[i, k, 7] = def_[1]-def_[0]
            m = np.zeros(2); nn = np.zeros(2)
            for j in range(a, t+1):
                if x[j] < x[j-1] and np.isfinite(tb[i, j]): g = 1 if j > t-24 else 0; m[g] += tb[i, j]; nn[g] += 1
            R[i, k, 8] = m[1]/nn[1]-m[0]/nn[0] if nn[0] > 20 and nn[1] > 3 else np.nan
            f = -1                                                                        # первый визит к нынешней цене: уходили на полразмаха и вернулись
            far = False
            for j in range(t, a-1, -1):
                if abs(x[j]-x[t]) >= u: far = True
                elif far and abs(x[j]-x[t]) < .15*s: f = j
            if f > a+6:
                v0 = v1 = 0.
                for j in range(6): v0 += q[i, f-j]; v1 += q[i, t-j]
                R[i, k, 9] = math.log((v1+1)/(v0+1))
            R[i, k, 10] = (2*x[t-36]-x[t]-x[t-72])/s*-1
    return R
def rkc(a):
    o = np.full(a.shape, np.nan); g = np.isfinite(a); o[g] = (np.argsort(np.argsort(a[g]))+.5)/g.sum()-.5; return o
def build(z, step=6, off=0, shuf=None):
    """→ строки: снимок, путь, ходы вперёд против рынка, час, монета"""
    c = np.log(z["H"][:, 3].astype(float)); N = c.shape[1]; b = list(z["names"]).index("BTC"); rb = np.nan_to_num(np.diff(c[b], prepend=c[b, 0])); L = np.log(z["lsr"].astype(float)); q = np.nan_to_num(z["q"].astype(float)); tb = z["tb"].astype(float); T = np.arange(760+off, N-80, step)
    c2, L2, q2, tb2, rb2 = c, L, q, tb, rb; P = path(c2, q2, tb2, L2, z["s7"].astype(float), rb2, T); return c, T, P
@njit(cache=False, parallel=True)
def path_sh(c, q, tb, L, s7, rb, T, key, W=336):
    """тот же путь, но часы внутри 14 суток переставлены (все ряды одинаково): снимок за 14 суток тот же, музыки нет"""
    M = len(c); R = np.full((M, len(T), 11), np.nan); n = W+1
    for k in prange(len(T)):
        t = T[k]; p = np.argsort(key[t-W:t+1]); cc = np.empty((M, n)); qq = np.empty((M, n)); bb = np.empty((M, n)); ll = np.empty((M, n)); r2 = np.empty(n); ss = np.empty((M, n))
        for i in range(M):
            y = c[i, t]; v = L[i, t]
            for m in range(n-1, -1, -1):
                j = t-W+p[m]; cc[i, m] = y; ll[i, m] = v; qq[i, m] = q[i, j]; bb[i, m] = tb[i, j]; r2[m] = rb[j]; ss[i, m] = s7[i, t]; y -= c[i, j]-c[i, j-1]; d = L[i, j]-L[i, j-1]; v -= d if np.isfinite(d) else 0.
        R[:, k, :] = path(cc, qq, bb, ll, ss, r2, np.array([n-1]))[:, 0, :]
    return R
OPEN = os.path.exists("step2/HEAR_OPEN"); ER = ("y22", "old", "new") if OPEN else ("y22", "old")
if __name__ == "__main__":
    Z = load(ER); D = {}
    for e, z in Z.items():
        c, T, P = build(z); rg = np.random.default_rng(5); N = c.shape[1]; b = list(z["names"]).index("BTC"); rb = np.nan_to_num(np.diff(c[b], prepend=c[b, 0])); PS = path_sh(c, np.nan_to_num(z["q"].astype(float)), z["tb"].astype(float), np.log(z["lsr"].astype(float)), z["s7"].astype(float), rb, T, rg.random(N)); O = []
        for k, t in enumerate(T):
            S = snap(z, t); f = np.stack([c[:, t+w]-c[:, t] for w in (24, 72)], 1); g = np.where(z["ok"][:, t] & np.isfinite(P[:, k, :8]).all(1) & np.isfinite(f).all(1) & np.isfinite(S[:, [0, 1, 2, 3, 4, 5, 8]]).all(1))[0]
            if len(g) < 30: continue
            mk = np.mean(np.expm1(f[g]), 0); y = (np.expm1(f[g])-mk)/z["s7"][g, t][:, None]; O.append(np.concatenate([np.full((len(g), 1), t), g[:, None], S[g], P[g, k], PS[g, k], y, np.expm1(f[g])], 1))
        D[e] = np.concatenate(O); print(e, D[e].shape, flush=True)
    np.savez("give/hear.npz", **D); ns = len(SN); I0 = z
    def part(e, lo, hi): X = D[e]; t = Z[e]["T0"]+X[:, 0]*3600; return X[(t >= lo) & (t < hi)], t[(t >= lo) & (t < hi)]
    YR = {"2022": ("y22", ts(2022, 1, 1), ts(2023, 1, 1)), "2023": ("old", ts(2023, 1, 1), ts(2024, 1, 1)), "2024": ("old", ts(2024, 1, 1), ts(2025, 1, 1))}
    if OPEN: YR.update({"2025": ("new", ts(2025, 1, 1), ts(2026, 1, 1)), "2026": ("new", ts(2026, 1, 1), ts(2027, 1, 1))})
    def fm(X, t, col, yc):
        """по каждому часу: место признака, очищенное от мест снимка → связь с ходом; t по неделям"""
        B = collections.defaultdict(list)
        for h in np.unique(X[:, 0]):
            x = X[X[:, 0] == h]; a = np.nan_to_num(rkc(x[:, col])); S = np.nan_to_num(np.stack([rkc(x[:, 2+j]) for j in range(ns)], 1)); A = np.column_stack([S, np.ones(len(x))]); r = a-A@np.linalg.lstsq(A, a, rcond=None)[0]; y = np.clip(x[:, yc], -6, 6); v = (r**2).sum()
            if v > 1e-6: B[int(h)//168].append((r*(y-y.mean())).sum()/v)
        m = np.array([np.mean(v) for v in B.values()]); return m.mean(), m.mean()/m.std(ddof=1)*math.sqrt(len(m))
    print("\nА1. ПРИЗНАКИ ПУТИ СВЕРХ СНИМКА: наклон (в дневных размахах, от худшего к лучшему месту) и t по неделям; в скобках — часы перемешаны")
    for j, nm in enumerate(PN):
        for w, yc in ((24, 2+ns+22), (72, 2+ns+23)):
            s = []
            for y, (e, lo, hi) in YR.items(): X, t = part(e, lo, hi); u = fm(X, t, 2+ns+j, yc); v = fm(X, t, 2+ns+11+j, yc); s.append("%s %+.3f t %+.1f (%+.1f)" % (y, *u, v[1]))
            print("  %-22s %d ч: %s" % (nm, w, " | ".join(s)), flush=True)
    from sklearn.ensemble import HistGradientBoostingRegressor as HG
    print("\nА2. ДЕРЕВЬЯ: корреляция мест с ходом против рынка (по часам, t по неделям), верхние 10% минус нижние 10% в дневных размахах")
    def ev(p, X, yc):
        B = collections.defaultdict(list); G = collections.defaultdict(list)
        for h in np.unique(X[:, 0]): m = X[:, 0] == h; a, y = rkc(p[m]), X[m, yc]; B[int(h)//168].append(np.corrcoef(a, rkc(y))[0, 1]); G[int(h)//168].append(y[a > .4].mean()-y[a < -.4].mean())
        b = np.array([np.mean(v) for v in B.values()]); g = np.array([np.mean(v) for v in G.values()]); return "IC %+.4f t %.1f; край−край %+.3f t %.1f" % (b.mean(), b.mean()/b.std(ddof=1)*math.sqrt(len(b)), g.mean(), g.mean()/g.std(ddof=1)*math.sqrt(len(g)))
    FO = [("учёба 2022–23 → 2024", [("y22", 0, 2e9), ("old", 0, ts(2023, 12, 25))], ("old", ts(2024, 1, 1), ts(2025, 1, 1)))]
    if OPEN: FO += [("учёба 2022–24 → 2025–26", [("y22", 0, 2e9), ("old", 0, 2e9)], ("new", ts(2025, 1, 1), ts(2027, 1, 1)))]
    def rkrows(X, cols):
        O = np.empty((len(X), len(cols)), np.float32); u, s = np.unique(X[:, 0], return_index=True); s = list(s)+[len(X)]
        for a, b in zip(s[:-1], s[1:]):
            for j, cc in enumerate(cols): O[a:b, j] = rkc(X[a:b, cc])
        return O
    for nm, tr, te in FO:
        A = np.concatenate([part(*x)[0] for x in tr]); X, _ = part(*te)
        for w, yc in ((24, 2+ns+22), (72, 2+ns+23)):
            for lab, cols in (("снимок", range(2, 2+ns)), ("снимок + путь", range(2, 2+ns+11)), ("снимок + перемешанный путь", list(range(2, 2+ns))+list(range(2+ns+11, 2+ns+22))), ("только путь", range(2+ns, 2+ns+11))):
                cols = list(cols); m = HG(max_iter=250, learning_rate=.03, max_leaf_nodes=15, min_samples_leaf=2000, l2_regularization=50).fit(rkrows(A, cols), np.clip(A[:, yc], -5, 5)); print("  %s, %d ч, %-28s %s" % (nm, w, lab, ev(m.predict(rkrows(X, cols)), X, yc)), flush=True)
    print("\nА3. НАДЕЖДЫ ГЛАЗАМИ: монеты с падением от максимума 14 суток на 2–4 размаха; ход против рынка, % и в размахах")
    for y, (e, lo, hi) in YR.items():
        X, t = part(e, lo, hi); d = -X[:, 2+3]; g = (d >= 2) & (d <= 4)
        for w, yc, ya in ((24, 2+ns+22, -2), (72, 2+ns+23, -1)):
            o = []
            for k in range(4): m = g & ((X[:, 2+ns] == k) if k < 3 else (X[:, 2+ns] >= 3)); wk = X[m, 0]//168; o.append("%s: %+.3f (t %.1f, n %d)" % ("0 1 2 3+".split()[k], X[m, yc].mean(), ct(X[m, yc], wk), m.sum()))
            print(f"  {y}, {w} ч, надежд "+"; ".join(o))
