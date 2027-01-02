"""Кино, часть 7: как часто учиться заново и сколько весит свежее (судит 2025 год, февраль–ноябрь), и держатся ли приметы отскока в 2026. Аргумент: запуск кино"""
from movie_lib import *
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
D = load(sys.argv[1], "2022-01", "2026-12"); t_ = time.time(); TR0 = D["M"] <= "2024-12"; MED = np.nanmedian(D["S"][TR0], 0); H = D["M"] >= "2026-01"; d, aft, C, sg = D["d"], D["aft"], D["C"], D["S"][:, D["STN"].index("размах5")]; S0 = D["S"].copy(); D["S"] = np.where(np.isfinite(D["S"]), D["S"], MED).astype(np.float32); W = .05
L3, S3, M3 = gross(D, .03); fw = np.where(d[:, None] > 0, L3, S3); CN, ST = D["CHN"], D["STN"]; ch = lambda n: CN.index(n); st = lambda n: S0[:, ST.index(n)]; qh = (D["t"]//900).astype(np.int64)
print("1. ПРОДОЛЖЕНИЕ ИЛИ ОТСКОК, 2026 год: те же приметы, что нашлись на 2022–2025. AUC−50 в п.п. (t по суткам)")
def auc(x, y, day):
    k = np.isfinite(x) & np.isfinite(y); x, y, day = x[k], y[k] > 0, day[k]; r = np.argsort(np.argsort(x)).astype(float)/len(x); n1 = y.mean(); a = (r[y].mean()-r[~y].mean()); s = (r-r.mean())*(y-n1); _, j = np.unique(day, return_inverse=True); c = np.bincount(j, s-s.mean()); return 100*a/1., s.mean()/(math.sqrt((c**2).sum())/len(s))
day = (D["t"]//86400).astype(int)
for m in (1, 5, 15):
    for dd, nm in ((1, "ВВЕРХ"), (-1, "ВНИЗ")):
        o = []
        for lab, x in (("ход за сутки до бури по её ходу", st("ход1440до")*d), ("оборот монеты", st("оборот24")), ("рынок в буре", C[:, ch("рынок"), 26:31].astype(np.float32).sum(1)*d), ("связь с рынком", st("связь")), ("премия по ходу", C[:, ch("премия"), 30+m].astype(np.float32)*d), ("обычный размах", st("размах5")), ("размер бури", np.abs(C[:, ch("от бури"), 30].astype(np.float32))), ("оборот после бури", C[:, ch("оборот"), 31:31+m].astype(np.float32).mean(1))):
            r = []
            for per in (TR0, (D["M"] >= "2025-02") & (D["M"] <= "2025-11"), H): g = per & (d == dd); a, t = auc(x[g], fw[g, m], day[g]); r.append("%+.1f (t %+.1f)" % (a, t))
            o.append(lab+" "+" / ".join(r))
        print("  минута %d, буря %s, разница рангов ×100 (учёба / 2025 / 2026): " % (m, nm)+"; ".join(o), flush=True)
for a in range(0, len(D["C"]), 100000): np.nan_to_num(D["C"][a:a+100000], copy=False, posinf=0, neginf=0)
USE = [i for i, n in enumerate(CN) if n != "от бури"]; L, S, _ = gross(D, W); Y = (L-S)/2; _, iv, ct = np.unique(qh, return_inverse=True, return_counts=True); wq = 1/np.sqrt(ct[iv]); rg = np.random.default_rng(11)
def snap(m, g):
    C = D["C"][g].astype(np.float32); S = D["S"][g]; z = 31+m; o = [C[:, 13, z-1], C[:, 13, 30], C[:, 13, 26:z].max(1)-C[:, 13, z-1], C[:, 13, z-1]-C[:, 13, 26:z].min(1)]
    for a, b in ((z-1, z), (z-3, z), (z-5, z), (31, z) if m else (30, 31), (26, 31), (1, 26)): o += list(C[:, USE, a:b].mean(2).T)
    return np.column_stack(o+[S, np.full(len(S), m, np.float32)]).astype(np.float32)
VI = np.where((D["M"] >= "2025-02") & (D["M"] <= "2025-11"))[0]; V = {k: (v[VI] if isinstance(v, np.ndarray) and len(v) == len(D["t"]) else v) for k, v in D.items()}; MM = (0, 5, 15); XV = {m: snap(m, VI) for m in MM}; vd = day[VI]; YV = Y[VI]
# заранее одна большая таблица случайных минут: учёба берёт из неё прошлое
al = np.where(D["M"] <= "2025-11")[0]; ix = rg.choice(al, 1500000); ms = rg.choice(31, len(ix)); A, y, w, t = [], [], [], []
for m in range(31): g = ix[ms == m]; g = g[np.isfinite(Y[g, m])]; A.append(snap(m, g)); y.append(Y[g, m]); w.append(wq[g]); t.append(D["t"][g])
A, y, w, t = (np.concatenate(v) for v in (A, y, w, t)); print("таблица", A.shape, "за %.0f с" % (time.time()-t_), flush=True)
def cc(E, m):
    o = [np.corrcoef(E[k], YV[k, m])[0, 1] for dd in np.unique(vd) for k in [(vd == dd) & np.isfinite(YV[:, m])] if k.sum() > 40]; o = np.array(o); return o
print("2. КАК ЧАСТО УЧИТЬСЯ И СКОЛЬКО ВЕСИТ СВЕЖЕЕ: связь с исходом внутри суток на 2025 году, минуты 0, 5, 15; пары суток против «один раз»"); base = None
for nm, step, hl in (("один раз, по декабрь 2024", None, None), ("раз в месяц", 30, None), ("раз в неделю", 7, None), ("раз в месяц, свежее громче (полураспад год)", 30, 365), ("раз в месяц, свежее громче (полураспад 3 месяца)", 30, 91), ("раз в неделю, полураспад год", 7, 365)):
    E = {m: np.zeros(len(VI), np.float32) for m in MM}; d0, d1 = vd.min(), vd.max()+1; cuts = [d0] if step is None else list(range(d0, d1, step))
    for i, a in enumerate(cuts):
        b = d1 if step is None else min(a+step, d1); k = t < (a-1)*86400 if step else t < 1735689600; ww = w[k]*(1 if hl is None else .5**((a*86400-t[k])/86400/hl)); q = np.where(k)[0]; p = rg.choice(len(q), min(len(q), 600000), replace=False); M = HGB(max_iter=120, learning_rate=.06, max_leaf_nodes=24, min_samples_leaf=800, l2_regularization=100., random_state=1).fit(A[q[p]], y[q[p]], sample_weight=ww[p]); g = np.where((vd >= a) & (vd < b))[0]
        if len(g):
            for m in MM: E[m][g] = M.predict(XV[m][g])
    c = {m: cc(E[m], m) for m in MM}; av = np.mean([c[m] for m in MM], 0); base = av if base is None else base; df = av-base; print("  %-50s " % nm+" | ".join("%d: %.4f (t %.1f)" % (m, c[m].mean(), c[m].mean()/(c[m].std()/math.sqrt(len(c[m])))) for m in MM)+" | против «один раз» %+.4f (t %+.1f)" % (df.mean(), df.mean()/(df.std()/math.sqrt(len(df))+1e-12)), "за %.0f с" % (time.time()-t_), flush=True)
    E5 = np.zeros((len(VI), 31), np.float32); E5[:, 5] = E[5]; th = np.quantile(np.abs(E[5]), .98); rep(V, trades(V, np.where(np.abs(E5) >= th, np.sign(E5), 0).astype(np.int8), W), W, "    громкие 2%, вход на минуте 5")
print("конец")
