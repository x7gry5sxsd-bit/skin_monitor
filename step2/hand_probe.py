from lib import *
def show(n, f):
    t = time.time()
    try: r = f(); print("==", n, "%.1f с" % (time.time()-t), str(r)[:1500], flush=True)
    except Exception as e: print("==", n, "ошибка", repr(e)[:200], flush=True)
def raw(u, **k):
    r = S.get(u, timeout=40, **k); return r.status_code, len(r.content), r.headers.get("content-type"), r.text[:900] if "gzip" not in str(r.headers.get("content-type")) and len(r.content) < 3e6 else r.content[:30]
def post(b): r = S.post("https://api.hyperliquid.xyz/info", json=b, timeout=40); return r.status_code, len(r.content), r.text[:1200]
A = "https://download.gatedata.org/futures_usdt/trades"
for u in (f"{A}/202612/PROVE_USDT-202612.csv.gz", f"{A}/20261229/PROVE_USDT-20261229.csv.gz", f"{A}/202611/PROVE_USDT-202611.csv.gz"): show(u, lambda: raw(u))
b = get(f"{A}/202611/PROVE_USDT-202611.csv.gz", raw=True)
if b: L = gzip.decompress(b).decode().splitlines(); print(len(L), L[:12], L[-3:])
t0 = ts(2026, 12, 10); show("Gate API история", lambda: [len(get(f"{G}/futures/usdt/trades", contract="PROVE_USDT", limit=1000, **{"from": t0, "to": t0+3600}) or []), (get(f"{G}/futures/usdt/trades", contract="PROVE_USDT", limit=1000, **{"from": t0, "to": t0+3600}) or [])[:3]])
show("Gate стакан архив", lambda: raw("https://download.gatedata.org/futures_usdt/orderbooks/202611/2026111500/PROVE_USDT-2026111500.csv.gz"))
for u in ("https://api.hypurrscan.io/twap/*", "https://api.hypurrscan.io/twap/active", "https://api.hypurrscan.io/openapi.json"): show(u, lambda: raw(u))
show("HL meta", lambda: post({"type": "metaAndAssetCtxs"})); show("HL recentTrades", lambda: post({"type": "recentTrades", "coin": "HYPE"}))
r = S.post("https://api.hyperliquid.xyz/info", json={"type": "recentTrades", "coin": "HYPE"}, timeout=30).json(); us = [u for x in r for u in x.get("users", [])]; print("участников видно", len(set(us)))
if us: show("HL twap участника", lambda: post({"type": "userTwapSliceFills", "user": us[0]})); show("HL история twap", lambda: post({"type": "twapHistory", "user": us[0]}))
show("OKX архив", lambda: raw("https://www.okx.com/cdn/okex/traderecords/aggtrades/daily/20261215/DOGE-USDT-SWAP-aggtrades-2026-12-15.zip"))
show("OKX архив 2", lambda: raw("https://static.okx.com/cdn/okex/traderecords/trades/daily/20261215/DOGE-USDT-SWAP-trades-2026-12-15.zip"))
show("Binance архив вчера", lambda: raw("https://data.binance.vision/data/futures/um/daily/aggTrades/PROVEUSDT/PROVEUSDT-aggTrades-2026-12-30.zip", stream=False)[:3])
show("Binance спот данные", lambda: raw("https://data-api.binance.vision/api/v3/aggTrades?symbol=DOGEUSDT&limit=3"))
