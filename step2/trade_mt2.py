"""Метроном и приток новичков: Gate с роботом и без него. Кто отстанет от рынка за сутки."""
from slib import *
F = sorted(glob.glob("data/**/mt_*.npz", recursive=True)); D = {}
for f in F:
    z = np.load(f)
    for k in z.files:
        if not k.startswith("f_") and k != "b0": D[k] = z[k].astype(float)
nm = sorted(k for k in D if np.isfinite(D[k][3]).sum() > 24*40 and np.isfinite(D[k][5]).sum() > 24*30); X = np.stack([D[k] for k in nm]); o, h, l, c, q, oi, lsr, qm, by, share = (X[:, j] for j in range(10)); N = c.shape[1]; T0 = ts(2026, 7, 10); print("монет", len(nm), "часов", N, "; оборот сделок к свечам: медиана", )
lc = np.log(c); p = (o+h+l+c)/4; r1 = lc-lag(lc, 1); s7 = np.sqrt(np.maximum(roll(r1**2, 168, "mean"), 1e-9)*24); qc = np.maximum(q-np.nan_to_num(qm), 0); q7 = roll(q, 168, "mean"); age = np.cumsum(np.isfinite(c), 1); b = np.clip(by/np.maximum(qc, 1e-9), 0, 1); b = np.where(np.isfinite(b) & (by > 0), b, .5)
for a in range(0, N, 24*14): z = slice(a, a+24*14); print("  ", day(T0+a*3600), "робот: доля оборота у средней монеты %.0f%%, у верхней четверти %.0f%%" % (100*np.nanmedian(np.nansum(qm[:, z], 1)/np.maximum(np.nansum(q[:, z], 1), 1)), 100*np.nanquantile(np.nansum(qm[:, z], 1)/np.maximum(np.nansum(q[:, z], 1), 1), .75)))
W1, W2 = (np.stack([ledger(p[i], c[i], Q_[i], b[i], oi[i])[7] for i in range(len(nm))]) for Q_ in (q, qc)); ok = np.isfinite(c) & (age >= 24*21) & (q7*24 >= 3e5) & np.isfinite(W1) & np.isfinite(W2); f24 = np.full_like(lc, np.nan); f24[:, :-25] = lc[:, 25:]-lc[:, 1:-24]; S = collections.defaultdict(list)
def sc(w, k, t): m = len(k); return rankdata(rankdata(w[k, t])/m+rankdata(s7[k, t])/m)/m
for t in range(24*24, N-26, 3):
    k = np.where(ok[:, t] & np.isfinite(f24[:, t]))[0]
    if len(k) < 60: continue
    y = f24[k, t]-np.median(f24[k, t]); a, b_ = sc(W1, k, t), sc(W2, k, t); wa, wb = rankdata(W1[k, t])/len(k), rankdata(W2[k, t])/len(k); T = T0+t*3600; per = "робот работает (до 15.11)" if T < ts(2026, 11, 15) else "робота нет (с 01.12)" if T >= ts(2026, 12, 1) else "уход (15–30.11)"
    for lab, u in (("новички как есть", a > .9), ("новички без оборота робота", b_ > .9), ("только в «как есть»", (a > .9) & (b_ <= .9)), ("только в «без робота»", (a <= .9) & (b_ > .9)), ("старожилы как есть", a <= .1), ("старожилы без робота", b_ <= .1), ("только приток, как есть", wa > .9), ("только приток, без робота", wb > .9), ("только размах", rankdata(s7[k, t])/len(k) > .9)):
        for j in np.where(u)[0]: S[per, lab].append((t//24, y[j] < 0, np.expm1(f24[k[j], t])))
for per in dict.fromkeys(x[0] for x in S):
    print("\n==", per)
    for (p_, lab), v in S.items():
        if p_ == per: v = np.array(v, float); print("   %-30s случаев %d, суток %d: хуже рынка в %.1f%% (t %.1f), ход за сутки %+.2f%%, взлётов ≥25%% %.1f%%" % (lab, len(v), len(set(v[:, 0])), 100*v[:, 1].mean(), ct(v[:, 1]-.5, v[:, 0]), 100*v[:, 2].mean(), 100*(v[:, 2] >= .25).mean()))
u = ok & (np.arange(N) < (ts(2026, 11, 15)-T0)//3600); print("\nсвязь притока «как есть» и «без робота», пока он работал: %.3f; после: %.3f" % tuple(np.corrcoef(rankdata(W1[z]), rankdata(W2[z]))[0, 1] for z in (u, ok & ~u))); print("доля вошедших за сутки: как есть %.0f%%, без робота %.0f%%" % (100*np.median(W1[u]), 100*np.median(W2[u])))
