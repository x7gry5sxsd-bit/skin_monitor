from lib import *
CT = {x["name"][:-5]: float(x.get("create_time") or x.get("launch_time") or 0) for x in contracts()}; T1 = int(time.time())//3600*3600; A0 = T1-368*86400; new = {c: t for c, t in CT.items() if A0+3*86400 < t < T1-8*86400}; old = [c for c, t in CT.items() if t <= A0-30*86400][:400]; print("новых фьючерсов за год", len(new), "старых", len(old))
K = dict(pmap(lambda c: (c, gcandles(c+"_USDT", "1h", int(new[c])-3600, T1)), sorted(new), 8)); tk = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; bask = sorted(old, key=lambda c: -tk.get(c, 0))[:120]; D1 = dict(pmap(lambda c: (c, {t: v[3] for t, v in gcandles(c+"_USDT", "1h", A0, T1).items() if t % 14400 == 0}), bask, 8)); print("корзина", len(D1))
def med(a, b): a, b = a//14400*14400, b//14400*14400; r = [d[b]/d[a]-1 for d in D1.values() if a in d and b in d]; return float(np.median(r)) if len(r) > 30 else None
def fund(c, a, b):
    s, x = 0, a
    while x < b:
        y = min(b, x+30*86400); s += sum(float(q["r"]) for q in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": x, "to": y}) or [] if x < int(q["t"]) <= y); x = y
    return s
def run(c):
    k = K.get(c) or {}; o = []
    if len(k) < 24*8: return o
    t0 = min(k); f = [v[3] for t, v in k.items() if t < t0+86400]; p1 = np.mean(f); jump = max(v[1] for t, v in k.items() if t < t0+86400)/k[t0][0]-1
    for d in (7, 14, 21):
        t = t0+d*86400
        if t not in k: continue
        p = k[t][3]; q = {"c": c, "t": t, "t0": t0, "д": d, "ниже": p/p1-1, "первые": jump}; q["ок"] = p <= p1*.9; a30 = med(t-30*86400, t); q["рост"] = None if a30 is None else a30 > 0
        for H in (14, 30):
            e = t+H*86400
            if e not in k: continue
            z = next((u for u in range(t+3600, e+1, 3600) if u in k and k[u][1] >= p*2), None); end = z or e; r = -1.01 if z else 1-k[end][3]/p; fu = fund(c, t, end); m = med(t, end); q[H] = (r, fu, r-.004+fu, None if m is None else r-.004+fu+m, max(k[u][1] for u in range(t+3600, end+1, 3600) if u in k)/p-1)
        o.append(q)
    return o
R = [q for o in pmap(run, sorted(K), 8) if o for q in o]; out("young", "rows", R)
def rep(nm, Z, H):
    Z = sorted([q for q in Z if H in q and q[H][3] is not None], key=lambda q: q["t"])
    if len(Z) < 12: print("  %s, %d дн: мало (%d)" % (nm, H, len(Z))); return
    a = np.array([q[H] for q in Z], float); g = [q["t0"]//604800 for q in Z]; n = len(a)//2; print("  %s, %d дн: n %d (недель %d), ход %+.1f%%, фандинг %+.1f%%, итог %+.1f%% (медиана %+.1f%%, t %.2f, в плюсе %.0f%%, половины %+.1f/%+.1f), сверх рынка %+.1f%% (t %.2f, половины %+.1f/%+.1f), худший %.0f%%, стоп +100%%: %.0f%%" % (nm, H, len(a), len(set(g)), 100*a[:, 0].mean(), 100*a[:, 1].mean(), 100*a[:, 2].mean(), 100*np.median(a[:, 2]), ct(a[:, 2], g), 100*(a[:, 2] > 0).mean(), 100*a[:n, 2].mean(), 100*a[n:, 2].mean(), 100*a[:, 3].mean(), ct(a[:, 3], g), 100*a[:n, 3].mean(), 100*a[n:, 3].mean(), 100*a[:, 2].min(), 100*(a[:, 0] <= -1).mean()))
first = {}
for q in sorted(R, key=lambda q: q["t"]):
    if q["ок"]: first.setdefault(q["c"], q)
F = list(first.values()); print("монет с заходом", len(F), "из", len({q["c"] for q in R}), "= %.1f в месяц" % (len(F)/12)); [rep("ГЛАВНАЯ: первый заход", F, H) for H in (14, 30)]
for H in (14, 30): rep("все заходы", [q for q in R if q["ок"]], H); rep("контроль: цена НЕ ниже на 10%", [q for q in R if not q["ок"]], H)
rep("рынок рос", [q for q in F if q["рост"] is True], 14); rep("рынок падал", [q for q in F if q["рост"] is False], 14)
for lo, hi in ((-1, -.5), (-.5, -.3), (-.3, -.1)): rep("ниже первых суток на %d…%d%%" % (-100*hi, -100*lo), [q for q in F if lo <= q["ниже"] < hi], 14)
