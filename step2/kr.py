from lib import *
T1 = int(time.time())//3600*3600 - 3600; T0 = T1 - 370*86400; N = (T1-T0)//3600 + 1; KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}
ct_ = {x["name"][:-5] for x in contracts()}; L = {}
for s in KR: L[s] = sorted({m["market"][4:] for m in get(f"{KR[s]}/market/all") or [] if m["market"].startswith("KRW-")} & ct_); print(s, len(L[s]))
def gm(c):
    a = np.full((4, N), np.nan)
    for t, v in gcandles(c + "_USDT", "1h", T0, T1).items():
        i = (t-T0)//3600
        if 0 <= i < N: a[:, i] = (v[1], v[2], v[3], v[4])
    return c, a
allc = sorted(ct_); G1 = dict(r for r in pmap(gm, allc, 8) if r); G1 = {c: a for c, a in G1.items() if np.isfinite(a[2]).sum() > 24*30}; print("Gate рядов", len(G1), day(T0), day(T1))
names = sorted(G1); ix = {c: i for i, c in enumerate(names)}; C = np.array([G1[c][2] for c in names]); H = np.array([G1[c][0] for c in names]); Q = np.nan_to_num(np.array([G1[c][3] for c in names]))
q24 = np.cumsum(Q, 1); q24 = np.concatenate([np.zeros((len(names), 24)), q24[:, 24:] - q24[:, :-24]], 1); liq = q24 >= 1e6
lr = np.diff(np.log(C), axis=1, prepend=np.nan); W = 168
z = np.nan_to_num(lr); s1, s2 = np.cumsum(z, 1), np.cumsum(z*z, 1); SG = np.full_like(C, np.nan); SG[:, W:] = np.sqrt(np.maximum((s2[:, W:]-s2[:, :-W])/W - ((s1[:, W:]-s1[:, :-W])/W)**2, 0)*24)      # суточный размах по прошлой неделе
MED = {}
for h in (24, 72, 168):
    f = np.full_like(C, np.nan); f[:, :-h] = C[:, h:]/C[:, :-h] - 1; MED[h] = (f, np.array([np.nanmedian(f[liq[:, i], i]) if liq[:, i].sum() > 20 else np.nan for i in range(N)]))
def km(a):
    s, c = a; o = np.full(N, np.nan); to = None
    while True:
        p = dict(market=f"KRW-{c}", count=200); time.sleep(.09)
        if to: p["to"] = to
        d = get(f"{KR[s]}/candles/minutes/60", **p)
        if not isinstance(d, list) or not d: break
        f = None
        for x in d:
            t = int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp()); f = t if f is None else min(f, t); i = (t-T0)//3600
            if 0 <= i < N: o[i] = float(x["trade_price"])
        if f <= T0 or len(d) < 200: break
        to = time.strftime("%Y-%m-%dT%H:%M:%SZ" if s == "upbit" else "%Y-%m-%d %H:%M:%S", time.gmtime(f))
    return a, o
todo = [(s, c) for s in KR for c in L[s] if c in ix] + [(s, "USDT") for s in KR]; K = dict(r for r in pmap(km, todo, 5) if r); print("Корея рядов", len(K), "полнота", {s: round(float(np.mean([np.isfinite(K[(s, c)]).mean() for c in L[s] if (s, c) in K])), 2) for s in KR})
EX = np.full_like(C, np.nan); PR = {}
for s in KR:
    u = K[(s, "USDT")]; cs = [c for c in L[s] if (s, c) in K and c in ix]; M = np.array([K[(s, c)]/(u*C[ix[c]]) - 1 for c in cs]); M[~liq[[ix[c] for c in cs]]] = np.nan; M[np.abs(M) > .5] = np.nan
    md = np.nanmedian(M, 0); n = np.isfinite(M).sum(0); M = np.where(n >= 20, M - md, np.nan)
    for c, r in zip(cs, M): PR[(s, c)] = r; EX[ix[c]] = np.fmax(EX[ix[c]], r)
kr_set = np.array([any((s, c) in PR for s in KR) for c in names])
def events(cond, cool):
    o = []
    for i in range(len(names)):
        last = -10**9
        for t in np.where(cond[i])[0]:
            if t >= W and t - last >= cool: o.append((i, t)); last = t
    return o
wk = lambda t: (T0 + t*3600)//604800
def rep(nm, E, hs=(24, 72, 168)):
    o = {}
    for h in hs:
        f, m = MED[h]; a = [(m[t]-f[i, t], t, i) for i, t in E if np.isfinite(f[i, t]) and np.isfinite(m[t])]
        if len(a) < 15: print("  %s %d ч: мало (%d)" % (nm, h, len(a))); continue
        r = np.array([x[0] for x in a]); tt = np.array([x[1] for x in a]); md = np.median(tt); w = [wk(x) for x in tt]
        print("  %s %3d ч: n %d (недель %d), шорт сверх рынка %+.2f%% (медиана %+.2f%%), t %.2f, в плюсе %.0f%%, половины %+.2f / %+.2f, худшие 5%% %.0f%%" % (nm, h, len(r), len(set(w)), 100*r.mean(), 100*np.median(r), ct(r, w), 100*(r > 0).mean(), 100*r[tt < md].mean(), 100*r[tt >= md].mean(), 100*np.quantile(r, .05))); o[h] = (r, tt, a)
    return o
