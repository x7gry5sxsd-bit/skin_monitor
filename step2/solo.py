"""Солист, в который толпа уже вошла: деньги. PREREG_PUPIL.md, раздел 9"""
from two_lib import *
Z = load(); rg = np.random.default_rng(11); DW = {e: worlds(z)[0] for e, z in Z.items()}; LC = {}
for e, z in Z.items(): c = np.log(z["H"][:, 3].astype(float)); k = np.maximum.accumulate(np.where(np.isfinite(c), np.arange(c.shape[1]), 0), 1); LC[e] = (np.take_along_axis(c, k, 1), z["cf"].astype(float))
def rk(v): g = np.isfinite(v); o = np.full(len(v), np.nan); o[g] = (rankdata(v[g])-.5)/max(g.sum(), 1); return o
FE = {}
for e, z in Z.items():
    for t in range(1001-(z["T0"]//3600) % 6, z["H"].shape[2]-130, 6):
        k = np.where(z["ok"][:, t] & (wof(at(DW[e], t)) == 2))[0]
        if len(k) < 12: continue
        x = snap(z, t)[k]; FE[e, t] = (k, rk(x[:, 8]), rk(x[:, 16]), rk(x[:, 13]), rk(x[:, 12]), rk(x[:, 15]))
def run(rule, H_=72, off=0, sd=-1, rnd=False, half=None, gap=None):
    R = []
    for e, z in Z.items():
        c, cf = LC[e]; la = {}; T = [t for (a, t) in FE if a == e and (t+1+z["T0"]//3600) % 24 == off]
        for t in T:
            k, cr, tu, en, pr, pa = FE[e, t]; g = np.where(rule(cr, tu, en, pr, pa))[0]; r = np.expm1(c[k, t+1+H_]-c[k, t+1])-(cf[k, t+2+H_]-cf[k, t+2]); m = np.nanmean(r)
            for a in g:
                i = k[a]
                if t-la.get(i, -999) < (gap or H_) or (half is not None and (hash_(z["names"][i]) % 2) != half): continue
                la[i] = t; x = r[rg.integers(len(r))] if rnd else r[a]
                if np.isfinite(x): R.append((time.gmtime(z["T0"]+t*3600).tm_year, (z["T0"]+t*3600)//604800, sd*x-.004, sd*(x-m)-.008, time.strftime("%Y-%m", time.gmtime(z["T0"]+t*3600)), str(z["names"][i])))
    return R
import zlib; hash_ = lambda n: zlib.crc32(str(n).encode()); CNT = 0
def ct(x, d): u, iv = np.unique(d, return_inverse=True); s = np.bincount(iv, x-x.mean()); return x.mean()/max(math.sqrt((s**2).sum())/len(x), 1e-12)
def show(R, lab):
    global CNT; CNT += 1
    if len(R) < 30: print("  %-44s мало %d" % (lab, len(R))); return
    y = np.array([r[0] for r in R]); w = np.array([r[1] for r in R]); a, b = np.array([r[2] for r in R]), np.array([r[3] for r in R]); mo = collections.defaultdict(list); [mo[r[4]].append(r[2]) for r in R]; mm = {m: np.sum(v)/20 for m, v in mo.items()}; wm = min(mm, key=mm.get); f = lambda v: " ".join("%+.2f" % (100*v[y == q].mean()) if (y == q).sum() > 9 else "—" for q in YS)
    print("  %-44s шорт %+.2f%% (t %+.1f) [%s] | против корзины %+.2f%% (t %+.1f) [%s] | n %d, %.0f в месяц, плюс %d%%, без лучшей %+.2f, худшая %+.0f%%, худший месяц %s %+.1f%% при доле 1/20" % (lab, 100*a.mean(), ct(a, w), f(a), 100*b.mean(), ct(b, w), f(b), len(R), len(R)/len(mo), 100*(a > 0).mean(), 100*(a.sum()-a.max())/(len(a)-1), 100*a.min(), wm, 100*mm[wm]))
B = lambda q, which="tu": (lambda cr, tu, en, pr, pa: (cr > 1-q) & ((tu if which == "tu" else en) > 1-q)); M = B(1/3); print("ДЕНЬГИ, каждая сделка весит одинаково"); show(run(M), "ГЛАВНОЕ: толпа и оборот, верхние трети, 72 ч")
for q in (.25, .2): show(run(B(q)), f"верхние {int(100*q)}%")
for h in (24, 48, 120): show(run(M, h), f"держать {h} ч")
for o in (6, 12, 18): show(run(M, off=o), f"час входа сдвинут на {o}")
show(run(B(1/3, "en")), "вошли за сутки вместо оборота"); show(run(lambda cr, tu, en, pr, pa: (cr > 2/3) & (tu > 2/3) & (en > 2/3)), "толпа, оборот и вошли вместе"); show(run(lambda cr, tu, en, pr, pa: (cr > 2/3) & (pr < 1/3)), "толпа и лонги НЕ платят"); show(run(lambda cr, tu, en, pr, pa: (cr > 2/3) & (pa < 1/3)), "толпа и шортам не больно")
for h in (0, 1): show(run(M, half=h), f"половина монет {h+1}")
print("СОПЕРНИКИ"); show(run(M, rnd=True), "случайный солист в тот же час"); show(run(M, sd=1), "обратная стрелка"); show(run(lambda cr, *a: cr > 2/3), "только толпа"); show(run(lambda cr, tu, *a: tu > 2/3), "только оборот"); show(run(lambda cr, *a: np.isfinite(cr)), "все солисты подряд"); R = run(M); print("проверок", CNT); print("последние полгода по месяцам:", {m: "%+.1f%% (%d)" % (100*np.mean([r[2] for r in R if r[4] == m]), sum(r[4] == m for r in R)) for m in sorted({r[4] for r in R})[-8:]})
# взлёт без покупателей и обвал у хора: честный счёт по сделкам
print("\nПЕРЕСЧЁТ прежних кандидатов: каждая сделка весит одинаково, t по неделям"); EV = collections.defaultdict(list)
for e, z in Z.items():
    c, cf = LC[e]; la = {}; N = c.shape[1]; s7 = z["s7"]; tb = z["tb"]
    for t in range(1000, N-80, 1):
        k = np.where(z["ok"][:, t])[0]; r1, r4, r24 = c[k, t]-c[k, t-1], c[k, t]-c[k, t-4], c[k, t]-c[k, t-24]; m4 = np.nanmedian(r4) if len(k) else 0
        for nm, g, sd in (("взлёт без покупателей, вниз", np.where((r1 >= .09) & (tb[k, t] <= .5) & (r4-m4 >= 5*s7[k, t]*math.sqrt(4/24)))[0], -1), ("обвал 20% за сутки, вверх", np.where(r24 <= -.2)[0], 1)):
            if not len(g): continue
            w = wof(at(DW[e], t)[k])
            for a in g:
                i = k[a]
                if t-la.get((nm, i), -999) < 72 or w[a] < 0: continue
                la[nm, i] = t
                for h in (24, 72): EV[nm, w[a], h].append((time.gmtime(z["T0"]+t*3600).tm_year, (z["T0"]+t*3600)//604800, sd*(np.expm1(c[i, t+1+h]-c[i, t+1])-(cf[i, t+2+h]-cf[i, t+2]))-.004))
for (nm, w, h), L in sorted(EV.items(), key=str): y = np.array([l[0] for l in L]); d = np.array([l[1] for l in L]); x = np.array([l[2] for l in L]); g = np.isfinite(x); y, d, x = y[g], d[g], x[g]; print("  %-30s %-9s %3d ч: %+.2f%% на сделку (t %+.1f) | %s | n %d, недель %d, худшая %+.0f%%" % (nm, WN[w], h, 100*x.mean(), ct(x, d) if len(x) > 20 else 0, " ".join("%+.2f(%d)" % (100*x[y == q].mean(), (y == q).sum()) if (y == q).any() else "—" for q in YS), len(x), len(set(d)), 100*x.min()))
print("конец")
