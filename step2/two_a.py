"""Мир ли это, и пересуд закрытого в двух мирах. PREREG_PUPIL.md"""
from two_lib import *
Z = load(("y22", "old", "new")); fetch(53077121801, "hear_a", "data"); HR = np.load(glob.glob("data/**/hear.npz", recursive=True)[0]); DW = {}
Q = []; cnt = collections.defaultdict(list)
for e, z in Z.items():
    D, be, se, R2 = worlds(z); DW[e] = D; c = z["H"][:, 3]; M, N = c.shape; ok = z["ok"]; age = np.cumsum(np.isfinite(c), 1); q = np.nan_to_num(z["q"].astype(float)); cq = np.cumsum(q, 1)
    for t in range(1439, N, 24*7):
        k = np.where(ok[:, t] & np.isfinite(at(D, t)))[0]; y = time.gmtime(z["T0"]+t*3600).tm_year; d = at(D, t)[k]; cnt[y].append([np.mean(wof(d) == j) for j in range(3)]+[len(k), np.mean(wof(np.where(R2[:, (t+1)//4-1][k] >= 0, R2[:, (t+1)//4-1][k], np.nan)) == 2)])
        for h, lab in ((720, 30), (2160, 90)):
            if t+h < N: f = at(D, t+h)[k]; g = np.isfinite(f); Q += list(zip([lab]*g.sum(), [y]*g.sum(), d[g], f[g], age[k, t][g]/24, np.log(cq[k, t][g]-cq[k, max(t-720, 0)][g]+1), np.log(z["s7"][k, t][g])))
print("ДОЛИ МИРОВ по годам (хор / подпевают / солисты; монет; солистов по простому R²):"); [print("  %d: %.0f%% / %.0f%% / %.0f%%, монет %.0f; по R² солистов %.0f%%" % (y, *[100*x for x in np.mean(v, 0)[:3]], np.mean(v, 0)[3], 100*np.mean(v, 0)[4])) for y, v in cnt.items()]
Q = np.array(Q)
for h in (30, 90):
    q = Q[Q[:, 0] == h]; w0, w1 = wof(q[:, 2]), wof(q[:, 3]); print("через %d суток остаются: хор в хоре %.0f%%, солист в солистах %.0f%%, хор стал солистом %.0f%%, солист стал хором %.0f%%" % (h, 100*np.mean(w1[w0 == 0] == 0), 100*np.mean(w1[w0 == 2] == 2), 100*np.mean(w1[w0 == 0] == 2), 100*np.mean(w1[w0 == 2] == 0)))
    Y = rankdata(q[:, 3])/len(q); R = lambda j: rankdata(q[:, j])/len(q); X1 = np.column_stack([R(4), R(5), R(6), np.ones(len(q))]); X2 = np.column_stack([R(2), X1]); f = lambda X: 1-((Y-X@np.linalg.lstsq(X, Y, rcond=None)[0])**2).sum()/((Y-Y.mean())**2).sum(); print("   будущая доля хора: возраст, оборот и размах объясняют %.0f%%, одна прошлая доля %.0f%%, всё вместе %.0f%%; поправленный вес прошлой доли %.2f" % (100*f(X1), 100*f(np.column_stack([R(2), np.ones(len(q))])), 100*f(X2), np.linalg.lstsq(X2, Y, rcond=None)[0][0]))
q = Q[Q[:, 0] == 30]
for y in YS:
    g = q[:, 1] == y; o = []
    for lab, m in (("младше 180 суток эпохи", q[:, 4] < 180), ("старше", q[:, 4] >= 180)): o.append("%s %.0f%%" % (lab, 100*np.mean(wof(q[g & m, 2]) == 2)) if (g & m).sum() > 50 else lab+" —")
    print("   солистов в %d:" % y, ", ".join(o))
# снимок и путь
print("\nСНИМОК И ПУТЬ В ДВУХ МИРАХ: верхние 20% минус нижние 20%, % против своего мира, по годам (t по неделям); вместе t"); from hear_a import PN; B = collections.defaultdict(list); ns = len(SN)
for e, z in Z.items():
    X = HR[e]; u, s = np.unique(X[:, 0], return_index=True); s = list(s)+[len(X)]
    for a, b in zip(s[:-1], s[1:]):
        t = int(X[a, 0]); x = X[a:b]; w = wof(at(DW[e], t)[x[:, 1].astype(int)]); y = time.gmtime(z["T0"]+t*3600).tm_year
        for j in (0, 2):
            g = w == j
            if g.sum() < 20: continue
            F = x[g][:, -2:]; F = F-F.mean(0)
            for k in range(ns+11):
                v = x[g, 2+k]; f = np.isfinite(v)
                if f.sum() < 20: continue
                r = rankdata(v[f])/f.sum()
                for w_, h in enumerate((24, 72)): B[k, j, h, y].append((t//168, F[f][r > .8, w_].mean()-F[f][r <= .2, w_].mean()))
def show(nm, key):
    o = {}
    for j in (0, 2):
        s, T, v = row(B, (key[0], j, key[1])); o[j] = (s, T, v)
    print("  %-22s %3d ч | хор: %s | t %.1f || солисты: %s | t %.1f%s" % (nm, key[1], o[0][0], o[0][1], o[2][0], o[2][1], "  <-- ПРОТИВОПОЛОЖНО" if o[0][1]*o[2][1] < -6 and min(abs(o[0][1]), abs(o[2][1])) > 2 else ""))
for k, nm in enumerate(tuple(SN)+tuple(PN)):
    for h in (24, 72): show(nm, (k, h))
# идеи как события
print("\nЗАКРЫТЫЕ ИДЕИ В ДВУХ МИРАХ: ход в сторону идеи после 0,4% и фандинга, % на сделку по годам (t), вместе t; вход через час"); E = collections.defaultdict(list); NN = collections.Counter()
for e, z in Z.items():
    c = np.log(z["H"][:, 3].astype(float)); M, N = c.shape; ok, s7 = z["ok"], z["s7"].astype(float); cf = z["cf"].astype(float); D = DW[e]; L = np.log(z["lsr"].astype(float)); tb = z["tb"].astype(float); la = {}; infl = z["infl"]; sm = np.cumsum(np.nan_to_num(np.exp(c)), 1); hh = z["H"][:, 1].astype(float); ll = z["H"][:, 2].astype(float)
    def add(nm, d, i, t, w, hs, gap=72):
        if t-la.get((nm, i), -999) < gap: return
        la[nm, i] = t; y = time.gmtime(z["T0"]+t*3600).tm_year; NN[nm, w, y] += 1
        for h in hs:
            if t+1+h < N and np.isfinite(c[i, t+1]):
                x = c[i, t+1+h] if np.isfinite(c[i, t+1+h]) else c[i, t+1:t+2+h][np.isfinite(c[i, t+1:t+2+h])][-1]; E[nm, w, h, y].append((t//168, d*(np.expm1(x-c[i, t+1])-(cf[i, t+2+h]-cf[i, t+2]))-.004))
    for t in range(1000, N-170, 4):
        k = np.where(ok[:, t] & np.isfinite(at(D, t)) & np.isfinite(s7[:, t]) & np.isfinite(z["W7"][:, t]))[0]
        if len(k) < 40: continue
        W = wof(at(D, t)[k]); sc = rankdata(rankdata(z["W7"][k, t])+rankdata(s7[k, t]))/len(k); pr = z["prem"][k, t]; r1, r4, r24 = c[k, t]-c[k, t-1], c[k, t]-c[k, t-4], c[k, t]-c[k, t-24]; m4 = np.nanmedian(r4); hx = np.nanmax(hh[k, t-47:t+1], 1); lt = np.nanquantile(L[k, t][sc > .9], 1/3) if np.isfinite(L[k, t][sc > .9]).sum() > 3 else -9
        for a, i in enumerate(k):
            w = W[a]
            if sc[a] > .9: add("новички вниз", -1, i, t, w, (24, 72)); add("новички вверх", 1, i, t, w, (24, 72))
            if sc[a] <= .1: add("старожилы вверх", 1, i, t, w, (24, 72)); add("старожилы вниз", -1, i, t, w, (24, 72))
            if pr[a] < -10: add("шорты платят, вниз", -1, i, t, w, (24, 72)); add("шорты платят, вверх", 1, i, t, w, (24, 72))
            if pr[a] > 10: add("лонги платят, вниз", -1, i, t, w, (24, 72))
            if r1[a] >= .09 and tb[i, t] <= .5 and r4[a]-m4 >= 5*s7[i, t]*math.sqrt(4/24): add("взлёт без покупателей, вниз", -1, i, t, w, (24, 72))
            if r24[a] >= .25: add("взлёт 25% за сутки, вниз", -1, i, t, w, (24, 72)); add("взлёт 25% за сутки, вверх", 1, i, t, w, (24, 72))
            if r24[a] <= -.2: add("обвал 20% за сутки, вверх", 1, i, t, w, (24, 72)); add("обвал 20% за сутки, вниз", -1, i, t, w, (24, 72))
            if sc[a] > .9 and np.exp(c[i, t]) >= .97*hx[a] and L[i, t] <= lt: add("разгорается вверх", 1, i, t, w, (24, 72))
            if t >= 1204 and t % 24 == 23 % 24:
                sma = (sm[i, t]-sm[i, t-1200])/1200; px = math.exp(c[i, t])
                if px > np.nanmax(hh[i, t-1200:t-24]) and px > sma: add("пробой 50 дней вверх", 1, i, t, w, (72, 168), 168)
                if px < np.nanmin(ll[i, t-1200:t-24]) and px < sma: add("пробой 50 дней вниз", -1, i, t, w, (72, 168), 168)
    for t in range(1003, N-170, 24):
        if t < 1204: continue
        for i in np.where(ok[:, t] & np.isfinite(at(D, t)))[0]:
            sma = (sm[i, t]-sm[i, t-1200])/1200; px = math.exp(c[i, t])
            if px > np.nanmax(hh[i, t-1200:t-24]) and px > sma: add("новый максимум 50 дней вверх", 1, i, t, wof(at(D, t)[i:i+1])[0], (72, 168), 168)
            if px < np.nanmin(ll[i, t-1200:t-24]) and px < sma: add("новый минимум 50 дней вниз", -1, i, t, wof(at(D, t)[i:i+1])[0], (72, 168), 168)
B = E
for nm in dict.fromkeys(k[0] for k in E):
    for h in sorted({k[2] for k in E if k[0] == nm}):
        o = []
        for j in (0, 1, 2): s, T, v = row(E, (nm, j, h)); o.append("%s: %s | t %.1f, n %d" % (WN[j], s, T, sum(NN[nm, j, y] for y in YS)))
        print("  %s, %d ч || %s" % (nm, h, " || ".join(o)))
print("конец")
