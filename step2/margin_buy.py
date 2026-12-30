from lib import *
src = open("step2/deadlines.py").read(); exec(src[:src.index("memo = {}")])
def kl(s, a, b): return {x[0]//1000: (float(x[1]), float(x[2]), float(x[3]), float(x[7])) for x in get(f"{BN}/klines", symbol=s, interval="1h", startTime=a*1000, endTime=b*1000, limit=1000, tries=2) or []}
BK = ["ETHUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "LINKUSDT", "AVAXUSDT", "DOTUSDT", "NEARUSDT", "LTCUSDT", "UNIUSDT"]; R = []; print("\nК2б. Снятие с маржи и займов, цены Binance спот, лонг до срока")
for c, t, D, ti in E["К2"]:
    a = (t+3600+3599)//3600*3600; b = min(D//3600*3600, a+7*86400)
    if b-a < 4*3600 or b > now: print("  ", c, day(t), "окно", round((b-a)/3600), "ч — не берём"); continue
    H = kl(c+"USDT", a-86400, b+3*86400)
    if a not in H or b not in H: print("  ", c, "нет цен"); continue
    p = H[a][0]; r = None
    for q in range(a, b, 3600):
        if q in H and H[q][2] <= p*.75: r = -.26; break
    r = H[b][0]/p-1 if r is None else r; bb = [kl(k, a, b) for k in BK]; m = float(np.median([z[b][0]/z[a][0]-1 for z in bb if a in z and b in z])); h0 = t//3600*3600; first = H[a][0]/H[h0][0]-1 if h0 in H else None; aft = H[b+72*3600][0]/H[b][0]-1 if b+72*3600 in H else None
    R.append((c, t, r-.003, r-m, first, aft)); print("   %s %s: до срока %+.1f%%, сверх корзины %+.1f%%, первый час после объявления %s, 72 ч после срока %s" % (c, day(t), 100*(r-.003), 100*(r-m), "%+.1f%%" % (100*first) if first is not None else "—", "%+.1f%%" % (100*aft) if aft is not None else "—"))
g = [x[1]//86400 for x in R]
for nm, j in (("итог", 2), ("сверх корзины", 3)): v = np.array([x[j] for x in sorted(R, key=lambda x: x[1])]); h = len(v)//2; print("%s: n %d, дней %d, среднее %+.2f%%, медиана %+.2f%%, t %.2f, в плюсе %.0f%%, половины %+.2f/%+.2f" % (nm, len(v), len(set(g)), 100*v.mean(), 100*np.median(v), ct([x[j] for x in R], g), 100*(v > 0).mean(), 100*v[:h].mean(), 100*v[h:].mean()))
out("margin_buy", "rows", R)
Z = json.load(open("step2/out/listing/history.json"))+[{**x, "r": x["n"]} for x in json.load(open("step2/out/listing/live.json")) if x.get("n") and "исход" in x["n"] and not x["повтор"]]; W = []; print("\nПосле стопа у листингов: шорт 300 $ без добора, если бы держали 168 ч без стопа")
for x in Z:
    if x["r"]["исход"] != "стоп": continue
    t0 = x["t"]+3600; H = gcandles(x["c"]+"_USDT", "1h", t0//3600*3600, t0+169*3600); e = t0//3600*3600+168*3600
    if e in H and len(H) > 100: v = 1-H[e][0]/x["r"]["вход"]; hi = max(q[1] for u, q in H.items() if u < e)/x["r"]["вход"]-1; W.append((v, hi)); print("   %s %s: без стопа %+.0f%%, максимум против %+.0f%%" % (x["c"], day(x["t"]), 100*v, 100*hi))
W = np.array(W); print("n %d: без стопа в среднем %+.1f%%, со стопом −29%%; вернулись в плюс %.0f%%; против ≥ 100%%: %d" % (len(W), 100*W[:, 0].mean(), 100*(W[:, 0] > 0).mean(), (W[:, 1] >= 1).sum()))
