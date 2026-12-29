from lib import *
A = "https://download.gatedata.org/futures_usdt"; EV = [(c, e["T"]//1000, e["D"]//1000, e["title"]) for e in json.load(open("step2/delist_events.json")) for c in e["coins"]]; now = int(time.time())
live = {x["name"][:-5] for x in contracts()}; print("монет", len(EV), "| фьючерс Gate есть сейчас у", sum(c in live for c, *_ in EV))
def arc(kind, c, ym):
    b = get(f"{A}/{kind}/{ym}/{c}_USDT-{ym}.csv.gz", raw=True, tries=3)
    if not b: return None
    return [l.split(",") for l in gzip.decompress(b).decode().splitlines() if l]
s = arc("candlesticks_1h", "BTC", "202506"); print("формат свечей архива:", s[:2] if s else None); f = arc("funding_applies", "BTC", "202506"); print("формат фандинга:", f[:2] if f else None)
ym = lambda t: time.strftime("%Y%m", time.gmtime(t))
def hours(c, t0, t1):
    o = {}
    for m in sorted({ym(t) for t in range(t0, t1 + 86400, 86400)}):
        for p in arc("candlesticks_1h", c, m) or []:
            try: o[int(float(p[0]))] = (float(p[5]), float(p[3]), float(p[4]), float(p[2]))      # t, v, c, h, l, o
            except Exception: pass
    if not o: o = {k: v[:4] for k, v in gcandles(c + "_USDT", "1h", t0, t1).items()}
    return {t: v for t, v in o.items() if t0 <= t <= t1}
def fund(c, t0, t1):
    r = 0.0; n = 0
    for m in sorted({ym(t0), ym(t1)}):
        for p in arc("funding_applies", c, m) or []:
            try:
                if t0 < float(p[0]) <= t1: r += float(p[1]); n += 1
            except Exception: pass
    return r, n
BK = ["ETH","XRP","ADA","DOGE","LINK","AVAX","DOT","ATOM","NEAR","FIL","ETC","LTC","UNI","AAVE","SAND"]
def one(e):
    c, T, D, title = e; H = hours(c, T - 3*86400, min(D + 86400, now)); r = {"c": c, "T": T, "D": D, "часов": len(H), "был_при_объявлении": any(T-7200 <= t <= T+7200 for t in H), "был_за_24ч": (D-86400)//3600*3600 in H}
    if H: r["последняя_свеча_к_делистингу_ч"] = round((max(H)-D)/3600, 1)
    i0 = (D-86400)//3600*3600
    if r["был_за_24ч"] and D < now:
        p0 = H[i0][0]; x = None; end = i0
        for t in range(i0, D//3600*3600, 3600):
            if t not in H: continue
            end = t
            if H[t][1] >= p0*1.25: x = -.2575; break
        if x is None: x = 1 - H[end][3]/p0
        fr, n = fund(c, i0, end); r.update(r24=x, фандинг=fr, фандингов=n, худший=max(H[t][1] for t in H if i0 <= t <= end)/p0-1)
        b = [hours(k, i0, end) for k in BK]; r["корзина"] = float(np.median([q[end][3]/q[i0][0]-1 for q in b if i0 in q and end in q] or [0]))
        q = [H[t][3] for t in sorted(H) if t < i0][-72:]; r["сигма"] = float(np.std(np.diff(np.log(q)))*math.sqrt(24)) if len(q) > 24 else None
    a0 = (T//3600+1)*3600
    if a0 in H and a0+4*3600 in H: r["A60"] = 1 - H[a0+4*3600][0]/H[a0][0]
    return r
R = [x for x in pmap(one, EV, 6) if x]; print("свечи Gate вокруг события есть у", sum(x["часов"] > 0 for x in R), "| торговался при объявлении", sum(x["был_при_объявлении"] for x in R), "| ещё торговался за 24 ч до делистинга", sum(x["был_за_24ч"] for x in R))
yr = lambda t: time.strftime("%Y", time.gmtime(t)); print("по годам (всего / при объявлении / за 24 ч):", {y: (sum(yr(x["D"]) == y for x in R), sum(yr(x["D"]) == y and x["был_при_объявлении"] for x in R), sum(yr(x["D"]) == y and x["был_за_24ч"] for x in R)) for y in sorted({yr(x["D"]) for x in R})})
Z = [x for x in R if "r24" in x]
if len(Z) >= 5:
    g = [x["D"]//86400 for x in Z]; a = np.array([x["r24"] for x in Z]); ne = a - .0025 + np.array([x["фандинг"] for x in Z]); sv = a + np.array([x["корзина"] for x in Z])
    print("Д1: шорт за 24 ч на Gate, стоп 25%%: n %d (объявлений %d) | до издержек %+.2f%% | после издержек и фандинга %+.2f%%, медиана %+.2f%%, в плюсе %.0f%%, t %.2f | сверх корзины %+.2f%%, t %.2f | стопов %d | фандинг за сутки %+.2f%%" % (len(Z), len(set(g)), 100*a.mean(), 100*ne.mean(), 100*np.median(ne), 100*(ne > 0).mean(), ct(ne, g), 100*sv.mean(), ct(sv, g), (a == -.2575).sum(), 100*np.mean([x["фандинг"] for x in Z])))
    for y in sorted({yr(x["D"]) for x in Z}): k = [i for i, x in enumerate(Z) if yr(x["D"]) == y]; print("   ", y, len(k), "%+.2f%%" % (100*ne[k].mean()))
    k = [i for i, x in enumerate(Z) if x.get("сигма")]; s = np.array([Z[i]["сигма"] for i in k]); y = sv[k]; gg = np.array([g[i] for i in k]); b, t = slope_t(y, s, gg); print("Р2 делистинг: наклон хода к размаху %.2f, t %.2f" % (b, t)); terc("24 ч до делистинга", y, s, gg)
    for x in Z: print("  ", x["c"], day(x["D"]), "%+.1f%%" % (100*x["r24"]), "фандинг %+.2f%%" % (100*x["фандинг"]), "худший ход против %+.0f%%" % (100*x["худший"]))
q = [(x["A60"], x["T"]//86400) for x in R if "A60" in x]
if len(q) >= 5: v = np.array([z[0] for z in q]); print("шорт через час после объявления, 4 ч, цены Gate: n %d, %+.2f%%, t %.2f" % (len(v), 100*v.mean(), ct(v, [z[1] for z in q])))
out("delist_gate", "events", R)
