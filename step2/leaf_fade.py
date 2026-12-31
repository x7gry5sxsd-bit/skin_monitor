"""Почему сторона гаснет после 15 минут: ход, который приносит прогноз, по отрезкам. Правила — PREREG_LEAF.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import sklearn, sklearn.ensemble; sys.path = _p
from lib import *
import glob, pickle; PK = pickle.load(open("step2/out/front_live/model.pkl", "rb")); HZ = (1, 5, 15, 60, 240, 1440); D = {}
for f in sorted(glob.glob("data/**/f*.npz", recursive=True)): z = np.load(f); D[os.path.basename(f)[1:8]] = dict(X=z["X"], Y=z["Y"], K=z["K"]); FN = [str(x) for x in z["F"]]
def t_(v, g): u, k = np.unique(g, return_inverse=True); m = v.mean(); d = np.bincount(k, v-m); return m/(math.sqrt((d**2).sum()*len(u)/(len(u)-1))/len(v))
ix = [FN.index(n) for n in PK["R"]]
for lab, ms in (("декабрь 2026", ["2026-12"]), ("2024", ["2024-06", "2024-11"])):
    X, Y, K = (np.concatenate([D[m][k] for m in ms]) for k in "XYK"); S = Y[:, -1]; g = K[:, 0]//1440; r = np.stack([np.expm1(Y[:, 5*i])-Y[:, 5*i+4] for i in range(4)], 1); ok = np.isfinite(r).all(1); seg = np.c_[r[:, 0], np.diff(r, axis=1)]
    for h in (1, 5, 15, 60):
        p = PK["dir"][h].predict_proba(X[:, ix])[:, 1]; c = np.abs(p-np.median(p)); w = ok & (c >= np.quantile(c, .9)); s = np.where(p[w] > np.median(p), 1, -1)
        print(f"{lab}, прогноз на {h} мин, ясные 10%: ход против рынка по отрезкам 0–1, 1–5, 5–15, 15–60 минут, сотые доли %:", " | ".join(f"{1e4*(s*seg[w, i]).mean():+.2f} (t {t_(s*seg[w, i], g[w]):.1f}, шум {1e4*np.abs(seg[w, i]).mean():.0f})" for i in range(4)), flush=True)
