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
R24, F24 = total(24); TOT = R24-F24; XT, MT = exc(TOT); XR, MR = exc(R24); loi, ls, lt_ = np.log(P["oi"]), np.log(P["lsr"]), np.log(P["top"]); cq, ctb, cp = (np.concatenate([np.zeros((len(nm), 1)), np.cumsum(np.nan_to_num(P[k]), 1)], 1) for k in ("q", "tb", "prem")); mk = np.cumsum(np.nan_to_num(np.array([np.nanmedian(np.where(ok[:, t], Q["r1"][:, t], np.nan)) if ok[:, t].sum() > 40 else 0 for t in range(N)]))); age = np.cumsum(np.isfinite(lc), 1)
T = np.arange(743, N-26, 8); I, J = np.where(ok[:, T] & np.isfinite(XT[:, T]) & np.isfinite(W[:, 0][:, T])); t = T[J]; s = s7[I, t]; k_ = t < NF-25; I, t, s = I[k_], t[k_], s[k_]
NM = ["боль лонгов", "боль шортов", "заперты лонги", "заперты шорты", "вход лонгов", "вход шортов", "перевес нетерпеливых", "вошли за сутки", "толпа", "крупные", "премия", "размах", "ход24", "ход72", "ход7д", "ход30д", "оборот24 к неделе", "оборот, млн", "ОИ 24ч", "ОИ 72ч", "покупки24", "покупки72", "премия24", "премия72", "ОИ к обороту", "рынок24", "место в месяце", "возраст", "толпа за 24ч"]
hi30 = np.stack([np.nanmax(lc[:, max(0, a-719):a+1], 1) for a in T], 1) if False else None
def g(k): return (lc[I, t]-lc[I, t-k])/s/math.sqrt(k/24)
def S_(C, k): return C[I, t+1]-C[I, t+1-k]
from numpy.lib.stride_tricks import sliding_window_view as sw
mx = np.full_like(lc, np.nan); mn = mx.copy(); L2 = np.where(np.isfinite(lc), lc, np.nan); mx[:, 719:] = np.nanmax(sw(np.nan_to_num(L2, nan=-1e9), 720, 1), -1); mn[:, 719:] = np.nanmin(sw(np.nan_to_num(L2, nan=1e9), 720, 1), -1)
X = np.column_stack([W[I, j, t] for j in range(8)]+[ls[I, t], lt_[I, t], P["prem"][I, t]*1e4, s, g(24), g(72), g(168), g(719), np.log(S_(cq, 24)/24/q7[I, t]), np.log(q7[I, t]*24/1e6), loi[I, t]-loi[I, t-24], loi[I, t]-loi[I, t-72], S_(ctb, 24)/S_(cq, 24)-.5, S_(ctb, 72)/S_(cq, 72)-.5, S_(cp, 24)/24*1e4, S_(cp, 72)/72*1e4, np.log(P["oi"][I, t]*P["c"][I, t]/(q7[I, t]*24)), mk[t]-mk[t-24], (lc[I, t]-mn[I, t])/np.maximum(mx[I, t]-mn[I, t], 1e-6), np.log(age[I, t]), ls[I, t]-ls[I, t-24]])
y = XT[I, t]; yz = np.clip(y/s, -5, 5); yr = np.clip(XR[I, t]/s, -5, 5); tr, te = t < SPLIT-26, t >= SPLIT; D = t//24; dly = t % 24 == 23; print("строк", len(I), "проверка, раз в сутки", (te & dly).sum(), flush=True); MD = {}
def fit(yy): return HistGradientBoostingRegressor(max_iter=300, learning_rate=.04, max_leaf_nodes=24, min_samples_leaf=800, l2_regularization=30, early_stopping=False, random_state=0).fit(X[tr], yy[tr])
print("\n=== И9. После счётчика: вход через час, фандинг фактический, 0,4%, раз в сутки, 2026 (01–11) ===")
for lab, yy in (("(1) обучена на ходе цены", yr), ("(2) обучена на полном доходе", yz)):
    m = fit(yy); p = m.predict(X); MD[lab] = p; w = te & dly; d = ic(p[w], y[w], D[w]); hf = len(d)//2; print("%s: связь с полным доходом %+.4f, t %.2f, половины %+.4f/%+.4f (дней %d)" % (lab, d.mean(), tt(d), d[:hf].mean(), d[hf:].mean(), len(d)))
    for q in (.1, .05, .01):
        for nmz, sel, sg in (("шорт, нижние", p <= np.quantile(p[tr], q), -1), ("лонг, верхние", p >= np.quantile(p[tr], 1-q), 1)):
            u = w & sel
            if u.sum() < 40: print("   ", nmz, "%g%%: мало" % (100*q), u.sum()); continue
            a = 100*(sg*TOT[I, t][u]-.004); e = 100*(sg*y[u]-.004); dd = D[u]; f = -100*sg*F24[I, t][u]; r = 100*sg*R24[I, t][u]; bd = collections.defaultdict(float); bc = collections.defaultdict(float)
            for v, z, c in zip(a, dd, I[u]): bd[z] += v; bc[c] += v
            top5, top10 = sorted(bd, key=lambda z: -bd[z])[:5], sorted(bc, key=lambda z: -bc[z])[:10]; h = dd < np.median(dd)
            print("    %s %g%%: n %d, дней %d, монет %d | ход %+.2f%%, фандинг %+.2f%% | итог %+.2f%%, медиана %+.2f%%, t %.2f, в плюсе %.0f%%, половины %+.2f/%+.2f | сверх рынка %+.2f%%, t %.2f | без 5 дней %+.2f, без 10 монет %+.2f | худший %+.0f%%" % (nmz, 100*q, u.sum(), len(set(dd)), len(bc), r.mean(), f.mean(), a.mean(), np.median(a), ct(a, dd), 100*(a > 0).mean(), a[h].mean(), a[~h].mean(), e.mean(), ct(e, dd), a[~np.isin(dd, top5)].mean(), a[~np.isin(I[u], top10)].mean(), a.min()), flush=True)
