import re
from lib import *
src = open("step2/barrier.py").read(); exec(src[src.index("def tg("):src.index("SINCE = ")])
SINCE = ts(2025, 6, 1)
for ch in ("CoinbaseAssets", "coinbaseassets_news", "CoinbaseMarkets", "coinbase_listing", "coinbaselisting", "TreeNewsFeed", "BWEnews", "news_crypto", "cryptolistings", "NewListingsFeed", "listingspy_feed", "cointelegraph", "WuBlockchainEng", "wublockchainenglish", "binancekillers", "theblockbeats", "ForesightNews", "PANewsLab"):
    r = S.get(f"https://t.me/s/{ch}", timeout=30); n = r.text.count("tgme_widget_message_wrap"); t = re.findall(r'datetime="([^"]+)"', r.text); c = len(re.findall(r"(?i)coinbase", r.text)); print(ch, r.status_code, "постов", n, "последний", t[-1] if t else None, "Coinbase", c)
for u in ("https://status.exchange.coinbase.com/api/v2/incidents.json", "https://status.coinbase.com/api/v2/incidents.json", "https://status.exchange.coinbase.com/api/v2/scheduled-maintenances.json", "https://status.coinbase.com/history.rss", "https://www.coinbase.com/blog/rss", "https://help.coinbase.com/en/exchange/changelog"):
    try: r = S.get(u, timeout=30); print(u, r.status_code, len(r.text), re.sub(r"\s+", " ", r.text)[:500]); print("   листинг:", len(re.findall(r"(?i)(listing|launch|will be available|trading will begin|roadmap)", r.text)), re.findall(r"(?i)[^\"<>]{0,60}(?:new asset|asset listing|trading will begin|roadmap)[^\"<>]{0,80}", r.text)[:5])
    except Exception as e: print(u, repr(e)[:100])
