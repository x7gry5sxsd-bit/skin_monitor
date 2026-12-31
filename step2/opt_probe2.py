from lib import *
a, b = 1640332800000, 1640354400000
for host in ("https://history.deribit.com/api/v2/public", "https://www.deribit.com/api/v2/public"):
    for m, p in (("get_last_trades_by_instrument_and_time", dict(instrument_name="BTC-31DEC21-50000-C", start_timestamp=a, end_timestamp=b, count=5)), ("get_last_trades_by_instrument", dict(instrument_name="BTC-31DEC21-50000-C", count=5)), ("get_last_trades_by_instrument", dict(instrument_name="BTC-31DEC21-50000-C", count=5, start_timestamp=a)), ("get_last_trades_by_currency_and_time", dict(currency="BTC", kind="option", start_timestamp=a, end_timestamp=b, count=5)), ("get_last_trades_by_currency", dict(currency="BTC", kind="option", start_timestamp=a, end_timestamp=b, count=5))):
        for old in (None, "true"):
            q = dict(p); 
            if old: q["include_old"] = old
            try: r = S.get(f"{host}/{m}", params=q, timeout=40); print(host[8:15], m, "old" if old else "", list(q)[-2:], r.status_code, r.text[:260])
            except Exception as e: print(m, repr(e)[:100])
