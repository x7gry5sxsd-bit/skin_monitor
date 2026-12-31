"""Рынок альтов без всяких причин: сколько дал бы шорт обычной монеты в любой день, и те же причины Кореи за вычетом рынка."""
from edgelib import *
nm, P, W, Q, G2, cf = prep(); lc, ok = Q["lc"], Q["ok"]; N = lc.shape[1]; Y = lambda t: time.gmtime(T0+t*3600).tm_year; ix = {c: i for i, c in enumerate(nm)}
for h in (72, 168):
    o = collections.defaultdict(list)
    for t in range(1500, N-h-2, 24):
        k = np.where(ok[:, t] & np.isfinite(lc[:, t+1+h]))[0]
        if len(k) < 30: continue
        r = np.expm1(lc[k, t+1+h]-lc[k, t+1]); f = cf[k, min(t+2+h, N)]-cf[k, t+2]; o[Y(t)].append((np.median(r), r.mean(), np.mean(-(r-f))-.004))
    for y_, v in sorted(o.items()): v = np.array(v); print("%d, %d ч: любая монета в любой день — медиана %+.2f%%, среднее %+.2f%%, шорт всего рынка после фандинга и издержек %+.2f%%" % (y_, h, *100*v.mean(0)))
if ERA == "new":
    E = json.load(open("step2/out/kr/events.json"))["переплата5"]; FX = {c.replace("1000", ""): c for c in nm}; q = []
    for c, t, v in E:
        i = ix.get(FX.get(c, c)); a = (t+3600-T0)//3600
        if i is None or a+73 >= N or not np.isfinite(P["o"][i, a]) or not np.isfinite(lc[i, a+71]): continue
        p0 = P["o"][i, a]; r = None; x = a+72
        for z in range(a, a+72):
            if P["h"][i, z] >= p0*1.28: r = -.2928; x = z+1; break
        r = 1-math.exp(lc[i, a+71])/p0 if r is None else r; m = np.median(np.expm1(lc[ok[:, a-1], a+71]-lc[ok[:, a-1], a-1])[np.isfinite(lc[ok[:, a-1], a+71])]); q.append((T0+a*3600, r+cf[i, min(x, N)]-cf[i, a]-.004, m))
    q = np.array(q); g = (q[:, 0]//604800).tolist(); print("переплата ≥5%%: n %d, шорт 72 ч сырой %+.2f%% (t %.2f) = рынок %+.2f + монета %+.2f (t %.2f)" % (len(q), 100*q[:, 1].mean(), ct(q[:, 1], g), -100*q[:, 2].mean(), 100*(q[:, 1]+q[:, 2]).mean(), ct(q[:, 1]+q[:, 2], g)))
