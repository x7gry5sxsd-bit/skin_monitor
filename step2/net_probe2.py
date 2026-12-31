"""Архив стаканов Gate: устройство файла, какие месяцы, сходится ли с Tardis."""
import sys; sys.path.insert(0, "step2")
from lib import *
A = "https://download.gatedata.org/futures_usdt"
def head(u):
    try: r = S.get(u, stream=True, timeout=60); n = r.headers.get("Content-Length"); s = r.status_code; r.close(); return s if s != 200 else round(int(n or 0)/1e6, 3)
    except Exception as e: return repr(e)[:60]
for mo in ("202401", "202408", "202501", "202506", "202509", "202510", "202511", "202512", "202601", "202602", "202603", "202604", "202605", "202606", "202607", "202608", "202609", "202610", "202611", "202612"):
    print(mo, "стакан", {f"{c} {d}": head(f"{A}/orderbooks/{mo}/{c}_USDT-{mo}{d}.csv.gz") for c in ("WIF", "XAU", "ZIL") for d in ("0100", "1013", "2820")}, "сделки", {c: head(f"{A}/trades/{mo}/{c}_USDT-{mo}.csv.gz") for c in ("WIF", "XAU")})
print({u: head(f"{A}/{u}") for u in ("trades/202612/WIF_USDT-20261201.csv.gz", "trades/202612/WIF_USDT-2026120100.csv.gz", "trades/202611/WIF_USDT-20261101.csv.gz", "candlesticks_1m/202611/WIF_USDT-202611.csv.gz", "candlesticks_10s/202610/WIF_USDT-202610.csv.gz", "bookticker/202610/WIF_USDT-2026100100.csv.gz", "funding_applies/202610/WIF_USDT-202610.csv.gz", "funding_updates/202610/WIF_USDT-202610.csv.gz")})
b = gzip.decompress(get(f"{A}/orderbooks/202510/WIF_USDT-2025101021.csv.gz", raw=True)).decode().splitlines(); print("строк", len(b)); print("\n".join(b[:12])); 
R = [l.split(",") for l in b]; print(collections.Counter(r[1] for r in R)); i = next(i for i, r in enumerate(R) if r[1] != "set"); print("первая не set:", i); print("\n".join(b[i:i+40])); print("\n".join(b[-5:]))
t = gzip.decompress(get(f"{A}/trades/202510/WIF_USDT-202510.csv.gz", raw=True)).decode().splitlines(); print("сделки:", len(t)); h0 = ts(2025, 10, 10, 21); z = [l for l in t if h0 <= float(l.split(",")[0]) < h0+3600]; print(len(z)); print("\n".join(z[:12]))
x = gzip.decompress(get(f"{A}/orderbooks/202610/WIF_USDT-2026100100.csv.gz", raw=True)).decode().splitlines(); print(len(x)); print("\n".join(x[:4])); j = next(i for i, l in enumerate(x) if ",set," not in l); print("\n".join(x[j:j+15]))
q = gzip.decompress(get("https://datasets.tardis.dev/v1/gate-io-futures/quotes/2026/10/01/WIF_USDT.csv.gz", raw=True)).decode().splitlines(); print("Tardis\n" + "\n".join(q[:12])); q = gzip.decompress(get("https://datasets.tardis.dev/v1/gate-io-futures/trades/2026/10/01/WIF_USDT.csv.gz", raw=True)).decode().splitlines(); print("\n".join(q[:5]))
