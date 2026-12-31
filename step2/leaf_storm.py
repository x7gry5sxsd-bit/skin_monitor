"""«Качнёт»: хотя бы раз уйдёт на k обычных ходов в любую сторону. Правила — PREREG_LEAF.md, добавка."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import sklearn, sklearn.ensemble; sys.path = _p
from lib import *
import glob, pickle; PK = pickle.load(open("step2/out/front_live/model.pkl", "rb")); HZ = (1, 5, 15, 60, 240, 1440); D = {}; QQ = np.linspace(0, 1, 201)
for f in sorted(glob.glob("data/**/f*.npz", recursive=True)): z = np.load(f); D[os.path.basename(f)[1:8]] = dict(X=z["X"], Y=z["Y"], K=z["K"]); FN = [str(x) for x in z["F"]]
def t_(v, g): u, k = np.unique(g, return_inverse=True); m = v.mean(); d = np.bincount(k, v-m); return m/(math.sqrt((d**2).sum()*len(u)/(len(u)-1))/len(v))
ix = [FN.index(n) for n in PK["F"]]; OUT = {}
def B(ms, h):
    X, Y, K = (np.concatenate([D[m][k] for m in ms]) for k in "XYK"); i = HZ.index(h); u, d = Y[:, 5*i+1], Y[:, 5*i+2]; sh = Y[:, -1]*math.sqrt(h); ok = np.isfinite(u) & np.isfinite(d) & np.isfinite(sh); return np.maximum(u, -d)[ok], (np.exp(PK["sc"][h].predict(X[:, ix]))*sh)[ok], sh[ok], (K[:, 0]//1440)[ok]
for h in (1, 5, 15):
    v, s, sh, g = B(["2026-10", "2026-11"], h); q1, q0 = np.sort(v/s), np.sort(v/sh); OUT[h] = np.quantile(v/s, QQ).tolist(); base = {}
    for lab, ms in (("декабрь", ["2026-12"]), ("2024", ["2024-06", "2024-11"])):
        v, s, sh, g = B(ms, h)
        for k in (1, 1.5, 2):
            y = v >= k*sh; p = 1-np.searchsorted(q1, k*sh/s)/len(q1); p0 = 1-np.searchsorted(q0, k)/len(q0); e = (p0-y)**2-(p-y)**2; print(f"{h} мин, {lab}, {k} хода: бывает {100*y.mean():.1f}% (обычно {100*p0:.1f}%), Brier меньше на {100*e.mean()/((p0-y)**2).mean():.1f}% t {t_(e, g):.1f}, сбылось:", " ".join(f"{100*p[w].mean():.0f}→{100*y[w].mean():.0f}({w.sum()})" for a in np.arange(0, 1, .1) for w in [(p >= a) & (p < a+.1)] if w.sum() >= 150)); base[k] = round(float(p0), 3)
    OUT[f"обычно {h}"] = base
json.dump(OUT, open("step2/out/leaf_storm/storm.json", "w"), ensure_ascii=False)
