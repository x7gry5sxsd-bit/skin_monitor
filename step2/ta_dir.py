"""Куда рынок: индикаторы биткоина и средние по хору против будущего хода хора. PREREG_PUPIL.md"""
from two_lib import *
RID = int(sys.argv[1]); fetch(RID, "scan-*", "sc")
def pct(v, w):
    """место среди прошлых w замеров, только прошлое"""
    o = np.full(v.shape, np.nan)
    for a in range(w//3, len(v)):
        p = v[max(0, a-w):a]; g = np.isfinite(p).sum(0); o[a] = np.where(g > w//4, ((p < v[a]).sum(0)+.5*(p == v[a]).sum(0))/np.maximum(g, 1), np.nan)
    return np.where(np.isfinite(v), o, np.nan)
def one(tf, sh):
    out = collections.defaultdict(list); per = {1: 540, 4: 540, 24: 120}[tf]
    for e in ("y22", "old", "new"):
        z = np.load(glob.glob(f"sc/**/scan_{e}_{tf}_{sh}.npz", recursive=True)[0]); MK = z["MK"][:, 0]; L = z["LOOK"]; yr = np.array([time.gmtime(int(z["T0"])+int(t)*3600).tm_year for t in L]); wk = L//168; ev = z["kind"] == "событие"
        for src, F in (("биткоин", z["FB"]), ("хор в среднем", z["FC"][:, 0])):
            F = F.astype(float); P = pct(F, per)
            for y in sorted(set(yr)):
                g = yr == y
                for h in range(MK.shape[1]):
                    m = MK[g, h]; q = np.isfinite(m); s = np.where(ev, np.sign(np.nan_to_num(F[g])), (P[g] >= .8)*1.-(P[g] <= .2)*1.)[q]; mm = m[q]-np.mean(m[q]); w = wk[g][q]; u, iv = np.unique(w, return_inverse=True); S = np.zeros((len(u), s.shape[1])); np.add.at(S, iv, s*mm[:, None]); n = np.abs(s).sum(0); t = S.sum(0)/np.sqrt(np.maximum((S**2).sum(0), 1e-12)); av = S.sum(0)/np.maximum(n, 1)
                    for k in range(len(t)): out[src, str(z["names"][k]), h].append((y, t[k] if n[k] >= 20 else np.nan, av[k]))
    return out, [int(x) for x in z["HZ"]]
for tf in (1, 4, 24):
    R = {s: one(tf, s) for s in (0, 1, 2)}; hz = R[0][1]; X = {}
    for s in R:
        for k, v in R[s][0].items():
            t = np.array([a[1] for a in v]); g = np.isfinite(t); X.setdefault(s, {})[k] = (np.nansum(t)/math.sqrt(max(g.sum(), 1)), g.sum() >= 4 and len(set(np.sign(t[g]))) == 1, v)
    for src in ("биткоин", "хор в среднем"):
        b = {s: np.array([abs(v[0]) for k, v in X[s].items() if v[1] and k[0] == src] or [0]) for s in X}; print("свеча %d ч, %s: попыток %d; один знак и |t|≥3: %d (перемешанные %d/%d), лучшее %.1f (%.1f/%.1f)" % (tf, src, sum(k[0] == src for k in X[0]), *[(b[s] >= 3).sum() for s in (0, 1, 2)], *[b[s].max() for s in (0, 1, 2)]))
        for k, v in sorted(((k, v) for k, v in X[0].items() if v[1] and k[0] == src), key=lambda x: -abs(x[1][0]))[:8]: print("    %-44s %3d ч t %+.1f | %s" % (k[1][:44], hz[k[2]], v[0], " ".join("%d %+.2f%%" % (a, 100*c) for a, _, c in v[2])))
print("конец")
