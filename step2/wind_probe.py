"""Какие внешние рынки торгуются на криптобиржах, с какого дня и насколько живые. Только открытые данные."""
from lib import *
V = "https://data.binance.vision/data/futures/um"; L = "QQQ SPY DIA IWM TQQQ SOXL EWJ EWY XAU XAG XPT XPD COPPER CL BZ NATGAS TSLA NVDA AAPL MSFT AMZN META GOOGL AMD INTC MU SNDK COIN MSTR HOOD CRCL PLTR BMNR MARA SPCX PAXG XAUT".split()
def one(c):
    o = []
    for m in [f"2025-{k:02d}" for k in range(10, 13)]+[f"2026-{k:02d}" for k in range(1, 12)]:
        b = get(f"{V}/monthly/klines/{c}USDT/1d/{c}USDT-1d-{m}.zip", raw=True, tries=2)
        if not b: continue
        f = zipfile.ZipFile(io.BytesIO(b)); x = [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines() if l[0].isdigit()]; o.append((m, x[0][0], sum(float(r[7]) for r in x)/len(x)/1e6, sum(float(r[8]) for r in x)/len(x)/1e3, len(x)))
    return c, o
print("BINANCE: монета, с какого дня, млн $ в день и тысяч сделок в день по месяцам")
for r in pmap(one, L, 10):
    if r and r[1]: c, o = r; print(c, time.strftime("%Y-%m-%d", time.gmtime(int(o[0][1])/1e3)), " ".join(f"{m[2:]}:{a:.0f}/{n:.0f}" for m, _, a, n, d in o))
print("\nGATE сейчас:"); T = {x["contract"]: x for x in get(f"{G}/futures/usdt/tickers")}; Z = [x for x in get(f"{G}/futures/usdt/contracts") if x.get("contract_type")]; Z = sorted(Z, key=lambda x: -float(T.get(x["name"], {}).get("volume_24h_quote") or 0))
print(len(Z), " ".join(f"{x['name'][:-5]}[{x['contract_type']}] {float(T[x['name']]['volume_24h_quote'])/1e6:.0f}M {1e4*(float(T[x['name']]['lowest_ask'])/float(T[x['name']]['highest_bid'])-1):.1f}bp |" for x in Z[:70] if x["name"] in T and float(T[x["name"]].get("highest_bid") or 0) > 0)); print({k: Z[0][k] for k in Z[0] if k in ("contract_type", "status", "trading_hours", "market_status", "in_delisting", "type")})
r = get("https://www.okx.com/api/v5/public/instruments", instType="SWAP") or {}; I = r.get("data") or []; print("\nOKX не крипта:", {str(x.get("instCategory")): sum(y.get("instCategory") == x.get("instCategory") for y in I) for x in I}, [x["instId"] for x in I if str(x.get("instCategory", "1")) != "1"][:80])
try: h = S.post("https://api.hyperliquid.xyz/info", json={"type": "metaAndAssetCtxs", "dex": "xyz"}, timeout=20).json(); print("\nHYPERLIQUID xyz:", " ".join(f"{u['name']} {float(c['dayNtlVlm'])/1e6:.0f}M |" for u, c in sorted(zip(h[0]["universe"], h[1]), key=lambda z: -float(z[1]["dayNtlVlm"]))[:40]))
except Exception as e: print(repr(e)[:200])
