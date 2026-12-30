import traceback, re
from lib import *
src = open("step2/kr.py").read(); exec(src[src.index("T1 = "):src.index('print("\\nК1')])
LOw = np.array([G1[c][1] for c in names]); KV = {k: v for k, v in K.items() if k[1] != "USDT"}
z0 = np.where(np.isfinite(lr), lr, 0.0); c1, c2 = np.cumsum(z0, 1), np.cumsum(z0*z0, 1)
def sd(n):
    a = np.full_like(C, np.nan); a[:, n:] = np.sqrt(np.maximum((c2[:, n:]-c2[:, :-n])/n - ((c1[:, n:]-c1[:, :-n])/n)**2, 0)); return np.maximum(a, 1e-6)
S24, S168 = sd(24), sd(168)
pump = np.zeros_like(C, bool); KRET = np.full_like(C, np.nan)
for (s, c), v in KV.items():
    r = np.full(N, np.nan); r[1:] = v[1:]/v[:-1]-1; g = np.full(N, np.nan); i = ix[c]; g[1:] = C[i, 1:]/C[i, :-1]-1; pump[i] |= (np.nan_to_num(r) >= .05) & (np.nan_to_num(r)-np.nan_to_num(g) >= .02)
    q = np.full(N, np.nan); q[3:] = (v[3:]/v[:-3]) - C[i, 3:]/C[i, :-3]; KRET[i] = np.fmax(KRET[i], q)
E2 = events(EX >= .02, 72); E5 = events(EX >= .05, 72); EP = events(pump & liq, 72)
from numpy.lib.stride_tricks import sliding_window_view as swv
def s1():
    print("\n=== С1: старые и новые стрелки ==="); M = json.load(open("xfree_model.json"))
    def prob(x, tg):
        m = M[tg]; z = np.full(len(x), m["b"]); k = 0
        for j, e in enumerate(M["edges"]): z += np.array(m["coef"])[k + np.searchsorted(e, x[:, j], side="right")]; k += len(e)+1
        return 1/(1+np.exp(-z))
    act = np.zeros_like(C, bool); acP = act.copy()
    for i, t in E2: act[i, t:t+72] = True
    for i, t in EP: act[i, t:t+72] = True
    f, md = MED[24]; rows = []; lc = np.log(C); b = ix["BTC"]
    for t in range(744, N-24, 24):
        k = np.where(liq[:, t] & np.isfinite(C[:, t-720:t+1]).all(1) & np.isfinite(f[:, t]))[0]
        if len(k) < 30: continue
        g = lambda h: lc[k, t]-lc[k, t-h]; v24 = Q[k, t-23:t+1].sum(1); v7 = Q[k, t-167:t+1].sum(1)/7; hi7, lo7, hi30 = np.nanmax(H[k, t-167:t+1], 1), np.nanmin(LOw[k, t-167:t+1], 1), np.nanmax(H[k, t-719:t+1], 1); r24 = np.expm1(g(24)); mk = r24.mean()
        X = np.column_stack([g(1), g(4), g(24), g(72), g(168), S24[k, t], S168[k, t], np.nanmax(abs(lr[k, t-23:t+1]), 1), np.log(v24+1), np.log((v24+1)/(v7+1)), (C[k, t]-lo7)/(hi7-lo7+1e-12), C[k, t]/hi30-1, np.full(len(k), lc[b, t]-lc[b, t-24]), np.full(len(k), mk), g(24)-mk, (H[k, t]-LOw[k, t])/C[k, t]])
        df = prob(X, "up10")-prob(X, "dn10"); mod = np.where(abs(df) >= .1, .25*np.sign(df)*np.minimum(1, abs(df)/.3), 0); mom = np.where((abs(r24) >= .05) & (abs(r24) < .15), .25*np.sign(r24)*np.minimum(1, abs(r24)/.2), 0)
        lo_, hi_ = np.where(C[k, t]/lo7-1 <= .03, .1, 0), np.where(1-C[k, t]/hi7 <= .03, -.1, 0); base = mod+mom+lo_+hi_; kr_ = -1.*act[k, t]
        for q in range(len(k)): rows.append((t, k[q], md[t]-f[k[q], t], np.sign(df[q])*(abs(df[q]) >= .1), base[q], base[q]+kr_[q], act[k[q], t], S168[k[q], t]))
    A = np.array(rows, float); w = (T0+A[:, 0]*3600)//604800; dn = A[:, 2]; print("монето-дней", len(A), "дней", len(set(A[:, 0])))
    def show(nm, d, m=None):
        m = (d != 0) if m is None else m & (d != 0)
        if m.sum() < 15: print("  %s: мало (%d)" % (nm, m.sum())); return
        x = -d[m]*dn[m]; print("  %-44s стрелок %5d (вверх %2.0f%%), верных %.1f%%, ход в сторону стрелки %+.2f%% (t %.2f), после 0,4%% %+.2f%%, в месяц %.0f" % (nm, m.sum(), 100*(d[m] > 0).mean(), 100*(x > 0).mean(), 100*x.mean(), ct(x, w[m]), 100*x.mean()-.4, m.sum()/(len(set(A[:, 0]))/30)))
    new = -A[:, 6]; old = np.sign(A[:, 4]); 
    show("старая: голос «модель» (размах)", A[:, 3]); show("старая: сумма голосов без Кореи, любая сила", old); show("старая: сумма, |S| ≥ 0,2", old*(abs(A[:, 4]) >= .2)); show("старая: сумма с Кореей, |S| ≥ 0,5", np.sign(A[:, 5])*(abs(A[:, 5]) >= .5)); show("НОВАЯ: только причина", new)
    show("там, где есть причина: старая «модель»", A[:, 3], new != 0); show("спорят (модель вверх, причина вниз): новая", new, (A[:, 3] > 0) & (new != 0)); show("причина + размах выше медианы дня", new, A[:, 7] >= np.array([np.median(A[A[:, 0] == t, 7]) for t in A[:, 0]])); show("причина + размах ниже медианы дня", new, A[:, 7] < np.array([np.median(A[A[:, 0] == t, 7]) for t in A[:, 0]]))
    k = np.random.default_rng(1).permutation(len(A)); show("контроль: те же новые стрелки на случайных монетах", new[k])
