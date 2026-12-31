"""Взлёты со всеми признаками и дорогой цены, два слоя оборота. Правила — PREREG_RISE.md."""
from best_atoms import *
nm, P, W, Q, G2, cf = setup(); lc, r1, s7, q7 = Q["lc"], np.nan_to_num(Q["r1"]), Q["s7"], Q["q7"]; N = lc.shape[1]; ix = {c: i for i, c in enumerate(nm)}
ok5 = Q["ok"]; ag = np.cumsum(np.isfinite(P["c"]), 1); ok1 = (q7*24 >= 1e6) & (q7*24 < 5e6) & (ag >= 720) & np.isfinite(P["c"])
for n_ in NON+["BTCDOM", "USDC"]:
    if n_ in ix: ok1[ix[n_]] = False
for x in json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt")):
    i = ix.get(x["f"]); h = (x["t"]-T0)//3600
    if i is not None and -200 < h < N+200: ok1[i, max(0, h-168):max(0, h+168)] = False
fin = np.isfinite(lc); last = np.where(fin.any(1), N-1-fin[:, ::-1].argmax(1), 0)
for i in range(len(nm)):
    if N-1-last[i] >= 48: ok1[i, max(0, last[i]-336):] = False
if ERA == "new":                                                                                                   # декабрь: фандинг из Gate (архив месяца ещё не вышел)
    h0 = (ts(2026, 12, 1)-T0)//3600; F_ = np.zeros((len(nm), N))
    def fz(i):
        c = nm[i]; c = c if get(f"{G}/futures/usdt/contracts/{c}_USDT") else c.replace("1000000", "").replace("1000", "").replace("1M", ""); return i, get(f"{G}/futures/usdt/funding_rate", contract=f"{c}_USDT", limit=1000, **{"from": ts(2026, 12, 1), "to": ts(2026, 12, 31)}) or []
    k_ = 0; nov = np.abs(cf[:, min(h0+300, N)]-cf[:, h0]).max(); print("фандинг декабря в архиве:", nov)
    if nov == 0:
        for r in pmap(fz, range(len(nm)), 8):
            for x in (r[1] if r else []):
                j = (int(x["t"])-T0)//3600
                if h0 <= j < N: F_[r[0], j] += float(x["r"]); k_ += 1
        cf[:, 1:] += np.cumsum(F_, 1)
    print("выплат декабря", k_)
