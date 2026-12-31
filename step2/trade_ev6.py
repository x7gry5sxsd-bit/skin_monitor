"""Взлёт без покупателей, поймать в любую минуту, а не на ровном часе. Правило прежнее: 60 минут ≥ +9%, покупок ≤ 50%, 4 часа ≥ 5 обычных ходов против рынка. Первая минута, когда верно; монета не чаще раза в 24 часа."""
from sixlib import *
nm, P, W, Q, G2, cf = base(); lc, ok, s7, q7 = Q["lc"], Q["ok"], Q["s7"], Q["q7"]; N = lc.shape[1]; M = len(nm); V = "https://data.binance.vision/data/futures/um/daily"
r4 = lc-lag(lc, 4); mk4 = np.array([np.nanmedian(r4[ok[:, t], t]) if ok[:, t].sum() > 40 else 0. for t in range(N)]); ls = np.log(P["lsr"]); hi, lo = np.log(P["h"]), np.log(P["l"]); lo2 = np.fmin(lo, lag(lo, 1)); C = ok & (hi-lo2 >= math.log(1.09)); C[:, :800] = False; C[:, N-30:] = False
need = {(i, int((T0+t*3600)//86400)) for i, t in zip(*np.where(C))}; need |= {(i, d-1) for i, d in need}; need = sorted(need); print("часов-кандидатов", C.sum(), "монето-дней", len(need), flush=True)
def kl(a):
    i, d = a; b = get(f"{V}/klines/{nm[i]}USDT/1m/{nm[i]}USDT-1m-{day(d*86400)}.zip", raw=True, tries=4)
    if not b: return None
    z = zipfile.ZipFile(io.BytesIO(b)); o = np.full((1440, 3), np.nan, np.float64)
    for l in z.read(z.namelist()[0]).decode().splitlines():
        p = l.split(",")
        if p[0].isdigit(): j = (int(p[0])//1000-d*86400)//60; 0 <= j < 1440 and o.__setitem__(j, (float(p[4]), float(p[7]), float(p[10])))
    return a, o
by = collections.defaultdict(dict)
for r in pmap(kl, need, 40):
    if r: by[r[0][0]][r[0][1]] = r[1]
print("загружено", sum(map(len, by.values())), flush=True); E = []; ck = lambda x: np.concatenate([[0], np.cumsum(np.nan_to_num(x))]); ntr = 0
for i, D in by.items():
    last = -10**12
    for d in sorted(D):
        if d-1 not in D: continue
        a = np.concatenate([D[d-1], D[d]]); c = a[:, 0]; f = np.maximum.accumulate(np.where(np.isfinite(c), np.arange(2880), 0)); c = np.log(c[f]); q, b = ck(a[:, 1]), ck(a[:, 2]); j = np.arange(1440, 2880); r60, r240 = c[j]-c[j-60], c[j]-c[j-240]; sh = (b[j+1]-b[j-59])/np.maximum(q[j+1]-q[j-59], 1e-9); te = d*86400+(j-1440+1)*60; h = (te-T0)//3600-1; g = (h > 800) & (h < N-28); h_ = np.clip(h, 0, N-1); k = np.where(g & (r60 >= math.log(1.09)) & (sh <= .5) & (r240-mk4[h_] >= 5*s7[i, h_]*math.sqrt(4/24)) & ok[i, h_] & (q[j+1]-q[j-59] > 0))[0]; ntr += len(k)
        for x in k:
            if te[x]-last < 86400: continue
            last = te[x]; t = int(h[x]); E.append(dict(w=6, c=nm[i], t=int(T0+(t+1)*3600), m=int((te[x]-T0-(t+1)*3600)//60), sc=None, s7=round(float(s7[i, t]), 5), W=[round(float(v), 4) for v in W[i, :, t]], pr=round(1e4*float(np.nanmean(P["prem"][i, t-23:t+1])), 2) if np.isfinite(P["prem"][i, t-23:t+1]).any() else 0., ls=round(float(ls[i, t]), 3), r=[round(float(r60[x]), 4), round(float(r240[x]), 4)]+[round(float(lc[i, t]-lc[i, t-w]), 4) for w in (24, 168)], sh=round(float(sh[x]), 4), q=round(float(q7[i, t]*24/1e6), 2), acc=0., age=int(np.isfinite(lc[i, :t+1]).sum()), f=[round(float(1e6*(cf[i, t+1+v]-cf[i, t+1]))) for v in range(27)]))
E.sort(key=lambda e: (e["t"], e["c"])); [e.update(sc=e["sc"] if e["sc"] is not None else float("nan")) for e in E]; print("минут с условием", ntr, "входов", len(E), collections.Counter(day(e["t"])[:4] for e in E)); json.dump(E, gzip.open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/ev.json.gz", "wt"), ensure_ascii=False)
