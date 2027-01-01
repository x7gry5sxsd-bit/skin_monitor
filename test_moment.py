"""Тесты живого мозга без сети: волна → откат → решение через минуту → исход; учёба, доверие, вопрос, экзамен, запись."""
import json, math, os, random, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "service")); import numpy as np, moment as M
T0 = 1798848000; N = 60; rnd = random.Random(1); ND = 1900; path = {f"C{i}": [0.] for i in range(N)}; path["BTC"] = [0.]; path["ETH"] = [0.]
for c in path:
    for _ in range(ND): path[c].append(path[c][-1]+rnd.gauss(0, .0006))
def shape(c, k, pts):
    """ломаная поверх шума: pts [(минута, добавка)]"""
    x = np.interp(np.arange(ND+1), [a for a, _ in pts], [b for _, b in pts]); path[c] = [p+float(v) for p, v in zip(path[c], x)]
START = T0-ND*60; shape("C1", 0, [(0, 0), (1700, 0), (1740, .10), (1752, .06), (1790, .02), (1900, .02)]); shape("C2", 0, [(0, 0), (1700, 0), (1740, -.10), (1752, -.06), (1775, -.13), (1900, -.13)])
NOW = [0]
def px(c, t): return 10*math.exp(path[c][max(0, min(ND, int((t-START)//60)))])
def js(p, **q):
    now = NOW[0]; c = (q.get("contract") or "")[:-5]
    if p == "contracts": return [{"name": x+"_USDT", "quanto_multiplier": "1"} for x in path]
    if p == "tickers": return [{"contract": x+"_USDT", "highest_bid": str(px(x, now)*.9999), "lowest_ask": str(px(x, now)*1.0001), "volume_24h_quote": "9e6", "funding_rate": "0.0001"} for x in path]
    if p == "candlesticks":
        s = {"1m": 60, "1h": 3600, "4h": 14400}[q["interval"]]; e = int(now)//s*s; return [{"t": e-k*s, "h": str(max(px(c, e-k*s), px(c, e-k*s+s))*1.0002), "l": str(min(px(c, e-k*s), px(c, e-k*s+s))*.9998), "c": str(px(c, min(e-k*s+s, now))), "sum": str(1e4)} for k in range(min(q["limit"], 1690), -1, -1)]
    if p == "contract_stats": a = q.get("from") or int(now)//300*300-99*300; return [{"time": t, "long_taker_size": 50, "short_taker_size": 50, "open_interest": 1e5, "open_interest_usd": 1e6, "lsr_account": 1.5, "top_lsr_size": 1.1, "long_users": 100, "short_users": 90} for t in range(int(a)//300*300, min(int(a)+100*300, int(now)), 300)]
    if p == "order_book": m = px(c, now); return {"bids": [{"p": str(m*(1-k/2000)), "s": 100} for k in range(1, 40)], "asks": [{"p": str(m*(1+k/2000)), "s": 100} for k in range(1, 40)]}
M.js = js; M.B.update({1: M.Brain(1), -1: M.Brain(-1)}); M.random.seed(2)
t = START+1690*60+5; NOW[0] = t; M.M.names(); M.M.tick(t); M.M.warm(t)
for k in range(1690, 1895): NOW[0] = START+k*60+5; M.round_(NOW[0])
D = {g["c"]: g for g in M.Z["done"]}; assert not M.NOTE, dict(M.NOTE); assert {"C1", "C2"} <= set(D), D.keys(); a, b = D["C1"], D["C2"]; assert a["d"] == 1 and a["разворот"] == 1 and b["d"] == -1 and b["разворот"] == -1, (a, b)
for g in (a, b): assert .2 < g["q"] < .8 and abs(g["R"]-.1) < .02 and g["t1"]-g["t"] in range(50, 71) and len(g["почему"]) and "xs" not in g, g
w = a["s"] or -1; assert abs(a["итог"]-(w*(a["выход"]/a["px"]-1)-M.COST-max(0., w*a["ставка"]))) < 1e-4; assert len(M.B[1].new) >= 1 and len(M.Z["done"]) < 8, len(M.Z["done"])
assert abs(M.coin(100*math.exp(-.025), 100, .1, 1)-.5) < 1e-9; e = M.expect(.9, .5, .2); assert abs(e[0]-(.9*.05-.1*.05-.004)) < 1e-9 and e[1] < 0
v = M.view(NOW[0]); s = json.dumps(v, ensure_ascii=False); assert all(k in v for k in ("бури", "открытые", "закрытые", "дни", "неделя", "счета", "экзамен", "вопросы", "голоса")) and "NaN" not in s, s[:300]; assert v["неделя"]["n"] >= 2
# учёба: голос, который всегда прав, получает вес, доверие растёт; всегда неправый мозг теряет доверие
B = M.Brain(1); K = len(B.n); r = np.random.default_rng(0)
for dd in range(20):
    for _ in range(60): x = r.normal(0, 1, K); q = .5; y = float(r.random() < (.8 if x[0] > B.med[0] else .2)); p, raw, vv = B.ask(x, q); B.learn(x, vv, q, raw, y, T0+dd*86400)
    B.night(T0+(dd+1)*86400)
assert B.w[0] > .08 and B.trust > .7, (B.w[0], B.trust); p, raw, _ = B.ask(np.full(K, 9.), .5); assert raw > .5
for dd in range(20, 28):
    for _ in range(60): x = r.normal(0, 1, K); y = float(r.random() < .5); p, raw, vv = B.ask(x, .5); B.learn(x, vv, .5, raw, y, T0+dd*86400)
    B.night(T0+(dd+1)*86400)
assert B.trust < .5, B.trust
Z0 = M.Z["done"]; n = len(M.B[1].n); M.Z["done"] = [dict(c="X", d=1, t=T0+i*700, t2=T0+i*700+60, v=[1 if (j == 3 and i % 2) else -1 for j in range(n+1)], сверх=-.5 if i % 2 else .5, верно=i % 2, s=1, итог=.01+.001*(i % 7), случайная=-.01, q=.5) for i in range(200)]
q = M.question(T0+200*700); assert q and q["признак"] == M.B[1].n[3] and q["знак"] == 1, q; assert M.answers()[0]["ответ"] == "копим случаи"; assert not M.exam()["доказана"]                                  # двое суток — мало
M.Z["done"] = [dict(g, t=g["t"]+i*8000) for i, g in enumerate(M.Z["done"])]; assert M.exam()["доказана"], M.exam(); M.Z["done"] = Z0
print("всё хорошо: событий", M.Z["n"], "закрыто", len(Z0), "| C1", a["почему"], a["q"], a["p"], a["s"], a["итог"])
