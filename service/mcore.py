"""Волна, откат и признаки-изменения. Тот же расчёт, что на истории (step2/mom_ev.py): живая запись и проверка обязаны видеть одно и то же."""
import math, warnings; import numpy as np; warnings.simplefilter("ignore")
W, RM, SM, LIM = 120, .04, 3., 240; lg = lambda x: math.log(max(x, 1e-9))
def wave(h, l, c, t, sg):
    """волны, живые на минуте t: [(крайняя точка, начало, сторона, размер)]. Вверх: низ раньше верха, вниз — зеркально"""
    o = []; a = t-W
    if a < 0 or not np.isfinite(c[t]): return o
    for d in (1, -1):
        x = h[a:t+1] if d > 0 else -l[a:t+1]; x = np.where(np.isfinite(x), x, -1e18); e = a+len(x)-1-int(np.argmax(x[::-1])); y = l[a:e+1] if d > 0 else -h[a:e+1]; y = np.where(np.isfinite(y), y, 1e18); b = a+len(y)-1-int(np.argmin(y[::-1])); R = x[e-a]-y[b-a]
        if b < e and R >= RM and R >= SM*sg and np.isfinite(R) and R < 10: o.append((e, b, d, float(R)))
    return o
def stage(c, t, e, d, R, h, l):
    """что сейчас: «ещё идёт», «откат» (четверть волны назад) или «между»"""
    x, ev = d*c[t], (h[e] if d > 0 else -l[e]); return "идёт" if e == t and x >= ev-.1*R else "откат" if e != t and x <= ev-.25*R else "между"
