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
Y = {24: tot(24), 72: tot(72)}; TY = {}
for t in T:
    k = np.where(ok[:, t] & np.isfinite(W[:, 7, t]) & np.isfinite(W[:, 0, t]))[0]
    if len(k) < 60: continue
    m = len(k); R_ = lambda v: rankdata(v)/m; nw = R_(W[k, 7, t]); sc = R_(nw+R_(s7[k, t])); y1 = {h: Y[h][k, t]-np.nanmedian(Y[h][k, t]) for h in Y}
    G_ = {"1 новички": sc > .9, "2 запертые лонги": R_(W[k, 2, t]) > .9, "3 запертые шорты": R_(W[k, 3, t]) > .9, "4 усталые держатели": (W[k, 0, t] >= .7) & (nw < 1/3), "5 платящие шорты": R_(np.nan_to_num(prem24[k, t])) <= .05, "6 старожилы": sc <= .1, "все": np.ones(m, bool)}
    for q in range(10): G_[f"счёт {q*10}–{q*10+10}%"] = (sc > q/10) & (sc <= (q+1)/10)
    for g, u in G_.items():
        for j in np.where(u)[0]: O[g].append((t, y1[24][j], Y[24][k[j], t], y1[72][j], Y[72][k[j], t], abs(y1[24][j])/s7[k[j], t], s7[k[j], t]))
print("\n=== И16. Главный участник ===")
for g, v in O.items():
    v = np.array([x for x in v if np.isfinite(x[1]) and np.isfinite(x[3])]); t = v[:, 0]; a = t < SPLIT; h = SPLIT+(NF-SPLIT)//2; o = []
    for lab, k in (("2025", a), ("2026", ~a)):
        for hh, j in (("24 ч", 1), ("72 ч", 3)): b = (v[k, j] < 0).astype(float); o.append("%s %s: хуже рынка %.1f%% (t %.2f), медиана %+.2f%%, средний шорт %+.2f%%, взлётов ≥25%% %.1f%%, обвалов %.1f%%" % (lab, hh, 100*b.mean(), ct(b-.5, t[k]//(24 if j == 1 else 72)), 100*np.median(v[k, j]), -100*v[k, j+1].mean()-.4, 100*(v[k, j+1] >= .25).mean(), 100*(v[k, j+1] <= -.2).mean()))
    hs = [100*(v[k, 1] < 0).mean() for k in ((~a) & (t < h), (~a) & (t >= h))]; print("  %s | n %d, дней %d, половины 2026: %.1f/%.1f, медианный ход в размахах %.2f, размах %.1f%%\n      " % (g, len(v), len(set(t)), *hs, np.median(v[:, 5]), 100*np.median(v[:, 6])) + "\n      ".join(o), flush=True)
