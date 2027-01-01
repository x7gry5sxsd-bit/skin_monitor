"""Солист, в который толпа уже вошла: деньги. PREREG_PUPIL.md, раздел 9"""
from two_lib import *
Z = load(); rg = np.random.default_rng(11); DW = {e: worlds(z)[0] for e, z in Z.items()}; LC = {}
for e, z in Z.items(): c = np.log(z["H"][:, 3].astype(float)); k = np.maximum.accumulate(np.where(np.isfinite(c), np.arange(c.shape[1]), 0), 1); LC[e] = (np.take_along_axis(c, k, 1), z["cf"].astype(float))
def rk(v): g = np.isfinite(v); o = np.full(len(v), np.nan); o[g] = (rankdata(v[g])-.5)/max(g.sum(), 1); return o
FE = {}; RV = [None]
for e, z in Z.items():
    for t in range(1001-(z["T0"]//3600) % 6, z["H"].shape[2]-180, 6):
        k = np.where(z["ok"][:, t] & (wof(at(DW[e], t)) == 2))[0]
        if len(k) < 12: continue
        x = snap(z, t)[k]; q_ = z["q"]; rv = np.nansum(q_[k, t-23:t+1], 1)/(np.nansum(q_[k, max(0, t-479):t+1], 1)/20+1); FE[e, t] = (k, rk(x[:, 8]), rk(x[:, 16]), rk(x[:, 13]), rk(x[:, 12]), rk(x[:, 15]), rk(rv))
def run(rule, H_=72, off=0, sd=-1, rnd=False, half=None, gap=None):
    R = []
    for e, z in Z.items():
        c, cf = LC[e]; la = {}; T = [t for (a, t) in FE if a == e and (t+1+z["T0"]//3600) % 24 == off]
        for t in T:
            k, cr, tu, en, pr, pa, rv = FE[e, t]; RV[0] = rv; g = np.where(rule(cr, tu, en, pr, pa))[0]; r = np.expm1(c[k, t+1+H_]-c[k, t+1])-(cf[k, t+2+H_]-cf[k, t+2]); m = np.nanmean(r)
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

print("\nНЕДЕЛЯ: толпа и оборот к 20 суткам, верхние части, 168 часов")
for q in (1/3, .25, .2, .15, .1): R = run(lambda cr, *a, q=q: (cr > 1-q) & (RV[0] > 1-q), 168); show(R, f"верхние {int(100*q)}%, неделя")
show(run(lambda cr, *a: (cr > 2/3) & (RV[0] > 2/3), 72), "трети, 72 ч"); show(run(lambda cr, tu, en, pr, pa: (cr > 2/3) & (pa < 1/3), 168), "толпа и шортам не больно, неделя"); show(run(lambda cr, *a: (cr > .8) & (RV[0] > .8), 168, off=12), "верхние 20%, неделя, сдвиг 12 ч"); [show(run(lambda cr, *a: (cr > .8) & (RV[0] > .8), 168, half=h), f"верхние 20%, неделя, половина {h+1}") for h in (0, 1)]; show(run(lambda cr, *a: (cr > .8) & (RV[0] > .8), 168, rnd=True), "случайный солист, неделя"); show(run(lambda cr, *a: np.isfinite(cr), 168), "все солисты, неделя")
print("проверок", CNT)
print("конец")
