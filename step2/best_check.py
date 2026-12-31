import numpy as np, time, math, sys, json
D = {a: np.load(f"step2/out/btwo_{a}/ev.npz") for a in ("20", "22", "old", "new")}; NM = {a: d["имена"] for a, d in D.items()}
def load(name):
    ks = [k.split("|")[1] for k in D["new"].files if k.startswith(name+"|")]; o = {k: np.concatenate([d[f"{name}|{k}"].astype(float) for d in D.values()]) for k in ks}; o["имя"] = np.concatenate([NM[a][d[f"{name}|монета"]] for a, d in D.items()]); o["y"] = np.array([time.gmtime(int(t)*3600).tm_year for t in o["час"]]); return o
def cl(x, t):
    b = (t//24).astype(int); u, j = np.unique(b, return_inverse=True); m = x.mean(); s = np.bincount(j, x-m); k = len(u); return m, m/(math.sqrt((s*s).sum()*k/(k-1))/len(x)) if k > 3 else float("nan")
A4, A1 = load("вверх4"), load("вверх1")
RULE = {"Д1 взлёт на пределе": (A4, A4["ход1"] >= math.log(1.09)), "Д2 взлёт без покупателей": (A4, A4["покупки"] <= 0), "Д3 рывок в 8 ходов": (A1, A1["рывок_z"] >= 8), "Д1 и Д2 вместе (рассказ)": (A4, (A4["ход1"] >= math.log(1.09)) & (A4["покупки"] <= 0)), "любой взлёт за 4 часа (для сравнения)": (A4, A4["R24"] == A4["R24"])}
def stop(E, w=.25, slip=.02): h = np.expm1(E["макс24"]) >= w; return np.where(h, -(w+slip), -E["R24"])
if __name__ == "__main__":
    for n, (E, m) in RULE.items():
        m = m & np.isfinite(E["R24"]) & np.isfinite(E["M24"]); print("\n"+n); e, r, st, t, y = -(E["R24"]-E["M24"]), -E["R24"], stop(E), E["час"], E["y"]
        for lab, q in (("поиск 23–25", (y >= 2023) & (y <= 2025)), ("2020–2021", y <= 2021), ("2022", y == 2022), ("2026", y == 2026), ("ПРОВЕРКА", (y <= 2022) | (y == 2026)), ("всё", y > 0)):
            k = m & q
            if k.sum() < 8: print("   %-12s мало %d" % (lab, k.sum())); continue
            a, ta = cl(e[k], t[k]); b, tb = cl(r[k]-.004, t[k]); c, tc = cl(st[k]-.004, t[k]); print("   %-12s n %4d, суток %4d | против рынка %+.2f%% (t %.1f), верно %.0f%%, с защитой остаётся %+.2f%% | в долларах %+.2f%% (t %.1f), верно %.0f%%, худший %+.0f%% | со стопом 25%%: %+.2f%% (t %.1f), стопов %.0f%%" % (lab, k.sum(), len(np.unique(t[k]//24)), 100*a, ta, 100*(e[k] > 0).mean(), 100*(a-.008), 100*b, tb, 100*(r[k] > 0).mean(), 100*r[k].min(), 100*c, tc, 100*(np.expm1(E["макс24"][k]) >= .25).mean()))
