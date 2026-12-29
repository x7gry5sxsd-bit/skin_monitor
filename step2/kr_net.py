from lib import *
E = json.load(open("step2/out/kr/events.json"))["переплата5"]; print("событий", len(E)); cs = sorted({e[0] for e in E}); now = int(time.time())
A0 = min(e[1] for e in E) - 9*86400; K = dict(zip(cs, pmap(lambda c: gcandles(c + "_USDT", "1h", A0, now), cs, 8)))
def fr(c):
    o = {}; a = A0
    while a < now:
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c + "_USDT", limit=1000, **{"from": a, "to": min(now, a+30*86400)}) or []: o[int(x["t"])] = float(x["r"])
        a += 30*86400
    return np.array(sorted(o.items()))
F = dict(zip(cs, pmap(fr, cs, 8)))
def one(e, H, sl):
    c, t, p = e; k = K[c] or {}; t0 = t + 3600
    if t0 not in k or t0 + H*3600 not in k: return None
    p0 = k[t0][0]; r = None; end = t0 + H*3600
    for q in range(t0, end, 3600):
        if q in k and sl and k[q][1] >= p0*(1+sl): r = -(sl+.01); end = q; break
    if r is None: r = 1 - k[end][0]/p0
    f = F[c]; m = (f[:, 0] > t0) & (f[:, 0] <= end) if len(f) else []; fu = float(f[m, 1].sum()) if len(f) else 0; pr = float(f[(f[:, 0] > t0-86400) & (f[:, 0] <= t0), 1].sum()) if len(f) else 0
    w = [k[q][3] for q in range(t0-169*3600, t0, 3600) if q in k]; s = float(np.std(np.diff(np.log(w)))*math.sqrt(H)) if len(w) > 100 else np.nan
    return t0, r, fu, r - .004 + fu, s, pr, len(f) and f[0, 0] <= t0
for H in (24, 72, 168):
    for sl in (.28, None):
        a = [x for x in (one(e, H, sl) for e in E) if x and x[6]]; t, r, fu, n, s, pr = np.array([x[:6] for x in a], float).T; g = t//604800; o = np.argsort(t); h = len(o)//2
        print("%3d ч, стоп %s: n %d, ход %+.2f%%, фандинг %+.2f%%, итог %+.2f%% (медиана %+.2f%%), t %.2f, в плюсе %.0f%%, половины %+.2f / %+.2f, худшие 5%% %.0f%%, без 5 лучших %+.2f%%" % (H, sl, len(a), 100*r.mean(), 100*fu.mean(), 100*n.mean(), 100*np.median(n), ct(n, g), 100*(n > 0).mean(), 100*n[o[:h]].mean(), 100*n[o[h:]].mean(), 100*np.quantile(n, .05), 100*np.sort(n)[:-5].mean()))
        if H == 72:
            k = np.isfinite(s); terc("итог после всего", n[k], s[k], g[k])
            for nm, q in (("фандинг за сутки до ≥ −1%", pr >= -.01), ("дороже: < −1%", pr < -.01)): print("    %s: n %d, итог %+.2f%%, t %.2f" % (nm, q.sum(), 100*n[q].mean(), ct(n[q], g[q])))
