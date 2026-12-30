from sixlib import *
import pickle
from sklearn.ensemble import HistGradientBoostingClassifier as HG
nm, P, W, Q, G2, cf = base(); lc = Q["lc"]; T = np.arange(24*32-1, NF-80, 24); I, t, SC, X = rows(nm, P, W, Q, G2, cf, T); L1, _ = pay(P, lc, cf, I, t, 24, 1, cost=0); g = np.isfinite(L1); I, t, SC, X, L1 = I[g], t[g], SC[g], X[g], L1[g]; d = t//24; up, dn = L1 >= .25, L1 <= -.2; Y = {"2023": t < 8760, "2024": t >= 8760} if OLD else {"2025": t < SP-26, "2026": t >= SP}
for k, m in Y.items(): print("%s: новичков %d, суток %d, взлётов %d (%.1f%%), обвалов %d (%.1f%%), суток со взлётом %d" % (k, m.sum(), len(set(d[m])), up[m].sum(), 100*up[m].mean(), dn[m].sum(), 100*dn[m].mean(), len(set(d[m & up]))))
print("\n=== Ш1. Признаки: AUC взлёта (t по суткам) | AUC «взлёт против обвала» ===")
for j, n in enumerate(FN):
    o = []
    for k, m in Y.items(): a, tv, c = auct(SG[j]*X[m, j], up[m], d[m]); z = m & (up | dn); b, t2, _ = auct(SG[j]*X[z, j], up[z], d[z]); q = np.nanmedian(X[m & up, j]), np.nanmedian(X[m & ~up & ~dn, j]), np.nanmedian(X[m & dn, j]); o.append("%s: %.3f (t %.1f) | %.3f (t %.1f) | медианы взлёт/обычные/обвал %.3g/%.3g/%.3g" % (k, a, tv, b, t2, *q))
    print("  ", n, "\n      "+"\n      ".join(o))
print("\n=== Ш2. Вместе ==="); nl = [j for j in range(24) if j not in (11, 12, 13, 14)]; mk = lambda: HG(max_iter=120, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=80, l2_regularization=20, random_state=0); F_M = "step2/out/six/model.pkl"
if not OLD:
    tr = Y["2025"]; z = tr & (up | dn); M = {"up": mk().fit(X[tr][:, nl], up[tr]), "vs": mk().fit(X[z][:, nl], up[z]), "q": None}; r = np.random.default_rng(1); sh = up[tr].copy(); r.shuffle(sh); M["sh"] = mk().fit(X[tr][:, nl], sh); p0 = M["up"].predict_proba(X[tr][:, nl])[:, 1]; M["q"] = {a: float(np.quantile(p0, a)) for a in (.5, .8, .95)}; pickle.dump(M, open(F_M, "wb"))
else: M = pickle.load(open(F_M, "rb"))
pu, pv, ps = (M[k].predict_proba(X[:, nl])[:, 1] for k in ("up", "vs", "sh"))
for k, m in Y.items():
    if k == "2025": continue
    ix = np.where(m)[0]; e, tv = boot(lambda j: auc(pu[ix][j], up[ix][j])-auc(X[ix, 22][j], up[ix][j]), d[ix]); a, ta, _ = auct(pu[m], up[m], d[m]); b, tb, _ = auct(X[m, 22], up[m], d[m]); z = m & (up | dn); c, tc, nz = auct(pv[z], up[z], d[z]); s, tz, _ = auct(ps[m], up[m], d[m]); c2, tc2, _ = auct(pu[z], up[z], d[z])
    print("   %s: взлёт — модель AUC %.3f (t %.1f), один размах %.3f (t %.1f), разность %+.3f (t %.2f) | взлёт против обвала %.3f (t %.2f, сильных ходов %d, взлётов %d), модель взлёта там же %.3f (t %.2f) | перемешанные ответы %.3f" % (k, a, ta, b, tb, e, tv, c, tc, z.sum(), nz, c2, tc2, s))
    for lo, hi in ((0, .5), (.5, .8), (.8, .95), (.95, 1)):
        u = m & (pu >= (M["q"].get(lo, -1) if lo else -1)) & (pu < (M["q"][hi] if hi < 1 else 9)); print("      ступень %g–%g%%: n %d, взлётов %.1f%%, обвалов %.1f%%, медиана %+.2f%%, среднее держателя %+.2f%%, размах %.0f%%" % (100*lo, 100*hi, u.sum(), 100*up[u].mean(), 100*dn[u].mean(), 100*np.median(L1[u]), 100*L1[u].mean(), 100*np.median(X[u, 22])))
