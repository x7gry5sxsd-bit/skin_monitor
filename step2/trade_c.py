"""Причина 6: взлёт без покупателей в любую минуту. Держать, выходить, входить по флагу. PREREG_TRADE.md."""
from trade_feat import *
from sklearn.ensemble import HistGradientBoostingRegressor as HR
import pickle
OPEN = os.path.exists("step2/TRADE_OPEN"); os.makedirs("step2/out/trade_c", exist_ok=True); FM = "step2/out/trade_c/m.pkl"; FN = ["Ф1 новая волна", "Ф2 толпа рядом", "Ф3 бьют против", "Ф4 деньги против", "Ф5 рынок", "Ф6 отработала"]; r = np.random.default_rng(5)
D0 = load("n6", (6,)); print("входов", D0.n, "с позициями %.0f%%" % (100*D0.has.mean())); TRN = D0.era == "учёба"
def expo(D, w, lag=1, cu=.002):
    """доля меняется в обе стороны: каждая перемена стоит 0,2%"""
    c = np.abs(np.diff(np.concatenate([np.zeros((D.n, 1)), w[:, :288], np.zeros((D.n, 1))], 1), axis=1)).sum(1)*cu; P = path(D); T = np.clip(5*np.arange(K)+lag, 0, 1445); T[0] = 0; dX = np.diff(P[:, T], axis=1); return (w[:, :288]*dX).sum(1)-(w[:, :288]*fund(D)[:, 1:]).sum(1)-c
def later(D, first, mx=144):
    """вход в момент first (пятиминутка), держим до конца суток; nan — не вошли"""
    P = path(D); i = np.arange(D.n); ok = (first > 0) & (first <= mx); k = np.where(ok, first, 0); p = P[i, 5*k+1]; f = np.cumsum(fund(D), 1); v = (P[:, 1441]-p)/(1+D.d*p)-(f[:, 288]-f[i, k])/(1+D.d*p)-COST; return np.where(ok, v, np.nan)
