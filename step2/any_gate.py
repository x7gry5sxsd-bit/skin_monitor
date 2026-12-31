"""То же правило на данных самой Gate, ~147 дней: ровно те поля, что видит бот. Декабрь 2026 — время, где мерка не была."""
src = open("step2/gate_arch.py").read().split("\nfor t in range(24*31")[0]; exec(src.replace("return c, P, ledger(p, P[3], P[4], A[\"tk\"], A[\"oi\"]/P[3]), f", "return c, P, ledger(p, P[3], P[4], A[\"tk\"], A[\"oi\"]/P[3]), f, A[\"oi\"], A[\"lsr\"]"))
OI = np.array([r[4] for r in R]); LS = np.array([r[5] for r in R]); HI = np.array([r[1][1] for r in R]); LO = np.array([r[1][2] for r in R]); LJ = json.load(open("step2/out/any_two/lin.json")); TB = json.load(open("step2/out/any_two/table.json")); LN = LJ["признаки"]; oc = np.log(OI/C); S1 = np.full_like(lc, np.nan); S1[:, 24:] = np.sqrt((v2[:, 24:]-v2[:, :-24])/24*24); O = []; allm = []
def sgn(x): return np.sign(x)
for t in range(24*31+(24-(A0//3600+1) % 24) % 24, N-26, 12):
    k = np.where(np.isfinite(W[:, 7, t]) & (q24[:, t] >= 1e6) & np.isfinite(lc[:, t]) & np.isfinite(lc[:, t+1]) & np.isfinite(lc[:, t-720]))[0]; k = k[np.argsort(-(q[k, t]-q[k, t-24]))][:160]
    if len(k) < 60: continue
    v24 = q[k, t]-q[k, t-24]; hi, lo_ = np.nanmax(HI[k, t-719:t+1], 1), np.nanmin(LO[k, t-719:t+1], 1); r24 = lc[k, t]-lc[k, t-24]
    X = dict(zip(LN, (s7[k, t], W[k, 7, t], OI[k, t]/np.maximum(v24, 1), W[k, 2, t], W[k, 3, t], W[k, 0, t], W[k, 1, t], LS[k, t], r24, lc[k, t]-lc[k, t-168], lc[k, t]-lc[k, t-720], oc[k, t]-oc[k, t-24], (lc[k, t]-np.log(lo_))/np.maximum(np.log(hi/lo_), 1e-6), S1[k, t]/s7[k, t])))
    RK = np.full((len(k), 14), 0.0)
    for j, n_ in enumerate(LN): v = np.where(np.isfinite(X[n_]))[0]; RK[v, j] = rankdata(X[n_][v])/max(len(v), 1)-.5
    us = (np.abs(r24) <= 2*s7[k, t]) & (v24 <= 3*q24[k, t]); best = {}
    for h in (24, 72, 168):
        if t+1+h >= N: continue
        p = 1/(1+np.exp(-(LJ[str(h)]["b"]+RK@np.array(LJ[str(h)]["w"])))); u = abs(p-.5); th = LJ[str(h)]["th"]; y = lc[k, t+1+h]-lc[k, t+1]; m = np.nanmedian(y)
        for a in np.where(us & np.isfinite(y))[0]:
            s = 1 if p[a] > .5 else -1; lv = "высокая" if u[a] >= th[2] else "средняя" if u[a] >= th[1] else ""; x = TB.get(f"{h}|{s:+d}|{lv}"); O.append((t, h, s, lv, y[a], y[a]-m, k[a])); allm.append((h, y[a] < 0))
            if x and x["сторона"]:
                r = x["рынок"]+(100 if x["в_долларах"] else 0)
                if r > best.get(a, (0,))[0]: best[a] = (r, h, s, x["в_долларах"], y[a], y[a]-m)
    for a, b in best.items(): O.append((t, "ответ", b[2], "вниз" if b[3] else "рынок", b[4], b[5], k[a], b[1]))
    O.append((t, "всего", 0, "", 0, 0, int(us.sum())))
dec = (ts(2026, 12, 1)-A0)//3600; tot = sum(o[6] for o in O if o[1] == "всего"); totd = sum(o[6] for o in O if o[1] == "всего" and o[0] >= dec); print("=== Правило страницы на Gate ===  обычных графиков", tot)
def ln(nm_, z, g=24):
    if len(z) < 40: print("  ", nm_, "мало", len(z)); return
    a = np.array([sgn(o[5]) == o[2] for o in z], float); b = np.array([sgn(o[4]) == o[2] for o in z], float); d = [o[0]//g for o in z]; print("   %s: n %d, против рынка верно %.1f%% (t %.1f), в долларах %.1f%% (t %.1f)" % (nm_, len(z), 100*a.mean(), ct(a-.5, d), 100*b.mean(), ct(b-.5, d)))
for h in (24, 72, 168):
    print(h, "ч; всего упало %.1f%%" % (100*np.mean([b for a, b in allm if a == h])))
    ln("все графики", [o for o in O if o[1] == h], h)
    for s in (-1, 1):
        for lv in ("средняя", "высокая"): ln("%s, %s" % ("слабее" if s < 0 else "сильнее", lv), [o for o in O if o[1] == h and o[2] == s and o[3] == lv], h)
z = [o for o in O if o[1] == "ответ"]; print("ответ есть у %.1f из 100, «вниз» у %.1f из 100" % (100*len(z)/tot, 100*sum(o[3] == "вниз" for o in z)/tot)); ln("все ответы", z, 168); ln("«вниз»", [o for o in z if o[3] == "вниз"], 72); ln("декабрь, все ответы", [o for o in z if o[0] >= dec], 72); ln("декабрь, «вниз»", [o for o in z if o[0] >= dec and o[3] == "вниз"], 72); ln("сильнее", [o for o in z if o[2] > 0], 72); ln("слабее", [o for o in z if o[2] < 0], 72)
