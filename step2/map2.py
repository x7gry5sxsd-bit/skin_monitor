from lib import *
import traceback
E = json.load(open("step2/out/mind2/events.json")); T1 = int(time.time())//3600*3600-3600; T0 = T1-372*86400; N = (T1-T0)//3600+1; ct_ = sorted(x["name"][:-5] for x in contracts())
def gm(c):
    a = np.full((3, N), np.nan)
    for t, v in gcandles(c+"_USDT", "1h", T0, T1).items():
        i = (t-T0)//3600
        if 0 <= i < N: a[:, i] = (v[3], v[1], v[4])
    return c, a
G1 = {c: a for c, a in pmap(gm, ct_, 8) if np.isfinite(a[0]).sum() > 720}; nm = sorted(G1); ix = {c: i for i, c in enumerate(nm)}; C = np.array([G1[c][0] for c in nm]); H = np.array([G1[c][1] for c in nm]); Q = np.nan_to_num(np.array([G1[c][2] for c in nm])); q24 = np.cumsum(Q, 1); q24[:, 24:] -= np.cumsum(Q, 1)[:, :-24]; liq = q24 >= 1e6
def back(h): a = np.full_like(C, np.nan); a[:, h:] = C[:, h:]/C[:, :-h]-1; return a
def fwd(h): a = np.full_like(C, np.nan); a[:, :-h] = C[:, h:]/C[:, :-h]-1; return a
B30, F24, F72 = back(720), fwd(24), fwd(72); med = lambda A: np.array([np.nanmedian(A[liq[:, t], t]) if liq[:, t].sum() > 20 and np.isfinite(A[liq[:, t], t]).any() else np.nan for t in range(N)]); M30, M24, M72 = med(B30), med(F24), med(F72); btc = B30[ix["BTC"]]
wk = lambda t: int(t)//604800; hi = lambda t: (int(t)-T0)//3600
def fund():
    cs = sorted({e[1] for e in E}); 
    def fr(c):
        o = {}; a = T0
        while a < T1:
            for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(T1, a+30*86400)}) or []: o[int(x["t"])] = float(x["r"])
            a += 30*86400
        return c, np.array(sorted(o.items()))
    return dict(pmap(fr, cs, 8))
FR = fund(); f24 = lambda c, t: float(FR[c][(FR[c][:, 0] > t-86400) & (FR[c][:, 0] <= t), 1].sum()) if len(FR.get(c, [])) and FR[c][0, 0] <= t-86400 else np.nan
S = back(1); S7 = np.full_like(C, np.nan); lr = np.nan_to_num(np.log1p(S)); a1, a2 = np.cumsum(lr, 1), np.cumsum(lr*lr, 1); S7[:, 168:] = np.sqrt(np.maximum((a2[:, 168:]-a2[:, :-168])/168-((a1[:, 168:]-a1[:, :-168])/168)**2, 0)*24); MS = med(S7)
E = [e for e in E if e[1] in ix and 0 <= hi(e[2]) < N]; big = [e for e in E if S7[ix[e[1]], hi(e[2])] > MS[hi(e[2])]]; codes = ["переплата_2", "переплата_3", "переплата_5", "памп_корея"]
def k12():
    print("\n=== К1: одна или разные ==="); by = collections.defaultdict(list)
    for e in E: by[e[1]].append(e)
    P = [e for e in E if e[0] == "памп_корея"]; near = lambda e, f: any(f(x[0]) and abs(x[2]-e[2]) <= 72*3600 for x in by[e[1]] if x is not e)
    print("рядом с пампом есть переплата: %.0f%%; рядом с переплатой ≥5%% есть памп: %.0f%%" % (100*np.mean([near(e, lambda c: c.startswith("пере")) for e in P]), 100*np.mean([near(e, lambda c: c == "памп_корея") for e in E if e[0] == "переплата_5"])))
    W = {}
    D = [x for x in json.load(open("step2/out/delist_gate/events.json")) if "r24" in x]
    for c in codes: d = collections.defaultdict(list); [d[wk(e[2])].append(e[4]) for e in E if e[0] == c]; W[c] = {k: np.mean(v) for k, v in d.items()}
    d = collections.defaultdict(list); [d[wk(x["D"])].append(x["r24"]+x["корзина"]) for x in D]; W["делистинг_24ч"] = {k: np.mean(v) for k, v in d.items()}; ns = list(W)
    for i, a in enumerate(ns):
        o = []
        for b in ns[:i]:
            k = sorted(set(W[a]) & set(W[b])); o.append("%s %.2f (%d нед)" % (b, np.corrcoef([W[a][q] for q in k], [W[b][q] for q in k])[0, 1] if len(k) > 5 else np.nan, len(k)))
        if o: print("  связь недельных средних", a, ":", "; ".join(o))
    for c in codes: x = [(M72[hi(e[2])], e[5], e[4]) for e in E if e[0] == c and np.isfinite(M72[hi(e[2])])]; x = np.array(x); print("  %s: голый шорт к ходу рынка — наклон %.2f, связь %.2f; сверх рынка — связь %.2f" % (c, np.polyfit(x[:, 0], x[:, 1], 1)[0], np.corrcoef(x[:, 0], x[:, 1])[0, 1], np.corrcoef(x[:, 0], x[:, 2])[0, 1]))
    print("\n=== К2: растущий рынок (известно заранее) === доля часов роста по монетам %.0f%%, по BTC %.0f%%" % (100*np.nanmean(M30 > 0), 100*np.nanmean(btc > 0)))
    for lab, R in (("монеты за 30 дней", M30), ("BTC за 30 дней", btc)):
        for c in codes+["все"]:
            for nm_, f in (("рост", lambda v: v > 0), ("падение", lambda v: v < 0)):
                x = [e for e in big if (e[0] == c or c == "все") and np.isfinite(R[hi(e[2])]) and f(R[hi(e[2])])]
                if len(x) < 15: print("  %s | %s | %s: мало (%d)" % (lab, c, nm_, len(x))); continue
                g = [wk(e[2]) for e in x]; y, r = [e[4] for e in x], [e[5] for e in x]; print("  %s | %-12s | %-7s: n %d, недель %d, хуже рынка %.0f%%, сверх рынка %+.2f%% (t %.2f), голый шорт %+.2f%% (t %.2f), касались +28%%: %.0f%%" % (lab, c, nm_, len(x), len(set(g)), 100*np.mean(np.array(y) > 0), 100*np.mean(y), ct(y, g), 100*np.mean(r), ct(r, g), 100*np.mean([e[7] >= .28 for e in x])))
    for nm_, f in (("рынок за срок вырос >5%", lambda v: v > .05), ("рынок −5…+5%", lambda v: abs(v) <= .05), ("рынок упал >5%", lambda v: v < -.05)): x = [e for e in big if np.isfinite(M72[hi(e[2])]) and f(M72[hi(e[2])])]; print("  задним числом, %s: n %d, сверх рынка %+.2f%%, голый шорт %+.2f%%" % (nm_, len(x), 100*np.mean([e[4] for e in x]) if x else 0, 100*np.mean([e[5] for e in x]) if x else 0))
