"""Что доступно: статистика Gate по 5 минут вглубь, стакан Binance в архиве, замена каналов Telegram без ключей"""
import requests, time, json, io, zipfile; S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; now = int(time.time())
def g(u, **p):
    t = time.time()
    try: r = S.get(u, params=p, timeout=20); return r, time.time()-t
    except Exception as e: return None, repr(e)[:150]
for iv in ("5m", "15m", "1h"):
    for d in (1, 3, 8, 31, 91, 181, 366):
        r, t = g("https://api.gateio.ws/api/v4/futures/usdt/contract_stats", contract="DOGE_USDT", interval=iv, limit=100, **{"from": now-d*86400}); x = r.json() if r is not None and r.status_code == 200 else None; print("Gate stats", iv, d, "сут:", r.status_code if r is not None else t, len(x) if x else None, time.strftime("%d.%m.%y %H:%M", time.gmtime(x[0]["time"])) if x else "", time.strftime("%d.%m.%y %H:%M", time.gmtime(x[-1]["time"])) if x else "")
print(json.dumps(x[-1] if x else None)); r, _ = g("https://api.gateio.ws/api/v4/futures/usdt/contract_stats", contract="DOGE_USDT", interval="5m", limit=3); print("свежая", r.text[:900], now)
for d in (1, 30, 200): r, _ = g("https://api.gateio.ws/api/v4/futures/usdt/candlesticks", contract="DOGE_USDT", interval="1m", **{"from": now-d*86400, "to": now-d*86400+3600}); print("Gate 1m", d, r.status_code, r.text[:150])
r, _ = g("https://api.gateio.ws/api/v4/futures/usdt/liq_orders", contract="DOGE_USDT", limit=5); print("ликвидации Gate", r.status_code, r.text[:500])
B = "https://data.binance.vision/data/futures/um/"
for p in ("daily/bookDepth/DOGEUSDT/DOGEUSDT-bookDepth-2026-12-30.zip", "daily/bookDepth/DOGEUSDT/DOGEUSDT-bookDepth-2023-03-01.zip", "daily/metrics/DOGEUSDT/DOGEUSDT-metrics-2026-12-30.zip", "daily/klines/DOGEUSDT/1m/DOGEUSDT-1m-2026-12-30.zip", "daily/klines/DOGEUSDT/1m/DOGEUSDT-1m-2026-12-31.zip", "monthly/klines/DOGEUSDT/1m/DOGEUSDT-1m-2026-12.zip", "daily/premiumIndexKlines/DOGEUSDT/1m/DOGEUSDT-1m-2026-12-30.zip", "daily/liquidationSnapshot/DOGEUSDT/DOGEUSDT-liquidationSnapshot-2024-01-01.zip"):
    r, t = g(B+p); print(p, r.status_code, len(r.content), "%.1f с" % t if isinstance(t, float) else t)
    if r.status_code == 200: z = zipfile.ZipFile(io.BytesIO(r.content)); print("   ", z.read(z.namelist()[0]).decode().split("\n")[:14])
print("\nЗАМЕНА TELEGRAM")
for n, u, p in (("Upbit рынки", "https://api.upbit.com/v1/market/all", dict(isDetails="true")), ("Upbit рынки sg", "https://sg-api.upbit.com/v1/market/all", dict(isDetails="true")), ("Bybit объявления", "https://api.bybit.com/v5/announcements/index", dict(locale="en-US", limit=5)), ("OKX объявления", "https://www.okx.com/api/v5/support/announcements", {}), ("Bitget объявления", "https://api.bitget.com/api/v2/public/annoucements", dict(language="en_US")), ("KuCoin объявления", "https://api.kucoin.com/api/v3/announcements", dict(currentPage=1, pageSize=5)), ("Gate объявления", "https://api.gateio.ws/api/v4/announcements", {}), ("Binance фьючерсы список", "https://fapi.binance.com/fapi/v1/exchangeInfo", {}), ("Binance спот список (открытые данные)", "https://data-api.binance.vision/api/v3/exchangeInfo", dict(symbol="BTCUSDT")), ("Binance расписание снятий", "https://api.binance.com/sapi/v1/spot/delist-schedule", {}), ("Bithumb рынки", "https://api.bithumb.com/v1/market/all", dict(isDetails="true")), ("RSS CoinTelegraph", "https://cointelegraph.com/rss", {}), ("RSS CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", {}), ("RSS Decrypt", "https://decrypt.co/feed", {}), ("RSS TheBlock", "https://www.theblock.co/rss.xml", {}), ("RSS CryptoSlate", "https://cryptoslate.com/feed/", {}), ("RSS BitcoinMagazine", "https://bitcoinmagazine.com/feed", {}), ("RSS NewsBTC", "https://www.newsbtc.com/feed/", {}), ("RSS BeInCrypto", "https://beincrypto.com/feed/", {}), ("RSS CryptoPotato", "https://cryptopotato.com/feed/", {}), ("RSS Forklog", "https://forklog.com/feed", {}), ("RSS UToday", "https://u.today/rss", {}), ("Upbit RSS", "https://upbit.com/service_center/notice", {})):
    r, t = g(u, **p)
    if r is None: print(n, t); continue
    print(n, r.status_code, len(r.content), "%.1f с" % t, r.headers.get("content-type", "")[:30], "|", r.text[:330].replace("\n", " "))
print("конец")
