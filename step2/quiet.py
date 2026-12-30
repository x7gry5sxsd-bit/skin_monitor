from lib import *
src = open("step2/kr.py").read(); a, b = src.index("T1 = "), src.index("def km(a):"); pre = src[a:b]; exec("KR = {}\n" + pre.replace('; KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}', ""))
z0 = np.where(np.isfinite(lr), lr, 0.0); c1, c2 = np.cumsum(z0, 1), np.cumsum(z0*z0, 1)
def sd(n):
    a = np.full_like(C, np.nan); a[:, n:] = np.sqrt(np.maximum((c2[:, n:]-c2[:, :-n])/n - ((c1[:, n:]-c1[:, :-n])/n)**2, 0)*24); return np.maximum(a, 1e-5)
S1, S7, S30 = sd(24), sd(168), sd(720); wk = lambda t: (T0+t*3600)//604800
MS = np.array([np.nanmedian(S7[liq[:, t], t]) if liq[:, t].sum() > 30 else np.nan for t in range(N)])
B = 2.5977*np.exp(-1.04979+.46649*np.log(S1)+.31257*np.log(S7)+.13763*np.log(S30)); qv = np.cumsum(Q, 1); V7 = np.full_like(C, np.nan); V7[:, 168:] = (qv[:, 167:-1]-np.concatenate([np.zeros((len(names), 1)), qv[:, :-169]], 1))/168; VR = Q/np.maximum(V7, 1)
R6 = np.full_like(C, np.nan); R6[:, 6:] = abs(np.log(C[:, 6:]/C[:, :-6])); calm = (S7 <= MS) & liq; quiet = R6 <= S7/2
MV = np.full_like(C, np.nan); MV[:, :-24] = np.log(C[:, 24:]/C[:, :-24]); r1 = np.nan_to_num(np.expm1(lr)); bh = np.zeros_like(C); bh[:, :-24] = 0
from numpy.lib.stride_tricks import sliding_window_view as swv
w = swv(r1, 24, 1); bh[:, :N-24] = (w[:, 1:N-23].max(-1) >= .06)
print("\n=== С6: тихий оборот ==="); ok = calm & quiet & np.isfinite(MV) & np.isfinite(B); ok[:, :745] = False
def pick(m, cool):
    i, t = np.where(m); o = []; last = {}
    for a, b in sorted(zip(t, i)):
        if a-last.get(b, -10**9) >= cool: last[b] = a; o.append((b, a))
    return np.array(o)
X = pick(ok & (VR >= 3), 24); Y = pick(ok & (VR >= .3) & (VR <= 1.5), 24)
def st(P): i, t = P.T; return abs(MV[i, t]) > B[i, t], bh[i, t] > 0, MV[i, t] > 0, t
xo, xb, xu, xt = st(X); yo, yb, yu, yt = st(Y); mid = np.median(xt)
print("случаев: тихий оборот %d (%.0f в месяц), контроль %d" % (len(X), len(X)/(N/730), len(Y)))
for nm, p, q in (("вышли за границу", xo, yo), ("взрыв ≥6%/час за сутки", xb, yb)):
    s, t = slope_t(np.r_[p, q].astype(float), np.r_[np.ones(len(p)), np.zeros(len(q))], np.r_[wk(xt), wk(yt)]); print("  %s: %.1f%% против %.1f%%, в %.2f раза, t %.2f; половины %.1f/%.1f и %.1f/%.1f" % (nm, 100*p.mean(), 100*q.mean(), p.mean()/max(q.mean(), 1e-9), t, 100*p[xt < mid].mean(), 100*q[yt < mid].mean(), 100*p[xt >= mid].mean(), 100*q[yt >= mid].mean()))
print("  вверх среди вышедших: %.0f%% (контроль %.0f%%)" % (100*xu[xo].mean(), 100*yu[yo].mean()))
for lo, hi in ((3, 5), (5, 10), (10, 1e9)): k = (VR[X[:, 0], X[:, 1]] >= lo) & (VR[X[:, 0], X[:, 1]] < hi); print("  оборот %g–%g обычных: n %d, вышли %.1f%%, взрыв %.1f%%, вверх среди вышедших %.0f%%" % (lo, hi, k.sum(), 100*xo[k].mean(), 100*xb[k].mean(), 100*xu[k & xo].mean() if (k & xo).any() else 0))
k0 = np.quantile(abs(MV[Y[:, 0], Y[:, 1]])/B[Y[:, 0], Y[:, 1]], .8); f1 = xt < mid; m1 = np.quantile((abs(MV[X[:, 0], X[:, 1]])/B[X[:, 0], X[:, 1]])[f1], .8); r2 = (abs(MV[X[:, 0], X[:, 1]])/B[X[:, 0], X[:, 1]])[~f1]; print("  множитель границы (первая половина) %.2f; на второй половине внутри без него %.1f%%, с ним %.1f%% ; контроль q80 %.2f" % (m1, 100*(r2 <= 1).mean(), 100*(r2 <= m1).mean(), k0))
allq = pick(liq & np.isfinite(MV) & np.isfinite(B) & (VR >= 3) & quiet & (S7 > MS), 24); a_ = st(allq); print("  для тряских монет: тихий оборот — вышли %.1f%%, взрыв %.1f%%, n %d" % (100*a_[0].mean(), 100*a_[1].mean(), len(allq)))
print("\n=== С7: причина × размах, 72 ч ==="); E = json.load(open("step2/out/mind2/events.json")); RES = {}
def se_p(w, g):
    d = collections.defaultdict(float); p = np.mean(w)
    for a, q in zip(np.asarray(w, float)-p, g): d[q] += a
    k = len(d); return math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(w)
for nm in dict.fromkeys(e[0] for e in E):
    e = [x for x in E if x[0] == nm]; big = [bool(x[6]/math.sqrt(3) > MS[(x[2]-T0)//3600]) if 0 <= (x[2]-T0)//3600 < N else None for x in e]; md = np.median([x[2] for x in e])
    for lab, f in (("размах выше медианы", True), ("размах ниже медианы", False)):
        z = [x for x, b_ in zip(e, big) if b_ is f]; g = [x[2]//604800 for x in z]; w_ = [x[4] > 0 for x in z]
        if len(z) < 15: print("  %s, %s: мало (%d)" % (nm, lab, len(z))); continue
        h1, h2 = [x[4] > 0 for x in z if x[2] < md], [x[4] > 0 for x in z if x[2] >= md]; r = np.median([x[4]/x[6] for x in z]); print("  %s, %s: n %d, недель %d, сбылось %.0f%% ± %.0f, половины %.0f / %.0f, ход %+.2f%% (t %.2f), сила %.2fσ, касались +28%%: %.0f%%, в месяц %.1f" % (nm, lab, len(z), len(set(g)), 100*np.mean(w_), 100*se_p(w_, g), 100*np.mean(h1), 100*np.mean(h2), 100*np.mean([x[4] for x in z]), ct([x[4] for x in z], g), r, 100*np.mean([x[7] >= .28 for x in z]), len(z)/(N/730))); RES[nm+"|"+str(f)] = {"n": len(z), "k": len(set(g)), "p": float(np.mean(w_)), "сила": float(r)}
out("quiet", "result", RES)