print("\n=== И11. Связь признаков с полным доходом (по дням) ==="); O = []
for j, nn in enumerate(NM): a, b = ic(X[tr & dly, j], y[tr & dly], D[tr & dly]), ic(X[te & dly, j], y[te & dly], D[te & dly]); O.append((abs(b.mean()), "   %-22s 2025 %+.4f (t %.1f) | 2026 %+.4f (t %.1f)" % (nn, a.mean(), tt(a), b.mean(), tt(b))))
[print(z) for _, z in sorted(O, reverse=True)[:18]]
p = MD["(2) обучена на полном доходе"]; w = te & dly; u = w & (p <= np.quantile(p[tr], .01)); print("\nкто в нижнем 1% (медианы: они / все):"); [print("   %-22s %.3g / %.3g" % (nn, np.nanmedian(X[u, j]), np.nanmedian(X[w, j]))) for j, nn in enumerate(NM)]
print("\n=== И12. Новое или старое ==="); KE = collections.defaultdict(list)
for e in json.load(open("step2/out/mind2/events.json")): KE[e[1]].append((e[2], e[2]+e[3]*3600))
for x in json.load(open("step2/out/deadlines/rows.json")): KE[x["c"]].append((x["t"], x["D"]+86400))
for x in json.load(open("step2/out/listing/history.json"))+json.load(open("step2/out/listing/live.json")): KE[x["c"]].append((x["t"], x["t"]+7*86400))
kn = np.array([any(a <= T0+h*3600 <= b for a, b in KE.get(nm[i], ())) for i, h in zip(I[u], t[u])]); a = 100*(-TOT[I, t][u]-.004); dd = D[u]
for lab, k in (("причина уже известна", kn), ("новое", ~kn)):
    if k.sum() > 10: print("   %s: n %d, итог шорта %+.2f%%, t %.2f" % (lab, k.sum(), a[k].mean(), ct(a[k], dd[k])))
print("\n=== И10. Одинаковый график, разные люди: полный доход за 72 ч ==="); R72, F72 = total(72, 0); X72, _ = exc(R72-F72); c, hi, lo = P["c"], P["h"], P["l"]; a_, b_ = np.full_like(c, np.nan), np.full_like(c, np.nan); a_[:, 72:] = np.nanmin(sw(np.where(np.isfinite(lo), lo, np.inf), 72, 1), -1)[:, :-1]; b_[:, 72:] = np.nanmax(sw(np.where(np.isfinite(hi), hi, -np.inf), 72, 1), -1)[:, :-1]; r72 = np.full_like(lc, np.nan); r72[:, 72:] = lc[:, 72:]-lc[:, :-72]
for nmz, br, tr_, sg, dep in (("пробой вниз", c < a_, W[:, 2], -1, np.log(a_/c)), ("пробой вверх", c > b_, W[:, 3], 1, np.log(c/b_))):
    E = []
    for i in range(len(nm)):
        last = -99
        for h in np.where(br[i] & ok[i] & np.isfinite(tr_[i]) & np.isfinite(X72[i]))[0]:
            if h-last >= 48 and h < NF-73: E.append((i, h))
            last = h
    i, h = np.array(E).T; v = tr_[i, h]; yy = 100*sg*X72[i, h]; Z = np.column_stack([dep[i, h]/s7[i, h], sg*r72[i, h]/s7[i, h], s7[i, h]]); a = h < SPLIT; st = np.zeros(len(h), int)
    for j in range(3): st = st*3+np.searchsorted(np.quantile(Z[a, j], [1/3, 2/3]), Z[:, j])
    ter = np.full(len(h), -1)
    for q in range(27):
        k = (st == q) & a
        if k.sum() >= 15: ter[st == q] = np.searchsorted(np.quantile(v[k], [1/3, 2/3]), v[st == q])
    for lab, k in (("2025", a), ("2026", ~a), ("2026-1", ~a & (h < SPLIT+4000)), ("2026-2", ~a & (h >= SPLIT+4000))): z = k & (ter >= 0); dm = yy-np.array([yy[z & (st == q)].mean() if (z & (st == q)).any() else 0 for q in range(27)])[st]; w_ = z & (ter != 1); b, tv = slope_t(dm[w_], (ter[w_] == 2).astype(float), h[w_]//24); print("   %s, %s: заперты многие %+.2f, немногие %+.2f | разность %+.2f, t %.2f (n %d)" % (nmz, lab, yy[z & (ter == 2)].mean(), yy[z & (ter == 0)].mean(), b, tv, z.sum()))
print("   (плюс — пробой продолжился)")
json.dump([[nm[i], int(T0+h*3600), float(q), float(z), float(f)] for i, h, q, z, f in zip(I[u], t[u], p[u], TOT[I, t][u], F24[I, t][u])], open("step2/out/st_net/short1.json", "w"))
