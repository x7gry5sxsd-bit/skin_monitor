"""Кино, часть 1: простые правила по минутам, продолжение против отскока. Только учёба и выбор (до ноября 2025). PREREG_MOVIE.md"""
from movie_lib import *
D = load(sys.argv[1], "2022-01", "2025-11"); TR = D["M"] <= "2024-12"; d, aft, sg = D["d"], D["aft"], D["sg"]; print("бурь: учёба", TR.sum(), "выбор", (~TR).sum(), "монет", len(np.unique(D["coin"]))); rg = np.random.default_rng(3)
def sub(D, g): return {k: (v[g] if isinstance(v, np.ndarray) and len(v) == len(D["t"]) else v) for k, v in D.items()}
A, B = sub(D, TR), sub(D, ~TR); MIN = (0, 1, 2, 3, 4, 5, 7, 10, 15, 20, 30)
print("\n1. КРИВАЯ. Куда идти: за тем, что случилось после бури (ход от минуты бури). Все бури, без отбора «одна монета». Граница ±3%, 4 часа. «Верно» — задета нужная граница или ход в нужную сторону; деньги по четвертям часа после 0,4% и фандинга")
def curve(X, f, lab, W=.03):
    L, S, _ = gross(X, W); o = []
    for m in MIN:
        s = f(X, m); g = (s != 0) & np.isfinite(L[:, m])
        if g.sum() < 300: o.append("%d: —" % m); continue
        r = np.where(s > 0, L[:, m], S[:, m])[g]; a = tt(r-COST, X["t"][g]); q = tt((r > 0).astype(float), X["t"][g]); o.append("%d: %.1f%% (%.1f) %+.2f t %+.1f n%d" % (m, 100*(r > 0).mean(), 100*q[0], 100*a[0], a[1], g.sum()))
    print("  %-52s %s" % (lab, " | ".join(o)), flush=True)
go = lambda c, e=0: (lambda X, m: np.where((np.abs(X["aft"][:, m]) >= c) & ((e == 0) | (X["d"] == e)), np.sign(X["aft"][:, m]), 0))
for lab, X in (("учёба", A), ("выбор", B)):
    curve(X, lambda X, m: X["d"], f"{lab}: за самой бурей")
    for c in (0, .01, .02, .03): curve(X, go(c), f"{lab}: за ходом после бури от {100*c:.0f}%")
    for e, n in ((1, "вверх"), (-1, "вниз")):
        for c in (0, .01, .02): curve(X, go(c, e), f"{lab}: буря {n}, за ходом после от {100*c:.0f}%")
        curve(X, lambda X, m, e=e: np.where((X["d"] == e) & (X["aft"][:, m]*e > 0), e, 0), f"{lab}: буря {n}, подтвердилась"); curve(X, lambda X, m, e=e: np.where((X["d"] == e) & (X["aft"][:, m]*e < 0), -e, 0), f"{lab}: буря {n}, развернулась")
