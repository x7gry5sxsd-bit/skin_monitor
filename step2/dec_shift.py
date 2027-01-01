"""Сдвиг закрытия дня у второй машины, все три набора часов. PREREG_DECIDE.md"""

from dec_exlib import *
OPEN = os.path.exists("step2/DECIDE_OPEN"); fetch(RUND, "dec_day", "data"); D = panel(); btc = D.nm.index("BTC"); H50, L50 = hl50(D); CS = D.c
def rk(a, m):
    o = np.full_like(a, np.nan)
    for t in range(D.N):
        k = np.where(m[:, t] & np.isfinite(a[:, t]))[0]
        if len(k) >= 5: o[k, t] = np.argsort(np.argsort(a[k, t]))/(len(k)-1)
    return o
@njit(cache=False)
def mach(o, h, l, c, f, on, sc, s, lo, hi, k0, risk, mp, cap, cost, per):
    """закрытие дня t: смотрю; открытие t+1: действую. Не больше mp сделок, per новых в день; размер = risk/(k·s), не больше cap счёта"""
    M, N = c.shape; eq = 1.; E = np.ones(N); pos = np.zeros(M); ent = np.zeros(M); st = np.zeros(M); px = np.zeros(M); dd0 = np.zeros(M, np.int64); R = []; ex = np.zeros(M); gap = np.zeros(M, np.int64); fu = np.zeros(M)
    for t in range(lo, hi):
        g = 0.
        for i in range(M):                                                                    # выходы по открытию (причина умерла вчера) и стопы внутри дня
            if pos[i] == 0: continue
            if not np.isfinite(c[i, t]):
                gap[i] += 1
                if gap[i] > 5: g -= pos[i]*cost; R.append((i, dd0[i], t, px[i]/ent[i]-1-fu[i]-2*cost, s[i, dd0[i]])); pos[i] = 0
                continue
            gap[i] = 0; x = 0.
            if ex[i] == 1: x = o[i, t]
            elif k0 > 0 and l[i, t] <= st[i]: x = min(st[i], o[i, t])*.995
            if x > 0: g += pos[i]*(x-px[i])/ent[i]-pos[i]*cost; R.append((i, dd0[i], t, x/ent[i]-1-fu[i]-2*cost, s[i, dd0[i]])); pos[i] = 0; ex[i] = 0
            else: g += pos[i]*(c[i, t]-px[i])/ent[i]-pos[i]*f[i, t]; fu[i] += f[i, t]; px[i] = c[i, t]
        if t > lo:                                                                            # новые: по вчерашнему закрытию
            n = 0
            for i in range(M): n += pos[i] > 0
            for _ in range(per):
                if n >= mp: break
                b = -1; bv = -1e9
                for i in range(M):
                    if pos[i] == 0 and np.isfinite(sc[i, t-1]) and sc[i, t-1] > bv and np.isfinite(o[i, t]) and np.isfinite(c[i, t]): b = i; bv = sc[i, t-1]
                if b < 0: break
                sc[b, t-1] = np.nan; q = min(cap, risk/((k0 if k0 > 0 else 2.)*s[b, t-1]))*eq; pos[b] = q; ent[b] = o[b, t]; st[b] = o[b, t]*(1-k0*s[b, t-1]); dd0[b] = t-1; fu[b] = f[b, t]; n += 1; ex[b] = 0
                if k0 > 0 and l[b, t] <= st[b]: x = st[b]*.995; g += q*(x/ent[b]-1)-2*q*cost; R.append((b, t-1, t, x/ent[b]-1-2*cost, s[b, t-1])); pos[b] = 0
                else: px[b] = c[b, t]; g += q*(c[b, t]/ent[b]-1)-q*cost-q*f[b, t]
        for i in range(M):
            if pos[i] > 0 and np.isfinite(c[i, t]) and not on[i, t]: ex[i] = 1
        eq += g; eq = max(eq, 1e-6); E[t] = eq
    for i in range(M):
        if pos[i] > 0: R.append((i, dd0[i], hi, px[i]/ent[i]-1-fu[i]-cost, s[i, dd0[i]]))
    return E[lo:hi], R
