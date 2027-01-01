"""Крик хора, честный счёт: каждая сделка весит одинаково, разброс по дням. Среднее по дням врёт: в дни обвала сигналов больше, а вес дня тот же. PREREG_PUPIL.md"""
from two_lib import *
fetch(int(sys.argv[1]), "scan-2", "pn"); z = np.load(glob.glob("pn/**/panic_test.npz", recursive=True)[0]); R, day, NM = z["R"].astype(float), z["day"], [str(x) for x in z["names"]]; HL = (1, 4, 12, 24)
def ct(x, d):
    """среднее на сделку и t со сгустками по дням"""
    u, iv = np.unique(d, return_inverse=True); m = x.mean(); s = np.bincount(iv, x-m); return m, m/max(math.sqrt((s**2).sum())/len(x), 1e-12), len(u)
OUT = []; cnt = 0
for k in range(len(NM)):
    for j in range(3):
        for sd in (0, 1, -1):
            for a, b in ((0, 1.01), (0, .2), (.2, .5), (.5, 1.01)):
                g = (R[:, 0] == k) & (R[:, 3] == j) & (R[:, 5] >= a) & (R[:, 5] < b) & ((R[:, 4] == sd) if sd else True)
                for h in range(4):
                    v = np.clip(R[:, 8+3*h], -3, 3); q = g & np.isfinite(v); nw = q & (R[:, 2] == 0)
                    if nw.sum() < 100: continue
                    cnt += 1; m, t, nd = ct(v[nw], day[nw]); ys = [v[q & (R[:, 1] == y)].mean() if (q & (R[:, 1] == y)).sum() > 15 else np.nan for y in YS]; OUT.append((t, 100*m, NM[k], j, sd, a, HL[h], int(nw.sum()), nd, ys, 100*np.nanmean(R[q & (R[:, 2] == 0), 8+3*h+1])))
print("попыток", cnt, "; до издержек t≥3:", sum(o[0] >= 3 for o in OUT), "; t≤−3:", sum(o[0] <= -3 for o in OUT), "; больше 0,4% при t≥3:", sum(o[0] >= 3 and o[1] > .4 for o in OUT), "; больше 0,4% при плюсе все годы:", sum(o[1] > .4 and min(o[9]) > 0 for o in OUT))
f = lambda o: "  %-22s %-9s %-8s крик %2d%%+ %2d ч: %+.2f%% на сделку (t %+.1f) | %s | случайная монета %+.2f | n %d, дней %d" % (o[2], WN[o[3]], {0: "обе", 1: "покупка", -1: "продажа"}[o[4]], 100*o[5], o[6], o[1], o[0], " ".join("%+.2f" % (100*y) for y in o[9]), o[10], o[7], o[8])
print("сильнейшие по t:"); [print(f(o)) for o in sorted(OUT, key=lambda o: -o[0])[:25]]; print("самые отрицательные:"); [print(f(o)) for o in sorted(OUT, key=lambda o: o[0])[:12]]; print("больше 0,4% и плюс все годы:"); [print(f(o)) for o in sorted([o for o in OUT if o[1] > .4 and min(o[9]) > 0], key=lambda o: -o[0])[:20]]; print("конец")
