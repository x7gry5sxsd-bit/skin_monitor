from lib import *
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
T1 = int(time.time())//86400*86400; T0 = T1 - 364*86400; N = (T1-T0)//3600; TS = T1 - 178*86400
CT = {x["name"]: x for x in contracts()}; print("фьючерсов", len(CT))
def lo(c):
    k = gcandles(c, "1h", T0, T1); a = np.full((5, N), np.nan)
    for t, v in k.items():
        i = (t-T0)//3600
        if 0 <= i < N: a[:, i] = v
    s = {}; b = TS
    while b < T1:
        q = get(f"{G}/futures/usdt/contract_stats", contract=c, interval="1h", limit=1000, **{"from": b}) or []
        for x in q: s[int(x["time"])] = x
        b += 1000*3600
    fr = {}
    for w in range(TS - 8*86400, T1, 30*86400):
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c, limit=1000, **{"from": w, "to": min(T1, w+30*86400)}) or []: fr[int(x["t"])] = float(x["r"])
    return c, a, s, sorted(fr.items())
D = [r for r in pmap(lo, sorted(CT), 8) if r and np.isfinite(r[1][3]).sum() > 24*40]; print("рядов", len(D), day(T0), day(T1))
import importlib.util
M = json.load(open("xfree_model.json"))
def prob(x, tg):
    m = M[tg]; z = np.full(len(x), m["b"]); k = 0
    for j, e in enumerate(M["edges"]): z += np.array(m["coef"])[k + np.searchsorted(e, x[:, j], side="right")]; k += len(e)+1
    return 1/(1+np.exp(-z))