print("\nК1: переплата ≥ 5% сверх медианы, монета раз в 7 дней"); E5 = events(EX >= .05, 168); R5 = rep("≥5%", E5)
print("по размеру переплаты (разведка):")
for lo, hi in ((.01,.02),(.02,.03),(.03,.05),(.05,.08),(.08,.5)): rep("%.0f–%.0f%%" % (100*lo, 100*hi), events((EX >= lo) & (EX < hi), 168), (24, 168))
print("зеркало: скидка в Корее ≤ −3% (в плюс — шорт)"); lo_ = np.full_like(C, np.nan)
for (s, c), r in PR.items(): lo_[ix[c]] = np.fmin(lo_[ix[c]], r)
rep("скидка", events(lo_ <= -.03, 168))
print("\nкто закрывает разрыв после переплаты ≥ 5% (за 24 / 168 ч):")
for h in (24, 168):
    a = []
    for i, t in E5:
        for s in KR:
            r = PR.get((s, names[i]))
            if r is not None and r[t] == EX[i, t] and t+h < N and np.isfinite(r[t+h]) and np.isfinite(C[i, t+h]) and np.isfinite(MED[h][1][t]): a.append((r[t], r[t+h], C[i, t+h]/C[i, t]-1-MED[h][1][t]))
    a = np.array(a); print("  %d ч: n %d, переплата была %.1f%%, стала %.1f%%; цена Gate сверх рынка за это время %+.1f%%" % (h, len(a), *(100*a.mean(0))))
print("  до события: цена Gate сверх рынка за 72 ч до переплаты ≥ 5%%: %+.1f%%" % (100*np.nanmean([C[i, t]/C[i, t-72]-1-MED[72][1][t-72] for i, t in E5])))
print("\nК2: рост ≥ 30% за сутки на Gate"); r24 = np.full_like(C, np.nan); r24[:, 24:] = C[:, 24:]/C[:, :-24]-1; up = (r24 >= .30) & liq; EU = events(up, 168)
pe = lambda i, t: np.nanmax(EX[i, max(0, t-6):t+1]) if np.isfinite(EX[i, max(0, t-6):t+1]).any() else np.nan
A1 = [e for e in EU if kr_set[e[0]] and pe(*e) >= .02]; A2 = [e for e in EU if kr_set[e[0]] and pe(*e) < .02]; A3 = [e for e in EU if not kr_set[e[0]]]
o1 = rep("Корея, переплата ≥2%", A1); o2 = rep("Корея, без переплаты", A2); o3 = rep("не торгуется в Корее", A3)
for h in (72, 168):
    if h in o1 and h in o2:
        x, tx, _ = o1[h]; y, ty, _ = o2[h]; Y = np.concatenate([x, y]); X = np.r_[np.ones(len(x)), np.zeros(len(y))]; print("  разница %d ч: %+.2f п.п., t %.2f" % (h, *(lambda q: (100*q[0], q[1]))(slope_t(Y, X, [wk(t) for t in np.r_[tx, ty]]))))
print("\nР2: причина × размах")
def size(nm, E, h):
    f, m = MED[h]; a = [(m[t]-f[i, t], SG[i, t]*math.sqrt(h/24), t) for i, t in E if np.isfinite(f[i, t]) and np.isfinite(m[t]) and SG[i, t] > 0]; r, s, t = map(np.array, zip(*a)); g = np.array([wk(x) for x in t])
    b, tt = slope_t(r, s, g); print("%s, %d ч: наклон %.2f, t %.2f; доход в долях размаха %.2f, t %.2f" % (nm, h, b, tt, (r/s).mean(), ct(r/s, g))); terc(nm, r, s, g)
    rng = np.random.default_rng(5); c = []                                    # случайная монета того же размаха в тот же час, без причины
    for i, x in E:
        k = np.where(liq[:, x] & np.isfinite(f[:, x]) & np.isfinite(SG[:, x]) & ~(np.nan_to_num(EX[:, x]) >= .02))[0]; k = k[k != i]
        if len(k) < 20 or not np.isfinite(SG[i, x]): continue
        j = k[np.argsort(abs(np.log(np.maximum(SG[k, x], 1e-6)/SG[i, x])))[:5]]
        for q in rng.choice(j, 2, replace=False): c.append((m[x]-f[q, x], SG[q, x]*math.sqrt(h/24), wk(x)))
    r, s, g = map(np.array, zip(*c)); terc("контроль: тот же размах, причины нет", r, s, g)
E2 = events(EX >= .02, 24); size("переплата ≥2%", E2, 24); size("переплата ≥5%", E5, 168)
KV = np.full_like(C, np.nan); k1 = {k: v for k, v in K.items() if k[1] != "USDT"}; pump = np.zeros_like(C, bool)
for (s, c), v in k1.items():
    r = np.full(N, np.nan); r[1:] = v[1:]/v[:-1]-1; g = np.full(N, np.nan); i = ix[c]; g[1:] = C[i, 1:]/C[i, :-1]-1; pump[i] |= np.nan_to_num(r) >= .05; pump[i] &= ~(np.nan_to_num(r) - np.nan_to_num(g) < .02) | (np.nan_to_num(r) < .05)
EP = events(pump & liq, 72); print("час в Корее ≥ +5% и на 2 п.п. больше Gate (без условия по обороту):", len(EP)); rep("памп", EP, (72,)); size("памп", EP, 72)
out("kr", "events", {"переплата5": [(names[i], int(T0+t*3600), float(EX[i, t])) for i, t in E5]})
