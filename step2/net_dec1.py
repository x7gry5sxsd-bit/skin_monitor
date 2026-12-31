"""Рынок без метронома: 1 декабря 2026 (и для сверки 1 ноября, когда он ещё жил). Стакан — архив Gate, сделки — Tardis, те же правила."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]; import pickle, warnings; warnings.simplefilter("ignore")
from lib import *
import net as X, netwx as W, netrun as N
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=48, pool_maxsize=48)); A = X.A; CT = {x["name"][:-5]: x for x in get(f"{G}/futures/usdt/contracts") if x["name"].endswith("_USDT")}; mod = pickle.load(open("step2/out/net_wx/wx.pkl", "rb"))["mod"]; q = (1, 1, .6, 18000, 1, 1)
V = [("главный", q, {}), ("прогноз", (1, 2)+q[2:], {}), ("без погоды", (1, 0, 0., 18000, 1, 1), {}), ("в очередь", (0,)+q[1:], {}), ("меня перебивают", q, dict(jump=True)), ("идеал", (1, 3)+q[2:], {})]
gz = lambda b: gzip.decompress(b) if b else None; raw = lambda u, t=3: get(u, raw=True, tries=t); ex = ThreadPoolExecutor(24)
for y, m, pm in ((2026, 6, "202605"), (2026, 11, "202610"), (2026, 12, "202611")):
    mo = f"{y}{m:02d}"; t0 = ts(y, m, 1); TM = ts(int(pm[:4]), int(pm[4:]), 1); T1 = t0+86400; R_ = collections.defaultdict(list); ro = []
    def tard(c):
        b = raw(f"https://datasets.tardis.dev/v1/gate-io-futures/trades/{y}/{m:02d}/01/{c}_USDT.csv.gz")
        if not b: return None
        L = [l.split(",") for l in gzip.decompress(b).decode().splitlines()[1:]]; o = np.array([(int(l[2])/1e6, float(l[6]), float(l[7])*(1 if l[5] == "buy" else -1)) for l in L if t0 <= int(l[2])/1e6 < T1]); return o[np.argsort(o[:, 0], kind="stable")] if len(o) else None
    def cand(c, o):
        O = W.candles([raw(f"{A}/candlesticks_1m/{pm}/{c}_USDT-{pm}.csv.gz")], TM, T1)
        if O is None or o is None: return None
        n0 = (t0-TM)//60; k = ((o[:, 0]-t0)//60).astype(int); last = O[n0-1, 3]
        for i in range(1440):
            z = o[np.searchsorted(k, i):np.searchsorted(k, i+1)]
            if len(z): O[n0+i] = (z[0, 1], z[:, 1].max(), z[:, 1].min(), z[-1, 1], np.abs(z[:, 2]).sum()); last = z[-1, 1]
            else: O[n0+i] = (last, last, last, last, 0)
        return O
    oB = tard("BTC"); BR = W.base(cand("BTC", oB)); bg = N.btc_grid(oB, t0); names = [c for c in CT if c != "BTC"]
    def pre(c):
        b = raw(f"{A}/candlesticks_1m/{pm}/{c}_USDT-{pm}.csv.gz", 2)
        if not b: return None
        z = [l.split(",") for l in gzip.decompress(b).decode().splitlines()]; v = sum(float(x[1])*float(x[2]) for x in z)*float(CT[c]["quanto_multiplier"] or 0)/30/1e6; return c, v
    U = [x for x in pmap(pre, names, 24) if x and x[1] >= .3]; TRD = [c for c, v in U if CT[c].get("contract_type")]; CR = [c for c, v in sorted(U, key=lambda x: -x[1]) if not CT[c].get("contract_type")][5:85]; print(mo, "акций", len(TRD), "крипты", len(CR), flush=True)
    for c in TRD+CR:
        tr = c in TRD; QM = float(CT[c]["quanto_multiplier"] or 0); mn = float(CT[c].get("order_size_min") or 1)
        try:
            o = tard(c); O = cand(c, o); f = list(ex.map(lambda h: gz(raw(f"{A}/orderbooks/{mo}/{c}_USDT-{mo}01{h:02d}.csv.gz")), range(24)))
            if O is None: continue
            g = N.day(f, o, W.base(O), BR, mod, t0, TM, int(tr), bg, [])
        except Exception as e: print("сбой", c, repr(e)[:90]); continue
        if g is None: continue
        px = float(np.exp(np.median(g["lm"])))*g["tick"]; ro.append((tr, g["rb"].mean())); sp = float(np.median((1e4*(g["BA"]-g["BB"])/((g["BB"]+g["BA"])/2+g["lo"]))[g["v"]]))
        if QM*px*mn > 65 or sp < 3: continue
        Un = max(round(50/(QM*px*mn)), 1)*QM*px*mn
        for nm, z, kw in V: r, qt = N.run(g, z, Un, QM, **kw); R_[(tr, nm)].append((c, len(r), float(r[:, 3].sum()*Un), float(r[:, 7].sum()), float((r[:, 4] > 0).sum()), sp))
    for tr, lab in ((True, "акции"), (False, "крипта")):
        x = [v for t, v in ro if t == tr]; print(f"  {lab}: метроном {np.median(x):.0%} сделок (середина по рынкам), рынков со спредом от 3 б.п. {len(R_[(tr, 'главный')])}")
        for nm, _, _ in V: z = R_[(tr, nm)]; n = sum(a[1] for a in z); p = sum(a[2] for a in z); v = sum(a[3] for a in z); n and print(f"    {nm}: сделок {n}, итог {p:+.2f} $, на $ {1e4*p/max(v, 1e-9):+.2f} б.п., рынков в плюсе {sum(a[2] > 0 for a in z)} из {sum(a[1] > 0 for a in z)}, по рынку {sum(a[4] for a in z)/n:.0%}", flush=True)
