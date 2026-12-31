from lib import *
R = {}
for c in ("BTC", "ETH"):
    o = {}; t = ts(2021, 3, 1)
    while t < ts(2026, 12, 28):
        d = get("https://www.deribit.com/api/v2/public/get_volatility_index_data", currency=c, start_timestamp=t*1000, end_timestamp=(t+30*86400)*1000, resolution="3600"); [o.__setitem__(int(x[0])//1000, x[4]) for x in ((d or {}).get("result") or {}).get("data", [])]; t += 30*86400
    R[c] = {k: v for k, v in o.items() if k % 86400 == 7*3600}; print(c, len(o), len(R[c]))      # закрытие часа 07:00 = 08:00 UTC
json.dump(R, open("step2/out/edge_dvol/dvol.json", "w"))
