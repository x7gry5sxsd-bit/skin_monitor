"""Куда, второй прогон. PREREG_WHERE.md, раздел 5"""
import sys, math, time, collections, warnings, os, pickle, json; warnings.simplefilter("ignore")
from two_lib import *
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
SG = ("ход1", "ход5", "ход15до", "ход60до", "ход240до", "ход1440до", "рынок5", "рынок60", "биткоин5", "премия", "премия5", "фандинг"); XS = X.copy()
for n in SG: XS[:, FN.index(n)] *= d
for n in ("покупки1", "покупки5", "покупки60до", "растут"): XS[:, FN.index(n)] = (XS[:, FN.index(n)]-.5)*d
a, b = FN.index("верх1440"), FN.index("низ1440"); u = d < 0; XS[u, a], XS[u, b] = X[u, b], X[u, a]; a, b = FN.index("верх7"), FN.index("низ7"); XS[u, a], XS[u, b] = X[u, b], X[u, a]; a, b = FN.index("ликв лонгов"), FN.index("ликв шортов"); XS[u, a], XS[u, b] = X[u, b], X[u, a]
use = [i for i, n in enumerate(FN) if n not in ("ликв лонгов", "ликв шортов", "бурь рядом", "час")]; XS = XS[:, use]; FU = [FN[i] for i in use]; rg = np.random.default_rng(5); KEEP = {}; CNT = 0
class Lin:
    def fit(z, A, y): z.m = np.nanmedian(A, 0); z.s = np.nanpercentile(np.abs(A-z.m), 75, axis=0)+1e-9; z.r = Ridge(alpha=len(y)*.05).fit(z.t(A), y); return z
    def t(z, A): return np.nan_to_num(np.clip((A-z.m)/z.s, -4, 4))
    def predict(z, A): return z.r.predict(z.t(A))
FR = np.nan_to_num(F['фандинг']); NET = lambda s, h, c=COST: s*R[h]-c-s*FR*h/480
def money(g, s, h, c=COST): return tt(NET(s, h, c), g)

NMS = []; 
for z in Z: nn = [str(x) for x in z["NM"]]; NMS += [nn[int(a)] for a in z["O"][:, 1]]
NMS = np.array(NMS); MA = np.array([MN[m] for m in MO]); HF = np.array([m[:4]+("-1" if m[5:] <= "06" else "-2") for m in MN])[MO]
def br(w):
    """скобка ±w за 4 часа: +1 сначала вверх, −1 вниз, 0 по рынку"""
    c = {.03: 14, .05: 16}[w]; return O[:, c]
def brm(s, w): b = br(w); return np.where(b != 0, s*b*w, np.clip(O[:, 7], -w, w)*s)-COST-s*FR*.25
def rep(g, s, lab):
    a, b, c, e = money(g, s, 60), money(g, s, 240), tt(brm(s, .03), g), tt(brm(s, .05), g); w = (s*R[60])[g]; w2 = (s*R[240])[g]; print("  %-46s n %d четв. %d суток %d | 60 мин: верно %.0f%% %+.2f%% (t %+.1f) | 240: %.0f%% %+.2f%% (t %+.1f) | ±3%%: удачных %.0f%% %+.2f%% (t %+.1f) | ±5%%: удачных %.0f%% %+.2f%% (t %+.1f) | случайная 60/240: %+.2f / %+.2f" % (lab, g.sum(), a[2], a[3], 100*(w > 0).mean(), 100*a[0], a[1], 100*(w2 > 0).mean(), 100*b[0], b[1], 100*(brm(s, .03)[g] > 0).mean(), 100*c[0], c[1], 100*(brm(s, .05)[g] > 0).mean(), 100*e[0], e[1], 100*tt(s*np.nan_to_num(RND[60])-COST, g)[0], 100*tt(s*np.nan_to_num(RND[240])-COST, g)[0]), flush=True)
