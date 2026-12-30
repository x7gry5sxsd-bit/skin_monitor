"""Перекрёстно: 6 кусков по 4 дня подряд. Правила — PREREG_DEADLINES.md, раздел Г."""
import sys; sys.path.insert(0, "step2")
from lib import *
import glob
from sklearn.ensemble import HistGradientBoostingRegressor
from scipy.stats import spearmanr
D = collections.defaultdict(list)
for f in sorted(glob.glob("data/**/*.npz", recursive=True)): D[f.split("/")[-1][:7]].append(np.load(f))
days = sorted(D); print("дней", len(days), days[0], days[-1]); J = lambda k: np.concatenate([z[k] for d in days for z in D[d]]); X, Y, M, C = J("X"), J("Y"), J("M"), J("C"); dd = np.concatenate([np.full(len(z["C"]), i) for i, d in enumerate(days) for z in D[d]]); fold = dd*6//len(days); print("строк", len(C), "монет", len(set(C)))
Hn = (1, 5, 15, 60); res = {}
for j, h in enumerate(Hn):
    s = M[:, 1]*math.sqrt(h); y = Y[:, j]; yn = np.clip(y/s, -4, 4); P = np.full(len(y), np.nan); TH = {q: np.zeros(len(y), bool) for q in (.1, .01, .001)}
    for f in range(6):
        tr, te = np.where(fold != f)[0], np.where(fold == f)[0]
        m = HistGradientBoostingRegressor(max_iter=250, learning_rate=.05, max_leaf_nodes=20, min_samples_leaf=600, l2_regularization=20, max_bins=127, early_stopping=False, random_state=0).fit(X[tr], yn[tr]); P[te] = m.predict(X[te])
    e = P*s; c = .001+M[:, 2]                                        # издержки: 0,05% на вход и выход + половина спреда дважды
    a = abs(P); print(f"\n{h} мин: обычный ход {1e4*np.median(abs(y)):.1f} б.п., издержки (медиана) {1e4*np.median(c):.1f} б.п., связь прогноза с ходом {spearmanr(P, y)[0]:+.4f}; по дням: {np.mean([spearmanr(P[dd==d], y[dd==d])[0] > 0 for d in range(len(days))])*100:.0f}% дней со знаком +"); res[h] = {}
    for nm, z in (("уверенность", a), ("обещанный ход минус издержки", abs(e)-c)):
        for q in (1, .1, .01, .001):
            k = z >= np.quantile(z, 1-q) if q < 1 else np.ones(len(z), bool); g = np.sign(P[k])*y[k]; n = g-c[k]; d = dd[k]; hf = d < len(days)//2; mv = y[k] != 0
            r = {"n": int(k.sum()), "верно_%": 100*(g[mv] > 0).mean(), "ход_бп": 1e4*g.mean(), "t": ct(g, d), "после_издержек_бп": 1e4*n.mean(), "t_после": ct(n, d), "половины_бп": [1e4*n[hf].mean() if hf.any() else 0, 1e4*n[~hf].mean() if (~hf).any() else 0], "монет": len(set(C[k])), "дней": len(set(d))}; res[h][f"{nm}|{q}"] = r
            print(f"   {nm}, верхние {100*q:g}%:", {a_: (round(b, 2) if isinstance(b, float) else [round(w, 1) for w in b] if isinstance(b, list) else b) for a_, b in r.items()}, flush=True)
json.dump(res, open("step2/out/hz_fit/result.json", "w"), ensure_ascii=False, indent=1)