def feat(X, mk, btc, br, m, G, dep, t, e, b, d, R, sg):
    """X: верх, низ, закрытие (логарифмы), оборот, число сделок, покупки по рынку — по минутам; m: позиции, толпа, крупные по 5 минут; G: строки Gate по 5 минут; dep(j, a, z): средняя глубина ±1%"""
    h, l, c, q, n, bq = X; N = len(c); N5 = N//5; q, n, bq = np.nan_to_num(q), np.nan_to_num(n), np.nan_to_num(bq); F = {}; ms = lambda v, a, z: float(np.nansum(v[max(a, 0):max(z, 0)]))
    def at(k):
        if np.isfinite(c[k]): return c[k]
        u = c[max(0, k-5):k+1]; u = u[np.isfinite(u)]; return u[-1] if len(u) else np.nan
    hb = bool(np.isfinite(X[5][max(0, e-40):t+1]).any()); bs = lambda a, z: (ms(bq, a, z)/max(ms(q, a, z), 1)-.5)*d if hb and ms(q, a, z) > 0 else np.nan
    vm = lambda a, z: ms(q, a, z)/max(z-a, 1)+1; rt = lambda a, z: d*(at(z)-at(a)); E = e+1; dur = e-b; t1 = t+1; pb = t-e
    F["волна/обычный час"] = R/max(sg, 1e-6); F["волна, мин"] = lg(dur+1); F["доля последних 10 мин в волне"] = rt(e-10, e)/R; F["ускорение: 10 мин против прошлых 20"] = (rt(e-10, e)/10-rt(e-30, e-10)/20)*10/R; F["скорость отката к волне"] = lg(.25*R/max(pb, 1))-lg(R/max(dur, 1)); F["минут от крайней точки"] = lg(pb+1)
    F["оборот: 5 мин у точки против прошлых 30"] = lg(vm(E-5, E))-lg(vm(E-35, E-5)); F["оборот: 15 мин против часа до"] = lg(vm(E-15, E))-lg(vm(E-75, E-15)); F["оборот против суток назад"] = lg(vm(E-30, E))-lg(vm(E-30-1440, E-1440)) if E-1470 >= 0 and ms(q, E-1470, E-1440) > 0 else np.nan
    F["оборот отката против волны"] = lg(vm(E, t1))-lg(vm(E-10, E)) if pb > 0 else np.nan; im = lambda a, z: lg(abs(rt(a, z-1))+1e-4)-.5*lg(ms(q, a, z)+1)
    F["усилие и результат: 10 мин против прошлых 30"] = im(E-10, E)-im(E-40, E-10); F["оборот растёт, цена нет"] = (lg(vm(E-10, E))-lg(vm(E-30, E-10)))-(lg(max(rt(e-10, e)/10, 1e-6))-lg(max(rt(e-30, e-10)/20, 1e-6)))
    F["покупки по ходу: 10 мин против прошлых 30"] = bs(E-10, E)-bs(E-40, E-10); F["покупки по ходу: 3 мин против прошлых 15"] = bs(E-3, E)-bs(E-18, E-3); F["покупки по ходу у точки"] = bs(E-5, E); F["покупки в откате против волны"] = bs(E, t1)-bs(E-10, E) if pb > 0 else np.nan
    F["крупность сделок: 10 мин против прошлых 30"] = lg((ms(q, E-10, E)+1)/(ms(n, E-10, E)+1))-lg((ms(q, E-40, E-10)+1)/(ms(n, E-40, E-10)+1)) if np.isfinite(X[4][max(0, E-10):E]).any() else np.nan
    hh = (h if d > 0 else -l)[max(e-20, 0):E]; F["новых крайних точек за 20 мин"] = float((hh[1:] >= np.fmax.accumulate(hh)[:-1]).sum()) if len(hh) > 1 else np.nan; rn = h[e]-l[e]; F["хвост у точки"] = (d*((h if d > 0 else l)[e]-c[e]))/max(rn, 1e-6)
    F["рынок по ходу: 10 мин"] = d*(mk[e]-mk[max(e-10, 0)])/max(sg, 1e-6); F["рынок сломался: откат против 10 мин до"] = d*((mk[t]-mk[e])/max(pb, 1)*10-(mk[e]-mk[max(e-10, 0)]))/max(sg, 1e-6); F["рынок за волну/волна"] = d*(mk[e]-mk[b])/R; F["биткоин: 5 мин против прошлых 15"] = d*((btc[t]-btc[max(t-5, 0)])*3-(btc[max(t-5, 0)]-btc[max(t-20, 0)]))/max(sg, 1e-6); F["доля растущих: сейчас против 15 мин назад"] = d*(br[t]-br[max(t-15, 0)])
    k5 = E//5; kt = t1//5; kb = b//5
    if m is not None:
        o = np.log(np.where(m[0] > 0, m[0], np.nan)); L, TP = np.log(m[1]), np.log(m[2]); g = lambda v, a, z: (v[z]-v[a]) if 0 <= a < N5 and 0 <= z < N5 else np.nan
        F["позиции за волну"] = g(o, kb, k5); F["позиции: 10 мин против прошлых 20"] = g(o, k5-2, k5)-g(o, k5-6, k5-2)/2; F["позиции в откате"] = g(o, k5, kt) if kt > k5 else np.nan; F["позиции против суток назад"] = g(o, k5-288, k5); F["толпа по ходу за волну"] = d*g(L, kb, k5); F["толпа по ходу: 15 мин против прошлых 30"] = d*(g(L, k5-3, k5)-g(L, k5-9, k5-3)/2); F["толпа в откате"] = d*g(L, k5, kt) if kt > k5 else np.nan; F["крупные по ходу: 15 мин против прошлых 30"] = d*(g(TP, k5-3, k5)-g(TP, k5-9, k5-3)/2); F["крупные против толпы за волну"] = d*(g(TP, kb, k5)-g(L, kb, k5))
    if G is not None:
        fo, ag = (1, 0) if d > 0 else (0, 1); w = lambda v, a, z: float(np.nansum(G[v][max(a, 0):max(z, 0)])) if z > a and np.isfinite(G[2][max(a, 0):max(z, 0)]).any() else np.nan; oi = np.nanmedian(G[2][max(k5-12, 0):k5]) if k5 > 0 else np.nan
        F["ликвидации по ходу: 10 мин к позициям"] = lg(w(fo, k5-2, k5)/oi+1e-6) if oi > 0 else np.nan; F["ликвидации по ходу: 10 мин против прошлых 20"] = lg(w(fo, k5-2, k5)/2+50)-lg(w(fo, k5-6, k5-2)/4+50); F["ликвидации против хода в откате"] = lg(w(ag, k5, kt)/oi+1e-6) if oi > 0 and kt > k5 else np.nan; U = np.log(np.maximum(G[7]+G[8], 1)); F["люди Gate: 15 мин против прошлых 30"] = (U[k5-1]-U[k5-4])-(U[k5-4]-U[k5-10])/2 if k5 >= 10 else np.nan; u = np.log(np.maximum(G[7], 1)/np.maximum(G[8], 1)); F["люди Gate по ходу: 15 мин"] = d*(u[k5-1]-u[k5-4]) if k5 >= 4 else np.nan
    if dep is not None:
        i1, i2 = (0, 1) if d > 0 else (1, 0); f1, f2, g1, g2 = dep(i1, t-3, t1), dep(i1, e-40, e-10), dep(i2, t-3, t1), dep(i2, e-40, e-10); F["стена впереди: сейчас против 30 мин назад"] = lg(f1/f2) if f1 > 0 and f2 > 0 else np.nan; F["опора сзади: сейчас против 30 мин назад"] = lg(g1/g2) if g1 > 0 and g2 > 0 else np.nan; F["стакан: перевес сейчас минус было"] = lg(f1/g1)-lg(f2/g2) if min(f1, f2, g1, g2) > 0 else np.nan; e1, e2 = dep(i1, e-3, E), dep(i2, e-3, E); F["стакан у точки: перевес минус было"] = lg(e1/e2)-lg(f2/g2) if min(e1, e2, f2, g2) > 0 else np.nan
    return F
