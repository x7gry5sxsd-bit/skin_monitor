"""Проба сырых файлов для сборки симулятора: кладу во временную ветку claude/tmp-sample (потом удалю)."""
import sys; sys.path.insert(0, "step2")
from lib import *
import subprocess
A = "https://download.gatedata.org/futures_usdt"; D = "/tmp/smp"; os.makedirs(D, exist_ok=True)
def sv(u, n):
    b = get(f"{A}/{u}", raw=True); print(n, len(b or b"")); b and open(f"{D}/{n}", "wb").write(b); return b
for c in ("WIF", "WLFI", "PIEVERSE", "SOXL"):
    for h in range(0, 24): sv(f"orderbooks/202609/{c}_USDT-20260916{h:02d}.csv.gz", f"ob_{c}_20260916{h:02d}.csv.gz")
    b = get(f"{A}/trades/202609/{c}_USDT-202609.csv.gz", raw=True); t0 = ts(2026, 9, 16)
    if b: z = [l for l in gzip.decompress(b).decode().splitlines() if t0 <= float(l.split(",")[0]) < t0+86400]; open(f"{D}/tr_{c}.csv.gz", "wb").write(gzip.compress("\n".join(z).encode())); print(c, "сделок", len(z))
    for m in ("202608", "202609"): sv(f"candlesticks_1m/{m}/{c}_USDT-{m}.csv.gz", f"c1_{c}_{m}.csv.gz")
    sv(f"funding_applies/202609/{c}_USDT-202609.csv.gz", f"fa_{c}.csv.gz")
b = get("https://datasets.tardis.dev/v1/gate-io-futures/quotes/2026/09/01/WIF_USDT.csv.gz", raw=True); open(f"{D}/tq_WIF.csv.gz", "wb").write(b)
for h in range(0, 24): sv(f"orderbooks/202609/WIF_USDT-20260901{h:02d}.csv.gz", f"ob_WIF_20260901{h:02d}.csv.gz")
print(subprocess.run(f"git config user.name research-bot; git config user.email research-bot@users.noreply.github.com; git checkout -q --orphan smp && git rm -rfq . ; mkdir -p s && cp {D}/* s/ && git add s && git commit -qm sample && git push -f origin HEAD:claude/tmp-sample; git checkout -q -f claude/step2-causes; mkdir -p step2/out/net_sample", shell=True, capture_output=True, text=True).stderr[-500:])
