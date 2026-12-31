from best_atoms import *
nm, P, W, Q, G2, cf = setup(); lc, ok, r1, s7 = Q["lc"], Q["ok"], np.nan_to_num(Q["r1"]), Q["s7"]; N = lc.shape[1]; n_ok = ok.sum(0); mk = np.where(n_ok >= 20, (np.clip(r1, -.5, .5)*ok).sum(0)/np.maximum(n_ok, 1), 0); rr = r1-mk[None, :]; rz4 = np.nan_to_num(roll(rr, 4))/(lag(s7, 4)*math.sqrt(4/24)); by = np.where(np.nan_to_num(P["q"]) > 0, Q["b"], np.nan)-.5
lf = ffill(lc); lp = np.log((P["o"]+P["h"]+P["l"]+P["c"])/4); Hm = ffill(np.log(P["h"])); end = (ts(2026, 12, 1)-T0)//3600 if ERA == "new" else N; yy = np.array([time.gmtime(T0+t*3600).tm_year for t in range(N)]); btc = nm.index("BTC"); eth = nm.index("ETH")
def mean_out(d, h):                                                                           # средний рынок с тем же опозданием
    R = np.full(lc.shape, np.nan, np.float32); R[:, :N-h-d-1] = np.expm1(lf[:, h+d+1:]-lp[:, 1+d:N-h])-(cf[:, h+d+2:N+1]-cf[:, 2+d:N-h+1]); R[~ok] = np.nan; return R, np.nanmean(R, 0)
base_ = (rz4 >= 5) & ok; RU = {"Д2": base_ & (by <= 0), "Д1+Д2": base_ & (by <= 0) & (r1 >= math.log(1.09)), "Д1 с покупателями": base_ & (by > 0) & (r1 >= math.log(1.09)), "+9% за час без покупателей, без условия 4 ч": ok & (by <= 0) & (r1 >= math.log(1.09)), "+6% за час без покупателей": base_ & (by <= 0) & (r1 >= math.log(1.06)), "+15% за час без покупателей": base_ & (by <= 0) & (r1 >= math.log(1.15))}
for k in (1, 2, 3): RU[f"подделка: доля покупок {k} ч назад"] = base_ & (lag(by, k) <= 0) & (r1 >= math.log(1.09))
for c in (-.02, -.01, .005, .01): RU[f"порог {c:+.3f}"] = base_ & (by <= c) & (r1 >= math.log(1.09))
OUT = {}
def line(lab, x, t):
    x = np.asarray(x); k = np.isfinite(x); return "%s %+.2f (t %.1f)" % (lab, 100*x[k].mean(), ct(x[k], (t[k]//24).tolist())) if k.sum() > 9 else lab+" мало"
R24 = {d: mean_out(d, 24) for d in (0, 1, 2, 4)}; RH = {h: mean_out(0, h) for h in (4, 12, 48, 72)}
for n_, a in RU.items():
    I, T = dedupe(a[:, 1500:], 24); T = T+1500; v = (T+80 < min(N, end)); I, T = I[v], T[v]; print("\n"+n_, "n", len(I)); 
    for y_ in sorted(set(yy[T]))+["всё"]:
        k = np.ones(len(T), bool) if y_ == "всё" else yy[T] == y_
        if k.sum() < 10: continue
        i, t = I[k], T[k]; R, M = R24[0]; raw = -R[i, t]; hd = -(R[i, t]-M[t]); g = [line("против рынка", hd, t), line("в долларах −0,4%", raw-.004, t), "верно %.0f%%" % (100*np.nanmean(raw > 0)), "худший %+.0f" % (100*np.nanmin(raw))]
        be = -(R[i, t]-(R[btc, t]+R[eth, t])/2); g.append(line("защита BTC+ETH", be, t))
        if n_ in ("Д2", "Д1+Д2"):
            for d in (1, 2, 4): g.append(line(f"вход на {d} ч позже", -(R24[d][0][i, t]-R24[d][1][t]), t))
            for h in (4, 12, 48, 72): g.append(line(f"{h} ч", -(RH[h][0][i, t]-RH[h][1][t]), t))
            for w in (.25, .4, .6): mx = np.array([np.expm1(Hm[a_, b_+2:b_+26].max()-lp[a_, b_+1]) for a_, b_ in zip(i, t)]); g.append(line(f"стоп {int(100*w)}% ({100*(mx >= w).mean():.0f}% стопов)", np.where(mx >= w, -(w+.02), raw)-.004, t))
        print("  ", y_, "n", k.sum(), "|", "; ".join(g))
    if n_ in ("Д2", "Д1+Д2"): OUT[n_] = [[nm[i], int(T0+t*3600), round(float(r1[i, t]), 4), round(float(by[i, t]), 4), round(float(-R24[0][0][i, t]), 4), round(float(R24[0][1][t]), 4)] for i, t in zip(I, T)]
json.dump(OUT, open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/ev.json", "w"), ensure_ascii=False)
