"""Модель «ветра» для живой службы. Учёба май–сентябрь 2026, подгонка октябрь–ноябрь, контроль декабрь (проверка уже открыта: контроль, не доказательство)."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import sklearn; from sklearn.ensemble import HistGradientBoostingClassifier as HC; from sklearn.isotonic import IsotonicRegression as IR; sys.path = _p
from lib import *
import glob, pickle; D = {}
for f in sorted(glob.glob("data/**/w*.npz", recursive=True)): z = np.load(f); D[os.path.basename(f)[1:8]] = {k: z[k] for k in "XYK"}; N = [str(n) for n in z["N"]]
B = lambda ms: {k: np.concatenate([D[m][k] for m in ms]) for k in "XYK"}; a, c, t = B([f"2026-{m:02d}" for m in range(5, 10)]), B(["2026-10", "2026-11"]), B(["2026-12"]); use = [i for i, n in enumerate(N) if not n.startswith("В EUR")]; own = [i for i in use if N[i][0] == "С"]; PK = dict(N=[N[i] for i in use], h={}, версия="ветер 1", sk=sklearn.__version__); YC = {1: 2, 5: 6, 15: 7}
def t_(v, g): u, k = np.unique(g, return_inverse=True); m = v.mean(); d = np.bincount(k, v-m); return m/(math.sqrt((d**2).sum()*len(u)/(len(u)-1))/len(v))
for h, j in YC.items():
    for lab, cc in (("своё", own), ("своё + ветер", use)):
        y = [b["Y"][:, j].astype(float) for b in (a, c, t)]; k = [np.isfinite(v) & (v != 0) for v in y]; m = HC(max_iter=200, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=2000, l2_regularization=20, random_state=1).fit(a["X"][k[0]][:, cc], y[0][k[0]] > 0); q = m.predict_proba(c["X"][k[1]][:, cc])[:, 1]; i = IR(out_of_bounds="clip", y_min=.05, y_max=.95).fit(q, y[1][k[1]] > 0); pc = i.predict(q); th = float(np.quantile(np.maximum(pc, 1-pc), .97)); u = np.abs(y[1][k[1]])/(c["K"][k[1], 2]*math.sqrt(h)); p = i.predict(m.predict_proba(t["X"][k[2]][:, cc])[:, 1]); yy = y[2][k[2]] > 0; C = np.maximum(p, 1-p); ok = (p >= .5) == yy; mv = y[2][k[2]]*np.where(p >= .5, 1, -1); g = t["K"][k[2], 0]//86400
        print(f"{h} мин, {lab}, декабрь: верно {100*ok.mean():.2f}% |", " | ".join(f"порог {x:.3f} ({w.sum()}): {100*C[w].mean():.1f}→{100*ok[w].mean():.1f}, ход {1e4*mv[w].mean():+.2f} (t {t_(mv[w], g[w]):.1f}), вверх {100*(p[w] >= .5).mean():.0f}%" for x in (float(np.quantile(C, .9)), th, float(np.quantile(C, .99))) for w in [C >= x] if w.sum() > 50), flush=True)
    PK["h"][h] = (m, i.X_thresholds_, i.y_thresholds_, (float(np.quantile(u, .25)), float(np.quantile(u, .9))), th)
pickle.dump(PK, open("step2/out/wind_live/wind.pkl", "wb"))
