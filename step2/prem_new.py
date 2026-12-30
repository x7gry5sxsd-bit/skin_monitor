"""Ш8. Переплата Кореи и приток новых. ERA=old — 2023–2024, new — 2025–2026."""
from sixlib import *
nm, P, W, Q, G2, cf = base(); lc, ok, q7 = Q["lc"], Q["ok"], Q["q7"]; N = lc.shape[1]; KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}; bn = {(c.replace("1000", "", 1) if c.startswith("1000") else c): (i, 1000. if c.startswith("1000") else 1.) for i, c in enumerate(nm)}; T1 = T0+N*3600
def km(a):
    s, c = a; o = np.full(N, np.nan); to = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(T1))
    while True:
        time.sleep(.1); d = get(f"{KR[s]}/candles/minutes/60", market=f"KRW-{c}", count=200, to=to)
        if not isinstance(d, list) or not d: break
        f = None
        for x in d:
            t = int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp()); f = t if f is None else min(f, t); i = (t-T0)//3600
            if 0 <= i < N: o[i] = float(x["trade_price"])
        if f <= T0 or len(d) < 200: break
        to = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(f))
    return a, o
def side_(s):
    cs = sorted({m["market"][4:] for m in get(f"{KR[s]}/market/all") or [] if m["market"].startswith("KRW-")}); return dict(x for x in pmap(km, [(s, "USDT")]+[(s, c) for c in cs if c in bn], 4) if x)
with ThreadPoolExecutor(2) as ex: K = {k: v for d_ in ex.map(side_, KR) for k, v in d_.items()}
print("корейских рядов", len(K), flush=True); EX = np.full_like(lc, np.nan)
for s in KR:
    cs = [c for (x, c) in K if x == s and c != "USDT"]; u = K.get((s, "USDT")); M = []
    for c in cs: i, m = bn[c]; r = K[(s, c)]*m/P["c"][i]; r[~ok[i]] = np.nan; M.append(r)
    M = np.array(M); n = np.isfinite(M).sum(0); md = np.where(n >= 20, np.nanmedian(M, 0), np.nan); R = M/md-1; R[abs(R) > .5] = np.nan                 # медиана монет вместо курса USDT: у USDT нет истории на 2023 год
    for c, r in zip(cs, R): i = bn[c][0]; EX[i] = np.fmax(EX[i], r)
    print("  ", s, "монет", len(cs), "часов с медианой %.0f%%" % (100*np.isfinite(md).mean()))
E = []
for i in range(len(nm)):
    last = -999
    for t in np.where(EX[i] >= .02)[0]:
        if t-last >= 72 and 750 <= t < NF-75 and np.isfinite(W[i, 7, t]): E.append((i, t)); last = t
i, t = np.array(E).T; y, h = pay(P, lc, cf, i, t, 72, -1, .28); k = np.isfinite(y); i, t, y, h = i[k], t[k], 100*y[k], h[k]; nw, g, d = W[i, 7, t], t//168, t//24; ex = EX[i, t]
print("\n=== Ш8 ===\nсобытий", len(y), "стопов %.0f%%" % (100*h.mean()), "медиана новых %.0f%%" % (100*np.median(nw)))
def line(lab, m): print("   %s: n %d, недель %d | сырой итог %+.2f%%, медиана %+.2f, t %.2f (недели), в плюсе %.0f%%, худший %+.0f%%, стопов %.0f%%" % (lab, m.sum(), len(set(g[m])), y[m].mean(), np.median(y[m]), ct(y[m], g[m]), 100*(y[m] > 0).mean(), y[m].min(), 100*h[m].mean()))
A = np.ones(len(y), bool); line("все", A); line("вошло ≥ 70%", nw >= .7); line("вошло < 70%", nw < .7); b, tv = slope_t(y, (nw >= .7).astype(float), g); print("   разность %+.2f, t %.2f" % (b, tv)); hf = t < np.median(t)
for lab, v in (("вошли за сутки", nw), ("размах", Q["s7"][i, t]), ("переплата", ex)): b, tv = slope_t(rankdata(y)/len(y), rankdata(v)/len(y), g); print("   связь с итогом: %s %+.3f, t %.2f, половины %+.3f/%+.3f" % (lab, np.corrcoef(rankdata(v), rankdata(y))[0, 1], tv, *[np.corrcoef(rankdata(v[m]), rankdata(y[m]))[0, 1] for m in (hf, ~hf)]))
for lab, m in (("первая половина", hf), ("вторая половина", ~hf)): line(lab+", ≥ 70%", m & (nw >= .7)); line(lab+", < 70%", m & (nw < .7))
for lo, hi in ((.02, .03), (.03, .05), (.05, .5)): m = (ex >= lo) & (ex < hi); line("переплата %g–%g%%, ≥ 70%%" % (100*lo, 100*hi), m & (nw >= .7)); line("   там же < 70%", m & (nw < .7))
r24 = np.expm1(lc[i, t]-lc[i, t-24]); [line(f"ход суток {a}–{b}%, вошло ≥ 70%", (r24*100 >= a) & (r24*100 < b) & (nw >= .7)) for a, b in ((-99, 5), (5, 20), (20, 999))]
json.dump([[nm[a], int(T0+b*3600), float(c), float(e_), float(f)] for a, b, c, e_, f in zip(i, t, nw, ex, y)], open(f"step2/out/{'prem_old' if OLD else 'prem_new'}/events.json", "w"))