from scipy.stats import rankdata
def auc(a, b): a, b = a[np.isfinite(a)], b[np.isfinite(b)]; r = rankdata(np.r_[a, b]); return (r[:len(a)].sum()-len(a)*(len(a)+1)/2)/(len(a)*len(b)) if len(a) > 8 and len(b) > 8 else np.nan
def oi(c, t):
    if t < T1-165*86400: return (np.nan,)*3
    q = {int(x["time"]): x for x in get(f"{G}/futures/usdt/contract_stats", contract=c+"_USDT", interval="1h", limit=30, **{"from": t-26*3600}) or []}; v = lambda h: float((q.get(t-h*3600) or {}).get("open_interest_usd") or np.nan); return v(1)/v(25)-1, v(1), float((q.get(t-3600) or {}).get("lsr_account") or np.nan)
def k3():
    print("\n=== К3: вынос шортов (касание +28% за 72 ч) ==="); u = {}
    for e in sorted(big, key=lambda e: e[2]):
        if e[2]-u.get(e[1], [0]*3)[2] >= 72*3600: u[e[1]] = e; u.setdefault("_", []).append(e)
    X = u["_"]; O = pmap(lambda e: oi(e[1], e[2]), X, 8); B72 = back(72); rows = []
    for e, o in zip(X, O): i, t = ix[e[1]], hi(e[2]); o = o or (np.nan,)*3; rows.append([e[7] >= .28, e[2], f24(e[1], e[2]), o[0], B72[i, t], S7[i, t], o[1]/q24[i, t] if q24[i, t] > 0 else np.nan, o[2], M30[t]])
    A = np.array(rows, float); y = A[:, 0] > 0; md = np.median(A[:, 1]); g = A[:, 1]//604800; rng = np.random.default_rng(1); uw = np.unique(g); print("событий", len(A), "выносов", y.sum())
    for j, n in enumerate(("фандинг за сутки", "ОИ за сутки", "ход за 72 ч до", "размах", "ОИ к обороту", "толпа лонг/шорт", "рынок за 30 дней"), 2):
        v = A[:, j]; a0 = auc(v[y], v[~y]); bs = [auc(v[k][y[k]], v[k][~y[k]]) for k in (np.concatenate([np.where(g == q)[0] for q in rng.choice(uw, len(uw))]) for _ in range(200))]; se = np.nanstd(bs); q = np.nanquantile(v, [1/3, 2/3]); h = np.digitize(v, q); fin = np.isfinite(v)
        print("  %-18s AUC %.3f (t %.1f), половины %.2f / %.2f; вынос по третям: %s" % (n, a0, (a0-.5)/se if se > 0 else 0, auc(v[y & (A[:, 1] < md)], v[~y & (A[:, 1] < md)]), auc(v[y & (A[:, 1] >= md)], v[~y & (A[:, 1] >= md)]), ["%.0f%%" % (100*y[fin & (h == k)].mean()) if (fin & (h == k)).any() else "—" for k in range(3)]))
