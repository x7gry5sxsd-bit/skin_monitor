from lib import *
ST = {"USDC","TUSD","BUSD","FDUSD","DAI","PAX","USDP","SUSD","EUR","GBP","AUD","USDS","USDSB","UST","USTC","AEUR","EURI","XUSD","USD1","BFUSD","USDE","PAXG","XAUT","WBTC","WBETH","BNSOL","RLUSD","U","USDD","BVND","IDRT","TRY","BRL"}
info = get(f"{BN}/exchangeInfo")["symbols"]
sy = [x for x in info if x["quoteAsset"] == "USDT" and x["baseAsset"] not in ST and not (x["baseAsset"].endswith(("UP","DOWN","BULL","BEAR")) and len(x["baseAsset"]) > 4)]
print("пар USDT", len(sy), "из них уже сняты с торгов", sum(x["status"] != "TRADING" for x in sy))
def load(x):
    o = {}; a = ts(2017,8,1)*1000
    while True:
        k = get(f"{BN}/klines", symbol=x["symbol"], interval="1d", startTime=a, limit=1000)
        if not k: break
        for c in k: o[c[0]//86400000] = (float(c[4]), float(c[7]), float(c[5]))
        if len(k) < 1000: break
        a = k[-1][0] + 86400000
    return x["baseAsset"], o
D = {b: o for b, o in (r for r in pmap(load, sy, 12) if r) if len(o) > 60}; print("рядов", len(D))
d0 = min(min(o) for o in D.values()); d1 = int(time.time()) // 86400 - 1; N = d1 - d0 + 1; C = sorted(D)
P = np.full((len(C), N), np.nan); Q = np.zeros_like(P); V = np.zeros_like(P)
for i, c in enumerate(C):
    for d, (p, q, v) in D[c].items():
        if d <= d1: P[i, d-d0], Q[i, d-d0], V[i, d-d0] = p, q, v
def ix(*a): return ts(*a)//86400 - d0
cq, cv = np.cumsum(Q, 1), np.cumsum(V, 1)
def pick(i, minn=25):
    """индекс дня i (закрытие): проигравшие по цене к средней цене года"""
    if i < 366: return None
    ok = np.isfinite(P[:, i]) & (np.isfinite(P[:, i-364:i+1]).sum(1) >= 300) & (np.median(Q[:, i-29:i+1], 1) >= 1e6); k = np.where(ok)[0]
    if len(k) < minn: return None
    vw = (cq[k, i] - cq[k, i-365]) / np.maximum(cv[k, i] - cv[k, i-365], 1e-12); z = P[k, i] / vw - 1; o = k[np.argsort(z)]; m = max(5, len(o)//5)
    return o[:m], k, o[-m:], np.median(z)
def ex(sel, i, j):
    r = lambda k: P[k, j] / P[k, i] - 1
    a, u, w, _ = sel; ra, ru, rw = r(a), r(u), r(w); return np.nanmedian(ra) - np.nanmedian(ru), np.nanmedian(rw) - np.nanmedian(ru), np.nanmedian(ru), len(u), len(a), np.nanmean(ra) - np.nanmean(ru)
R = []
for y in range(2018, 2027):
    for mo in range(1, 13):
        e = ix(y + (mo == 12), mo % 12 + 1, 1) - 1               # последний день месяца, закрытие в 00:00 следующего
        if e + 7 >= N or e < 380: continue
        s = pick(e-7); s2 = pick(e-2)
        if not s or not s2: continue
        A = ex(s, e-7, e); B = ex(s, e, e+7); A2 = ex(s2, e-2, e)
        R.append(dict(y=y, m=mo, A=A[0], B=B[0], A2=A2[0], Aw=A[1], Bw=B[1], рынокA=A[2], рынокB=B[2], n=A[3], k=A[4], Amean=A[5], Bmean=B[5], глубина=s[3]))
dec = [r for r in R if r["m"] == 12]; oth = [r for r in R if r["m"] != 12]
print("\nдекабри (проигравшие минус медиана рынка):")
for r in dec: print("  %d: монет %d/%d, медиана рынка к средней цене года %+.0f%% | 7 дн до: %+.2f%% | последние 2 дня: %+.2f%% | 7 дн после: %+.2f%% | победители до %+.2f%%, после %+.2f%% | рынок до %+.1f%%, после %+.1f%%" % (r["y"], r["k"], r["n"], 100*r["глубина"], *[100*r[q] for q in ("A","A2","B","Aw","Bw","рынокA","рынокB")]))
rng = np.random.default_rng(1)
for q, sg in (("A", -1), ("A2", -1), ("B", 1)):
    a = np.array([r[q] for r in dec]) * sg; o = np.array([r[q] for r in oth]) * sg
    pm = np.array([rng.choice(o, len(a), replace=False).mean() for _ in range(20000)])
    print(f"{q}: в нужную сторону декабрей {(a > 0).sum()} из {len(a)}; среднее {100*a.mean():+.2f}%; остальные {len(o)} месяцев {100*o.mean():+.2f}% (в ту же сторону {100*(o>0).mean():.0f}%); доля случайных наборов не хуже {np.mean(pm >= a.mean()):.3f}")
print("B − A (разворот): декабри", round(100*np.mean([r["B"]-r["A"] for r in dec]), 2), "остальные", round(100*np.mean([r["B"]-r["A"] for r in oth]), 2))
b = [r for r in dec if r["глубина"] < -.25]; print("декабри медвежьих лет:", [(r["y"], round(100*r["A"], 2), round(100*r["B"], 2)) for r in b])
print("\nпо дням вокруг конца года: проигравшие (отбор 20.12) минус рынок, накоплено, среднее по годам")
path = []
for y in range(2018, 2026):
    e = ix(y+1, 1, 1) - 1; s = pick(e-11)
    if s and e+31 < N: path.append([np.nanmedian(P[s[0], e+j]/P[s[0], e-11]) - np.nanmedian(P[s[1], e+j]/P[s[1], e-11]) for j in range(-11, 32)])
path = np.array(path); print("лет", len(path)); print({j: round(100*float(path[:, j+11].mean()), 2) for j in (-11,-9,-7,-5,-3,-1,0,1,2,3,5,7,10,14,21,28,31)})
out("tax_hist", "result", R)
