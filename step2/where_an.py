"""Куда: ситуации, кто обязан, всё вместе. PREREG_WHERE.md. Аргумент: номер запуска с паспортами"""
import sys, math, time, collections, warnings, os, pickle, json; warnings.simplefilter("ignore")
from two_lib import *
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.linear_model import Ridge
fetch(int(sys.argv[1]), "scan-*", "wh"); FS = sorted(glob.glob("wh/**/whr_*.npz", recursive=True), key=lambda f: f[-11:-4]); Z = [np.load(f) for f in FS]; FN = [str(x) for x in Z[0]["FN"]]; X = np.concatenate([z["X"] for z in Z]); O = np.concatenate([z["O"] for z in Z]); MO = np.concatenate([np.full(len(z["O"]), i) for i, z in enumerate(Z)]); MN = [f[-11:-4] for f in FS]; X[~np.isfinite(X)] = np.nan; F = {n: X[:, i] for i, n in enumerate(FN)}; d = O[:, 2]; ts_ = O[:, 0]; day = (ts_//86400).astype(int); qh = (ts_//900).astype(int); TR = np.array([MN[m] <= "2025-10" for m in MO]); TE = ~TR; print("месяцы", MN, "| бурь", len(O), "учёба", TR.sum(), "проверка", TE.sum())
# ход после входа через минуту (цена последней сделки в минуту бури стоит на краю: назад — это спред)
R = {h: np.clip(O[:, c]-O[:, 3], -.5, .5) for h, c in ((5, 4), (15, 5), (60, 6), (240, 7))}; RND = {5: O[:, 8], 15: O[:, 9], 60: O[:, 10], 240: O[:, 11]}; OK = np.all([np.isfinite(R[h]) for h in R], 0); COST = .004
mk, bp, oi5, v5 = F["рынок5"]*d, F["покупки5"], F["поз5"], F["оборот5"]; SIT = np.full(len(d), -1); SN = ["рынок тянет всех", "шорты закрываются", "лонги закрываются", "взлёт без покупателей", "обвал без продавцов", "никого нет", "новые покупатели", "новые продавцы"]; ab = np.abs(F["ход5"])
for i, m in enumerate((mk >= ab/3, (d > 0) & (oi5 <= -.005), (d < 0) & (oi5 <= -.005), (d > 0) & (bp <= .5), (d < 0) & (bp >= .5), v5 < math.log(3), d > 0, d < 0)): SIT[(SIT < 0) & m] = i
def tt(x, g):
    """среднее по четвертям часа → t по суткам; x — деньги или ход, g — маска"""
    if g.sum() < 30: return np.nan, 0., 0, 0
    u, iv = np.unique(qh[g], return_inverse=True); m = np.bincount(iv, x[g])/np.bincount(iv); dd = u//96; _, jv = np.unique(dd, return_inverse=True); s = np.bincount(jv, m-m.mean()); return m.mean(), m.mean()/max(math.sqrt((s**2).sum())/len(m), 1e-12), len(u), len(s)
def line(g, lab, s=None):
    """ход в сторону s (по умолчанию вверх) через 5, 15, 60, 240 минут: доля, среднее по четвертям, t"""
    o = []; s = np.ones(len(d)) if s is None else s
    for h in (5, 15, 60, 240):
        x = s*R[h]; a, t, n, k = tt(x, g & OK); w = x[g & OK]; o.append("%d: %.0f%% %+.2f (t %+.1f)" % (h, 100*(w > 0).sum()/max((w != 0).sum(), 1), 100*a, t))
    r = tt(s*np.nan_to_num(RND[60]), g & OK); print("  %-44s n %6d чет.%6d | %s | случайная 60: %+.2f" % (lab, g.sum(), len(np.unique(qh[g])), " | ".join(o), 100*r[0]), flush=True)
print("\n1. СИТУАЦИИ: шанс, что дальше ВВЕРХ, и средний ход в %, по четвертям часа")
for i, n in enumerate(SN):
    for e, l in ((1, "вверх"), (-1, "вниз")):
        for T, q in ((TR, "учёба"), (TE, "проверка")):
            g = T & (SIT == i) & (d == e)
            if g.sum() > 200: line(g, f"{n}, {l}, {q}")
print("\n2. КТО ОБЯЗАН. Ход в обещанную сторону (вверх после хода вверх, зеркало вниз)")
oi60, ob = F["поз60"], F["поз15"]; fr, pr, p5, ls = F["фандинг"], F["премия"], F["премия5"], F["лонги/шорты"]
H = {"Г1 горят и ещё платят": lambda e: (np.minimum(oi5, ob) <= -.01) & (fr*e <= 0), "Г2 пробой недели, позиции падают": lambda e: (np.where(e > 0, F["верх7"], F["низ7"]) < 0) & (ob <= -.005), "Г3 фандинг большой, премия к нулю": lambda e: (fr*e <= -.0005) & (p5*e > 0) & (pr*e < 0), "Г4 толпа против, позиции падают": lambda e: (ls*e < 0) & (ob <= -.005), "Г5 фьючерс отстал от индекса": lambda e: pr*e <= -.003, "Г6 свежие заперты: позиции +5% против хода": lambda e: (oi60-ob >= .05) & (F["ход60до"]*e < -.01), "Г7 выплеск ликвидаций (Gate)": lambda e: np.where(e > 0, F["ликв шортов"], F["ликв лонгов"]) >= .005, "Г8 выкуп по любой цене": lambda e: (oi5 <= -.005) & ((bp-.5)*e >= .1)}
for n, f in H.items():
    for e, l in ((1, "ВВЕРХ"), (-1, "вниз")):
        for T, q in ((TR, "учёба"), (TE, "проверка")):
            g = T & (d == e) & f(e)
            if g.sum() >= 30: line(g, f"{n}, {l}, {q}", np.full(len(d), float(e)))
print("\n2б. Кто обязан, но против хода (откат): те же строки с обратным знаком читаются как «назад»")
print("\n3. ВСЁ ВМЕСТЕ внутри ситуации. Порог с учёбы (месяцы по очереди), проверка один раз")
SG = ("ход1", "ход5", "ход15до", "ход60до", "ход240до", "ход1440до", "рынок5", "рынок60", "биткоин5", "премия", "премия5", "фандинг"); XS = X.copy()
for n in SG: XS[:, FN.index(n)] *= d
for n in ("покупки1", "покупки5", "покупки60до", "растут"): XS[:, FN.index(n)] = (XS[:, FN.index(n)]-.5)*d
a, b = FN.index("верх1440"), FN.index("низ1440"); u = d < 0; XS[u, a], XS[u, b] = X[u, b], X[u, a]; a, b = FN.index("верх7"), FN.index("низ7"); XS[u, a], XS[u, b] = X[u, b], X[u, a]; a, b = FN.index("ликв лонгов"), FN.index("ликв шортов"); XS[u, a], XS[u, b] = X[u, b], X[u, a]
use = [i for i, n in enumerate(FN) if n not in ("ликв лонгов", "ликв шортов", "бурь рядом", "час")]; XS = XS[:, use]; FU = [FN[i] for i in use]; rg = np.random.default_rng(5); KEEP = {}; CNT = 0
def mk_(kind): return HGB(max_depth=4, learning_rate=.05, max_iter=150, min_samples_leaf=300, l2_regularization=50., random_state=1) if kind == "деревья" else None
class Lin:
    def fit(z, A, y): z.m = np.nanmedian(A, 0); z.s = np.nanpercentile(np.abs(A-z.m), 75, axis=0)+1e-9; z.r = Ridge(alpha=len(y)*.05).fit(z.t(A), y); return z
    def t(z, A): return np.nan_to_num(np.clip((A-z.m)/z.s, -4, 4))
    def predict(z, A): return z.r.predict(z.t(A))
def money(g, s, h): x = s*R[h]-COST; return tt(x, g)
RES = []
for i, n in enumerate(SN):
    for e, l in ((1, "вверх"), (-1, "вниз")):
        g0 = OK & (SIT == i) & (d == e); g1, g2 = np.where(g0 & TR)[0], np.where(g0 & TE)[0]
        if len(g1) < 5000 or len(g2) < 2000: continue
        for h in (15, 60):
            for kind in ("гребень", "деревья"):
                y = np.clip(R[h]*d, -.1, .1); mm = np.unique(MO[g1]); oof = np.full(len(d), np.nan)
                for f in np.array_split(rg.permutation(mm), 5): te = g1[np.isin(MO[g1], f)]; tr = g1[~np.isin(MO[g1], f)]; oof[te] = (mk_(kind) or Lin()).fit(XS[tr], y[tr]).predict(XS[te])
                best = None
                for qn in (.5, .2, .1, .05, .02):
                    c = np.nanquantile(np.abs(oof[g1]), 1-qn); g = np.zeros(len(d), bool); g[g1] = np.abs(oof[g1]) >= c; a = money(g, np.sign(np.nan_to_num(oof))*d, h)
                    if a[2] >= 200 and (best is None or a[1] > best[0]): best = (a[1], c, qn, a)
                CNT += 5
                if best is None: continue
                M = (mk_(kind) or Lin()).fit(XS[g1], y[g1]); p = np.full(len(d), 0.); p[g2] = M.predict(XS[g2]); g = np.zeros(len(d), bool); g[g2] = np.abs(p[g2]) >= best[1]; s = np.sign(p)*d; a = money(g, s, h); al = []
                if g.sum() >= 30:
                    w = (s*R[h])[g]; G2 = {k: g2[day[g2] == k] for k in np.unique(day[g2])}; ks = np.array(list(G2)); mo = np.array([MO[G2[k][0]] for k in ks])
                    for _ in range(20):
                        mp = {}
                        for m in np.unique(mo): q_ = ks[mo == m]; mp.update(zip(q_, rg.permutation(q_)))
                        o = np.arange(len(d)); gi = np.where(g)[0]
                        for k in np.unique(day[gi]): a_ = gi[day[gi] == k]; o[a_] = rg.choice(G2[mp[k]], len(a_))
                        xx = s*R[h][o]-COST; al.append(tt(xx, g)[1])
                up = g & (s > 0); dn = g & (s < 0); r0 = tt(s*np.nan_to_num(RND[h])-COST, g)
                print("  %-22s %-5s %3d мин %-8s учёба: громких %.0f%%, деньги %+.2f%% (t %+.1f) | ПРОВЕРКА n %d четвертей %d суток %d верно %.1f%% деньги %+.2f%% (t %+.1f), чужое t до %.1f, случайная %+.2f%%, обратная %+.2f%% | вверх %d: %+.2f (t %+.1f) вниз %d: %+.2f (t %+.1f) | ход против обещанного: связь %.3f" % (n, l, h, kind, 100*best[2], 100*best[3][0], best[0], g.sum(), a[2], a[3], 100*(w > 0).sum()/max((w != 0).sum(), 1) if g.sum() >= 30 else 0, 100*a[0], a[1], max(al) if al else 0, 100*r0[0], -100*a[0]-200*COST, up.sum(), 100*tt(s*R[h]-COST, up)[0], tt(s*R[h]-COST, up)[1], dn.sum(), 100*tt(s*R[h]-COST, dn)[0], tt(s*R[h]-COST, dn)[1], np.corrcoef(p[g2], y[g2])[0, 1]), flush=True)
                RES.append((a[1], n, l, h, kind, best, a, max(al) if al else 99)); KEEP[i, e, h, kind] = (M if kind == "деревья" else dict(m=M.m, s=M.s, w=M.r.coef_, b=M.r.intercept_), best[1], best[3], a)
                if kind == "гребень": w_ = M.r.coef_; print("       главное: "+", ".join("%s %+.2f" % (FU[j], 1e4*w_[j]) for j in np.argsort(-np.abs(w_))[:6]))
print("проверок", CNT); os.makedirs("give", exist_ok=True); pickle.dump(dict(SN=SN, FN=FU, K=KEEP), open("give/where_model.pkl", "wb"))
print("\n4. Верно по обещанию (калибровка) и месяцы у трёх лучших на проверке")
for r in sorted(RES, key=lambda r: -r[0])[:6]: print("  ", r[1], r[2], r[3], r[4], "t %.1f" % r[0], "учёба t %.1f" % r[5][0], "чужое до %.1f" % r[7])
print("конец")
