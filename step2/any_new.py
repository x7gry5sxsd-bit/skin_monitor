from anylib import *
from sklearn.ensemble import HistGradientBoostingClassifier as HG
from sklearn.decomposition import PCA
import gzip as gz
ITER = int(os.environ.get("ITER", 250)); MSL = int(os.environ.get("MSL", 1500)); D = make(); I, T, X, w = D["I"], D["T"], D["X"], D["w"]; SPL = (ts(2026, 1, 1)-T0)//3600; Q4 = (ts(2025, 10, 1)-T0)//3600; HF = (ts(2025, 7, 1)-T0)//3600
if os.environ.get("SMOKE"): SPL, Q4, HF = 8760, 6552, 4344
tr, te = T < SPL-170, T >= SPL; mu, sd = D["SH"][tr].mean(0), D["SH"][tr].std(0)+1e-6; pc = PCA(16, random_state=0).fit(((D["SH"][tr]-mu)/sd)[::3]); X = np.column_stack([X, pc.transform((D["SH"]-mu)/sd).astype(np.float32)]); D["X"] = X; grp = np.concatenate([D["grp"], ["глаз"]*16]); names = D["names"]+[f"форма {j+1}" for j in range(16)]; del D["SH"]
print("обучение", tr.sum(), "проверка 2026", te.sum(), "признаков", X.shape[1], flush=True)
def fit(X_, y, k, seed=0, it=ITER): k = k & np.isfinite(y) & (y != 0); return HG(max_iter=it, learning_rate=.03, max_leaf_nodes=15, min_samples_leaf=MSL, l2_regularization=20, max_features=.5, random_state=seed).fit(X_[k], y[k] > 0)
pp = lambda m, X_: m.predict_proba(X_)[:, 1].astype(np.float32); MD, PR, PT, PH, TH = {}, {}, {}, {}, {}
print("\n=== Л1. Видна ли сторона на 2026 ===")
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    for h in HZ:
        MD[A, h] = fit(X, L_[h], tr); PR[A, h] = pp(MD[A, h], X); q3 = fit(X, L_[h], T < Q4-170); PT[A, h] = pp(q3, X); h1 = fit(X, L_[h], T < HF-170); PH[A, h] = pp(h1, X)
        v = (T >= Q4) & (T < SPL-170); u = abs(PT[A, h][v]-.5); TH[A, h] = [float(np.quantile(u, z)) for z in (0, .8, .95, .99)]; a = acc(PR[A, h], L_[h], T, h, te); con = L_[h][te]; print(" %s %3d ч: %s; если всегда «вниз» — %.1f%%; ход обычно %.2f%%" % (A, h, sho(a), 100*np.nanmean(con[np.isfinite(con)] < 0), 100*np.nanmean(np.abs(con))), flush=True)
