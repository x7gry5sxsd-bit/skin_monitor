"""Живая сделка: как умирает причина (В1), когда входить (В6), дни толпы (В7)."""
from tradelib import *
from trade_feat import cut
OPEN = os.path.exists("step2/TRADE_OPEN"); r = np.random.default_rng(3)
def dev(D, i, k):
    """приборы сделки i в момент k (пятиминутки от входа, можно до входа); плюс — против нас"""
    j = 288+k; d = D.d[i]; a = -d; f = {}; b6 = (D.cI[i, 289]-D.cI[i, 217])/72+1e-6; sm = lambda C, w: C[i, j]-C[i, j-w]; q24 = (D.cQ[i, 288]-D.cQ[i, 0])/288+1
    f["цена за 1 ч"] = a*(D.C5[i, j-1]-D.C5[i, j-13])/D.s7[i]; f["цена за 15 м"] = a*(D.C5[i, j-1]-D.C5[i, j-4])/D.s7[i]; f["размах 1 ч"] = np.log(np.stack([np.diff(D.C5[i, j-1-w])**2 if False else (D.C5[i, j-1-w]-D.C5[i, j-2-w])**2 for w in range(12)]).sum(0)+1e-7)
    f["приток 1 ч"] = (D.cI[i, j+1]-D.cI[i, j-11])/12/b6; f["приток 15 м"] = (D.cI[i, j+1]-D.cI[i, j-2])/3/b6; f["позиции 1 ч"] = D.oi[i, j]-D.oi[i, j-12]; f["позиции 15 м"] = D.oi[i, j]-D.oi[i, j-3]; f["напор 1 ч"] = a*(sm(D.cB, 12)/np.maximum(sm(D.cQ, 12), 1e-9)-.5); f["напор 15 м"] = a*(sm(D.cB, 3)/np.maximum(sm(D.cQ, 3), 1e-9)-.5); f["толпа за 3 ч (к нам)"] = d*(D.ls[i, j]-D.ls[i, j-36]); f["толпа (с нами)"] = d*D.ls[i, j]; f["крупные за 3 ч (к нам)"] = d*(D.top[i, j]-D.top[i, j-36]); f["премия 1 ч"] = a*sm(D.cP, 12)/12 if k >= 12 else np.full(len(i), np.nan); f["оборот 1 ч"] = sm(D.cQ, 12)/12/q24; f["оборот 15 м"] = sm(D.cQ, 3)/3/q24; x = D.mk["BTC"]; f["биткоин 1 ч"] = a*(x[i, j]-x[i, j-12]); return f
