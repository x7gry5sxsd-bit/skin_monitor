"""Насколько быстро видны новости в открытых источниках без ключей: первая встреча минус время публикации"""
import requests, time, re, collections, statistics, email.utils, sys, xml.etree.ElementTree as ET, datetime as dt
from concurrent.futures import ThreadPoolExecutor
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; END = time.time()+float(sys.argv[1])*3600; SEEN = {}; LAG = collections.defaultdict(list); ER = collections.Counter(); UP = {}
RSS = {"cointelegraph": "https://cointelegraph.com/rss", "coindesk": "https://www.coindesk.com/arc/outboundfeeds/rss/", "decrypt": "https://decrypt.co/feed", "theblock": "https://www.theblock.co/rss.xml", "cryptoslate": "https://cryptoslate.com/feed/", "newsbtc": "https://www.newsbtc.com/feed/", "beincrypto": "https://beincrypto.com/feed/", "cryptopotato": "https://cryptopotato.com/feed/", "forklog": "https://forklog.com/feed", "utoday": "https://u.today/rss"}
def add(src, k, ts):
    n = time.time(); first = src not in SEEN; SEEN.setdefault(src, {})
    if k in SEEN[src]: return
    SEEN[src][k] = n
    if not first and ts and 0 <= n-ts < 7200: LAG[src].append(n-ts)
def rss(a):
    n, u = a
    try:
        r = S.get(u, timeout=20); t = r.content; L = []
        for i in ET.fromstring(t[t.find(b"<"):]).iter("item"):
            p = i.findtext("pubDate"); ts = email.utils.parsedate_to_datetime(p).timestamp() if p else None; L.append((i.findtext("title"), ts))
        return n, L
    except Exception as e: ER[n+" "+type(e).__name__] += 1; return n, None
def put(n, L):
    if L is None: return
    first = n not in SEEN; SEEN.setdefault(n, {})
    for k, ts in L:
        if k not in SEEN[n]:
            SEEN[n][k] = time.time()
            if not first and ts and 0 <= time.time()-ts < 7200: LAG[n].append(time.time()-ts)
k = 0
with ThreadPoolExecutor(10) as ex:
    while time.time() < END:
        t0 = time.time()
        for n, L in ex.map(rss, RSS.items()): put(n, L)
        for _ in range(3):
            for n, u, p, g in (("OKX объявления", "https://www.okx.com/api/v5/support/announcements", {}, lambda d: [(x["url"], int(x["pTime"])/1e3) for b in d["data"] for x in b["details"]]), ("Bitget объявления", "https://api.bitget.com/api/v2/public/annoucements", dict(language="en_US"), lambda d: [(x["annId"], int(x.get("cTime") or x.get("createdTime"))/1e3) for x in d["data"]]), ("KuCoin объявления", "https://api.kucoin.com/api/v3/announcements", dict(currentPage=1, pageSize=20), lambda d: [(x["annId"], int(x.get("cTime") or 0)/1e3) for x in d["data"]["items"]])):
                try: put(n, g(S.get(u, params=p, timeout=15).json()))
                except Exception as e: ER[n+" "+type(e).__name__] += 1
            try:
                M = {x["market"]: x["market_event"]["warning"] for x in S.get("https://api.upbit.com/v1/market/all", params=dict(isDetails="true"), timeout=15).json()}
                if UP:
                    for m in set(M)-set(UP): print(time.strftime("%H:%M:%S", time.gmtime()), "Upbit новый рынок", m, flush=True)
                    for m in set(UP)-set(M): print(time.strftime("%H:%M:%S", time.gmtime()), "Upbit снят", m, flush=True)
                    for m in M:
                        if m in UP and UP[m] != M[m]: print(time.strftime("%H:%M:%S", time.gmtime()), "Upbit пометка", m, M[m], flush=True)
                UP = M
            except Exception as e: ER["Upbit "+type(e).__name__] += 1
            time.sleep(max(0, 20-(time.time()-t0) % 20))
for n in sorted(LAG, key=lambda n: statistics.median(LAG[n])): v = sorted(LAG[n]); print("%-20s новых %3d, задержка: медиана %.0f с, быстрейшая %.0f с, худшая %.0f с" % (n, len(v), statistics.median(v), v[0], v[-1]))
print("молчали:", [n for n in SEEN if n not in LAG]); print("ошибки", dict(ER)); print("Upbit рынков", len(UP), "конец")
