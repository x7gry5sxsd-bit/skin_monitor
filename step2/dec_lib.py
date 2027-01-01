"""Решение: дневная панель всего рынка и деньги. Правила — PREREG_DECIDE.md."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
import warnings; warnings.simplefilter("ignore")
from lib import *
import glob, subprocess, shutil
from numba import njit
T0 = ts(2019, 12, 1); DI = lambda *a: (ts(*a)-T0)//86400; STB = {"USDC", "BUSD", "TUSD", "FDUSD", "USDP", "DAI", "EUR", "GBP", "BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "BTCST", "PAXG", "XAUT", "XAU", "XAG", "USDE", "USD1", "AEUR", "BFUSD", "ALL", "COCOS"}
PER = {"учёба 2020–22": (DI(2020, 2, 1), DI(2023, 1, 1)), "выбор 2023–24": (DI(2023, 1, 1), DI(2025, 1, 1)), "закрытое 2025–26": (DI(2025, 1, 1), DI(2027, 1, 1))}
def fetch(run, pat, d): os.makedirs(d, exist_ok=True); subprocess.run(["gh", "run", "download", str(run), "-p", pat, "-D", d], check=True)
def rollm(a, w): z = np.nan_to_num(a); n = np.isfinite(a).astype(float); c, k = np.cumsum(z, 1), np.cumsum(n, 1); r = np.full_like(a, np.nan); c0 = np.concatenate([np.zeros((len(a), 1)), c[:, :-w]], 1); k0 = np.concatenate([np.zeros((len(a), 1)), k[:, :-w]], 1); s, q = c[:, w-1:]-c0, k[:, w-1:]-k0; r[:, w-1:] = np.where(q >= .8*w, s/np.maximum(q, 1), np.nan); return r
def lagd(a, k): r = np.full_like(a, np.nan); r[:, k:] = a[:, :-k] if k else a; return r
class Pan: pass
def panel():
    z = np.load(glob.glob("data/**/day.npz", recursive=True)[0]); nm = [str(x) for x in z["names"]]; X = z["X"].astype(float); X[:, 3] = z["c"]; tr = {x["name"][:-5] for x in get(f"{G}/futures/usdt/contracts") or [] if x.get("contract_type")}; k = [i for i, n in enumerate(nm) if n not in STB and n not in tr and not n.endswith(("UP", "DOWN"))]; print("акции, металлы и прочее не крипта — убрано", len([n for n in nm if n in tr])); return prep([nm[i] for i in k], X[k])
def prep(nm, X):
    D = Pan(); D.nm = nm; D.o, D.h, D.l, D.c, D.q, D.n, D.tb, D.f = (X[:, j] for j in range(8)); D.N = X.shape[2]; D.M = len(nm); c = D.c; cut = 0
    for i in range(D.M):                                                                      # смена номинала: скачок ≥ 6 раз за день вместе с перерывом или без — дальше новая монета не склеивается
        v = np.where(np.isfinite(c[i]))[0]; r = np.abs(np.diff(np.log(c[i, v]))); b = np.where((r > math.log(6)) & (np.diff(v) > 1))[0]
        for j in b: a = slice(0, v[j]+1); X[i, :7, a] = np.nan; cut += 1
    X[:, :7][np.repeat(~(np.nan_to_num(X[:, 4:5]) > 0), 7, 1)] = np.nan; c = D.c = X[:, 3]; D.cut = cut; D.live = np.isfinite(c); D.dead = (~D.live[:, -4:].any(1)).sum(); D.age = np.cumsum(D.live, 1); D.lc = np.log(c); D.r = D.lc-lagd(D.lc, 1); D.q30 = rollm(D.q, 30); D.ok = D.live & (D.age >= 60) & (D.q30 >= 5e6); D.s = np.clip(np.sqrt(rollm(D.r**2, 30)), .01, .5); D.sma = rollm(c, 50); D.r30 = D.lc-lagd(D.lc, 30); D.up = D.ok & (c > D.sma) & (D.r30 > 0); D.dn = D.ok & (c < D.sma) & (D.r30 < 0)
    return D
def hl50(D):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    H, L = np.full_like(D.c, np.nan), np.full_like(D.c, np.nan); z = np.where(D.live, D.h, -np.inf); y = np.where(D.live, D.l, np.inf); H[:, 50:] = sw(z, 50, 1)[:, :-1].max(-1)[:, :D.N-50]; L[:, 50:] = sw(y, 50, 1)[:, :-1].min(-1)[:, :D.N-50]; return H, L
@njit(cache=False)
def trade(o, h, l, c, f, on, s, a, d, k0, kt, mx, use):
    """вход по открытию дня a; отмена k0 размахов; подтяжка kt размахов от лучшего закрытия; use=1 — выход, когда on погас. → доход до издержек, день выхода, худшее"""
    N = len(c); e = o[a]; st = e*(1-d*k0*s) if k0 > 0 else 0.; best = e; last = e; j = a; w = 0.; fu = 0.
    while j < N and j < a+mx:
        if not np.isfinite(c[j]):                                                                # снята с торгов — по последней цене
            m = j
            while m < N and not np.isfinite(c[m]): m += 1
            if m >= N or m-j > 5: break
            j = m; continue
        if k0 > 0 and ((d > 0 and l[j] <= st) or (d < 0 and h[j] >= st)):
            x = min(st, o[j])*.995 if d > 0 else max(st, o[j])*1.005; return d*(x/e-1)-d*fu, j, min(w, d*(x/e-1))
        w = min(w, d*((l[j] if d > 0 else h[j])/e-1)); last = c[j]; fu += f[j]
        if d*(c[j]-best) > 0: best = c[j]
        if kt > 0:
            n = best*(1-d*kt*s)
            if d*(n-st) > 0: st = n
        if use == 1 and not on[j] and j+1 < N: 
            x = o[j+1] if np.isfinite(o[j+1]) else c[j]; return d*(x/e-1)-d*fu, j+1, w
        j += 1
    return d*(last/e-1)-d*fu, min(j, N-1), w
def run(D, sig, on, d, k0, kt, mx=3650, use=0, late=0, lo=0, hi=10**9, flt=None, cost=.004):
    """sig — условие (n×дни), вход — на первом дне условия, если монета без сделки. → массив сделок [монета, день, доход, R, дней, худшее, размах]"""
    T = []
    for i in range(D.M):
        t = max(lo, 61); free = 0; S = sig[i]
        while t < min(hi, D.N-1-late):
            if not S[t] or (S[t-1] and t > lo and free <= t-1 and use == 1) or t < free: t += 1; continue
            a = t+1+late
            if not np.isfinite(D.o[i, a]) or not np.isfinite(D.s[i, t]): t += 1; continue
            if flt is not None and not flt[i, t]: t += 1; continue
            r, e, w = trade(D.o[i], D.h[i], D.l[i], D.c[i], D.f[i], on[i], D.s[i, t], a, d, k0, kt, mx, use); u = (k0 if k0 > 0 else 2.)*D.s[i, t]; T.append((i, t, r-cost, (r-cost)/u, e-a, w, D.s[i, t])); free = e; t = max(e, t+1)
    return np.array(T) if T else np.zeros((0, 7))
def month(t): return np.array([time.gmtime(T0+int(x)*86400).tm_year*12+time.gmtime(T0+int(x)*86400).tm_mon for x in t])
def show(lab, T, D=None):
    if len(T) < 20: return f"   {lab}: мало ({len(T)})"
    r = T[:, 3]; g = month(T[:, 1]); w = r[r > 0]; L_ = r[r <= 0]; top = np.sort(r)[::-1]; return "   %s: сделок %d, месяцев %d | средний %+.2f R (t %.2f), в плюсе %.0f%%, выигрыш %.1f R, ошибка %.1f R, дней %.0f | в деньгах %+.2f%% на сделку, худшая %+.0f%%, лучшая %+.0f%% | без пяти лучших %+.2f R" % (lab, len(T), len(set(g)), r.mean(), ct(r, g), 100*(r > 0).mean(), w.mean() if len(w) else 0, L_.mean() if len(L_) else 0, np.median(T[:, 4]), 100*T[:, 2].mean(), 100*T[:, 2].min(), 100*T[:, 2].max(), (r.sum()-top[:5].sum())/len(r))
def book(D, on, d, lo, hi, cost=.002, cap=None):
    """равные доли на все монеты в игре: доля работает, когда условие верно. → дневной доход"""
    W = np.zeros((D.M, D.N)); n = D.ok.sum(0) if cap is None else np.full(D.N, cap); W[:, 1:] = (on[:, :-1]/np.maximum(n[:-1], 1)); x = np.nan_to_num(np.expm1(D.r)); g = d*(W*(x-np.nan_to_num(D.f))).sum(0)-cost*np.abs(np.diff(W, axis=1, prepend=0)).sum(0); return g[lo:hi]
def perf(g):
    e = np.cumprod(1+np.maximum(g, -.99)); p = np.maximum.accumulate(np.concatenate([[1], e]))[1:]; return "×%.2f, в год %+.0f%%, Шарп %.2f, просадка %.0f%%" % (e[-1], 100*(e[-1]**(365/len(g))-1), g.mean()/g.std()*math.sqrt(365) if g.std() > 0 else 0, 100*(e/p-1).min())