def res(E, R, k0):
    R = np.array(R) if len(R) else np.zeros((1, 5)); g = np.diff(np.log(np.concatenate([[1], E]))); p = np.maximum.accumulate(np.concatenate([[1], E]))[1:]; r = R[:, 3]/((k0 or 2)*R[:, 4]); return dict(x=E[-1], sh=g.mean()/max(g.std(), 1e-9)*math.sqrt(365), dd=(E/p-1).min(), n=len(r), R=r.mean(), t=ct(r, month(R[:, 1])) if len(r) > 20 else 0, w=(r > 0).mean(), W=r[r > 0].mean() if (r > 0).any() else 0, L=r[r <= 0].mean() if (r <= 0).any() else 0)
F_ = lambda z: "×%.2f, Шарп %.2f, просадка %.0f%% | сделок %d, %+.2f R (t %.1f), в плюсе %.0f%%, выигрыш %.1f, ошибка %.1f" % (z["x"], z["sh"], 100*z["dd"], z["n"], z["R"], z["t"], 100*z["w"], z["W"], z["L"])
br = np.array([np.mean(D.c[D.ok[:, t], t] > D.sma[D.ok[:, t], t]) if D.ok[:, t].sum() > 5 else 0 for t in range(D.N)]); bt = np.nan_to_num(D.c[btc]) > np.nan_to_num(D.sma[btc], nan=1e18); al = D.live & (D.c > D.sma) & (D.r30 > 0); BU = D.ok & (D.c > H50) & al
RS, RV, RF, RB = rk(D.r30, D.ok), rk(D.s, D.ok), rk(rollm(D.f, 7), D.ok), rk(rollm(D.tb/D.q, 7), D.ok); SEL = {"случайная": None, "самая сильная": RS, "самая спокойная": -RV, "дешёвый фандинг": -RF, "сумма рангов": RS-RV-RF, "сумма рангов и покупки": RS-RV-RF+RB}; WEA = {"любая": np.ones(D.N, bool), "биткоин в росте": bt, "ширина > 50%": br > .5, "оба": bt & (br > .5)}
def sim(sel, wea, k0, lo, hi, risk=.01, mp=5, seed=0, late=0, sig=BU, on=al):
    b = SEL[sel] if sel != "случайная" else np.random.default_rng(seed).random(D.c.shape); sc = np.where(sig & WEA[wea][None], np.nan_to_num(b, nan=-9), np.nan); sc = lagd(sc, late) if late else sc.copy(); return mach(D.o, D.h, D.l, D.c, np.nan_to_num(D.f), on, sc, D.s, lo, hi, k0, risk, mp, .5, .002, 1)

fetch(RUNF, "dec_feat", "data"); DD = D; Z = eras()
for e in ERAS:
    z = Z[e]; H_ = z["H"].astype(float); print("\n"+e)
    for off in (0, 3, 6, 9, 12, 15, 18, 21):
        n = (H_.shape[2]-off)//24; X = np.zeros((len(H_), 8, n)); a = H_[:, :, off:off+24*n].reshape(len(H_), 4, n, 24); X[:, 0] = a[:, 0, :, 0]; X[:, 1] = np.nanmax(a[:, 1], 2); X[:, 2] = np.nanmin(a[:, 2], 2); X[:, 3] = a[:, 3, :, -1]; q = np.nan_to_num(z["q"][:, off:off+24*n].reshape(len(H_), n, 24)); X[:, 4] = q.sum(2); X[:, 6] = (np.nan_to_num(z["tb"][:, off:off+24*n].astype(float).reshape(len(H_), n, 24))*q).sum(2); cf = z["cf"][:, off:off+24*n+1]; X[:, 7] = cf[:, 24::24][:, :n]-cf[:, :-1:24][:, :n]
        D = prep([str(x) for x in z["names"]], X); D.ok[np.array([i for i, x in enumerate(D.nm) if x in STB or x not in DD.nm], int)] = False; h5, _ = hl50(D); b = D.nm.index("BTC"); al2 = D.live & (D.c > D.sma) & (D.r30 > 0); w = np.nan_to_num(D.c[b]) > np.nan_to_num(D.sma[b], nan=1e18); bu = D.ok & (D.c > h5) & al2 & w[None]; sc = rk(D.r30, D.ok)-rk(D.s, D.ok)-rk(rollm(D.f, 7), D.ok)+rk(rollm(D.tb/D.q, 7), D.ok)
        E, R = mach(D.o, D.h, D.l, D.c, np.nan_to_num(D.f), al2, np.where(bu, np.nan_to_num(sc, nan=-9), np.nan), D.s, 61, n-1, 3, .01, 5, .5, .002, 1); print("   закрытие в %02d UTC:" % off, F_(res(E, R, 3)))
