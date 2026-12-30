from lib import *
src = open("step2/listing_exit.py").read(); exec(src[:src.index("RU = {")].replace('X = [x for x in pmap(load, Z+LV, 5) if x]', 'X = [x for x in pmap(load, Z+LV, 5) if x]'))
print("\n=== Ш6 (1). 95 случаев: 96 ч против 168 ч, по правилу бота ==="); f96 = lambda s, av: s["k"] >= 96
def cmp_(q, lab, wk):
    a, b = np.array([x[0] for x in q]), np.array([x[1] for x in q]); t = np.array([x[2] for x in q]); g = t//604800 if wk else t//86400; h = t < np.median(t); D = a-b
    print("   %s: n %d | 96 ч %+.2f%% (t %.2f, худший %+.0f, минусовых %.0f%%) | 168 ч %+.2f%% (t %.2f, худший %+.0f, минусовых %.0f%%) | разность %+.2f, t %.2f, половины %+.2f/%+.2f | итог в сутки капитала: %.2f против %.2f" % (lab, len(q), a.mean(), ct(a, g), a.min(), 100*(a < 0).mean(), b.mean(), ct(b, g), b.min(), 100*(b < 0).mean(), D.mean(), ct(D, g), D[h].mean(), D[~h].mean(), a.mean()/4, b.mean()/7))
q = []
for x, r in B: a = sim(x, f96); q.append((a["итог"], r["итог"], x["t"], a["исход"], r["исход"]))
cmp_(q, "на 300 $", 1); print("   стопов: 96 ч", sum(z[3] == "стоп" for z in q), "168 ч", sum(z[4] == "стоп" for z in q))
print("\n=== Ш6 (2),(3). Независимые листинги 01.2023–10.2025, цены Binance ==="); O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); FS = {re_: s for s in O["bn_fut_symbols"] if s.endswith("USDT") for re_ in [s[:-4].replace("1000", "", 1) if s.startswith("1000") else s[:-4]]}; A0, A1 = ts(2023, 1, 1), ts(2025, 11, 1)
def tt_(x): return int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())
def first(a):
    s, c = a; to = None; lo = None
    while True:
        p = dict(market=f"KRW-{c}", count=200); time.sleep(.13)
        if to: p["to"] = to
        d = get(f"{KR[s]}/candles/days", **p)
        if not isinstance(d, list) or not d: break
        m = min(tt_(x) for x in d); lo = m if lo is None else min(lo, m)
        if len(d) < 200 or m < A0-86400: break
        to = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(m))
    if lo is None or lo < A0 or lo >= A1: return None
    for u, n, sp in (("5", 200, 200*300), ("60", 48, 2*86400)):
        h = get(f"{KR[s]}/candles/minutes/{u}", market=f"KRW-{c}", count=n, to=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(lo+(86400 if u == "5" else sp)))); time.sleep(.13); k = sorted(tt_(x) for x in h or [] if tt_(x) >= lo)
        if k and (u == "60" or k[0] > lo or len(k) < 200): return s, c, k[0]
    return s, c, lo
EV = []
for s in KR: ms = sorted({m["market"][4:] for m in get(f"{KR[s]}/market/all") or [] if m["market"].startswith("KRW-")}); EV += [x for x in pmap(first, [(s, c) for c in ms if c in FS], 3) if x]; print(s, "листингов с фьючерсом Binance", len(EV), flush=True)
V = "https://data.binance.vision/data/futures/um/monthly"
def arch(kind, sy, m):
    b = get(f"{V}/{kind}/{sy}/{'1h/' if kind == 'klines' else ''}{sy}-{'1h' if kind == 'klines' else 'fundingRate'}-{m}.zip", raw=True, tries=3)
    if not b: return []
    z = zipfile.ZipFile(io.BytesIO(b)); return [l.split(",") for l in z.read(z.namelist()[0]).decode().splitlines()]
def one(e):
    s, c, t = e; sy = FS[c]; ms = sorted({time.strftime("%Y-%m", time.gmtime(q)) for q in (t-86400, t, t+8*86400)}); K = {int(p[0])//1000: tuple(map(float, p[1:5])) for m in ms for p in arch("klines", sy, m) if p[0].isdigit()}; F = [(int(p[0])//1000, float(p[2])) for m in ms for p in arch("fundingRate", sy, m) if p[0].isdigit()]
    a = (t+3600+3599)//3600*3600
    if a not in K or (t//3600*3600-86400) not in K or a+168*3600 not in K: return None
    p0 = K[a][0]; o = {}
    for hh in (24, 48, 72, 96, 120, 144, 168):
        r = None; ex = a+hh*3600
        for q in range(a, a+hh*3600, 3600):
            if q in K and K[q][1] >= p0*1.28: r = -.28-.0128; ex = q; break
        if r is None: r = 1-K[a+hh*3600][0]/p0 if a+hh*3600 in K else None
        if r is None: return None
        o[hh] = 100*(r+sum(v for u, v in F if a < u <= ex)-.004)
    return s, c, t, o
EV.sort(key=lambda x: x[2]); last = {}; E2 = []
for s, c, t in EV:
    if t-last.get(c, 0) > 5*86400: E2.append((s, c, t))
    last[c] = t
R = [x for x in pmap(one, E2, 6) if x]; print("посчитано", len(R), day(R[0][2]), day(R[-1][2])); cmp_([(x[3][96], x[3][168], x[2]) for x in R], "все", 1)
for lab, f in (("Upbit", lambda x: x[0] == "upbit"), ("Bithumb", lambda x: x[0] == "bithumb"), ("2023", lambda x: x[2] < ts(2024, 1, 1)), ("2024", lambda x: ts(2024, 1, 1) <= x[2] < ts(2025, 1, 1)), ("2025", lambda x: x[2] >= ts(2025, 1, 1))):
    z = [(x[3][96], x[3][168], x[2]) for x in R if f(x)]
    if len(z) > 8: cmp_(z, lab, 1)
print("   по срокам выхода:", {h: "%+.2f" % np.mean([x[3][h] for x in R]) for h in (24, 48, 72, 96, 120, 144, 168)}); out("list67", "old", R)
print("\nРассказ: кто уходит последним. Оборот Кореи по суткам к первым суткам (медианы, 95 случаев)")
for d in range(7): v = [sum(x["K"].get(x["t"]//3600*3600+(d*24+j)*3600, 0) for j in range(24))/max(sum(x["K"].get(x["t"]//3600*3600+j*3600, 0) for j in range(24)), 1) for x, r in B if len(x["K"]) > 100]; w = [100*(x["H"][a][0]/x["H"][b][0]-1) for x, r in B for a, b in [((x["t"]+3600)//3600*3600+(d+1)*86400, (x["t"]+3600)//3600*3600+d*86400)] if a in x["H"] and b in x["H"]]; print("   сутки %d: оборот %.0f%%, ход цены на Gate медиана %+.1f%%, среднее %+.1f%%, падали %.0f%% (n %d)" % (d+1, 100*np.median(v), np.median(w), np.mean(w), 100*np.mean(np.array(w) < 0), len(w)))
