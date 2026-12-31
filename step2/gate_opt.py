"""Живая цена силы на Gate: недельные опционы у цены, заявки покупки и продажи, против хода монеты."""
from lib import *
print(time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())); R = []
for x in get(f"{G}/options/underlyings") or []:
    n = x["name"]; p = float(x["index_price"]); C = gcandles(n, "1h", time.time()-31*86400, time.time()); T = sorted(C); c = [C[t][3] for t in T]; r = [math.log(b/a) for a, b in zip(c, c[1:])]
    if len(r) < 700: continue
    s = lambda k: math.sqrt(sum(v*v for v in r[-k:])/k*24*365); by = collections.defaultdict(dict)
    for t in get(f"{G}/options/tickers", underlying=n) or []:
        q = t["name"].split("-"); by[int(t["expiration_time"]), float(q[2])][q[3]] = t
    for ex in sorted({k[0] for k in by}):
        d = (ex-time.time())/86400
        if not 5 <= d <= 32: continue
        k = min((a for e, a in by if e == ex and len(by[e, a]) == 2), key=lambda a: abs(a/p-1), default=None)
        if k is None: continue
        z = by[ex, k]; f = lambda key: sum(float(z[y].get(key) or 0) for y in "CP"); print("%-10s срок %.0f дн, страйк %s: стреддл купить %.2f%%, продать %.2f%%, честная цена биржи %.2f%% | сила по опциону %.0f%%, ход за 7 дн %.0f%%, за 30 дн %.0f%% | открыто контрактов %s" % (n, d, k, 100*f("ask1_price")/p, 100*f("bid1_price")/p, 100*f("mark_price")/p, 100*f("mark_iv")/2, 100*s(168), 100*s(720), f("position_size")))
