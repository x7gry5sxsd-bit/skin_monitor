"""Где монетка кривая. PREREG_MOMENT.md, раздел 6"""
import sys; from two_lib import *; from itertools import combinations
fetch(int(sys.argv[1]), "scan-*", "mo"); FS = sorted(glob.glob("mo/**/mom_*.npz", recursive=True), key=lambda f: f[-11:-4]); Z = [np.load(f) for f in FS]; FN = sorted({str(x) for z in Z for x in z["FN"]}); X = np.concatenate([np.stack([z["X"][:, list(z["FN"]).index(n)] if n in z["FN"] else np.full(len(z["X"]), np.nan) for n in FN], 1) for z in Z]); O = np.concatenate([z["O"] for z in Z]); MO = np.concatenate([np.full(len(z["O"]), f[-11:-4]) for f, z in zip(FS, Z)]); NAME = np.concatenate([np.array([str(x)[:-4] for x in z["NM"]])[z["O"][:, 1].astype(int)] for z in Z]); F = {n: X[:, i] for i, n in enumerate(FN)}
HZ_ = load(); WO = np.full(len(O), -1)
for e, z in HZ_.items():
    D = worlds(z)[0]; ix = {str(n): i for i, n in enumerate(z["names"])}; T = z["T0"]; N = z["ok"].shape[1]; h = ((O[:, 0]-T)//3600).astype(int)-1; ii = np.array([ix.get(n, ix.get(n[4:] if n.startswith("1000") else n, -1)) for n in NAME]); g = (h > 740) & (h < N) & (ii >= 0); k = np.minimum((h[g]+1)//4-1, D.shape[1]-1); WO[g] = wof(D[ii[g], k])
hw = .5*O[:, 3]; w1 = np.where(O[:, 6] > 0, O[:, 28], np.where(O[:, 6] < 0, hw-O[:, 29], .25*O[:, 3])); q = 1-w1/hw; OK = (O[:, 6] != 0) & (O[:, 7] > 1) & (q > .02) & (q < .98) & np.isfinite(q); day = (O[:, 0]//86400).astype(int); y = (O[:, 6] > 0).astype(float); rec = MO >= "2026-07"; R, dur, mp, bp, oi, hr = O[:, 3], O[:, 17], F["рынок за волну/волна"], F["покупки по ходу у точки"], F["позиции за волну"], (O[:, 0] % 86400)//21600
CUT = {"размер": (("4–6%", R < .06), ("6–10%", (R >= .06) & (R < .1)), ("10–20%", (R >= .1) & (R < .2)), ("20%+", R >= .2)), "длительность": (("до 15 мин", dur <= 15), ("15–60", (dur > 15) & (dur <= 60)), ("60–120", dur > 60)), "мир": tuple((WN[j], WO == j) for j in range(3)), "рынок": (("сама", mp < .2), ("пополам", (mp >= .2) & (mp < .6)), ("с рынком", mp >= .6)), "напор у точки": (("давят по ходу", bp > .02), ("поровну", np.abs(bp) <= .02), ("уже против", bp < -.02)), "позиции": (("растут", oi > .01), ("стоят", np.abs(oi) <= .01), ("падают", oi < -.01)), "часы UTC": tuple((f"{6*i}–{6*i+6}", hr == i) for i in range(4))}
def tt(v, d): u, iv = np.unique(d, return_inverse=True); s = np.bincount(iv, v); return s.sum()/max(math.sqrt((s**2).sum()), 1e-12)
rg = np.random.default_rng(3); CN_ = 0; PERM = []; D_ = np.unique(day); wk = D_//7; IX = {}
for kd in (0, 1):
    for d in (1, -1): g = np.where(OK & (O[:, 4] == kd) & (O[:, 2] == d))[0]; IX[kd, d] = {a: g[day[g] == a] for a in D_}
def alien():
    o = np.arange(len(y))
    for w in np.unique(wk):
        P = D_[wk == w]; Q = rg.permutation(P)
        for K in IX.values():
            for a, b in zip(P, Q):
                i, j = K[a], K[b]
                if len(i) and len(j): o[i] = j[np.arange(len(i))*len(j)//len(i)]
    return o
AL = [alien() for _ in range(20)]; rs = y-q; L = []; mx = np.zeros(20)
for kd, kn in ((0, "откат"), (1, "ещё идёт")):
    for d in (1, -1):
        base = OK & (O[:, 4] == kd) & (O[:, 2] == d); S = [((a, n), m) for a, v in CUT.items() for n, m in v]
        for c in [(s,) for s in S]+[(a, b) for a, b in combinations(S, 2) if a[0][0] != b[0][0]]:
            g = base.copy()
            for _, m in c: g &= m
            if g.sum() < 400 or len(np.unique(day[g])) < 40: continue
            CN_ += 1; v = rs[g]; a, b = g & rec, g & ~rec; L.append((tt(v, day[g]), 100*v.mean(), 100*rs[a].mean() if a.sum() > 80 else np.nan, 100*rs[b].mean() if b.sum() > 80 else np.nan, int(g.sum()), kn, "вершина" if d > 0 else "дно", " + ".join(f"{k}: {n}" for (k, n), _ in c), 100*(O[g & (y > 0), 28].sum()+O[g & (y == 0), 28].sum())/g.sum()-.4, 100*O[g, 29].mean()-.4, 100*np.median(R[g])))
            for i, o in enumerate(AL): w = rs[o][g]; mx[i] = max(mx[i], abs(tt(w, day[g])))
print("углов", CN_, "; чужое будущее: лучшее |t| обычно %.1f, худшее из 20 %.1f; настоящее лучшее %.1f; |t|≥3: %d" % (np.median(mx), mx.max(), max(abs(l[0]) for l in L), sum(abs(l[0]) >= 3 for l in L)))
for l in sorted(L, key=lambda l: -abs(l[0]))[:30]: print("  %s%-9s %-8s %-52s назад сверх монетки %+.1f п.п. (t %+.1f) | 2026 %+.1f, другие %+.1f | n %d | деньги против волны %+.2f%%, по волне %+.2f%% | волна %.0f%%" % ("* " if abs(l[0]) > mx.max() else "  ", l[5], l[6], l[7], l[1], l[0], l[2], l[3], l[4], l[8], l[9], l[10]))
print("самые большие отклонения при |t|≥2:"); [print("   %-9s %-8s %-52s %+.1f п.п. (t %+.1f) | 2026 %+.1f, другие %+.1f | n %d | против %+.2f%%, по %+.2f%%" % (l[5], l[6], l[7], l[1], l[0], l[2], l[3], l[4], l[8], l[9])) for l in sorted([l for l in L if abs(l[0]) >= 2], key=lambda l: -abs(l[1]))[:15]]; print("конец")
