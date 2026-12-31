"""Жив ли робот-метроном сейчас: последние сделки фьючерсов на акции и крипты с широким стаканом."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
import net as X
C = {x["name"]: x for x in get(f"{G}/futures/usdt/contracts")}; T = [t for t in get(f"{G}/futures/usdt/tickers") if t["contract"] in C and float(t.get("volume_24h_quote") or 0) >= 1e5 and float(t["highest_bid"] or 0) > 0]; 
def one(t):
    c = t["contract"]; R = {}; to = int(time.time())
    for k in range(6):
        z = get(f"{G}/futures/usdt/trades", contract=c, limit=1000, offset=1000*k) or []; [R.__setitem__(x["id"], (float(x["create_time_ms"]), float(x["size"]))) for x in z]
        if len(z) < 1000: break
    a = np.array(sorted(R.values())); b, k_ = float(t["highest_bid"]), float(t["lowest_ask"])
    if len(a) < 50: return None
    s = a[:, 0]/(1000 if a[0, 0] > 1e11 else 1); r = X.metronome(s); d = np.diff(s); p = collections.Counter(np.round(d[(np.abs(d-np.round(d)) < .01) & (d > .9)]).astype(int)).most_common(2); return c[:-5], C[c].get("contract_type") or "крипта", 2e4*(k_-b)/(k_+b), float(t["volume_24h_quote"])/1e6, len(a), (s[-1]-s[0])/3600, r.mean(), np.abs(a[r, 1]).sum()/np.abs(a[:, 1]).sum(), p
R = [r for r in pmap(one, T, 12) if r]; json.dump(R, open("step2/out/net_robot_now/r.json", "w"), default=float)
for lab, f in (("акции и прочее", lambda r: r[1] != "крипта"), ("крипта", lambda r: r[1] == "крипта")):
    for lo, hi in ((0, 5), (5, 10), (10, 20), (20, 999)):
        z = [r for r in R if f(r) and lo <= r[2] < hi]
        if z: print(f"{lab}, ширина {lo}–{hi}: рынков {len(z)}, метроном (доля сделок > 30%) у {sum(r[6] > .3 for r in z)}, середина доли сделок {np.median([r[6] for r in z]):.0%}, доли объёма {np.median([r[7] for r in z]):.0%}")
print("больше всего:"); [print("  ", r[0], r[1], f"ширина {r[2]:.0f} б.п., {r[3]:.2f} млн $, сделок {r[4]} за {r[5]:.1f} ч, метроном {r[6]:.0%} сделок, {r[7]:.0%} объёма, шаг {r[8]}") for r in sorted(R, key=lambda r: -r[6])[:40]]
for c in ("BOT", "LRCX", "HIMS", "IONQ", "NOW", "TER", "APP", "SNOW", "HYUNDAI", "XIAOMI"): [print("  сейчас", r[0], f"ширина {r[2]:.0f}, {r[3]:.2f} млн $, метроном {r[6]:.0%}") for r in R if r[0] == c]
