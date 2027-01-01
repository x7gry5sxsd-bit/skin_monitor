"""Возврат суточного хода по годам и в ноябре–декабре 2026; сколько сдач в каждую эпоху. PREREG_HEAR.md"""
from hear_c import *
Z = load(("y22", "old", "new"))
for e, z in Z.items():
    c, r, s, do, ok, ev, n, EP = episodes(z); N = c.shape[1]; print(e, "сдач лонгов", int(ev[-1].sum()), "общих", len(EP[-1]), "монет в игре в среднем %.0f" % n[800:].mean(), "монето-часов с уходом ≥3%%: %.3f%%" % (100*np.mean(do[ok] <= -.03))); B = collections.defaultdict(list)
    for t in range(800, N-80, 6):
        g = np.where(ok[:, t] & np.isfinite(c[:, t-24]) & np.isfinite(c[:, t+73]))[0]
        if len(g) < 30: continue
        x = (c[g, t]-c[g, t-24])/s[g, t]; f = np.expm1(c[g, t+73]-c[g, t+1]); f = f-f.mean(); k = np.abs(x) > np.median(np.abs(x)); y = time.gmtime(z["T0"]+t*3600); v = -np.sign(x[k])*f[k]; u = (str(y.tm_year), t//168); B[u].append((np.mean(v), np.mean(v > 0)))
        if y.tm_year == 2026 and y.tm_mon >= 11: B["ноябрь–декабрь 2026", t//168].append((np.mean(v), np.mean(v > 0)))
    for y in sorted({k[0] for k in B}): m = np.array([np.mean(v, 0) for k, v in B.items() if k[0] == y]); print("  %s: возврат суточного хода, 72 ч против рынка %+.2f%% (t %.1f), верно %.1f%%" % (y, 100*m[:, 0].mean(), m[:, 0].mean()/m[:, 0].std(ddof=1)*math.sqrt(len(m)), 100*m[:, 1].mean()))
print("конец")
