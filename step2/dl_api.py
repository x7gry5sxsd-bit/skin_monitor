"""Разведка: официальные списки объявлений бирж и первые страницы каналов. Цен не смотрю."""
from lib import *
import re, collections
R = {}
def save(n, L): R[n] = L; print(n, len(L), "записей", (day(min(x[0] for x in L)), day(max(x[0] for x in L))) if L else "", "| пример:", L[0][1][:140] if L else "", flush=True)
def pages(nm, f, mx=60):
    o = []
    for p in range(1, mx+1):
        try: r = f(p)
        except Exception as e: print(nm, "стр", p, repr(e)[:160]); break
        if not r: break
        o += r; time.sleep(.3)
        if min(x[0] for x in r) < ts(2024, 6, 1): break
    save(nm, o)
def j(u, **p):
    r = S.get(u, params=p, timeout=30)
    if r.status_code != 200: print(u, "HTTP", r.status_code, r.text[:120]); return None
    return r.json()
for t in ("announcements-delistings", "announcements-others", "announcements-trading-updates", "announcements-deposit-withdrawal-suspension-resumption"):
    pages("okx|"+t, lambda p: [(int(x["pTime"])/1000, x["title"], x["url"]) for d in (j("https://www.okx.com/api/v5/support/announcements", annType=t, page=p) or {}).get("data", []) for x in d["details"]])
for t in ("delistings", "maintenance_updates", "product_updates"):
    pages("bybit|"+t, lambda p: [(x["dateTimestamp"]/1000, x["title"]+" || "+x.get("description", ""), x["url"], x.get("startDateTimestamp"), x.get("endDateTimestamp")) for x in ((j("https://api.bybit.com/v5/announcements/index", locale="en-US", type=t, limit=50, page=p) or {}).get("result") or {}).get("list", [])], 40)
for t in ("delistings", "maintenance-updates", "futures-announcements"):
    pages("kucoin|"+t, lambda p: [(x["cTime"]/1000, x["annTitle"]+" || "+(x.get("annDesc") or ""), x["annUrl"]) for x in ((j("https://api.kucoin.com/api/v3/announcements", annType=t, lang="en_US", pageSize=50, currentPage=p, startTime=1717200000000) or {}).get("data") or {}).get("items", [])], 60)
pages("bithumb|notices", lambda p: [(dt.datetime.fromisoformat(x["published_at"].replace(" ", "T")+("" if "+" in x["published_at"] else "+09:00")).timestamp(), x["title"], x.get("pc_url", "")) for x in (j("https://api.bithumb.com/v1/notices", page=p, count=20) or [])], 5)
pages("bitget|symbol_delisting", lambda p: [(int(x["cTime"])/1000, x["annTitle"], x["annUrl"]) for x in (j("https://api.bitget.com/api/v2/public/annoucements", language="en_US", annType="symbol_delisting") or {}).get("data", [])], 1)
pages("binance|cms161", lambda p: [(x["releaseDate"]/1000, x["title"], x["code"]) for c in ((j("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query", type=1, pageNo=p, pageSize=50, catalogId=161) or {}).get("data") or {}).get("catalogs", []) for x in c["articles"]], 30)
d = j(f"{G}/futures/usdt/contracts") or []; dl = [(x["name"], x.get("delisting_time"), x.get("delisted_time")) for x in d if x.get("in_delisting") or x.get("delisting_time")]; print("Gate фьючерсы в снятии", len(dl), dl[:20])
a = "https://download.gatedata.org/futures_usdt/candlesticks_1h/202606/"; print("архив список", S.get(a, timeout=20).status_code)
for u in ("https://api.gateio.ws/api/v4/spot/currency_pairs",): z = get(u) or []; q = [x for x in z if int(x.get("delisting_time") or 0) > 0]; print("Gate спот с датой снятия", len(q), [(x["id"], day(int(x["delisting_time"]))) for x in q[:15]])
i = get("https://api.bybit.com/v5/market/instruments-info", category="linear", limit=1000, status="Closed", tries=2); z = ((i or {}).get("result") or {}).get("list", []); print("Bybit закрытые фьючерсы", len(z), [(x["symbol"], x.get("deliveryTime")) for x in z[:5]])
b = get("https://fapi.binance.com/fapi/v1/exchangeInfo", tries=2); print("Binance fapi", bool(b))
for c in ("binance_announcements", "OKXAnnouncements", "Bybit_Announcements", "Kucoin_News", "KuCoin_Announcements", "Bitget_Announcements", "MEXC_Announcements", "MEXCofficialNews", "GateioOfficialNews", "GateAnnouncements", "gate_announcements", "HTXAnnouncements", "bithumb_official", "BithumbNotice", "Bithumb_Announcement", "upbit_news", "coinone_official", "BinanceFuturesAnnouncements"):
    try:
        r = S.get(f"https://t.me/s/{c}", timeout=20); t = re.findall(r'datetime="([^"]+)"', r.text); x = re.findall(r'data-post="[^"/]+/(\d+)"', r.text); print("tg", c, r.status_code, len(x), "id", x[-1:] , t[-1:], flush=True)
    except Exception as e: print("tg", c, repr(e)[:100])
json.dump(R, gzip.open("step2/out/dl_api/ann.json.gz", "wt"), ensure_ascii=False)