def report(D, lab, M):
    g = D.day; h0 = pnl(D, hold(D)); print("\n--", lab, "входов", D.n, "суток", len(set(g))); print(line("без выхода, 24 ч", h0, g)); f = lambda u: ", ".join("%s %+.1f%% (%d)" % (y, 100*h0[m].mean(), m.sum()) for y in sorted({day(t)[:7] for t in D.t0}) if (m := np.array([day(t)[:7] == y for t in D.t0])).sum()); print("   по месяцам:", f(0)); h = D.has
    print("   срок: "+"; ".join("%d ч %+.2f%% (t %.1f)" % (q, 100*(x := pnl(D, hold(D), end=12*q)).mean(), ct(x, g)) for q in (1, 4, 8, 12, 24)))
    for q in (2, 4, 8): v = pnl(D, hold(D), end=12*q); print(line("держать %d ч" % q, v, g, h0))
    for q in (4, 8): v, hit, _ = stop(D, .25, 12*q); print(line("держать %d ч, стоп 25%% (%.0f%%)" % (q, 100*hit.mean()), v, g, h0))
    for s in (.15, .25, .40): v, hit, _ = stop(D, s); print(line("стоп %.0f%% (сработал в %.0f%%)" % (100*s, 100*hit.mean()), v, g, h0))
    if h.sum() < 25: return
    D = cut(D, h); g = D.day; h0 = h0[h]; F = flags(D); w = rule_a(F); print(line("  с данными о позициях: без выхода", h0, g)); print(line("правило А (выход по причине)", pnl(D, w), g, h0)); print(line("правило А, срок 4 ч", pnl(D, w, end=48), g, h0)); print(line("правило А, срок 8 ч", pnl(D, w, end=96), g, h0)); P = path(D); X = P[:, 1441]; an = lambda js: np.where(F[:, 1:, js].any(2).any(1), F[:, 1:, js].any(2).argmax(1)+1, 0)
    for j in range(6):
        k = an([j]); i = np.where((k > 0) & (k < 276))[0]
        if len(i) < 15: continue
        p = P[i, 5*k[i]+1]; x = (X[i]-p)/(1+D.d[i]*p); print("     %-18s у %.0f%%, медиана часа %.1f, цена к мигу %+.1f%%, остаток после флага %+.2f%% (t %.2f), худший %+.0f%%" % (FN[j], 100*len(i)/D.n, np.median(k[i])/12, 100*np.median(p), 100*x.mean(), ct(x, g[i]), 100*x.min()))
    k = an([0, 1, 3]); v = later(D, k); u = np.isfinite(v); print(line("вход по флагу (Ф1/Ф2/Ф4, до 12 ч)", v[u], g[u])+" | те же, вход сразу %+.2f%%; без флага, вход сразу %+.2f%% (%d)" % (100*h0[u].mean(), 100*h0[~u].mean() if (~u).any() else 0, (~u).sum())); W2 = np.full((D.n, K), .5, np.float32); W2[u] += .5*(np.arange(K) >= k[u][:, None]); print(line("половина сразу, половина по флагу", expo(D, W2), g, h0))
    kr = np.where(u, k, 0); B = []
    for _ in range(300): j = r.permutation(D.n); z = later(D, kr[j]); B.append(np.nanmean(z))
    print("      вход в чужой миг: %+.2f%% (5–95%%: %+.2f…%+.2f); свой лучше в %.0f%%" % (100*np.mean(B), 100*np.quantile(B, .05), 100*np.quantile(B, .95), 100*np.mean(np.nanmean(v) > np.array(B)))); rnd = later(D, r.integers(1, 144, D.n)); print("      вход в случайную минуту первых 12 ч: %+.2f%%" % (100*np.nanmean(rnd)))
    Xf, NX, NP = feats(D); n, m, Q_ = Xf.shape; y, _ = target(D); XX = Xf.reshape(n*m, Q_); I = np.repeat(np.arange(n), m)
    for nm_, ix in (("цена", list(range(NP))), ("цена и причина", list(range(Q_)))):
        mk = lambda: HR(max_iter=150, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=250, l2_regularization=50, random_state=0)
        if lab == "учёба":
            fo = (g//7) % 5; p = np.zeros(n*m)
            for q in range(5): a = fo[I] != q; p[~a] = mk().fit(XX[a][:, ix], y.reshape(-1)[a]).predict(XX[~a][:, ix])
            mo = mk().fit(XX[:, ix], y.reshape(-1)); M[nm_] = (mo, np.quantile(p, [.2, .5, .8]))
        else: p = M[nm_][0].predict(XX[:, ix])
        q2, q5, q8 = M[nm_][1]; e = np.quantile(p, [.2, .5, .8, .95]); z = np.searchsorted(e, p); v = y.reshape(-1); print("   прогноз остатка, %s: по ступеням %s; связь t %.2f" % (nm_, ", ".join("%+.2f" % (100*v[z == s].mean()) for s in range(5)), slope_t(rankdata(v)/len(v), rankdata(p)/len(p), np.repeat(g, m))[1])); p = p.reshape(n, m); w = np.minimum.accumulate(np.where(p >= 0, 1, np.where(p >= min(q2, 0), .5, 0)), 1); Wb = np.ones((n, K), np.float32); Wb[:, 3:285] = np.repeat(w, 3, 1); Wb[:, 285:] = w[:, -1:]; print(line(f"правило Б, {nm_}", pnl(D, Wb), g, h0))
        s = np.where(p >= q8, 1., np.where(p >= q5, .5, 0.)); s = np.maximum.accumulate(s, 1); Ws = np.zeros((n, K), np.float32); Ws[:, 3:285] = np.repeat(s, 3, 1); Ws[:, 285:] = s[:, -1:]; v = expo(D, Ws); u = Ws.max(1) > 0; av = Ws[:, :288].mean(1); print(line(f"вход, когда причина крепнет ({nm_})", v[u], g[u])+" | вошли в %.0f%%, средняя доля времени %.2f; на единицу занятых денег %+.2f%% против %+.2f%% у «сразу»" % (100*u.mean(), av[u].mean(), 100*v[u].sum()/av[u].sum(), 100*h0.mean()))
    bad = np.argsort(h0)[:12]; print("   худшие:", "; ".join("%s %s %+.0f%%" % (D.c[i], day(D.t0[i]), 100*h0[i]) for i in bad))
M = pickle.load(open(FM, "rb")) if OPEN else {}
for lab in ("учёба", "выбор")+(("закрытое 2026", "декабрь 2026") if OPEN else ()): report(cut(D0, D0.era == lab), lab, M)
if not OPEN: pickle.dump(M, open(FM, "wb"))
else:
    for era in ("o6", "y6", "z6"): D = load(era, (6,)); report(D, str(D.era[0]), M)
