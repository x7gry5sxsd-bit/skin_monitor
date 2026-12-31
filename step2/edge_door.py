"""Листинги KRW одной эпохи: признаки до и в первый час, исходы. Итоги не усредняю: строки в файл, правило С1 считается один раз отдельно."""
from edgelib import *
nm, P, W, Q, G2, cf = prep(); lc, ok, s7 = Q["lc"], Q["ok"], Q["s7"]; N = lc.shape[1]; ix = {c: i for i, c in enumerate(nm)}; E = json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt")); lb = lc[ix["BTC"]]; O = []; fr = lambda x: None if not np.isfinite(x) else round(float(x), 5)
first = {c: T0+3600*int(np.where(np.isfinite(lc[i]))[0][0]) for c, i in ix.items()}
for e in E:
    t0 = e["t"]; i = ix.get(e["f"]); h = (t0-T0)//3600                                            # час листинга; решение по часу h−1; вход — открытие часа, где прошёл час
    if i is None or h < 750 or h+175 >= N or T0+(h+170)*3600 > ts(2026, 12, 1): continue
    a = (t0+3600+3599-T0)//3600; t = h-1
    if not (np.isfinite(P["o"][i, a]) and np.isfinite(lc[i, t]) and np.isfinite(lc[i, a+167])): continue
    p0 = P["o"][i, a]; o = {}
    for H in (24, 48, 72, 96, 120, 144, 168):
        x = a+H; r = None
        for q in range(a, a+H):
            if P["h"][i, q] >= p0*1.28: r, x = -.28-.0128, q+1; break
        if r is None: r = 1-P["o"][i, a+H]/p0 if np.isfinite(P["o"][i, a+H]) else 1-P["c"][i, a+H-1]/p0
        o[H] = fr(r+cf[i, min(x, N)]-cf[i, a]-.004)
    k, R, F = cross(P, W, Q, t); p = None
    if R is not None:
        j = np.where(k == i)[0]
        if len(j): p = {h_: fr(lean(R[j], h_)[0]) for h_ in (24, 72, 168)}; sr = fr(rankdata(F[0])[j[0]]/len(k)); nw = fr(W[i, 7, t]); sc = fr((rankdata(rankdata(np.nan_to_num(F[1]))/len(k)+rankdata(F[0])/len(k))/len(k))[j[0]]) if np.isfinite(F[1]).sum() > 30 else None
    m = [np.expm1(lc[ok[:, t], a+H-1]-lc[ok[:, t], a-1]) for H in (96, 168)]; kh = {(u-t0//3600*3600)//3600: (c_, v) for u, c_, v in e["H"]}; us = e["usdt"]; k1 = kh.get(1) or kh.get(0); usd = None
    if us: usd = us[1] if us[0] == "KRW-USDT" else us[1]/math.exp(lb[h+1])
    O.append(dict(c=e["c"], s=e["s"], t=t0, s7=fr(s7[i, t]), s7r=sr if p else None, p=p, новых=nw if p else None, счёт=sc if p else None, шорт=o, рынок={96: [fr(np.nanmedian(m[0])), fr(np.nanmean(m[0]))], 168: [fr(np.nanmedian(m[1])), fr(np.nanmean(m[1]))]}, ход24_до=fr(lc[i, t]-lc[i, t-24]), ход7д_до=fr(lc[i, t]-lc[i, t-168]), рывок=fr(np.nanmax(P["h"][i, h:a])/P["c"][i, t]-1), к_входу=fr(p0/P["c"][i, t]-1), переплата=fr(k1[0]/usd/P["c"][i, h+1]-1) if k1 and usd else None, krw_час_млн=fr((kh.get(0, (0, 0))[1])/usd/1e6) if usd else None, оборот_бн=fr(np.nansum(P["q"][i, h:h+2])/1e6), оборот_до=fr(Q["q7"][i, t]*24/1e6), krw_сутки=[fr(sum(kh.get(24*d+z, (0, 0))[1] for z in range(24))/usd/1e6) for d in range(7)] if usd else None, фандинг=fr(cf[i, min(a+168, N)]-cf[i, a]), макс=fr(np.nanmax(P["h"][i, a:a+168])/p0-1), возраст=fr((t0-first[e["f"]])/86400)))
json.dump({"строки": O, "первый_день": first}, open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/rows.json", "w"), ensure_ascii=False); print("событий", len(O))
