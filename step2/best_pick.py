"""Отбор на 2023–2025, потом вскрытие 2026 и 2020–2022. И двести подделок того же перебора."""
import numpy as np, math, json, collections, time, sys
D = {a: np.load(f"step2/out/best_{a}/ev.npz", allow_pickle=False) for a in ("20", "22", "old", "new")}; KEYS = sorted({k[:-2] for d in D.values() for k in d.files if k.endswith("#t")})
def load(k):
    o = []
    for a, d in D.items():
        if k+"#t" in d.files: o.append(np.column_stack([d[k+"#t"].astype(float), d[k+"#r"], d[k+"#m"], d[k+"#i"]]))
    return np.concatenate(o) if o else np.zeros((0, 4))
yr = lambda t: np.array([time.gmtime(int(x)*3600).tm_year for x in t]); 
def cl(x, t, h):
    """среднее и t по суткам (блокам срока)"""
    if len(x) < 5: return float("nan"), float("nan")
    b = (t//(24*max(h//24, 1))).astype(int); u, j = np.unique(b, return_inverse=True); m = x.mean(); s = np.bincount(j, x-m); k = len(u); return m, m/(math.sqrt((s*s).sum()*k/(k-1))/len(x)) if k > 3 else float("nan")
def fit(x, t, y, h, mn=100):
    """условия отбора на 2023–2025 → (годен, сторона, остаток, t)"""
    k = (y >= 2023) & (y <= 2025); x, t, y = x[k], t[k], y[k]
    if len(x) < mn: return False, 0, 0, 0
    m, tv = cl(x, t, h); s = np.sign(m); yy = [x[y == q].mean() if (y == q).sum() >= 10 else np.nan for q in (2023, 2024, 2025)]
    b = (t//24).astype(int); u, j = np.unique(b, return_inverse=True); g = np.bincount(j, s*x); top = np.argsort(-g)[:5]; rest = ~np.isin(j, top)
    return bool(abs(tv) >= 3 and all(np.sign(q) == s for q in yy if np.isfinite(q)) and abs(m) > .008 and rest.sum() and (s*x[rest]).mean() > .0), s, abs(m)-.008, abs(tv)
if __name__ == "__main__":
    C = []; ALL = []
    for k in KEYS:
        h = int(k.split("|")[1]); Z = load(k)
        if len(Z) < 30: continue
        e = Z[:, 1]-Z[:, 2]; y = yr(Z[:, 0]); g, s, net, tv = fit(e, Z[:, 0], y, h); ALL.append((tv, k, s, net, int(((y >= 2023) & (y <= 2025)).sum())))
        if g: C.append((net, tv, k, s))
    ALL.sort(reverse=True); print("ситуаций × сроков", len(ALL), "| сильнейшие на 2023–2025 (по t), без взгляда на проверку:"); [print("   t %.1f  %-58s %s  остаток с защитой %+.2f%%  n %d" % (a, k, "вверх" if s > 0 else "вниз", 100*n, c)) for a, k, s, n, c in ALL[:25]]
    C.sort(reverse=True); print("\nпрошли все условия отбора:", len(C)); [print("   ", k, "вверх" if s > 0 else "вниз", "остаток %+.2f%% t %.1f" % (100*n, t)) for n, t, k, s in C]
    P = []; used = set()
    for n, t, k, s in C:                                                                       # одна ситуация — один срок
        if k.split("|")[0] in used: continue
        used.add(k.split("|")[0]); P.append((k, s))
        if len(P) == 7: break
    json.dump([[k, int(s)] for k, s in P], open("step2/out/best_pick.json", "w"), ensure_ascii=False)
    # подделки
    F = {a: np.load(f"step2/out/best_{a}/fake.npz") for a in ("old", "new")}; NF, TM = [], []; per = collections.defaultdict(list)
    for a, d in F.items():
        for q in d.files:
            if q.endswith("#d"):
                k, h, y = q[:-2].rsplit("|", 2)
                if 2023 <= int(y) <= 2025: per[k+"|"+h].append((int(y), d[q], d[q[:-2]+"#n"]))
    S_ = 200; good = np.zeros(S_, int); best = np.zeros(S_)
    for k, v in per.items():
        n = np.concatenate([b for _, _, b in v]); X = np.concatenate([a for _, a, _ in v], 1); T = n.sum()
        if T < 100: continue
        m = X.sum(1)/T; K = len(n); sd = np.sqrt(((X-m[:, None]*n)**2).sum(1)*K/(K-1))/T; tv = m/sd; ys = np.stack([a.sum(1)/b.sum() for _, a, b in v if b.sum() >= 10]); ok = (np.abs(tv) >= 3) & (np.abs(m) > .008) & np.all(np.sign(ys) == np.sign(m), 0); good += ok; best = np.maximum(best, np.abs(tv))
    print("\nПодделки: кандидатов по везению в среднем %.2f, хотя бы один в %.0f%% переборов; лучший t подделки: половина выше %.1f, один из двадцати выше %.1f" % (good.mean(), 100*(good > 0).mean(), np.median(best), np.quantile(best, .95)))
    print("\n=== ВСКРЫТИЕ: 2026 и 2020–2022 ===")
    for k, s in P:
        h = int(k.split("|")[1]); Z = load(k); t, r, m = Z[:, 0], Z[:, 1], Z[:, 2]; e = s*(r-m); y = yr(t); print("\n%s | %s ч | %s" % (k.split("|")[0], h, "ВВЕРХ" if s > 0 else "ВНИЗ"))
        for lab, q in (("2020–2021", (y <= 2021)), ("2022", y == 2022), ("2023", y == 2023), ("2024", y == 2024), ("2025", y == 2025), ("2026", y == 2026), ("ПРОВЕРКА", (y <= 2022) | (y == 2026)), ("всё", y > 0)):
            if q.sum() < 5: print("   %-10s мало %d" % (lab, q.sum())); continue
            a, ta = cl(e[q], t[q], h); b, tb = cl(s*r[q]-.004, t[q], h); print("   %-10s n %5d, суток %4d | против рынка %+.2f%% (t %.1f), верно %.0f%%, после двойных издержек %+.2f%% | в долларах %+.2f%% после издержек (t %.1f), верно %.0f%%, худший %+.0f%%" % (lab, q.sum(), len(np.unique(t[q]//24)), 100*a, ta, 100*(e[q] > 0).mean(), 100*(a-.008), 100*b, tb, 100*(s*r[q] > 0).mean(), 100*(s*r[q]).min()))