n_ok = ok5.sum(0); mk = np.where(n_ok >= 20, (np.clip(r1, -.5, .5)*ok5).sum(0)/np.maximum(n_ok, 1), 0); rr = r1-mk[None, :]; sg4 = lag(s7, 4)*math.sqrt(4/24); rz4 = np.nan_to_num(roll(rr, 4))/sg4; by = np.where(np.nan_to_num(P["q"]) > 0, Q["b"], np.nan)-.5
RO = {h: outcomes(P, Q, cf, h) for h in (1, 4, 24, 48, 72)}; Q1 = dict(Q, ok=ok1); RL = {h: outcomes(P, Q1, cf, h)[0] for h in (1, 4, 24, 48, 72)}; lf = ffill(lc); lp = np.log((P["o"]+P["h"]+P["l"]+P["c"])/4); Hm, Lm = ffill(np.log(P["h"])), ffill(np.log(P["l"])); q = np.nan_to_num(P["q"]); loi = Q["loi"]; f24 = cf[:, 1:]-np.concatenate([np.zeros((len(nm), 24)), cf[:, 1:-24]], 1); m24 = np.convolve(mk, np.ones(24), "full")[:N]
btc, eth = ix["BTC"], ix["ETH"]; b24 = roll(np.nan_to_num(Q["b"])*q, 24)/np.maximum(roll(q, 24), 1)-.5; up5 = np.nan_to_num(rz4) >= 5
E = []; J = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 4)
for lay, ok, R in (("5", ok5, {h: RO[h][0] for h in RO}), ("1", ok1, RL)):
    I, T = np.where((np.abs(np.nan_to_num(rz4)) >= 5) & ok & (np.abs(r1) >= math.log(1.03)) & (np.sign(r1) == np.sign(np.nan_to_num(rz4))))
    for i, t in zip(I, T):
        if t < 1000 or t+26 >= N: continue
        d = lambda k: loi[i, t]-loi[i, t-k]; g = lambda k: lc[i, t]-lc[i, t-k]
        e = dict(c=nm[i], h=int(T0//3600+t), L=lay, r1=r1[i, t], b=by[i, t], z=rz4[i, t], s7=s7[i, t], vh=q[i, t]/max(q7[i, t-1], 1), q=q7[i, t]*24, o1=d(1), o4=d(4), o24=d(24), нов=W[i, 7, t], зш=W[i, 3, t], зл=W[i, 2, t], бш=W[i, 1, t], f=f24[i, t], пр=P["prem"][i, t], пр0=np.nanmean(P["prem"][i, t-24:t]) if np.isfinite(P["prem"][i, t-24:t]).any() else np.nan, тол=np.log(P["lsr"][i, t]) if P["lsr"][i, t] > 0 else np.nan,
                 д24=g(24), д72=g(72), д168=g(168), age=ag[i, t]/24, m24=m24[t], k7=int(up5[i, max(0, t-168):t-3].sum()), b24=b24[i, t], b1=by[i, t-1], b4=np.nansum((by[i, t-3:t+1]+.5)*q[i, t-3:t+1])/max(q[i, t-3:t+1].sum(), 1)-.5, r1p=r1[i, t-1], хв=(np.log(P["h"][i, t])-lc[i, t]), мх=int(q[i, t] < q[i, t-3:t].max()),
                 M24=RO[24][1][t], M72=RO[72][1][t], be=(RO[24][0][btc, t]+RO[24][0][eth, t])/2, mx=np.expm1(Hm[i, t+2:t+26].max()-lp[i, t+1]), mn=np.expm1(Lm[i, t+2:t+26].min()-lp[i, t+1]), **{f"R{h}": R[h][i, t] for h in R})
        e = {k: v if isinstance(v, (str, int)) else J(v) for k, v in e.items()}
        if abs(r1[i, t]) >= math.log(1.06): e["C"] = [J(x) for x in np.expm1(lf[i, t+1:t+50]-lp[i, t+1])]; e["H"] = [J(x) for x in np.expm1(Hm[i, t+1:t+50]-lp[i, t+1])]; e["P"] = [J(x) for x in (cf[i, t+2:t+51]-cf[i, t+2])]
        E.append(e)
print("событий-часов", len(E)); json.dump(E, gzip.open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/ev.json.gz", "wt"), ensure_ascii=False)
# Родственники
yy = np.array([time.gmtime(T0+t*3600).tm_year+(time.gmtime(T0+t*3600).tm_mon == 12)*.5*(ERA == "new" and t >= (ts(2026, 12, 1)-T0)//3600) for t in range(N)]); r24, r4 = roll(r1, 24), roll(r1, 4); s1 = lag(s7, 1)/math.sqrt(24); vh = q/np.maximum(lag(q7, 1), 1); mx1 = np.max(np.stack([lag(r1, k) if k else r1 for k in range(24)]), 0)
for lay, ok in (("5", ok5), ("1", ok1)):
    RR = RO[24][0] if lay == "5" else RL[24]; M = RO[24][1]; rise = up5 & ok & (by <= 0) & (r1 >= math.log(1.09)); past = np.zeros_like(rise); Rb = lf-np.concatenate([np.full((len(nm), 25), np.nan), lp[:, :-25]], 1) if False else None; ent = np.full(lc.shape, np.nan); ent[:, 24:] = lp[:, :-24]; past[:, 25:] = rise[:, :-25]
    A = {"Р1 впитали продажи, вверх": (1, ok & (vh >= 5) & (by <= -.08) & (np.abs(rr) <= s1)), "Р2 спот покупает, фьючерс продаёт, вверх": (1, ok & (P["prem"] <= -.005) & (r4 >= 0)), "Р3 после падения находки, вверх": (1, past & ok & (lc-ent <= math.log(.85))), "Р4 взлёт с покупателями и ОИ +10%, вверх": (1, up5 & ok & (np.nan_to_num(roll((np.nan_to_num(by)+.5)*q, 4)/np.maximum(roll(q, 4), 1)) >= .55) & (loi-lag(loi, 4) >= math.log(1.1))),
         "Р5 медленный взлёт без покупателей, вниз": (-1, ok & (np.nan_to_num(roll(rr, 24))/lag(s7, 24) >= 4) & (b24 <= -.015) & (mx1 < math.log(1.09))), "Р6 взлёт без покупателей, оборот затухает, вниз": (-1, rise & (q < np.max(np.stack([lag(q, k) for k in (1, 2, 3)]), 0))), "Р6 контроль: оборот на максимуме, вниз": (-1, rise & (q >= np.max(np.stack([lag(q, k) for k in (1, 2, 3)]), 0))), "Р1 контроль: впитали покупки, вниз": (-1, ok & (vh >= 5) & (by >= .08) & (np.abs(rr) <= s1))}
    for n_, (s, a) in A.items():
        I, T = dedupe(a[:, 1000:], 24); T = T+1000; v = T+26 < N; I, T = I[v], T[v]; x = RR[I, T]; 
        for y_ in sorted(set(yy[T])):
            k = (yy[T] == y_) & np.isfinite(x) & np.isfinite(M[T])
            if k.sum() < 8: continue
            raw = s*x[k]-.004; hd = s*(x[k]-M[T[k]])-.008; g = (T[k]//24).tolist(); print("РОД|%s|%s|%s|n %d|в долларах %+.2f (t %.1f)|с защитой %+.2f (t %.1f)|верно %.0f|худший %+.0f|сумма %.4f %.4f" % (n_, lay, y_, k.sum(), 100*raw.mean(), ct(raw, g), 100*hd.mean(), ct(hd, g), 100*(raw > -.004).mean(), 100*raw.min(), raw.sum(), hd.sum()))
