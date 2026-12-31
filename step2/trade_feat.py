"""Живая сделка: приборы каждые 15 минут. Всё повёрнуто: плюс — в нашу пользу."""
from tradelib import *
GR = np.arange(3, 285, 3)
def cut(D, k):
    o = Tr(); o.__dict__.update({a: (b[k] if isinstance(b, np.ndarray) and len(b) == D.n else b) for a, b in D.__dict__.items()}); o.mk = {a: b[k] for a, b in D.mk.items()}; o.A = None; o.E = [e for e, z in zip(D.E, k) if z]; o.c = [e for e, z in zip(D.c, k) if z]; o.n = int(k.sum()); return o
def feats(D):
    n, d = D.n, D.d; s = D.s7; L = []; C = D.C5; r5 = np.diff(C, axis=1); r5 = np.concatenate([np.zeros((n, 1)), r5], 1); c2 = np.concatenate([np.zeros((n, 1)), np.cumsum(r5**2, 1)], 1); b6 = (D.cI[:, 289]-D.cI[:, 217])/72+1e-6; b24 = (D.cI[:, 289]-D.cI[:, 1])/288+1e-6; q24 = (D.cQ[:, 288]-D.cQ[:, 0])/288+1; n24 = (D.cN[:, 288]-D.cN[:, 0])/288+.1; H, Lw = np.maximum.accumulate(D.h, 1), np.minimum.accumulate(D.l, 1); up, dn = np.expm1(H), np.expm1(Lw); mae = np.where(d[:, None] < 0, up, -dn); mfe = np.where(d[:, None] < 0, -dn, up)
    for k in GR:
        j = 288+k; p = d*C[:, j-1]; f = {}; f["ход"] = p/s; f["ход %"] = p; f["худшее"] = mae[:, 5*k-1]/s; f["лучшее"] = mfe[:, 5*k-1]/s
        for a in (3, 12, 36): f[f"ход {5*a}м"] = d*(C[:, j-1]-C[:, j-1-a])/s
        f["размах 1ч"] = np.log(np.sqrt((c2[:, j]-c2[:, j-12])*24+1e-8)/s); f["размах 6ч"] = np.log(np.sqrt((c2[:, j]-c2[:, j-72])*4+1e-8)/s); f["время"] = np.full(n, k/12); f["размах недели"] = s; f["ход суток до входа"] = d*D.r[:, 2]/s; NPR = len(f)
        for a in (3, 12, 36): f[f"приток {5*a}м"] = np.log((D.cI[:, j+1]-D.cI[:, j+1-a])/a/(b6 if a < 36 else b24)+.01); f[f"напор {5*a}м"] = d*((D.cB[:, j]-D.cB[:, j-a])/np.maximum(D.cQ[:, j]-D.cQ[:, j-a], 1e-9)-.5); f[f"позиции {5*a}м"] = D.oi[:, j]-D.oi[:, j-a]
        f["позиции с входа"] = D.oi[:, j]; f["напор с входа"] = d*((D.cB[:, j]-D.cB[:, 288])/np.maximum(D.cQ[:, j]-D.cQ[:, 288], 1e-9)-.5); f["приток до входа"] = np.log(b24); f["толпа сдвиг"] = d*(D.ls[:, j]-D.ls[:, 288]); f["толпа"] = d*D.ls[:, j]; f["толпа 1ч"] = d*(D.ls[:, j]-D.ls[:, j-12]); f["крупные сдвиг"] = d*(D.top[:, j]-D.top[:, 288]); f["рыночные"] = d*D.tk[:, j]
        pm = (D.cP[:, j]-D.cP[:, j-12])/12 if k >= 12 else (D.cP[:, j]-D.cP[:, 288])/k; f["премия"] = d*pm; f["премия сдвиг"] = d*(pm-(D.cP[:, 291]-D.cP[:, 288])/3); f["премия суток"] = d*D.prem; f["оборот 1ч"] = np.log((D.cQ[:, j]-D.cQ[:, j-12])/12/q24+.01); f["сделок 1ч"] = np.log((D.cN[:, j]-D.cN[:, j-12])/12/n24+.01)
        for c in ("BTC", "ETH"):
            x = D.mk[c]
            for a in (3, 12): f[f"{c} {5*a}м"] = 100*d*(x[:, j]-x[:, j-a])
            f[f"{c} с входа"] = 100*d*(x[:, j]-x[:, 288])
        for a, lab in enumerate(("боль лонгов", "боль шортов", "заперты лонги", "заперты шорты", "вход лонгов", "вход шортов", "перевес нетерп", "вошли за сутки")): f[lab] = D.W[:, a]
        f["счёт"] = D.sc; f["ход недели"] = d*D.r[:, 3]; f["оборот млн"] = np.log(D.qd+.1); L.append(np.stack(list(f.values()), 1).astype(np.float32))
    X = np.stack(L, 1); X[~np.isfinite(X)] = np.nan; return X, list(f), NPR
def target(D):
    P = path(D); e = P[:, 1441][:, None]; T = 5*GR+1; p = P[:, T]; y = np.clip((e-p)/(1+D.d[:, None]*p), -.6, .6); a = np.stack([(np.expm1(D.h[:, t:t+60]).max(1) if False else np.where(D.d < 0, np.expm1(D.h[:, t:t+60].max(1)), -np.expm1(D.l[:, t:t+60].min(1)))) for t in T], 1); q = np.where(D.d[:, None] < 0, (1+a)/(1+D.d[:, None]*p)-1, 1-(1-a)/(1+D.d[:, None]*p)); return y.astype(np.float32), (q >= .10).astype(np.int8)
def hour1(D):
    P = path(D); T = 5*GR+1; p = P[:, T]; e = P[:, np.minimum(T+60, 1441)]; return ((e-p)/(1+D.d[:, None]*p)).reshape(-1)
