from lib import *
import bisect
A = "https://download.gatedata.org/futures_usdt/trades"; ct_ = sorted(x["name"][:-5] for x in contracts()); t0, t1 = ts(2026, 6, 1), ts(2026, 12, 1); QM = {x["name"][:-5]: float(x.get("quanto_multiplier") or 0) for x in contracts()}
def fr(c):
    o = {}; a = t0
    while a < t1:
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(t1, a+20*86400)}) or []: o[int(x["t"])//60*60] = float(x["r"])
        a += 20*86400
    return c, o
FR = dict(pmap(fr, ct_, 8)); by = collections.defaultdict(list)
for c, o in FR.items():
    for t, r in o.items():
        if abs(r) >= .002: by[(c, time.strftime("%Y%m", time.gmtime(t)))].append((t, r, 1))
for (c, m), v in list(by.items()):                                  # контроль: час той же монеты без крупной выплаты
    for t, r, _ in list(v):
        for d in (-3*3600, 3*3600, -5*3600+1800, 5*3600-1800):
            u = t+d
            if abs(FR[c].get(u, 0)) < .0005 and time.strftime("%Y%m", time.gmtime(u)) == m: v.append((u, r, 0)); break
print("монето-месяцев", len(by), "выплат", sum(k for v in by.values() for *_, k in v)); OFF = (1, 2, 5, 10, 30, 60); EX = (60, 300, 900)
def month(a):
    (c, m), ev = a; b = get(f"{A}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
    if not b: return []
    T, P, S = [], [], []
    for l in gzip.decompress(b).decode().splitlines():
        p = l.split(",")
        try: T.append(float(p[0])); P.append(float(p[2])); S.append(float(p[3]))
        except Exception: pass
    if T and T[0] > T[-1]: T, P, S = T[::-1], P[::-1], S[::-1]
    o = []
    for t, r, k in ev:
        px = lambda s: (lambda i: P[i] if i >= 0 and s-T[i] <= 120 else None)(bisect.bisect_right(T, s)-1); i, j = bisect.bisect_left(T, t-120), bisect.bisect_left(T, t); buy, sell = [P[q] for q in range(i, j) if S[q] > 0], [P[q] for q in range(i, j) if S[q] < 0]
        p0 = px(t); q = {"c": c, "t": t, "r": r, "k": k}
        if not p0 or len(buy) < 2 or len(sell) < 2: continue
        d = []; lb = ls = None                                        # спред: соседние покупка и продажа
        for x in range(i, j):
            if S[x] > 0: lb = P[x]
            else: ls = P[x]
            if lb and ls: d.append(max(lb/ls-1, 0))
        q["спред"] = float(np.median(d)) if d else .002; e = bisect.bisect_left(T, t+60); q["оборот1"] = sum(abs(S[x])*P[x] for x in range(j, e))*QM.get(c, 0); q["путь"] = [(px(t+s) or p0)/p0-1 for s in (-120, -60, -30, -10, -5, 1, 2, 3, 5, 10, 20, 30, 60, 120, 300, 600, 900)]
        for a_ in OFF:
            for x in EX: u, w = px(t+a_), px(t+x+a_); q[f"{a_}|{x}"] = 1-w/u if u and w else None
        # худший ход против шорта за 5 мин после входа на 5-й секунде
        z, y = bisect.bisect_left(T, t+5), bisect.bisect_left(T, t+305); q["против"] = max(P[z:y])/px(t+5)-1 if y > z else 0; q["против_вниз"] = 1-min(P[z:y])/px(t+5) if y > z else 0; o.append(q)
    return o
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(4) as ex: R = [q for o in ex.map(month, list(by.items()), chunksize=4) for q in o]
print("событий с ценой", len(R), "контроль", sum(q["k"] == 0 for q in R)); out("fundtick", "rows", R); g = lambda Z: [q["t"]//86400 for q in Z]; OF = (-120, -60, -30, -10, -5, 1, 2, 3, 5, 10, 20, 30, 60, 120, 300, 600, 900)
for nm, f, s in (("ставка ≤ −1%", lambda r: r <= -.01, 1), ("−1…−0,5%", lambda r: -.01 < r <= -.005, 1), ("−0,5…−0,3%", lambda r: -.005 < r <= -.003, 1), ("−0,3…−0,2%", lambda r: -.003 < r <= -.002, 1), ("ГЛАВНАЯ: ≤ −0,3%", lambda r: r <= -.003, 1), ("≥ +0,2% (ждём вверх)", lambda r: r >= .002, -1)):
    for kk, lab in ((1, ""), (0, "  контроль ")):
        Z = sorted([q for q in R if q["k"] == kk and f(q["r"])], key=lambda q: q["t"])
        if len(Z) < 15: print(lab, nm, "мало", len(Z)); continue
        m = np.mean([q["путь"] for q in Z], 0); print("\n%s%s: n %d (%.0f в месяц), монет %d, ставка %+.2f%%, спред %.3f%%, оборот первой минуты медиана $%.0f" % (lab, nm, len(Z), len(Z)/6, len({q["c"] for q in Z}), 100*np.mean([q["r"] for q in Z]), 100*np.median([q["спред"] for q in Z]), np.median([q["оборот1"] for q in Z])))
        print("   путь к цене T, %:", {k: round(100*v, 2) for k, v in zip(OF, m)})
        if kk == 0: continue
        for a_ in OFF:
            L_ = []
            for x in EX:
                y = [(s*q[f"{a_}|{x}"]-.001-q["спред"], q["t"]//86400) for q in Z if q[f"{a_}|{x}"] is not None]; v = np.array([w for w, _ in y]); h = len(v)//2; L_.append("%d мин: %+.2f%% (t %.1f, плюс %.0f%%, половины %+.2f/%+.2f, худший %.0f%%)" % (x//60, 100*v.mean(), ct(v, [d for _, d in y]), 100*(v > 0).mean(), 100*v[:h].mean(), 100*v[h:].mean(), 100*v.min()))
            print("   вход через %2d с →" % a_, " | ".join(L_))
        if s == 1: print("   ход против за 5 мин: медиана %.2f%%, 95%% случаев до %.2f%%, худший %.0f%%" % (100*np.median([q["против"] for q in Z]), 100*np.quantile([q["против"] for q in Z], .95), 100*max(q["против"] for q in Z)))
