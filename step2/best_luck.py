"""Подделка второго круга: те же 28 примет × 3 трети × 4 семьи, исходы перемешаны между событиями одних суток."""
import sys; sys.argv = ["x"]; exec(open("step2/best_check.py").read().split("RULE =")[0]); FE = [k for k in A4 if k not in ("имя", "y", "час", "монета") and not k.startswith(("R", "M", "путь", "макс", "мин")) and k != "вход_сразу"]; rg = np.random.default_rng(3); fam = []
for n in ("вверх1", "вверх4", "вниз1", "вниз4"):
    E = load(n); k = (E["y"] >= 2023) & (E["y"] <= 2025) & np.isfinite(E["R24"]) & np.isfinite(E["M24"]); s = -1 if "вверх" in n else 1; e = s*(E["R24"]-E["M24"])[k]; t = E["час"][k]; y = E["y"][k]; cell = []
    for f in FE:
        x = E[f][k]; w = np.isfinite(x)
        if w.sum() < 300: continue
        q = np.quantile(x[w], [1/3, 2/3]); cell += [(n, f, j, w & (x > a) & (x <= b)) for j, (a, b) in enumerate(((-np.inf, q[0]), (q[0], q[1]), (q[1], np.inf)))]
    fam.append((e, t, y, cell))
def best(shuf):
    B = []
    for e, t, y, cell in fam:
        x = e
        if shuf:
            x = e.copy(); d = t//24; o = np.lexsort((rg.random(len(d)), d)); p = np.argsort(d, kind="stable"); x[p] = e[o]
        for n, f, j, m in cell:
            if m.sum() < 100: continue
            a, tv = cl(x[m], t[m]); yy = [x[m & (y == q)].mean() for q in (2023, 2024, 2025) if (m & (y == q)).sum() >= 10]
            if a >= .018 and all(v > 0 for v in yy): B.append((tv, a, n, f, j))
    return sorted(B, reverse=True)
r = best(False); print("настоящие: прошло", len(r), [("%.1f" % a, "%.1f%%" % (100*b), c, d, j) for a, b, c, d, j in r[:8]]); F = [best(True) for _ in range(500)]; tt = np.array([f[0][0] if f else 0 for f in F]); print("подделки: в среднем прошло %.2f; лучший t: половина выше %.1f, один из двадцати выше %.1f, наибольший %.1f; хуже настоящего %.1f%%" % (np.mean([len(f) for f in F]), np.median(tt), np.quantile(tt, .95), tt.max(), 100*(tt < r[0][0]).mean()))
