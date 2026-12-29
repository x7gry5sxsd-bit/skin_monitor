from lib import *
now = int(time.time())//86400*86400; C = contracts(); print("фьючерсов", len(C))
def f(x):
    c = x["name"]; k = gcandles(c, "1d", ts(2021,1,1), now); return c, float(x.get("create_time") or x.get("launch_time") or 0), k
D = [r for r in pmap(f, C, 8) if r and len(r[2]) > 40]
R = collections.defaultdict(dict)
for c, t0, k in D:
    T = sorted(k); a0 = T[0]
    for a, b in zip(T, T[1:]):
        if b - a == 86400 and k[b][4] >= 2e5: R[b][c] = (k[b][3]/k[a][3]-1, (b-a0)//86400, a0)
rows = []
for d, m in R.items():
    if len(m) < 40: continue
    md = np.median([v[0] for v in m.values()]); rows += [(d, c, v[0]-md, v[1], v[2]) for c, v in m.items() if v[2] > ts(2021,1,10)]
d = np.array([r[0] for r in rows]); x = np.clip(np.array([r[2] for r in rows]), -.5, .5); a = np.array([r[3] for r in rows]); mo = d//(30*86400); print("монето-дней", len(rows), "монет", len({r[1] for r in rows}))
print("ход сверх рынка в сутки по возрасту фьючерса (недели): среднее %, t по месяцам")
for w0, w1 in ((0,1),(1,2),(2,3),(3,4),(4,6),(6,9),(9,13),(13,20),(20,26),(26,35),(35,43),(43,48),(48,52),(52,56),(56,61),(61,70),(70,87),(87,104),(104,156)):
    k = (a >= 7*w0) & (a < 7*w1); print("  %d–%d нед: n %d, %+.3f%% в сутки, t %.2f" % (w0, w1, k.sum(), 100*x[k].mean(), ct(x[k], mo[k])))
b, q = (a >= 335) & (a < 365), (a >= 365) & (a < 395); coins = np.array([r[1] for r in rows]); df = []
for c in set(coins[b]) & set(coins[q]):
    i, j = b & (coins == c), q & (coins == c)
    if i.sum() >= 20 and j.sum() >= 20: df.append((x[i].mean()-x[j].mean(), d[j].min()//(30*86400)))
v = np.array([z[0] for z in df]); print("М1: монет %d, разница (30 дн до − 30 дн после годовщины) %+.3f%% в сутки, t по месяцам %.2f, >0 у %.0f%%" % (len(v), 100*v.mean(), ct(v, [z[1] for z in df]), 100*(v > 0).mean()))
pl = []
for s in range(150, 700, 30):
    if abs(s-365) < 45: continue
    b, q = (a >= s-30) & (a < s), (a >= s) & (a < s+30); w = [x[b & (coins == c)].mean() - x[q & (coins == c)].mean() for c in set(coins[b]) & set(coins[q])]; pl.append((s, round(100*float(np.nanmean(w)), 3)))
print("плацебо: та же разница вокруг других возрастов", pl)
