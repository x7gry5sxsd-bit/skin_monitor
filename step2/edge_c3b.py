"""С3 на закрытом времени: DVOL минус поправка, Блэк — Шоулз, 1 пункт силы издержек."""
src = open("step2/edge_c3.py").read(); a = src.index("from scipy.stats"); exec(src[:src.index("R = [x for x in R if x[\"iv\"]]")])
from math import erf
D = {c: {int(k): v for k, v in d.items()} for c, d in json.load(open("step2/out/edge_dvol/dvol.json")).items()}; N_ = lambda x: .5*(1+erf(x/math.sqrt(2)))
q = [x for x in R if x["iv"] and (x["t"]-3600) in D[x["cur"]]]; d = {c: float(np.median([D[c][x["t"]-3600]/100-x["iv"] for x in q if x["cur"] == c])) for c in D}; print("поправка: DVOL минус сила настоящих недельных сделок", d, "связь", np.corrcoef([D[x["cur"]][x["t"]-3600] for x in q], [x["iv"] for x in q])[0, 1].round(2))
def strad(iv, T=7/365): v = max(iv, .05)*math.sqrt(T); return 2*(2*N_(v/2)-1)
for x in R:
    k = x["t"]-3600; x["iv2"] = D[x["cur"]][k]/100-d[x["cur"]] if k in D[x["cur"]] else None
    if x["iv2"]: m = abs(x["S1"]/x["S0"]-1); fee = 2*(.0003+.00015); x["sell2"] = strad(x["iv2"]-.01)-m-fee; x["buy2"] = m-strad(x["iv2"]+.01)-fee
q = [x for x in R if x["iv2"] and "продажа" in x]; print("замена против настоящих сделок 2024–2026: продавать %+.2f%% и %+.2f%%, связь %.2f" % (100*np.mean([x["sell2"] for x in q]), 100*np.mean([x["продажа"] for x in q]), np.corrcoef([x["sell2"] for x in q], [x["продажа"] for x in q])[0, 1]))
def sh(nm, v, g): v = np.array(v); print("     %-26s n %d, %+.2f%% за неделю (t %.2f), верно %.0f%%, худшая %+.1f%%, среднее/разброс %.2f" % (nm, len(v), 100*v.mean(), ct(v, g), 100*(v > 0).mean(), 100*v.min(), v.mean()/v.std()))
C0 = 1732233600
for n, f_ in (("закрытые 03.2021–11.2024", lambda x: x["t"] < C0), ("2021", lambda x: Y(x) == 2021), ("2022", lambda x: Y(x) == 2022), ("2023", lambda x: Y(x) == 2023), ("2024 до 22.11", lambda x: Y(x) == 2024 and x["t"] < C0), ("2025", lambda x: Y(x) == 2025), ("2026", lambda x: Y(x) == 2026)):
    z = [x for x in R if x["iv2"] and f_(x)]; g = [x["t"] for x in z]; print(n, "| цена силы %.0f%%, случилось %.0f%%, прогноз %.0f%%; цена выше случившегося в %.0f%%" % (100*np.median([x["iv2"] for x in z]), 100*np.median([x["rvf"] for x in z]), 100*np.median([x["f"] for x in z]), 100*np.mean([x["iv2"] > x["rvf"] for x in z])))
    a = np.array([x["sell2"] for x in z]); b = np.array([x["sell2"] if x["iv2"] > x["f"] else x["buy2"] for x in z]); sh("всегда продавать", a, g); sh("С3: по прогнозу", b, g); print("       лучше на %+.2f%% (t %.2f), покупок %.0f%%" % (100*(b-a).mean(), ct(b-a, g), 100*np.mean([x["iv2"] <= x["f"] for x in z])))
from scipy.stats import spearmanr
z = [x for x in R if x["iv2"] and x["t"] < C0]; print("связь с будущей силой на закрытых: опцион %.2f, прогноз %.2f" % (spearmanr([x["iv2"] for x in z], [x["rvf"] for x in z])[0], spearmanr([x["f"] for x in z], [x["rvf"] for x in z])[0]))
