"""Костёр: метка Upbit «взлёт оборота», приближение. Порог — по числу меток из новостей, не по цене. Лонг 1 и 4 часа. PREREG_FIRE.md, 1.6"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
G, kc, ix = grid(RK, RW, ("upbit",)); T0 = G["T0"]; T = lambda t: T0+(t+1)*900; NM, VV = [], []
for f in sorted(glob.glob("kr/**/kr15_upbit_*.npz", recursive=True)):
    q = np.load(f); X = q["X"]; c = ffill(X[:, 0]); VV.append((np.nan_to_num(X[:, 1])/np.where(np.isfinite(c) & (c > 0), c, np.inf)).astype(np.float32)); NM += [str(a) for a in q["names"]]
V = np.concatenate(VV); print("монет Upbit", len(NM)); CS = np.cumsum(V.astype(float), 1); S_ = lambda a, b: CS[:, b]-CS[:, a]                      # сумма баров (a, b]
REF = {"2026-12-22": 16, "2026-12-23": 32, "2026-12-30": 12}; B = {d: (calendar_ := __import__("calendar")).timegm(time.strptime(d+" 00:10", "%Y-%m-%d %H:%M")) for d in REF}; best = []
for nd in (1, 3, 5, 7, 14, 30):
    R = {}
    for d, T_ in B.items(): b = (T_-T0)//900-1; a = b-96; w = S_(b-96, b); p = S_(a-96*nd, a)/nd; ok = (p > 0) & (CS[:, a-96*4] > 0); R[d] = np.where(ok, w/np.maximum(p, 1e-12), 0)
    for k in np.arange(1.5, 12.01, .25): n = {d: int((R[d] >= k).sum()) for d in REF}; best.append((sum((math.log(n[d]+1)-math.log(REF[d]+1))**2 for d in REF), nd, float(k), n))
best.sort(key=lambda a: a[0]); print("ближе всего к новостям (16, 32, 12):"); [print("   прошлые %d дн, в %.2f раза: %s, промах %.2f" % (a[1], a[2], list(a[3].values()), a[0])) for a in best[:6]]
_, nd, K, _ = best[0]; E = []; jj = {c: i for i, c in enumerate(NM)}; h = lambda t: (t+1)//4-1
for c, i in ix.items():
    if c == "AVNT" or c not in jj: continue
    u = CS[jj[c]]; t = np.arange(96*(nd+5), len(u)-120); w = u[t]-u[t-96]; p = (u[t-96]-u[t-96-96*nd])/nd; on = (w >= K*p) & (p > 0) & (u[t-96*5] > 0); k = np.where(on)[0]; last = -10**9
    for a in k:
        if a-last > 96: 
            b = int(t[a])
            if G["OK"][G["bix"][i], h(b)] and np.isfinite(G["W"][i, 2, b]): E.append((i, b))
        last = a
t_ = np.array([T(b) for _, b in E]); print("меток (приближение) у монет в игре", len(E), "в месяц %.0f" % (len(E)/60), dict(collections.Counter(DAY(a)[:4] for a in t_)))
for hn, H in (("1 ч", 4), ("4 ч", 16), ("24 ч", 96)):
    x = np.array([hold(G, i, b, b+H, 1) for i, b in E]); rg = np.random.default_rng(3)
    for nm, g in (("до 07.2025", t_ < CUT), ("с 07.2025", t_ >= CUT), ("декабрь 2026", t_ >= 1796083200)): print("  лонг %-4s %-13s %s" % (hn, nm, line("", x[g], t_[g])))
for nm, g in (("до 07.2025", t_ < CUT), ("с 07.2025", t_ >= CUT)):                       # случайный момент той же монеты через ±3–40 суток
    for hn, H in (("1 ч", 4), ("4 ч", 16)):
        x = []; 
        for (i, b), q in zip(E, g):
            if q:
                for d in rg.integers(3, 40, 4)*96*rg.choice((-1, 1), 4):
                    if 1000 < b+d < G["W"].shape[2]-200: x.append(hold(G, i, int(b+d), int(b+d)+H, 1))
        print("  случайный лонг %s %s: %+.2f%%" % (hn, nm, 100*np.nanmean(x)))
