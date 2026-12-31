"""Первый шаг бури: признаки. ОДНА функция для истории (Binance) и для живой службы. Всё повёрнуто по ходу шага: плюс — туда же."""
import numpy as np
TAU = (0, 5, 15, 30, 60, 180); H = (1, 5, 15)
def scale(lc, j): x = lc[j-1440:j+1:5]; return float(np.sqrt(max(np.nanmean(np.diff(x)**2)/5, 1e-8)))
def lead(a): return float(a) if np.isfinite(a) else np.nan
def share(b, s, d): v = b+s; return d*(b-s)/v if v > 0 else np.nan
def pre(A, M, a, s, d, S, mk, mem):
    """ДО: A — секунды {p (лог середины), b, s, n, x}, M — минуты монеты {lc, lh, ll, q, oi, lsr, fr}, a — начало шага, s — момент шага"""
    j = a//60-1+M["off"]; L = A["p"][a]; F = {}; lc = M["lc"]; k15 = S*np.sqrt(15); q24 = np.nanmean(M["q"][j-1439:j+1])+1e-9
    for w in (5, 15, 60, 240, 1440): F[f"П ход {w}"] = d*(L-lc[j-w])/(S*np.sqrt(w))
    d1 = np.diff(lc[j-1440:j+1])
    for w in (15, 60, 240): F[f"П размах {w}"] = np.log(np.sqrt(np.mean(d1[-w:]**2)+1e-10)/S)
    F["П S"] = np.log(S)
    for w in (5, 60): F[f"П оборот {w}"] = np.log((np.mean(M["q"][j-w+1:j+1])+.02*q24)/q24)
    F["П оборот сутки"] = np.log(q24*1440+1)
    for w in (60, 240, 1440):
        h, l = np.max(M["lh"][j-w+1:j+1]), np.min(M["ll"][j-w+1:j+1]); F[f"П впереди {w}"] = (h-L if d > 0 else L-l)/k15; F[f"П позади {w}"] = (L-l if d > 0 else h-L)/k15
    px = np.exp(L); g = 10**np.floor(np.log10(px))/20; r = np.ceil(px/g+1e-9)*g if d > 0 else max(np.floor(px/g-1e-9)*g, g*1e-3); F["П круглое"] = abs(np.log(r/px))/k15
    for w in (60, 300, 900):
        i = max(a-w, 0); F[f"П поток {w}"] = share(A["b"][i:a].sum(), A["s"][i:a].sum(), d); F[f"П ход {w}с"] = d*(L-A["p"][i])/(S*np.sqrt(w/60))
    x = A["p"][max(a-300, 0):a+1:10]; F["П тишина"] = np.log(np.sqrt(np.mean(np.diff(x)**2)*6+1e-10)/S) if len(x) > 5 else np.nan
    o = M["oi"]
    for w in (60, 240, 1440): F[f"П позиции {w}"] = lead(o[j]-o[j-w])
    u = np.diff(o[j-1440:j+1:5]); u = np.where(np.isfinite(u) & (u > 0), u, 0); F["П застрявшие"] = d*(L-(u*lc[j-1435:j+1:5]).sum()/u.sum())/(S*np.sqrt(1440)) if u.sum() > 0 else np.nan
    F["П фандинг"] = d*lead(M["fr"][j])*1e3; F["П |фандинг|"] = abs(lead(M["fr"][j]))*1e3; F["Т толпа"] = d*lead(M["lsr"][j]) if "lsr" in M else np.nan
    F["П сторона"] = d; F["П было"], F["П прежние"] = mem
    for k in ("рынок 5", "рынок 60", "BTC 900", "BTC 14400"): F["П "+k] = d*mk[k]
    hr = mk["час"]; F["П час sin"] = np.sin(hr*np.pi/12); F["П час cos"] = np.cos(hr*np.pi/12); F["П минута"] = (hr % 1)*60
    return F
