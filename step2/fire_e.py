"""Костёр: правило живого «корейского пампа» xupbit (вход через час, 72 часа, стоп 20%, без тейка) на пяти годах. Правило чужое и не меняется, это сверка"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
G, kc, ix = grid(RK, RW); ALL = "все" in sys.argv; Q7 = G["Q7"]; G["OK"] = (np.isfinite(G["HC"][:, 3]) & (Q7 > 2e5) & (np.cumsum(np.isfinite(G["HC"][:, 3]), 1) >= 336)) if ALL else G["OK"]; T = lambda t: G["T0"]+(t+1)*900; A = []
for s in ("upbit", "bithumb"):
    for i, t in fires(G, s)[0]:
        if kc[i] != "AVNT" and t+4+290 < G["W"].shape[2] and float(G[s]["k1"][i, t]-G[s]["w1"][i, t]) >= .02: A.append((t+4, i))
A.sort(); L, B = {}, []
for a in A:
    if a[0]-L.get(a[1], -999) >= 96: B.append(a); L[a[1]] = a[0]
t_ = np.array([T(a) for a, _ in B]); rg = np.random.default_rng(3); x = np.array([barrier(G, i, a, -1, .99, .20, 288)[0] for a, i in B]); H = {}
print("костров «одна Корея»", len(B), "с оборотом Binance от 3 млн $ в сутки; шорт 72 часа, стоп 20%, 0,4% и фандинг вычтены")
for nm, g in (("до 07.2025", t_ < CUT), ("07.2025–06.2026", (t_ >= CUT) & (t_ < 1782864000)), ("с 07.2026 (на этом времени правило нашли)", t_ >= 1782864000)):
    r = [barrier(G, i, int(a+96*k), -1, .99, .20, 288)[0] for (a, i), q in zip(B, g) if q for k in rg.integers(-45, 46, 4) if k and 1000 < a+96*k < G["W"].shape[2]-300]; print("  %-44s %s | случайный момент той же монеты %+.2f%%" % (nm, line("", x[g], t_[g]), 100*np.nanmean(r)))
q7 = np.array([float(Q7[G["bix"][i], (a+1)//4-1]) for a, i in B])
for lo, hi in ((0, 1e6), (1e6, 3e6), (3e6, 1e7), (1e7, 5e7), (5e7, 1e12)):
    g = (q7 >= lo) & (q7 < hi); print("  оборот Binance %.0f–%.0f млн $: до 07.2026 %s | с 07.2026 %s" % (lo/1e6, min(hi, 1e9)/1e6, line("", x[g & (t_ < 1782864000)], t_[g & (t_ < 1782864000)]), line("", x[g & (t_ >= 1782864000)], t_[g & (t_ >= 1782864000)])))
M = collections.defaultdict(list); [M[DAY(a)[:4]+("-1" if int(DAY(a)[5:7]) < 7 else "-2")].append(b) for a, b in zip(t_, x) if np.isfinite(b)]; print("  по полугодиям:", " ".join("%s:%+.1f(%d)" % (k, 100*np.mean(v), len(v)) for k, v in sorted(M.items())))
