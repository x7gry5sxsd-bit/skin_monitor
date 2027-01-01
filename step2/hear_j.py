"""Хор распался? Доля общего рынка в ходе обычной монеты, по годам, на одних и тех же монетах. PREREG_HEAR.md"""
from hear_c import *
Z = load(("y22", "old", "new")); R = collections.defaultdict(dict); S = collections.defaultdict(dict); G = {}
for e, z in Z.items():
    c, r, s, do, ok = prep_(z); N = c.shape[1]; T = np.arange(760, N-73, 24); yr = np.array([time.gmtime(z["T0"]+t*3600).tm_year for t in T]); F = np.where(ok[:, T], c[:, T+72]-c[:, T], np.nan); m = np.nanmedian(F, 0); ev = first24(ok & (r <= -2.5*s/math.sqrt(24)) & (do <= -.03)); n = ok.sum(0)
    for y in sorted(set(yr)):
        g = yr == y; f = F[:, g]
        for i, nm in enumerate(z["names"]):
            v = np.isfinite(f[i])
            if v.sum() >= 100: R[y][nm] = np.corrcoef(f[i, v], m[g][v])[0, 1]**2
        a = f-np.nanmean(f, 1, keepdims=True); w = np.clip(f, *np.nanquantile(f, (.02, .98))); mm = np.broadcast_to(m[g], f.shape); q = np.isfinite(w); G[y] = (np.corrcoef(w[q], mm[q])[0, 1]**2, np.median(n[T[g]]), np.nanmedian(np.abs(f-m[g]))*100, np.median(np.abs(m[g]))*100)
com = set.intersection(*[set(R[y]) for y in R]); print("одни и те же монеты во все годы:", len(com), sorted(com)[:12])
for y in sorted(R): print("%d: доля общего рынка у обычной монеты %.0f%% (монет %d); у одних и тех же монет %.0f%%; по всем сразу без крайних 2%%: %.0f%% | в игре %d монет, обычный ход против рынка за 72 ч %.1f%%, обычный ход рынка %.1f%%" % (y, 100*np.median(list(R[y].values())), len(R[y]), 100*np.median([R[y][k] for k in com]), 100*G[y][0], *G[y][1:]))
# сдачи на одних и тех же монетах
for e, z in Z.items():
    c, r, s, do, ok = prep_(z); k = np.isin(z["names"], list(com)); o = ok & k[:, None]; ev = first24(o & (r <= -2.5*s/math.sqrt(24)) & (do <= -.03)); ev1 = first24(o & (r <= -2.5*s/math.sqrt(24))); n = np.maximum(o.sum(0), 1); yr = np.array([time.gmtime(z["T0"]+t*3600).tm_year for t in range(c.shape[1])])
    for y in sorted(set(yr)):
        g = (yr == y) & (n >= 40); q = lambda E: 100*E[:, g][:, (E.sum(0)/n)[g] > .15].sum()/max(E[:, g].sum(), 1); print("%d, те же монеты: сдач %d, из них общих %.0f%%; резких падений %d, общих %.0f%%; обычный уход позиций в час падения %.2f%%" % (y, ev[:, g].sum(), q(ev), ev1[:, g].sum(), q(ev1), 100*np.nanmedian(do[:, g][ev1[:, g]])))
print("конец")
