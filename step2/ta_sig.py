"""Знаменитые сигналы и их провалы как события. Аргументы: эпоха, свеча, перемешать. PREREG_PUPIL.md"""
src = open("step2/ta_scan.py").read().split("pd = L2.pd; i0")[0]; exec(src); pd = L2.pd; ta = L2.talib
def sig(o, h, l, c, v):
    S = {}; x = lambda a, b: (a > b) & (np.roll(a, 1) <= np.roll(b, 1)); up = lambda n, m: S.__setitem__(n, S.get(n, 0)+m.astype(int)); dn = lambda n, m: S.__setitem__(n, S.get(n, 0)-m.astype(int)); k = lambda y: np.full(len(c), float(y)); ho = lambda a, n: pd.Series(a).rolling(n).max().shift(1).to_numpy(); lo = lambda a, n: pd.Series(a).rolling(n).min().shift(1).to_numpy(); s = lambda a, n: ta.SMA(a, n); F = {}
    for n in (7, 14, 21): r = ta.RSI(c, n); up(f"RSI {n}: вышел из 30 вверх / из 70 вниз", x(r, k(30))); dn(f"RSI {n}: вышел из 30 вверх / из 70 вниз", x(k(70), r)); up(f"RSI {n}: зашёл выше 70 / ниже 30, по ходу", x(r, k(70))); dn(f"RSI {n}: зашёл выше 70 / ниже 30, по ходу", x(k(30), r)); up(f"RSI {n}: пересёк 50", x(r, k(50))); dn(f"RSI {n}: пересёк 50", x(k(50), r))
    for a, b, g in ((12, 26, 9), (8, 21, 5), (5, 35, 5)): m, q, _ = ta.MACD(c, a, b, g); up(f"MACD {a}/{b}/{g}: пересёк сигнал", x(m, q)); dn(f"MACD {a}/{b}/{g}: пересёк сигнал", x(q, m)); up(f"MACD {a}/{b}/{g}: пересёк ноль", x(m, k(0))); dn(f"MACD {a}/{b}/{g}: пересёк ноль", x(k(0), m))
    for a, b in ((50, 200), (20, 50), (10, 30)): up(f"Средние {a}/{b}: золотой и мёртвый крест", x(s(c, a), s(c, b))); dn(f"Средние {a}/{b}: золотой и мёртвый крест", x(s(c, b), s(c, a)))
    for n in (20, 50, 200): up(f"Цена пересекла среднюю {n}", x(c, s(c, n))); dn(f"Цена пересекла среднюю {n}", x(s(c, n), c))
    for d in (2., 2.5): u, m, w = ta.BBANDS(c, 20, d, d); up(f"Боллинджер {d:g}: выход за полосу, по ходу", x(c, u)); dn(f"Боллинджер {d:g}: выход за полосу, по ходу", x(w, c)); up(f"Боллинджер {d:g}: возврат внутрь", x(c, w)); dn(f"Боллинджер {d:g}: возврат внутрь", x(u, c)); bw = (u-w)/m; sq = bw <= lo(bw, 120)*1.1; sq = pd.Series(sq).rolling(10).max().fillna(0).to_numpy() > 0; up(f"Боллинджер {d:g}: сжатие и прорыв", x(c, u) & sq); dn(f"Боллинджер {d:g}: сжатие и прорыв", x(w, c) & sq)
    for n in (20, 55): up(f"Черепахи: новый максимум {n}", x(c, ho(h, n))); dn(f"Черепахи: новый максимум {n}", x(lo(l, n), c))
    K, d = ta.STOCH(h, l, c, 14, 3, 0, 3, 0); up("Стохастик: пересечение в зонах 20 и 80", x(K, d) & (K < 25)); dn("Стохастик: пересечение в зонах 20 и 80", x(d, K) & (K > 75)); A, p, m = ta.ADX(h, l, c, 14), ta.PLUS_DI(h, l, c, 14), ta.MINUS_DI(h, l, c, 14); up("ADX > 25 и пересечение DI", x(p, m) & (A > 25)); dn("ADX > 25 и пересечение DI", x(m, p) & (A > 25)); up("ADX пробил 25, по ходу", x(A, k(25)) & (p > m)); dn("ADX пробил 25, по ходу", x(A, k(25)) & (p < m))
    for n in (14, 20): q = ta.CCI(h, l, c, n); up(f"CCI {n}: выше 100 / ниже −100, по ходу", x(q, k(100))); dn(f"CCI {n}: выше 100 / ниже −100, по ходу", x(k(-100), q))
    sr = ta.SAR(h, l); up("Параболик: переворот", x(c, sr)); dn("Параболик: переворот", x(sr, c)); q = ta.MFI(h, l, c, v, 14); up("MFI: вышел из 20 / из 80", x(q, k(20))); dn("MFI: вышел из 20 / из 80", x(k(80), q)); b, a = ta.AROON(h, l, 25); up("Арун: пересечение", x(a, b)); dn("Арун: пересечение", x(b, a)); w = ta.WILLR(h, l, c, 14); up("Вильямс: вышел из зон", x(w, k(-80))); dn("Вильямс: вышел из зон", x(k(-20), w))
    t9, k26 = (pd.Series(h).rolling(9).max()+pd.Series(l).rolling(9).min()).to_numpy()/2, (pd.Series(h).rolling(26).max()+pd.Series(l).rolling(26).min()).to_numpy()/2; sb = (pd.Series(h).rolling(52).max()+pd.Series(l).rolling(52).min()).shift(26).to_numpy()/2; sa = pd.Series((t9+k26)/2).shift(26).to_numpy(); up("Ишимоку: цена вышла из облака", x(c, np.fmax(sa, sb))); dn("Ишимоку: цена вышла из облака", x(np.fmin(sa, sb), c)); up("Ишимоку: тенкан и киджун", x(t9, k26)); dn("Ишимоку: тенкан и киджун", x(k26, t9))
    at_ = ta.ATR(h, l, c, 10); mid = (h+l)/2; dr = np.ones(len(c)); fu, fl = mid+3*at_, mid-3*at_
    for i in range(1, len(c)):
        if np.isfinite(fu[i-1]):
            fu[i] = min(fu[i], fu[i-1]) if c[i-1] <= fu[i-1] else fu[i]; fl[i] = max(fl[i], fl[i-1]) if c[i-1] >= fl[i-1] else fl[i]; dr[i] = 1 if c[i] > fu[i-1] else -1 if c[i] < fl[i-1] else dr[i-1]
    up("Супертренд: переворот", (dr > 0) & (np.roll(dr, 1) < 0)); dn("Супертренд: переворот", (dr < 0) & (np.roll(dr, 1) > 0)); ob = ta.OBV(c, v); up("OBV пробил максимум раньше цены", x(ob, ho(ob, 50)) & (c < ho(h, 50))); dn("OBV пробил максимум раньше цены", x(lo(ob, 50), ob) & (c > lo(l, 50))); r = ta.RSI(c, 14); up("RSI: расхождение с ценой", (l <= lo(l, 30)) & (r > lo(r, 30)+5)); dn("RSI: расхождение с ценой", (h >= ho(h, 30)) & (r < ho(r, 30)-5))
    b = np.sign(c-np.roll(c, 4)); n = np.zeros(len(c))
    for i in range(5, len(c)): n[i] = n[i-1]+b[i] if b[i]*n[i-1] > 0 else b[i]
    up("Демарк: девять подряд, разворот", n == -9); dn("Демарк: девять подряд, разворот", n == 9); ql = v*c; vm = s(ql, 50); up("Оборот ×5 и свеча, по ходу", (ql > 5*vm) & (c > o)); dn("Оборот ×5 и свеча, по ходу", (ql > 5*vm) & (c < o)); tr = np.maximum(h-l, 1e-12); up("Длинный хвост, против хвоста", (np.minimum(o, c)-l > .66*tr) & (tr > 1.5*at_)); dn("Длинный хвост, против хвоста", (h-np.maximum(o, c) > .66*tr) & (tr > 1.5*at_)); hh = pd.Series(h).rolling(7).apply(lambda _: 0) if 0 else None; rg_ = h-l; up("NR7: самая узкая из семи и выход", (np.roll(rg_, 1) <= pd.Series(rg_).rolling(7).min().shift(1).to_numpy()) & (c > np.roll(h, 1))); dn("NR7: самая узкая из семи и выход", (np.roll(rg_, 1) <= pd.Series(rg_).rolling(7).min().shift(1).to_numpy()) & (c < np.roll(l, 1)))
    for n_, m in S.items(): m = np.where(np.arange(len(c)) < 210, 0, m); F[n_] = m
    return F, at_/c
