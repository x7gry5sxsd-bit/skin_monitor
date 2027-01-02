"""Костёр: «одна Корея горит 4 часа подряд» → вниз. Замечено на открытой половине, поэтому описание, не проверка: выходы, месяцы, дни роста, две биржи без повторов"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
G, kc, ix = grid(RK, RW); T = lambda t: G["T0"]+(t+1)*900; A = []
for s in ("upbit", "bithumb"):
    E, base = fires(G, s)
    for i, t in E:
        if kc[i] == "AVNT" or t+200 >= G["W"].shape[2]: continue
        m = moments(life(G, s, i, t, base))["горит 4ч"]; d = float(G[s]["k1"][i, t]-G[s]["w1"][i, t])
        if m >= 0: A.append((t+m, i, s, d, float(G[s]["pr"][i, t+m]), t))
A.sort(); L, B = {}, []
for a in A:
    if a[0]-L.get(a[1], -999) > 48: B.append(a); L[a[1]] = a[0]
t_ = np.array([T(a[0]) for a in B]); d = np.array([a[3] for a in B]); p = np.array([a[4] for a in B]); rg = np.random.default_rng(2); print("случаев без повторов", len(B))
def ex(i, a, tp, sl, H=96): return barrier(G, i, a, -1, tp, sl, H)[0]
RU = {"держать сутки": lambda i, a: hold(G, i, a, a+96, -1), "сутки, стоп 30%": lambda i, a: ex(i, a, .99, .30), "12/30": lambda i, a: ex(i, a, .12, .30), "20/40": lambda i, a: ex(i, a, .20, .40), "держать 3 суток": lambda i, a: hold(G, i, a, min(a+288, G["W"].shape[2]-1), -1)}
for w, g0 in (("одна Корея (обогнала ≥2 п.)", d >= .02), ("весь мир", d < .02), ("одна Корея и переплата сейчас ≥1%", (d >= .02) & (p >= .01)), ("переплата сейчас ≥3%", p >= .03)):
    print("\n", w, "всего", g0.sum(), "в месяц с 07.2025: %.1f" % ((g0 & (t_ >= CUT)).sum()/18))
    for n, f in RU.items():
        x = np.array([f(a[1], a[0]) if g else np.nan for a, g in zip(B, g0)]); print("   %-16s до 07.2025: %s\n   %16s с 07.2025:  %s" % (n, line("", x[t_ < CUT], t_[t_ < CUT]), "", line("", x[t_ >= CUT], t_[t_ >= CUT])))
        if n == "сутки, стоп 30%":
            mk = np.array([mkt(G, a[0]) for a in B]); print("      рынок за сутки:", "; ".join("%s n %d %+.2f%%" % (q, h.sum(), 100*np.nanmean(x[h])) for q, h in (("≤−3%", g0 & (mk <= -.03)), ("−3…0", g0 & (mk > -.03) & (mk <= 0)), ("0…+3", g0 & (mk > 0) & (mk < .03)), ("≥+3%", g0 & (mk >= .03))))); M = collections.defaultdict(list); [M[DAY(a)[:4]+("-1" if int(DAY(a)[5:7]) < 7 else "-2")].append(b) for a, b in zip(t_, x) if np.isfinite(b)]; print("      по полугодиям:", " ".join("%s:%+.1f(%d)" % (k, 100*np.mean(v), len(v)) for k, v in sorted(M.items())))
            r = []                                                                     # та же монета, тот же час суток, ±45 дней
            for a, g in zip(B, g0):
                if g and T(a[0]) >= CUT: r += [ex(a[1], int(a[0]+96*k), .99, .30) for k in rg.integers(-45, 46, 6) if k and 1000 < a[0]+96*k < G["W"].shape[2]-200]
            print("      случайный момент той же монеты с 07.2025: %+.2f%% (%d)" % (100*np.nanmean(r), len(r)))
