"""Проба: где сохранились заголовки прошлых лет"""
from lib import *
def t(u, **p):
    try: r = S.get(u, params=p, timeout=40); print(u.split("/")[2], r.status_code, len(r.content), r.text[:700].replace("\n", " ")); return r
    except Exception as e: print(u, repr(e)[:150])
D = "https://api.gdeltproject.org/api/v2/doc/doc"
t(D, query='"solana" crypto sourcelang:english', mode="artlist", format="json", maxrecords=8, startdatetime="20221101000000", enddatetime="20221105000000", sort="hybridrel"); time.sleep(7)
t(D, query='(bitcoin OR crypto) sourcelang:english', mode="artlist", format="json", maxrecords=12, startdatetime="20240301000000", enddatetime="20240302000000", sort="hybridrel"); time.sleep(7)
t("https://news.google.com/robots.txt"); t("https://cointelegraph.com/robots.txt"); t("https://www.coindesk.com/robots.txt"); t("https://decrypt.co/robots.txt"); t("https://decrypt.co/sitemap.xml"); t("https://cointelegraph.com/sitemap.xml"); t("https://www.coindesk.com/sitemap.xml"); t("https://www.theblock.co/sitemap.xml"); t("https://u.today/sitemap.xml"); t("https://cryptopotato.com/sitemap_index.xml"); t("https://www.newsbtc.com/sitemap_index.xml"); t("https://bitcoinist.com/sitemap_index.xml"); t("https://ambcrypto.com/sitemap_index.xml"); t("https://beincrypto.com/sitemap_index.xml")
