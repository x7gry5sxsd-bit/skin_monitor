from slib import *
from sklearn.ensemble import HistGradientBoostingRegressor
nm, P, W, Q = build(); lc, ok, s7, q7 = Q["lc"], Q["ok"], Q["s7"], Q["q7"]; N = lc.shape[1]; f24, m24 = market(lc, ok, 24); y = (f24-m24); mk = np.array([np.nanmedian(np.where(ok[:, t], Q["r1"][:, t], np.nan)) if ok[:, t].sum() > 40 else 0 for t in range(N)]); lm = np.cumsum(np.nan_to_num(mk))[None]
loi, ls, lt = np.log(P["oi"]), np.log(P["lsr"]), np.log(P["top"]); cq, ctb, cn, cp = (np.concatenate([np.zeros((len(nm), 1)), np.cumsum(np.nan_to_num(P[k]), 1)], 1) for k in ("q", "tb", "n", "prem"))
T = np.arange(743, N-25, 8); I, J = np.where(ok[:, T] & np.isfinite(y[:, T]) & np.isfinite(W[:, 0][:, T])); t = T[J]; s = s7[I, t]; print("строк", len(I), "2025:", (t < SPLIT).sum(), flush=True)
def chap(a, b):                                                    # глава: часы (t−a, t−b]
    u, v = t-a, t-b; w = a-b; k = math.sqrt(w/24); vol = cq[I, v+1]-cq[I, u+1]; n = cn[I, v+1]-cn[I, u+1]
    return np.column_stack([(lc[I, v]-lc[I, u])/s/k, (lm[0, v]-lm[0, u])/.03/k, np.log((vol/w+1)/(q7[I, t]+1)), loi[I, v]-loi[I, u], (ctb[I, v+1]-ctb[I, u+1])/np.maximum(vol, 1)-.5, ls[I, v]-ls[I, u], lt[I, v]-lt[I, u], (cp[I, v+1]-cp[I, u+1])/w*1e4, np.log((vol+1)/(n+1))-np.log((q7[I, t]*w+1)/(np.maximum(n, 1))), W[I, 2, v]-W[I, 3, v]])
CH = [chap(a, b) for a, b in ((72, 48), (48, 24), (24, 12), (12, 6), (6, 0))]; NOW = np.column_stack([W[I, j, t] for j in range(8)]+[ls[I, t], lt[I, t], P["prem"][I, t]*1e4, s]); A = np.column_stack([NOW, chap(24, 0), chap(72, 0)]); B = np.column_stack([NOW]+CH); rng = np.random.default_rng(0); pm = np.argsort(rng.random((len(I), 5)), 1); C3 = np.stack(CH, 1); V = np.column_stack([NOW, np.take_along_axis(C3, pm[:, :, None], 1).reshape(len(I), -1)])
yy = y[I, t]; yz = np.clip(yy/s, -5, 5); tr = t < SPLIT-24; te = t >= SPLIT; day_ = t//24; res = {}; PR = {}
for k, X in (("А сейчас", A), ("Б главы по порядку", B), ("В главы вперемешку", V)):
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=.04, max_leaf_nodes=24, min_samples_leaf=800, l2_regularization=30, early_stopping=False, random_state=0).fit(X[tr], yz[tr]); PR[k] = m.predict(X)
r24 = lc[I, t]-lc[I, t-24]; PR["простое: ход продолжится"] = r24/s; PR["простое: ход вернётся"] = -r24/s; PR["простое: против запертых"] = W[I, 3, t]-W[I, 2, t]
print("\n=== И3. 2026 год, модель его не видела ===\nобычный ход сверх рынка за сутки %.2f%%" % (100*np.median(abs(yy[te])))); IC = {}
for k, p in PR.items():
    d = ic(p[te], yy[te], day_[te]); IC[k] = d; hl = len(d)//2; o = []
    for q in (.01, .001):
        hi, lo = p >= np.quantile(p[tr], 1-q), p <= np.quantile(p[tr], q)
        for lab, w, sg in (("верх", hi & te, 1), ("низ", lo & te, -1)):
            if w.sum() > 20: v = 100*(sg*yy[w]-.004); o.append("%s %g%%: n %d, верно %.0f%%, после издержек %+.2f%% (t %.2f)" % (lab, 100*q, w.sum(), 100*(sg*yy[w] > 0).mean(), v.mean(), ct(v, day_[w])))
    st = abs(yz) >= 2.5; w = te & st; up = yz[w] > 0; rr = rankdata(p[w]); au = (rr[up].sum()-up.sum()*(up.sum()+1)/2)/(up.sum()*(~up).sum()); print("%-28s связь %+.4f, t %.2f, половины %+.4f/%+.4f | сильный ход вверх или вниз: AUC %.3f (n %d) | %s" % (k, d.mean(), tt(d), d[:hl].mean(), d[hl:].mean(), au, w.sum(), "; ".join(o)), flush=True)
a, b, v = (IC[k] for k in ("А сейчас", "Б главы по порядку", "В главы вперемешку")); print("Б − А: %+.4f, t %.2f | Б − В: %+.4f, t %.2f" % ((b-a).mean(), tt(b-a), (b-v).mean(), tt(b-v)))
print("\nЧто читает модель Б (перестановка главы целиком, потеря связи):"); m = HistGradientBoostingRegressor(max_iter=300, learning_rate=.04, max_leaf_nodes=24, min_samples_leaf=800, l2_regularization=30, early_stopping=False, random_state=0).fit(B[tr], yz[tr]); w = np.where(te)[0]; w = rng.choice(w, min(150000, len(w)), replace=False); base = ic(m.predict(B[w]), yy[w], day_[w], 20).mean(); nn = NOW.shape[1]; pz = rng.permutation(len(w))
for lab, cols in [("журнал и состояние сейчас", list(range(nn)))]+[(f"глава {q}", list(range(nn+10*i_, nn+10*i_+10))) for i_, q in enumerate(("72–48", "48–24", "24–12", "12–6", "6–0"))]+[(f, [nn+10*i_+j for i_ in range(5)]) for j, f in enumerate(("ход монеты", "ход рынка", "оборот", "ОИ", "рыночные покупки", "толпа", "крупные", "премия", "размер сделки", "запертые"))]: Z = B[w].copy(); Z[:, cols] = Z[pz][:, cols]; print("   %s: %+.4f" % (lab, base-ic(m.predict(Z), yy[w], day_[w], 20).mean()))
