"""З0 закон честной лотереи; С2 равный риск; одна эпоха за запуск."""
from edgelib import *
nm, P, W, Q, G2, cf = prep(); lc, ok, s7, s30 = Q["lc"], Q["ok"], Q["s7"], Q["s30"]; N = lc.shape[1]; Y = lambda t: time.gmtime(T0+t*3600).tm_year
print("\n=== З0. Закон честной лотереи ===  Б — против рынка; H верно, H0 — столько же дала бы честная лотерея с теми же исходами")
AC = []; TT = np.arange(1500, N-172, 1); TT = TT[(TT+1) % 24 == 0]
for t in TT:
    k, R, F = cross(P, W, Q, t)
    if R is None or len(k) < 40: continue
    r24 = lc[k, t]-lc[k, t-24]; us = (np.abs(r24) <= 2*s7[k, t]); sr = rankdata(s7[k, t])/len(k)
    for h in (24, 72, 168):
        y = np.expm1(lc[k, t+1+h]-lc[k, t+1]); v = np.isfinite(y)&us
        if v.sum() < 40: continue
        md, mn = np.median(y[v]), y[v].mean(); f = cf[k, min(t+2+h, N)]-cf[k, t+2]; p = lean(R, h)
        AC += [(h, t, sr[a], p[a], y[a], md, mn, f[a], s7[k[a], t]) for a in np.where(v)[0]]
AC = np.array(AC); print("случаев", len(AC))
def law(nm_, Z, s):
    y, md, mn, f, t = Z[:, 4], Z[:, 5], Z[:, 6], Z[:, 7], Z[:, 1]; b = max(int(Z[0, 0]), 24); e = y-mn; H = (s*(y-md) > 0); H0 = (s*(y-e.mean()-md) > 0); d = H.astype(float)-H0; ab = (s*y > 0); ab0 = (s*(y-y.mean()) > 0); net = s*(y-f)-.004
    print("   %-34s n %6d | против рынка H %.1f, H0 %.1f, знание %+.1f п.п. | среднее против рынка %+.2f%% (t %.1f) | в долларах H %.1f, H0 %.1f | после издержек %+.2f%% (t %.1f)" % (nm_, len(Z), 100*H.mean(), 100*H0.mean(), 100*(H.mean()-H0.mean()), 100*s*e.mean(), s*day_t(e, t, b), 100*ab.mean(), 100*ab0.mean(), 100*net.mean(), day_t(net, t, b)))
ys = sorted({Y(int(t)) for t in np.unique(AC[:, 1])}); yy = np.array([Y(int(t)) for t in AC[:, 1]])
for y_ in ys:
    for h in (24, 168):
        Z = AC[(AC[:, 0] == h) & (yy == y_)]
        if len(Z) < 2000: continue
        print(y_, h, "ч"); u = np.abs(Z[:, 3]-.5); th = LJ[str(h)]["th"][2]
        law("самые прыгучие 10%: отстанет", Z[Z[:, 2] > .9], -1); law("самые тихие 10%: обгонит", Z[Z[:, 2] <= .1], 1)
        if np.isfinite(P["oi"]).any(): 
            for s_, n_ in ((-1, "xany: отстанет"), (1, "xany: обгонит")):
                z = Z[(u >= th) & ((Z[:, 3]-.5)*s_ > 0)]
                if len(z) > 100: law(n_, z, s_)
print("\n=== С2. Равный риск: спокойные против прыгучих ==="); T_ = np.array([t for t in range(721, N-170) if (T0//3600+t+1) % 168 == 96]); r = np.nan_to_num(Q["r1"]); mk = np.array([np.mean(np.clip(r[ok[:, t], t], -.2, .2)) if ok[:, t].sum() >= 20 else 0 for t in range(N)]); cr, cm = np.cumsum(r, 1), np.cumsum(mk); old = {}; OUT = []
for t in T_:
    k = np.where(ok[:, t] & np.isfinite(s30[:, t]) & (s30[:, t] >= .008) & np.isfinite(lc[:, t+1]))[0]; n = len(k)//5
    if n < 5: continue
    g = np.arange(t-720, t+1, 4); X = np.diff(cr[k][:, g], axis=1); m = np.diff(cm[g]); b = np.clip(((X*(m-m.mean())).mean(1))/m.var(), .1, 3); o = np.argsort(s30[k, t]); w = {}; leg = []; bl = []
    for s_, q in ((1, o[:n]), (-1, o[-n:])):
        v = 1/s30[k[q], t]; v = v/(v*b[q]).sum(); v *= min(1, 3/v.sum()); e = t+1+168; pe = np.array([lc[i, e] if np.isfinite(lc[i, e]) else lc[i, t+1:e+1][np.isfinite(lc[i, t+1:e+1])][-1] for i in k[q]]); R_ = np.expm1(pe-lc[k[q], t+1])-(cf[k[q], e+1]-cf[k[q], t+2]); leg.append(float((v*R_).sum())); bl.append(float(v.sum()))
        for i, a in zip(k[q], v): w[i] = w.get(i, 0)+s_*a
        eq = np.expm1(pe-lc[k[q], t+1])-(cf[k[q], e+1]-cf[k[q], t+2]); bl.append(float(eq.mean()))
    turn = sum(abs(w.get(i, 0)-old.get(i, 0)) for i in set(w) | set(old)); old = w; OUT.append((T0+t*3600, leg[0]-leg[1]-.002*turn, leg[0], leg[1], turn, bl[0], bl[2], bl[1]-bl[3]-.004, len(k)))
A = np.array(OUT)
def sh(nm_, a): v = a[:, 1]; print("   %s: недель %d, доход %+.2f%% в неделю (t %.2f), худшая %+.1f%%, лучшая %+.1f%%, плюсовых %.0f%% | лонг спокойных %+.2f, прыгучие %+.2f | объём лонг %.1f, шорт %.1f, оборот %.1f | равными деньгами %+.2f%% (t %.2f)" % (nm_, len(a), 100*v.mean(), tt(v), 100*v.min(), 100*v.max(), 100*(v > 0).mean(), 100*a[:, 2].mean(), 100*a[:, 3].mean(), a[:, 5].mean(), a[:, 6].mean(), a[:, 4].mean(), 100*a[:, 7].mean(), tt(a[:, 7])))
yr = np.array([time.gmtime(x).tm_year for x in A[:, 0]]); [sh(str(y_), A[yr == y_]) for y_ in sorted(set(yr)) if (yr == y_).sum() > 5]; sh("всё", A); json.dump(A.tolist(), open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/c2.json", "w"))
print("\nСила без стороны на фьючерсах (рассказ): отношение дисперсий 24 ч к 24×1 ч по размаху — больше 1: ход продолжается, меньше 1: возвращается")
q24 = []
for t in TT: k = np.where(ok[:, t] & np.isfinite(lc[:, t+25]))[0]; q24 += [(rankdata(s7[k, t])[j]/len(k), (lc[i, t+25]-lc[i, t+1])**2, np.nansum(Q["r1"][i, t+2:t+26]**2)) for j, i in enumerate(k)]
q24 = np.array(q24); print("   ", ["%.2f" % (q24[(q24[:, 0] > a) & (q24[:, 0] <= a+.2), 1].sum()/q24[(q24[:, 0] > a) & (q24[:, 0] <= a+.2), 2].sum()) for a in (0, .2, .4, .6, .8)])
