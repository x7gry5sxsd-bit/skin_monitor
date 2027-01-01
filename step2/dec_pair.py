"""Сильный против слабого: биткоин вверх, рынок мелких монет вниз. PREREG_DECIDE.md"""
from dec_exlib import *
fetch(RUND, "dec_day", "data"); D = panel(); b = D.nm.index("BTC"); x = np.nan_to_num(np.expm1(D.r)); f = np.nan_to_num(D.f); X = x-f; ok = D.ok.copy(); ok[b] = False; lo, hi = PER["учёба 2020–22"][0], PER["закрытое 2025–26"][1]
mk = np.array([x[ok[:, t-1], t].mean() if t and ok[:, t-1].sum() > 5 else 0. for t in range(D.N)]); ra = np.cumsum(np.log1p(x[b])-np.log1p(mk)); rs = np.array([ra[t] > ra[max(0, t-49):t+1].mean() for t in range(D.N)])
def wts(kind, t):
    w = np.zeros(D.M); k = np.where(ok[:, t] & np.isfinite(D.r30[:, t]))[0]
    if len(k) < 9: return w
    o = k[np.argsort(D.r30[k, t])]; n = len(k)//3
    if kind == 3: w[o[-n:]] = .5/n; w[o[:n]] = -.5/n; return w
    if kind == 4 and not rs[t]: return w
    s = o[:n] if kind == 2 else k[np.argsort(-D.q30[k, t])[:20]] if kind == 5 else k; B = 1.
    if kind == 6: u, v = mk[max(0, t-89):t+1], x[b, max(0, t-89):t+1]; B = float(np.clip(np.cov(u, v)[0, 1]/max(v.var(), 1e-9), .7, 2.5))
    a = 1/(1+1/B); w[s] = -(1-a)/len(s); w[b] = a; return w
def go(kind, off=0, late=0, cost=.002, every=7):
    w = np.zeros(D.M); g = np.zeros(D.N); tr = 0.
    for t in range(lo, hi):
        if (t-off) % every == 0 or t == lo:
            n = wts(kind, t-1-late); c = cost*np.abs(n-w).sum(); tr += np.abs(n-w).sum(); w = n
        else: c = 0.
        p = (w*X[:, t]).sum(); g[t] = p-c; w = w*(1+x[:, t])/(1+p) if 1+p > .05 else w*0
    return g, tr
yr = np.array([time.gmtime(T0+t*86400).tm_year for t in range(D.N)]); mo = month(np.arange(D.N)); NM = {1: "биткоин вверх, весь рынок вниз", 2: "биткоин вверх, слабейшая треть вниз", 3: "сильнейшая треть вверх, слабейшая вниз", 4: "вариант 1, пока отношение растёт", 5: "вариант 1, 20 самых торгуемых", 6: "вариант 1 с поправкой на размах"}
for k, nm in NM.items():
    g, tr = go(k); m = np.array([g[(mo == q) & (np.arange(D.N) >= lo)].sum() for q in np.unique(mo[lo:hi])]); z = g[lo:hi]; u = x[b, lo:hi]; be = np.cov(z, u)[0, 1]/u.var(); al_ = z-be*u; am = np.array([al_[mo[lo:hi] == q].sum() for q in np.unique(mo[lo:hi])])
    print(f"\n{k}. {nm}: {perf(z)}; t по месяцам {m.mean()/m.std(ddof=1)*math.sqrt(len(m)):.2f}, месяцев в плюсе {100*(m>0).mean():.0f}%, худший месяц {100*m.min():.0f}% | к биткоину бета {be:+.2f}, остаток в год {100*al_.mean()*365:+.0f}%, t {am.mean()/am.std(ddof=1)*math.sqrt(len(am)):.2f}"); print("   отрезки:", "; ".join(f"{p}: {perf(g[a:c])}" for p, (a, c) in PER.items())); print("   годы:", ", ".join("%d %+.0f%%" % (y, 100*(np.prod(1+g[(yr == y) & (np.arange(D.N) >= lo)])-1)) for y in range(2020, 2027)))
    print("   сдвиги дня недели:", [round(float(np.prod(1+go(k, off=o)[0][lo:hi])), 2) for o in range(1, 7)], "; на день позже ×%.2f; издержки вдвое ×%.2f; раз в 30 дней ×%.2f; оборот в год ×%.0f" % (np.prod(1+go(k, late=1)[0][lo:hi]), np.prod(1+go(k, cost=.004)[0][lo:hi]), np.prod(1+go(k, every=30)[0][lo:hi]), tr/((hi-lo)/365)))
    fu = -(0 if k == 3 else 1)*0
g, _ = go(1); rg = np.random.default_rng(4); r_ = []
print("\nсколько монет в корзине хватит (вариант 1, случайные n монет, 100 наборов, весь путь):")
for n in (5, 10, 20, 40):
    out = []
    for s in range(60):
        q = np.random.default_rng(s).random(D.M); w = np.zeros(D.M); gg = np.zeros(D.N)
        for t in range(lo, hi):
            if (t-lo) % 7 == 0:
                k = np.where(ok[:, t-1])[0]; w2 = np.zeros(D.M)
                if len(k) >= 9: q = np.random.default_rng(s*10000+t//28).random(D.M); a = k[np.argsort(q[k])[:n]]; w2[a] = -.5/len(a); w2[b] = .5
                c = .002*np.abs(w2-w).sum(); w = w2
            else: c = 0.
            p = (w*X[:, t]).sum(); gg[t] = p-c; w = w*(1+x[:, t])/max(1+p, .05)
        e = np.cumprod(1+np.maximum(gg[lo:hi], -.95)); out.append((e[-1], (e/np.maximum.accumulate(e)-1).min()))
    out = np.array(out); print("  %d монет: счёт 5/50/95%%: %.2f / %.2f / %.2f, просадка обычно %.0f%%, в минусе %.0f%%" % (n, *np.quantile(out[:, 0], (.05, .5, .95)), 100*np.median(out[:, 1]), 100*(out[:, 0] < 1).mean()))
np.savez("give/pair.npz", g=np.array([go(k)[0] for k in NM]), lo=lo)