print("\n=== Ш3. Деньги, сырые ==="); s0, _ = pay(P, lc, cf, I, t, 24, -1); l0, _ = pay(P, lc, cf, I, t, 24, 1); s25, h25 = pay(P, lc, cf, I, t, 24, -1, .25); s72, _ = pay(P, lc, cf, I, t, 72, -1, .25)
for k, m in Y.items():
    print("  ", k); print(money("шорт всех новичков, 24 ч", s0[m], d[m])); u = m & (pu < M["q"][.8]); print(money("а) шорт без верхних 20% по модели"+(" (обучение!)" if k == "2025" else ""), s0[u], d[u])); u = m & (pu >= M["q"][.95]); print(money("б) лонг верхних 5% по модели"+(" (обучение!)" if k == "2025" else ""), l0[u], d[u])); print(money("в) шорт со стопом 25%, вес к размаху", s25[m], d[m], 1/X[m, 22])); print("      стопов %.0f%%" % (100*h25[m].mean())); u = m & (pu < M["q"][.8]); print(money("а+в) и отбор, и стоп"+(" (обучение!)" if k == "2025" else ""), s25[u], d[u], 1/X[u, 22])); print(money("   рассказ: стоп 25%, 72 ч", s72[m], d[m]))
print("\n  г), д): решения каждые 4 часа"); G6 = roll(G2[:, 0], 6, "mean"); T4 = np.arange(24*32+3, NF-80, 4); I4, t4, _, X4 = rows(nm, P, W, Q, G2, cf, T4); ID = set(zip(I4.tolist(), t4.tolist())); hx = np.full_like(lc, np.nan); hx[:, 47:] = np.nanmax(sw(np.nan_to_num(P["h"], nan=0), 48, 1), -1); gx = np.full_like(lc, np.nan); gx[:, 47:] = np.nanmax(sw(np.nan_to_num(G6, nan=0), 48, 1), -1); last = {}; g_, e_ = [], []; seen = collections.defaultdict(list); [seen[i].append(h) for i, h in zip(I4, t4)]
for i, hs in seen.items():
    hs = np.array(hs); lg = -999
    for h in range(hs.min(), min(hs.max()+24, NF-80), 4):
        j = np.searchsorted(hs, h, "right")-1
        if j < 0 or h-hs[j] > 24 or h-lg < 72: continue
        if G6[i, h] < .5*gx[i, h] and P["c"][i, h] <= .9*hx[i, h]: g_.append((i, h)); lg = h
th = {k: np.nanquantile(X4[(t4 < SP) if not OLD else np.ones(len(t4), bool), 5], 1/3) for k in (0,)}[0]; le = {}
if not OLD: pickle.dump(float(th), open("step2/out/six/th.pkl", "wb"))
else: th = pickle.load(open("step2/out/six/th.pkl", "rb"))
for i, h, x in sorted(zip(I4, t4, X4), key=lambda q: q[1]):
    if x[0] > 0 and P["c"][i, h] >= .97*hx[i, h] and x[5] <= th and h-le.get(i, -99) >= 24: e_.append((i, h)); le[i] = h
for lab, E, hh, sd, st in (("г) шорт на угасании, 72 ч, стоп 25%", g_, 72, -1, .25), ("д) лонг в эпидемии, 24 ч", e_, 24, 1, None)):
    a, b = np.array(E).T; v, _ = pay(P, lc, cf, a, b, hh, sd, st); L_, _ = pay(P, lc, cf, a, b, 24, 1, cost=0); D = b//24
    for k, m in ({"2023": b < 8760, "2024": b >= 8760} if OLD else {"2025": b < SP, "2026": b >= SP}).items(): print(money(f"{lab}, {k}", v[m], D[m])+" | взлётов %.1f%%, обвалов %.1f%%" % (100*np.nanmean(L_[m] >= .25), 100*np.nanmean(L_[m] <= -.2)))
print("\n=== Ш4. Кто делает взлёт ==="); r1 = Q["r1"]; doi = np.log(P["oi"])-lag(np.log(P["oi"]), 1)
E = [(i, h) for i, h, u in zip(I, t, up) if u]; F = [(i, h) for i, h, u, w in zip(I, t, up, dn) if not u and not w]; o = collections.Counter(); ch = []
for i, h in E:
    j = h+2+np.nanargmax(np.nan_to_num(r1[i, h+2:h+26], nan=-9)); ch.append((r1[i, j], doi[i, j], P["prem"][i, j-1]*1e4, P["lsr"][i, h], np.log(P["oi"][i, min(h+25, lc.shape[1]-1)]/P["oi"][i, h])))
