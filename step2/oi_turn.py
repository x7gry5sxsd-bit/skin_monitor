from lib import *
A = "https://data.binance.vision/data/futures/um"; S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
import re
def syms():
    o, mk = [], ""
    while True:
        b = get(S3, raw=True, delimiter="/", prefix="data/futures/um/monthly/klines/", marker=mk).decode(); p = re.findall(r"<Prefix>data/futures/um/monthly/klines/([^/<]+)/</Prefix>", b); o += p
        if "<IsTruncated>true" not in b or not p: return [x for x in o if x.endswith("USDT")]
        mk = "data/futures/um/monthly/klines/" + p[-1] + "/"
def z(u):
    b = get(u, raw=True, tries=3)
    if not b: return []
    q = zipfile.ZipFile(io.BytesIO(b)); return [l.split(",") for l in q.read(q.namelist()[0]).decode().splitlines()]
sy = syms(); print("фьючерсов Binance за всё время", len(sy)); MN = [(y, m) for y in range(2021, 2027) for m in range(1, 13) if (2021, 11) <= (y, m) <= (2026, 7)]
def kl(s):
    o = {}
    for y, m in MN:
        for p in z(f"{A}/monthly/klines/{s}/1d/{s}-1d-{y}-{m:02d}.zip"):
            if p[0].isdigit(): o[int(p[0])//86400000] = (float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7]))
    return s, o
K = {s: o for s, o in (r for r in pmap(kl, sy, 24) if r) if len(o) > 40}; print("рядов", len(K))
def fr(s):
    o = []
    for y, m in MN:
        for p in z(f"{A}/monthly/fundingRate/{s}/{s}-fundingRate-{y}-{m:02d}.zip"):
            if p[0].isdigit(): o.append((int(p[0])/86400000, float(p[2])))
    return s, np.array(sorted(o)) if o else None
FR = dict(r for r in pmap(fr, list(K), 24) if r); D0, D1 = ts(2022,1,3)//86400, ts(2026,7,1)//86400; DS = list(range(D0, D1, 3))
def feat(s, d):
    k = K[s]
    if any(q not in k for q in range(d-30, d+4)): return None
    v = k[d-1][4]; v7 = np.mean([k[q][4] for q in range(d-7, d)])
    if v7 < 5e6: return None
    r = [math.log(k[q][3]/k[q-1][3]) for q in range(d-7, d)]; rg = np.mean([math.log(k[q][1]/k[q][2]) for q in range(d-7, d)]); f = FR.get(s); f7 = f[(f[:, 0] > d-7) & (f[:, 0] <= d+.001), 1].sum() if f is not None and len(f) else np.nan
    return [d, s, rg, v, f7, k[d][3]/k[d][0]-1, k[d+2][3]/k[d][0]-1, k[d-1][3]/k[d-1][0]-1]
R = [x for d in DS for s in K for x in [feat(s, d)] if x]; print("монето-дней до загрузки ОИ", len(R))
def oi(x):
    d = day((x[0]-1)*86400); q = [p for p in z(f"{A}/daily/metrics/{x[1]}/{x[1]}-metrics-{d}.zip") if len(p) > 3 and p[0][:2] == "20"]; return x + [float(q[-1][3])] if q else None
R = [x for x in pmap(oi, R, 32) if x and x[-1] > 0]; print("с открытым интересом", len(R), day(R[0][0]*86400), day(R[-1][0]*86400))
d = np.array([x[0] for x in R]); rg, v, f7, r1, r3, pr = np.array([[x[2], x[3], x[4], x[5], x[6], x[7]] for x in R], float).T; o = np.log(np.array([x[8] for x in R])/v)
def ls(nm, sig, ret, topq, cost=.004, extra=None):
    q = []; lo, hi = [], []
    for u in np.unique(d):
        k = np.where((d == u) & np.isfinite(sig))[0]
        if len(k) < 50: continue
        md = np.median(ret[k]); 
        if topq: k = k[rg[k] >= np.quantile(rg[k], 1-topq)]
        s = sig[k]; a, b = k[s >= np.quantile(s, 2/3)], k[s <= np.quantile(s, 1/3)]; q.append(ret[a].mean()-ret[b].mean()); hi.append((ret[a].mean()-md, np.median(ret[a])-md)); lo.append((ret[b].mean()-md, np.median(ret[b])-md))
    q = np.array(q); h = len(q)//2; T = lambda a: a.mean()/(a.std(ddof=1)/math.sqrt(len(a))); hi, lo = np.array(hi), np.array(lo)
    print("%s: дней %d, разница %+.3f%%, t %.2f, половины %+.3f / %+.3f, после издержек %+.3f%% | верх: среднее %+.2f%%, медиана %+.2f%% | низ: среднее %+.2f%%, медиана %+.2f%%" % (nm, len(q), 100*q.mean(), T(q), 100*q[:h].mean(), 100*q[h:].mean(), 100*(q.mean()-2*cost/2-cost), 100*hi[:, 0].mean(), 100*hi[:, 1].mean(), 100*lo[:, 0].mean(), 100*lo[:, 1].mean())); return q
ls("О1 ОИ/оборот, размашистые, 24 ч", o, r1, .2); ls("О2 фандинг 7 дн, размашистые, 24 ч", f7, r1, .2); ls("О3 ОИ/оборот, все, 24 ч", o, r1, None); ls("О4 ОИ/оборот, размашистые, 72 ч", o, r3, .2)
print("разведка:"); ls("фандинг, размашистые, 72 ч", f7, r3, .2); ls("фандинг, все, 72 ч", f7, r3, None); ls("размах 7 дн, все, 24 ч", rg, r1, None); ls("размах 7 дн, все, 72 ч", rg, r3, None); ls("прошлые сутки, размашистые, 24 ч", pr, r1, .2)
yr = np.array([day(x*86400)[:4] for x in d])
for y in sorted(set(yr)):
    k = yr == y; D_, rr = d[k], None; q = []
    for u in np.unique(D_):
        i = np.where(d == u)[0]
        if len(i) < 50: continue
        i = i[rg[i] >= np.quantile(rg[i], .8)]; q.append((r1[i[o[i] >= np.quantile(o[i], 2/3)]].mean()-r1[i[o[i] <= np.quantile(o[i], 1/3)]].mean(), np.nanmean(r1[i[f7[i] >= np.nanquantile(f7[i], 2/3)]])-np.nanmean(r1[i[f7[i] <= np.nanquantile(f7[i], 1/3)]])))
    q = np.array(q); print("  ", y, len(q), "О1 %+.2f%%, О2 %+.2f%%" % tuple(100*q.mean(0)) if len(q) else "мало")