print("\nА. СРОК 240 МИНУТ, гребень, одиночные ситуации, деньги после 0,4% и фандинга")
for i, n in enumerate(SN):
    if i == 0: continue
    e = 1 if n in ("шорты закрываются", "взлёт без покупателей", "новые покупатели") else -1 if n != "никого нет" else 0
    for e in ((e,) if e else (1, -1)):
        g0 = OK & (SIT == i) & (d == e); g1, g2 = np.where(g0 & TR)[0], np.where(g0 & TE)[0]
        for h in (60, 240):
            y = np.clip(R[h]*d, -.15, .15); mm = np.unique(MO[g1]); oof = np.full(len(d), np.nan)
            for f in np.array_split(np.random.default_rng(5).permutation(mm), 5): te = g1[np.isin(MO[g1], f)]; tr = g1[~np.isin(MO[g1], f)]; oof[te] = Lin().fit(XS[tr], y[tr]).predict(XS[te])
            best = None
            for qn in (.5, .2, .1, .05, .02):
                c = np.nanquantile(np.abs(oof[g1]), 1-qn); g = np.zeros(len(d), bool); g[g1] = np.abs(oof[g1]) >= c; a = money(g, np.sign(np.nan_to_num(oof))*d, h); CNT += 1
                if a[2] >= 200 and (best is None or a[1] > best[0]): best = (a[1], c, qn, a)
            M = Lin().fit(XS[g1], y[g1]); p = np.zeros(len(d)); p[g2] = M.predict(XS[g2]); g = np.zeros(len(d), bool); g[g2] = np.abs(p[g2]) >= best[1]; s = np.sign(p)*d; a = money(g, s, h); al = []; G2 = {k: g2[day[g2] == k] for k in np.unique(day[g2])}; ks = np.array(list(G2)); mo = np.array([MO[G2[k][0]] for k in ks]); gi = np.where(g)[0]
            for _ in range(20):
                mp = {}; [mp.update(zip(ks[mo == m], rg.permutation(ks[mo == m]))) for m in np.unique(mo)]; o = np.arange(len(d))
                for k in np.unique(day[gi]): a_ = gi[day[gi] == k]; o[a_] = rg.choice(G2[mp[k]], len(a_))
                al.append(tt(s*R[h][o]-COST-s*FR*h/480, g)[1])
            ok = best[3][0] > 0 and a[1] >= 2.5 and a[1] > max(al) and a[0] > 0; print("%s%-22s %-5s %3d мин | учёба: громких %.0f%%, %+.2f%% (t %+.1f) | ПРОВЕРКА n %d четв. %d суток %d верно %.0f%% %+.2f%% (t %+.1f), чужое до %.1f | вверх %d вниз %d" % ("* " if ok else "  ", n, "вверх" if e > 0 else "вниз", h, 100*best[2], 100*best[3][0], best[0], g.sum(), a[2], a[3], 100*((s*R[h])[g] > 0).mean(), 100*a[0], a[1], max(al), (g & (s > 0)).sum(), (g & (s < 0)).sum()), flush=True); W = M.r.coef_; print("       "+", ".join("%s %+.2f" % (FU[j], 1e4*W[j]) for j in np.argsort(-np.abs(W))[:8]))
            rep(g & (s < 0), s, "  из них вниз"); rep(g & (s > 0), s, "  из них вверх") if (g & (s > 0)).sum() > 50 else None; print("       полугодия (деньги, n):", {str(q): (round(100*NET(s, h)[g & (HF == q)].mean(), 2), int((g & (HF == q)).sum())) for q in np.unique(HF[g])}); KEEP[i, e, h] = dict(m=M.m, s=M.s, w=M.r.coef_, b=float(M.r.intercept_), c=float(best[1]), учёба=best[3], проверка=a, ok=ok)
            q5 = np.quantile(np.abs(p[gi]), np.linspace(0, 1, 6)) if len(gi) > 200 else []; print("       чем громче, тем:", ["%.1f%% → верно %.0f%%, ход %+.2f%%" % (100*(u+v)/2, 100*((s*R[h])[gi][(np.abs(p[gi]) >= u) & (np.abs(p[gi]) <= v)] > 0).mean(), 100*(s*R[h])[gi][(np.abs(p[gi]) >= u) & (np.abs(p[gi]) <= v)].mean()) for u, v in zip(q5[:-1], q5[1:])])