def work(i):
    g = np.where(np.isfinite(C_[i]))[0]
    if len(g) < 300: return []
    a, b = g[0], g[-1]+1; d = pd.DataFrame(dict(o=O_[i, a:b], h=H_[i, a:b], l=L_[i, a:b], c=C_[i, a:b])).ffill(); x = [d[k].fillna(d["c"]).to_numpy() for k in "ohlc"]; c = x[3]
    with np.errstate(all="ignore"): F, rng = sig(*x, V_[i, a:b]/c)
    R = []
    for n, m in F.items():
        la = -99
        for j in np.where(m != 0)[0]:
            if j-la < 6: continue
            la = j; R.append((n, i, end[a+j], int(np.sign(m[j])), 0)); q = 12 if TF < 24 else 3
            for w in range(j+1, min(j+q+1, len(c))):                                         # провал: за 12 свечей цена ушла против сигнала на размах
                if m[j]*(c[w]/c[j]-1) <= -1.5*rng[j]: R.append((n, i, end[a+w], -int(np.sign(m[j])), 1)); break
    return R
t0 = time.time()
with Pool(4) as pool: EV = [x for r in pool.imap_unordered(work, range(M), 4) for x in r]
lc = np.log(H[:, 3]); HZ = (4, 24, 72) if TF < 24 else (24, 72, 168); mkt = {}; yr = yrs(z, N); W = {}; B = collections.defaultdict(list)
def mk(t, j, h):
    k = (t, j, h)
    if k not in mkt: w = wof(at(D, t)); g = ok[:, t] & (w == j); mkt[k] = np.nanmean(np.expm1(lc[g, t+1+h]-lc[g, t+1])) if g.sum() >= 5 else np.nan
    return mkt[k]
for n, i, t, s, fl in EV:
    if t < 730 or t+2+max(HZ) >= N or not ok[i, t]: continue
    j = int(wof(at(D, t)[i:i+1])[0])
    if j < 0: continue
    for h in HZ:
        y = s*(np.expm1(lc[i, t+1+h]-lc[i, t+1])-(cf[i, t+2+h]-cf[i, t+2]))
        if np.isfinite(y): m = mk(t, j, h); B[n, fl, j, h, yr[t]].append((t//168, y-.004, y-s*m if np.isfinite(m) else np.nan))
OUT = []
for (n, fl, j, h, y), v in B.items():
    if len(v) < 30: continue
    a = wkt([(x[0], x[1]) for x in v]); b = wkt([(x[0], x[2]) for x in v]); OUT.append((n, fl, j, h, int(y), len(v), *map(float, a[:2]), *map(float, b[:2])))
os.makedirs("give", exist_ok=True); json.dump(OUT, open(f"give/sig_{ERA}_{TF}_{SH}.json", "w"), ensure_ascii=False); print("событий", len(EV), "за %.0f с" % (time.time()-t0), "конец")
