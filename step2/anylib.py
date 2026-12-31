"""Любой график: выборка обычных дней, признаки трёх групп, исходы. Правила — PREREG_ANY.md."""
import os, sys; sys.path.insert(0, "step2")
from sixlib import *
import sixlib, pickle, re, html
from numba import prange
HZ = (1, 4, 24, 72, 168)
NON = ["TQQQ", "AMC", "HK0700", "HK0992", "HK1810", "HK0625", "LYTE", "STXX", "COPPER", "NATGAS", "FLEX", "BBX", "CRWD", "FWDI", "BNC", "ANTHROPIC"]
BLK = {1: 24, 4: 24, 24: 24, 72: 72, 168: 168}
@njit(cache=False)
def swings(h, l, c, s, I, T):
    """уровни за 30 дней: разворотный час — максимум (минимум) среди 12 часов с обеих сторон. → до ближайшего верха, до ближайшего низа, касаний рядом, часов от последнего верха и низа"""
    R = np.full((len(I), 5), np.nan)
    for a in range(len(I)):
        i, t = I[a], T[a]; p = c[i, t]; w = s[i, t]
        if t < 745: continue
        up = dn = 20.0; n = 0; au = ad = 720.0
        for j in range(t-720, t-11):
            v = h[i, j]; ok1 = np.isfinite(v); u = l[i, j]; ok2 = np.isfinite(u)
            if not (ok1 and ok2): continue
            for k in range(j-12, j+13):
                if k < 0: continue
                if h[i, k] > v: ok1 = False
                if l[i, k] < u: ok2 = False
            if ok1:
                d = np.log(v/p)/w; au = t-j
                if 0 <= d < up: up = d
                if abs(d) < .25: n += 1
            if ok2:
                d = np.log(p/u)/w; ad = t-j
                if 0 <= d < dn: dn = d
                if abs(d) < .25: n += 1
        R[a] = np.array([up, dn, n, au, ad])
    return R
@njit(cache=False, parallel=True)
def conv(S_, Wk, Bk, Dk):
    n, m, L_ = S_.shape; K_ = len(Bk); R = np.zeros((n, 2*K_), np.float32)
    for a in prange(n):
        for k in range(K_):
            d = Dk[k]; ch = k % m; mx = -1e9; pp = 0; cnt = 0
            for j in range(L_-6*d):
                z = Bk[k]
                for q in range(7): z += Wk[k, q]*S_[a, ch, j+q*d]
                if z > mx: mx = z
                pp += z > 0; cnt += 1
            R[a, 2*k] = mx; R[a, 2*k+1] = pp/cnt
    return R
def shape(lc, lq, s7, I, T):
    """последние 7 дней по 4 часа: цена от нынешней в обычных ходах, оборот к среднему за окно"""
    J = T[:, None]-np.arange(164, -1, -4)[None, :]; a = (lc[I[:, None], J]-lc[I, T][:, None])/s7[I, T][:, None]; v = lq[I[:, None], J]; v = v-np.nanmean(v, 1, keepdims=True)
    return np.nan_to_num(np.clip(np.stack([a, v], 1), -15, 15)).astype(np.float32)
RNG = np.random.default_rng(7); KW = RNG.normal(size=(120, 7)); KW -= KW.mean(1, keepdims=True)*(RNG.random((120, 1)) < .5); KB = RNG.normal(size=120); KD = RNG.integers(1, 7, 120)
def round_(p, w):
    m = 10.0**np.floor(np.log10(p)); x = p/m; g = np.array([1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9, 10]); d = np.log(g[None, :]/x[:, None]); j = np.abs(d).argmin(1); return d[np.arange(len(x)), j]/w