print("\nБ. ФЬЮЧЕРС ДОРОЖЕ ИНДЕКСА, А ЦЕНА ПАДАЕТ → вниз"); dn = -np.ones(len(d)); G5 = OK & (d < 0) & (F["премия"] >= .003)
rep(G5 & TR, dn, "учёба"); rep(G5 & TE, dn, "проверка"); [rep(G5 & (HF == q), dn, str(q)) for q in np.unique(HF) if (G5 & (HF == q)).sum() > 60]; [rep(G5 & (F["премия"] >= c), dn, f"премия от {100*c:.1f}%, все годы") for c in (.005, .01)]
UPM = OK & (d > 0) & (F["премия"] <= -.003); print("зеркало: дешевле индекса, а цена вверх → вниз"); rep(UPM & TR, dn, "учёба"); rep(UPM & TE, dn, "проверка")
print("\nВ. ВВЕРХ после общего падения, 20 крупных монет, издержки 0,15%"); BIG20 = np.isin(NMS, [x+"USDT" for x in "BTC ETH SOL XRP DOGE BNB ADA LINK AVAX LTC SUI DOT UNI AAVE NEAR APT ARB OP FIL TRX".split()]); one = np.ones(len(d))
for c in (.005, .01, .015, .02, .03):
    for T, q in ((TR, "учёба"), (TE, "проверка")):
        g = OK & T & BIG20 & (SIT == 0) & (d < 0) & (F["рынок5"] <= -c)
        if g.sum() >= 30: print("  рынок −%.1f%% и глубже, %-8s n %d четв. %d суток %d | " % (100*c, q, g.sum(), len(np.unique(qh[g])), len(np.unique(day[g])))+" | ".join("%d мин: вверх %.0f%%, %+.2f%% (t %+.1f)" % (h, 100*(R[h][g] > 0).mean(), 100*money(g, one, h, .0015)[0], money(g, one, h, .0015)[1]) for h in (5, 15, 60, 240)))
print("  все монеты, рынок −1,5% и глубже:"); [print("   ", q, " | ".join("%d: вверх %.0f%% %+.2f%% (t %+.1f)" % (h, 100*(R[h][g] > 0).mean(), 100*tt(R[h], g)[0], tt(R[h], g)[1]) for h in (5, 15, 60, 240)), "n", g.sum(), "суток", len(np.unique(day[g]))) for T, q in ((TR, "учёба"), (TE, "проверка")) for g in [OK & T & (SIT == 0) & (d < 0) & (F["рынок5"] <= -.015)]]
print("\nГ. ЛИКВИДАЦИИ GATE: ход в сторону ликвидации, вход через минуту, без издержек")
for e, n in ((1, "шорты горят → ВВЕРХ"), (-1, "лонги горят → вниз")):
    q = np.nan_to_num(np.where(e > 0, F["ликв шортов"], F["ликв лонгов"]), nan=-1)
    for c in (.001, .003, .005, .01):
        for T, lab in ((MA <= "2026-09", "июль–сентябрь"), (MA >= "2026-10", "октябрь–ноябрь")):
            g = OK & (d == e) & (q >= c) & T & (MA >= "2026-07"); s = np.full(len(d), float(e)); print("  %-20s от %.1f%% %-15s n %d | " % (n, 100*c, lab, g.sum())+" | ".join("%d: %.0f%% %+.2f%% (t %+.1f)" % (h, 100*((s*R[h])[g] > 0).mean(), 100*tt(s*R[h], g)[0], tt(s*R[h], g)[1]) for h in (5, 15, 60)) if g.sum() >= 30 else "мало")
os.makedirs("give", exist_ok=True); import base64; print("@@"+json.dumps({f"{i}|{e}|{h}": {k: (np.asarray(v, float).round(7).tolist() if k in "msw" else v if k in ("b", "c") else bool(v) if k == "ok" else [float(x) for x in v]) for k, v in z.items()} for (i, e, h), z in KEEP.items()}, ensure_ascii=False)); print("@F"+json.dumps(FU, ensure_ascii=False)); print("проверок", CNT, "конец")
