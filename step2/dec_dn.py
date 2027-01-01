"""Сторона вниз в той же машине и общий счёт. PREREG_DECIDE.md"""
src = open("step2/dec_m.py").read().split("P1, P2, P3 = PER.values()")[0]; exec(src); P1, P2, P3 = PER.values(); R30, RVV = RS, RV
@njit(cache=False)
def mach2(o, h, l, c, f, on, sc, dr, s, lo, hi, k0, risk, mp, cap, cost):
    M, N = c.shape; eq = 1.; E = np.ones(N); pos = np.zeros(M); ent = np.zeros(M); st = np.zeros(M); px = np.zeros(M); dd0 = np.zeros(M, np.int64); R = []; ex = np.zeros(M); gap = np.zeros(M, np.int64); fu = np.zeros(M); d = np.zeros(M)
    for t in range(lo, hi):
        g = 0.
        for i in range(M):
            if pos[i] == 0: continue
            if not np.isfinite(c[i, t]):
                gap[i] += 1
                if gap[i] > 5: g -= pos[i]*cost; R.append((i, dd0[i], t, d[i]*(px[i]/ent[i]-1)-fu[i]-2*cost, s[i, dd0[i]], d[i])); pos[i] = 0
                continue
            gap[i] = 0; x = 0.
            if ex[i] == 1: x = o[i, t]
            elif (d[i] > 0 and l[i, t] <= st[i]) or (d[i] < 0 and h[i, t] >= st[i]): x = min(st[i], o[i, t])*.995 if d[i] > 0 else max(st[i], o[i, t])*1.005
            if x > 0: g += pos[i]*d[i]*(x-px[i])/ent[i]-pos[i]*cost; R.append((i, dd0[i], t, d[i]*(x/ent[i]-1)-fu[i]-2*cost, s[i, dd0[i]], d[i])); pos[i] = 0; ex[i] = 0
            else: u = d[i]*f[i, t]; g += pos[i]*d[i]*(c[i, t]-px[i])/ent[i]-pos[i]*u; fu[i] += u; px[i] = c[i, t]
        if t > lo:
            n = 0
            for i in range(M): n += pos[i] > 0
            if n < mp:
                b = -1; bv = -1e9
                for i in range(M):
                    if pos[i] == 0 and np.isfinite(sc[i, t-1]) and sc[i, t-1] > bv and np.isfinite(o[i, t]) and np.isfinite(c[i, t]): b = i; bv = sc[i, t-1]
                if b >= 0:
                    q = min(cap, risk/(k0*s[b, t-1]))*eq; d[b] = dr[b, t-1]; pos[b] = q; ent[b] = o[b, t]; st[b] = o[b, t]*(1-d[b]*k0*s[b, t-1]); dd0[b] = t-1; fu[b] = d[b]*f[b, t]; ex[b] = 0
                    if (d[b] > 0 and l[b, t] <= st[b]) or (d[b] < 0 and h[b, t] >= st[b]): x = st[b]*(1-d[b]*.005); g += q*d[b]*(x/ent[b]-1)-2*q*cost; R.append((b, t-1, t, d[b]*(x/ent[b]-1)-2*cost, s[b, t-1], d[b])); pos[b] = 0
                    else: px[b] = c[b, t]; g += q*d[b]*(c[b, t]/ent[b]-1)-q*cost-q*d[b]*f[b, t]
        for i in range(M):
            if pos[i] > 0 and np.isfinite(c[i, t]) and on[i, t] != d[i]: ex[i] = 1
        eq += g; eq = max(eq, 1e-6); E[t] = eq
    for i in range(M):
        if pos[i] > 0: R.append((i, dd0[i], hi, d[i]*(px[i]/ent[i]-1)-fu[i]-cost, s[i, dd0[i]], d[i]))
    return E[lo:hi], R
dl = D.live & (D.c < D.sma) & (D.r30 < 0); BD = D.ok & (D.c < L50) & dl; on = np.where(al, 1., np.where(dl, -1., 0.)); up = np.where(BU & bt[None], np.nan_to_num(RS-RV-RF+RB, nan=-9), np.nan); dn = np.where(BD & ~bt[None], np.nan_to_num(-RS-RV+RF-RB, nan=-9), np.nan); dr = np.where(BU, 1., -1.)
def r3(E, R): R = np.array(R) if len(R) else np.zeros((1, 6)); return res(E, [tuple(x[:5]) for x in R], 3)
fn = np.nan_to_num(D.f)
for nm, sc in (("вверх", up), ("вниз", dn), ("вверх и вниз, общий счёт", np.where(np.isfinite(up), up, dn)), ("вниз, любая погода", np.where(BD, np.nan_to_num(-RS-RV+RF-RB, nan=-9), np.nan))):
    print("\n"+nm)
    for p, (lo, hi) in PER.items(): print("  ", p, F_(r3(*mach2(D.o, D.h, D.l, D.c, fn, on, sc, dr if "вверх" in nm else -np.ones_like(dr), D.s, lo, hi, 3, .01, 5, .5, .002))))
    E, R = mach2(D.o, D.h, D.l, D.c, fn, on, sc, dr if "вверх" in nm else -np.ones_like(dr), D.s, P1[0], P3[1], 3, .01, 5, .5, .002); print("   весь путь", F_(r3(E, R)), "; последняя сделка", day(T0+(int(R[-1][1])+1)*86400), D.nm[int(R[-1][0])])
    if "общий" in nm or nm == "вверх": yr = np.array([time.gmtime(T0+d*86400).tm_year for d in range(P1[0], P3[1])]); g = np.diff(np.log(np.concatenate([[1], E]))); print("   годы:", ", ".join("%d %+.0f%%" % (y, 100*(np.exp(g[yr == y].sum())-1)) for y in range(2020, 2027)))
    rn = [r3(*mach2(D.o, D.h, D.l, D.c, fn, on, np.where(np.isfinite(sc), np.random.default_rng(s).random(sc.shape), np.nan), dr if "вверх" in nm else -np.ones_like(dr), D.s, P1[0], P3[1], 3, .01, 5, .5, .002))["x"] for s in range(100)]; print("   100 случайных выборов монеты, весь путь: ×%.2f / ×%.2f / ×%.2f (5/50/95%%), наш лучше %.0f%%" % (*np.quantile(rn, (.05, .5, .95)), 100*np.mean(E[-1] > np.array(rn))))
# сколько сделок держать сразу и риск: для вывода о просадке, не для выбора
for mp in (3, 5, 10, 20): E, R = mach2(D.o, D.h, D.l, D.c, fn, on, up, dr, D.s, P1[0], P3[1], 3, .01, mp, .5, .002); print("вверх, сделок сразу до %d: %s" % (mp, F_(r3(E, R))))
