from lib import *
now = int(time.time())//3600*3600; cs = sorted(x["name"][:-5] for x in contracts())
def hist(c):
    o = {}
    for p in range(1, 61):
        r = get(f"{G}/unified/history_loan_rate", currency=c, page=p, limit=100, tries=3); q = (r or {}).get("rates") or []
        n0 = len(o)
        for x in q: o[int(x["time"])//1000//3600*3600] = float(x["rate"])
        if len(q) < 100 or len(o) == n0: break
    return c, o
R = {c: o for c, o in (x for x in pmap(hist, cs, 8) if x) if len(o) > 24*14}; print("монет со ставками", len(R), "глубина дней, медиана", round(np.median([(max(o)-min(o))/86400 for o in R.values()])) if R else 0); 
if not R: sys.exit()
T0 = min(min(o) for o in R.values()); K = dict(zip(cs, pmap(lambda c: gcandles(c+"_USDT", "1h", T0-86400, now), cs, 8))); hs = range(T0, now, 3600); px = {c: {t: v[3] for t, v in (K[c] or {}).items()} for c in cs}
def med(t, h): v = [p[t+h*3600]/p[t]-1 for p in px.values() if t in p and t+h*3600 in p]; return float(np.median(v)) if len(v) > 50 else None
E = []
for c, o in R.items():
    T = sorted(o); last = 0
    for i in range(168, len(T)):
        t = T[i]; w = [o[q] for q in T[i-216 if i >= 216 else 0:i-48]] or [o[T[0]]]; m = np.median(w); pk = max(o[q] for q in T[max(0, i-48):i]); tp = max(T[max(0, i-48):i], key=lambda q: o[q])
        if pk >= max(5*m, 2e-5) and o[t] <= pk/2 and o[T[i-1]] > pk/2 and t-last >= 7*86400: last = t; E.append((c, t, pk, m, tp))
print("событий", len(E), "монет", len({e[0] for e in E}), "ставка на пике, медиана %.4f%% в час" % (100*np.median([e[2] for e in E])) if E else ""); g = lambda t: t//86400
for h in (24, 72):
    v = []
    for c, t, pk, m, tp in E:
        a, b, q = px[c].get(t), px[c].get(t+h*3600), med(t, h)
        if a and b and q is not None: v.append((b/a-1-q-.004, t))
    if len(v) > 5: a = np.array([x[0] for x in v]); print("лонг после пика ставки, %d ч: n %d, сверх рынка после издержек %+.2f%%, медиана %+.2f%%, t %.2f, в плюсе %.0f%%, половины %+.2f/%+.2f" % (h, len(a), 100*a.mean(), 100*np.median(a), ct(a, [g(x[1]) for x in v]), 100*(a > 0).mean(), 100*a[:len(a)//2].mean(), 100*a[len(a)//2:].mean()))
v = [px[c][tp]/px[c][tp-24*3600]-1 for c, t, pk, m, tp in E if tp in px[c] and tp-86400 in px[c]]; print("за сутки до пика ставки цена прошла %+.1f%% (медиана %+.1f%%), n %d" % (100*np.mean(v), 100*np.median(v), len(v)) if v else "")
E.sort(key=lambda e: e[1]); out("loan", "rows", E)
