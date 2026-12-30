from lib import *
B = json.load(open("step2/out/mind2/bursts.json")); C = json.load(open("step2/out/mind2/bursts_ctl.json")); rng = np.random.default_rng(0); C = [C[i] for i in rng.permutation(len(C))[:300]]; A = "https://download.gatedata.org/futures_usdt/candlesticks_5m"; memo = {}
okx = {x["instId"].split("-")[0] for x in get("https://www.okx.com/api/v5/public/instruments", instType="SWAP")["data"] if x["instId"].endswith("-USDT-SWAP")}; bn = {x["baseAsset"] for x in get(f"{BN}/exchangeInfo")["symbols"] if x["quoteAsset"] == "USDT"}; up = {m["market"][4:] for m in get("https://api.upbit.com/v1/market/all") if m["market"].startswith("KRW-")}; bt = {m["market"][4:] for m in get("https://api.bithumb.com/v1/market/all") if m["market"].startswith("KRW-")}
def gate(c, a, b):
    o = {}
    if a > time.time()-34*86400: return {t: v[4] for t, v in gcandles(c+"_USDT", "5m", a, b).items()}
    for t in {a, b}:
        q = dt.datetime.utcfromtimestamp(t); k = (c, q.year, q.month)
        if k not in memo:
            r = get(f"{A}/{q.year}{q.month:02d}/{c}_USDT-{q.year}{q.month:02d}.csv.gz", raw=True, tries=3); memo[k] = {}
            for l in (gzip.decompress(r).decode().splitlines() if r else []):
                p = l.split(",")
                try: memo[k][int(float(p[0]))] = float(p[1])*float(p[2])
                except Exception: pass
        o.update({x: v for x, v in memo[k].items() if a <= x <= b})
    return o