def s0():
    ev = [];
    for nm, E, H_ in (("переплата_2", events((EX >= .02) & (EX < .03), 72), 72), ("переплата_3", events((EX >= .03) & (EX < .05), 72), 72), ("переплата_5", E5, 72), ("памп_корея", EP, 72)):
        f, md = MED[H_]
        for i, t in E:
            if np.isfinite(f[i, t]) and np.isfinite(md[t]): ev.append([nm, names[i], int(T0+t*3600), H_, round(float(md[t]-f[i, t]), 5), round(float(-f[i, t]), 5), round(float(S168[i, t]*math.sqrt(H_)), 5), round(float(np.nanmax(H[i, t+1:t+H_+1])/C[i, t]-1), 4)])
    out("mind2", "events", ev); mo = (T1-T0)/86400/30.4
    print("\n=== событий в месяц и худшее ===")
    for nm in dict.fromkeys(e[0] for e in ev): x = np.array([e[5] for e in ev if e[0] == nm]); y = np.array([e[7] for e in ev if e[0] == nm]); print("  %s: %.1f в месяц; худший ход против %.0f%%, касались +20%%/+28%%: %.0f%%/%.0f%%" % (nm, len(x)/mo, 100*y.max(), 100*(y >= .2).mean(), 100*(y >= .28).mean()))
