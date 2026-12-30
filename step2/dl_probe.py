"""Разведка источников сроков: какие каналы читаются, что и как часто в них пишут. Цен не смотрю."""
from lib import *
import re, collections
SINCE = ts(2024, 1, 1)
def tg(ch, since, cap=1500):
    o, bf = [], None
    for _ in range(cap):
        try: r = S.get(f"https://t.me/s/{ch}", params={"before": bf} if bf else None, timeout=30)
        except Exception: time.sleep(3); continue
        if r.status_code == 429: time.sleep(10); continue
        if r.status_code != 200: print(ch, "HTTP", r.status_code); break
        ids, old = [], False
        for b in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
            p = re.search(r'data-post="[^"/]+/(\d+)"', b); x = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', b, re.S); t = re.search(r'<time[^>]*datetime="([^"]+)"', b)
            if not p: continue
            ids.append(int(p.group(1)))
            if x and t: u = dt.datetime.fromisoformat(t.group(1).replace("Z", "+00:00")).timestamp(); o.append((u, re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", x.group(1))).replace("&amp;", "&")[:3000])); old |= u < since
        if not ids or old or min(ids) == bf: break
        bf = min(ids); time.sleep(.35)
    return sorted(set(o))
CH = ["binance_announcements", "OKXAnnouncements", "Bybit_Announcements", "BybitAnnouncements", "Kucoin_News", "KuCoin_Announcements", "Bitget_Announcements", "MEXC_Announcements", "MEXCOfficialNews", "GateioOfficialNews", "Gate_Announcement", "gateio_announcements", "HTXAnnouncements", "htxglobalofficial", "bithumb_official", "BithumbNotice", "BithumbExchangeOfficial", "upbit_news", "coinone_official", "Kraken_Announcements", "CoinbaseExchange", "crypto_com_exchange", "BingXAnnouncements"]
KEY = {"снятие": r"delist|removal of|remove .{0,40}(trading|pair)|거래지원 종료|cease trading", "маржа": r"margin", "залог": r"collateral", "тиры": r"leverage (&|and) margin tier|leverage and margin|risk limit|margin tier", "обмен": r"swap|redenominat|rebrand|migrat|contract upgrade|마이그레이션|리브랜딩",
       "займы": r"\bloan", "earn": r"simple earn|earn product|staking", "фьючерс": r"perpetual|futures", "ввод": r"(suspend|cease|discontinu|종료|중단).{0,60}(deposit|withdraw|입출금|입금)", "фандинг": r"funding (rate|interval)"}
RES = {}
for c in CH:
    P = tg(c, SINCE, 900 if c in ("binance_announcements", "upbit_news") else 700)
    if not P: print("—", c, "пусто"); continue
    n = {k: sum(bool(re.search(v, x, re.I | re.S)) for t, x in P) for k, v in KEY.items()}; print(f"{c}: {len(P)} постов {day(P[0][0])}…{day(P[-1][0])}", n, flush=True); RES[c] = P
def api(nm, f):
    try: r = f(); print(nm, "OK" if r else "нет", str(r)[:300])
    except Exception as e: print(nm, repr(e)[:150])
api("OKX", lambda: get("https://www.okx.com/api/v5/support/announcements", annType="announcements-delistings", page=1, tries=2))
api("Bybit", lambda: get("https://api.bybit.com/v5/announcements/index", locale="en-US", type="delistings", limit=50, tries=2))
api("KuCoin", lambda: get("https://api.kucoin.com/api/v3/announcements", annType="delistings", lang="en_US", pageSize=50, tries=2))
api("Bitget", lambda: get("https://api.bitget.com/api/v2/public/annoucements", language="en_US", annType="symbol_delisting", tries=2))
api("Bithumb", lambda: get("https://api.bithumb.com/v1/notices", count=20, tries=2))
api("MEXC", lambda: get("https://www.mexc.com/help/announce/api/en-US/section/360000679912/articles", tries=2))
api("Gate", lambda: S.get("https://www.gate.com/announcements/delisted", timeout=30).text[:200])
api("Binance", lambda: get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query", type=1, pageNo=1, pageSize=20, catalogId=161, tries=2))
api("Gate delisted futures", lambda: [ (x["name"], x.get("delisting_time")) for x in contracts() if x.get("in_delisting")])
json.dump(RES, gzip.open("step2/out/dl_probe/posts.json.gz", "wt"), ensure_ascii=False)
