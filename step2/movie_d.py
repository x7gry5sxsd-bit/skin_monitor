"""Кино, часть 3: откуда берётся сторона и деньги. Только выбор (февраль–ноябрь 2025), 2026 год не читается. Аргументы: запуск кино, запуск модели, вид (tree|gru)"""
from movie_lib import *
import pickle, json
KIND = sys.argv[3]; V = load(sys.argv[1], "2025-02", "2025-11"); fetch(int(sys.argv[2]), "movie_b_"+KIND, "mb"); g1 = lambda n: glob.glob("mb/**/"+n, recursive=True)[0]
if KIND == "tree": z = np.load(g1("tree_va.npz")); E = {W: z[str(W)] for W in WS}
else: P = np.load(g1("gru_va.npz"))["P"].astype(np.float32); E = {W: W*(P[:, :, k, 0]-P[:, :, k, 1]) for k, W in enumerate(WS)}
B = json.load(open(g1(KIND+".json"))); print(KIND, "выбрано", B, "бурь", len(V["t"]), flush=True); qh = (V["t"]//900).astype(np.int64); u, iv, ct = np.unique(qh, return_inverse=True, return_counts=True); NQ = ct[iv]; day = (V["t"]//86400).astype(int); W = B["W"]; L, S, Mn = gross(V, W); y = (L-S)/2; e = E[W]
def cc(a, b, g=None):
    """связь, t по суткам"""
    k = np.isfinite(a) & np.isfinite(b); k = k if g is None else k & g; o = []
    for d in np.unique(day[k]):
        q = k & (day == d)
        if q.sum() > 40 and a[q].std() > 0: o.append(np.corrcoef(a[q], b[q])[0, 1])
    o = np.array(o); return "%.4f (t %.1f, %d сут.)" % (o.mean(), o.mean()/(o.std()/math.sqrt(len(o))+1e-9), len(o)) if len(o) > 10 else "мало"
print("\n1. ГДЕ ЖИВЁТ СТОРОНА: общий ход рынка или сама монета")
for m in (0, 5, 15, 30):
    a, b = e[:, m], y[:, m]; k = np.isfinite(b); s = lambda x: np.bincount(iv[k], x[k], len(u))/np.maximum(np.bincount(iv[k], minlength=len(u)), 1); am, bm = s(a)[iv], s(b)[iv]; i1 = np.unique(iv[k], return_index=True)[1]; am_, bm_ = s(a)[np.unique(iv[k])], s(b)[np.unique(iv[k])]; mu = NQ > 1
    print("  минута %2d: вся связь %.4f | между четвертями %.4f (%d четв.) | внутри четверти %s" % (m, np.corrcoef(a[k], b[k])[0, 1], np.corrcoef(am_, bm_)[0, 1], len(am_), cc(a-am, b-bm, mu & k)))
print("\n2. СКОЛЬКО МОНЕТ В БУРЕ ОДНОВРЕМЕННО (самые громкие 5% и 10% минут внутри группы; одна монета — одна сделка)")
for lo, hi in ((1, 2), (2, 6), (6, 21), (21, 9999)):
    g = (NQ >= lo) & (NQ < hi)
    for q in (.05, .1): th = np.quantile(np.abs(e[g]), 1-q); sd = np.where((np.abs(e) >= th) & g[:, None], np.sign(e), 0).astype(np.int8); rep(V, trades(V, sd, W), W, "бурь в четверти %d–%d (n %d), громких %.0f%%" % (lo, hi-1, g.sum(), 100*q))
print("\n3. СИТУАЦИИ (громкие 10% внутри ситуации)")
for k, n in enumerate(SN):
    for d in (1, -1):
        g = (V["sit"] == k) & (V["d"] == d)
        if g.sum() < 3000: continue
        th = np.quantile(np.abs(e[g]), .9); rep(V, trades(V, np.where((np.abs(e) >= th) & g[:, None], np.sign(e), 0).astype(np.int8), W), W, "%s, буря %s" % (n, "вверх" if d > 0 else "вниз"))
print("\n4. ДНИ: кто делает деньги у выбранного правила")
T = trades(V, np.where(np.abs(e) >= B["th"], np.sign(e), 0).astype(np.int8), W); d = (T["en"]//86400).astype(int); ud, jv = np.unique(d, return_inverse=True); sm = np.bincount(jv, T["net"]); o = np.argsort(-sm)
for i in list(o[:8])+list(o[-5:]): print("  %s: сделок %d, в среднем %+.2f%%, вверх %.0f%%" % (time.strftime("%Y-%m-%d", time.gmtime(ud[i]*86400)), (jv == i).sum(), 100*T["net"][jv == i].mean(), 100*(T["s"][jv == i] > 0).mean()))
print("  дней в плюсе %.0f%% из %d, по месяцам: " % (100*(sm > 0).mean(), len(ud))+", ".join("%s %+.2f%%" % (mo, 100*T["net"][V["M"][T["i"]] == mo].mean()) for mo in sorted(set(V["M"])) if (V["M"][T["i"]] == mo).sum() > 20))
print("\n5. ДОБАВЛЯЕТ ЛИ КИНО: исход минуты m на прогноз первой секунды и на то, что дошло после (связь внутри суток)")
for m in (1, 2, 3, 5, 10, 15, 20, 30): print("  минута %2d: прогноз первой минуты бури %s | нынешний %s | только новое %s" % (m, cc(e[:, 0], y[:, m]), cc(e[:, m], y[:, m]), cc(e[:, m]-e[:, 0], y[:, m])))
print("\n6. СТРЕЛКА ПЕРЕВЕРНУЛАСЬ: что осталось прежней стороне с минуты переворота")
s0 = np.sign(e[:, 0]); fl = np.sign(e) == -s0[:, None]; big = np.abs(e) >= np.quantile(np.abs(e), .7)
for nm, M_ in (("любой переворот", fl), ("громкий переворот", fl & big)):
    a = M_.argmax(1); g = np.where(M_.any(1) & (np.abs(e[:, 0]) >= np.quantile(np.abs(e[:, 0]), .7)))[0]; r = np.where(s0[g] > 0, L[g, a[g]], S[g, a[g]]); print("  %s после громкого начала: %d бурь, минута %.0f, остаток прежней стороны %+.2f%% (t %+.1f), новой %+.2f%%" % (nm, len(g), np.median(a[g]) if len(g) else 0, 100*tt(r, V["t"][g])[0], tt(r, V["t"][g])[1], -100*tt(r, V["t"][g])[0]))
print("\n7. ГОВОРИТ И СБЫЛОСЬ (граница %.0f%%)" % (100*W)); c = np.abs(e[:, ::5]).ravel(); hit = (np.where(e > 0, L, S)[:, ::5] > 0).ravel(); ok = np.isfinite(y[:, ::5]).ravel(); got = np.where(e > 0, L, S)[:, ::5].ravel(); tq = np.repeat(V["t"], e[:, ::5].shape[1])
for a, b in zip((0, .2, .4, .6, .8, .9, .95, .99), (.2, .4, .6, .8, .9, .95, .99, 1.)): x, z_ = np.quantile(c, a), np.quantile(c, b); g = ok & (c >= x) & (c <= z_); print("  обещает %+.2f%% → вышло %+.2f%% (по четвертям %+.2f%%), верно %.1f%%" % (100*c[g].mean(), 100*got[g].mean(), 100*tt(got[g], tq[g])[0], 100*hit[g].mean()))
if KIND == "tree":
    print("\n8. ЧТО ВИДИТ МОДЕЛЬ: перемешиваю группу признаков между бурями, сколько связи теряется"); M = pickle.load(open(g1("tree_%s.pkl" % W), "rb")); tr = np.load(glob.glob("mv/**/mov_2024-06.npz", recursive=True)[0]); med = np.nanmedian(tr["S"], 0); SS = np.where(np.isfinite(V["S"]), V["S"], med); CN = V["CHN"]; USE = [i for i, n in enumerate(CN) if n != "от бури"]; rg = np.random.default_rng(3); ix = rg.choice(len(V["t"]), 150000, replace=False); C = np.nan_to_num(V["C"][ix].astype(np.float32), posinf=0, neginf=0); SS = SS[ix]
    def snap(m):
        z = 31+m; o = [C[:, 13, z-1], C[:, 13, 30], C[:, 13, 26:z].max(1)-C[:, 13, z-1], C[:, 13, z-1]-C[:, 13, 26:z].min(1)]; n = ["цена"]*4
        for a, b in ((z-1, z), (z-3, z), (z-5, z), (31, z) if m else (30, 31), (26, 31), (1, 26)): o += list(C[:, USE, a:b].mean(2).T); n += [{"ход": "цена", "размах": "цена", "где закрылась": "цена", "оборот": "оборот и сделки", "сделки": "оборот и сделки", "покупки": "покупки", "рынок": "рынок", "растут": "рынок", "биткоин": "рынок", "премия": "премия", "премия_ход": "премия", "позиции": "позиции и толпа", "лонги": "позиции и толпа"}[CN[i]] for i in USE]
        n += [("кто монета" if q in ("размах5", "оборот24", "связь") else "прошлые сутки монеты" if q in ("ход15до", "ход60до", "ход240до", "ход1440до", "верх1440", "низ1440") else "рынок сутки" if q == "рынок1440" else "час суток" if q.startswith("час") else "фандинг" if "фандинг" in q else "позиции и толпа" if q in ("лонги/шорты", "поз60", "поз1440") else "ситуация и сторона") for q in V["STN"]]+["минута"]; return np.column_stack(o+[SS, np.full(len(SS), m, np.float32)]).astype(np.float32), np.array(n)
    for m in (0, 10):
        X, n = snap(m); b = y[ix, m]; k = np.isfinite(b); X, b = X[k], b[k]; c0 = np.corrcoef(M.predict(X), b)[0, 1]; o = []
        for q in sorted(set(n)): Z = X.copy(); p = rg.permutation(len(Z)); Z[:, n == q] = Z[p][:, n == q]; o.append((c0-np.corrcoef(M.predict(Z), b)[0, 1], q))
        print("  минута %d, связь %.4f: " % (m, c0)+", ".join("%s −%.4f" % (b_, a) for a, b_ in sorted(o)[::-1]))
print("конец")
