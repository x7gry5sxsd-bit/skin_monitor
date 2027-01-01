"""Сводка знаменитых сигналов и их провалов"""
from two_lib import *
fetch(int(sys.argv[1]), "scan-*", "sg"); WJ = WN
def ld(tf, sh):
    Q = collections.defaultdict(dict)
    for e in ("y22", "old", "new"):
        for n, fl, j, h, y, k, a, at_, b, bt in json.load(open(glob.glob(f"sg/**/sig_{e}_{tf}_{sh}.json", recursive=True)[0])): Q[n, fl, j, h][y] = (k, a, at_, b, bt)
    return Q
def cm(v, i): t = [x[i] for y, x in sorted(v.items()) if np.isfinite(x[i])]; return (sum(t)/math.sqrt(len(t)), len(t) >= 4 and len({np.sign(q) for q in t}) == 1) if t else (0, False)
for tf in (1, 4, 24):
    R = {s: ld(tf, s) for s in (0, 1, 2)}
    for i, lab in ((4, "против своего мира, до издержек"), (2, "деньги после 0,4% и фандинга")):
        for fl in (0, 1):
            C = {s: {k: cm(v, i) for k, v in R[s].items() if k[1] == fl} for s in R}; f = lambda s, q: sum(abs(t) >= q and g and (i == 4 or t > 0) for t, g in C[s].values()); best = lambda s: max([abs(t) if i == 4 else t for t, g in C[s].values() if g] or [0]); print("\nсвеча %d ч, %s, %s: попыток %d; один знак все годы и t≥3: %d (перемешанные %d/%d), ≥4: %d (%d/%d); лучшее %.1f (%.1f/%.1f)" % (tf, "ПРОВАЛЫ сигналов (вход против них)" if fl else "сигналы", lab, len(C[0]), *[f(s, 3) for s in (0, 1, 2)], *[f(s, 4) for s in (0, 1, 2)], *[best(s) for s in (0, 1, 2)]))
            for k, (t, g) in sorted(C[0].items(), key=lambda x: -(abs(x[1][0]) if i == 4 else x[1][0])):
                if g and abs(t) >= 2.5 and (i == 4 or t > 0): v = R[0][k]; print("    %-46s %-9s %3d ч t %+.1f | %s | случаев %d" % (k[0], WJ[k[2]], k[3], t, " ".join("%d %+.2f%%" % (y, 100*x[i-1]) for y, x in sorted(v.items())), sum(x[0] for x in v.values())))
print("конец")
