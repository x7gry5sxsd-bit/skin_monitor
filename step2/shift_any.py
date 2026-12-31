"""«Кто отстанет» и новички: одни и те же сутки, начатые в любой час. 2026 год. PREREG_HAND.md."""
from edgelib import *
nm, P, W, Q, G2, cf = prep(); lc, ok = Q["lc"], Q["ok"]; N = min(lc.shape[1], (ts(2026, 12, 1)-T0)//3600); a0 = (ts(2026, 1, 1)-T0)//3600; lf = lc; A = collections.defaultdict(list)
for t in range(a0, N-25):
    k, R, F = cross(P, W, Q, t)
    if R is None: continue
    y = np.expm1(lc[k, t+24]-lc[k, t])-(cf[k, t+25]-cf[k, t+1]); g = np.isfinite(y); y = y-y[g].mean(); p = lean(R, 24); lo, hi = np.quantile(p, [.1, .9]); h = t % 24
    z = g & (p <= lo); u = g & (p >= hi); w = F[1]; q = np.isfinite(w); n = np.zeros(len(k), bool)
    if q.sum() > 30: n = g & q & (w >= np.nanquantile(w, .9))
    md = np.median(y[g]); A[h].append((t//24, (y[z] < 0).mean(), -y[z].mean()-.008, (y[u] > 0).mean(), y[u].mean()-.008, (y[n] < 0).mean() if n.any() else np.nan, -y[n].mean()-.008 if n.any() else np.nan))
nmz = ("низ: отстали", "низ: шорт с защитой, %", "верх: обогнали", "верх: лонг с защитой, %", "новички: отстали", "новички: шорт с защитой, %"); M = np.array([[np.nanmean([r[j] for r in A[h]]) for j in range(1, 7)] for h in range(24)])
for j, n in enumerate(nmz): v = 100*M[:, j]; print("%-28s среднее по 24 началам %.2f, худший час %.2f, лучший %.2f, разброс %.2f, начало в 00:00 UTC %.2f" % (n, v.mean(), v.min(), v.max(), v.std(), v[0]))
