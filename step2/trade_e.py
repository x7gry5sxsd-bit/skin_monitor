"""Сводная таблица закрытого времени, счёт 100 $, дни толпы (гипотеза)."""
from trade_feat import *
from trade_c_lib import expo
import pickle
r = np.random.default_rng(11); out_ = {}
def pack(era, wv, need=True):
    D = load(era, (wv,)); D = cut(D, D.has) if need else D; z = dict(era=D.era, day=D.day, t0=D.t0, c=np.array(D.c), s7=D.s7, h=pnl(D, hold(D)), s25=stop(D, .25)[0]); 
    if need:
        F = flags(D); w = rule_a(F); z["a"] = pnl(D, w); k = np.where(w[:, 1:] < 1, 1, 0); z["ta"] = np.where((w[:, :] == 0).any(1), (w == 0).argmax(1), 288)*5
        M = pickle.load(open("step2/out/trade_c/m.pkl", "rb")) if wv == 6 else pickle.load(open("step2/out/trade_b/models.pkl", "rb"))[wv]; X, NX, NP = feats(D); n, m, q_ = X.shape
        mo, q2 = (M["цена и причина"][0], M["цена и причина"][1][0]) if wv == 6 else (M["цена и причина"][0], M["цена и причина"][2]); p = mo.predict(X.reshape(n*m, q_)).reshape(n, m); w2 = np.minimum.accumulate(np.where(p >= 0, 1, np.where(p >= min(q2, 0), .5, 0)), 1); Wb = np.ones((n, K), np.float32); Wb[:, 3:285] = np.repeat(w2, 3, 1); Wb[:, 285:] = w2[:, -1:]; z["b"] = pnl(D, Wb)
    else: z["a"] = z["b"] = np.full(D.n, np.nan); z["ta"] = np.full(D.n, 1440)
    return z
def month(Z, key, u, stake, cap=100., nb=4000):
    """месяц из 30 случайных дней: не больше cap/stake сделок сразу, без плеча"""
    days = np.unique(Z["day"]); L = {}
    for d in days:
        i = np.where((Z["day"] == d) & u)[0]; i = i[np.argsort(Z["t0"][i])][:int(cap/stake)]; L[d] = stake*np.nansum(Z[key][i])
    v = np.array([L[d] for d in days]); full = np.arange(days.min(), days.max()+1); v = np.concatenate([v, np.zeros(max(len(full)-len(days), 0))]); m = r.choice(v, (nb, 30)).sum(1); return np.median(m), np.quantile(m, .05), (m <= -cap).mean(), m.mean()
A = {}
for wv, L in ((6, ("n6", "o6", "y6")), (1, ("new", "old", "y22"))):
    zs = [pack(e, wv) for e in L]; Z = {k: np.concatenate([z[k] for z in zs]) for k in zs[0]}; A[wv] = Z; cl = ~np.isin(Z["era"], ("учёба", "выбор"))
    for lab, u in (("ЗАКРЫТОЕ всё вместе", cl), ("закрытое, июль–дек 2026", cl & (Z["t0"] >= F1)), ("2022–2024", cl & (Z["t0"] < F0-31536000)), ("все годы вместе", cl | True)):
        g = Z["day"][u]; print("\n== %s: %s" % (NAMES[wv], lab)); [print("  ", line(n, Z[k][u], g, Z["h"][u])) for k, n in (("h", "без выхода"), ("s25", "стоп 25%"), ("a", "выход по причине (А)"), ("b", "выход по причине, выученный (Б)"))]
        for k, n in (("h", "без выхода"), ("s25", "стоп 25%"), ("a", "по причине (А)")):
            print("     100 $: "+n+" | "+"; ".join("заявка %d $: обычно %+.0f, плохо %+.0f, счёт кончился в %.1f%%" % (s, *(x := month(Z, k, u, s))[:2], 100*x[2]) for s in (5, 10, 25)))
print("\n=== Дни толпы (гипотеза, всё уже видели): доля лонгов по рынку против своих прошлых 120 дней ===")
for wv, L in ((1, ("new", "old", "y22")), (6, ("n6", "o6", "y6"))):
    for era in L:
        Z = A[wv]; J = {"n6": "new", "o6": "old", "y6": "y22"}.get(era, era); m = json.load(gzip.open(f"step2/out/{JN[J]}/mk.json.gz")); T0_ = m["t"][0]; o = []
        for key in ("ls", "pr"):
            a = np.array(m[key], float); q = np.full(len(a), np.nan)
            for h in range(24*60, len(a)):
                w = a[max(0, h-24*120):h]; w = w[w != 0]; q[h] = (w < a[h]).mean() if len(w) > 200 else np.nan
            lo, hi = T0_, m["t"][-1]; u = (Z["t0"] > lo) & (Z["t0"] < hi); h = np.clip((Z["t0"]-T0_)//3600-1, 0, len(a)-1); v = np.where(u, q[h], np.nan); s = []
            for a_, b_ in ((0, 1/3), (1/3, 2/3), (2/3, 1.01)):
                x = u & (v >= a_) & (v < b_)
                if x.sum() > 20: s.append("%+.2f%% (t %.1f, n %d)" % (100*Z["h"][x].mean(), ct(Z["h"][x], Z["day"][x]), x.sum()))
            o.append(("толпа в лонге" if key == "ls" else "лонги платят")+": мало / средне / много "+" / ".join(s))
        print("  %s, %s | %s" % (NAMES[wv], era, " | ".join(o)))
