"""Что доступно по опционам: Deribit (история сделок, индекс силы) и Gate (живой список)."""
from lib import *
for u, p in (("https://www.deribit.com/api/v2/public/get_volatility_index_data", dict(currency="BTC", start_timestamp=1622505600000, end_timestamp=1625097600000, resolution="1D")), ("https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time", dict(currency="BTC", kind="option", start_timestamp=1640332800000, end_timestamp=1640347200000, count=1000)), ("https://history.deribit.com/api/v2/public/get_instruments", dict(currency="BTC", kind="option", expired="true"))):
    try: r = S.get(u, params=p, timeout=60); print(u, r.status_code, r.text[:700])
    except Exception as e: print(u, repr(e)[:200])
U = get(f"{G}/options/underlyings"); print(U)
for x in U or []:
    n = x["name"]; T = get(f"{G}/options/tickers", underlying=n) or []; E = get(f"{G}/options/expirations", underlying=n); print(n, x.get("index_price"), "контрактов", len(T), "сроки", [time.strftime("%d.%m", time.gmtime(e)) for e in (E or [])[:12]], "с заявками", sum(float(t.get("bid1_price") or 0) > 0 and float(t.get("ask1_price") or 0) > 0 for t in T)); print("   ", T[len(T)//2] if T else "")
