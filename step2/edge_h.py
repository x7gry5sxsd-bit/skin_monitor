import json, math, numpy as np, collections, time
R = sorted((x for a in ("20", "22", "old", "new") for x in json.load(open(f"step2/out/ehed_{a}/h.json"))), key=lambda x: x["t"]); last = {}; E = []
for x in R:
    if x["t"]-last.get(x["c"], 0) > 5*86400: E.append(x)
    last[x["c"]] = x["t"]
def ct(x, g):
    x = np.asarray(x, float); d = collections.defaultdict(float); m = x.mean(); k = len(set(g))
    for a, b in zip(x-m, g): d[b] += a
    return m/(math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(x))
Y = lambda x: time.gmtime(x["t"]).tm_year; per = {"2020–2022": lambda x: Y(x) <= 2022, "2023": lambda x: Y(x) == 2023, "2024": lambda x: Y(x) == 2024, "2025": lambda x: Y(x) == 2025, "2026": lambda x: Y(x) == 2026, "всё": lambda x: True, "Upbit": lambda x: x["s"] == "upbit", "Bithumb": lambda x: x["s"] == "bithumb"}
for H in ("96", "168"):
    print(H, "ч")
    for n, f in per.items():
        z = [x for x in E if f(x) and x[H][0] is not None]; g = [int(x["t"]//604800) for x in z]; o = []
        for lab, j in (("без защиты", 0), ("30 монет", 1), ("BTC+ETH", 2), ("весь рынок", 3)): v = np.array([x[H][0]+(x[H][j]-.004 if j else 0) for x in z]); o.append("%s %+.2f%% (t %.2f, минус у %.0f%%, худший %+.0f)" % (lab, 100*v.mean(), ct(v, g), 100*(v < 0).mean(), 100*v.min()))
        print("  %-10s n %3d |" % (n, len(z)), " | ".join(o))
v = np.array([x["96"][0]+x["96"][1]-.004 for x in E]); s = np.sort(v); print("30 монет, 96 ч: без 10 лучших %+.2f%%; медиана %+.2f%%; Upbit и Bithumb одной монеты в 5 суток слиты" % (100*s[:-10].mean(), 100*np.median(v)))
print("\nзакон лотереи для листинга, 96 ч без защиты:"); v = np.array([x["96"][0] for x in E])+.004; m = np.array([x["96"][3] for x in E]); e = v+m; print("   H %.1f%%, H0 %.1f%%; против среднего рынка H %.1f%%, H0 %.1f%%" % (100*(v > 0).mean(), 100*(v-v.mean() > 0).mean(), 100*(e > 0).mean(), 100*(e-e.mean() > 0).mean()))
d = np.array([x["168"][0]-x["96"][0] for x in E]); print("   сутки 5–7 добавляют %+.2f%% (t %.2f); по годам" % (100*d.mean(), ct(d, [int(x["t"]//604800) for x in E])), {n: "%+.1f" % (100*np.mean([x["168"][0]-x["96"][0] for x in E if f(x)])) for n, f in per.items()}); s = np.array([x["96"][0] for x in E]); print("   разброс %.1f%%, до t 4,14 нужно ещё %.0f листингов; стопов %.0f%%" % (100*s.std(), len(s)*(4.14/3.36)**2-len(s), 100*(s < -.27).mean()))