def step(A, M, a, s, d, S, B):
    """ШАГ: от начала a до момента s"""
    j = a//60-1+M["off"]; P = A["p"]; w = slice(a+1, s+1); mv = max(d*(P[s]-P[a]), 1e-9); r = d*np.diff(P[a:s+1]); b, q = A["b"][w].sum(), A["s"][w].sum(); us = (np.nanmean(M["q"][j-1439:j+1])+1e-9)/60; F = {}
    F["Ш сила"] = mv/S; F["Ш ход"] = mv*100; F["Ш длится"] = s-a; F["Ш рывок"] = r.max()/mv; F["Ш последние 5с"] = d*(P[s]-P[max(s-5, a)])/mv; F["Ш последние 15с"] = d*(P[s]-P[max(s-15, a)])/mv
    F["Ш поток"] = share(b, q, d); F["Ш поток 5с"] = share(A["b"][s-4:s+1].sum(), A["s"][s-4:s+1].sum(), d); F["Ш деньги"] = np.log((b+q)/us/60+1e-3); F["Ш деньги/с"] = np.log((b+q)/us/max(s-a, 1)+1e-3); F["Ш цена денег"] = np.log(mv/S)-np.log((b+q)/us/60+1e-3)
    n = A["n"][w].sum(); n1 = A["n"][max(a-900, 0):a].mean()+1e-3; F["Ш сделок"] = np.log(n/max(s-a, 1)/n1+1e-3); F["Ш крупная"] = A["x"][w].max()/(b+q+1e-9); F["Ш средняя сделка"] = np.log((b+q)/max(n, 1)+1); c = d*P[a:s+1]; F["Ш откат внутри"] = float((np.maximum.accumulate(c)-c).max()/mv)
    for k in ("btc", "eth"): F[f"Ш {k} 60"] = d*(B[k][s]-B[k][s-60])/B[k+"S"] if k in B else np.nan
    F["Ш btc 5"] = d*(B["btc"][s]-B["btc"][s-5])/B["btcS"] if "btc" in B else np.nan
    return F
def after(A, M, a, s, t, d, S, B):
    """ПОСЛЕ: первые t секунд после шага"""
    P = A["p"]; w = slice(s+1, s+t+1); c = d*(P[s:s+t+1]-P[s]); mv = max(d*(P[s]-P[a]), 1e-9); b, q = A["b"][w].sum(), A["s"][w].sum(); b0 = A["b"][a+1:s+1].sum()+A["s"][a+1:s+1].sum(); F = {}
    F["Я ход"] = c[-1]/mv; F["Я ход S"] = c[-1]/S; F["Я лучшее"] = c.max()/mv; F["Я худшее"] = c.min()/mv; F["Я поток"] = share(b, q, d); F["Я деньги"] = np.log(((b+q)/t+1e-3)/(b0/max(s-a, 1)+1e-3)); k = max(t//3, 1); F["Я поток в конце"] = share(A["b"][s+t-k+1:s+t+1].sum(), A["s"][s+t-k+1:s+t+1].sum(), d); F["Я ход в конце"] = (c[-1]-c[-1-k])/mv; F["Я btc"] = d*(B["btc"][s+t]-B["btc"][s])/B["btcS"] if "btc" in B else np.nan; F["Я крупная"] = A["x"][w].max()/(b+q+1e-9)
    return F
def find(P, n60, Sm, first=960, last=None, cool=900, k=3., lo=.004):
    """секунды шагов: (s, d, a). Sm — обычный ход по секундам (от закрытых минут)"""
    r = P[60:]-P[:-60]; ok = (np.abs(r) >= np.maximum(k*Sm[60:], lo)) & (n60[60:] >= 10); o = []; nxt = first
    for i in np.where(ok)[0]+60:
        if i < nxt or (last and i > last): continue
        d = 1 if r[i-60] > 0 else -1; x = d*P[i-60:i+1]; a = i-int(np.argmin(x[::-1])); a = min(a, i-1); o.append((int(i), d, a)); nxt = i+cool
    return o
