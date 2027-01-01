"""Второй круг: когда сдаются, ночной ход, тишина, один или все. PREREG_HEAR.md"""
from hear_a import *
Z = load(ER); Y_ = lambda z, t: time.gmtime(z["T0"]+int(t)*3600).tm_year
def sumk(a, k): c = np.cumsum(np.nan_to_num(a), 1); o = np.full(a.shape, np.nan); o[:, k-1:] = c[:, k-1:]-np.concatenate([np.zeros((len(a), 1)), c[:, :-k]], 1); return o
def home(z):
    """профиль дома: доля оборота монеты в каждый час суток за 30 суток до начала этих суток, к такой же доле у рынка; места 0…1 по 24 часам"""
    q = np.nan_to_num(z["q"].astype(float)); M, N = q.shape; h0 = (z["T0"]//3600) % 24; off = (24-h0) % 24; nd = (N-off)//24; Q = q[:, off:off+24*nd].reshape(M, nd, 24); S = Q/np.maximum(Q.sum(2, keepdims=True), 1); C = np.cumsum(S, 1); A = np.full((M, nd, 24), np.nan); A[:, 30:] = (C[:, 29:-1]-np.concatenate([np.zeros((M, 1, 24)), C[:, :-30]], 1)[:, :nd-30])/30
    ok = (z["ok"][:, off:off+24*nd:24]); mk = np.nanmean(np.where(ok[:, :, None], A, np.nan), 0); R = A/mk[None]; return off, nd, A, R
RES = collections.defaultdict(list)
for e, z in Z.items():
    c = np.log(z["H"][:, 3].astype(float)); M, N = c.shape; r = np.diff(c, axis=1, prepend=np.nan); s = z["s7"].astype(float); ok = z["ok"]; oi = z["oi"].astype(float); do = np.diff(np.log(oi), axis=1, prepend=np.nan); sh = s/math.sqrt(24); q = np.nan_to_num(z["q"].astype(float)); L = np.log(z["lsr"].astype(float)); tb = z["tb"].astype(float); off, nd, A, Rl = home(z); hr = (z["T0"]//3600+np.arange(N)) % 24; day_ = (np.arange(N)-off)//24; gd = (day_ >= 31) & (day_ < nd)
    raw = np.full((M, N), np.nan); rel = np.full((M, N), np.nan); t_ = np.where(gd)[0]; raw[:, t_] = A[:, day_[t_], hr[t_]]*24; rel[:, t_] = Rl[:, day_[t_], hr[t_]]
    # «тихо дома»: абсолютная активность монеты в этот час; место часа внутри суток
    rkA = np.argsort(np.argsort(A, 2), 2)/23.; qh = np.full((M, N), np.nan); qh[:, t_] = rkA[:, day_[t_], hr[t_]]; phase = np.argmax(np.stack([np.nan_to_num(np.roll(A, -k, 2)[:, :, :6].sum(2), nan=-1)*-1 for k in range(24)], 2), 2)   # начало самых тихих шести часов
    hl = np.full((M, N), -1); hl[:, t_] = (hr[t_][None]-phase[:, day_[t_]]) % 24
    last = lambda ev: ev & (sumk(np.concatenate([np.zeros((M, 1)), ev[:, :-1]], 1), 24) == 0)
    big = {-1: r <= -2.5*sh, 1: r >= 2.5*sh}; ev = {d: last(ok & big[d] & (do <= -.03)) for d in (-1, 1)}; plain = {d: last(ok & big[d] & (do > -.005)) for d in (-1, 1)}; yr = np.array([Y_(z, t) for t in range(N)]); nok = np.maximum(ok.sum(0), 1); ret = lambda w: np.concatenate([c[:, w:]-c[:, :-w], np.full((M, w), np.nan)], 1); F = {w: np.expm1(ret(w)) for w in (6, 24, 72)}; mk = {w: np.nanmean(np.where(ok, F[w], np.nan), 0) for w in F}
    for d in (-1, 1):
        i, t = np.where(ev[d] & gd[None]); i2, t2 = np.where(plain[d] & gd[None]); RES["ev", d].append((e, i, t))
        base = ok & gd[None]; H = lambda a, b, w: np.bincount(w[a, b], minlength=24)/np.maximum(np.bincount(w[base], minlength=24), 1); wU = np.broadcast_to(hr, (M, N)); hu, hh, pu = H(i, t, wU), H(i, t, hl), H(i2, t2, wU); ph = H(i2, t2, hl); nm = "лонгов" if d < 0 else "шортов"
        print(f"\nВ1 {e} сдача {nm}: {len(i)} случаев. Частота к средней по часам UTC:", " ".join("%d:%.1f" % (k, v) for k, v in enumerate(hu/hu.mean()))); print("   такие же ходы без ухода позиций, UTC:", " ".join("%.1f" % v for v in pu/pu.mean())); print("   сдача по домашним часам (0–5 самые тихие):", " ".join("%.1f" % v for v in hh/hh.mean()), "| без ухода позиций:", " ".join("%.1f" % v for v in ph/ph.mean()))
        # В3 двойники
        rn = np.random.default_rng(3); r24 = c-np.concatenate([np.full((M, 24), np.nan), c[:, :-24]], 1); fut = np.stack([np.roll(ev[d], -k, 1) for k in range(1, 25)]).any(0); q7 = sumk(q, 168)/168; Gs = {}
        for lag_ in (1, 6, 24):
            V = {"оборот": np.log((sumk(q, 3)/3+1)/(q7+1)), "толпа за 6ч": L-np.concatenate([np.full((M, 6), np.nan), L[:, :-6]], 1), "толпа": L, "позиции за 6ч": sumk(do, 6), "покупки": sumk(np.nan_to_num(tb, nan=.5), 6)/6, "размах 6ч": np.log(sumk(np.abs(r), 6)/6/sh), "тихо дома": qh, "надо мной 24ч": r24/s}; D_ = collections.defaultdict(list); W_ = []
            sel = rn.permutation(len(i))[:6000]
            for a, b in zip(i[sel], t[sel]):
                u = b-lag_
                if u < 800: continue
                lo, hi = max(800, u-720), min(N-30, u+720); cand = np.arange(lo, hi); cand = cand[ok[a, cand] & ~fut[a, cand] & (np.abs(r24[a, cand]-r24[a, u]) < .3*s[a, u]) & (np.abs(np.log(s[a, cand]/s[a, u])) < .25) & (np.abs(cand-u) > 30)]
                if len(cand) < 3: continue
                x = rn.choice(cand, 3); W_.append(b//168)
                for k, v in V.items(): D_[k].append(v[a, u]-np.nanmean(v[a, x]))
            print(f"   В3 за {lag_} ч до сдачи против двойников (n {len(W_)}):", "; ".join("%s %+.3f (t %.1f)" % (k, np.nanmean(v), ct(np.nan_to_num(np.array(v)), np.array(W_))) for k, v in D_.items()), flush=True)
        # В4
        P = None; T_ = np.unique(t); tt = T_[(T_ > 760) & (T_ < N-80)]; PP = path(c, q, tb, L, s, np.nan_to_num(r[list(z["names"]).index("BTC")]), tt); ix = {x: k for k, x in enumerate(tt)}; hp = np.array([PP[a, ix[b], 0 if d < 0 else 1] if b in ix else np.nan for a, b in zip(i, t)]); sh_ = np.array([ev[d][:, b].sum()/nok[b] for b in t])
        for lab, grp in (("доля сдавшихся", [("один <2%", sh_ < .02), ("2–15%", (sh_ >= .02) & (sh_ <= .15)), ("все >15%", sh_ > .15)]), ("сгоревшие надежды", [(str(k), hp == k) for k in range(3)]+[("3+", hp >= 3)]), ("дома", [("ночь", qh[i, t] < .25), ("день", qh[i, t] > .6)])):
            for y in sorted(set(yr[t])):
                o = []
                for g_, m in grp:
                    m = m & (yr[t] == y) & np.isfinite(F[72][i, t])
                    if m.sum() < 30: o.append(f"{g_}: мало ({m.sum()})"); continue
                    w = t[m]//24; o.append("%s n %d: 24ч %+.2f%% (к рынку %+.2f, t %.1f), 72ч %+.2f%% (к рынку %+.2f, t %.1f)" % (g_, m.sum(), 100*F[24][i[m], t[m]].mean(), 100*(F[24][i[m], t[m]]-mk[24][t[m]]).mean(), ct(F[24][i[m], t[m]]-mk[24][t[m]], w), 100*F[72][i[m], t[m]].mean(), 100*(F[72][i[m], t[m]]-mk[72][t[m]]).mean(), ct(F[72][i[m], t[m]]-mk[72][t[m]], w)))
                print(f"   В4 {y}, {lab}: "+" | ".join(o))
    # В2
    rg = np.random.default_rng(8); w_n = 1-qh; prm = rg.permutation(M); w_p = (1-qh[prm]); ns = len(SN)
    def nightday(w): a = np.nan_to_num(w); x = np.nan_to_num(r); tot = sumk(a, 24)/24; n_ = sumk(x*a, 24)-tot*sumk(x, 24); g = sumk(np.maximum(x, 0)*a, 24)-tot*sumk(np.maximum(x, 0), 24); l = sumk(np.minimum(x, 0)*a, 24)-tot*sumk(np.minimum(x, 0), 24); return n_/s, g/s, l/s
    FE = {"ночной ход": nightday(w_n), "пустышка, чужой дом": nightday(w_p)}; B = collections.defaultdict(lambda: collections.defaultdict(list)); dq = np.concatenate([raw[:, 3:], np.full((M, 3), np.nan)], 1)-raw
    for t in range(800, N-80, 3):
        if not gd[t]: continue
        S = snap(z, t); g = np.where(ok[:, t] & np.isfinite(S[:, [0, 1, 2, 3, 4, 5, 8]]).all(1) & np.isfinite(qh[:, t]) & np.isfinite(F[24][:, t]))[0]
        if len(g) < 40: continue
        X = np.nan_to_num(np.stack([rkc(S[g, j]) for j in range(ns)]+[rkc(r[g, t-2:t+1].sum(1)), np.ones(len(g))], 1)); Qx = np.linalg.qr(X)[0]; y_ = Y_(z, t); morn = dq[g, t] > .2
        for nm, fs in FE.items():
            for lab, f_ in zip(("весь", "прибыль", "убыток"), fs):
                a = np.nan_to_num(rkc(f_[g, t])); a = a-Qx@(Qx.T@a)
                for w in (6, 24):
                    y = np.clip((F[w][g, t]-mk[w][t])/s[g, t], -6, 6); B[nm, lab, w, "все"][y_, t//168].append((a*(y-y.mean())).sum()/(a**2).sum())
                    if morn.sum() > 15: m = morn; B[nm, lab, w, "дома утро"][y_, t//168].append((a[m]*(y[m]-y[m].mean())).sum()/(a[m]**2).sum())
    for k, v in B.items():
        o = []
        for y in sorted({a for a, _ in v}): m = np.array([np.mean(x) for (a, _), x in v.items() if a == y]); o.append("%d %+.3f (t %.1f)" % (y, m.mean(), m.mean()/m.std(ddof=1)*math.sqrt(len(m))))
        print("   В2", e, *k, "ч:" if 0 else ":", " | ".join(o))
    sys.stdout.flush()
print("конец")
