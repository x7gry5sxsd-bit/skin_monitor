"""Машина: один счёт, одно решение в день. Сетка мала, выбирается на 2020–2024. PREREG_DECIDE.md, часть 3"""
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
P1, P2, P3 = PER.values(); print("кандидатов в день (пробой при живом Т50), в среднем по годам:", {y: round(float(BU[:, DI(y, 1, 1):DI(y+1, 1, 1)].sum(0).mean()), 1) for y in range(2020, 2027 if OPEN else 2025)}); A = []
if not OPEN:
    for sel in SEL:
        for wea in WEA:
            for k0 in (0, 2, 3):
                q = []
                for lo, hi in (P1, P2):
                    if sel == "случайная": z = [res(*sim(sel, wea, k0, lo, hi, seed=s), k0) for s in range(25)]; q.append({k: float(np.median([x[k] for x in z])) for k in z[0]})
                    else: q.append(res(*sim(sel, wea, k0, lo, hi), k0))
                A.append((min(q[0]["sh"], q[1]["sh"]), sel, wea, k0)); print(f"{sel}, погода {wea}, отмена {k0}:\n    2020–22 {F_(q[0])}\n    2023–24 {F_(q[1])}")
    A.sort(reverse=True); print("\nЛУЧШИЕ по худшему из двух периодов:", [(round(a, 2),)+b for a, *b in [(x[0], x[1:]) for x in A[:10]]]); m = collections.defaultdict(list)
    for a, s, w, k in A: m["выбор", s].append(a); m["погода", w].append(a); m["отмена", k].append(a)
    print("средний худший Шарп по каждой ручке:", {str(k): round(float(np.mean(v)), 2) for k, v in m.items()})
# --- мысли аналитика правилами, по часам, раз в день в 00 UTC ---
fetch(RUNF, "dec_feat", "data"); Z = eras(); TH = {}
def th(z, h):
    c = z["H"][:, 3].astype(float); a = c[:, h]; r = lambda w: a/c[:, h-w]-1; mx, mn = np.nanmax(z["H"][:, 1, h-719:h+1], 1), np.nanmin(z["H"][:, 2, h-719:h+1], 1); oi = z["oi"].astype(float); L = z["lsr"].astype(float); ok = z["ok"][:, h] & np.isfinite(a) & np.isfinite(c[:, h-720]); r1, r7, r30 = r(24), r(168), r(720); q = np.full(len(a), np.nan); k = np.where(ok)[0]
    if len(k) < 15: return None, None
    q[k] = np.argsort(np.argsort(r30[k]))/(len(k)-1); o1 = oi[:, h]/oi[:, h-24]-1; l3 = L[:, h]/L[:, h-72]-1; f7 = z["cf"][:, h+1]-z["cf"][:, h-167]; W0, W1 = z["W0"][:, h], z["W1"][:, h]; s = z["s7"][:, h]; nh, nl = a/mx-1, a/mn-1
    return ok, {"тихий лидер вверх": (1, (q >= .8) & (nh >= -.08) & (s <= .08) & (W0 <= .1) & (W1 >= .15) & (r30 > 0)), "новые деньги у максимума вверх": (1, (r1 >= .1) & (o1 >= .2) & (nh >= -.08) & (l3 <= -.25)), "взлёт кончился вниз": (-1, ((r7 >= .5) | (r30 >= 1.5)) & (nh <= -.15) & (o1 < 0) & (f7 > 0) & (W0 >= .3)), "запертые лонги вниз": (-1, (nl <= .08) & (W0 >= .5) & (L[:, h] >= 2) & (f7 > 0) & (o1 >= 0)), "обвал, а толпа докупает, вниз": (-1, (r1 <= -.25) & (o1 > 0) & (W0 >= .6)), "взлёт без покупателей вниз": (-1, (r1 >= .25) & (o1 < 0))}
