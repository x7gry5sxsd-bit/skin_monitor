"""Костёр: проверка цифр владельца по AVNT 02.01.2027. Пример, не проверка: в расчёты не входит"""
from lib import *
now = int(time.time())//900*900; A = now-10*86400; U = "https://api.upbit.com/v1"; K = {}; to = now
while to > A:
    d = get(f"{U}/candles/minutes/15", market="KRW-AVNT", count=200, to=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(to))); 
    for x in d: K[int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())] = (x["trade_price"], x["candle_acc_trade_price"])
    to = min(K); time.sleep(.2)
B = get(f"{U}/candles/minutes/15", market="KRW-BTC", count=200); fx = B[0]["trade_price"]/float(get(f"{G}/futures/usdt/tickers", contract="BTC_USDT")[0]["last"]); g = {int(x["t"]): (float(x["c"]), float(x["sum"])) for x in get(f"{G}/futures/usdt/candlesticks", contract="AVNT_USDT", interval="15m", **{"from": now-4*86400, "to": now})}; L = lambda t: time.strftime("%d.%m %H:%M", time.gmtime(t+8*3600)); h0 = 1798851600
v = lambda a, b: sum(K[t][1] for t in range(a, b, 900) if t in K)
print("вон за доллар", round(fx, 1)); base = v(h0-7*86400, h0)/168; print("обычный час Upbit за прошлую неделю: %.0f тыс. $" % (base/fx/1e3))
for h in range(h0-6*3600, now, 3600):
    a, b = K.get(h-900), K.get(h+2700); p, q = g.get(h-900), g.get(h+2700); print("час с %s UTC+8: оборот Upbit %6.0f тыс. $ = ×%.1f | цена в вонах %+.1f%% | Gate %+.1f%%, оборот %5.0f тыс. $ | переплата %+.1f%%" % (L(h), v(h, h+3600)/fx/1e3, v(h, h+3600)/base, 100*(b[0]/a[0]-1) if a and b else 0, 100*(q[0]/p[0]-1) if p and q else 0, sum(g[t][1] for t in range(h, h+3600, 900) if t in g)/1e3, 100*(b[0]/fx/q[0]-1) if b and q else 0))
day_ = lambda a: v(a, a+86400); print("сутки Upbit (с 08:00 UTC+8): вчера ×%.1f к среднему прошлой недели, сегодня с 08:00 ×%.1f" % (day_(h0-3600-86400)/base/24, v(h0-3600, now)/base/((now-h0+3600)/3600)))
r = get(f"{U}/market/all", isDetails="true"); print("метки Upbit сейчас у AVNT:", [x["market_event"] for x in r if x["market"] == "KRW-AVNT"])
