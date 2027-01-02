"""Шаг 1б: лонг рынка рядом с шортом. Сделки 12/30 и «одна Корея горит 4 часа». Аргументы: запуск_Кореи запуск_мира"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
G, kc, ix = grid(RK, RW); HT0 = G["T0"]; nm = {str(x): i for i, x in enumerate(G["names"])}; MID = 1761523200; HC = G["HC"]; CF = G["CF"]; BIG = "ETH SOL XRP DOGE BNB ADA LINK AVAX LTC SUI".split()
fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "y20"); z = np.load(glob.glob("y20/**/hour_y20.npz", recursive=True)[0]); n20 = {str(x): i for i, x in enumerate(z["names"])}; Z0 = int(z["T0"]); HZ = z["H"]; CZ = z["cf"]
def px(c, t):
    """цена часа в момент t (между часами — по прямой), фандинг накопленный"""
    if t-HT0 >= 7200: P, f, i, t0 = HC, CF, nm.get(c), HT0
    else: P, f, i, t0 = HZ, CZ, n20.get(c), Z0
    if i is None: return np.nan, 0.
    h = (t-t0)/3600; k = int(h); 
    if k < 1 or k >= P.shape[2]: return np.nan, 0.
    a, b = float(P[i, 3, k-1]), float(P[i, 3, k]); return a+(b-a)*(h-k), float(f[i, min(k, f.shape[1]-1)])
def leg(W, a, b):
    r = []
    for c in W:
        p, f = px(c, a); q, g = px(c, b)
        if np.isfinite(p) and np.isfinite(q): r.append(q/p-1-(g-f))
    return np.mean(r)-.0015 if r else np.nan
def day_mkt(a):
    h = (a-HT0)//3600-1
    return float(G["MK"][1, h]) if h >= 200 else np.nan
SETS = {"взлёт 12/30": [(e["c"], e["t"], e["t"]+60*e["мин"], e["итог"]) for e in json.load(open("step2/out/helm_a/ev.json")) if e["E"]]}; A = []
for s in ("upbit", "bithumb"):
    E, base = fires(G, s)
    for i, t in E:
        if kc[i] == "AVNT" or t+200 >= G["W"].shape[2] or float(G[s]["k1"][i, t]-G[s]["w1"][i, t]) < .02: continue
        m = moments(life(G, s, i, t, base))["горит 4ч"]
        if m >= 0: A.append((t+m, i))
A.sort(); L, B = {}, []
for t, i in A:
    if t-L.get(i, -999) > 48: L[i] = t; x, k, _ = barrier(G, i, t, -1, .12, .30); B.append((kc[i], HT0+(t+1)*900, HT0+(t+1+k)*900, x))
SETS["одна Корея 4 часа"] = B
def wk(x, t): d = collections.defaultdict(float); [d.__setitem__(b//604800, d[b//604800]+a) for a, b in zip(x, t)]; v = np.array(list(d.values())); return v.mean()/v.std(), v.min()
for n, S in SETS.items():
    S = [s for s in S if np.isfinite(s[3])]; a = np.array([s[1] for s in S]); r = np.array([s[3] for s in S]); H1 = np.array([leg(("BTC", "ETH"), s[1], s[2]) for s in S]); H2 = np.array([leg(BIG, s[1], s[2]) for s in S]); mk = np.array([day_mkt(t) for t in a]); print("\n###", n, len(S), "| лонг не посчитан у", int(np.isnan(H1).sum()), int(np.isnan(H2).sum()), "| связь шорта с рынком: биткоин+эфир %.2f, десять %.2f" % tuple(np.corrcoef(r[g := np.isfinite(h)], h[g])[0, 1] for h in (H1, H2)))
    for hn, g in (("до границы", a < (MID if "взлёт" in n else CUT)), ("после", a >= (MID if "взлёт" in n else CUT))):
        for vn, v in (("как есть", r), ("+ биткоин и эфир", r+np.nan_to_num(H1)), ("+ десять крупных", r+np.nan_to_num(H2)), ("+ десять ×1,5", r+1.5*np.nan_to_num(H2))):
            x = v[g]; t = a[g]; s_, w_ = wk(x, t); up = mk[g] >= .03; dn = mk[g] <= -.03; A5 = acct(x, t+86400); A10 = acct(x, t+86400, .10); print("  %-10s %-18s %s | ровность недели %.2f, худшая неделя %+.0f%% | день роста ≥3%%: %+.2f%% (%d), день падения: %+.2f%% | счёт 5%%: 100→%.0f, просадка %.0f%%; 10%%: →%.0f, %.0f%%" % (hn, vn, line("", x, t), s_, 100*w_, 100*np.nanmean(x[up]) if up.any() else 0, up.sum(), 100*np.nanmean(x[dn]) if dn.any() else 0, A5[0], A5[1], A10[0], A10[1]))
