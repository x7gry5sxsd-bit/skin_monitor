"""С1 (один раз) и дверь Кореи: строки всех эпох."""
import json, math, numpy as np, collections, time, sys
R = []; F1 = {}
for a in ("20", "22", "old", "new"):
    d = json.load(open(f"step2/out/edoor_{a}/rows.json")); R += d["строки"]
    for c, t in d["первый_день"].items(): F1[c] = min(F1.get(c, 9e18), t)
R.sort(key=lambda x: x["t"]); last = {}; E = []
for x in R:
    if x["t"]-last.get(x["c"], 0) > 5*86400: E.append(x)
    last[x["c"]] = x["t"]
def ct(x, g):
    x = np.asarray(x, float); d = collections.defaultdict(float); m = x.mean(); k = len(set(g))
    if k < 4: return float("nan")
    for a, b in zip(x-m, g): d[b] += a
    s = math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(x); return m/s if s else float("nan")
Y = lambda x: time.gmtime(x["t"]).tm_year; W = lambda x: int(x["t"]//604800)
REF = .10; size = lambda x: min(max(REF/x["s7"], .25), 2) if x["s7"] else 1
def c1(z, nm, H="168"):
    z = [x for x in z if x["шорт"][H] is not None and x["s7"]]
    if len(z) < 8: print("  ", nm, "мало", len(z)); return
    g = [W(x) for x in z]; e = np.array([x["шорт"][H] for x in z]); w = np.array([size(x) for x in z]); keep = np.array([not (x["p"] and x["p"]["72"] > .5) for x in z]); v = e*w*keep
    a = v[keep]/w[keep].mean() if keep.any() else np.array([0]); gk = [b for b, k in zip(g, keep) if k]; ir = lambda q: q.mean()/q.std(ddof=1)
    print("   %-10s равные ставки: n %d, %+.2f%% (t %.2f), среднее/разброс %.2f, худший %+.0f | С1: n %d, %+.2f%% на единицу (t %.2f), среднее/разброс %.2f, худший %+.0f | пропущенные: n %d, %+.2f%%" % (nm, len(e), 100*e.mean(), ct(e, g), ir(e), 100*e.min(), keep.sum(), 100*a.mean(), ct(a, gk), ir(a) if len(a) > 2 else 0, 100*a.min(), (~keep).sum(), 100*e[~keep].mean() if (~keep).any() else 0))
per = {"2020–2022 (закрытое)": lambda x: Y(x) <= 2022, "2023–2024": lambda x: Y(x) in (2023, 2024), "2025": lambda x: Y(x) == 2025, "2026": lambda x: Y(x) == 2026, "всё": lambda x: True}
print("листингов", len(E), collections.Counter(Y(x) for x in E)); print("=== С1, 168 ч ==="); [c1([x for x in E if f(x)], n) for n, f in per.items()]; print(" 96 ч"); [c1([x for x in E if f(x)], n, "96") for n, f in per.items()]
print("\nтройной замок (рассказ): слабая — p72 < 0,5; опасность высшая — счёт новизны и размаха > 0,9")
for n, f in per.items():
    for lab, q in (("слабая, опасность не высшая", lambda x: x["p"] and x["p"]["72"] <= .5 and x["счёт"] is not None and x["счёт"] <= .9), ("слабая, опасность высшая", lambda x: x["p"] and x["p"]["72"] <= .5 and x["счёт"] is not None and x["счёт"] > .9), ("сильная", lambda x: x["p"] and x["p"]["72"] > .5)):
        z = [x for x in E if f(x) and q(x)]
        if len(z) >= 6: e = np.array([x["шорт"]["168"] for x in z]); print("   %-22s %-30s n %d, %+.2f%% (t %.2f), стопов %.0f%%" % (n, lab, len(z), 100*e.mean(), ct(e, [W(x) for x in z]), 100*np.mean([x["макс"] >= .28 for x in z])))
print("\n=== Дверь Кореи: что изменилось ===")
KEY = {"возраст фьючерса, дн": lambda x: (x["t"]-F1.get({"SHIB": "1000SHIB"}.get(x["c"], x["c"]), x["t"]-86400*x["возраст"]))/86400, "обычный ход суток, %": lambda x: 100*x["s7"], "p72 обгонит": lambda x: x["p"] and x["p"]["72"], "ход 24 ч до, %": lambda x: 100*x["ход24_до"], "ход 7 д до, %": lambda x: 100*x["ход7д_до"], "рывок первого часа, %": lambda x: 100*x["рывок"], "цена входа к цене до, %": lambda x: 100*x["к_входу"], "переплата через час, %": lambda x: x["переплата"] and 100*x["переплата"], "оборот KRW 1-й час, млн $": lambda x: x["krw_час_млн"], "обычный оборот Binance, млн $/сут": lambda x: x["оборот_до"], "KRW 1-е сутки / обычный Binance": lambda x: x["krw_сутки"] and x["оборот_до"] and x["krw_сутки"][0]/x["оборот_до"], "KRW: доля первых суток в неделе": lambda x: x["krw_сутки"] and sum(x["krw_сутки"]) and x["krw_сутки"][0]/sum(x["krw_сутки"]), "фандинг недели, %": lambda x: 100*x["фандинг"], "рынок за неделю, медиана %": lambda x: 100*x["рынок"]["168"][0]}
def tr(f, x):
    try: return f(x)
    except TypeError: return None
def col(z, f): v = [tr(f, x) for x in z]; return np.array([np.nan if q is None else q for q in v], float)
print("   %-34s" % "медианы", "  ".join("%-10s" % n[:9] for n in per))
for k, f in KEY.items(): print("   %-34s" % k, "  ".join("%-10.2f" % np.nanmedian(col([x for x in E if g(x)], f)) for g in per.values()))
print("\nсама монета против рынка: шорт 168 ч минус рынок (медиана рынка со знаком шорта)")
for n, g in per.items():
    z = [x for x in E if g(x)]; e = np.array([x["шорт"]["168"]+x["рынок"]["168"][0] for x in z]); m = np.array([-x["рынок"]["168"][0] for x in z]); print("   %-22s сырой %+.2f = рынок %+.2f + монета %+.2f (t %.2f)" % (n, 100*(e+m).mean(), 100*m.mean(), 100*e.mean(), ct(e, [W(x) for x in z])))
from scipy.stats import rankdata, spearmanr
print("\nчто из видимого в первый час связано с доходом шорта (ранговая связь, p): по временам")
for k, f in list(KEY.items())[:12]:
    o = []
    for n, g in list(per.items())[:4]: z = [x for x in E if g(x)]; a = col(z, f); b = np.array([x["шорт"]["168"] for x in z]); v = np.isfinite(a); r = spearmanr(a[v], b[v]) if v.sum() > 12 else (np.nan, np.nan); o.append("%+.2f (%.2f)" % (r[0], r[1]))
    print("   %-34s" % k, " | ".join(o))
print("\nпо полугодиям: n, сырой, против рынка, рывок, доля стопов")
h = lambda x: "%d-%d" % (Y(x), 1+(time.gmtime(x["t"]).tm_mon > 6))
for q in sorted({h(x) for x in E}): z = [x for x in E if h(x) == q]; print("   ", q, len(z), "%+.1f" % (100*np.mean([x["шорт"]["168"] for x in z])), "%+.1f" % (100*np.mean([x["шорт"]["168"]+x["рынок"]["168"][0] for x in z])), "%.0f" % (100*np.nanmedian(col(z, lambda x: x["рывок"]))), "%.0f%%" % (100*np.mean([x["макс"] >= .28 for x in z])))
for s in ("upbit", "bithumb"): print("  ", s, [(n[:9], len(z), "%+.1f" % (100*np.mean([x["шорт"]["168"] for x in z]))) for n, g in per.items() for z in [[x for x in E if g(x) and x["s"] == s]] if z])

print("\nсостав или сила: ячейки возраст × размах, доход 168 ч")
for n, g in per.items():
    o = []
    for la, a in (("моложе 90 дн", lambda x: KEY["возраст фьючерса, дн"](x) < 90), ("старше", lambda x: KEY["возраст фьючерса, дн"](x) >= 90)):
        for lb, b in (("тихая <9%", lambda x: x["s7"] < .09), ("прыгучая", lambda x: x["s7"] >= .09)): z = [x["шорт"]["168"] for x in E if g(x) and a(x) and b(x)]; o.append("%s, %s: %d, %+.1f%%" % (la, lb, len(z), 100*np.mean(z)) if z else "-")
    print("   %-22s" % n, " | ".join(o))
print("\nсписок закрытого времени:", [(x["s"][0], x["c"], time.strftime("%y-%m", time.gmtime(x["t"])), round(100*x["шорт"]["168"])) for x in E if Y(x) <= 2022])
print("\nс ноября 2025 (время 95 случаев):"); z = [x for x in E if x["t"] >= 1761955200]; e = np.array([x["шорт"]["168"] for x in z]); 
for lab, j in (("медианы", 0), ("среднего", 1)): m = np.array([x["рынок"]["168"][j] for x in z]); g = [W(x) for x in z]; print("   n %d, сырой %+.2f%% (t %.2f), против %s рынка %+.2f%% (t %.2f)" % (len(z), 100*e.mean(), ct(e, g), lab, 100*(e+m).mean(), ct(e+m, g)))
print("с защитой (лонг корзины рынка на ту же сумму, ещё 0,2%):"); 
for n, f in per.items():
    for H in ("96", "168"): z = [x for x in E if f(x) and x["шорт"][H] is not None]; v = np.array([x["шорт"][H]+x["рынок"][H][1]-.002 for x in z]); print("   %-22s %s ч: %+.2f%% (t %.2f)" % (n, H, 100*v.mean(), ct(v, [W(x) for x in z])))
z = E; m = np.array([-x["рынок"]["168"][1] for x in z]); e = np.array([x["шорт"]["168"] for x in z]); print("неделя рынка вниз: шорт %+.2f%% (n %d); неделя рынка вверх: %+.2f%% (n %d)" % (100*e[m > 0].mean(), (m > 0).sum(), 100*e[m <= 0].mean(), (m <= 0).sum()))
