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

D0 = ts(2025, 2, 3); w0 = (D0-T0)//3600; NEW = np.full_like(lc, np.nan); z = np.nan_to_num(W[:, 7]); c_ = np.concatenate([np.zeros((len(nm), 1)), np.cumsum(z, 1)], 1); NEW[:, 23:] = (c_[:, 24:]-c_[:, :-24])/24
def port(stop, lo=.2, only=None):
    out_, hold = [], {}
    for t in range(w0-1, NF-169, 168):
        k = np.where(ok[:, t] & np.isfinite(NEW[:, t]) & (W[:, 7, t] >= 0) & np.isfinite(lc[:, t+1]))[0]
        if len(k) < 60: continue
        sc = rankdata(NEW[k, t])+rankdata(s7[k, t]); if_ = np.argsort(sc); n = int(len(k)*lo); L, S = k[if_[:n]], k[if_[-n:]]; new = {}
        for side, g in ((1, L), (-1, S)):
            if only and side != only: continue
            v = 1/s7[g, t]; v = v/v.sum()
            for i, x in zip(g, v): new[i] = side*x
        turn = sum(abs(new.get(i, 0)-hold.get(i, 0)) for i in set(new) | set(hold)); pl = -.0015*turn; legs = {1: 0.0, -1: 0.0}; wc = []; hold = {}
        for i, x in new.items():
            a, b = t+1, t+169; e = b
            while e > a and not np.isfinite(lc[i, e]): e -= 1
            r = math.expm1(lc[i, e]-lc[i, a]); f = cf[i, e+1]-cf[i, a+1]
            if stop and x < 0:
                hh = np.where(P["h"][i, a+1:e+1]/P["c"][i, a] >= 1+stop)[0]
                if len(hh): e = a+1+hh[0]; r = stop+.02; f = cf[i, e]-cf[i, a+1]
            q = x*(r-f); legs[1 if x > 0 else -1] += q; pl += q; wc.append((q, nm[i])); hold[i] = x*(1+r) if not (stop and x < 0 and r >= stop) else 0
        out_.append((t, pl, legs[1], legs[-1], turn, min(wc), len(new)))
    return out_
def show(lab, o):
    for y_, k in (("2025", [x for x in o if x[0] < SPLIT]), ("2026", [x for x in o if x[0] >= SPLIT])):
        v = 100*np.array([x[1] for x in k]); eq = np.cumsum(v); dd = (eq-np.maximum.accumulate(eq)).min(); h = len(v)//2; b = np.sort(v)[:-3]
        print("   %s %s: недель %d, монет %.0f | неделя %+.2f%%, медиана %+.2f%%, t %.2f, в плюсе %.0f%% | половины %+.2f/%+.2f | без 3 лучших %+.2f | лонги %+.2f, шорты %+.2f, оборот %.2f | худшая %+.1f%%, просадка %.0f%% | худшая монета %s %+.1f%%" % (lab, y_, len(v), np.mean([x[6] for x in k]), v.mean(), np.median(v), tt(v), 100*(v > 0).mean(), v[:h].mean(), v[h:].mean(), b.mean(), 100*np.mean([x[2] for x in k]), 100*np.mean([x[3] for x in k]), np.mean([x[4] for x in k]), v.min(), dd, min(x[5] for x in k)[1], 100*min(x[5] for x in k)[0]), flush=True)
print("\n=== И13. Портфель против лотереи ==="); show("(1) без стопа", port(None)); show("(2) шорт со стопом 50%", port(.5))
print("  рассказ, без счёта:"); show("  десятые части, стоп 50%", port(.5, .1)); 
print("\n=== И14. Рой и новые люди ==="); r1 = Q["r1"]; med = np.array([np.median(s7[ok[:, t], t]) if ok[:, t].sum() > 40 else np.nan for t in range(N)]); r6 = np.full_like(lc, np.nan); r6[:, 6:] = abs(lc[:, 6:]-lc[:, :-6]); sm = ok & (s7 <= med) & (P["q"] >= 3*lag(q7, 1)) & (r6 <= s7/2); up = np.expm1(np.nan_to_num(r1)); E = []
for i in range(len(nm)):
    last = -99
    for t in np.where(sm[i] & np.isfinite(W[i, 7]))[0]:
        if t-last >= 24 and t < N-25: E.append((i, t))
        last = t
i, t = np.array(E).T; ex = np.array([(abs(up[a, b+1:b+25]) >= .06).any() for a, b in E]); a = t < SPLIT; F = np.column_stack([s7[i, t], P["q"][i, t]/q7[i, t]]); st = np.zeros(len(t), int)
for j in range(2): st = st*3+np.searchsorted(np.quantile(F[a, j], [1/3, 2/3]), F[:, j])
def auc(v, y): r = rankdata(v); n1 = y.sum(); n0 = len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 > 5 and n0 > 5 else np.nan
v = W[i, 7, t]; rk = np.zeros(len(v)); 
for q in range(9): k = st == q; rk[k] = rankdata(v[k])/max(k.sum(), 1)
wa = lambda m: np.nansum([auc(v[m & (st == q)], ex[m & (st == q)])*ex[m & (st == q)].sum() for q in range(9)])/ex[m].sum(); b, tv = slope_t(rk, ex.astype(float), t//24); print("   внутри одинаковых: AUC 2025 %.3f, 2026 %.3f, t %.2f (роёв %d)" % (wa(a), wa(~a), tv, len(t)))
for nmz, m in (("2025", a), ("2026", ~a)): print("   %s: взрыв у верхней трети новичков %.1f%%, средней %.1f%%, нижней %.1f%%" % (nmz, *(100*ex[m & (rk > lo_) & (rk <= hi_)].mean() for lo_, hi_ in ((2/3, 1.01), (1/3, 2/3), (-1, 1/3)))))
