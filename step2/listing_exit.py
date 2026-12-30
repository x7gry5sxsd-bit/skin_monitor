from lib import *
Z = json.load(open("step2/out/listing/history.json")); LV = [x for x in json.load(open("step2/out/listing/live.json")) if not x["повтор"]]; KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}; now = int(time.time()); A = "https://download.gatedata.org/futures_usdt/candlesticks_1h"
def load(x):
    c, t = x["c"], x["t"]; a, b = t//3600*3600-3600, t//3600*3600+171*3600; H = gcandles(c+"_USDT", "1h", a, min(b, now))
    if len(H) < 100:
        for m in sorted({time.strftime("%Y%m", time.gmtime(q)) for q in range(a, b, 43200)}):
            r = get(f"{A}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=2)
            for l in gzip.decompress(r).decode().splitlines() if r else []:
                p = l.split(",")
                try: H[int(float(p[0]))] = (float(p[5]), float(p[3]), float(p[4]), float(p[2]), 0)
                except Exception: pass
    F = sorted((int(q["t"]), float(q["r"])) for q in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a-2*86400, "to": min(b, now)}) or []); K = {}
    to = min(b, now)
    for _ in range(2):
        d = get(f"{KR[x['s']]}/candles/minutes/60", market=f"KRW-{c}", count=200, to=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(to))); time.sleep(.15)
        if not isinstance(d, list) or not d: break
        for q in d: K[int(dt.datetime.fromisoformat(q["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())] = float(q["candle_acc_trade_price"])
        to = min(K)
    return {**x, "H": H, "F": F, "K": K}
def sim(x, rule=None):
    H, F, K = x["H"], x["F"], x["K"]; t0 = (x["t"]+3600)//3600*3600
    if t0 not in H: return None
    p0 = H[t0][0]; n, cost = 300/p0, 300.0; end = t0+168*3600; lo, lot = p0, t0; fu = 0; ad, s2 = True, x.get("второй"); S = []; fr = dict((t//3600*3600, 0) for t, _ in F)
    for t, r in F: fr[t//3600*3600] += r
    out_ = None; T = [t for t in range(t0, end, 3600) if t in H]
    if not T or T[-1] < end-6*3600: return None
    for t in T:
        o, h, l, c = H[t][:4]; k = (t-t0)//3600
        if t > t0: fu += fr.get(t, 0)*n*o
        if ad and k >= 24:
            ad = False
            if o >= p0: n += 150/o; cost += 150
        if s2 and t >= s2: s2 = None; n += 150/o; cost += 150
        av = cost/n
        if k >= 24 and k % 6 == 0:
            f24 = sum(v for q, v in fr.items() if t-86400 < q <= t); kv = [K.get(t-3600*j, 0) for j in range(1, 25)]; kn = np.mean([K.get(t-3600*j, 0) for j in range(4, 28)]) if K else 0; last = max(K.get(t-3600*j, 0) for j in (1, 2, 3)) if K else 0
            s = dict(k=k, p=o, a=o >= lo*1.15, b=bool(K) and kn > 0 and last >= 3*kn, v=t-lot >= 36*3600, g=f24 <= -.01, d=lo <= p0*.6, gain=1-lo/av, up=o > H.get(t-3*3600, (o,))[0], fu=fu); S.append((t, s))
            if rule and rule(s, av): out_ = ("выход", t, o); break
        if h >= av*1.28: out_ = ("стоп", t, av*1.28*1.01); break
        if l < lo: lo, lot = l, t
    if not out_: out_ = ("срок", T[-1], H[T[-1]][3])
    return {"итог": (cost-n*out_[2]+fu)/3-.4*cost/300, "исход": out_[0], "t": out_[1], "px": out_[2], "S": S, "fu": fu, "n": n}
X = [x for x in pmap(load, Z+LV, 5) if x]; hist, live = X[:len(Z)], [x for x in X[len(Z):]]; B = [(x, sim(x)) for x in hist]; B = [(x, r) for x, r in B if r]; W = lambda x: x["t"]//604800; print("посчитано", len(B), "среднее на 300 $ %+.2f%%" % np.mean([r["итог"] for x, r in B]), collections.Counter(r["исход"] for x, r in B))
print("\nСколько ещё принесёт шорт до конца (от цены в час решения, без издержек), %"); R = []
for x, r in B:
    for t, s in r["S"]:
        if t < r["t"]: R.append((x, s, 100*((1-r["px"]/s["p"])+(r["fu"]-s["fu"])/(r["n"]*s["p"]))))
y = np.array([q[2] for q in R]); g = [W(q[0]) for q in R]; md = np.median([q[0]["t"] for q in R]); h1 = np.array([q[0]["t"] < md for q in R]); print("все моменты: n %d, среднее %+.2f, t %.2f" % (len(y), y.mean(), ct(y, g)))
for nm, k in (("а отскок ≥ 15% от минимума", "a"), ("б новая волна оборота в Корее", "b"), ("в минимум не обновлялся 36 ч", "v"), ("г фандинг суток ≤ −1%", "g"), ("д уже упало на 40%", "d")):
    m = np.array([bool(q[1][k]) for q in R])
    if m.sum() < 20: print("  ", nm, "мало", m.sum()); continue
    b, t = slope_t(y, m.astype(float), g); dd = lambda w: y[w & m].mean()-y[w & ~m].mean() if (w & m).any() and (w & ~m).any() else np.nan; print("   %s: моментов %d, сделок %d | есть %+.2f, нет %+.2f, разность %+.2f, t %.2f, половины %+.2f/%+.2f" % (nm, m.sum(), len({(q[0]['c'], q[0]['t']) for q, w in zip(R, m) if w}), y[m].mean(), y[~m].mean(), b, t, dd(h1), dd(~h1)))
print("   по сроку решения:", {k: round(float(np.mean([v for q, v in zip(R, y) if q[1]['k'] == k])), 1) for k in (24, 48, 72, 96, 120, 144)})
RU = {"В1 отскок 15% после прибыли 15%": lambda s, av: s["a"] and s["gain"] >= .15, "В2 новая волна в Корее и рост": lambda s, av: s["b"] and s["up"], "В3 минимум не обновлялся 36 ч": lambda s, av: s["v"]}
print("\nПравила выхода против «держать», на 300 $")
for nm, f in RU.items():
    q = [(x, sim(x, f), r) for x, r in B]; d = np.array([a["итог"]-r["итог"] for x, a, r in q]); gg = [W(x) for x, _, _ in q]; h = np.array([x["t"] < md for x, _, _ in q]); used = sum(a["исход"] == "выход" for _, a, _ in q); print("   %s: сработало %d из %d, итог %+.2f%% против %+.2f%%, разность %+.2f п.п., t %.2f, половины %+.2f/%+.2f; стопов %d против %d; худший %+.0f против %+.0f" % (nm, used, len(q), np.mean([a["итог"] for _, a, _ in q]), np.mean([r["итог"] for _, _, r in q]), d.mean(), ct(d, gg), d[h].mean(), d[~h].mean(), sum(a["исход"] == "стоп" for _, a, _ in q), sum(r["исход"] == "стоп" for _, _, r in q), min(a["итог"] for _, a, _ in q), min(r["итог"] for _, _, r in q)))
print("\nЖивой период, те же правила")
for x in live:
    r = sim(x)
    if not r: continue
    print("  ", x["c"], day(x["t"]), "держать %+.1f%% (%s)" % (r["итог"], r["исход"]), "|", ", ".join("%s: %+.1f%% (%s, %d ч)" % (nm[:2], a["итог"], a["исход"], (a["t"]-x["t"])//3600) for nm, f in RU.items() for a in [sim(x, f)]))
for c in ("STRN", "BLESS"):
    for x in live:
        if x["c"] == c and sim(x):
            r = sim(x); print("\n", c); [print("   ч %3d цена %.5g, от минимума %+.0f%%, волна %s, без минимума 36 ч %s, фандинг дорогой %s" % (s["k"], s["p"], 100*(s["p"]/min([H_[2] for q, H_ in x["H"].items() if x["t"] <= q < t] or [s["p"]])-1), s["b"], s["v"], s["g"])) for t, s in r["S"] if s["k"] % 12 == 0]
out("listing_exit", "rows", [{"c": x["c"], "t": x["t"], "итог": r["итог"], "исход": r["исход"]} for x, r in B])
