"""Динамика: какое изменение выдаёт разворот, отдельно вершина и дно; порядок; чужое будущее. PREREG_MOMENT.md, раздел 2"""
import sys; from two_lib import *
fetch(int(sys.argv[1]), "scan-*", "mo"); FS = sorted(glob.glob("mo/**/mom_*.npz", recursive=True)); MO = [f[-11:-4] for f in FS]; Z = [np.load(f) for f in FS]; FN = [str(x) for x in Z[-1]["FN"]] if all(len(z["FN"]) <= len(Z[-1]["FN"]) for z in Z) else sorted({str(x) for z in Z for x in z["FN"]}); X = np.concatenate([np.stack([z["X"][:, list(z["FN"]).index(n)] if n in z["FN"] else np.full(len(z["X"]), np.nan) for n in FN], 1) for z in Z]); O = np.concatenate([z["O"] for z in Z]); MI = np.concatenate([np.full(len(z["O"]), i) for i, z in enumerate(Z)]); day = (O[:, 0]//86400).astype(int); wk = day//7; print("месяцев", MO, "событий", len(O)); BASE = 0
HW = .5*O[:, 3]; W1 = np.where(O[:, 6] > 0, O[:, 28], np.where(O[:, 6] < 0, HW-O[:, 29], .25*O[:, 3])); Q0 = 1-W1/HW                 # шанс монетки: расстояние до крайней точки к половине волны
GOOD = (O[:, 7] > 1) & (Q0 > .02) & (Q0 < .98) & np.isfinite(Q0)
REC = np.array([m >= "2026-07" for m in MO])[MI]
def stat(x, y, d, q=None):
    """AUC и t по суткам: связь места признака с исходом"""
    r = (rankdata(x)-.5)/len(x)-.5; v = y-(y.mean() if q is None else q+(y-q).mean()); s = r*v; auc = .5+s.sum()/(len(y)*y.mean()*(1-y.mean())) if 0 < y.mean() < 1 else .5; u, iv = np.unique(d, return_inverse=True); q = np.bincount(iv, s); return auc, q.sum()/max(math.sqrt((q**2).sum()), 1e-12)
def alien(y, d, w, rg):
    """чужое будущее: сутки внутри недели меняются исходами целиком"""
    o = y.copy(); I = {a: np.where(d == a)[0] for a in np.unique(d)}
    for q in np.unique(w):
        D = np.unique(d[w == q]); P = rg.permutation(D)
        for a, b in zip(D, P): i, j = I[a], I[b]; o[i] = y[j][(np.arange(len(i))*len(j)//len(i))] if a != b or len(D) == 1 else y[rg.permutation(i)]
    return o
RES = {}; cnt = 0; rg = np.random.default_rng(1)
for kd, kn in ((0, "ОТКАТ: настоящий против ложного"), (1, "ЕЩЁ ИДЁТ: четверть назад против четверти дальше")):
    for d in (1, -1):
        g0 = (O[:, 4] == kd) & (O[:, 2] == d) & (O[:, 6] != 0) & GOOD; qq = Q0[g0]; print("\n== %s, %s: событий %d, назад %.1f%%, монетка по расстояниям %.1f%%, сверх неё t по суткам %+.1f ==" % (kn, "ВЕРШИНА" if d > 0 else "ДНО", g0.sum(), 100*(O[g0, 6] > 0).mean(), 100*Q0[g0].mean(), (lambda v: v.sum()/math.sqrt((v**2).sum()))(np.bincount(np.unique(day[g0], return_inverse=True)[1], (O[g0, 6] > 0)-Q0[g0])))); print("   по месяцам назад:", " ".join("%s:%.0f%%(%d)" % (MO[i][2:], 100*(O[g0 & (MI == i), 6] > 0).mean(), (g0 & (MI == i)).sum()) for i in range(len(MO)) if (g0 & (MI == i)).any())); L = []; AL = [[] for _ in range(20)]
        Yy = (O[g0, 6] > 0).astype(float); AY = [alien(np.arange(len(Yy)), day[g0], wk[g0], rg) for _ in range(20)]
        for a, n in enumerate(FN):
            x = X[g0, a]; f = np.isfinite(x)
            if f.sum() < 1500 or np.unique(x[f]).size < 5: continue
            cnt += 1; auc, t = stat(x[f], Yy[f], day[g0][f], qq[f]); mm = []
            for i in range(len(MO)):
                q = f & (MI[g0] == i)
                if q.sum() > 200 and 20 < Yy[q].sum() < q.sum()-20: mm.append(stat(x[q], Yy[q], day[g0][q], qq[q])[0]-.5)
            L.append((n, auc, t, mm, int(f.sum()), np.nanmean([np.mean(np.sign(m) == np.sign(auc-.5)) for m in mm]))); [AL[k].append(stat(x[f], Yy[AY[k]][f], day[g0][f], qq[AY[k]][f])) for k in range(20)]; RES[kd, d, n] = (auc, t, L[-1][5])
        nt = [max(abs(q[1]) for q in A) for A in AL]; na = [max(abs(q[0]-.5) for q in A) for A in AL]; print("   чужое будущее: лучшее |t| обычно %.1f, в худшем из 20 %.1f; лучшее AUC ±%.3f" % (np.median(nt), max(nt), max(na)))
        for n, auc, t, mm, k, sh in sorted(L, key=lambda q: -abs(q[2]))[:18]: print("  %s %-46s AUC %.3f t %+.1f | верный знак в %d из %d мес. | n %d" % ("*" if abs(t) > max(nt) else " ", n, auc, t, round(sh*len(mm)), len(mm), k))
print("\nпроверок", cnt); print("\nВЕРШИНА ПРОТИВ ДНА, откат: AUC вершина / дно (знаки повёрнуты по ходу волны)")
for n in FN:
    a, b = RES.get((0, 1, n)), RES.get((0, -1, n))
    if a and b and max(abs(a[1]), abs(b[1])) > 4: print("  %-46s %.3f (t %+.1f) / %.3f (t %+.1f)%s" % (n, a[0], a[1], b[0], b[1], "  <-- РАЗНОЕ" if (a[0]-.5)*(b[0]-.5) < 0 and min(abs(a[1]), abs(b[1])) > 3 else ""))
# порядок
CH = ("оборот", "покупки по ходу", "скорость цены", "рынок по ходу", "позиции", "толпа", "крупные", "ликвидации по ходу", "ликвидации против", "стакан: перевес стены"); TI, off = [], 0
for z in Z: TI.append(z["TI"]+off); off += len(z["O"])
TI = np.concatenate(TI).astype(int); TR = np.concatenate([z["TR"] for z in Z]); bins = np.arange(-59, 32, 5)
for d in (1, -1):
    print("\nПОРЯДОК, %s: t разницы «настоящий минус ложный» по минутам от крайней точки (конец пятиминутки)" % ("ВЕРШИНА" if d > 0 else "ДНО")); print("  %-24s" % "", " ".join("%+5d" % (b+4) for b in bins)); FR = []
    g = (O[TI, 2] == d) & (O[TI, 6] != 0) & GOOD[TI]; qt = Q0[TI[g]]; y = (O[TI[g], 6] > 0).astype(float); dd = day[TI[g]]
    for c, n in enumerate(CH):
        T = []
        for b in range(len(bins)): x = TR[g, c, b]; f = np.isfinite(x); T.append(stat(x[f], y[f], dd[f], qt[f])[1] if f.sum() > 1500 else np.nan)
        T = np.array(T); print("  %-24s" % n, " ".join("%+5.1f" % v if np.isfinite(v) else "    —" for v in T)); k = next((b for b in range(len(bins)) if np.isfinite(T[b]) and abs(T[b]) >= 4 and all(np.sign(T[q]) == np.sign(T[b]) and abs(T[q]) >= 3 for q in range(b, min(b+2, len(bins))) if np.isfinite(T[q]))), None); FR.append((bins[k]+4 if k is not None else 999, n, T[k] if k is not None else 0))
    print("  первым расходится:", "; ".join("%s %s" % (n, "на %+d мин (t %+.1f)" % (m, t) if m < 999 else "не расходится") for m, n, t in sorted(FR))); print("  как идёт сама (среднее всех вершин/доньев):")
    for c, n in enumerate(CH): print("  %-24s" % n, " ".join("%+5.2f" % v for v in np.nanmean(TR[g, c], 0)*(100 if c in (2, 3, 4, 5, 6) else 1)))
# после входа
PN = ("покупки 5 мин", "оборот 5 мин", "рынок 5 мин", "покупки 10 мин", "оборот 10 мин", "рынок 10 мин", "позиции 5 мин", "толпа 5 мин", "позиции 10 мин", "толпа 10 мин"); print("\nПОСЛЕ ВХОДА против волны (откат): что в первые минуты говорит об ОСТАТКЕ хода до 4 часов и о катастрофе (против на целую волну и больше)")
for d in (1, -1):
    g = (O[:, 4] == 0) & (O[:, 2] == d) & GOOD & (O[:, 7] > 10)
    for m5, r0, rest in ((5, O[:, 8], O[:, 13]-O[:, 8]), (10, O[:, 9], O[:, 13]-O[:, 9])):
        cat = ((O[:, 14]-r0) >= O[:, 3]).astype(float)
        for nm, x in [("ход цены по волне", r0/O[:, 3])]+[(n, O[:, 18+k]) for k, n in enumerate(PN) if n.endswith(f"{m5} мин")]:
            f = g & np.isfinite(x) & np.isfinite(rest); a1, t1 = stat(x[f], cat[f], day[f]); hi = rankdata(x[f])/f.sum() > .8; lo = rankdata(x[f])/f.sum() <= .2; q = -rest[f]; u, iv = np.unique(day[f], return_inverse=True); e = (rankdata(x[f])/f.sum()-.5)*(np.clip(q, -.5, .5)-np.clip(q, -.5, .5).mean()); s = np.bincount(iv, e); print("  %s %-22s через %2d мин: остаток шорта/лонга верх %+.2f%%, низ %+.2f%% (t %+.1f); катастрофа AUC %.3f (t %+.1f), бывает %.1f%%" % ("вершина" if d > 0 else "дно    ", nm, m5, 100*q[hi].mean(), 100*q[lo].mean(), s.sum()/math.sqrt((s**2).sum()), a1, t1, 100*cat[f].mean()))
print("конец")
