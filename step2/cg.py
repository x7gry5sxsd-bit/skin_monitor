"""Нынешние капитализация и доля в обращении (CoinGecko, открыто). Один снимок."""
from lib import *
o = {}
for p in range(1, 9):
    for k in range(6):
        r = S.get("https://api.coingecko.com/api/v3/coins/markets", params=dict(vs_currency="usd", order="market_cap_desc", per_page=250, page=p), timeout=40)
        if r.status_code == 200: break
        print(p, r.status_code); time.sleep(30)
    if r.status_code != 200: break
    for x in r.json():
        s = x["symbol"].upper()
        if s not in o and x.get("market_cap"): o[s] = {"id": x["id"], "mc": x["market_cap"], "circ": x.get("circulating_supply"), "tot": x.get("total_supply") or x.get("max_supply"), "px": x["current_price"]}
    time.sleep(15)
print("монет", len(o)); json.dump(o, open("step2/out/cg/cg.json", "w"))
