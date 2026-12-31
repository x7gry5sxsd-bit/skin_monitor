"""Когда жил робот-метроном: первое число каждого месяца по независимой записи Tardis, и по дням октября из архива Gate."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
import net as X
CR = ["ETH", "SOL", "ADA", "DOGE", "WIF", "TRUMP", "ZIL", "PIEVERSE", "WLFI", "ARB", "FIL", "AXS"]; TS = ["HIMS", "LRCX", "APP", "IONQ", "XIAOMI", "HYUNDAI", "NOW", "BABA", "ASML", "UBER", "MSFT", "QCOM"]
def one(a):
    y, m, c = a; b = get(f"https://datasets.tardis.dev/v1/gate-io-futures/trades/{y}/{m:02d}/01/{c}_USDT.csv.gz", raw=True, tries=3)
    if not b: return None
    L = [l.split(",") for l in gzip.decompress(b).decode().splitlines()[1:]]
    if len(L) < 200: return None
    t = np.array([int(l[2]) for l in L])/1e6; q = np.array([float(l[6])*float(l[7]) for l in L]); o = np.argsort(t, kind="stable"); r = X.metronome(t[o]); return y, m, c, len(t), r.mean(), q[o][r].sum()/q.sum()
R = [x for x in pmap(one, [(y, m, c) for y in (2024, 2025, 2026) for m in range(1, 13) for c in CR+TS], 12) if x]; json.dump(R, open("step2/out/net_robot_when/r.json", "w"), default=float)
for y in (2024, 2025, 2026):
    for m in range(1, 13):
        z = [r for r in R if r[:2] == (y, m)]; a, b = [r for r in z if r[2] in CR], [r for r in z if r[2] in TS]
        if z: print(f"{y}-{m:02d}-01: крипта {len(a)}: метроном {np.median([r[4] for r in a]) if a else 0:.0%} сделок, {np.median([r[5] for r in a]) if a else 0:.0%} объёма, сделок {np.median([r[3] for r in a]) if a else 0:.0f}"+(f" | акции {len(b)}: {np.median([r[4] for r in b]):.0%} сделок, {np.median([r[5] for r in b]):.0%} объёма, сделок {np.median([r[3] for r in b]):.0f}" if b else ""), [(r[2], round(r[4], 2)) for r in z][:24], flush=True)
