"""То же правило на данных самой Gate, около 150 суток."""
import datetime
src = open("step2/gate_arch.py").read().split("\nfor t in range(24*31")[0]; exec(src.replace("return c, P, ledger(p, P[3], P[4], A[\"tk\"], A[\"oi\"]/P[3]), f", "return c, P, ledger(p, P[3], P[4], A[\"tk\"], A[\"oi\"]/P[3]), f, A[\"oi\"], A[\"tk\"]"))
TK = np.array([r[5] for r in R]); OP = np.array([r[1] for r in R]); lp = np.log(OP[:, :4].mean(1)); hi = np.log(OP[:, 1]); q24h = np.full_like(lc, np.nan); q24h[:, 24:] = q[:, 24:]-q[:, :-24]; NON = ["TQQQ", "AMC", "LYTE", "STXX", "COPPER", "NATGAS", "FLEX", "BBX", "CRWD", "FWDI", "BNC", "ANTHROPIC"]
okg = np.isfinite(lc) & (np.cumsum(np.isfinite(lc), 1) >= 720) & np.isfinite(s7); [okg.__setitem__(nm.index(c), False) for c in NON if c in nm]
KR = json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt"))
for x in KR:
    if x["c"] in nm and x["t"] > A0-8*86400: h = (x["t"]-A0)//3600; okg[nm.index(x["c"]), max(0, h-168):max(0, h+168)] = False
r = np.nan_to_num(r1); iso = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(A0+t*3600)); cl_ = lambda x, t: (100*x.mean(), ct(x, (t//24).tolist()))
def lagc(a, k): o = np.full_like(a, np.nan); o[:, k:] = a[:, :-k]; return o
def study(liq, tag):
    ok = okg & (np.nan_to_num(q24) >= liq); n = ok.sum(0); mk = np.where(n >= 20, (np.clip(r, -.5, .5)*ok).sum(0)/np.maximum(n, 1), 0); rr = r-mk; c4 = np.cumsum(rr, 1); s4 = c4-np.concatenate([np.zeros((len(nm), 4)), c4[:, :-4]], 1); rz4 = s4/(lagc(s7, 4)*math.sqrt(4/24)); h = 24; RR = np.full_like(lc, np.nan); lf = lc.copy()
    for j in range(1, N): b = ~np.isfinite(lf[:, j]); lf[b, j] = lf[b, j-1]
    RR[:, :N-h-1] = np.expm1(lf[:, h+1:]-lp[:, 1:N-h])-(cf[:, h+2:N+1]-cf[:, 2:N-h+1]); X = np.where(ok, RR, np.nan); M = np.nanmean(X, 0); by = TK-.5; print("\n%s: монет годных в среднем %.0f; доля рыночных покупок на Gate — медиана %.3f" % (tag, n[800:].mean(), np.nanmedian(TK[ok])))
    for lab, a in (("Д2", (rz4 >= 5) & (by <= 0)), ("Д1+Д2", (rz4 >= 5) & (by <= 0) & (r >= math.log(1.09))), ("Д1 с покупателями", (rz4 >= 5) & (by > 0) & (r >= math.log(1.09))), ("любой взлёт", rz4 >= 5)):
        I, T = np.where(a & ok); k = []; last = {}
        for i, t in sorted(zip(I, T), key=lambda z: z[1]):
            if t < 760 or t+h+2 >= N or t-last.get(i, -99) < 24 or not np.isfinite(RR[i, t]): continue
            last[i] = t; k.append((i, t))
        if len(k) < 8: print("  ", lab, "мало", len(k)); continue
        i, t = np.array(k).T; raw = -RR[i, t]; e = -(RR[i, t]-M[t]); mx = np.array([np.expm1(np.nanmax(hi[a_, b_+2:b_+26])-lp[a_, b_+1]) for a_, b_ in zip(i, t)]); dec = t >= (ts(2026, 12, 1)-A0)//3600
        print("   %-20s n %4d, суток %d | против рынка %+.2f%% (t %.1f), в долларах после 0,4%% %+.2f%% (t %.1f), верно %.0f%%, худший %+.0f%%, рост дальше на 25%% у %.0f%% | декабрь n %d %+.2f%%" % (lab, len(i), len(set(t//24)), *cl_(e, t), *cl_(raw-.004, t), 100*(raw > 0).mean(), 100*raw.min(), 100*(mx >= .25).mean(), dec.sum(), 100*e[dec].mean() if dec.any() else 0))
        if lab == "Д1+Д2": print("     последние:", [(nm[a_], iso(b_), round(100*float(-RR[a_, b_]), 1)) for a_, b_ in list(zip(i, t))[-14:]])
study(1e6, "оборот от 1 млн $"); study(3e6, "оборот от 3 млн $"); study(3e5, "оборот от 0,3 млн $")
B = json.load(open("step2/out/bthr_new/ev.json")) if os.path.exists("step2/out/bthr_new/ev.json") else {}
for lab, E in B.items():
    z = []
    for c, t, a, b, rb, m in E:
        c = c.replace("1000", ""); j = (t-A0)//3600
        if c in nm and 0 < j < N-26:
            i = nm.index(c); e = lc[i, j+25] if np.isfinite(lc[i, j+25]) else np.nan; x = -(math.exp(e-lp[i, j+1])-1-(cf[i, j+26]-cf[i, j+2])) if np.isfinite(e) and np.isfinite(lp[i, j+1]) else np.nan; z.append((x, rb, m, j, TK[i, j]))
    z = np.array([q_ for q_ in z if np.isfinite(q_[0])])
    if len(z) > 8: print("сигнал Binance, цены Gate, %s: n %d | Gate %+.2f%%, Binance %+.2f%%; против рынка на Gate %+.2f%% (t %.1f); у скольких и на Gate покупок меньше продаж: %.0f%%" % (lab, len(z), 100*z[:, 0].mean(), 100*z[:, 1].mean(), 100*(z[:, 0]+z[:, 2]).mean(), ct(z[:, 0]+z[:, 2], (z[:, 3]//24).tolist()), 100*(z[:, 4] <= .5).mean()))