def binance(c, a, b):
    o = {}
    while a < b:
        d = get(f"{BN}/klines", symbol=c+"USDT", interval="5m", startTime=a*1000, endTime=b*1000, limit=1000) or []
        if not d: break
        for x in d: o[x[0]//1000] = (float(x[7]), float(x[10]), float(x[8]))
        a = d[-1][0]//1000+300
    return o
def okxv(c, a, b):
    o = {}; t = b*1000
    for _ in range(5):
        d = (get("https://www.okx.com/api/v5/market/history-candles", instId=c+"-USDT-SWAP", bar="5m", after=t, limit=100) or {}).get("data") or []
        if not d: break
        for x in d: o[int(x[0])//1000] = float(x[7])
        t = int(d[-1][0])
        if t//1000 <= a: break
        time.sleep(.12)
    return o
def kr(host, c, a, b):
    o = {}; to = b
    for _ in range(3):
        d = get(f"{host}/candles/minutes/5", market="KRW-"+c, count=200, to=time.strftime("%Y-%m-%dT%H:%M:%SZ" if "upbit" in host else "%Y-%m-%d %H:%M:%S", time.gmtime(to))); time.sleep(.12)
        if not isinstance(d, list) or not d: break
        for x in d: o[int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())] = float(x["candle_acc_trade_price"])
        to = min(o)
        if to <= a: break
    return o
def one(z):
    c, h = z; a, b = h-30*3600, h+3600; R = {"Gate": gate(c, a, b)}; q = binance(c, a, b) if c in bn else {}; R["Binance спот"] = {t: v[0] for t, v in q.items()}; R["OKX"] = okxv(c, a, b) if c in okx else {}; R["Upbit"] = kr("https://api.upbit.com/v1", c, a, b) if c in up else {}; R["Bithumb"] = kr("https://api.bithumb.com/v1", c, a, b) if c in bt else {}; o = {"c": c, "h": h}
    for n, v in R.items():
        base = [v.get(t, 0) for t in range(h-30*3600, h-6*3600, 300)]; m = np.mean(base)
        if len(v) < 60 or m <= 0: continue
        s = [np.mean([v.get(t-300*j, 0) for j in range(3)])/m for t in range(h-6*3600, h+3600, 300)]; first = next((i for i in range(len(s)) if s[i] >= 3 and (i+1 >= len(s) or s[i+1] >= 2)), None); o[n] = {"мин": (first*5-360) if first is not None else None, "час": np.mean([v.get(t, 0) for t in range(h-3600, h, 300)])/m}
    if q:
        g = lambda x, y, k: sum(q[t][k] for t in range(x, y, 300) if t in q); v1, v0 = g(h-3600, h, 0), g(h-30*3600, h-6*3600, 0)
        if v1 > 0 and v0 > 0 and g(h-3600, h, 2) > 0: o["покупки"] = (g(h-3600, h, 1)/v1, g(h-30*3600, h-6*3600, 1)/v0); o["размер"] = (v1/g(h-3600, h, 2))/(v0/max(g(h-30*3600, h-6*3600, 2), 1)); o["число"] = (g(h-3600, h, 2)/12)/(g(h-30*3600, h-6*3600, 2)/288)
    return o
X, Y = [x for x in pmap(one, B, 4) if x], [x for x in pmap(one, C, 4) if x]; print("взрывов", len(X), "обычных", len(Y)); V = ("Gate", "Binance спот", "OKX", "Upbit", "Bithumb")
for n in V:
    a, b = [x[n]["час"] for x in X if n in x], [x[n]["час"] for x in Y if n in x]; w = [x[n]["мин"] for x in X if n in x]; f = [v for v in w if v is not None and v < 0]
    if len(a) > 10: print("  %-13s есть у %3d; оборот часа ДО взрыва к норме: %.1f (обычно %.1f); проснулась заранее у %.0f%%, медиана за %.0f мин до часа взрыва" % (n, len(a), np.median(a), np.median(b) if b else 0, 100*len(f)/len(w), -np.median(f) if f else 0))
print("\nкто первый (минимум два рынка проснулись):"); cnt = collections.Counter(); tot = 0
for x in X:
    w = {n: x[n]["мин"] for n in V if n in x and x[n]["мин"] is not None}
    if len(w) >= 2:
        m = min(w.values()); L_ = [n for n, v in w.items() if v == m]; tot += 1; cnt[L_[0] if len(L_) == 1 else "одновременно"] += 1
print("  случаев", tot, {k: "%d%%" % (100*v/max(tot, 1)) for k, v in cnt.most_common()})
for a, b in (("Gate", "Binance спот"), ("Gate", "OKX"), ("OKX", "Binance спот"), ("Gate", "Upbit"), ("Binance спот", "Upbit"), ("Gate", "Bithumb")):
    d = [x[a]["мин"]-x[b]["мин"] for x in X if a in x and b in x and None not in (x[a]["мин"], x[b]["мин"])]
    if len(d) > 15: d = np.array(d); print("  %s и %s: n %d; %s раньше %.0f%%, позже %.0f%%, вместе %.0f%%; медиана разницы %.0f мин" % (a, b, len(d), a, 100*(d < 0).mean(), 100*(d > 0).mean(), 100*(d == 0).mean(), np.median(d)))
for nm, Z in (("взрывы", X), ("обычные", Y)): p = [z["покупки"] for z in Z if "покупки" in z]; print("  %s: доля рыночных покупок за час %.1f%% (до того %.1f%%); размер сделки ×%.2f; число сделок ×%.2f; n %d" % (nm, 100*np.median([a for a, _ in p]), 100*np.median([b for _, b in p]), np.median([z["размер"] for z in Z if "размер" in z]), np.median([z["число"] for z in Z if "число" in z]), len(p)))
hh = collections.Counter(h//3600 % 24 for _, h in B); print("часы UTC:", sorted(hh.items())); g = collections.Counter(h//3600 for _, h in B); print("взрывов в один час с другой спокойной монетой: %.0f%%" % (100*np.mean([g[h//3600] > 1 for _, h in B]))); out("wake", "rows", X)