pickle.dump(dict(MD=MD, TH=TH, mu=mu, sd=sd, pc=pc, names=names), gz.open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/model.pkl.gz", "wb"))
def conf(A, h, L_, k, P_=None):
    P_ = PR if P_ is None else P_; u = abs(P_[A, h]-.5); o = []
    for nm_, z in (("все", 0), ("верхние 20%", 1), ("верхние 5%", 2), ("верхний 1%", 3)): kk = k & (u >= TH[A, h][z]); o.append((nm_, kk)); print("    %s %3d ч, %s: %s | %s" % (A, h, nm_, sho(acc(P_[A, h], L_[h], T, h, kk)), money(P_[A, h], D, h, kk)))
    top = np.zeros(len(T), bool)
    for t in np.unique(T[k]): j = np.where(k & (T == t))[0]; top[j[np.argsort(-u[j])[:3]]] = 1
    print("    %s %3d ч, три лучших графика момента: %s | %s" % (A, h, sho(acc(P_[A, h], L_[h], T, h, top)), money(P_[A, h], D, h, top)))
    hit = ((P_[A, h] > .5) == (L_[h] > 0)).astype(float); g = T//BLK[h]; d = []
    for b_ in np.unique(g[o[2][1]]):
        x, y = hit[o[2][1] & (g == b_) & np.isfinite(L_[h])], hit[k & (g == b_) & np.isfinite(L_[h])]
        if len(x) and len(y): d.append(x.mean()-y.mean())
    print("    разница 5%% и всех внутри суток %+.1f п.п., t %.1f" % (100*np.mean(d), tt(d)), flush=True)
print("\n=== Л3. Уверенность, 2026 ===")
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    for h in HZ: conf(A, h, L_, te)
print("\n сколько монет из ста: обещано ≥ 55% → доля графиков и сколько сбылось")
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    for h in HZ:
        for z in (.55, .58, .60): k = te & (np.maximum(PR[A, h], 1-PR[A, h]) >= z); print("    %s %3d ч, обещано ≥ %.0f%%: %.1f из 100, %s" % (A, h, 100*z, 100*k.sum()/te.sum(), sho(acc(PR[A, h], L_[h], T, h, k))))
print("\n=== Л2. Свой срок ===")
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    hs = (T >= HF) & (T < SPL-170); C_ = []; R_ = []
    for i in range(len(D["nm"])):
        a, b_ = hs & (I == i), te & (I == i)
        if a.sum() < 80 or b_.sum() < 80: continue
        f = lambda P_, k: np.array([np.mean(((P_[A, h] > .5) == (L_[h] > 0))[k & np.isfinite(L_[h])]) for h in HZ]); C_.append(f(PH, a)); R_.append(f(PR, b_))
    C_, R_ = np.array(C_), np.array(R_)
    if len(C_) > 9:
        j = (C_-C_.mean(0)).argmax(1); x = (R_-R_.mean(0))[np.arange(len(j)), j]; print("  %s: монет %d; свой лучший срок 2025 → на 2026 лучше среднего на %+.2f п.п., t %.1f" % (A, len(j), 100*x.mean(), tt(x)))
        for q_, h in enumerate(HZ): r = np.corrcoef(rankdata(C_[:, q_]), rankdata(R_[:, q_]))[0, 1]; print("     характер монеты, %d ч: связь доли верных 2025 → 2026 %+.3f (t %.1f)" % (h, r, r*math.sqrt(len(C_)-2)/math.sqrt(1-r*r)))
    U = np.stack([(abs(PR[A, h]-.5)-abs(PT[A, h][(T >= Q4) & (T < SPL-170)]-.5).mean())/abs(PT[A, h][(T >= Q4) & (T < SPL-170)]-.5).std() for h in HZ]); b_ = U.argmax(0); hit = np.stack([np.where(np.isfinite(L_[h]), (PR[A, h] > .5) == (L_[h] > 0), np.nan) for h in HZ]).astype(float); o = hit[b_, np.arange(len(T))]
    print("  %s: срок выбирает уверенность — верно %.1f%%; по срокам %s; выбрано по срокам %s" % (A, 100*np.nanmean(o[te]), [round(100*np.nanmean(hit[q_, te]), 1) for q_ in range(5)], np.bincount(b_[te], minlength=5).tolist()), flush=True)
print("\n=== Л4. Опытный глаз: что добавляет каждая группа (24 ч) ===")
R = json.load(gzip.open("step2/out/news_get/news.json.gz", "rt")); src = open("step2/st_news.py").read(); GOOD, BAD = re.search(r'GOOD = r"(.*)"', src).group(1), re.search(r'BAD = r"(.*)"', src).group(1); ix = {c: i for i, c in enumerate(D["nm"])}; Nn = D["Q"]["lc"].shape[1]; NW = np.zeros((2, len(ix), Nn+1), np.float32)
for ch, Zz in R.items():
    if ch in ("whale_alert_io", "NewListingsFeed", "WatcherGuru"): continue
    for t, x in Zz:
        x = html.unescape(x); cc = {a for a in re.findall(r"[\$#\(]([A-Z0-9]{2,10})\b", x)} & set(ix); q_ = (t-T0)//3600
        if not cc or len(cc) > 3 or not 0 <= q_ < Nn: continue
        s_ = bool(re.search(GOOD, x, re.I))-bool(re.search(BAD, x, re.I))
        for k in cc: NW[0, ix[k], q_+1] += 1; NW[1, ix[k], q_+1] += s_
NC = np.cumsum(NW, 2); nf = lambda j, k: NC[j, I, T+1]-NC[j, I, np.maximum(T+1-k, 0)]; NX = np.column_stack([np.log1p(nf(0, 24)), np.log1p(nf(0, 168)), nf(1, 24), nf(1, 168)]).astype(np.float32); print("  графиков с новостью за сутки %.1f%%" % (100*np.mean(nf(0, 24) > 0)))
def cmp(nmz, P1, P0, y, h=24):
    v = te & np.isfinite(y); a, b_ = [((p > .5) == (y > 0)).astype(float) for p in (P1, P0)]; g = T//24; d = [a[v & (g == z)].mean()-b_[v & (g == z)].mean() for z in np.unique(g[v])]; print("   %s: разница верных %+.2f п.п., t %.1f (полная %.2f%%, без неё %.2f%%)" % (nmz, 100*np.mean(d), tt(d), 100*a[v].mean(), 100*b_[v].mean()), flush=True)
for A, L_ in (("против рынка", D["Z"]), ("вверх/вниз", D["Y"])):
    print(" ", A)
    for gr in ("математика", "психология", "глаз"): m = fit(X[:, grp != gr], L_[24], tr); cmp(gr, PR[A, 24], pp(m, X[:, grp != gr]), L_[24]); m = fit(X[:, grp == gr], L_[24], tr); print("       одна группа «%s»: %s" % (gr, sho(acc(pp(m, X[:, grp == gr]), L_[24], T, 24, te))))
    XN = np.column_stack([X, NX]); m = fit(XN, L_[24], tr); cmp("новости", pp(m, XN), PR[A, 24], L_[24]); k = nf(0, 24) > 0; print("       только графики с новостью: %s; без новости: %s" % (sho(acc(PR[A, 24], L_[24], T, 24, te & k)), sho(acc(PR[A, 24], L_[24], T, 24, te & ~k))))
ALL = [(A, h, L_[h]) for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])) for h in (24, 72)]; print("\n  по одному признаку, 24 ч против рынка: ранговая связь по суткам 2025 | 2026"); y = D["Z"][24]; rs = []
for j, n_ in enumerate(names):
    a, b_ = [ic(X[k, j], y[k], T[k]//24) for k in (tr, te)]; rs.append((tt(a), tt(b_), n_, a.mean() if len(a) else 0, b_.mean() if len(b_) else 0))
for a, b_, n_, x, z in sorted(rs, key=lambda r: -abs(r[0]))[:22]: print("    %-24s %+.3f (t %.1f) | %+.3f (t %.1f)" % (n_, x, a, z, b_))
print("\n=== Л5. Остальные 43 ==="); br = brain(D); Z24 = D["Z"][24]
for nmz, sg in (("новички и платящие", -1), ("старожилы", 1)):
    k = (br == sg) & np.isfinite(Z24); print("  %s: верно %s" % (nmz, sho(acc(np.where(br > 0, .9, .1), Z24, T, 24, k)))); mi = {(I[j], T[j]): float((Z24[j] > 0) == (sg > 0)) for j in np.where(k)[0]}; bar = np.mean(list(mi.values()))
    for lg in (24, 48, 72, 120, 168): z = [(mi[a]-bar)*(mi[a[0], a[1]+lg]-bar) for a in mi if (a[0], a[1]+lg) in mi]; g_ = [a[1]//24 for a in mi if (a[0], a[1]+lg) in mi]; print("     промах повторится через %d ч: связь %+.3f, t %.1f, пар %d" % (lg, np.mean(z)/(bar*(1-bar)) if z else 0, ct(z, g_) if len(z) > 9 else 0, len(z)))
for A, L_ in (("против рынка", D["Z"]), ("вверх/вниз", D["Y"])):
    from sklearn.neighbors import NearestNeighbors
    y = L_[24]; k = np.where(te & np.isfinite(y))[0]; rg = np.random.default_rng(1); k = rg.permutation(k)[:40000]; Zx = np.nan_to_num(X[k]); Zx = np.column_stack([rankdata(Zx[:, j])/len(k) for j in range(Zx.shape[1])]); d_, n_ = NearestNeighbors(n_neighbors=40, n_jobs=-1).fit(Zx).kneighbors(Zx[:8000]); same = []; ex = []; gg = []
    for a in range(8000):
        for z in n_[a][1:]:
            if I[k[z]] != I[k[a]] and abs(T[k[z]]-T[k[a]]) >= 72: p1, p2 = PR[A, 24][k[a]], PR[A, 24][k[z]]; same.append((y[k[a]] > 0) == (y[k[z]] > 0)); ex.append(p1*p2+(1-p1)*(1-p2)); gg.append(T[k[a]]//24); break
    r = np.array(same, float)-np.array(ex); print("  близнецы, %s: совпали %.1f%%, обещано моделью %.1f%%, разница %+.1f п.п. (t %.1f), пар %d" % (A, 100*np.mean(same), 100*np.mean(ex), 100*r.mean(), ct(r, gg), len(r)), flush=True)
from sklearn.metrics import roc_auc_score as auc
Z7 = D["Z"][24]; hit = ((PH["против рынка", 24] > .5) == (Z7 > 0)).astype(float); hit[~np.isfinite(Z7)] = np.nan; hs = (T >= HF) & (T < SPL-170); m = fit(np.column_stack([X, PH["против рынка", 24]]), np.where(np.isfinite(hit), hit-.5, np.nan), hs); h26 = ((PR["против рынка", 24] > .5) == (Z7 > 0)); v = te & np.isfinite(Z7); print("  узнаётся ли промах заранее: AUC %.3f; одна уверенность даёт %.3f" % (auc(h26[v], pp(m, np.column_stack([X, PR["против рынка", 24]]))[v]), auc(h26[v], abs(PR["против рынка", 24][v]-.5))))
print("\n=== Л6. Адвокат дьявола ===")
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    y = L_[24]; o = []; days = np.unique(T[tr]//24); g = T//24
    for s_ in range(int(os.environ.get("SHUF", 20))):
        rg = np.random.default_rng(s_)
        if A == "вверх/вниз": mp = dict(zip(days, rg.permutation(days))); sg = {d: np.sign(np.nanmedian(y[tr & (g == d)])) or 1 for d in days}; yy = np.where(tr, np.array([sg.get(mp.get(d, d), 1)*sg.get(d, 1) for d in g])*y, np.nan)
        else:
            yy = y.copy()
            for d in days: j = np.where(tr & (g == d))[0]; yy[j] = y[j][rg.permutation(len(j))]
        o.append(acc(pp(fit(X[::2], yy[::2], tr[::2], s_, 120), X[te]), y[te], T[te], 24)[0])
    print("  %s: на перемешанных ответах %.1f…%.1f%%, среднее %.1f%%; настоящая %.1f%%" % (A, 100*min(o), 100*max(o), 100*np.mean(o), 100*acc(PR[A, 24], y, T, 24, te)[0]), flush=True)
for h in HZ: v = np.abs(np.expm1(D["Y"][h][te])); v = v[np.isfinite(v)]; print("  порог правоты для денег, %3d ч: ход в среднем %.2f%% → нужно ≥ %.1f%% верных при издержке 0,4%%" % (h, 100*v.mean(), 100*(.5+.004/v.mean()/2)))
print("\n=== Л7. Большой экзамен: 3000 случайных графиков 2026 ==="); kk = np.where(te & np.isfinite(D["Z"][24]))[0]; kk = np.random.default_rng(31122026).permutation(kk)[:3000]; z = np.zeros(len(T), bool); z[kk] = 1; coin = np.random.default_rng(1).random(len(T))
mom = np.where(X[:, names.index("ход 24ч")] > 0, .9, .1)
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    P_ = PR[A, 24]
    for nmz, p, k in (("система, отвечает на всё", P_, z), ("система, только ≥ 55%", P_, z & (np.maximum(P_, 1-P_) >= .55)), ("мозг", np.where(br > 0, .9, .1), z & (br != 0)), ("простое правило: ход продолжится", mom, z), ("простое правило: ход вернётся", 1-mom, z), ("монетка", coin, z)): print("   %s | %s: ответил на %.0f%%, %s | %s" % (A, nmz, 100*k.sum()/3000, sho(acc(p, L_[24], T, 24, k)), money(p, D, 24, k)))
