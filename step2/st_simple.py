from slib import *
import re, pickle
from sklearn.ensemble import HistGradientBoostingRegressor
nm, P, W, Q = build(); lc, ok, s7, q7 = Q["lc"], Q["ok"], Q["s7"], Q["q7"]; N = lc.shape[1]; V = "https://data.binance.vision/data/futures/um/monthly/fundingRate"; MO = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:-1]; NF = (ts(2026, 12, 1)-T0)//3600; FU = np.zeros_like(lc)
def fz(a):
    i, m = a; b = get(f"{V}/{nm[i]}USDT/{nm[i]}USDT-fundingRate-{m}.zip", raw=True, tries=4)
    if not b: return i, None
    f = zipfile.ZipFile(io.BytesIO(b)); return i, [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines()]
got = 0
for r in pmap(fz, [(i, m) for i in range(len(nm)) for m in MO], 32):
    if not r or r[1] is None: continue
    got += 1
    for p in r[1]:
        try: h = (int(p[0])//1000+60)//3600-T0//3600; FU[r[0], h-1] += float(p[2])                # выплата в 08:00 достаётся тому, кто держал час 07–08
        except Exception: pass
print("файлов фандинга", got, "среднее |ставки| в сутки %.3f%%" % (100*np.abs(FU[:, :NF]).sum()/np.isfinite(lc[:, :NF]).sum()*24), flush=True)
cf = np.concatenate([np.zeros((len(nm), 1)), np.cumsum(FU, 1)], 1); D1 = 1
def total(h, d=D1):                                                 # ход и выплаты за часы (t+d, t+d+h]
    r = np.full_like(lc, np.nan); f = np.full_like(lc, np.nan); r[:, :N-h-d] = np.expm1(lc[:, h+d:]-lc[:, d:N-h])[:, :N-h-d]; f[:, :N-h-d] = (cf[:, h+d+1:]-cf[:, d+1:N-h+1])[:, :N-h-d]; return r, f
def exc(x):
    m = np.full(N, np.nan)
    for t in range(N):
        v = x[ok[:, t], t]; v = v[np.isfinite(v)]
        if len(v) >= 40: m[t] = np.median(v)
    return x-m, m
loi, ls, lt_ = np.log(P["oi"]), np.log(P["lsr"]), np.log(P["top"]); cq, ctb, cp = (np.concatenate([np.zeros((len(nm), 1)), np.cumsum(np.nan_to_num(P[k]), 1)], 1) for k in ("q", "tb", "prem")); mk = np.cumsum(np.nan_to_num(np.array([np.nanmedian(np.where(ok[:, t], Q["r1"][:, t], np.nan)) if ok[:, t].sum() > 40 else 0 for t in range(N)]))); age = np.cumsum(np.isfinite(lc), 1)


z = np.nan_to_num(W[:, 7]); prem24 = roll(P["prem"], 24, "mean"); T = np.arange(743+1, NF-73, 24); T = T-(T % 24)+23; O = collections.defaultdict(list)
def tot(h):
    r = np.full_like(lc, np.nan); r[:, :N-h-1] = np.expm1(lc[:, h+1:]-lc[:, 1:N-h])[:, :N-h-1]-(cf[:, h+2:]-cf[:, 2:N-h+1])[:, :N-h-1]; return r

Y = {24: tot(24), 72: tot(72)}; O = collections.defaultdict(list); IN = []; q24 = Q["q7"]; OT = np.log(P["oi"]*P["c"]/(q7*24)); r7 = lc-lag(lc, 168)
for t in T:
    k = np.where(ok[:, t] & np.isfinite(W[:, 7, t]) & np.isfinite(W[:, 0, t]))[0]
    if len(k) < 60: continue
    m = len(k); R_ = lambda v: rankdata(np.nan_to_num(v))/m; nw, sg = R_(W[k, 7, t]), R_(s7[k, t]); y = {h: (Y[h][k, t] < np.nanmedian(Y[h][k, t])).astype(float) for h in Y}; fin = np.isfinite(Y[24][k, t]) & np.isfinite(Y[72][k, t])
    for lab, v in (("размах один", sg), ("новички одни", nw), ("вместе", R_(nw+sg)), ("оборот к ОИ", R_(-OT[k, t])), ("ход недели", R_(r7[k, t]))):
        for e, u in (("верх", v > .9), ("низ", v <= .1)):
            for j in np.where(u & fin)[0]: O[(lab, e)].append((t, y[24][j], y[72][j]))
    d = np.minimum((sg*10).astype(int), 9)
    for g in range(10):
        j = np.where((d == g) & fin)[0]
        if len(j) >= 6: rk = rankdata(nw[j])/len(j); [IN.append((t, g, rk[a], y[24][b], y[72][b])) for a, b in enumerate(j)]
print("\n=== И18. История или простое правило ===")
for (lab, e), v in O.items(): v = np.array(v); a = v[:, 0] < SPLIT; print("   %s, %s 10%%: хуже рынка 24 ч 2025 %.1f%% (t %.1f), 2026 %.1f%% (t %.1f); 72 ч 2026 %.1f%%" % (lab, e, 100*v[a, 1].mean(), ct(v[a, 1]-.5, v[a, 0]), 100*v[~a, 1].mean(), ct(v[~a, 1]-.5, v[~a, 0]), 100*v[~a, 2].mean()))
IN = np.array(IN); a = IN[:, 0] < SPLIT
for lab, k in (("2025", a), ("2026", ~a), ("2026-1", ~a & (IN[:, 0] < SPLIT+4000)), ("2026-2", ~a & (IN[:, 0] >= SPLIT+4000))):
    for hh, j in (("24 ч", 3), ("72 ч", 4)): z = IN[k]; up_, dn = z[:, 2] > 2/3, z[:, 2] <= 1/3; w = up_ | dn; gm = np.array([z[z[:, 1] == g, j].mean() for g in range(10)])[z[:, 1].astype(int)]; b, tv = slope_t((z[:, j]-gm)[w], up_[w].astype(float), z[w, 0]); print("   внутри одинакового размаха, %s %s: много новичков %.1f%%, мало %.1f%%, разность %+.1f п.п., t %.2f" % (lab, hh, 100*z[up_, j].mean(), 100*z[dn, j].mean(), 100*b, tv))
z = IN[~a]; print("   по десятым размаха, 24 ч 2026 (много − мало новичков, п.п.):", [round(100*(z[(z[:, 1] == g) & (z[:, 2] > 2/3), 3].mean()-z[(z[:, 1] == g) & (z[:, 2] <= 1/3), 3].mean()), 1) for g in range(10)])
