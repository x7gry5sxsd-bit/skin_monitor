from lib import *
import re
sp = get(f"{G}/spot/tickers"); fu = {x["contract"]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; TV = collections.defaultdict(float); cn = {x["name"] for x in contracts()}
for x in sp:
    m = re.fullmatch(r"(.+?)(3L|3S|5L|5S)_USDT", x["currency_pair"])
    if m and m[1] + "_USDT" in cn: TV[m[1] + "_USDT"] += float(x.get("quote_volume") or 0)
cs = [c for c in TV if fu.get(c, 0) >= 1e6]; now = int(time.time()); K = dict(zip(cs, pmap(lambda c: gcandles(c, "5m", now - 34*86400, now), cs, 6))); sh = {c: TV[c]/fu[c] for c in cs}; q1, q2 = np.quantile(list(sh.values()), [1/3, 2/3]); print("монет", len(cs), "оборот токенов к фьючерсу: трети", round(q1, 3), round(q2, 3))
R = []
for c in cs:
    k = K[c]
    for t in range((now - 33*86400)//3600*3600, now - 7200, 3600):
        a, b, p = k.get(t), k.get(t+300), k.get(t-86400)
        if a and b and p and abs(a[0]/p[0]-1) >= .03: s = np.sign(a[0]/p[0]-1); R.append(((t % 86400)//3600, s*(a[3]/a[0]-1), s*(k[t+1800][0]/a[3]-1) if t+1800 in k else np.nan, t//86400, 0 if sh[c] <= q1 else 1 if sh[c] <= q2 else 2, s*(a[0]/k[t-900][0]-1) if t-900 in k else np.nan, a[4]))
h, x, y, d, g, z = [np.array([r[i] for r in R], float) for i in range(6)]
print("ход по направлению суток в первые 5 минут часа, %: час → среднее (t по дням)"); print({int(q): (round(100*x[h == q].mean(), 3), round(ct(x[h == q], d[h == q]), 1)) for q in range(24)})
for n in range(3):
    k = (h == 16) & (g == n); o = (h != 16) & (g == n); print("треть по обороту токенов %d: 16:00 %+.3f%% (n %d, t %.2f), другие часы %+.3f%%; за 15 мин до %+.3f%%, за 25 мин после %+.3f%%" % (n+1, 100*x[k].mean(), k.sum(), ct(x[k], d[k]), 100*x[o].mean(), 100*np.nanmean(z[k]), 100*np.nanmean(y[k])))
D = [x[(h == 16) & (d == q)].mean() - x[(h != 16) & (d == q)].mean() for q in set(d) if ((h == 16) & (d == q)).sum() > 3]; D = np.array(D); print("П2: 16:00 минус другие часы того же дня %+.3f%%, t %.2f, дней %d" % (100*D.mean(), D.mean()/(D.std(ddof=1)/math.sqrt(len(D))), len(D)))
