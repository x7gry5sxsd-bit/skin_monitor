from lib import *
q_ = open("step2/quiet.py").read(); exec(q_[q_.index("src = open"):q_.index("xo, xb, xu, xt = st(X)")].replace("Y = pick(ok & (VR >= .3) & (VR <= 1.5), 24)", "Y = pick(ok & (VR >= .3) & (VR <= 1.5), 24)"))
from scipy.stats import chisquare, rankdata
X = X[X[:, 1] < N-25]; Y = Y[Y[:, 1] < N-25]; print("роёв", len(X), "контроль", len(Y), "дней", N//24)
def when(P): i, t = P.T; w_ = np.array([r1[a, b+1:b+25] >= .06 for a, b in zip(i, t)]); return np.where(w_.any(1), w_.argmax(1), 99)
wx, wy = when(X), when(Y); print("взрыв за сутки: рой %.2f%%, контроль %.2f%%" % (100*(wx < 99).mean(), 100*(wy < 99).mean()))
print("\nР1. Вероятность взрыва в час k, если ещё не было, %% в час"); hz = lambda w, a, b: ((w >= a) & (w < b)).sum()/sum((w >= k).sum() for k in range(a, b))
for a, b in ((0, 1), (1, 2), (2, 3), (3, 6), (6, 12), (12, 24)): print("   часы %d–%d: рой %.3f, контроль %.3f, в %.1f раза" % (a+1, b, 100*hz(wx, a, b), 100*hz(wy, a, b), hz(wx, a, b)/max(hz(wy, a, b), 1e-9)))
g = wk(X[:, 1]); d = (wx < 6)/6.0-((wx >= 6) & (wx < 24))/18.0; print("   первые 6 ч против 7–24: %.3f%% и %.3f%% в час, t разности %.2f, половины %+.3f/%+.3f" % (100*(wx < 6).mean()/6, 100*((wx >= 6) & (wx < 24)).mean()/18, ct(d, g), 100*d[X[:, 1] < np.median(X[:, 1])].mean(), 100*d[X[:, 1] >= np.median(X[:, 1])].mean()))
B_ = [(a, T0+(b+1+k)*3600) for (a, b), k in zip(X, wx) if k < 99]; B_ = sorted(set(B_)); print("\nР2. Взрывов после роя", len(B_)); iv = {x["name"][:-5]: int(x.get("funding_interval") or 28800) for x in contracts()}
hh = np.bincount([t//3600 % 24 for _, t in B_], minlength=24); print("   по часам UTC", hh.tolist(), "хи-квадрат p = %.3f" % chisquare(hh).pvalue); hs = np.bincount([(T0//3600+b) % 24 for a, b in X], minlength=24); print("   сами рои по часам", hs.tolist())
f_ = [((t % iv[names[a]]) == 0, 3600/iv[names[a]]) for a, t in B_]; o_, e_ = sum(x for x, _ in f_), sum(y for _, y in f_); s_ = math.sqrt(sum(y*(1-y) for _, y in f_)); print("   в час сразу после расчёта фандинга: %d, ожидалось %.1f, z %.2f (интервал — нынешний)" % (o_, e_, (o_-e_)/max(s_, 1e-9)))
f_ = [((t % iv[names[a]]) == iv[names[a]]-3600, 3600/iv[names[a]]) for a, t in B_ if iv[names[a]] > 3600]; o_, e_ = sum(x for x, _ in f_), sum(y for _, y in f_); s_ = math.sqrt(sum(y*(1-y) for _, y in f_)); print("   в последний час перед расчётом: %d, ожидалось %.1f, z %.2f" % (o_, e_, (o_-e_)/max(s_, 1e-9)))
AT = "https://download.gatedata.org/futures_usdt/trades"; lo, hi = ts(2026, 6, 2), ts(2026, 11, 30); rng = np.random.default_rng(0); Z = [(a, T0+b*3600, int(k < 99), k) for (a, b), k in zip(X, wx) if lo <= T0+b*3600 < hi]; one = [z for z in Z if z[2]]; zero = [z for z in Z if not z[2]]; zero = [zero[i] for i in rng.permutation(len(zero))[:6*len(one)]]; Z = one+zero
print("\nР3. По сделкам: роёв со взрывом", len(one), "без", len(zero)); by = collections.defaultdict(list)
for a, t, y, k in Z: by[(names[a], time.strftime("%Y%m", time.gmtime(t)))].append((a, t, y, k))
def feat(S, T):
    n = len(S)
    if n < 20: return None
    s = np.abs(np.array(S)); c = collections.Counter(s.tolist()); top = sum(v for _, v in c.most_common(3))/n; d = np.diff(np.array(T)); sec = np.array([int(x) for x in T]); u, k = np.unique(sec, return_counts=True); same = k[k > 1].sum()/n
    dr = np.round(d[d >= 1]); reg = (max(collections.Counter(dr.tolist()).values())/len(dr)) if len(dr) > 10 else np.nan; rd = np.mean((s % 10 == 0) | (s % 25 == 0)); return [top, rd, same, reg, float(np.array(S).clip(0).sum()/s.sum()), math.log(n)]
def month(a):
    (c, m), ev = a; b = get(f"{AT}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
    if not b: return []
    T, V = [], []
    for l in gzip.decompress(b).decode().splitlines():
        p = l.split(",")
        try: T.append(float(p[0])); V.append(float(p[3]))
        except Exception: pass
    if T and T[0] > T[-1]: T, V = T[::-1], V[::-1]
    import bisect; o = []
    for i, t, y, k in ev:
        w = []
        for q in (t, t-86400):
            x, z = bisect.bisect_left(T, q), bisect.bisect_left(T, q+3600); w.append(feat(V[x:z], T[x:z]))
        if w[0]: o.append((c, t, y, k, w[0], w[1]))
    return o
R = [x for v in pmap(month, sorted(by.items()), 6) if v for x in v]; print("посчитано", len(R), "монет", len({r[0] for r in R})); FN = ("три частых размера", "круглые размеры", "в одну секунду", "ровные промежутки", "доля покупок", "число сделок, лог")
def auc(v, y): r = rankdata(v); n1 = y.sum(); n0 = len(y)-n1; return (r[y == 1].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else np.nan
y = np.array([r[2] for r in R]); tt = np.array([r[1] for r in R]); md = np.median(tt[y == 1])
for j, nm in enumerate(FN):
    v = np.array([r[4][j] for r in R]); b = np.array([r[5][j] if r[5] else np.nan for r in R]); k = np.isfinite(v); s, t = slope_t(rankdata(v[k])/k.sum(), y[k].astype(float), tt[k]//604800)
    print("   %s: рой со взрывом %.2f, без взрыва %.2f, сутками раньше %.2f | AUC %.2f (половины %.2f/%.2f), t %.2f" % (nm, np.nanmedian(v[y == 1]), np.nanmedian(v[y == 0]), np.nanmedian(b), auc(v[k], y[k]), auc(v[k & (tt < md)], y[k & (tt < md)]), auc(v[k & (tt >= md)], y[k & (tt >= md)]), t))
out("swarm", "rows", R)
