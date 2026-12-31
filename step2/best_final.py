import json, numpy as np, time, math, collections
D = {a: json.load(open(f"step2/out/bfor_{a}/ev.json")) for a in ("20", "22", "old", "new")}
def ct(x, g):
    x = np.asarray(x, float); d = collections.defaultdict(float); m = x.mean(); k = len(set(g))
    if k < 4: return float("nan")
    for a, b in zip(x-m, g): d[b] += a
    return m/(math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(x))
P = {"2020–2022": (2020, 2022), "2023–2025": (2023, 2025), "2026": (2026, 2026), "проверка": None, "всё": (2020, 2026)}
for n in D["new"]:
    s = -1 if n.startswith("вниз") else 1; Z = [x for d in D.values() for x in d[n]]; y = np.array([time.gmtime(x[1]*3600).tm_year for x in Z]); r1 = np.array([x[2] for x in Z])
    for lab, lo, hi in (("6–9%", .06, .09), ("9–15%", .09, .15), ("от 15%", .15, 99), ("все от 6%", .06, 99)):
        q = (np.expm1(np.abs(r1)) if s < 0 else -np.expm1(r1)); m = (np.abs(r1) >= math.log(1+lo)) & (np.abs(r1) < math.log(1+hi)); print("\n"+n[:-2], "| ход часа", lab)
        for p, w in P.items():
            k = m & (((y <= 2022) | (y == 2026)) if w is None else (y >= w[0]) & (y <= w[1]))
            if k.sum() < 10: print("   ", p, "мало", k.sum()); continue
            X = np.array([Z[j][4:] for j in np.where(k)[0]], float); g = [Z[j][1]//24 for j in np.where(k)[0]]; raw = s*X[:, 0]-.004; h = s*(X[:, 0]-X[:, 1]); mx = X[:, 4] if s < 0 else -X[:, 5]; st = np.where(mx >= .4, -.42, s*X[:, 0])-.004
            print("    %-10s n %4d, суток %4d | против рынка %+.2f%% (t %.1f), с защитой остаётся %+.2f%% | в долларах %+.2f%% (t %.1f), верно %.0f%%, медиана %+.1f%%, худший %+.0f%%, один из двадцати хуже %+.0f%% | против позиции 40%%: у %.0f%%, со стопом 40%% %+.2f%% | 72 ч против рынка %+.2f%%" % (p, k.sum(), len(set(g)), 100*h.mean(), ct(h, g), 100*h.mean()-.8, 100*raw.mean(), ct(raw, g), 100*(s*X[:, 0] > 0).mean(), 100*np.median(raw), 100*raw.min(), 100*np.quantile(raw, .05), 100*(mx >= .4).mean(), 100*st.mean(), 100*np.nanmean(s*(X[:, 2]-X[:, 3]))))
# сколько в сутки в 2026
z = [x for x in D["new"]["вниз|без покупателей|6"] if time.gmtime(x[1]*3600).tm_year == 2026]; c = collections.Counter(x[1]//24 for x in z); print("\n2026: событий", len(z), "за 334 суток; пустых суток %d, больше трёх %d, рекорд %d" % (334-len(c), sum(v > 3 for v in c.values()), max(c.values()))); m = collections.defaultdict(list); [m[time.strftime("%y-%m", time.gmtime(x[1]*3600))].append(-x[4]-.004) for d in (D["old"], D["new"]) for x in d["вниз|без покупателей|6"]]; print("по месяцам в долларах:", {k: "%+.1f (%d)" % (100*np.mean(v), len(v)) for k, v in sorted(m.items())}); print("месяцев в плюс", sum(np.mean(v) > 0 for v in m.values()), "из", len(m))
