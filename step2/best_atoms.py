"""48 ситуаций. Всё считается по данным часа t и раньше. Пороги записаны до расчёта."""
from edgelib import *
def ffill(a):
    m = np.isfinite(a); ix = np.where(m, np.arange(a.shape[1]), 0); np.maximum.accumulate(ix, 1, out=ix); return a[np.arange(a.shape[0])[:, None], ix]
def setup():
    nm, P, W, Q, G2, cf = prep(); lc, ok = Q["lc"], Q["ok"].copy(); N = lc.shape[1]; ix = {c: i for i, c in enumerate(nm)}
    for x in json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt")):                    # Корея: 7 суток вокруг листинга
        i = ix.get(x["f"]); h = (x["t"]-T0)//3600
        if i is not None and -200 < h < N+200: ok[i, max(0, h-168):max(0, h+168)] = False
    fin = np.isfinite(lc); last = np.where(fin.any(1), N-1-fin[:, ::-1].argmax(1), 0)
    for i in range(len(nm)):
        if N-1-last[i] >= 48: ok[i, max(0, last[i]-336):] = False
    Q["ok"] = ok; return nm, P, W, Q, G2, cf
def atoms(nm, P, W, Q, cf):
    lc, ok, r1, s7 = Q["lc"], Q["ok"], np.nan_to_num(Q["r1"]), Q["s7"]; N = lc.shape[1]; f4 = np.float32; okf = np.where(ok, 1., np.nan); n_ok = ok.sum(0); mk = np.where(n_ok >= 20, (np.clip(r1, -.5, .5)*ok).sum(0)/np.maximum(n_ok, 1), 0); rr = r1-mk[None, :]
    S = lambda a, k: np.nan_to_num(roll(a, k), nan=0).astype(f4); mS = lambda k: np.convolve(mk, np.ones(k), "full")[:N]; sg = lambda k: (lag(s7, k)*math.sqrt(k/24)); z = lambda k: S(r1, k)/sg(k); rz = lambda k: S(rr, k)/sg(k)
    loi = Q["loi"]; dO = lambda k: loi-lag(loi, k); q = np.nan_to_num(P["q"]); q7 = Q["q7"]; q24 = roll(q, 24, "mean"); vr = q24/lag(q7, 24); vh = q/lag(q7, 1); rk = np.full(lc.shape, np.nan, f4)
    for t in range(N):
        k = np.where(ok[:, t])[0]
        if len(k) >= 20: rk[k, t] = rankdata(s7[k, t])/len(k)
    z1, rz1, rz4, rz24, rz72 = z(1), rz(1), rz(4), rz(24), rz(72); r24 = S(r1, 24); s4 = S(rr, 4); m4 = mS(4)
    # соседи: 10 самых связанных по остаткам за 30 дней, раз в неделю
    nz4 = np.full(lc.shape, np.nan, f4)
    for t0 in range(744, N, 168):
        k = np.where(ok[:, t0-1])[0]
        if len(k) < 30: continue
        X = np.clip(rr[k, t0-720:t0], -.2, .2); X = (X-X.mean(1, keepdims=True))/(X.std(1, keepdims=True)+1e-9); C = X@X.T/720; np.fill_diagonal(C, -9); nb = np.argsort(-C, 1)[:, :10]; e = min(N, t0+168); a = s4[k][:, t0:e]; g = a[nb].mean(1); h0 = S(rr, 4)[k][:, t0-720:t0][nb].mean(1).std(1); nz4[k, t0:e] = g/h0[:, None]
    btc = nm.index("BTC"); bz = z1[btc]; pm = P["prem"]; pd_ = pm-lag(roll(pm, 24, "mean"), 1); f24 = cf[:, 1:]-np.concatenate([np.zeros((len(nm), 24)), cf[:, 1:-24]], 1); bq = np.nan_to_num(Q["b"])*q; by = roll(bq, 24)/np.maximum(roll(q, 24), 1)-.5
    H, L_ = np.nan_to_num(np.log(P["h"]), nan=-1e9), np.nan_to_num(np.log(P["l"]), nan=1e9)
    def ext(a, k, f): v = sw(a, k, 1); o = np.full(lc.shape, np.nan); o[:, k-1:] = f(v, -1); return o
    h24, l24, h168, l168 = ext(H, 24, np.max), ext(L_, 24, np.min), ext(H, 168, np.max), ext(L_, 168, np.min); h60, l60 = lag(ext(H, 1440, np.max), 1), lag(ext(L_, 1440, np.min), 1); sq = lag((h24-l24)/np.maximum(h168-l168, 1e-6), 1)
    ls, tp = np.log(P["lsr"]), np.log(P["top"]); dl = ls-lag(ls, 24); dw = (tp-ls)-lag(tp-ls, 24); ts_ = q/np.maximum(np.nan_to_num(P["n"]), 1); tz = ts_/np.maximum(lag(roll(ts_, 168, "mean"), 1), 1e-9); d1, d2, d3 = r24, lag(r24, 24), lag(r24, 48); wk = np.array([((T0//3600+t)//24+4) % 7 in (0, 6) for t in range(N)])[None, :]; red7 = sum(((lag(r24, 24*k) if k else r24) < 0).astype(int) for k in range(7)) == 7; s24r = r24/lag(s7, 24)
    dec = lambda lo: None; cr, up = (m4 <= -.04)[None, :], (m4 >= .04)[None, :]; q10 = np.full(N, np.nan); q90 = np.full(N, np.nan)
    for t in np.where(np.abs(m4) >= .04)[0]:
        v = rz4[ok[:, t], t]
        if len(v) >= 30: q10[t], q90[t] = np.nanquantile(v, [.1, .9])
    A = {"паника: рывок вниз за час, позиции закрываются": (rz1 <= -5) & (dO(1) <= -.03), "рывок вниз за час, входят новые": (rz1 <= -5) & (dO(1) >= .02), "рывок вниз за час, позиции на месте": (rz1 <= -5) & (np.abs(dO(1)) < .02),
         "вынос шортов: рывок вверх за час, позиции закрываются": (rz1 >= 5) & (dO(1) <= -.03), "рывок вверх за час, входят новые": (rz1 >= 5) & (dO(1) >= .02), "рывок вверх за час, позиции на месте": (rz1 >= 5) & (np.abs(dO(1)) < .02),
         "провал за 4 часа, позиции закрываются": (rz4 <= -5) & (dO(4) <= -.05), "провал за 4 часа, входят новые": (rz4 <= -5) & (dO(4) >= .05), "взлёт за 4 часа, позиции закрываются": (rz4 >= 5) & (dO(4) <= -.05), "взлёт за 4 часа, входят новые": (rz4 >= 5) & (dO(4) >= .05),
         "паника рынка: монету побило сильнее всех": cr & (rz4 <= q10[None, :]), "паника рынка: монета устояла": cr & (rz4 >= q90[None, :]), "рынок рванул вверх: монета отстала": up & (rz4 <= q10[None, :]), "рынок рванул вверх: монета впереди": up & (rz4 >= q90[None, :]),
         "сильный рост суток с оборотом": (rz24 >= 3) & (vr >= 2), "сильный рост суток без оборота": (rz24 >= 3) & (vr < 1.5), "сильное падение суток с оборотом": (rz24 <= -3) & (vr >= 2), "сильное падение суток без оборота": (rz24 <= -3) & (vr < 1.5), "сильный рост трёх суток": rz72 >= 3, "сильное падение трёх суток": rz72 <= -3,
         "соседи выросли, монета молчит": (nz4 >= 3) & (rz4 <= .5), "соседи упали, монета молчит": (nz4 <= -3) & (rz4 >= -.5), "монета выросла одна": (rz4 >= 4) & (nz4 < .5), "монета упала одна": (rz4 <= -4) & (nz4 > -.5), "BTC рванул вверх, монета молчит": (bz >= 4)[None, :] & (z1 <= .5), "BTC рванул вниз, монета молчит": (bz <= -4)[None, :] & (z1 >= -.5),
         "фьючерс резко дешевле индекса": pd_ <= -.003, "фьючерс резко дороже индекса": pd_ >= .003, "шорты платят больше 0,5% в сутки": f24 <= -.005, "лонги платят больше 0,2% в сутки": f24 >= .002, "шорты платят, а цена не падает": (f24 <= -.005) & (r24 >= 0),
         "покупают, а цена не растёт": (by >= .03) & (r24 <= 0), "продают, а цена не падает": (by <= -.05) & (r24 >= 0), "огромный оборот часа без хода": (vh >= 8) & (np.abs(z1) < 1.5), "пробой вверх после сжатия": (sq <= .15) & (z1 >= 3), "пробой вниз после сжатия": (sq <= .15) & (z1 <= -3),
         "максимум 60 дней, спокойная": (lc > h60) & (rk <= .5), "максимум 60 дней, прыгучая": (lc > h60) & (rk > .5), "минимум 60 дней, спокойная": (lc < l60) & (rk <= .5), "минимум 60 дней, прыгучая": (lc < l60) & (rk > .5),
         "интерес вырос на 30% без хода": (dO(24) >= math.log(1.3)) & (np.abs(s24r) < 1), "интерес упал на 25% без хода": (dO(24) <= math.log(.75)) & (np.abs(s24r) < 1), "толпа ловит нож": (dl >= .4) & (s24r <= -1), "толпа шортит рост": (dl <= -.4) & (s24r >= 1), "крупные разошлись с толпой": dw >= .3, "сделки укрупнились без хода": (tz >= 3) & (np.abs(z1) < 1.5) & (vh >= 1),
         "усталость: три красных дня, оборот падает": (d1 < 0) & (d2 < 0) & (d3 < 0) & (q24 < lag(q24, 24)) & (lag(q24, 24) < lag(q24, 48)), "семь красных дней подряд": red7, "рост в выходные": (rz24 >= 3) & wk}
    return {k: (v & ok) for k, v in A.items()}
def outcomes(P, Q, cf, h):
    lc, ok = Q["lc"], Q["ok"]; N = lc.shape[1]; lf = ffill(lc); lp = np.log((P["o"]+P["h"]+P["l"]+P["c"])/4); R = np.full(lc.shape, np.nan, np.float32); R[:, :N-h-1] = np.expm1(lf[:, h+1:]-lp[:, 1:N-h]); F = np.full(lc.shape, np.nan, np.float32); F[:, :N-h-1] = cf[:, h+2:N+1]-cf[:, 2:N-h+1]; R = R-F
    R[~(ok & np.isfinite(R))] = np.nan; n = np.isfinite(R).sum(0); M = np.where(n >= 20, np.nansum(R, 0)/np.maximum(n, 1), np.nan); return R, M
def dedupe(a, h):
    """монета не чаще раза в срок"""
    I, T = np.where(a); keep = np.zeros(len(I), bool); li, lt_ = -1, -10**9
    for j in range(len(I)):
        if I[j] != li or T[j]-lt_ >= h: keep[j] = True; li, lt_ = I[j], T[j]
    return I[keep], T[keep]
