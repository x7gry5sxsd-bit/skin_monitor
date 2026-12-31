"""Живая сделка: правило Б (модель остатка хода), «цена» против «цены и причины», и видно ли рывок за час."""
from tradelib import *
from trade_feat import *
from sklearn.ensemble import HistGradientBoostingRegressor as HR, HistGradientBoostingClassifier as HC
import pickle
OPEN = os.path.exists("step2/TRADE_OPEN"); os.makedirs("step2/out/trade_b", exist_ok=True); FM = "step2/out/trade_b/models.pkl"; MD = pickle.load(open(FM, "rb")) if OPEN else {}
mk = lambda: HR(max_iter=250, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=1500, l2_regularization=50, random_state=0); mc = lambda: HC(max_iter=200, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=600, l2_regularization=50, random_state=0)
def policy(D, p, q): 
    w = np.where(p >= 0, 1, np.where(p >= min(q, 0), .5, 0)).astype(np.float32); W_ = np.ones((D.n, K), np.float32); W_[:, GR] = w
    for k in range(1, K):
        if k % 3: W_[:, k] = W_[:, k-1]
    return np.minimum.accumulate(W_, 1)
for era in ("new", "old", "y22") if OPEN else ("new",):
    for wv in (1, 2, 3, 4, 5):
        if OPEN and wv not in MD: continue
        D0 = load(era, (wv,)); k_ = D0.has & np.ones(D0.n, bool); D = cut(D0, k_); del D0; X, NX, NP = feats(D); y, y2 = target(D); n, m, F_ = X.shape; I = np.repeat(np.arange(n), m); XX = X.reshape(n*m, F_); yy = y.reshape(-1); Y2 = y2.reshape(-1); g = D.day; h0 = pnl(D, hold(D)); print("\n=== ПРИЧИНА %d: %s, %s, сделок %d, строк %d, рывков ≥10%% против за час %.2f%% ===" % (wv, NAMES[wv], era, n, len(XX), 100*Y2.mean()), flush=True)
        tr = D.era == "учёба"
        if not OPEN and tr.sum() < 100: print("мало"); continue
        P_, H_ = {}, {}
        for lab, ix in (("цена", list(range(NP))), ("цена и причина", list(range(F_)))):
            p = np.full(n*m, np.nan); q = np.full(n*m, np.nan); small = tr.sum() < 1500; msl = 200 if small else None
            if not OPEN:
                fo = (g//7) % 5; tI = tr[I]
                for f in range(5): a = tI & (fo[I] != f); b = tI & (fo[I] == f); M1, M2 = mk(), mc(); (M1.set_params(min_samples_leaf=msl), M2.set_params(min_samples_leaf=msl)) if msl else None; p[b] = M1.fit(XX[a][:, ix], yy[a]).predict(XX[b][:, ix]); q[b] = M2.fit(XX[a][:, ix], Y2[a]).predict_proba(XX[b][:, ix])[:, 1] if Y2[a].sum() > 20 else np.nan
                M1, M2 = mk(), mc(); (M1.set_params(min_samples_leaf=msl), M2.set_params(min_samples_leaf=msl)) if msl else None; M1.fit(XX[tI][:, ix], yy[tI]); M2 = M2.fit(XX[tI][:, ix], Y2[tI]) if Y2[tI].sum() > 20 else None; MD.setdefault(wv, {})[lab] = (M1, M2, float(np.quantile(p[tI], .2)), ix)
            M1, M2, q20, ix = MD[wv][lab]; r_ = np.isnan(p); p[r_] = M1.predict(XX[r_][:, ix]); q[r_] = M2.predict_proba(XX[r_][:, ix])[:, 1] if M2 is not None else np.nan; P_[lab] = p.reshape(n, m); H_[lab] = q.reshape(n, m)
        for part in dict.fromkeys(D.era):
            if part in ("закрытое 2026", "декабрь 2026", "2023–2024", "2022") and not OPEN: continue
            u = D.era == part
            if u.sum() < 40: continue
            Du = cut(D, u); gu = Du.day; print("--", part); print(line("без выхода", h0[u], gu)); R = {}
            for lab in P_:
                w = policy(Du, P_[lab][u], MD[wv][lab][2]); R[lab] = pnl(Du, w); print(line(f"правило Б, {lab}", R[lab], gu, h0[u])+" | вышли %.0f%%" % (100*(w[:, -2] == 0).mean())); pp, v = P_[lab][u].reshape(-1), yy[u[I]]; gg = np.repeat(gu, m); e = np.quantile(pp, [.05, .2, .5, .8, .95]); z = np.searchsorted(e, pp); print("      остаток хода по ступеням прогноза (низ → верх): "+", ".join("%+.2f" % (100*v[z == s].mean()) for s in range(6))+"; связь %+.4f (t %.2f)" % (np.corrcoef(rankdata(pp), rankdata(v))[0, 1], slope_t(rankdata(v)/len(v), rankdata(pp)/len(v), gg)[1]))
                h_ = H_[lab][u].reshape(-1); a, t = auct(H_[lab][u].reshape(-1), Y2[u[I]].astype(bool), gg); print("      рывок ≥10%% против в ближайший час: AUC %.3f (t %.1f), у верхних 1%% бывает в %.1f%%, в среднем %.2f%%; средний ход за этот час у них %+.2f%%" % (a, t, 100*Y2[u[I]][h_ >= np.quantile(h_, .99)].mean() if np.isfinite(h_).all() else np.nan, 100*Y2[u[I]].mean(), 100*hour1(Du)[h_ >= np.quantile(h_, .99)].mean() if np.isfinite(h_).all() else np.nan))
            x = R["цена и причина"]-R["цена"]; print("   причина сверх цены: %+.2f п.п. (t %.2f)" % (100*x.mean(), ct(x, gu)), flush=True)
        if not OPEN:
            from sklearn.inspection import permutation_importance as pi
            u = np.where((D.era == "выбор")[I])[0]; u = np.random.default_rng(1).choice(u, min(60000, len(u)), replace=False)
            if MD[wv]["цена и причина"][1] is not None and Y2[u].sum() > 30: r = pi(MD[wv]["цена и причина"][1], XX[u], Y2[u], scoring="roc_auc", n_repeats=2, random_state=0); print("   что видит рывок (потеря AUC без прибора):", "; ".join("%s %.3f" % (NX[j], r.importances_mean[j]) for j in np.argsort(-r.importances_mean)[:10]))
        del X, XX, D
if not OPEN: pickle.dump(MD, open(FM, "wb"))
