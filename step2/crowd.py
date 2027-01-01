"""Линия показывает не цену, а толпу? Что добавляет RSI к тому, что уже видно по самой толпе и по ходу цены. PREREG_PUPIL.md"""
from two_lib import *
Z = load(); B = collections.defaultdict(list)
def rsi4(c):
    d = np.diff(c[:, 3::4], axis=1, prepend=np.nan); u, v = np.maximum(d, 0), np.maximum(-d, 0); a = 1/14; U = np.zeros(len(c)); V = np.zeros(len(c)); o = np.full(d.shape, np.nan)
    for t in range(1, d.shape[1]): g = np.isfinite(d[:, t]); U = np.where(g, U*(1-a)+a*np.nan_to_num(u[:, t]), U); V = np.where(g, V*(1-a)+a*np.nan_to_num(v[:, t]), V); o[:, t] = np.where(g & (U+V > 0), 100*U/(U+V+1e-12), np.nan)
    return o
rz = lambda v: (rankdata(v)-.5)/len(v)-.5
def res(y, X): A = np.column_stack([np.ones(len(y))]+X); return y-A@np.linalg.lstsq(A, y, rcond=None)[0]
for e, z in Z.items():
    c = np.log(z["H"][:, 3].astype(float)); D = worlds(z)[0]; R = rsi4(c); L = np.log(z["lsr"].astype(float)); o = np.log(np.where(z["oi"] > 0, z["oi"], np.nan).astype(float)); tb = z["tb"].astype(float); yr = yrs(z, c.shape[1])
    for t in range(1003, c.shape[1]-80, 8):
        w = wof(at(D, t)); r = R[:, (t+1)//4-1]; p24 = c[:, t]-c[:, t-24]; l0, l1 = L[:, t], L[:, t]-L[:, t-24]; b0 = np.nanmean(tb[:, t-23:t+1], 1)
        for j in (0, 2):
            T = {"толпа: сдвиг лонгов к шортам": (L[:, t+24]-L[:, t], [l0, l1, p24]), "покупки по рынку": (np.nanmean(tb[:, t+1:t+25], 1), [b0, l0, p24]), "цена": (c[:, t+25]-c[:, t+1], [p24, l0, b0])}
            for k, (y, X) in T.items():
                g = np.where(z["ok"][:, t] & (w == j) & np.isfinite(y) & np.isfinite(r) & np.all([np.isfinite(x) for x in X], 0))[0]
                if len(g) < 20: continue
                Y = rz(y[g]); Q = rz(r[g]); XX = [rz(x[g]) for x in X]; B[k, j, "просто", yr[t]].append((t//168, np.corrcoef(Q, Y)[0, 1])); a, b = res(Y, XX), res(Q, XX); B[k, j, "сверх известного", yr[t]].append((t//168, (a@b)/math.sqrt((a@a)*(b@b)+1e-12)))
                if k.startswith("толпа"): hi, lo = Q > .3, Q < -.3; B[k, j, "сдвиг, % верх−низ", yr[t]].append((t//168, 100*(y[g][hi].mean()-y[g][lo].mean())))
for k in sorted({(a, b, c_) for a, b, c_, _ in B}): s, T, _ = row(B, k, 1); print("  RSI 4 ч → %-30s %-8s %-20s %s | t %+.1f" % (k[0], WN[k[1]], k[2], s, T))
print("конец")
