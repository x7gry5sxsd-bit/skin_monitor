"""Костёр: ячейка «одна Корея, а переплаты нет» на ранней половине — что это? Поздняя закрыта"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
G, kc, ix = grid(RK, RW); T = lambda t: G["T0"]+(t+1)*900; W = G["W"][:, 2]
for s in ("upbit", "bithumb"):
    E, base = fires(G, s); R = []
    for i, t in E:
        if kc[i] == "AVNT" or T(t) >= CUT-2*86400: continue
        k1, w1, p = float(G[s]["k1"][i, t]), float(G[s]["w1"][i, t]), float(G[s]["pr"][i, t])
        if k1-w1 >= .02: R.append((i, t, k1, w1, p, float(G[s]["pr"][i, t-4]), float(G[s]["pr"][i, t-16]), float(W[i, t]/W[i, t-16]-1) if np.isfinite(W[i, t-16]) else np.nan, float(W[i, t]/W[i, t-96]-1) if np.isfinite(W[i, t-96]) else np.nan, int(np.isfinite(W[i, t-4:t+1]).sum()), hold(G, i, t, t+4, 1), hold(G, i, t, t+16, 1), hold(G, i, t, t+96, 1)))
    Q = [r for r in R if r[4] < .01]; print("\n", s, "одна Корея", len(R), "без переплаты", len(Q)); [print("  %s %-8s Корея %+.1f%% мир %+.1f%% | переплата %+.1f, час назад %+.1f, 4 часа назад %+.1f | мир за 4ч %+.1f, сутки %+.1f, баров %d | дальше 1ч %+.1f 4ч %+.1f 24ч %+.1f" % (time.strftime("%Y-%m-%d %H:%M", time.gmtime(T(r[1]))), kc[r[0]], *(100*a for a in r[2:9]), r[9], *(100*a for a in r[10:]))) for r in Q]
    x = np.array([r[12] for r in R]); t_ = np.array([T(r[1]) for r in R]); d = np.array([r[5] for r in R]); p = np.array([r[4] for r in R])
    for nm, g in (("до часа была скидка ≤−1%", d <= -.01), ("до часа была скидка ≤−2%", d <= -.02), ("до часа около нуля", np.abs(d) < .01), ("до часа уже переплата ≥1%", d >= .01), ("переплата сейчас 1–3%", (p >= .01) & (p < .03)), ("3–6%", (p >= .03) & (p < .06)), ("≥6%", p >= .06)): print("   %-28s %s" % (nm, line("", x[g], t_[g])))
