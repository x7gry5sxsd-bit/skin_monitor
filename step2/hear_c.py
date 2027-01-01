"""Третий круг: чувство общее. Трещины, кто не вздрогнул, из чего сделан финал. PREREG_HEAR.md"""
from hear_a import *
if __name__ == "__main__": Z = load(ER)
def prep_(z):
    c = np.log(z["H"][:, 3].astype(float)); M, N = c.shape; r = np.diff(c, axis=1, prepend=np.nan); s = z["s7"].astype(float); oi = np.where(z["oi"] > 0, z["oi"], np.nan).astype(float); do = np.clip(np.diff(np.log(oi), axis=1, prepend=np.nan), -1, 1); ok = z["ok"] & np.isfinite(r); return c, r, s, do, ok
def cum(a): return np.concatenate([np.zeros((len(a), 1)), np.cumsum(np.nan_to_num(a), 1)], 1)
def first24(ev): C = cum(ev); N = ev.shape[1]; p = np.concatenate([np.zeros((len(ev), 24)), C[:, 24:N]-C[:, :N-24]], 1); return ev & (p == 0)
def surr(r, s, do, ok): sh = s/math.sqrt(24); return {d: first24(ok & (d*r >= 2.5*sh) & (do <= -.03)) for d in (-1, 1)}
def tt(v): v = np.array(v, float); v = v[np.isfinite(v)]; return v.mean(), v.mean()/v.std(ddof=1)*math.sqrt(len(v)), len(v)
def episodes(z):
    """часы общей сдачи: d → [(t)], первый за 24 часа"""
    c, r, s, do, ok = prep_(z); ev = surr(r, s, do, ok); n = ok.sum(0); O = {}
    for d in (-1, 1):
        sh = ev[d].sum(0)/np.maximum(n, 1); T = []; la = -99
        for t in np.where((sh > .15) & (n >= 40))[0]:
            if t-la >= 24: T.append(int(t))
            la = t
        O[d] = T
    return c, r, s, do, ok, ev, n, O
def flinch(c, r, s, do, ok, t):
    """вздрог в час t: остаток цены к привычке, уход позиций"""
    g = ok[:, t]; w = slice(t-336, t); mk = np.nanmean(np.where(ok[:, w], r[:, w], np.nan), 0); x = np.nan_to_num(mk-np.nanmean(mk)); y = np.nan_to_num(r[:, w]); be = (y*x).sum(1)/max((x**2).sum(), 1e-12); m = np.nanmean(r[g, t]); return g, (r[:, t]-be*m)/(s[:, t]/math.sqrt(24)), do[:, t]
