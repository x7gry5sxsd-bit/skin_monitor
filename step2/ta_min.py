"""Короткие сроки: 5 и 15 минут. Знаменитые сигналы на выборке: 40 монет × 15 месяцев 2022–2026, издержки вычтены сразу. PREREG_PUPIL.md"""
import sys
from two_lib import *
import ta_lib2 as L2
from multiprocessing import Pool
pd, ta = L2.pd, L2.talib; src = open("step2/ta_sig.py").read(); exec("def sig("+src.split("def sig(")[1].split("def work(i):")[0])
import io, zipfile, requests; SS = requests.Session(); B = "https://data.binance.vision/data/futures/um/monthly/klines/%s/%s/%s-%s-%s.zip"; MO = [f"{y}-{m:02d}" for y in (2022, 2023, 2024, 2025, 2026) for m in (3, 7, 10)]; Z3 = load()
def kl(s, tf, mo):
    for _ in range(3):
        try:
            r = SS.get(B % (s, tf, s, tf, mo), timeout=60)
            if r.status_code != 200: return None
            x = zipfile.ZipFile(io.BytesIO(r.content)); t = x.read(x.namelist()[0]).decode().strip().split("\n"); t = t[1:] if t[0].startswith("open") else t; return np.array([[float(v) for v in l.split(",")[:6]] for l in t])
        except Exception: time.sleep(2)
def pick(mo):
    """монеты хора и солистов на начало месяца"""
    import calendar; t0 = calendar.timegm(time.strptime(mo, "%Y-%m")); y = int(mo[:4]); e = "y22" if y == 2022 else "old" if y < 2025 else "new"; z = Z3[e]; h = (t0-z["T0"])//3600-1; d = at(DD[e], h); w = wof(d); rg = np.random.default_rng(t0 % 9973); g = lambda j: [str(z["names"][i]) for i in rg.permutation(np.where(z["ok"][:, h] & (w == j))[0])[:20]]; return g(0), g(2)
DD = {e: worlds(Z3[e])[0] for e in Z3}
def one(a):
    s, j, mo, tf = a; x = None
    for sy in (s+"USDT", "1000"+s+"USDT"):
        x = kl(sy, tf, mo)
        if x is not None: break
    if x is None or len(x) < 1000: return []
    o, h, l, c, v = x[:, 1:6].T
    with np.errstate(all="ignore"): F, rng = sig(o, h, l, c, v)
    n = len(c); pm = 60//int(tf[:-1]); R = []; T = x[:, 0]/(1e3 if x[0, 0] < 1e14 else 1e6)
    dr = {m: np.concatenate([np.log(c[1+m*pm:]/c[1:-m*pm]), np.full(1+m*pm, np.nan)]) for m in (1, 4)}          # вход через одну свечу
    mu = {m: np.nanmean(dr[m]) for m in dr}
    for nm, m in F.items():
        la = -99
        for k in np.where(m != 0)[0]:
            if k-la < 6: continue
            la = k; fl = []
            for w in range(k+1, min(k+13, n)):
                if m[k]*(c[w]/c[k]-1) <= -1.5*rng[k]: fl = [(w, -m[k], 1)]; break
            for q, s_, f_ in [(k, m[k], 0)]+fl:
                for hh in dr:
                    if np.isfinite(dr[hh][q]): R.append((nm, f_, j, tf, hh, int(mo[:4]), int(T[q]//86400), s_*(dr[hh][q]-mu[hh])))
    d = collections.defaultdict(list); [d[r[:7]].append(r[7]) for r in R]; return [(k, sum(v), len(v)) for k, v in d.items()]
if __name__ == "__main__":
    J = []
    for mo in MO:
        a, b = pick(mo); print(mo, "хор", len(a), "солисты", len(b), flush=True); J += [(s, j, mo, tf) for tf in ("5m", "15m") for j, L in ((0, a), (2, b)) for s in L if s not in ("BTC",)]
    D = collections.defaultdict(lambda: [0., 0]); nz = 0
    with Pool(4) as pool:
        for r in pool.imap_unordered(one, J, 4):
            nz += bool(r)
            for k, s, n in r: D[k][0] += s; D[k][1] += n
    print("графиков", nz, "из", len(J)); E = collections.defaultdict(lambda: collections.defaultdict(list)); CNT = collections.Counter()
    for (nm, f_, j, tf, hh, y, d), (s, n) in D.items(): E[nm, f_, j, tf, hh][y].append(s/n); CNT[nm, f_, j, tf, hh] += n
    R = []
    for k, v in E.items():
        t = [np.mean(x)/max(np.std(x, ddof=1), 1e-12)*math.sqrt(len(x)) for y, x in sorted(v.items()) if len(x) > 10]; m = [100*np.mean(x) for y, x in sorted(v.items()) if len(x) > 10]
        if len(t) == 5: R.append((k, sum(t)/5**.5, len(set(np.sign(t))) == 1, m, CNT[k]))
    print("видов × миров × сроков:", len(R), "; лучший средний ход до издержек, %%: %.3f; издержки круга 0,4%%, самые дешёвые 0,1%%" % max(abs(np.mean(r[3])) for r in R)); print("один знак все годы и |t|≥4:", sum(r[2] and abs(r[1]) >= 4 for r in R), "; из них средний ход больше 0,1%:", sum(r[2] and abs(r[1]) >= 4 and abs(np.mean(r[3])) > .1 for r in R), "; больше 0,4%:", sum(r[2] and abs(r[1]) >= 4 and abs(np.mean(r[3])) > .4 for r in R))
    for k, t, g, m, n in sorted(R, key=lambda r: -abs(r[1])*r[2])[:30]: print("  %-46s %-7s %-8s %3s → %d ч: t %+.1f | %s | случаев %d" % (k[0], "ПРОВАЛ" if k[1] else "", WN[k[2]], k[3], k[4], t, " ".join("%+.3f" % x for x in m), n))
    print("самый большой ход:"); [print("  %-46s %-7s %-8s %3s → %d ч: t %+.1f | %s | случаев %d" % (k[0], "ПРОВАЛ" if k[1] else "", WN[k[2]], k[3], k[4], t, " ".join("%+.3f" % x for x in m), n)) for k, t, g, m, n in sorted([r for r in R if r[2] and r[4] > 300], key=lambda r: -abs(np.mean(r[3])))[:12]]
    print("конец")
