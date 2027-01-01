"""Солист, в который толпа уже вошла: деньги. PREREG_PUPIL.md, раздел 9"""
from two_lib import *
Z = load(); rg = np.random.default_rng(11); DW = {e: worlds(z)[0] for e, z in Z.items()}; LC = {}
for e, z in Z.items(): c = np.log(z["H"][:, 3].astype(float)); k = np.maximum.accumulate(np.where(np.isfinite(c), np.arange(c.shape[1]), 0), 1); LC[e] = (np.take_along_axis(c, k, 1), z["cf"].astype(float))
WW = int(sys.argv[1]); print("МИР", WN[WW] if WW >= 0 else "все вместе")
def rk(v): g = np.isfinite(v); o = np.full(len(v), np.nan); o[g] = (rankdata(v[g])-.5)/max(g.sum(), 1); return o
FE = {}; RV = [None]
for e, z in Z.items():
    for t in range(1001-(z["T0"]//3600) % 6, z["H"].shape[2]-180, 6):
        w_ = wof(at(DW[e], t)); k = np.where(z["ok"][:, t] & ((w_ == WW) if WW >= 0 else (w_ >= 0)))[0]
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

NEED_ = lambda q: (lambda cr, *a: (cr > 1-q) & (RV[0] > 1-q))
for q in (.25, .2, .15):
    for o in (0, 12): show(run(NEED_(q), 168, off=o), f"верхние {int(100*q)}%, неделя, вход в {o:02d} UTC")
show(run(lambda cr, *a: np.isfinite(cr), 168), "все монеты мира, неделя"); show(run(lambda cr, *a: cr > .8, 168), "только толпа"); show(run(lambda cr, *a: RV[0] > .8, 168), "только оборот"); print("конец")