def s2():
    print("\n=== С2: взрыв спокойной монеты ==="); rk = np.full_like(C, np.nan)
    for t in range(170, N):
        k = np.where(liq[:, t] & np.isfinite(S168[:, t]))[0]
        if len(k) > 30: rk[k, t] = np.argsort(np.argsort(S168[k, t]))/len(k)
    r1 = np.expm1(lr); big = np.zeros_like(C, bool); big[:, 1:] = (np.nan_to_num(r1[:, 1:]) >= .06) & (np.nan_to_num(r1[:, 1:]) >= 6*S168[:, :-1]) & liq[:, :-1] & (np.nan_to_num(rk[:, :-1], nan=1) <= .5)
    al = np.zeros_like(C, bool); al[:, 1:] = (np.nan_to_num(r1[:, 1:]) >= .06); cum = np.cumsum(big.sum(0)); EV = [(i, t) for i, t in events(big, 168) if t > 200 and t < N-25]; print("взрывов спокойных", len(EV), "= %.1f в месяц" % (len(EV)/((N/24)/30.4)), "; доля всех взрывов ≥6%% в час: %.0f%%" % (100*big.sum()/max(al.sum(), 1)))
    qs = lambda i, t, n: Q[i, t-n:t].sum()/n/max(Q[i, t-168:t].mean(), 1); FN = ["оборот 1 ч", "оборот 6 ч", "оборот 24 ч", "сжатие 24ч/7д", "ход 24 ч", "переплата", "рост переплаты 6 ч", "Корея впереди 3 ч", "чужие взрывы 3 ч"]
    def feat(i, t):                                          # всё — по часу t−1 включительно, взрыв в часе t
        e = EX[i, t-1]; return [qs(i, t, 1), qs(i, t, 6), qs(i, t, 24), S24[i, t-1]/S168[i, t-1], C[i, t-1]/C[i, t-25]-1, e, e-EX[i, t-7], KRET[i, t-1], cum[t-1]-cum[t-4]]
    rng = np.random.default_rng(3); P, Cn = [], []
    for j, (i, t) in enumerate(EV):
        P.append((t, i, t, feat(i, t)))
        ok = [x for x in rng.integers(200, N-25, 60) if liq[i, x-1] and np.isfinite(S168[i, x-1]) and not al[i, max(0, x-48):x+48].any()][:5]; Cn += [(t, i, x, feat(i, x)) for x in ok]
    from scipy.stats import rankdata
    def auc(a, b): a, b = a[np.isfinite(a)], b[np.isfinite(b)]; r = rankdata(np.r_[a, b]); return (r[:len(a)].sum()-len(a)*(len(a)+1)/2)/(len(a)*len(b)) if len(a) > 20 and len(b) > 20 else np.nan
    a, c_ = np.array([x[3] for x in P], float), np.array([x[3] for x in Cn], float); ta, tc = np.array([x[0] for x in P]), np.array([x[0] for x in Cn]); md = np.median(ta); wa, wc = wk(ta), wk(tc); uw = np.unique(wa)
    def rep2(nm, x, y, tx, ty):
        A0 = auc(x, y); bs = []; ux = wk(tx); uy = wk(ty)
        for _ in range(200):
            s = rng.choice(uw, len(uw)); xi = np.concatenate([np.where(ux == q)[0] for q in s]); yi = np.concatenate([np.where(uy == q)[0] for q in s]); bs.append(auc(x[xi], y[yi]))
        se = np.nanstd(bs); print("  %-22s AUC %.3f (t %.1f), половины %.3f / %.3f; медиана до взрыва %.3f, обычно %.3f; n %d" % (nm, A0, (A0-.5)/se if se > 0 else 0, auc(x[tx < md], y[ty < md]), auc(x[tx >= md], y[ty >= md]), np.nanmedian(x), np.nanmedian(y), np.isfinite(x).sum()))
    for j, n in enumerate(FN): rep2(n, a[:, j], c_[:, j], ta, tc)
    lim = T0 + (N*3600) - 165*86400
    def oi(z):
        _, i, t, _ = z; tt = T0+t*3600
        if tt < lim: return (np.nan, np.nan, np.nan)
        q = {int(x["time"]): x for x in get(f"{G}/futures/usdt/contract_stats", contract=names[i]+"_USDT", interval="1h", limit=30, **{"from": tt-26*3600}) or []}; v = lambda h: float((q.get(tt-h*3600) or {}).get("open_interest_usd") or np.nan)
        return (v(1)/v(7)-1, v(1)/v(25)-1, float((q.get(tt-3600) or {}).get("lsr_account") or np.nan))
    oa, oc = np.array([x or (np.nan,)*3 for x in pmap(oi, P)], float), np.array([x or (np.nan,)*3 for x in pmap(oi, Cn)], float)
    for j, n in enumerate(("ОИ за 6 ч", "ОИ за 24 ч", "толпа")): rep2(n, oa[:, j], oc[:, j], ta, tc)
    m = np.array([C[i, t+24]/C[i, t]-1-MED[24][1][t] for i, t in EV]); print("  после взрыва за 24 ч сверх рынка: %+.2f%%, t %.2f, вверх %.0f%%" % (100*np.nanmean(m), ct(m[np.isfinite(m)], wa[np.isfinite(m)]), 100*(m > 0).mean()))
    hr = np.array([(T0//3600+t) % 24 for _, t in EV]); print("  по часам UTC (доля взрывов):", [int(100*(hr//4 == q).mean()) for q in range(6)])
    top3 = a[:, 0] >= 3; b3 = c_[:, 0] >= 3; print("  оборот прошлого часа ≥3 обычных: до взрыва %.0f%%, обычно %.1f%%" % (100*top3.mean(), 100*b3.mean()))
    out("mind2", "bursts", [[names[i], int(T0+t*3600)] for i, t in EV]); out("mind2", "bursts_ctl", [[names[i], int(T0+x*3600)] for _, i, x, _ in Cn])
def s4():
    print("\n=== С4: Корея без фандинга ==="); need = sorted({i for i, _ in E5+EP})
    def fr(i):
        o = {}; a = T0
        while a < T1:
            for x in get(f"{G}/futures/usdt/funding_rate", contract=names[i]+"_USDT", limit=1000, **{"from": a, "to": min(T1, a+30*86400)}) or []: o[int(x["t"])] = float(x["r"])
            a += 30*86400
        return np.array(sorted(o.items()))
    F = dict(zip(need, pmap(fr, need, 8))); fs = lambda i, a, b: float(F[i][(F[i][:, 0] > a) & (F[i][:, 0] <= b), 1].sum()) if F[i] is not None and len(F[i]) and F[i][0, 0] <= a else np.nan
    def tr(i, t, sl, H_=72):
        if t+H_ >= N or not np.isfinite(C[i, t+H_]): return None
        p0 = C[i, t]; w = np.where(H[i, t+1:t+H_+1] >= p0*(1+sl))[0]; e = t+1+w[0] if len(w) else t+H_; r = -(sl+.01) if len(w) else 1-C[i, e]/p0; fu = fs(i, T0+(t+1)*3600, T0+(e+1)*3600)
        return (t, r-.004+fu, r, fu) if np.isfinite(fu) else None
    for nm, E, sl in (("переплата ≥5%", E5, .28), ("памп", EP, .20)):
        V = {"а) всегда": [], "б) фандинг суток ≥ −0,3%": [], "в) дождаться дешёвого фандинга": [], "   остальные (фандинг дорогой)": []}; wait = []
        for i, t in E:
            x = tr(i, t, sl); d = fs(i, T0+(t+1)*3600-86400, T0+(t+1)*3600)
            if x: V["а) всегда"].append(x); (V["б) фандинг суток ≥ −0,3%"] if d >= -.003 else V["   остальные (фандинг дорогой)"]).append(x)
            for u in range(t, min(t+73, N)):
                if fs(i, T0+(u+1)*3600-8*3600, T0+(u+1)*3600) >= -.001:
                    y = tr(i, u, sl); wait.append(u-t)
                    if y: V["в) дождаться дешёвого фандинга"].append(y)
                    break
        for q, a in V.items():
            if len(a) < 20: print("  %s, %s: мало (%d)" % (nm, q, len(a))); continue
            a = np.array(sorted(a)); n = a[:, 1]; h = len(n)//2; print("  %s, %s: n %d (%.1f в мес), итог %+.2f%% (ход %+.2f, фандинг %+.2f), медиана %+.2f%%, t %.2f, в плюсе %.0f%%, половины %+.2f / %+.2f, худшая %.0f%%" % (nm, q, len(n), len(n)/(N/730), 100*n.mean(), 100*a[:, 2].mean(), 100*a[:, 3].mean(), 100*np.median(n), ct(n, [wk(int(x)) for x in a[:, 0]]), 100*(n > 0).mean(), 100*n[:h].mean(), 100*n[h:].mean(), 100*n.min()))
        print("    ждать пришлось: медиана %.0f ч, сразу дёшево у %.0f%%" % (np.median(wait), 100*np.mean(np.array(wait) == 0)))
for f_ in (s0, s1, s4, s2):
    try: f_()
    except Exception: traceback.print_exc(file=sys.stdout)
