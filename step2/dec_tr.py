"""Тренд на всём рынке вместе с умершими монетами. Закрытое время — только при DECIDE_OPEN. PREREG_DECIDE.md"""
from dec_lib import *
fetch(sys.argv[1] if len(sys.argv) > 1 else open("step2/DAYRUN").read().strip(), "dec_day", "data"); OPEN = os.path.exists("step2/DECIDE_OPEN"); D = panel(); PP = {k: v for k, v in PER.items() if OPEN or "закрытое" not in k}
print("монет", D.M, "склеек номинала", D.cut, "; в игре:", {y: int(D.ok[:, DI(y, 7, 1)].sum()) for y in range(2020, 2027)})
MA = ["BTC", "ETH", "SOL", "XRP", "DOGE", "BNB", "ADA", "LINK"]; ix = [D.nm.index(x) for x in MA]; m8 = np.zeros((D.M, 1), bool); m8[ix] = True; cond = (D.c > D.sma) & (D.r30 > 0) & D.live
def b8(on, lo, hi, cost=.001): W = np.zeros((D.M, D.N)); W[:, 1:] = (on & m8)[:, :-1]/8; x = np.nan_to_num(np.expm1(D.r)); return ((W*(x-np.nan_to_num(D.f))).sum(0)-cost*np.abs(np.diff(W, axis=1, prepend=0)).sum(0))[lo:hi]
if not OPEN: print("сверка: прежний Т50 на 8 монетах, 01.2020–11.2026:", perf(b8(cond, DI(2020, 1, 1), DI(2026, 12, 1))), "; держать:", perf(b8(D.live, DI(2020, 1, 1), DI(2026, 12, 1))))
big = np.zeros_like(D.ok)
for t in range(D.N):
    k = np.where(D.ok[:, t])[0]
    if len(k): big[k[np.argsort(-D.q30[k, t])[:8]], t] = True
H, L = hl50(D); bu, bd = D.ok & (D.c > H), D.ok & (D.c < L); btc = D.nm.index("BTC"); br = np.array([np.mean(D.c[D.ok[:, t], t] > D.sma[D.ok[:, t], t]) if D.ok[:, t].sum() > 5 else .5 for t in range(D.N)]); bt = (D.c[btc] > D.sma[btc])
def rk(a):
    o = np.full_like(a, np.nan)
    for t in range(D.N):
        k = np.where(D.ok[:, t] & np.isfinite(a[:, t]))[0]
        if len(k) >= 9: o[k, t] = np.argsort(np.argsort(a[k, t]))/(len(k)-1)
    return o
