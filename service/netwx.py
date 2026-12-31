"""Погода: сколько самое большее пройдёт монета за следующие 5 минут. Только минутные свечи — то же самое есть у живой службы."""
import numpy as np, math
NM = ["p1", "p5", "p15", "p60", "p240", "p1440", "a5", "a60", "W0", "v5", "v60", "пусто60", "b1", "b5", "b60", "bW0", "час1", "час2", "выходной", "традиц", "скачок5", "время_от_пика"]
def roll(x, k, f):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    y = np.concatenate([np.full(k-1, np.nan), x]); return f(sw(y, k), axis=1)
def rmax(x, k):                                                                          # скользящий максимум за k минут, быстро
    y = np.asarray(x, float).copy(); d = 1
    while d*2 <= k: y[d:] = np.fmax(y[d:], y[:-d]); d *= 2
    r = k-d
    if r > 0: y[r:] = np.fmax(y[r:], y[:-r])
    return y
def rsum(x, k): c = np.concatenate([[0], np.cumsum(np.nan_to_num(x))]); i = np.arange(1, len(x)+1); return c[i]-c[np.maximum(i-k, 0)]
def base(O):
    """O: минуты × (o,h,l,c,объём), дыры заполнены. → признаки на КОНЕЦ каждой минуты, без времени"""
    h, l, c, v = O[:, 1], O[:, 2], O[:, 3], O[:, 4]; r = np.abs(np.diff(np.log(c), prepend=np.log(c[0]))); R = {}
    for k in (1, 5, 15, 60, 240, 1440): R[f"p{k}"] = 1e4*(rmax(h, k)+rmax(-l, k))/c
    R["a5"] = 1e4*rsum(r, 5); R["a60"] = 1e4*rsum(r, 60); pc = np.concatenate([np.full(5, c[0]), c[:-5]]); dv = 1e4*np.maximum(rmax(h, 5)/pc-1, 1+rmax(-l, 5)/pc)      # самый большой уход за последние 5 минут от цены до них
    R["скачок5"] = dv; R["W0"] = rsum(dv, 1440)/np.minimum(np.arange(1, len(c)+1), 1440); R["v5"] = rsum(v, 5); R["v60"] = rsum(v, 60); R["v1440"] = rsum(v, 1440); R["пусто60"] = rsum((v <= 0).astype(float), 60)
    R["время_от_пика"] = R["p5"]/(R["p60"]+1); return R
def target(O): R = base(O); d = R["скачок5"]; return np.concatenate([d[5:], np.full(5, np.nan)])
def feats(R, B, t, trad):
    """t — конец минуты, секунды"""
    lg = lambda x: np.log(np.maximum(x, 0)+1); hh = (t % 86400)/86400*2*math.pi; wd = ((t//86400+4) % 7); X = [lg(R[k]) for k in ("p1", "p5", "p15", "p60", "p240", "p1440", "a5", "a60", "W0")]+[np.log((R["v5"]*288+1)/(R["v1440"]+1)), np.log((R["v60"]*24+1)/(R["v1440"]+1)), R["пусто60"]]+[lg(B[k]) for k in ("p1", "p5", "p60", "W0")]+[np.sin(hh), np.cos(hh), ((wd == 0) | (wd == 6)).astype(float), np.full(len(t), float(trad)), lg(R["скачок5"]), R["время_от_пика"]]
    return np.stack(X, 1).astype(np.float32)
def candles(bs, t0, t1):
    """байты месячных файлов (время, объём, закрытие, максимум, минимум, открытие) → минуты t0…t1 без дыр"""
    import gzip
    n = (t1-t0)//60; O = np.full((n, 5), np.nan)
    for b in bs:
        if not b: continue
        x = np.array([l.split(",")[:6] for l in gzip.decompress(b).decode().splitlines() if l and l[0].isdigit()], float); i = ((x[:, 0]-t0)//60).astype(int); w = (i >= 0) & (i < n) & (x[:, 2] > 0); O[i[w]] = x[w][:, [5, 3, 4, 2, 1]]
    ok = np.isfinite(O[:, 3])
    if ok.sum() < 1500: return None
    j = np.maximum.accumulate(np.where(ok, np.arange(n), -1)); f = np.argmax(ok); j = np.where(j < 0, f, j); c = O[j, 3]; O[~ok, 0] = O[~ok, 1] = O[~ok, 2] = O[~ok, 3] = c[~ok]; O[~ok, 4] = 0; return O