EX = {1: [(2.5, 3, 504), (0, 0, 504)], -1: [(1.5, 0, 168), (0, 0, 168)]}; r_ = np.random.default_rng(3)
for e in (ERAS if OPEN else ERAS[:2]):
    z = Z[e]; n = z["H"].shape[2]; T = collections.defaultdict(list); B = collections.defaultdict(list); free = collections.defaultdict(int); HH = z["H"].astype(float); cf = z["cf"].astype(float)
    for h in range(721-1, n-26, 24):
        ok, q = th(z, h)
        if q is None: continue
        ki = np.where(ok)[0]
        for nm, (d, m) in q.items():
            for x in EX[d]:
                for i in np.where(ok & m)[0]:
                    if h < free[nm, x, i] or not np.isfinite(HH[i, 0, h+1]): continue
                    s = float(z["s7"][i, h]); v, k = walk(HH[i, 0], HH[i, 1], HH[i, 2], HH[i, 3], cf[i], h, d, s, *x); T[nm, x].append((v-.004, (v-.004)/((x[0] or 2)*s), h//24//30, i)); free[nm, x, i] = h+k
                    for j in r_.choice(ki, 2):
                        if np.isfinite(HH[j, 0, h+1]): s2 = float(z["s7"][j, h]); v, k = walk(HH[j, 0], HH[j, 1], HH[j, 2], HH[j, 3], cf[j], h, d, s2, *x); B[nm, x].append((v-.004)/((x[0] or 2)*s2))
    print(f"\nМЫСЛИ АНАЛИТИКА ПРАВИЛАМИ, {e}")
    for k, v in T.items():
        v = np.array(v); r = v[:, 1]; print("  %s, отмена %s, подтяжка %s, %d ч: сделок %d, монет %d | %+.2f R (t %.1f), в плюсе %.0f%% | на сделку %+.2f%%, худшая %+.0f%% | случайная монета в те же дни %+.2f R" % (k[0], *k[1], len(r), len(set(v[:, 3])), r.mean(), ct(r, v[:, 2]) if len(r) > 20 else 0, 100*(r > 0).mean(), 100*v[:, 0].mean(), 100*v[:, 0].min(), np.mean(B[k])))
    # роли людей у пробоя
    nz = {str(x): i for i, x in enumerate(z["names"])}; Q = []
    lo = max(61, int((int(z["T0"])-T0)//86400)+31); hi = min(D.N-2, int((int(z["T0"])-T0)//86400)+n//24-1); X = run(D, BU, al, 1, 0, 0, use=1, lo=lo, hi=hi)
    for i, t, v, r, *_ in X:
        j = nz.get(D.nm[int(i)]); h = int((T0+(int(t)+1)*86400-int(z["T0"]))//3600)-1
        if j is None or h < 168 or h >= n: continue
        oi, L = z["oi"][j], z["lsr"][j]; Q.append((r, int(month([t])[0]), oi[h]/oi[h-168]-1, oi[h]/oi[h-24]-1, L[h]/L[h-72]-1, L[h], z["W7"][j, h], z["W0"][j, h], z["W1"][j, h], z["prem"][j, h]))
    Q = np.array(Q, float); print("  РОЛИ ЛЮДЕЙ у пробоя вверх (пока жив Т50), сделок", len(Q), "средний %+.2f R" % Q[:, 0].mean())
    for k, nm in enumerate(("приток людей за 7 дней", "приток за сутки", "толпа переходит в лонг за 3 дня", "толпа в лонге", "вошли за сутки", "боль лонгов", "боль шортов", "премия"), 2):
        v = Q[:, k]; g = np.isfinite(v); a, b = np.quantile(v[g], (1/3, 2/3)); print("    %s: %s, t %.1f" % (nm, " / ".join("%+.2f" % Q[g & w, 0].mean() for w in (v <= a, (v > a) & (v < b), v >= b) if (g & w).any()), slope_t(Q[g, 0], v[g], Q[g, 1])[1]))
if OPEN: exec(open("step2/dec_open.py").read())