for era in ("new", "old", "y22") if OPEN else ("new",):
    for wv in (1, 2, 4, 5):
        D0 = load(era, (wv,)); PA = {"до июля 2026": np.isin(D0.era, ("учёба", "выбор"))} if era == "new" else {str(D0.era[0]): np.ones(D0.n, bool)}
        if era == "new" and OPEN: PA["закрытое 2026"] = np.isin(D0.era, ("закрытое 2026", "декабрь 2026"))
        for part, u in PA.items():
            u = u & D0.has
            if u.sum() < 60: continue
            D = cut(D0, u); g = D.day; P = path(D)[:, :1441]; big = -.25 if wv != 4 else -.15; up = P.min(1) <= big; A = []
            for i in np.where(up)[0]: top = int(P[i].argmin()); lo = np.where(P[i, :top] >= -.05)[0]; A.append((i, int(lo[-1]) if len(lo) else 0, top))
            A = np.array(A) if A else np.zeros((0, 3), int); print("\n=== В1. %s, %s: сделок %d, взлётов против нас ≥%.0f%%: %d (%.1f%%), дней с ними %d ===" % (NAMES[wv], part, D.n, -100*big, len(A), 100*up.mean(), len(set(g[up]))))
            if len(A) >= 40:
                print("   от входа до начала: медиана %.1f ч, начался в первый час у %.0f%%; от начала до верха %.0f мин; ход за первую минуту после начала %.0f%% всего пути, за 5 мин %.0f%%, за 15 мин %.0f%%" % (np.median(A[:, 1])/60, 100*(A[:, 1] < 60).mean(), np.median(A[:, 2]-A[:, 1]), 100*np.median([(P[i, a]-P[i, min(a+1, b)])/(P[i, a]-P[i, b]) for i, a, b in A]), 100*np.median([(P[i, a]-P[i, min(a+5, b)])/(P[i, a]-P[i, b]) for i, a, b in A]), 100*np.median([(P[i, a]-P[i, min(a+15, b)])/(P[i, a]-P[i, b]) for i, a, b in A])))
                s5 = np.searchsorted(np.quantile(D.s7, [.2, .4, .6, .8]), D.s7); pool = {q: np.where((s5 == q) & ~up)[0] for q in range(5)}
                for back in (360, 180, 60, 30, 15, 5, 0):
                    I, Kk, Y = [], [], []
                    for i, a, b in A:
                        k = (a-back)//5
                        if k < -200 or k > 286: continue
                        I.append(i); Kk.append(k); Y.append(1); c = r.choice(pool[s5[i]], 6); I += list(c); Kk += [k]*6; Y += [0]*6
                    I, Kk, Y = np.array(I), np.array(Kk), np.array(Y, bool); F = {}
                    for k in np.unique(Kk): m = Kk == k; [F.setdefault(q, np.full(len(I), np.nan)).__setitem__(m, v) for q, v in dev(D, I[m], k).items()]
                    pr = F["цена за 1 ч"]; o = []
                    for q, v in F.items(): x, t = auct(v, Y, g[I]); o.append((abs(x-.5), "%s %.2f (t %.1f)" % (q, x, t)))
                    sp = np.array([-P[i, 5*k] if k >= 0 else 0 for i, k in zip(I, Kk)]); print("   за %3d мин до начала: %s" % (back, "; ".join(s for _, s in sorted(o, reverse=True)[:8]))+" | цена уже против нас: взлёты %+.1f%%, обычные %+.1f%%" % (100*np.median(sp[Y]), 100*np.median(sp[~Y])))
            h0 = pnl(D, hold(D)); print("В6. Когда входить (до конца тех же 24 ч):"); print("  ", line("сразу", h0, g)); s = D.s7[:, None]; r1 = np.stack([D.d*(D.C5[:, 287+k]-D.C5[:, 275+k]) if k >= 12 else np.full(D.n, -9.) for k in range(K)], 1); br = r1 >= .5*D.s7[:, None]*math.sqrt(1/24); b24 = (D.cI[:, 289]-D.cI[:, 1])/288; ex = np.stack([(D.cI[:, 289+k]-D.cI[:, 253+k])/36 <= .5*b24 for k in range(K)], 1); T = np.clip(5*np.arange(K)+1, 0, 1445); Z = P if False else path(D); e_ = Z[:, 1441]; cf = np.cumsum(fund(D), 1)
            for lab, S_ in (("после надлома", br), ("приток иссяк", ex), ("оба", br & ex)):
                S2 = S_[:, :240]; hit = S2.any(1); k = S2.argmax(1)
                if hit.sum() < 40: print("   %s: мало (%d)" % (lab, hit.sum())); continue
                i = np.where(hit)[0]; k = k[i]; p = Z[i, 5*k+1]; v = (e_[i]-p)/(1+D.d[i]*p)-(cf[i, 288]-cf[i, k])-COST; print("  ", line("%s (%.0f%%, через %.1f ч)" % (lab, 100*hit.mean(), np.median(k)/12), v, g[i])); print("      те же сделки, вход сразу: %+.2f%%" % (100*h0[i].mean()))
        if wv in (1, 4):
            m = json.load(gzip.open(f"step2/out/{JN[era]}/mk.json.gz")); T0_ = m["t"][0]; ck = np.cumsum(m["mk"]); D = cut(D0, D0.has); g = D.day; h0 = pnl(D, hold(D)); ud = np.unique(g); y = np.array([h0[g == x].mean() for x in ud]); n_ = np.array([(g == x).sum() for x in ud]); hr = np.array([(int(x)*86400-T0_)//3600 for x in ud]); ok = (n_ >= 5) & (hr > 200) & (hr < len(m["mk"])); ud, y, hr = ud[ok], y[ok], hr[ok]; X = {"рынок за сутки": ck[hr]-ck[hr-24], "рынок за неделю": ck[hr]-ck[hr-168], "взлётов вчера": np.array(m["big"])[hr], "взлётов: рост": np.array(m["big"])[hr]-np.array(m["big"])[hr-24], "приток по рынку": np.array(m["infl"])[hr], "приток: сдвиг": np.array(m["infl"])[hr]-np.array(m["infl"])[hr-24], "разнобой": np.array(m["dis"])[hr], "толпа": np.array(m["ls"])[hr], "фандинг рынка": np.array(m["pr"])[hr], "вчерашний итог той же причины": np.concatenate([[np.nan, np.nan], y[:-2]])}; E_ = {"2025": ud*86400 < F0, "янв–июнь 2026": (ud*86400 >= F0) & (ud*86400 < F1)} if era == "new" else {str(D.era[0]): ud > 0}
            if era == "new" and OPEN: E_["июль–дек 2026"] = ud*86400 >= F1
            print("\nВ7. Дни: %s, %s. Дней %d, дней в плюсе %.0f%%, лучший %+.1f%%, худший %+.1f%%; весь убыток держат %d худших дней" % (NAMES[wv], era, len(y), 100*(y > 0).mean(), 100*y.max(), 100*y.min(), (np.cumsum(np.sort(y)) > y[y < 0].sum()*.5).sum()))
            for q, v in X.items():
                o = []
                for lab, z in E_.items(): z = z & np.isfinite(v); a, b = rankdata(v[z]), rankdata(y[z]); c = np.corrcoef(a, b)[0, 1]; hi = v[z] >= np.quantile(v[z], .8); lo = v[z] <= np.quantile(v[z], .2); o.append("%s: связь %+.2f (t %.1f), верхняя пятая %+.2f%%, нижняя %+.2f%%" % (lab, c, c*math.sqrt(z.sum()-2)/math.sqrt(1-c*c), 100*y[z][hi].mean(), 100*y[z][lo].mean()))
                print("   %-30s" % q, " | ".join(o))
        sys.stdout.flush()
