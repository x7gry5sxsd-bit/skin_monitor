"""Общая картина: признаки минуты. ОДНА функция и для истории, и для живой службы."""
import numpy as np
W = (1, 5, 15, 60, 240, 1440, 8640); BACK = 8640; HZ = (1, 5, 15, 60, 240, 1440)
def sl(a, t, w): return a[:, t-w+1:t+1]
def nmean(a, ax=0):
    with np.errstate(all="ignore"): return np.nan_to_num(np.nanmean(a, ax))
def scale(M, t):
    """обычный ход монеты за минуту: по пятиминуткам последних суток"""
    x = M["lc"][:, t-1440:t+1:5]; return np.sqrt(np.maximum(np.mean(np.diff(x, axis=1)**2, 1)/5, 1e-8))
def neighbors(M, t, ok, k=10):
    """10 самых связанных монет по остаткам пятиминуток за трое суток"""
    x = np.diff(M["lc"][:, t-4320:t+1:5], axis=1); x = np.clip(x, -.05, .05); x = x-x[ok].mean(0); x = x-x.mean(1, keepdims=True); x = x/(np.sqrt((x**2).sum(1, keepdims=True))+1e-9); C = x@x.T; C[:, ~ok] = -9; np.fill_diagonal(C, -9); return np.argsort(-C, 1)[:, :k]