STR, VOL, FUN, VQ, TBS = rk(D.r30), rk(D.s), rk(rollm(D.f, 7)), rk(rollm(D.q, 7)/D.q30), rk(rollm(D.tb/D.q, 7))
for p, (lo, hi) in PP.items():
    print(f"\n=== {p} ==="); al = D.ok; print(" ПОРТФЕЛЬ, равные доли, без плеча"); print("   держать биткоин:", perf(np.nan_to_num(np.expm1(D.r[btc]))[lo:hi])); print("   держать весь рынок:", perf(book(D, al, 1, lo, hi))); print("   шорт всего рынка:", perf(book(D, al, -1, lo, hi)))
    g1, g2 = book(D, D.up, 1, lo, hi), book(D, D.dn, -1, lo, hi); print("   Т50 вверх:", perf(g1)); print("   Т50 вниз:", perf(g2)); print("   Т50 вверх и вниз:", perf(g1+g2)); print("   Т50 вверх, 8 самых торгуемых в тот день:", perf(book(D, D.up & big, 1, lo, hi, cap=8)), "; держать их:", perf(book(D, big, 1, lo, hi, cap=8)))
    print(" СДЕЛКИ"); Z = {}
    for d, c_, b_ in ((1, D.up, bu), (-1, D.dn, bd)):
        w = "вверх" if d > 0 else "вниз"; Z[w, "т"] = run(D, c_, c_, d, 0, 0, use=1, lo=lo, hi=hi); Z[w, "то"] = run(D, c_, c_, d, 2, 0, use=1, lo=lo, hi=hi); Z[w, "п"] = run(D, b_, b_, d, 2, 3, lo=lo, hi=hi); Z[w, "п0"] = run(D, b_, c_, d, 0, 0, use=1, lo=lo, hi=hi)
        print(show(f"Т50 {w}, без отмены", Z[w, "т"])); print(show(f"Т50 {w}, отмена 2 размаха", Z[w, "то"])); print(show(f"Пробой {w}, отмена 2, подтяжка 3", Z[w, "п"])); print(show(f"Пробой {w}, пока жив Т50", Z[w, "п0"])); print(show(f"Пробой {w}, вход на день позже", run(D, b_, b_, d, 2, 3, lo=lo, hi=hi, late=1)))
    print(" РОЛИ: средний R у пробоя и у Т50 с отменой")
    for w, d in (("вверх", 1), ("вниз", -1)):
        for key, lab in (("п", "пробой"), ("то", "Т50")):
            T = Z[w, key]
            if len(T) < 60: continue
            i, t = T[:, 0].astype(int), T[:, 1].astype(int); r = T[:, 3]; g = month(t); o = []
            for nm_, v in (("сила среди всех", STR[i, t]), ("опасность", VOL[i, t]), ("фандинг", FUN[i, t]), ("оборот растёт", VQ[i, t]), ("покупают", TBS[i, t]), ("погода рынка", br[t]), ("биткоин в росте", bt[t].astype(float)), ("крупность", rk(D.q30)[i, t])):
                if nm_ == "биткоин в росте": a, b = r[v > .5], r[v < .5]; o.append("%s: да %+.2f (%d), нет %+.2f (%d), t %.1f" % (nm_, a.mean() if len(a) else 0, len(a), b.mean() if len(b) else 0, len(b), slope_t(r, v, g)[1])); continue
                k = np.isfinite(v); e = (1/3, 2/3) if nm_ != "погода рынка" else tuple(np.quantile(v[k], (1/3, 2/3))); q = [r[k & (v <= e[0])], r[k & (v > e[0]) & (v < e[1])], r[k & (v >= e[1])]]; o.append("%s: %s, t %.1f" % (nm_, " / ".join("%+.2f" % x.mean() if len(x) else "—" for x in q), slope_t(r[k], v[k], g[k])[1]))
            print(f"   {lab} {w} (низ / середина / верх трети): "+"; ".join(o))
    # честная лотерея: дни перемешаны, у всех монет одинаково
    rng = np.random.default_rng(7); B = collections.defaultdict(list); rel = [x/lagd(D.c, 1) for x in (D.o, D.h, D.l, D.c)]
    for _ in range(40):
        key = rng.random(D.N); X = np.full((D.M, 8, D.N), np.nan); X[:, 7] = 0
        for i in range(D.M):
            v = np.where(D.live[i])[0]
            if len(v) < 62: continue
            w_ = v[1:]; z = [(w_ >= a) & (w_ < b) for a, b in ((0, lo), (lo, hi), (hi, D.N))]; p_ = np.concatenate([x_[np.argsort(key[x_])] for x_ in (w_[q] for q in z)]); c_ = np.concatenate([[D.c[i, v[0]]], D.c[i, v[0]]*np.cumprod(np.nan_to_num(rel[3][i, p_], nan=1))]); X[i, 3, v] = c_; pc = np.concatenate([[c_[0]], c_[:-1]])
            for q in range(3): X[i, q, v[1:]] = pc[1:]*np.nan_to_num(rel[q][i, p_], nan=1)
            X[i, :3, v[0]] = c_[0]; X[i, 4, v] = D.q[i, v]; X[i, 7, v] = D.f[i, v]
        Y = prep(D.nm, X); Y.ok = D.ok; h_, l_ = hl50(Y); u_, d_ = Y.ok & (Y.c > Y.sma) & (Y.r30 > 0), Y.ok & (Y.c < Y.sma) & (Y.r30 < 0)
        for w, d, a, b in (("вверх", 1, u_, Y.ok & (Y.c > h_)), ("вниз", -1, d_, Y.ok & (Y.c < l_))): B["п", w].append(run(Y, b, b, d, 2, 3, lo=lo, hi=hi)[:, 3].mean()); B["то", w].append(run(Y, a, a, d, 2, 0, use=1, lo=lo, hi=hi)[:, 3].mean()); B["портфель", w].append(np.sum(np.log1p(np.maximum(book(Y, a, d, lo, hi), -.9))))
    for (k, w), v in B.items(): me = Z[w, k][:, 3].mean() if k != "портфель" else np.sum(np.log1p(np.maximum(g1 if w == "вверх" else g2, -.9))); print("   лотерея, %s %s: в среднем %+.2f, 5–95%%: %+.2f…%+.2f; настоящее %+.2f, выше %.0f%% лотерей" % ({"п": "пробой", "то": "Т50 с отменой", "портфель": "портфель Т50 (лог роста)"}[k], w, np.mean(v), np.quantile(v, .05), np.quantile(v, .95), me, 100*np.mean(me > np.array(v))))
    sys.stdout.flush()
