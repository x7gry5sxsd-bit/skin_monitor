"""Костёр, разведка 2: есть ли открытый архив умерших монет Upbit. Цен не смотрю, только наличие."""
from lib import *
for u, p in (("https://min-api.cryptocompare.com/data/v2/histohour", dict(fsym="HIFI", tsym="KRW", e="upbit", limit=5, toTs=1735689600)), ("https://min-api.cryptocompare.com/data/v2/histohour", dict(fsym="BTC", tsym="KRW", e="upbit", limit=5)), ("https://min-api.cryptocompare.com/data/v4/all/exchanges", dict(e="upbit")),
             ("https://data-api.coindesk.com/spot/v1/historical/hours", dict(market="upbit", instrument="HIFI-KRW", limit=5, to_ts=1735689600)), ("https://data-api.cryptocompare.com/spot/v1/historical/hours", dict(market="upbit", instrument="HIFI-KRW", limit=5, to_ts=1735689600)), ("https://data-api.coindesk.com/spot/v1/markets/instruments", dict(market="upbit", instrument_status="EXPIRED,RETIRED")),
             ("https://api.upbit.com/v1/candles/minutes/60", dict(market="KRW-HIFI", count=3, to="2025-01-01T00:00:00Z")), ("https://crix-api-cdn.upbit.com/v1/crix/candles/minutes/60", dict(code="CRIX.UPBIT.KRW-HIFI", count=3)), ("https://api.coinone.co.kr/public/v2/chart/KRW/HIFI", dict(interval="1h", timestamp=1735689600000)), ("https://api.coinpaprika.com/v1/exchanges/upbit/markets", {})):
    try: r = S.get(u, params=p, timeout=30); print(u.split("//")[1][:60], r.status_code, len(r.text), r.text[:500].replace("\n", " "))
    except Exception as e: print(u, repr(e)[:200])
    print()