def feats(M, t, ok, nb, full=True):
    """→ (имена, матрица всех монет). Только данные минут ≤ t."""
    lc, lh, ll, q = M["lc"], M["lh"], M["ll"], M["q"]; L = lc[:, t]; N = len(L); F = {}; S = scale(M, t); sq = lambda w: S*np.sqrt(w); d1 = np.diff(sl(lc, t, 1441), axis=1); R = {w: L-lc[:, t-w] for w in W}; rk = lambda v: np.where(ok, np.argsort(np.argsort(np.where(ok, v, -np.inf)))-(~ok).sum(), 0)/max(ok.sum(), 1)-.5
    V5 = np.diff(lc[:, t-BACK:t+1:5], axis=1)**2; rv = {15: d1[:, -15:], 60: d1[:, -60:], 240: d1[:, -240:]}; s1 = np.sqrt((d1**2).mean(1)+1e-10); F["А размах"] = np.log(S); F["А ранг"] = rk(S)
    for w in rv: F[f"А {w}/сутки"] = np.log(np.sqrt((rv[w]**2).mean(1)+1e-10)/s1)
    F["А неделя/сутки"] = np.log(np.sqrt(V5.mean(1)/5+1e-10)/S); F["А вчера/сегодня"] = np.log(np.sqrt(V5[:, -576:-288].mean(1)/5+1e-10)/S); F["А шум"] = np.log(s1/S); F["А скачок"] = np.sqrt(V5[:, -288:].max(1)/(V5[:, -288:].sum(1)+1e-10)); hod = np.sqrt(V5[:, -288:-276].mean(1)/5+1e-10); F["А тот же час вчера"] = np.log(hod/S)
    for w in (60, 1440, BACK): h, l = sl(lh, t, w).max(1), sl(ll, t, w).min(1); F[f"А коридор {w}"] = np.log((h-l)/sq(w)+1e-3); F[f"Б место {w}"] = (L-l)/np.maximum(h-l, 1e-6)-.5
    for w in W: F[f"Б ход {w}"] = R[w]/sq(w)
    F["Б полоса"] = np.sign(np.diff(lc[:, t-60:t+1:5], axis=1)).sum(1); q24 = sl(q, t, 1440).mean(1)+1e-9
    for w in (5, 15, 60, 240): F[f"В оборот {w}"] = np.log((sl(q, t, w).mean(1)+.02*q24)/q24)
    F["В сутки/неделя"] = np.log(q24/(sl(q, t, BACK).mean(1)+1e-9)); F["В ранг"] = rk(q24)
    if "oi" in M:
        o = M["oi"]
        for w in (15, 60, 240, 1440): F[f"Д позиции {w}"] = np.clip(o[:, t]-o[:, t-w], -1, 1)
        F["Д позиции/оборот"] = o[:, t]+L-np.log(q24*1440); F["Д ранг"] = rk(np.nan_to_num(F["Д позиции/оборот"], nan=0))
    if "fr" in M: F["Е ставка"] = M["fr"][:, t]*1e3; F["Е ранг"] = rk(np.nan_to_num(M["fr"][:, t]))
    if full:
        for w in (5, 60, 1440): F[f"Г покупки {w}"] = sl(M["tb"], t, w).sum(1)/(sl(q, t, w).sum(1)+1e-9)-.5
        n24 = sl(M["n"], t, 1440).mean(1)+1e-9
        for w in (5, 60): F[f"К число {w}"] = np.log((sl(M["n"], t, w).mean(1)+.02*n24)/n24)
        F["К средний размер"] = np.log((sl(q, t, 60).sum(1)+1)/(sl(M["n"], t, 60).sum(1)+1)/(q24/n24+1e-9)+1e-6); F["К крупность"] = np.log(q24/n24+1)
        F["Д толпа"] = M["lsr"][:, t]; F["Д толпа 240"] = M["lsr"][:, t]-M["lsr"][:, t-240]
    b, e = M["btc"], M["eth"]; one = np.ones(N); hot = lambda u: np.abs(lc[:, u]-lc[:, u-15]) >= 3*S*np.sqrt(15)
    for w in W[:-1]: F[f"Ж BTC {w}"] = one*R[w][b]/sq(w)[b]; F[f"Ж средняя {w}"] = one*nmean(R[w][ok])/nmean(sq(w)[ok])
    F["Ж ETH 15"] = one*R[15][e]/sq(15)[e]
    for w in (5, 60, 1440): F[f"Ж доля растущих {w}"] = one*nmean(R[w][ok] > 0)
    F["Ж BTC размах"] = one*np.log(S[b]); F["Ж BTC 60/сутки"] = one*F["А 60/сутки"][b]; F["Ж рынок 60/сутки"] = one*nmean(F["А 60/сутки"][ok]); F["Ж рынок 15/сутки"] = one*nmean(F["А 15/сутки"][ok]); h0, h1 = nmean(hot(t)[ok]), nmean(hot(t-60)[ok]); F["Ж взорвалось"] = one*h0; F["Ж взрывов больше"] = one*(h0-h1); F["Ж разнобой"] = one*np.log(np.std(R[60][ok]/sq(60)[ok])+1e-3); F["Ж рынок оборот 60"] = one*nmean(F["В оборот 60"][ok])
    for w in (5, 15, 60, 240): z = np.clip(R[w]/sq(w), -8, 8); m = z[nb].mean(1); F[f"З соседи {w}"] = m; F[f"З не дошло {w}"] = m-z
    F["З соседи размах"] = F["А 60/сутки"][nb].mean(1); F["З соседи размах 15"] = F["А 15/сутки"][nb].mean(1); F["З соседи взорвались"] = hot(t)[nb].mean(1); F["З соседи оборот"] = F["В оборот 15"][nb].mean(1); T = M["t0"]+t*60; hr = T % 86400/3600
    F["И час sin"] = one*np.sin(hr*np.pi/12); F["И час cos"] = one*np.cos(hr*np.pi/12); F["И минута"] = one*(T//60 % 60); F["И день"] = one*((T//86400+4) % 7); F["И до выплаты"] = one*(480-T//60 % 480); X = np.stack(list(F.values()), 1).astype(np.float32); return list(F), np.where(np.isfinite(X), X, np.nan), S
def future(M, t, ok, S):
    """исходы: ход, верх, низ, что раньше на ±1 обычный ход, средний ход рынка"""
    lc, lh, ll = M["lc"], M["lh"], M["ll"]; L = lc[:, t]; o = []
    for h in HZ:
        a, b = lh[:, t+1:t+h+1], ll[:, t+1:t+h+1]; k = (S*np.sqrt(h))[:, None]; u, d = a-L[:, None] >= k, b-L[:, None] <= -k; iu = np.where(u.any(1), u.argmax(1), 9999); id_ = np.where(d.any(1), d.argmax(1), 9999); r = lc[:, t+h]-L; o += [r, a.max(1)-L, b.min(1)-L, np.sign(id_-iu).astype(float), np.full(len(L), nmean(np.expm1(r[ok])))]
    return np.stack(o, 1).astype(np.float32)
