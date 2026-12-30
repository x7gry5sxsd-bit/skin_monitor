"""И17. Журнал входов по данным самой Gate, ~170 дней."""
import sys; sys.path.insert(0, "step2")
from slib import ledger, rankdata
from lib import *
now = int(time.time())//3600*3600; A0 = now-178*86400; CT = {x["name"][:-5]: float(x["quanto_multiplier"] or 0) for x in contracts()}; cs = sorted(CT); N = (now-A0)//3600
def one(c):
    A = {k: np.full(N, np.nan) for k in ("oi", "tk", "lsr")}; a = A0
    while a < now:
        for x in get(f"{G}/futures/usdt/contract_stats", contract=c+"_USDT", interval="1h", limit=720, **{"from": a}) or []:
            j = (int(x["time"])-A0)//3600                          # строка T описывает час [T, T+1)
            if 0 <= j < N:
                A["oi"][j] = float(x.get("open_interest_usd") or 0); r = float(x.get("lsr_taker") or 0); A["tk"][j] = r/(1+r) if r > 0 else .5; A["lsr"][j] = float(x.get("lsr_account") or 0)
        a += 720*3600
    K = gcandles(c+"_USDT", "1h", A0, now); P = np.full((5, N), np.nan)
    for t, v in K.items():
        j = (t-A0)//3600
        if 0 <= j < N: P[:, j] = v
    f = np.zeros(N); a = A0
    while a < now:
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(now, a+30*86400)}) or []:
            j = (int(x["t"])+60)//3600-A0//3600-1
            if 0 <= j < N: f[j] += float(x["r"])
        a += 30*86400
    if np.isfinite(P[3]).sum() < 24*45 or np.isfinite(A["oi"]).sum() < 24*40: return None
    p = P[:4].mean(0); return c, P, ledger(p, P[3], P[4], A["tk"], A["oi"]/P[3]), f
R = [x for x in pmap(one, cs, 8) if x]; nm = [r[0] for r in R]; C = np.array([r[1][3] for r in R]); Qv = np.array([r[1][4] for r in R]); W = np.array([r[2] for r in R]); F = np.array([r[3] for r in R]); print("монет Gate", len(nm), "часов", N, "журнал есть у %.0f%% часов" % (100*np.isfinite(W[:, 7]).mean()))
lc = np.log(C); r1 = np.diff(lc, axis=1, prepend=np.nan); v2 = np.cumsum(np.nan_to_num(r1**2), 1); s7 = np.full_like(lc, np.nan); s7[:, 168:] = np.sqrt((v2[:, 168:]-v2[:, :-168])/168*24); q = np.cumsum(np.nan_to_num(Qv), 1); q24 = np.full_like(lc, np.nan); q24[:, 168:] = (q[:, 168:]-q[:, :-168])/7; cf = np.concatenate([np.zeros((len(nm), 1)), np.cumsum(F, 1)], 1); O = collections.defaultdict(list)
for t in range(24*31+(24-(A0//3600+1) % 24) % 24, N-26, 24):
    k = np.where(np.isfinite(W[:, 7, t]) & (q24[:, t] >= 1e6) & np.isfinite(lc[:, t]) & np.isfinite(lc[:, t+1]) & np.isfinite(lc[:, t+25]))[0]
    if len(k) < 60: continue
    m = len(k); sc = rankdata(rankdata(W[k, 7, t])+rankdata(s7[k, t]))/m; y = np.expm1(lc[k, t+25]-lc[k, t+1])-(cf[k, t+26]-cf[k, t+2]); e = y-np.median(y)
    for g, u in (("новички", sc > .9), ("старожилы", sc <= .1), ("верхняя треть", sc > 2/3), ("нижняя треть", sc <= 1/3)):
        for j in np.where(u)[0]: O[g].append((t, e[j], y[j], (t*3600+A0) >= ts(2026, 12, 1)))
print("=== И17. Gate ===")
for g, v in O.items():
    v = np.array(v, float)
    for lab, k in (("всё", np.ones(len(v), bool)), ("до декабря", v[:, 3] == 0), ("декабрь 2026, в проверке не был", v[:, 3] == 1)): b = (v[k, 1] < 0).astype(float); print("   %s, %s: n %d, дней %d, хуже рынка %.1f%% (t %.2f), медиана %+.2f%%, средний шорт %+.2f%%, взлётов ≥25%% %.1f%%" % (g, lab, k.sum(), len(set(v[k, 0])), 100*b.mean(), ct(b-.5, v[k, 0]), 100*np.median(v[k, 1]), -100*v[k, 2].mean()-.4, 100*(v[k, 2] >= .25).mean()))