ch = np.array(ch); k = np.isfinite(ch[:, 1]); print("   самый сильный час взлёта: ход %+.0f%% (медиана); открытый интерес вырос в %.0f%% случаев (входят новые), упал в %.0f%% (выходят, выкуп шортов); упал сильнее 5%% — %.0f%%" % (100*np.median(ch[k, 0]), 100*(ch[k, 1] > 0).mean(), 100*(ch[k, 1] < 0).mean(), 100*(ch[k, 1] < -.05).mean())); print("   за сутки взлёта ОИ вырос в %.0f%%, медиана %+.0f%%" % (100*np.nanmean(ch[:, 4] > 0), 100*np.nanmedian(ch[:, 4]))); sq = k & (ch[:, 1] < 0); print("   где в сильный час ОИ падал: премия перед часом %.1f б.п., счета лонг/шорт %.2f; где рос: %.1f и %.2f" % (np.nanmedian(ch[sq, 2]), np.nanmedian(ch[sq, 3]), np.nanmedian(ch[k & ~sq, 2]), np.nanmedian(ch[k & ~sq, 3])))
ls = P["lsr"]; ts_ = P["q"]/np.maximum(P["n"], 1); print("   ход по часам от решения (медианы): взлёт | обычные"); 
for a, b in ((-48, -24), (-24, -12), (-12, -6), (-6, 0), (1, 6), (6, 12), (12, 24), (24, 48), (48, 72)):
    f = lambda Z: [100*np.nanmedian([np.expm1(lc[i, h+b]-lc[i, h+a]) for i, h in Z]), 100*np.nanmedian([np.log(P["oi"][i, h+b]/P["oi"][i, h+a]) for i, h in Z]), np.nanmedian([np.nanmean(G2[i, 0, h+a:h+b]) for i, h in Z])*100, np.nanmedian([ls[i, h+b] for i, h in Z]), 1e4*np.nanmedian([np.nanmean(P["prem"][i, h+a:h+b]) for i, h in Z]), 100*np.nanmedian([np.nansum(P["tb"][i, h+a:h+b])/max(np.nansum(P["q"][i, h+a:h+b]), 1) for i, h in Z]), np.nanmedian([np.nanmean(ts_[i, h+a:h+b])/np.nanmean(ts_[i, h-168:h]) for i, h in Z])]; print("      часы %d…%d: цена %+.1f%%, ОИ %+.1f%%, приток %.1f%%/ч, лонг/шорт %.2f, премия %.1f, покупки %.1f%%, размер сделки ×%.2f | %+.1f%%, %+.1f%%, %.1f%%, %.2f, %.1f, %.1f%%, ×%.2f" % (a, b, *f(E), *f(F)))
print("\n=== Ш7. Знак в деньги ==="); F7 = "step2/out/six/th7.pkl"
if not OLD: m = Y["2025"]; TH7 = [float(np.quantile(pu[m], .5)), float(np.quantile(pv[m], .8)), float(np.quantile(pv[m], .2))]; pickle.dump(TH7, open(F7, "wb"))
else: TH7 = pickle.load(open(F7, "rb"))
s50, _ = pay(P, lc, cf, I, t, 24, -1, .5)
for k, m in Y.items():
    for lab, u, v in (("лонг: сильный ход, знак вверх", m & (pu >= TH7[0]) & (pv >= TH7[1]), l0), ("шорт: сильный ход, знак вниз", m & (pu >= TH7[0]) & (pv <= TH7[2]), s50)): print(money(f"{lab}, {k}"+(" (обучение!)" if k == "2025" else ""), v[u], d[u])+" | взлётов %.1f%%, обвалов %.1f%%" % (100*up[u].mean(), 100*dn[u].mean()))
if OLD:
    for lab, u, v in (("лонг, 2023–2024", (pu >= TH7[0]) & (pv >= TH7[1]), l0), ("шорт, 2023–2024", (pu >= TH7[0]) & (pv <= TH7[2]), s50)): print(money(lab, v[u], d[u]))
    a, b = np.array(e_).T; v, _ = pay(P, lc, cf, a, b, 24, 1); print(money("д) лонг в эпидемии, 2023–2024 вместе", v, b//24))
    z = up | dn; print("   знак сильного хода, 2023–2024 вместе: AUC %.3f, t %.2f, n %d" % auct(pv[z], up[z], d[z])); a, ta, _ = auct(pu, up, d); b, tb, _ = auct(X[:, 22], up, d); print("   взлёт, вместе: модель %.3f (t %.1f), размах %.3f (t %.1f)" % (a, ta, b, tb))
