"""Живая сделка: список входов по пяти причинам. Правила — PREREG_TRADE.md."""
from sixlib import *
nm, P, W, Q, G2, cf = base(); lc, ok, s7, q7, r1 = Q["lc"], Q["ok"], Q["s7"], Q["q7"], Q["r1"]; N = lc.shape[1]; M = len(nm)
cs_ = lambda a: np.concatenate([np.zeros((M, 1)), np.cumsum(np.nan_to_num(a), 1)], 1); S_ = lambda C, k: np.concatenate([np.full((M, k-1), np.nan), C[:, k:]-C[:, :-k]], 1); cg = cs_(G2[:, 0]); pr24 = np.where(np.isfinite(P["prem"]), S_(cs_(P["prem"]), 24)/24, np.nan); r4 = lc-lag(lc, 4); ls = np.log(P["lsr"]); mk4 = np.full(N, np.nan); mk1 = np.zeros(N)
hx = np.full_like(lc, np.nan); hx[:, 47:] = np.nanmax(sw(np.nan_to_num(P["h"], nan=0), 48, 1), -1); acc = np.log((S_(cg, 6)/6+1e-5)/((S_(cg, 24)-S_(cg, 6))/18+1e-5)); b1 = P["tb"]/P["q"]-.5; E = []; last = {}; cnt = collections.Counter(); SCR = np.full(lc.shape, np.nan, np.float32); LT = {}
for t in range(800, N-30):
    k, sc = score(W[:, 7], s7, ok, t); u = ok[:, t]
    if u.sum() < 40: continue
    mk1[t] = np.nanmean(np.where(u, r1[:, t], np.nan)); mk4[t] = np.nanmedian(r4[u, t])
    if sc is None: continue
    SCR[k, t] = sc; z = dict(zip(k, sc)); p = pr24[:, t]; pv = np.where(u & np.isfinite(p), p, np.inf); m = np.isfinite(pv).sum(); pk = set(np.argsort(pv)[:max(int(.05*m), 1)]) if m >= 40 else set(); nk = [i for i in k if z[i] > .9]; lt_ = np.quantile([ls[i, t] for i in nk if np.isfinite(ls[i, t])], 1/3) if sum(np.isfinite(ls[i, t]) for i in nk) >= 3 else -9
    for i in np.where(u)[0]:
        c = []
        if z.get(i, 0) > .9: c.append(1)
        if i in pk and p[i] < 0 and z.get(i, 0) <= .9: c.append(2)
        if r1[i, t] >= math.log(1.09) and b1[i, t] <= 0 and r4[i, t]-mk4[t] >= 5*s7[i, t]*math.sqrt(4/24): c.append(3)
        if z.get(i, 1) <= .1: c.append(4)
        if z.get(i, 0) > .9 and acc[i, t] > 0 and P["c"][i, t] >= .97*hx[i, t] and ls[i, t] <= lt_: c.append(5)
        for w in c:
            if t-last.get((i, w), -99) < 24: continue
            last[i, w] = t; cnt[w, (T0+t*3600)//31536000+1970] += 1; E.append(dict(w=w, c=nm[i], t=int(T0+(t+1)*3600), sc=round(float(z.get(i, np.nan)), 3), s7=round(float(s7[i, t]), 5), W=[round(float(x), 4) for x in W[i, :, t]], pr=round(1e4*float(p[i]), 2), ls=round(float(ls[i, t]), 3), r=[round(float(lc[i, t]-lc[i, t-h]), 4) if t >= h else None for h in (1, 4, 24, 168)], q=round(float(q7[i, t]*24/1e6), 2), acc=round(float(acc[i, t]), 3), age=int(np.isfinite(lc[i, :t+1]).sum()), f=[round(float(1e6*(cf[i, t+1+h]-cf[i, t+1]))) for h in range(0, 27)]))
r = np.random.default_rng(20261231); mi = r.integers(0, 60, len(E))
for e, a in zip(E, mi): e["m"] = int(a)
print("входов", len(E)); [print("  ", k, v) for k, v in sorted(cnt.items())]
json.dump(E, gzip.open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/ev.json.gz", "wt"), ensure_ascii=False)
R24 = np.expm1(lc-lag(lc, 24)); new = SCR > .9
day_ = dict(t=[int(T0+(t+1)*3600) for t in range(N)], mk=[round(float(x), 6) for x in mk1], n=[int(x) for x in ok.sum(0)], big=[round(float(np.nanmean(R24[ok[:, t], t] >= .25)), 4) if ok[:, t].sum() > 40 else 0 for t in range(N)], infl=[round(float(np.nanmedian(W[ok[:, t], 7, t])), 4) if ok[:, t].sum() > 40 else 0 for t in range(N)], dis=[round(float(np.nanstd(R24[ok[:, t], t])), 4) if ok[:, t].sum() > 40 else 0 for t in range(N)], ls=[round(float(np.nanmedian(ls[ok[:, t], t])), 4) if np.isfinite(ls[ok[:, t], t]).sum() > 20 else 0 for t in range(N)], pr=[round(float(1e4*np.nanmedian(pr24[ok[:, t], t])), 3) if np.isfinite(pr24[ok[:, t], t]).sum() > 20 else 0 for t in range(N)])
json.dump(day_, gzip.open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/mk.json.gz", "wt"))
for w in range(1, 6):
    e = [x for x in E if x["w"] == w]; sd = -1 if w <= 3 else 1; ix = {n: i for i, n in enumerate(nm)}
    for y in sorted({day(x["t"])[:4] for x in e}):
        f = [x for x in e if day(x["t"])[:4] == y]; v, g = [], []
        for x in f:
            i, t = ix[x["c"]], (x["t"]-T0)//3600-1
            if np.isfinite(lc[i, t+25]) and np.isfinite(lc[i, t+1]): v.append(sd*(np.expm1(lc[i, t+25]-lc[i, t+1])-(cf[i, t+26]-cf[i, t+2]))-.004); g.append(t//24)
        if len(v) > 20: v = 100*np.array(v); print("причина %d, %s: n %d, сырой остаток 24 ч %+.2f%% (t %.2f), медиана %+.2f, в плюсе %.0f%%, ход ≥25%% против: %.1f%%, худший %.0f%%" % (w, y, len(v), v.mean(), ct(v, g), np.median(v), 100*(v > 0).mean(), 100*(v < -25).mean(), v.min()))
