"""Новостные каналы Telegram (открытые веб-страницы). Только сбор, цен нет."""
from lib import *
import re
src = open("step2/dl_probe.py").read(); exec(src[src.index("def tg("):src.index("CH = [")])
CH = ["TreeNewsFeed", "BWEnews", "NewListingsFeed", "WuBlockchain", "wublockchainenglish", "cointelegraph", "theblockbeats", "PANewsLab", "decryptnews", "CoinDeskGlobal", "coindesk", "whale_alert_io", "lookonchain", "lookonchainchannel", "news_crypto", "unfolded", "infinityhedge", "tier10k", "DbNewswire", "crypto_headlines", "forklog", "incrypted", "bitsmedia", "cryptonews_official", "watcherguru", "WatcherGuru"]
def one(c):
    try: P = tg(c, ts(2025, 1, 1), 1500)
    except Exception as e: print(c, repr(e)[:100]); return c, []
    if P: print(c, len(P), day(P[0][0]), day(P[-1][0]), "с тикером $", sum(bool(re.search(r"\$[A-Z]{2,10}\b", x[1])) for x in P), flush=True)
    else: print(c, "пусто", flush=True)
    return c, P
with ThreadPoolExecutor(4) as ex: R = dict(ex.map(one, CH))
json.dump({c: [(int(t), x[:600]) for t, x in P] for c, P in R.items() if P}, gzip.open("step2/out/news_get/news.json.gz", "wt"), ensure_ascii=False)