def k4():
    print("\n=== К4: запертые шорты вынуждены покупать ==="); al = {}
    def fr(c):
        o = {}; a = T1-170*86400
        while a < T1:
            for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(T1, a+30*86400)}) or []: o[int(x["t"])] = float(x["r"])
            a += 30*86400
        s = np.zeros(N); [s.__setitem__((t-T0)//3600, s[(t-T0)//3600]+r) for t, r in o.items() if 0 <= (t-T0)//3600 < N]; k = np.cumsum(s); k[24:] -= np.cumsum(s)[:-24]; return c, k
    FA = dict(pmap(fr, nm, 8)); st = N-165*24; H24 = np.full_like(C, np.nan)
    for i in range(len(nm)): v = np.nan_to_num(H[i], nan=-1); H24[i, 24:] = np.lib.stride_tricks.sliding_window_view(v, 24).max(1)[:-1] if N > 24 else np.nan
    ca = [(i, t) for i, c in enumerate(nm) for t in np.where((FA[c] <= -.005) & liq[i] & (C[i] >= H24[i]))[0] if t >= st]; last = {}; ev = []
    for i, t in sorted(ca, key=lambda x: x[1]):
        if t-last.get(i, -999) >= 72: last[i] = t; ev.append((i, t))
    O = pmap(lambda e: oi(nm[e[0]], T0+(e[1]+1)*3600), ev, 8); print("кандидатов без условия ОИ", len(ev))
    for lab, k in (("все: фандинг ≤ −0,5% и максимум суток", [True]*len(ev)), ("+ ОИ ≥ +10%", [bool(o and o[0] >= .10) for o in O]), ("ОИ не растёт", [bool(o and o[0] < .10) for o in O])):
        for h, F, M in ((24, F24, M24), (72, F72, M72)):
            x = [(F[i, t]-M[t], wk(T0+t*3600)) for (i, t), z in zip(ev, k) if z and np.isfinite(F[i, t]) and np.isfinite(M[t])]
            if len(x) < 20: print("  %s, %d ч: мало (%d)" % (lab, h, len(x))); continue
            y = np.array([a for a, _ in x]); n = len(y); print("  %s, %d ч: n %d, лонг сверх рынка %+.2f%% (медиана %+.2f%%), t %.2f, вверх %.0f%%, половины %+.2f / %+.2f" % (lab, h, n, 100*y.mean(), 100*np.median(y), ct(y, [g for _, g in x]), 100*(y > 0).mean(), 100*y[:n//2].mean(), 100*y[n//2:].mean()))
def k3b():
    print("\n=== К3-б: границы для карточки (описание, не новая проверка) ==="); u, X = {}, []
    for e in sorted(big, key=lambda e: e[2]):
        if e[2]-u.get(e[1], 0) >= 72*3600: u[e[1]] = e[2]; X.append(e)
    B72 = back(72); a = np.array([(e[7] >= .28, B72[ix[e[1]], hi(e[2])], S7[ix[e[1]], hi(e[2])]/MS[hi(e[2])], e[4] > 0, e[4], M30[hi(e[2])] > 0) for e in X if np.isfinite(B72[ix[e[1]], hi(e[2])])], float)
    print("границы хода за 72 ч:", np.quantile(a[:, 1], [1/3, 2/3]).round(3), "| размах к медиане:", np.quantile(a[:, 2], [1/3, 2/3]).round(2))
    for lab, k in (("монета за 72 ч выросла > 40%", a[:, 1] > .4), ("20–40%", (a[:, 1] > .2) & (a[:, 1] <= .4)), ("0–20%", (a[:, 1] > 0) & (a[:, 1] <= .2)), ("упала", a[:, 1] <= 0), ("размах < 1,5 медианы", a[:, 2] < 1.5), ("1,5–2,5", (a[:, 2] >= 1.5) & (a[:, 2] < 2.5)), ("> 2,5", a[:, 2] >= 2.5)): print("  %s: n %d, вынос +28%% у %.0f%%, хуже рынка %.0f%%, ход сверх рынка %+.1f%%" % (lab, k.sum(), 100*a[k, 0].mean(), 100*a[k, 3].mean(), 100*a[k, 4].mean()))
for f in (k3b,):
    try: f()
    except Exception: traceback.print_exc(file=sys.stdout)
