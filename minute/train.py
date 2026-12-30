"""Обучение и одна честная проверка. Правила — PREREG.md."""
import glob, json, math, collections, numpy as np, joblib
from sklearn.ensemble import HistGradientBoostingClassifier
from feat import NAMES
F = sorted(glob.glob("data/**/*.npz", recursive=True)); D = {f[-11:-4]: np.load(f) for f in F}; print("дней", len(D), list(D))
def part(a, b):
    k = [m for m in D if a <= m <= b]; return (np.vstack([D[m]["X"] for m in k]).astype(np.float32), np.concatenate([D[m]["Y"] for m in k]), np.vstack([D[m]["M"] for m in k]), np.concatenate([D[m]["C"] for m in k]))
TR, VA, TE = part("2025-01", "2026-06"), part("2026-07", "2026-09"), part("2026-10", "2026-12"); print("строк", [len(x[1]) for x in (TR, VA, TE)])
sgn = lambda y: np.sign(y).astype(int) + 1                                     # 0 вниз, 1 стоит, 2 вверх
m = HistGradientBoostingClassifier(max_iter=350, learning_rate=.05, max_leaf_nodes=24, min_samples_leaf=400, l2_regularization=10, max_bins=127, early_stopping=False, random_state=0).fit(TR[0], sgn(TR[1]))
P = {n: m.predict_proba(x[0]) for n, x in (("VA", VA), ("TE", TE))}; conf = {n: np.maximum(p[:, 0], p[:, 2]) for n, p in P.items()}; sd = {n: np.where(p[:, 2] >= p[:, 0], 1, -1) for n, p in P.items()}
def cool(idx, M, C):                                                           # пауза 60 с по монете
    last, o = {}, []
    for j in idx[np.argsort(M[idx, 0], kind="stable")]:
        if M[j, 0] - last.get(C[j], 0) >= 60: last[C[j]] = M[j, 0]; o.append(j)
    return np.array(o, int)
def ct(x, g):
    x = np.asarray(x, float); d = collections.defaultdict(float); mu = x.mean()
    for a, q in zip(x - mu, g): d[q] += a
    k = len(d); return mu / (math.sqrt(sum(v * v for v in d.values()) * k / (k - 1)) / len(x)) if k > 3 else float("nan")
def rep(nm, j, X, s, th=""):
    y, M, C = X[1][j], X[2][j], X[3][j]; s = s[j]; g = [f"{c}{int(t) // 3600}" for c, t in zip(C, M[:, 0])]; ok = np.sign(y) == s; mv = y != 0; mom = np.sign(M[:, 1]); im = np.sign(X[0][j, 0])
    r = lambda q: 100 * (np.sign(y) == q).mean(); a = {"n": len(j), "верно_%": 100 * ok.mean(), "верно_без_стоит_%": 100 * ok[mv].mean(), "t_к_50": ct(ok[mv] - .5, [q for q, w in zip(g, mv) if w]), "ход_бп": 1e4 * (s * y).mean(), "t_ход": ct(s * y, g), "как_шло_%": r(mom), "назад_%": r(-mom), "перекос_%": r(im), "стоит_%": 100 * (~mv).mean(),
        "t_против_лучшего": min(ct(ok.astype(float) - (np.sign(y) == q), g) for q in (mom, -mom, im)), "спред_бп": 1e4 * np.median(M[:, 2]), "монет": len(set(C)), "сильный_ход_бп": 1e4 * abs(y).mean()}
    print(f"{nm:34s}", {k: round(float(v), 2) for k, v in a.items()}, th); return {k: float(v) for k, v in a.items()}
out = {"порог": {}, "проверка": {}}
for q in (.001, .0025, .005, .01, .02, .05, .1, .3, 1.0):
    th = float(np.quantile(conf["VA"], 1 - q)) if q < 1 else 0.0; out["порог"][str(q)] = th
    for n, X in (("VA", VA), ("TE", TE)):
        j = np.where(conf[n] >= th)[0]; j = cool(j, X[2], X[3])
        if len(j) > 30: z = rep(f"{'порог 07–09' if n == 'VA' else 'ПРОВЕРКА 10–12'}, верхние {100 * q:g}%", j, X, sd[n], round(th, 3)); out["проверка"][f"{n}|{q}"] = z
th = out["порог"]["0.01"]; j = cool(np.where(conf["TE"] >= th)[0], TE[2], TE[3]); print("\nпо монетам (главный порог):")
for c in sorted(set(TE[3][j])): k = j[TE[3][j] == c]; print("  ", c, len(k), "верно %.0f%%" % (100 * (np.sign(TE[1][k]) == sd["TE"][k]).mean()), "ход %+.1f б.п." % (1e4 * (sd["TE"][k] * TE[1][k]).mean()))
for mth in sorted({m_ for m_ in D if m_ >= "2026-07"}): 
    X, p = (VA, "VA") if mth <= "2026-09" else (TE, "TE"); t = X[2][:, 0].astype("datetime64[s]").astype("datetime64[M]").astype(str); k = cool(np.where((conf[p] >= th) & (t == mth))[0], X[2], X[3]); print("  ", mth, len(k), "верно %.1f%%" % (100 * (np.sign(X[1][k]) == sd[p][k]).mean()) if len(k) else "")
print("\nчто делает минуту предсказуемой: доля верхних 1% по группам признака (проверка)"); X = TE[0]; top = conf["TE"] >= th
for f in ("оборот60", "спред", "стоит", "перекос1", "okx_разрыв", "bn_разрыв", "размах5к30", "btc_разрыв", "ход60"):
    v = np.nan_to_num(X[:, NAMES.index(f)]); v = abs(v) if f not in ("оборот60", "спред", "стоит", "размах5к30") else v; q = np.quantile(v, [0, .2, .4, .6, .8, 1]); print("  ", f, [f"{100 * top[(v >= a) & (v <= b)].mean():.2f}%" for a, b in zip(q[:-1], q[1:])])
rng = np.random.default_rng(0); sub = rng.choice(len(TE[1]), min(150000, len(TE[1])), replace=False); Xs = TE[0][sub].copy(); ys = sgn(TE[1][sub]); ll = lambda p: -np.log(np.maximum(p[np.arange(len(ys)), ys], 1e-9)).mean(); b0 = ll(m.predict_proba(Xs)); im = []
for a in range(Xs.shape[1]): z = Xs[:, a].copy(); Xs[:, a] = rng.permutation(z); im.append((ll(m.predict_proba(Xs)) - b0, NAMES[a])); Xs[:, a] = z
print("\nважность признаков (рост ошибки ×1e4):", [(n, round(1e4 * v, 1)) for v, n in sorted(im, reverse=True)[:16]])
pr = np.bincount(sgn(TR[1]), minlength=3) / len(TR[1]); print("ошибка модели %.4f, без признаков %.4f" % (b0, -np.log(np.maximum(pr[ys], 1e-9)).mean()))
joblib.dump({"m": m, "th": out["порог"], "names": NAMES}, "model.joblib", compress=3); json.dump(out, open("result.json", "w"), ensure_ascii=False, indent=1)
