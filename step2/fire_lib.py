"""Костёр: общее. Корея и мир на одной 15-минутной сетке, эпизоды, моменты, итоги. PREREG_FIRE.md"""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
import os, glob, json, math, time, collections, subprocess, warnings; warnings.simplefilter("ignore"); import numpy as np
from helm_lib import fetch, tt, acct, DAY
COST = .004; CUT = 1751328000                                                                      # 01.07.2025
def grid(run_kr, run_w, srcs=("upbit", "bithumb")):
    fetch(run_kr, "scan-*", "kr"); fetch(run_w, "fire_w", "w"); z = np.load(glob.glob("w/**/w15.npz", recursive=True)[0]); G = {k: z[k] for k in z.files}; z = np.load(glob.glob("w/**/wh.npz", recursive=True)[0]); G.update({k: z[k] for k in z.files if k != "T0"}); G["T0"] = int(G["T0"])
    old_ = np.isfinite(G["HC"][:, 3, :(1796083200-G["T0"])//3600]).any(1); old_[G["bix"]] = True; G["OK"][~old_] = False; lc = np.log(G["HC"][:, 3, -900:].astype(float)); ok = G["OK"][:, -900:]; r1 = np.clip(np.diff(lc, axis=1, prepend=np.nan), -.3, .3)
    for h in range(150, 900):
        g = ok[:, h-1] & np.isfinite(r1[:, h]); G["MK"][0, h-900] = r1[g, h].mean() if g.sum() >= 20 else np.nan
        for k, d in ((1, 24), (2, 4)):
            if h+d < 900: v = lc[ok[:, h], h+d]-lc[ok[:, h], h]; v = v[np.isfinite(v)]; G["MK"][k, h-900] = np.expm1(np.clip(v, -.7, .7)).mean() if len(v) >= 20 else np.nan
    kc = [str(x) for x in G["kc"]]; ix = {c: i for i, c in enumerate(kc)}; N = G["W"].shape[2]; hd = (1796083200-G["T0"])//3600; P = G["PR"]; D = P[:, hd:].copy(); cs = np.cumsum(np.nan_to_num(D), 1); n = np.cumsum(np.isfinite(D), 1); k = np.arange(D.shape[1]); a = np.maximum(k-24, -1); P[:, hd:] = np.where(n > 0, (cs-np.where(a >= 0, cs[:, a], 0))/np.maximum(n-np.where(a >= 0, n[:, a], 0), 1), np.nan)   # декабрь: к среднему за сутки, как в архиве
    for s in srcs:
        C = np.full((len(kc), N), np.nan, np.float32); V = np.zeros((len(kc), N), np.float32); usd = None; btc = None
        for f in sorted(glob.glob(f"kr/**/kr15_{s}_*.npz", recursive=True)):
            q = np.load(f); X = q["X"]
            for j, c in enumerate(q["names"]):
                c = str(c)
                if c == "BTC": btc = X[j, 0].copy()
                if c in ix: C[ix[c]] = X[j, 0]; V[ix[c]] = np.nan_to_num(X[j, 1])
        w = G["W"][ix["BTC"], 2]; fx = ffill(btc.astype(float)[None])[0]/ffill(w.astype(float)[None])[0]; G[s] = dict(C=ffill(C), raw=np.isfinite(C), V=V, fx=fx)     # воны за доллар по биткоину
    return G, kc, ix
def ffill(a):
    k = np.where(np.isfinite(a), np.arange(a.shape[1]), 0); np.maximum.accumulate(k, axis=1, out=k); return np.take_along_axis(a, k, 1)
def roll(V, n): c = np.cumsum(V.astype(float), 1); o = np.full(V.shape, np.nan, np.float32); o[:, n-1] = c[:, n-1]; o[:, n:] = c[:, n:]-c[:, :-n]; return o
def fires(G, s, mult=5, usd=3e5, up=.03):
    """эпизоды: [монета, бар загорелся, базовый час, ход Корея, ход мир, переплата]"""
    K = G[s]; V4 = roll(K["V"], 4); W7 = roll(K["V"], 672); base = np.full(V4.shape, np.nan, np.float32); base[:, 4:] = W7[:, :-4]/168; C = K["C"]; W = G["W"][:, 2]; age = np.cumsum(K["raw"], 1); k1 = np.full(C.shape, np.nan, np.float32); k1[:, 4:] = C[:, 4:]/C[:, :-4]-1; Wf = ffill(W); w1 = np.full(C.shape, np.nan, np.float32); w1[:, 4:] = Wf[:, 4:]/Wf[:, :-4]-1
    pr = C/K["fx"][None]/Wf-1; pr[np.abs(pr) > .6] = np.nan; seen = np.cumsum(K["raw"], 1) > 0; med = np.nanmedian(np.where(np.isfinite(W) & seen, pr, np.nan), 0); pr = pr-med; G[s].update(pr=pr, V4=V4, k1=k1, w1=w1)
    h = (np.arange(C.shape[1])+1)//4-1; okh = np.zeros(C.shape, bool); okh[:, 4:] = G["OK"][G["bix"]][:, h[4:]]; first = np.argmax(K["raw"], 1); first = np.where(K["raw"].any(1), first, 10**9)
    hit = (V4 >= mult*base) & (V4/K["fx"][None] >= usd) & (k1 >= up) & okh & np.isfinite(W) & (np.arange(C.shape[1])[None]-first[:, None] >= 14*96) & (np.abs(pr) <= .35); E = []
    for i in range(len(C)):
        last = -10**9
        for t in np.where(hit[i])[0]:
            if t-last >= 96: E.append((i, int(t)))
            if t-last >= 96: last = t
    return E, base
def life(G, s, i, t, base, H=96):
    """путь костра по барам t..t+H: оборот часа в обычных часах"""
    v = G[s]["V4"][i, t:t+H+1].astype(float)/max(float(base[i, t]), 1e-9); return v
def moments(v):
    """бар (от начала) каждого момента или −1"""
    n = len(v); o = {"загорелся": 0}; b = v >= 5; z = lambda k: len(v) > k and b[:k+1].all(); o["горит 2ч"] = 8 if z(8) else -1; o["горит 4ч"] = 16 if z(16) else -1; o["растёт"] = 4 if n > 4 and v[4] > v[0] else -1; o["падает, горит"] = 4 if n > 4 and v[4] <= v[0] and v[4] >= 5 else -1
    mx = np.maximum.accumulate(v); q = np.where(v[4:] < mx[4:]/3)[0]; o["погас"] = int(q[0])+4 if len(q) else -1; return o
def fund(G, i, a, b):
    """сумма фандинга между барами a и b (закрытия)"""
    f = G["CF"][G["bix"][i]]; return float(f[min((b+1)//4, len(f)-1)]-f[min((a+1)//4, len(f)-1)])
def hold(G, i, a, b, side):
    """итог от закрытия бара a до закрытия бара b: side +1 лонг, −1 шорт; издержки и фандинг вычтены"""
    c = G["W"][i, 2]; n = len(c)
    if b >= n or not np.isfinite(c[a]): return np.nan
    e = c[b]
    if not np.isfinite(e):
        g = np.where(np.isfinite(c[a:b+1]))[0]; 
        if len(g) < 2: return np.nan
        e = c[a+g[-1]]
    return side*(float(e)/float(c[a])-1)-COST-side*fund(G, i, a, b)
def barrier(G, i, a, side, tp, sl, H=96):
    """тейк/стоп по 15-минутным свечам; обе в одной свече — стоп. → итог, баров, чем"""
    hi, lo, c = (G["W"][i, k, a+1:a+1+H].astype(float) for k in (0, 1, 2)); p = float(G["W"][i, 2, a])
    if len(c) < H or not np.isfinite(p) or not np.isfinite(c).any(): return np.nan, 0, "нет"
    U, D = (hi >= p*(1+tp), lo <= p*(1-sl)) if side > 0 else (lo <= p*(1-tp), hi >= p*(1+sl)); u = np.where(U)[0]; d = np.where(D)[0]; u = u[0] if len(u) else 999; d = d[0] if len(d) else 999
    if u == d == 999: g = np.where(np.isfinite(c))[0][-1]; return side*(c[g]/p-1)-COST-side*fund(G, i, a, a+1+g), g+1, "время"
    if d <= u: return -sl-COST-side*fund(G, i, a, a+1+d), d+1, "стоп"
    return tp-COST-side*fund(G, i, a, a+1+u), u+1, "тейк"
def mkt(G, t, d=1):
    """ход средней монеты вперёд от бара t: d=1 сутки, 2 четыре часа"""
    h = min((t+1)//4-1, G["MK"].shape[1]-1); return float(G["MK"][d, h])
def line(nm, x, t):
    x, t = np.asarray(x, float), np.asarray(t); g = np.isfinite(x); x, t = x[g], t[g]; m, T = tt(x, t); d = collections.defaultdict(float); [d.__setitem__(a//86400, d[a//86400]+b) for a, b in zip(t, x)]; top = set(sorted(d, key=lambda k: -d[k])[:5]); r = np.array([a//86400 not in top for a in t], bool); run = w = 0
    for b in x[np.argsort(t)]: run = run+1 if b <= 0 else 0; w = max(w, run)
    return "n %4d, %+.2f%% (мед %+.2f), t %+.1f, в плюсе %2.0f, без 5 лучших дней %+.2f, серия убытков %d" % (len(x), 100*m, 100*np.median(x) if len(x) else 0, T, 100*(x > 0).mean() if len(x) else 0, 100*x[r].mean() if r.any() else 0, w) if len(x) >= 20 else "n %4d, %s" % (len(x), "%+.2f%%" % (100*x.mean()) if len(x) else "—")