print("\n2. НИТОЧКА: ход 15→60 и 5→60 в сторону после бури (как в живых паспортах), % без издержек")
for lab, X in (("учёба", A), ("выбор", B)):
    j15, j60 = D["OC"].index("r15"), D["OC"].index("r60")
    for m, h, n in ((15, .01, "15 минут от 1%"), (15, .02, "15 минут от 2%"), (5, .01, "5 минут от 1%"), (5, 0, "вниз, подтвердилась за 5")):
        s = go(h)(X, m) if h else np.where((X["d"] < 0) & (X["aft"][:, m] < 0), -1, 0); g = s != 0; r = (s*X["O"][:, m, j60].astype(float))[g]; a = tt(r, X["t"][g]); q = tt((r > 0).astype(float), X["t"][g]); u, iv = np.unique((X["t"][g]//86400).astype(int), return_inverse=True); dm = np.bincount(iv, r)/np.bincount(iv); print("  %s %-26s n %d: верно %.1f%% (по четв. %.1f), ход за следующий час %+.3f%% (t %+.1f) | ночей, где по четвертям вышло бы от +0,50%%: %.0f%%" % (lab, n, g.sum(), 100*np.nanmean(r > 0), 100*q[0], 100*a[0], a[1], 100*(dm >= .005).mean()))
print("\n3. ДЕНЬГИ: одна монета — одна сделка")
for lab, X in (("учёба", A), ("выбор", B)):
    for W in (.03, .05):
        for m, c in ((15, .01), (15, .02), (5, .01), (5, .02), (30, .02)): rep(X, trades(X, at_minute(go(c)(X, m), m), W), W, f"{lab} ±{100*W:.0f}%: за ходом {m} минут от {100*c:.0f}%"); rep(X, trades(X, at_minute(-go(c)(X, m), m), W), W, f"{lab} ±{100*W:.0f}%: ПРОТИВ хода {m} минут от {100*c:.0f}%")
print("\n4. ПРОДОЛЖЕНИЕ ИЛИ ОТСКОК: что различает бурю, которая с минуты m первой заденет +3% по ходу, от той, что −3%. AUC−50 в п.п., t по суткам (учёба / выбор)")
C = D["C"]; CN = D["CHN"]; cum = lambda n, a, b: np.nansum(C[:, CN.index(n), a:b].astype(np.float32), 1); mean = lambda n, a, b: np.nanmean(C[:, CN.index(n), a:b].astype(np.float32), 1)
def feats(m):
    z = 31+m; F = {"ход после бури": d*aft[:, m]/sg, "ход последней минуты": d*C[:, 0, z-1], "размах последних 3 минут": mean("размах", z-3, z), "размах против бури": mean("размах", z-3, z)-mean("размах", 26, 31), "оборот последних 3": mean("оборот", z-3, z), "оборот против бури": mean("оборот", z-3, z)-mean("оборот", 26, 31), "покупки по ходу, последние 3": d*mean("покупки", z-3, z), "покупки по ходу после бури": d*mean("покупки", 31, z) if m else d*mean("покупки", 26, 31), "покупки по ходу в буре": d*mean("покупки", 26, 31), "рынок после бури": d*cum("рынок", 31, z), "рынок в буре": d*cum("рынок", 26, 31), "биткоин после бури": d*cum("биткоин", 31, z), "позиции с начала": C[:, CN.index("позиции"), z-1].astype(np.float32), "толпа с начала": d*C[:, CN.index("лонги"), z-1].astype(np.float32), "премия": d*C[:, CN.index("премия"), z-1].astype(np.float32), "премия после бури": d*cum("премия_ход", 31, z), "сделки мельче": mean("сделки", z-3, z), "где закрылась": d*mean("где закрылась", z-3, z), "размер бури": np.abs(C[:, 13, 30].astype(np.float32)), "ход до бури 15": d*D["S"][:, 4], "ход до бури сутки": d*D["S"][:, 7], "связь с рынком": D["S"][:, 3], "обычный размах": D["S"][:, 1], "оборот монеты": D["S"][:, 2], "фандинг": d*D["S"][:, 13], "откат от крайней": d*C[:, 13, z-1]-np.max(d[:, None]*C[:, 13, 26:z].astype(np.float32), 1)}; return F
def auc_day(x, y, t):
    """AUC внутри суток, среднее и t по суткам"""
    g = np.isfinite(x); x, y, dd = x[g], y[g], (t[g]//86400).astype(int); o = np.argsort(dd, kind="stable"); x, y, dd = x[o], y[o], dd[o]; cut = np.where(np.diff(dd))[0]+1; A_ = []
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(dd)]):
        u = y[a:b]; n1 = u.sum(); n0 = len(u)-n1
        if n1 < 5 or n0 < 5: continue
        r = np.argsort(np.argsort(x[a:b]))+1.; A_.append((r[u].sum()-n1*(n1+1)/2)/(n1*n0)-.5)
    A_ = np.array(A_); return A_.mean(), A_.mean()/(A_.std()/math.sqrt(len(A_)))
L3, S3, M3 = gross(D, .03)
for m in (1, 3, 5, 10, 15):
    F = feats(m)
    for e, n in ((1, "ВВЕРХ"), (-1, "ВНИЗ")):
        y = np.where(M3[:, m] < 240, np.where(L3[:, m] > 0, 1, np.where(S3[:, m] > 0, -1, 0)), 0)*d; g = (d == e) & (y != 0); R = []
        for k, x in F.items():
            a, b = auc_day(x[g & TR], y[g & TR] > 0, D["t"][g & TR]), auc_day(x[g & ~TR], y[g & ~TR] > 0, D["t"][g & ~TR]); R.append((min(abs(a[1]), abs(b[1])) if a[0]*b[0] > 0 else -1, k, a, b))
        yy = y[g & TR] > 0; al = max(abs(auc_day(list(F.values())[i % len(F)][g & TR], yy[rg.permutation(len(yy))], D["t"][g & TR])[1]) for i in range(26)); print("  минута %d, буря %s: продолжат %.1f%% / %.1f%%; перемешанное до t %.1f | " % (m, n, 100*(y[g & TR] > 0).mean(), 100*(y[g & ~TR] > 0).mean(), al)+"; ".join("%s %+.1f (t %+.1f) / %+.1f (t %+.1f)" % (k, 100*a[0], a[1], 100*b[0], b[1]) for _, k, a, b in sorted(R, key=lambda r: -r[0])[:7]), flush=True)
print("конец")