if __name__ == "__main__":
    AL = collections.defaultdict(list)
    for e, z in Z.items():
        c, r, s, do, ok, ev, n, EP = episodes(z); M, N = c.shape; yr = np.array([time.gmtime(z["T0"]+t*3600).tm_year for t in range(N)]); b = list(z["names"]).index("BTC"); rg = np.random.default_rng(2)
        mkh = np.nan_to_num(np.nanmean(np.where(ok, r, np.nan), 0)); CM = np.cumsum(mkh); sh = {d: ev[d].sum(0)/np.maximum(n, 1) for d in ev}
        # Г0
        a = []; T = np.arange(800, N-80, 72)
        for t in T:
            g = np.where(ok[:, t] & np.isfinite(c[:, t+72]))[0]; R = r[g, t+1:t+73]; f = R.sum(1); m = CM[t+72]-CM[t]; x = R-mkh[t+1:t+73]; j = np.nanargmax(np.abs(np.nan_to_num(x)), 1); a.append(np.column_stack([f, np.full(len(g), m), x[np.arange(len(g)), j]]))
        a = np.concatenate(a); a = a[np.isfinite(a).all(1)]; f, m, j = a.T; print(f"   общих среди всех сдач лонгов: {100*sum(ev[-1][:, t].sum() for t in range(N) if n[t] >= 40 and ev[-1][:, t].sum()/n[t] > .15)/max(ev[-1].sum(), 1):.0f}%"); print(f"\nГ0 {e}: разброс финалов за 72 ч: общий рынок {100*np.cov(f, m)[0, 1]/f.var():.0f}%, один самый сильный час {100*np.cov(f, j)[0, 1]/f.var():.0f}%, остальные 71 час {100*np.cov(f, f-m-j)[0, 1]/f.var():.0f}%")
        # Г1
        lone = {d: np.where(sh[d] < .02, ev[d].sum(0), 0) for d in ev}; cl = {d: np.concatenate([[0], np.cumsum(lone[d])]) for d in ev}; gen = (sh[-1] > .15) & (n >= 40); cg = np.concatenate([[0], np.cumsum(gen)]); D = []
        for t in range(823, N-80, 24):
            if cg[t+1]-cg[t-23] > 0 or n[t] < 30: continue
            k = ((cl[-1][t+1]-cl[-1][t-23])-(cl[1][t+1]-cl[1][t-23]))/n[t]; D.append((t, k, (cl[-1][t+1]-cl[-1][t-23])/n[t], CM[t+24]-CM[t], CM[t+72]-CM[t], c[b, t+24]-c[b, t], c[b, t+72]-c[b, t], float(cg[t+73]-cg[t+1] > 0)))
        D = np.array(D)
        for y in sorted(set(yr[D[:, 0].astype(int)])):
            q = D[yr[D[:, 0].astype(int)] == y]; x = rkc(q[:, 1]); hi, lo = x > .17, x < -.17; o = []
            for nm, k in (("рынок 24ч", 3), ("рынок 72ч", 4), ("BTC 24ч", 5), ("BTC 72ч", 6)): _, t_ = slope_t(q[:, k], x, q[:, 0]//168); o.append("%s много трещин %+.2f%%, мало %+.2f%%, t %.1f" % (nm, 100*q[hi, k].mean(), 100*q[lo, k].mean(), t_)); AL["Г1", nm].append((y, t_))
            x2 = rkc(q[:, 2]); print(f"Г1 {y}, спокойных суток {len(q)}: "+"; ".join(o)+"; общая сдача за 72 ч: %.0f%% против %.0f%%" % (100*q[x2 > .17, 7].mean(), 100*q[x2 < -.17, 7].mean()))
        # Г2
        for d in (-1, 1):
            E_ = collections.defaultdict(list)
            for pl in (0, 1):
                for t in EP[d]:
                    t0 = t
                    if pl: t = t+int(rg.integers(-84, 85))
                    if t < 800 or t+74 >= N: continue
                    g, fp, fo = flinch(c, r, s, do, ok, t); r7 = (c[:, t-1]-c[:, t-169])/s[:, t]; k = np.where(g & np.isfinite(fp) & np.isfinite(fo) & np.isfinite(r7) & np.isfinite(c[:, t+1]))[0]
                    if len(k) < 30: continue
                    A = {"цена": rkc(fp[k]), "люди": rkc(fo[k]), "неделя": rkc(r7[k])}
                    for w in (24, 72):
                        y = np.expm1(c[k, t+1+w]-c[k, t+1]); y = np.nan_to_num(y-np.nanmean(y))
                        for nm, ot in (("цена", "люди"), ("люди", "цена")): X = np.column_stack([A[ot], A["неделя"], np.ones(len(k))]); a = A[nm]-X@np.linalg.lstsq(X, A[nm], rcond=None)[0]; x = rkc(a); E_[pl, nm, w, yr[t0]].append(y[x > 1/6].mean()-y[x < -1/6].mean())
            for nm in ("цена", "люди"):
                for w in (24, 72): print(f"Г2 {e} общая сдача {'лонгов' if d < 0 else 'шортов'}, не вздрогнули ({nm}) минус вздрогнули, {w} ч: "+" | ".join("%d: %+.2f%% t %.1f (эпизодов %d), пустышка %+.2f%% t %.1f" % (y, 100*u[0], u[1], u[2], 100*v[0], v[1]) for y in sorted({k[3] for k in E_}) for u, v in ((tt(E_[0, nm, w, y]), tt(E_[1, nm, w, y])),) if u[2] > 3))
        sys.stdout.flush()
    print("конец")
