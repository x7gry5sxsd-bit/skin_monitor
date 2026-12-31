"""Что делает цена после флага по часам; видна ли СТОРОНА большого рывка; выйти и вернуться."""
from trade_feat import *
from trade_c_lib import expo
from sklearn.ensemble import HistGradientBoostingClassifier as HC
OPEN = os.path.exists("step2/TRADE_OPEN"); FN = ["Ф1 новая волна", "Ф2 толпа рядом", "Ф3 бьют против", "Ф4 деньги против", "Ф5 рынок", "Ф6 отработала", "два сразу"]; HH = (3, 12, 36, 72, 144)
have = {k for k in ("new", "n6") if glob.glob(f"data/**/tm_{k}_0.npz", recursive=True)}
for era, wv in (("n6", 6), ("new", 1), ("new", 5), ("new", 2)):
    if era not in have: continue
    D0 = load(era, (wv,)); D0 = cut(D0, D0.has); PT = [("учёба", D0.era == "учёба"), ("выбор", D0.era == "выбор")]+([("закрытое 2026", np.isin(D0.era, ("закрытое 2026", "декабрь 2026")))] if OPEN else [])
    print("\n=== %s: ход в нашу сторону после флага через 15 мин, 1, 3, 6, 12 ч ===" % NAMES[wv], flush=True)
    for lab, u in PT:
        D = cut(D0, u); g = D.day; F = flags(D); P = path(D); n5 = F[:, :, :5].sum(2) >= 2; print("--", lab, D.n)
        for j in range(7):
            Z = F[:, 1:, j] if j < 6 else n5[:, 1:]; hit = Z[:, :240].any(1); i = np.where(hit)[0]
            if len(i) < 30: continue
            k = Z[i].argmax(1)+1; p = P[i, 5*k+1]; o = []
            for h in HH: e = np.minimum(5*(k+h)+1, 1441); x = (P[i, e]-p)/(1+D.d[i]*p); o.append("%+.2f (t %.1f)" % (100*x.mean(), ct(x, g[i])))
            print("     %-18s n %d: %s" % (FN[j], len(i), " | ".join(o)))
        n5s = np.maximum.accumulate(~F, 1) if False else None; raw = F[:, :, :5].sum(2); h0 = pnl(D, hold(D)); w = np.where(raw >= 2, 0, 1).astype(np.float32); w[:, 0] = 1
        for need, lab2 in ((2, "выйти при двух флагах, вернуться, когда погасли"), (1, "выйти при одном, вернуться, когда погасли")): w = np.where(raw >= need, 0, 1).astype(np.float32); w[:, 0] = 1; print(line(lab2, expo(D, w), g, h0)+" | в сделке %.0f%% времени, перемен %.1f" % (100*w.mean(), np.abs(np.diff(w, axis=1)).sum(1).mean()))
        w = np.where(raw >= 2, 1.5, 1).astype(np.float32); print(line("наоборот: при двух флагах добавить половину", expo(D, w), g, h0))
    D = D0; X, NX, NP = feats(D); P = path(D); T = 5*GR+1; T2 = np.minimum(T+60, 1441); p = P[:, T]; m = X.shape[1]; hi = np.stack([D.h[:, a:b].max(1) for a, b in zip(T, T+60)], 1); lo = np.stack([D.l[:, a:b].min(1) for a, b in zip(T, T+60)], 1); px = D.o[:, T]; up, dn = np.expm1(hi-px), -np.expm1(lo-px); S = D.d[:, None]; ag = np.where(S < 0, up, dn); fo = np.where(S < 0, dn, up); big = (ag >= .1) | (fo >= .1); y = (ag > fo); I = np.repeat(np.arange(D.n), m).reshape(D.n, m); XX = X.reshape(-1, X.shape[2]); b, y_, e = big.reshape(-1), y.reshape(-1), D.era[I].reshape(-1); g = D.day[I].reshape(-1); tr = b & (e == "учёба")
    print("  СТОРОНА большого рывка (≥10%% за час): случаев учёбы %d, против нас %.0f%%" % (tr.sum(), 100*y_[tr].mean()))
    for nm_, ix in (("цена", list(range(NP))), ("цена и причина", list(range(len(NX))))):
        q = HC(max_iter=150, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=300, l2_regularization=50, random_state=0).fit(XX[tr][:, ix], y_[tr]); a_ = HC(max_iter=150, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=300, l2_regularization=50, random_state=0).fit(XX[e == "учёба"][:, ix], b[e == "учёба"])
        for lab in ("выбор",)+(("закрытое 2026",) if OPEN else ()): te = b & (e == lab); s, t = auct(q.predict_proba(XX[te][:, ix])[:, 1], y_[te], g[te]); al = e == lab; s2, t2 = auct(a_.predict_proba(XX[al][:, ix])[:, 1], b[al], g[al]); print("     %s, %s: БУДЕТ ли рывок — AUC %.3f (t %.1f); В КАКУЮ сторону — AUC %.3f (t %.1f), случаев %d" % (nm_, lab, s2, t2, s, t, te.sum()), flush=True)
