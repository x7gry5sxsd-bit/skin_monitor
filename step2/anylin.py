"""Л9 и Л10: один размах, стороны отдельно, доллары, простая мерка."""
from anylib import *
LN = ["размах", "вошли за сутки", "ОИ к обороту", "заперты лонги", "заперты шорты", "лонги в убытке", "шорты в убытке", "толпа", "ход 24ч", "ход 7д", "ход 30д", "ОИ 24ч", "место 30д", "размах сутки/неделя"]
def rankm(D):
    """ранги 0…1 среди обычных монет момента; нет данных — середина"""
    I, T, X = D["I"], D["T"], D["X"]; o = np.full((len(I), len(LN)), .5, np.float32); od = np.argsort(T, kind="stable"); cut = np.where(np.diff(T[od]))[0]+1
    for j in np.split(od, cut):
        for q, n_ in enumerate(LN):
            v = X[j, D["names"].index(n_)].astype(float)
            if n_ in ("ход 24ч", "ход 7д", "ход 30д", "ОИ 24ч"): v = v*(D["w"][j] if n_ != "ОИ 24ч" else 1)          # бот считает ходы в процентах
            k = np.isfinite(v)
            if k.sum() >= 30: o[j[k], q] = rankdata(v[k])/k.sum()
    return o-.5
def lp(B, h, R): c = B[str(h)]; return 1/(1+np.exp(-(c["b"]+R@np.array(c["w"]))))
def dayd(a, b, T, h, k1, k2):
    g = T//BLK[h]; d = [a[k1 & (g == z)].mean()-b[k2 & (g == z)].mean() for z in np.intersect1d(np.unique(g[k1]), np.unique(g[k2]))]; return 100*np.mean(d), tt(np.array(d))
def report(nm_, p, D, h, k, th):
    """p — вероятность «сильнее рынка»; th — пороги уверенности 20% и 5%"""
    Z, Y, T = D["Z"][h], D["Y"][h], D["T"]; fin = np.isfinite(Z) & k; hit = ((p > .5) == (Z > 0)).astype(float); u = abs(p-.5); sz = D["X"][:, D["names"].index("размах")]; rs = np.full(len(T), np.nan); od = np.argsort(T, kind="stable")
    for j in np.split(od, np.where(np.diff(T[od]))[0]+1): rs[j] = rankdata(sz[j])/len(j)-.5
    hs = ((rs < 0) == (Z > 0)).astype(float)
    print(" %s, %d ч: все %s" % (nm_, h, sho(acc(p, Z, T, h, k))))
    for q, z in ((20, th[0]), (5, th[1])):
        a = fin & (u >= z)
        if a.sum() < 60: print("     верхние %d%%: мало" % q); continue
        cut = np.quantile(np.abs(rs[fin]), 1-a.sum()/fin.sum()); b = fin & (np.abs(rs) >= cut); d, t_ = dayd(hit, hs, T, h, a, b)
        print("     верхние %d%% (%.1f из 100): %s | один размах при той же доле %.1f%% → разница %+.1f п.п. (t %.1f)" % (q, 100*a.sum()/fin.sum(), sho(acc(p, Z, T, h, a)), 100*hs[b].mean(), d, t_))
        for s_, w_ in ((-1, "слабее"), (1, "сильнее")):
            c = a & ((p > .5) == (s_ > 0))
            if c.sum() < 60: print("        %s: мало (%d)" % (w_, c.sum())); continue
            y = np.where(np.isfinite(Y), Y, np.nan); ab = (np.sign(y) == s_).astype(float); alld = (np.sign(y) == s_)[fin].mean(); g = T[c]//BLK[h]
            print("        %s: %s; в долларах %s %.1f%% (t против 50 %.1f; у всех монет %.1f%%); против рынка медиана %+.2f%%, среднее %+.2f%%; %s" % (w_, sho(acc(p, Z, T, h, c)), "упало" if s_ < 0 else "выросло", 100*ab[c].mean(), ct(ab[c]-.5, g), 100*alld, 100*np.nanmedian(np.expm1(Z[c])), 100*np.nanmean(np.expm1(Y[c])-np.expm1(Y[c]-Z[c])), money(p, D, h, c)))
