"""Одна эпоха по часам: дневные приборы для машины и закрытые идеи с новой меркой. ERA=new/old/y22. PREREG_DECIDE.md"""
from sixlib import *
nm, P, W, Q, G2, cf = base(); lc, ok, s7, q7, r1 = Q["lc"], Q["ok"], Q["s7"], Q["q7"], Q["r1"]; N = lc.shape[1]; M = len(nm)
cs_ = lambda a: np.concatenate([np.zeros((M, 1)), np.cumsum(np.nan_to_num(a), 1)], 1); S_ = lambda C, k: np.concatenate([np.full((M, k-1), np.nan), C[:, k:]-C[:, :-k]], 1); cg = cs_(G2[:, 0]); pr24 = np.where(np.isfinite(P["prem"]), S_(cs_(P["prem"]), 24)/24, np.nan); r4 = lc-lag(lc, 4); ls = np.log(P["lsr"]); infl = S_(cg, 24)/24
# дневные приборы на 00 UTC (последний закрытый час — 23-й)
T = np.arange(23, N, 24); F = np.stack([np.log(P["oi"]*P["c"])[:, T], ls[:, T], np.log(P["top"])[:, T], 1e4*pr24[:, T], W[:, 7][:, T], infl[:, T], W[:, 0][:, T], W[:, 1][:, T], np.log(P["oi"])[:, T], s7[:, T]], 1).astype(np.float32); os.makedirs("keep", exist_ok=True); np.savez_compressed(f"keep/feat_{ERA}.npz", names=np.array(nm), day=(T0+(T+1)*3600)//86400, F=F); print("приборы", F.shape, flush=True)
H_ = np.stack([P["o"], P["h"], P["l"], P["c"]], 1).astype(np.float32); np.savez_compressed(f"keep/hour_{ERA}.npz", names=np.array(nm), T0=T0, H=H_, q=P["q"].astype(np.float32), tb=(P["tb"]/np.where(P["q"] > 0, P["q"], np.nan)).astype(np.float16), cf=cf.astype(np.float32), s7=s7.astype(np.float32), ok=ok, oi=P["oi"].astype(np.float32), lsr=P["lsr"].astype(np.float16), top=P["top"].astype(np.float16), prem=(1e4*pr24).astype(np.float32), W7=W[:, 7].astype(np.float16), W0=W[:, 0].astype(np.float16), W1=W[:, 1].astype(np.float16), infl=infl.astype(np.float32))
@njit(cache=False)
def walk(o, h, l, c, cf, t, d, s, k0, kt, mx):
    """вход по открытию часа t+1, отмена k0·s, подтяжка kt·s от лучшего закрытия; → доход до издержек, часов"""
    a = t+1; N = len(c)
    if a >= N or not np.isfinite(o[a]): return np.nan, 0
    e = o[a]; st = e*(1-d*k0*s) if k0 > 0 else 0.; best = e; last = e; j = a
    while j < min(N, a+mx):
        if np.isfinite(c[j]):
            if k0 > 0 and ((d > 0 and l[j] <= st) or (d < 0 and h[j] >= st)):
                x = min(st, o[j])*.997 if d > 0 else max(st, o[j])*1.003; return d*(x/e-1)-d*(cf[j]-cf[a]), j-a
            last = c[j]
            if d*(c[j]-best) > 0: best = c[j]
            if kt > 0:
                n = best*(1-d*kt*s) if d > 0 else best*(1+kt*s)
                if d*(n-st) > 0: st = n
        j += 1
    return d*(last/e-1)-d*(cf[min(j, N)]-cf[a]), j-a
hx = np.full_like(lc, np.nan); hx[:, 47:] = np.nanmax(sw(np.nan_to_num(P["h"], nan=0), 48, 1), -1); acc = np.log((S_(cg, 6)/6+1e-5)/((S_(cg, 24)-S_(cg, 6))/18+1e-5)); b1 = P["tb"]/P["q"]-.5; last = {}; E = collections.defaultdict(list)
for t in range(800, N-721):
    k, sc = score(W[:, 7], s7, ok, t); u = ok[:, t]
    if u.sum() < 40 or sc is None: continue
    mk4 = np.nanmedian(r4[u, t]); z = dict(zip(k, sc)); p = pr24[:, t]; pv = np.where(u & np.isfinite(p), p, np.inf); m = np.isfinite(pv).sum(); pk = set(np.argsort(pv)[:max(int(.05*m), 1)]) if m >= 40 else set(); nk = [i for i in k if z[i] > .9]; fl = [ls[i, t] for i in nk if np.isfinite(ls[i, t])]; lt_ = np.quantile(fl, 1/3) if len(fl) >= 3 else -9
    for i in np.where(u)[0]:
        c = []
        if z.get(i, 0) > .9: c.append("новички")
        if i in pk and p[i] < 0 and z.get(i, 0) <= .9: c.append("шорты платят")
        if r1[i, t] >= math.log(1.09) and b1[i, t] <= 0 and r4[i, t]-mk4 >= 5*s7[i, t]*math.sqrt(4/24): c.append("взлёт без покупателей")
        if z.get(i, 1) <= .1: c.append("старожилы")
        if z.get(i, 0) > .9 and acc[i, t] > 0 and P["c"][i, t] >= .97*hx[i, t] and ls[i, t] <= lt_: c.append("разгорается")
        for w in c:
            if t-last.get((i, w), -999) >= 168: last[i, w] = t; E[w].append((i, t))
print(f"\n=== ЗАКРЫТЫЕ ИДЕИ С НОВОЙ МЕРКОЙ, {ERA}: отмена 1 дневной размах, подтяжка 2, до 30 дней; рядом 24 часа и 7 дней ===")
for w, L in E.items():
    if len(L) < 30: print(w, "мало", len(L)); continue
    for d in (1, -1):
        o = []
        for lab, k0, kt, mx in (("дать вырасти", 1., 2., 720), ("24 часа", 0., 0., 24), ("7 дней", 0., 0., 168)):
            R = np.array([walk(P["o"][i], P["h"][i], P["l"][i], P["c"][i], cf[i], t, d, s7[i, t], k0, kt, mx) for i, t in L]); g = np.array([t//168 for _, t in L]); v = R[:, 0]-.004; q = np.isfinite(v); s = np.array([s7[i, t] for i, t in L]); r = v/s; o.append("%s: %+.2f%% (t %.1f), %+.2f R, в плюсе %.0f%%, худший %+.0f%%, лучший %+.0f%%%s" % (lab, 100*v[q].mean(), ct(v[q], g[q]), r[q].mean(), 100*(v[q] > 0).mean(), 100*v[q].min(), 100*v[q].max(), ", %.0f ч" % np.median(R[q, 1]) if kt else ""))
        print("%s, %s, n %d | %s" % (w, "вверх" if d > 0 else "вниз", len(L), " | ".join(o)), flush=True)
