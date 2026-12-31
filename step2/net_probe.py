"""Разведка для «тихого скальпа»: тариф, шаг цены, разница покупки и продажи сейчас, какие файлы стакана и сделок доступны. Стратегию не считает."""
import sys; sys.path.insert(0, "step2")
from lib import *
C = get(f"{G}/futures/usdt/contracts"); T = {x["contract"]: x for x in get(f"{G}/futures/usdt/tickers")}; print("контрактов", len(C), "пример", {k: v for k, v in C[0].items()})
R = []
for x in C:
    t = T.get(x["name"]) or {}; b, a, l = (float(t.get(k) or 0) for k in ("highest_bid", "lowest_ask", "last"))
    if not b or not a: continue
    m = (a+b)/2; q = float(x.get("quanto_multiplier") or 0); R.append(dict(c=x["name"][:-5], тип=x.get("contract_type") or "", спред=1e4*(a-b)/m, шаг=1e4*float(x["order_price_round"])/m, оборот=float(t.get("volume_24h_quote") or 0)/1e6, мин_дол=q*m*float(x.get("order_size_min") or 1), мейкер=x.get("maker_fee_rate"), тейкер=x.get("taker_fee_rate"), фандинг=x.get("funding_interval"), снимают=x.get("in_delisting"), статус=x.get("status"), др={k: x.get(k) for k in ("orders_limit", "enable_decimal", "market_order_slip_ratio", "launch_time")}))
out("net_probe", "contracts", R); print(collections.Counter((r["тип"], r["мейкер"], r["тейкер"]) for r in R).most_common(12))
sp = np.array([r["спред"] for r in R]); ob = np.array([r["оборот"] for r in R]); print("спред б.п. квантили", np.round(np.quantile(sp, [.05, .25, .5, .75, .9, .95]), 1)); 
for lo, hi in ((0, 3), (3, 6), (6, 10), (10, 20), (20, 50), (50, 999)): w = (sp >= lo) & (sp < hi); print(f"спред {lo}–{hi}: {w.sum()} шт, медиана оборота {np.median(ob[w]) if w.any() else 0:.2f} млн")
for r in sorted(R, key=lambda r: -r["спред"]*min(r["оборот"], 5))[:50]: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "др"})
def head(u):
    try: r = S.get(u, stream=True, timeout=60); n = r.headers.get("Content-Length"); s = r.status_code; r.close(); return s, int(n or 0)/1e6
    except Exception as e: return repr(e)[:60], 0
for ty in ("book_snapshot_5", "book_snapshot_25", "quotes", "trades", "incremental_book_L2", "derivative_ticker"):
    print(ty, {(y, m, c): head(f"https://datasets.tardis.dev/v1/gate-io-futures/{ty}/{y}/{m:02d}/01/{c}_USDT.csv.gz") for y, m in ((2025, 1), (2025, 10), (2026, 6), (2026, 12)) for c in ("BTC", "WIF", "ZIL")})
j = get("https://api.tardis.dev/v1/exchanges/gate-io-futures"); 
if j: s = j.get("datasets", {}).get("symbols") or []; print("Tardis: инструментов", len(s), s[:2]); json.dump(s, open("step2/out/net_probe/tardis.json", "w"))
for mo in ("202510", "202601", "202611", "202612"):
    print(mo, {c: head(f"https://download.gatedata.org/futures_usdt/trades/{mo}/{c}_USDT-{mo}.csv.gz") for c in ("BTC", "WIF", "ZIL", "XAU", "QQQ")}, head(f"https://download.gatedata.org/futures_usdt/orderbooks/{mo}/WIF_USDT-{mo}0100.csv.gz"))
b = get(f"{G}/futures/usdt/order_book", contract="ZIL_USDT", limit=5, with_id="true"); print(b); r0 = time.time(); srv = get(f"{G}/spot/time"); print("дорога туда-обратно", round(time.time()-r0, 3), srv)
r = S.get("https://datasets.tardis.dev/v1/gate-io-futures/quotes/2026/12/01/WIF_USDT.csv.gz", timeout=120); print(gzip.decompress(r.content)[:600] if r.status_code == 200 else r.status_code)
