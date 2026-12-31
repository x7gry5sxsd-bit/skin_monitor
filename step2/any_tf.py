"""В панели нашлась акция (HK0700). Ищу остальные не-монеты: выходные без оборота, нет связи с BTC, доля в уверенных ответах."""
from anylib import *
nm, P, W, Q = build(); lc, r1, ok = Q["lc"], Q["r1"], Q["ok"]; N = lc.shape[1]; wd = ((T0//3600+np.arange(N))//24+4) % 7; we = (wd == 0) | (wd == 6); b = np.nan_to_num(r1[nm.index("BTC")]); o = []
for i, n in enumerate(nm):
    v = np.isfinite(r1[i]); 
    if v.sum() < 1000: continue
    if not np.nanmedian(np.abs(r1[i][v & we])) > 0: continue
    f = np.where(v)[0][0]; q = P["q"][i]; ab = np.abs(r1[i]); c = np.corrcoef(r1[i][v], b[v])[0, 1]; o.append((np.nanmean(q[we & v])/np.nanmean(q[~we & v]), np.nanmedian(ab[we & v])/np.nanmedian(ab[~we & v]), c, n, time.strftime("%Y-%m-%d", time.gmtime(T0+3600*f)), int(ok[i].sum())))
o.sort(key=lambda x: x[1]); print("всего", len(o)); [print("%-12s выходные/будни: оборот %.2f, ход %.2f; связь с BTC %.2f; с %s; годных часов %d" % (n, a, m, c, d, k)) for a, m, c, n, d, k in o if m < .75]