kr = set()
for u in ("https://api.upbit.com/v1", "https://api.bithumb.com/v1"): kr |= {m["market"][4:] for m in get(u + "/market/all") or [] if m["market"].startswith("KRW-")}
bn = {x["baseAsset"] for x in (get(f"{BN}/exchangeInfo") or {"symbols": []})["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING"}
rows = []; F = lambda x: float(x or 0)
for c, a, s, fr in D:
    o, h, l, cl, v = a; lc = np.log(cl); r1 = np.diff(lc, prepend=np.nan); sy = c[:-5]; age0 = T0 + int(np.argmax(np.isfinite(cl)))*3600; cr = F(CT[c].get("create_time") or CT[c].get("launch_time")) or age0; ft = np.array([x[0] for x in fr]); fv = np.array([x[1] for x in fr])
    for d in range(31, N//24):
        i = d*24                                                   # решение в 00:00: всё до часа i, вход — открытие часа i
        w = r1[i-720:i]
        if i+24 > N or np.isfinite(cl[i-720:i+24]).mean() < .98 or not np.isfinite([o[i], cl[i-1], cl[i+23], cl[i-2], cl[i-5], cl[i-25], cl[i-73], cl[i-169]]).all(): continue
        w = np.nan_to_num(w); vv = np.nan_to_num(v); v24 = vv[i-24:i].sum()
        if v24 < 3e5: continue
        v7 = vv[i-168:i].sum()/7; hi, lw = np.nanmax(h[i:i+24])/o[i]-1, np.nanmin(l[i:i+24])/o[i]-1; r = cl[i+23]/o[i]-1; hi7, lo7, hi30 = np.nanmax(h[i-168:i]), np.nanmin(l[i-168:i]), np.nanmax(h[i-720:i]); g = lambda k: lc[i-1]-lc[i-1-k]
        t = T0 + i*3600; sd = lambda n: max(w[-n:].std(), 1e-6)
        x16 = [g(1), g(4), g(24), g(72), g(168), sd(24), sd(168), abs(w[-24:]).max(), math.log(v24+1), math.log((v24+1)/(v7+1)), (cl[i-1]-lo7)/(hi7-lo7+1e-12), cl[i-1]/hi30-1, 0, 0, 0, (h[i-1]-l[i-1])/cl[i-1]]
        mem = [math.log(sd(24)), math.log(sd(72)), math.log(sd(168)), math.log(sd(720)), math.log(max(np.nanmax(h[i-24:i])/np.nanmin(l[i-24:i])-1, 1e-4)), math.log(abs(w[-24:]).max()+1e-5)]
        S0, S1, S7 = s.get(t-3600) or s.get(t-7200), s.get(t-25*3600), s.get(t-169*3600); st = [np.nan]*8
        if S0 and S1:
            oi, o1 = F(S0.get("open_interest_usd")), F(S1.get("open_interest_usd")); o7 = F(S7.get("open_interest_usd")) if S7 else np.nan; win = [s[q] for q in range(t-24*3600, t, 3600) if q in s]
            if oi > 0 and o1 > 0 and len(win) > 18:
                lq, sq = sum(F(q.get("long_liq_usd")) for q in win), sum(F(q.get("short_liq_usd")) for q in win); lt, stt = sum(F(q.get("long_taker_size")) for q in win), sum(F(q.get("short_taker_size")) for q in win)
                st = [math.log(oi/o1), math.log(oi/o7) if o7 > 0 else np.nan, math.log(oi/v24), F(S0.get("lsr_account")), F(S0.get("top_lsr_size")), math.log1p((lq+sq)/v24*1e3), (lq-sq)/(lq+sq+1), (lt-stt)/(lt+stt+1)]
        f7 = float(fv[(ft > t-7*86400) & (ft <= t)].sum()) if len(ft) and t > TS else np.nan
        rows.append([c, t, math.log(max(hi-lw, 1e-4)), r, hi, lw] + x16 + mem + st + [f7, math.log(max(1, (t-cr)/86400)), float(sy in kr), float(sy in bn), math.log(v24), sd(168)])
A = np.array([q[1:] for q in rows], float); nm = np.array([q[0] for q in rows]); t = A[:, 0]; y, r, hi, lw = A[:, 1], A[:, 2], A[:, 3], A[:, 4]; X16 = A[:, 5:21]; MEM = A[:, 21:27]; STT = A[:, 27:35]; f7, age, ikr, ibn, lv, sg = A[:, 35:41].T
btc = {q: X for q, X, c in zip(t, X16[:, 2], nm) if c == "BTC_USDT"}; days = np.unique(t); med = {}
for q in days: k = t == q; med[q] = np.median(r[k]); X16[k, 13] = np.expm1(X16[k, 2]).mean(); X16[k, 12] = btc.get(q, 0); X16[k, 14] = X16[k, 2]-X16[k, 13]
ex = r - np.array([med[q] for q in t]); mr = np.zeros(len(t))
for q in days: k = t == q; mr[k] = MEM[k, 0].mean()
print("монето-дней", len(t), "монет", len(set(nm)), "дней", len(days))
print("\n=== Р1: размах — память или подготовка ===")
ok = np.isfinite(STT).all(1) & np.isfinite(f7); X0 = np.column_stack([MEM, mr, (t//86400) % 7 >= 5]); X0b = np.column_stack([X0, X16[:, 9], abs(X16[:, 2]), abs(X16[:, 3]), lv]); PRE = np.column_stack([abs(STT[:, 0]), STT[:, 0], STT[:, 1], abs(STT[:, 1]), STT[:, 2], STT[:, 3], abs(np.log(np.maximum(STT[:, 3], .05))), STT[:, 4], STT[:, 5], STT[:, 6], STT[:, 7], abs(STT[:, 7]), f7, abs(f7), age, ikr, ibn])
cut = np.quantile(np.unique(t[ok]), .6); tr, te = ok & (t < cut - 86400), ok & (t >= cut); print("обучение", tr.sum(), "проверка", te.sum(), day(cut)); PD = {}
for n, Z in (("память", X0), ("память+оборот и ход", X0b), ("всё+подготовка", np.column_stack([X0b, PRE]))):
    for m in ("линейная", "деревья"):
        if m == "линейная": sc = StandardScaler().fit(Z[tr]); p = RidgeCV(np.logspace(-1, 4, 12)).fit(sc.transform(Z[tr]), y[tr]).predict(sc.transform(Z[te]))
        else: p = HistGradientBoostingRegressor(max_iter=250, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=80, l2_regularization=5, random_state=0).fit(Z[tr], y[tr]).predict(Z[te])
        PD[(n, m)] = p; print("  %-22s %-9s R² %.3f" % (n, m, 1-((y[te]-p)**2).sum()/((y[te]-y[te].mean())**2).sum()))
rng = np.random.default_rng(0); dt_ = t[te]; ud = np.unique(dt_); gi = [np.where(dt_ == q)[0] for q in ud]; vt = ((y[te]-y[te].mean())**2)
for a, b in (("память", "память+оборот и ход"), ("память+оборот и ход", "всё+подготовка"), ("память", "всё+подготовка")):
    for m in ("линейная", "деревья"):
        dd = (y[te]-PD[(a, m)])**2 - (y[te]-PD[(b, m)])**2; s1 = np.array([dd[g].sum() for g in gi]); s2 = np.array([vt[g].sum() for g in gi]); bs = [s1[k].sum()/s2[k].sum() for k in rng.integers(0, len(gi), (2000, len(gi)))]
        print("  прирост %s → %s (%s): %.4f [%.4f; %.4f]" % (a, b, m, s1.sum()/s2.sum(), *np.quantile(bs, [.025, .975])))
res = y[te]-PD[("память+оборот и ход", "деревья")]; lab = ["|ΔОИ сутки|", "ΔОИ сутки", "ΔОИ нед", "|ΔОИ нед|", "ОИ/оборот", "толпа", "|толпа|", "крупные", "ликвидации", "перевес ликв.", "тейкеры", "|тейкеры|", "фандинг7", "|фандинг7|", "возраст", "Корея", "Binance"]
from scipy.stats import spearmanr
q = []
for j, n in enumerate(lab): v = np.array([spearmanr(PRE[te][g, j], res[g])[0] for g in gi if len(set(PRE[te][g, j])) > 1]); v = v[np.isfinite(v)]; q.append((n, v.mean(), v.mean()/(v.std(ddof=1)/math.sqrt(len(v)))))
print("  с чем связан НЕОЖИДАННЫЙ размах (связь внутри дня, t по дням):", [(n, round(m, 3), round(z, 1)) for n, m, z in sorted(q, key=lambda x: -abs(x[2]))])
print("  сторона: связь ожидаемого размаха с ходом сверх рынка внутри дня %.3f" % np.nanmean([spearmanr(PD[("всё+подготовка", "деревья")][g], ex[te][g])[0] for g in gi]))
print("\n=== Р3: пары с одинаковым размахом, +10% против −10% ===")
Z = np.column_stack([X0b]); H = HistGradientBoostingRegressor(max_iter=250, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=80, l2_regularization=5, random_state=0); c1 = np.quantile(days, .35); tr2 = t < c1; H.fit(Z[tr2], y[tr2]); ph = H.predict(Z); FE = {"возраст": age, "Корея": ikr, "Binance": ibn, "фандинг 7 дн": f7, "толпа": STT[:, 3], "крупные": STT[:, 4], "ОИ/оборот": STT[:, 2], "ΔОИ нед": STT[:, 1], "тейкеры": STT[:, 7], "перевес ликвидаций": STT[:, 6]}
top = np.zeros(len(t), bool)
for qd in days[days >= c1]: k = np.where(t == qd)[0]; top[k[ph[k] >= np.quantile(ph[k], .8)]] = True
print("монето-дней с высоким ожидаемым размахом", top.sum(), "| ход ≥ +10%%: %.1f%%, ≤ −10%%: %.1f%%; среднее сверх рынка %+.2f%%, медиана %+.2f%%" % (100*(r[top] >= .1).mean(), 100*(r[top] <= -.1).mean(), 100*ex[top].mean(), 100*np.median(ex[top])))
for n, v in FE.items():
    dl = []
    for qd in days[days >= c1]:
        k = (t == qd) & top & np.isfinite(v); u, w = k & (r >= .1), k & (r <= -.1)
        if u.sum() and w.sum(): s = v[k].std(); dl.append((v[u].mean()-v[w].mean())/(s if s > 0 else 1))
    dl = np.array(dl); m = int(.7*len(dl))
    if len(dl) > 20: T = lambda a: a.mean()/(a.std(ddof=1)/math.sqrt(len(a))); print("  %-20s дней %d | поиск: разница %+.2f, t %.2f | проверка: %+.2f, t %.2f" % (n, len(dl), dl[:m].mean(), T(dl[:m]), dl[m:].mean(), T(dl[m:])))
print("\n=== Р4: голос «модель» в ядре ===")
up, dn = prob(X16, "up10"), prob(X16, "dn10"); df = up-dn; vo = abs(df) >= .1; sd_ = np.sign(df); g = t; fin = t >= ts(2026, 5, 1)
for n, k in (("весь год", vo), ("с 01.05.2026 (модель не видела)", vo & fin)):
    a = sd_[k]*r[k]; b = sd_[k]*ex[k]; big = abs(r[k]) >= .02
    print("%s: стрелок %d = %.1f%% монето-дней, вверх %.0f%% | цена пошла туда %.1f%%, сверх рынка туда %.1f%% | ход туда %+.2f%% (t %.2f), сверх рынка %+.2f%% (t %.2f) | при ходе ≥ 2%% верных %.1f%%" % (n, k.sum(), 100*k.sum()/(fin.sum() if "мая" in n or "05" in n else len(t)), 100*(sd_[k] > 0).mean(), 100*(a > 0).mean(), 100*(b > 0).mean(), 100*a.mean(), ct(a, g[k]), 100*b.mean(), ct(b, g[k]), 100*(a[big] > 0).mean()))
s10 = np.zeros(len(t), int)
for qd in days: k = np.where(t == qd)[0]; s10[k] = np.minimum(9, (np.argsort(np.argsort(sg[k]))*10//len(k)))
print("доля монет со стрелкой по десятым прошлой волатильности:", [round(100*vo[s10 == j].mean(), 1) for j in range(10)]); print("верных сверх рынка по десятым:", [round(100*(sd_[vo & (s10 == j)]*ex[vo & (s10 == j)] > 0).mean(), 1) if (vo & (s10 == j)).sum() > 50 else None for j in range(10)], "стрелок", [int((vo & (s10 == j)).sum()) for j in range(10)])
for n, k in (("вверх", vo & (df > 0)), ("вниз", vo & (df < 0))): print("  %s: n %d, ход %+.2f%%, сверх рынка %+.2f%%, t %.2f, верных сверх рынка %.1f%%" % (n, k.sum(), 100*r[k].mean(), 100*ex[k].mean(), ct(ex[k], g[k]), 100*(np.sign(df[k])*ex[k] > 0).mean()))
m24 = np.expm1(X16[:, 2]); mo = (abs(m24) >= .05) & (abs(m24) < .15); b = np.sign(m24[mo])*ex[mo]; print("голос «моментум» (ход 5–15%% за сутки): %d, верных сверх рынка %.1f%%, %+.2f%%, t %.2f; доля по десятым волатильности %s" % (mo.sum(), 100*(b > 0).mean(), 100*b.mean(), ct(b, g[mo]), [round(100*mo[s10 == j].mean(), 1) for j in range(10)]))
print("касания: при стрелке вверх +10%% задето раньше в %.0f%%, −10%% задето %.0f%%" % (100*(hi[vo & (df > 0)] >= .1).mean(), 100*(lw[vo & (df > 0)] <= -.1).mean()))
print("калибровка размаха: ", [(round(q0, 1), int(k.sum()), round(100*(hi[k] >= .1).mean(), 1)) for q0 in (0, .1, .2, .3, .4, .5) for k in [(up >= q0) & (up < q0+.1) & fin] if k.sum() > 30])
