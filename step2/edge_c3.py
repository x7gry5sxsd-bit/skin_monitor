"""С3: сила против её цены. Прогноз обучен на 2025–2026, проверка — закрытые 2021–2024."""
import json, math, numpy as np, time
R = [x for x in json.load(open("step2/out/edge_opt/rows.json")) if x.get("rv7") and x.get("rv30") and x.get("rvf") and x.get("rv1")]; Y = lambda x: time.gmtime(x["t"]).tm_year
def ct(x, g):
    x = np.asarray(x, float); d = {}; m = x.mean(); k = len(set(g))
    if k < 4: return float("nan")
    for a, b in zip(x-m, g): d[b] = d.get(b, 0)+a
    return m/(math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(x))
X = lambda x: [1, math.log(x["rv1"]), math.log(x["rv7"]), math.log(x["rv30"])]; tr = [x for x in R if Y(x) >= 2025]; b = np.linalg.lstsq(np.array([X(x) for x in tr]), np.array([math.log(x["rvf"]) for x in tr]), rcond=None)[0]; se = np.std([math.log(x["rvf"])-np.dot(X(x), b) for x in tr]); print("прогноз силы: веса", b.round(2), "разброс", se.round(2)); f = lambda x: math.exp(np.dot(X(x), b))
for x in R: x["f"] = f(x); x["iv"] = np.mean([x[k] for k in ("iv_продажа", "iv_покупка") if k in x]) if ("iv_продажа" in x or "iv_покупка" in x) else None
R = [x for x in R if x["iv"]]; per = {"закрытые 2021–2024": lambda y: y < 2025, "2021": lambda y: y == 2021, "2022": lambda y: y == 2022, "2023": lambda y: y == 2023, "2024": lambda y: y == 2024, "2025": lambda y: y == 2025, "2026": lambda y: y == 2026}
def sh(nm, v, g): v = np.array(v); print("     %-26s n %d, %+.2f%% за неделю (t %.2f), верно %.0f%%, худшая %+.1f%%, среднее/разброс %.2f" % (nm, len(v), 100*v.mean(), ct(v, g), 100*(v > 0).mean(), 100*v.min(), v.mean()/v.std()) if len(v) > 5 else "     %s мало %d" % (nm, len(v)))
for n, q in per.items():
    z = [x for x in R if q(Y(x))]
    if not z: continue
    print(n, "недель", len(z), "| подразумеваемая %.0f%%, случилась %.0f%%, прогноз %.0f%%; подразумеваемая выше случившейся в %.0f%%" % (100*np.median([x["iv"] for x in z]), 100*np.median([x["rvf"] for x in z]), 100*np.median([x["f"] for x in z]), 100*np.mean([x["iv"] > x["rvf"] for x in z])))
    a = [x for x in z if "продажа" in x]; sh("всегда продавать", [x["продажа"] for x in a], [x["t"] for x in a]); a = [x for x in z if "покупка" in x]; sh("всегда покупать", [x["покупка"] for x in a], [x["t"] for x in a])
    r = [(x["продажа"] if x["iv"] > x["f"] else x["покупка"], x["t"], x["iv"] > x["f"], x.get("продажа")) for x in z if ("продажа" if x["iv"] > x["f"] else "покупка") in x]; sh("С3: по прогнозу", [a[0] for a in r], [a[1] for a in r]); d = [(a[0]-a[3], a[1]) for a in r if a[3] is not None and not a[2]]; print("       продаж %d, покупок %d; покупка вместо продажи %+.2f%% (n %d)" % (sum(a[2] for a in r), sum(not a[2] for a in r), 100*np.mean([a[0] for a in d]) if d else 0, len(d)))
    dd = [(a[0]-a[3], a[1]) for a in r if a[3] is not None]; print("       лучше, чем всегда продавать, на %+.2f%% (t %.2f)" % (100*np.mean([a[0] for a in dd]), ct([a[0] for a in dd], [a[1] for a in dd])))
for c in ("BTC", "ETH"): z = [x for x in R if x["cur"] == c and "продажа" in x and Y(x) < 2025]; sh(c+" закрытые, продавать", [x["продажа"] for x in z], [x["t"] for x in z])
from scipy.stats import spearmanr
print("знает ли цена силы больше нас: связь с будущей силой — опцион %.2f, наш прогноз %.2f (2021–2024)" % (spearmanr([x["iv"] for x in R if Y(x) < 2025], [x["rvf"] for x in R if Y(x) < 2025])[0], spearmanr([x["f"] for x in R if Y(x) < 2025], [x["rvf"] for x in R if Y(x) < 2025])[0]))
w = sorted([x for x in R if "продажа" in x], key=lambda x: x["продажа"])[:6]; print("худшие недели продавца:", [(x["cur"], time.strftime("%d.%m.%y", time.gmtime(x["t"])), round(100*x["продажа"], 1)) for x in w])