def make(short=False):
    nm, P, W, Q, G2, cf = base(); lc, r1, s7, q7, ok, b = Q["lc"], Q["r1"], Q["s7"], Q["q7"], Q["ok"], Q["b"]; N = lc.shape[1]; q = P["q"]; lq = np.log(np.where(q > 0, q, np.nan))
    for n_ in NON:
        if n_ in nm: ok[nm.index(n_)] = False                                   # акции, сырьё и доли до размещения: не монеты
    r24 = lc-lag(lc, 24); fin = np.isfinite(lc); age = np.cumsum(fin, 1); lastt = np.where(fin.any(1), N-1-fin[:, ::-1].argmax(1), 0); full = N-1-lastt < 48; q24 = roll(q, 24, "mean")
    usual = ok & (age >= 1440) & (np.abs(r24) <= 2*s7) & (q24 <= 3*q7); hh = np.arange(N)
    for i in range(len(nm)):
        if not full[i]: usual[i, max(0, lastt[i]-336):] = False
    T_ = np.arange(1500 if ERA != "new" else 1500, N); T_ = T_[(T_+1) % 12 == 0]; usual[:, np.setdiff1d(hh, T_)] = False; I, T = np.where(usual); print("обычных графиков", len(I), "монет", len(set(I)), "моментов", len(set(T)), "из годных %.0f%%" % (100*len(I)/ok[:, T_].sum()), flush=True)
    w = s7[I, T]; g = lambda k: (lc[I, T]-lc[I, np.maximum(T-k, 0)])/w/math.sqrt(k/24); btc = nm.index("BTC") if "BTC" in nm else 0; lb = lc[btc]; sb = s7[btc]; gb = lambda k: (lb[T]-lb[np.maximum(T-k, 0)])/sb[T]/math.sqrt(k/24)
    okm = np.where(ok, 1.0, np.nan); med = lambda k: np.nan_to_num(np.nanmedian(np.where(ok, lc-lag(lc, k), np.nan)[:, T_], 0)); pos = {t: j for j, t in enumerate(T_)}; tj = np.array([pos[t] for t in T]); m24, m168 = med(24)[tj], med(168)[tj]; br = np.nanmean(np.where(ok, r24 > 0, np.nan)[:, T_], 0)[tj]
    lo, hi = np.nan_to_num(np.log(P["l"]), nan=1e9), np.nan_to_num(np.log(P["h"]), nan=-1e9)
    def ext(k):
        A = np.full(len(I), np.nan); B = np.full(len(I), np.nan)
        for a in range(0, len(I), 20000):
            i, t = I[a:a+20000], T[a:a+20000]; J = np.maximum(t[:, None]-np.arange(k)[None, :], 0); A[a:a+20000] = lo[i[:, None], J].min(1); B[a:a+20000] = hi[i[:, None], J].max(1)
        return A, B
    L1, H1 = ext(24); L7, H7 = ext(168); L30, H30 = ext(720); L90, H90 = ext(min(2160, 1440)); L3, H3 = ext(72); c = lc[I, T]; ps = lambda l_, h_: (c-l_)/np.maximum(h_-l_, 1e-6)
    s1 = np.sqrt(np.maximum(roll(r1**2, 24, "mean"), 1e-9)*24)[I, T]; s30 = np.sqrt(np.maximum(roll(r1**2, 720, "mean"), 1e-9)*24)[I, T]; eff = lambda k: (lc[I, T]-lc[I, T-k])/np.maximum(roll(np.abs(r1), k)[I, T], 1e-6); up = roll(np.maximum(r1, 0), 14)[I, T]; al = roll(np.abs(r1), 14)[I, T]
    rb = np.nan_to_num(np.where(np.isfinite(r1), r1[btc][None, :], 0)); cv = (roll(r1*rb, 720, "mean")/np.maximum(roll(rb**2, 720, "mean"), 1e-12))[I, T]; q4 = roll(q, 4, "mean")
    def rk(k):
        x = np.where(ok, lc-lag(lc, k), np.nan)[:, T_]; o = np.full(x.shape, np.nan)
        for j in range(x.shape[1]):
            v = np.isfinite(x[:, j]); o[v, j] = rankdata(x[v, j])/max(v.sum(), 1)
        return o[I, tj]
    M = {"ход 1ч": g(1), "ход 4ч": g(4), "ход 12ч": g(12), "ход 24ч": g(24), "ход 72ч": g(72), "ход 7д": g(168), "ход 30д": g(720), "место 7д": ps(L7, H7), "место 30д": ps(L30, H30), "место 60д": ps(L90, H90), "до верха 30д": (H30-c)/w, "до низа 30д": (c-L30)/w,
         "размах": np.log(w), "размах сутки/неделя": np.log(s1/w), "размах неделя/месяц": np.log(w/s30), "оборот сутки/неделя": np.log(q24[I, T]/q7[I, T]), "оборот 4ч/сутки": np.log(q4[I, T]/q24[I, T]+1e-3), "оборот": np.log(q7[I, T]), "закрытие в сутках": ps(L1, H1), "прямота 72ч": eff(72), "прямота 7д": eff(168), "перекупленность": up/np.maximum(al, 1e-9),
         "рынок 24ч": m24, "рынок 7д": m168, "ширина рынка": br, "BTC 1ч": gb(1), "BTC 4ч": gb(4), "BTC 24ч": gb(24), "BTC 7д": gb(168), "BTC 30д": gb(720), "связь с BTC": cv, "своё 24ч": (lc[I, T]-lc[I, T-24]-cv*(lb[T]-lb[T-24]))/w, "ранг 24ч": rk(24), "ранг 7д": rk(168), "ранг 30д": rk(720), "час": (T+1) % 24, "день недели": ((T0//3600+T+1)//24+4) % 7, "возраст": np.log(age[I, T])}
    loi, ls, lt_ = np.log(P["oi"]), np.log(P["lsr"]), np.log(P["top"]); bq = np.nan_to_num(b)*np.nan_to_num(q); by = lambda k: (roll(bq, k)/np.maximum(roll(q, k), 1))[I, T]-.5; dl = lambda A, k: A[I, T]-A[I, T-k]; pr = lambda k: 1e4*roll(P["prem"], k, "mean")[I, T]; ln = np.log(q24/np.maximum(roll(P["n"], 24, "mean"), 1)); i6, i24 = roll(G2[:, 0], 6, "mean"), roll(G2[:, 0], 24, "mean")
    PS = {n_: W[I, j, T] for j, n_ in enumerate(("лонги в убытке", "шорты в убытке", "заперты лонги", "заперты шорты", "вход лонгов", "вход шортов", "перевес лонгов", "вошли за сутки"))}
    PS.update({"приток ускоряется": np.log((i6[I, T]+1e-5)/(i24[I, T]+1e-5)), "шорты среди новых": G2[I, 1, T], "толпа": ls[I, T], "толпа за сутки": dl(ls, 24), "толпа за неделю": dl(ls, 168), "крупные": lt_[I, T], "крупные минус толпа": lt_[I, T]-ls[I, T], "крупные за сутки": dl(lt_, 24), "покупки 4ч": by(4), "покупки 24ч": by(24), "покупки 7д": by(168),
               "ОИ 4ч": dl(loi, 4), "ОИ 24ч": dl(loi, 24), "ОИ 7д": dl(loi, 168), "ОИ к обороту": loi[I, T]+c-np.log(q24[I, T]*24), "премия 24ч": pr(24), "премия 7д": pr(168), "фандинг сутки": cf[I, T+1]-cf[I, T+1-24], "размер сделки": dl(ln, 24)})
    sw_ = swings(P["h"], P["l"], P["c"], s7, I, T); E_ = {n_: sw_[:, j] for j, n_ in enumerate(("до верхнего уровня", "до нижнего уровня", "касаний рядом", "часов от верха", "часов от низа"))}; pv = lambda k0, k1, A, f: None
    L7p, H7p = np.full(len(I), np.nan), np.full(len(I), np.nan)
    for a in range(0, len(I), 20000): i, t = I[a:a+20000], T[a:a+20000]; J = t[:, None]-np.arange(24, 192)[None, :]; L7p[a:a+20000] = lo[i[:, None], J].min(1); H7p[a:a+20000] = hi[i[:, None], J].max(1)
    ud = roll(np.nan_to_num(q)*np.sign(np.nan_to_num(r1)), 168)[I, T]/np.maximum(roll(q, 168)[I, T], 1); dd = lambda k: (lc[I, T-24*k]-lc[I, T-24*(k+1)])/w
    E_.update({"ложный пробой вверх": np.where(H1 > H7p, (H1-c)/w, 0), "ложный пробой вниз": np.where(L1 < L7p, (c-L1)/w, 0), "пробой вверх": (c-H7p)/w, "пробой вниз": (L7p-c)/w, "сжатие сутки/неделя": (H1-L1)/np.maximum(H7-L7, 1e-6), "сжатие 3д/30д": (H3-L3)/np.maximum(H30-L30, 1e-6), "круглое число": round_(np.exp(c), w), "оборот на росте": ud, "день −1": dd(1), "день −2": dd(2), "день −3": dd(3)})
    SH = conv(shape(lc, lq, s7, I, T), KW, KB, KD); X = np.column_stack([*M.values(), *PS.values(), *E_.values()]).astype(np.float32); X[~np.isfinite(X)] = np.nan; nmf = [*M, *PS, *E_]; grp = ["математика"]*len(M)+["психология"]*len(PS)+["глаз"]*len(E_)
    Y, Z, F = {}, {}, {}
    for h in HZ:
        e = T+1+h; v = e < N; e = np.minimum(e, N-1); y = np.where(v, lc[I, e]-lc[I, np.minimum(T+1, N-1)], np.nan); m = np.full(len(I), np.nan); f = fwd(lc, h)-lc
        for t in T_:
            if t+1+h < N: x = f[ok[:, t], t+1]; x = x[np.isfinite(x)]; m[T == t] = np.median(x) if len(x) >= 40 else np.nan
        Y[h] = y; Z[h] = y-m; F[h] = cf[I, np.minimum(e+1, N)]-cf[I, np.minimum(T+2, N)]
    print("признаков", X.shape[1], "формы", SH.shape[1], flush=True); return dict(nm=nm, P=P, W=W, Q=Q, cf=cf, I=I, T=T, X=X, SH=SH, names=nmf, grp=np.array(grp), Y=Y, Z=Z, F=F, w=w)
def acc(p, y, T, h, k=None):
    """доля верных по блокам времени → (среднее по случаям, среднее по блокам, t, n, блоков)"""
    v = np.isfinite(y) & (y != 0) & np.isfinite(p) & (p != .5); v = v if k is None else v & k
    if v.sum() < 30: return (float("nan"),)*3+(int(v.sum()), 0)
    hit = ((p > .5) == (y > 0))[v].astype(float); g = T[v]//BLK[h]; u, j = np.unique(g, return_inverse=True); n = np.bincount(j); m = np.bincount(j, hit)/n; return hit.mean(), m.mean(), tt(m-.5) if len(m) > 3 else float("nan"), int(v.sum()), len(u)
sho = lambda a: "верно %.1f%% (по суткам %.1f%%, t %.1f), n %d" % (100*a[0], 100*a[1], a[2], a[3])
def money(p, D, h, k, cost=.004):
    y, f = D["Y"][h], D["F"][h]; v = k & np.isfinite(y) & np.isfinite(p); s = np.where(p > .5, 1, -1); r = s*(np.expm1(y)-f)-cost; r = r[v]; g = D["T"][v]//BLK[h]; return "сырые деньги %+.2f%% на сделку (t %.1f, n %d)" % (100*r.mean(), ct(r, g), len(r)) if len(r) > 30 else "мало"
def brain(D):
    """правила xstory на этих же моментах: −1 слабее рынка, +1 сильнее, 0 «не знаю»"""
    Q, W, P = D["Q"], D["W"], D["P"]; pr = roll(P["prem"], 24, "mean"); o = np.zeros(len(D["I"]))
    for t in np.unique(D["T"]):
        k, sc = score(W[:, 7], Q["s7"], Q["ok"], t)
        if sc is None: continue
        r = rankdata(np.nan_to_num(pr[k, t]))/len(k); d = {i: -1 if s > .9 else -1 if a <= .05 and pr[i, t] < 0 else 1 if s <= .1 else 0 for i, s, a in zip(k, sc, r)}; j = np.where(D["T"] == t)[0]; o[j] = [d.get(i, 0) for i in D["I"][j]]
    return o
