from best_atoms import *
nm, P, W, Q, G2, cf = setup(); lc, ok, r1, s7 = Q["lc"], Q["ok"], np.nan_to_num(Q["r1"]), Q["s7"]; N = lc.shape[1]; n_ok = ok.sum(0); mk = np.where(n_ok >= 20, (np.clip(r1, -.5, .5)*ok).sum(0)/np.maximum(n_ok, 1), 0); rr = r1-mk[None, :]; S = lambda a, k: np.nan_to_num(roll(a, k), nan=0); sg = lambda k: lag(s7, k)*math.sqrt(k/24)
rz1, rz4 = rr/sg(1), S(rr, 4)/sg(4); loi = Q["loi"]; q = np.nan_to_num(P["q"]); q7 = Q["q7"]; lp = np.log((P["o"]+P["h"]+P["l"]+P["c"])/4); lf = ffill(lc); f24 = cf[:, 1:]-np.concatenate([np.zeros((len(nm), 24)), cf[:, 1:-24]], 1); bq = np.nan_to_num(Q["b"])*q; RM = {h: outcomes(P, Q, cf, h) for h in (4, 24, 72)}; mkc = np.cumsum(mk); age = np.cumsum(np.isfinite(lc), 1); btc = nm.index("BTC"); ncnt = ((rz1 >= 5) & ok).sum(0); ndn = ((rz1 <= -5) & ok).sum(0); end = (ts(2026, 12, 1)-T0)//3600 if ERA == "new" else N
Hm = ffill(np.log(P["h"])); Lm = ffill(np.log(P["l"])); O = {}
for name, a in (("вверх1", rz1 >= 5), ("вниз1", rz1 <= -5), ("вниз4", rz4 <= -5), ("вверх4", rz4 >= 5)):
    I, T = dedupe((a & ok)[:, 1500:], 24); T = T+1500; v = (T+75 < min(N, end)) & np.isfinite(RM[72][0][I, T]) & np.isfinite(RM[72][1][T]); I, T = I[v], T[v]; g = lambda A, d=0: A[I, T-d]; f = {}
    f["час"] = T0//3600+T; f["монета"] = I; f["рывок_z"] = g(rz1); f["рывок4_z"] = g(rz4); f["ход1"] = g(r1); f["ход4"] = S(r1, 4)[I, T]; f["ход24_до"] = lc[I, T-1]-lc[I, T-25]; f["ход7д_до"] = lc[I, T-1]-lc[I, T-169]; f["ОИ1"] = g(loi)-g(loi, 1); f["ОИ4"] = g(loi)-g(loi, 4); f["ОИ24_до"] = g(loi, 1)-g(loi, 25)
    f["оборот1"] = np.log((g(q)+1)/(g(q7, 1)+1)); f["оборот24_до"] = np.log((roll(q, 24, "mean")[I, T-1]+1)/(g(q7, 1)+1)); f["размах"] = g(s7, 1); f["толпа"] = np.log(P["lsr"])[I, T]; f["толпа1"] = f["толпа"]-np.log(P["lsr"])[I, T-1]; f["премия"] = g(P["prem"]); f["премия24"] = roll(P["prem"], 24, "mean")[I, T-1]; f["фандинг24"] = g(f24)
    f["закрытие"] = (lc[I, T]-np.log(P["l"][I, T]))/np.maximum(np.log(P["h"][I, T]/P["l"][I, T]), 1e-6); f["покупки"] = np.nan_to_num(Q["b"][I, T], nan=.5)-.5; f["рынок1"] = mk[T]; f["рынок24"] = mkc[T]-mkc[T-24]; f["рынок7д"] = mkc[T]-mkc[T-168]; f["вместе"] = (ncnt if "вверх" in name else ndn)[T]; f["возраст"] = age[I, T]; f["час_суток"] = (T0//3600+T+1) % 24; f["оборот_сутки"] = np.log(q7[I, T-1]*24); f["вошли"] = W[I, 7, T-1]; f["шорты_боль"] = W[I, 1, T-1]; f["лонги_боль"] = W[I, 0, T-1]; f["место60"] = lc[I, T]-np.array([Hm[i, max(0, t-1440):t].max() for i, t in zip(I, T)])
    for h in (4, 24, 72): f[f"R{h}"] = RM[h][0][I, T]; f[f"M{h}"] = RM[h][1][T]
    en = lp[I, T+1]; f["вход_сразу"] = np.expm1(en-lc[I, T])                                    # насколько средняя цена следующего часа отличается от цены сигнала
    for h in (4, 24, 72): f[f"макс{h}"] = np.array([Hm[i, t+2:t+1+h+1].max() for i, t in zip(I, T)])-en; f[f"мин{h}"] = np.array([Lm[i, t+2:t+1+h+1].min() for i, t in zip(I, T)])-en
    # путь по часам против рынка: 1, 2, 3, 6, 12, 24, 48, 72
    for h in (1, 2, 3, 6, 12, 48): f[f"путь{h}"] = lf[I, T+1+h]-en-(mkc[T+1+h]-mkc[T+1])
    for k, v in f.items(): O[f"{name}|{k}"] = np.asarray(v, np.float32) if k not in ("час", "монета") else np.asarray(v, np.int32)
    print(name, len(I), flush=True)
np.savez_compressed(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/ev.npz", имена=np.array(nm), **O)
