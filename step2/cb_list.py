from lib import *
CB = "https://api.exchange.coinbase.com/products"
pr = sorted({x["base_currency"] for x in get(CB) if x["quote_currency"] == "USD"}); info = {x["baseAsset"] for x in get(f"{BN}/exchangeInfo")["symbols"] if x["quoteAsset"] == "USDT"}
iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)); now = int(time.time())
def cbk(c, g, a, b): time.sleep(.15); return [x for x in get(f"{CB}/{c}-USD/candles", granularity=g, start=iso(a), end=iso(b)) or [] if isinstance(x, list)]
def first(c):
    a = ts(2021,1,1)
    if cbk(c, 86400, a - 40*86400, a): return c, None                  # торговалась до 2021 года
    while a < now:
        k = cbk(c, 86400, a, min(now, a + 299*86400))
        if k:
            d = min(x[0] for x in k); h = cbk(c, 3600, d, d + 86400); return c, (min(x[0] for x in h) if h else None)
        a += 300*86400
    return c, None
F = [x for x in pmap(first, [c for c in pr if c in info], 4) if x and x[1]]; print("пар USD", len(pr), "| с датой начала торгов", len(F))
def bk(s, a, n): return {k[0]//1000: float(k[1]) for k in get(f"{BN}/klines", symbol=s, interval="1h", startTime=a*1000, limit=n) or []}
def ev(x):
    c, t = x; old = get(f"{BN}/klines", symbol=c+"USDT", interval="1d", startTime=0, limit=1)
    if not old or old[0][0]//1000 > t - 30*86400: return None
    p, b = bk(c+"USDT", t - 7*86400, 400), bk("BTCUSDT", t - 7*86400, 400); e = t + 3600; o = {"c": c, "t": t}
    if e not in p: return None
    for nm, u, v in (("7 дн до", t-7*86400, t-86400), ("сутки до", t-86400, t), ("первый час", t, e), ("24 ч", e, e+86400), ("72 ч", e, e+3*86400), ("168 ч", e, e+7*86400)):
        if u in p and v in p and u in b and v in b: o[nm] = p[v]/p[u] - b[v]/b[u]
    return o
E = [x for x in pmap(ev, F, 6) if x]; print("событий с историей Binance ≥ 30 дн:", len(E), day(min(x["t"] for x in E)), day(max(x["t"] for x in E)))
for nm in ("7 дн до", "сутки до", "первый час", "24 ч", "72 ч", "168 ч"):
    a = [(x[nm], x["t"]//604800, x["t"]) for x in E if nm in x]; r = np.array([q[0] for q in a]); h = np.array([q[2] for q in a]) >= np.median([q[2] for q in a])
    print("  %-11s n %d, монета против BTC %+.2f%% (медиана %+.2f%%), t по неделям %.2f, выросла в %.0f%%, половины %+.2f / %+.2f" % (nm, len(r), 100*r.mean(), 100*np.median(r), ct(r, [q[1] for q in a]), 100*(r > 0).mean(), 100*r[~h].mean(), 100*r[h].mean()))
out("cb_list", "events", E)
