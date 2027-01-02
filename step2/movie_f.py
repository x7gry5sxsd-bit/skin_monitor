"""Кино, часть 4б: часы, сутки рынка, премия по годам. Деревья без бури, только буря, всё вместе; часы суток и сутки рынка по годам. До ноября 2025. Аргумент: запуск кино"""
from movie_lib import *
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
D = load(sys.argv[1], "2022-01", "2025-11"); TR = D["M"] <= "2024-12"; VA = ~TR; rg = np.random.default_rng(7); t_ = time.time(); MED = np.nanmedian(D["S"][TR], 0); D["S"] = np.where(np.isfinite(D["S"]), D["S"], MED); W = .05
for a in range(0, len(D["C"]), 100000): np.nan_to_num(D["C"][a:a+100000], copy=False, posinf=0, neginf=0)
V = {k: (v[VA] if isinstance(v, np.ndarray) and len(v) == len(D["t"]) else v) for k, v in D.items()}; L, S_, _ = gross(D, W); Y = (L-S_)/2; del L, S_; CN, ST = D["CHN"], D["STN"]; USE = [i for i, n in enumerate(CN) if n != "от бури"]; AR = ("премия", "премия_ход", "позиции", "лонги", "рынок", "растут", "биткоин")
def snap(C, S, m):
    z = 31+m; C = C.astype(np.float32); o = [C[:, 13, z-1], C[:, 13, 30], C[:, 13, 26:z].max(1)-C[:, 13, z-1], C[:, 13, z-1]-C[:, 13, 26:z].min(1)]; n = ["буря"]*4
    for a, b in ((z-1, z), (z-3, z), (z-5, z), (31, z) if m else (30, 31), (26, 31), (1, 26)): o += list(C[:, USE, a:b].mean(2).T); n += ["до бури" if (a, b) == (1, 26) else "вокруг" if CN[i] in AR else "буря" for i in USE]
    n += ["буря" if q == "сторона" or q.startswith("сит") else "фон" for q in ST]+["буря"]; return np.column_stack(o+[S, np.full(len(S), m, np.float32)]).astype(np.float32), np.array(n)
yr = np.array([m[:4] for m in D["M"]]); hr = ((D["t"] % 86400)//3600).astype(int); mk = D["S"][:, ST.index("рынок1440")]; pr = D["C"][:, CN.index("премия"), 30].astype(np.float32); sg = D["S"][:, ST.index("размах5")]
def prof(lab, key, names):
    print(lab); P = {}
    for Yr in ("2022", "2023", "2024", "2025"):
        r = [tt(Y[(yr == Yr) & (key == k), 0], D["t"][(yr == Yr) & (key == k)]) for k in range(len(names))]; P[Yr] = np.array([a[0] for a in r]); print("  %s: " % Yr+" ".join("%s %+.2f" % (n, 100*a[0]) for n, a in zip(names, r)))
    k = list(P); print("  годы похожи друг на друга (связь рисунков): "+", ".join("%s–%s %.2f" % (a, b, np.corrcoef(np.nan_to_num(P[a]), np.nan_to_num(P[b]))[0, 1]) for i, a in enumerate(k) for b in k[i+1:]))
print("2. СРЕДНИЙ ОСТАТОК В ПОЛЬЗУ «ВВЕРХ» (до ±5%, до издержек), %, четверть часа — один случай"); prof("  по часам (UTC+8)", (hr+8) % 24, ["%02d" % h for h in range(24)]); prof("  по суткам рынка", np.digitize(mk, (-8, -4, -2, 0, 2, 4, 8)), ["<−8%", "−8…−4", "−4…−2", "−2…0", "0…2", "2…4", "4…8", ">8%"]); prof("  по премии к индексу", np.digitize(pr, (-.3, -.1, -.05, 0, .05, .1)), ["<−0,3%", "−0,3…−0,1", "−0,1…−0,05", "−0,05…0", "0…0,05", "0,05…0,1", ">0,1%"]); prof("  по размаху монеты", np.digitize(sg, np.quantile(sg, (.2, .4, .6, .8))), ["тихая", "2", "3", "4", "прыгучая"])
print("конец за %.0f с" % (time.time()-t_))
