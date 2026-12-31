"""Проба для разбора: почему акции на истории слишком хороши. Архив Gate и независимая запись Tardis за один день."""
import sys; sys.path.insert(0, "step2")
from lib import *
import subprocess
A = "https://download.gatedata.org/futures_usdt"; D = "/tmp/smp"; os.makedirs(D, exist_ok=True)
def sv(u, n):
    b = get(u, raw=True); print(n, len(b or b"")); b and open(f"{D}/{n}", "wb").write(b); return b
for m, d in (("202609", 1), ("202610", 1)):
    t0 = ts(int(m[:4]), int(m[4:]), d)
    for c in ("HIMS", "LRCX", "IONQ", "APP"):
        for h in range(24): sv(f"{A}/orderbooks/{m}/{c}_USDT-{m}{d:02d}{h:02d}.csv.gz", f"ob_{c}_{m}{d:02d}{h:02d}.csv.gz")
        b = get(f"{A}/trades/{m}/{c}_USDT-{m}.csv.gz", raw=True)
        if b: z = [l for l in gzip.decompress(b).decode().splitlines() if t0 <= float(l.split(",")[0]) < t0+86400]; open(f"{D}/tr_{c}_{m}{d:02d}.csv.gz", "wb").write(gzip.compress("\n".join(z).encode())); print(c, "сделок", len(z))
        for ty in ("quotes", "trades", "book_snapshot_5"): sv(f"https://datasets.tardis.dev/v1/gate-io-futures/{ty}/{m[:4]}/{m[4:]}/01/{c}_USDT.csv.gz", f"td_{ty}_{c}_{m}{d:02d}.csv.gz")
print(subprocess.run(f"git config user.name research-bot; git config user.email research-bot@users.noreply.github.com; git checkout -q --orphan smp && git rm -rfq . ; mkdir -p s && cp {D}/* s/ && git add s && git commit -qm sample2 && git push -f origin HEAD:claude/tmp-sample; git checkout -q -f claude/step2-causes; mkdir -p step2/out/net_sample2", shell=True, capture_output=True, text=True).stderr[-300:])
