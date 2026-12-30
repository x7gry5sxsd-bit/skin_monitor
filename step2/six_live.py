from sixlib import *
from sklearn.linear_model import LogisticRegression as LR
nm, P, W, Q, G2, cf = base(); lc = Q["lc"]; T = np.arange(24*32-1, NF-80, 24); I, t, SC, X = rows(nm, P, W, Q, G2, cf, T); L1, _ = pay(P, lc, cf, I, t, 24, 1, cost=0); g = np.isfinite(L1); I, t, X, L1 = I[g], t[g], X[g], L1[g]; d = t//24; up, dn = L1 >= .25, L1 <= -.2; Y = {"2023": t < 8760, "2024": t >= 8760, "2023–2024": t > 0} if OLD else {"2025": t < SP-26, "2026": t >= SP}
J = [0, 1, 3, 5, 7, 8, 16, 17, 20, 21, 22]; Z = np.column_stack([X[:, J], W[I, 7, t]]); N_ = [FN[j] for j in J]+["вошли за сутки"]; Z[:, 1] = np.log1p(Z[:, 1]); Z[:, 10] = np.log(Z[:, 10]); FM = "step2/out/six_live/model.json"
if not OLD:
    a = Y["2025"]; lo, hi, md = np.nanquantile(Z[a], .01, 0), np.nanquantile(Z[a], .99, 0), np.nanmedian(Z[a], 0); C_ = lambda z: np.clip(np.where(np.isfinite(z), z, md), lo, hi); mu, sd = C_(Z[a]).mean(0), C_(Z[a]).std(0); S1 = (C_(Z)-mu)/sd; b = a & (up | dn); m1 = LR(C=.05, max_iter=2000).fit(S1[a], up[a]); m2 = LR(C=.05, max_iter=2000).fit(S1[b], up[b]); m3 = LR(C=.05, max_iter=2000).fit(S1[a], (up | dn)[a])
    M = dict(names=N_, lo=lo.tolist(), hi=hi.tolist(), md=md.tolist(), mu=mu.tolist(), sd=sd.tolist(), up=[float(m1.intercept_[0])]+m1.coef_[0].tolist(), sign=[float(m2.intercept_[0])]+m2.coef_[0].tolist(), big=[float(m3.intercept_[0])]+m3.coef_[0].tolist())
    p = 1/(1+np.exp(-(M["big"][0]+S1[a]@np.array(M["big"][1:])))); M["q"] = [float(np.quantile(p, .5)), float(np.quantile(p, .9))]; json.dump(M, open(FM, "w"), ensure_ascii=False, indent=1)
else: M = json.load(open(FM))
A_ = {k: np.array(v) for k, v in M.items() if k != "names"}; S1 = (np.clip(np.where(np.isfinite(Z), Z, A_["md"]), A_["lo"], A_["hi"])-A_["mu"])/A_["sd"]; pr = lambda k: 1/(1+np.exp(-(A_[k][0]+S1@A_[k][1:]))); pu, ps, pb = pr("up"), pr("sign"), pr("big")
print("\n=== Ш9 ==="); [print("   %-22s взлёт %+.2f, знак %+.2f, сильный ход %+.2f" % (n, M["up"][j+1], M["sign"][j+1], M["big"][j+1])) for j, n in enumerate(N_)]
for k, m in Y.items():
    ix = np.where(m)[0]; e, tv = boot(lambda j: auc(pu[ix][j], up[ix][j])-auc(X[ix, 22][j], up[ix][j]), d[ix]); a, ta, _ = auct(pu[m], up[m], d[m]); z = m & (up | dn); c, tc, n = auct(ps[z], up[z], d[z]); b, tb, _ = auct(pb[m], (up | dn)[m], d[m]); b2, _, _ = auct(X[m, 22], (up | dn)[m], d[m])
    print("  %s: взлёт AUC %.3f (t %.1f), больше размаха на %+.3f (t %.2f) | знак сильного хода %.3f (t %.2f, n %d) | сильный ход %.3f (размах один %.3f)" % (k, a, ta, e, tv, c, tc, z.sum(), b, b2))
    for lab, u in (("обычная", pb < M["q"][0]), ("заметная", (pb >= M["q"][0]) & (pb < M["q"][1])), ("высокая", pb >= M["q"][1])):
        for s2, w in (("", u), (" знак вверх", u & (ps >= .5)), (" знак вниз", u & (ps < .5))):
            w = w & m
            if w.sum() > 30: print("      %s%s: n %d, взлётов %.1f%%, обвалов %.1f%%, медиана %+.1f%%, держатель в среднем %+.2f%%, хуже −0 %.0f%%" % (lab, s2, w.sum(), 100*up[w].mean(), 100*dn[w].mean(), 100*np.median(L1[w]), 100*L1[w].mean(), 100*(L1[w] < 0).mean()))
