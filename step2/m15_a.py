"""Крик хора: RSI на 15 минутах. PREREG_PUPIL.md, раздел 6. Аргументы: номер прогона m15, test|y20"""
import sys; RID = int(sys.argv[1]); MODE = sys.argv[2]
from two_lib import *
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "TA-Lib"], check=True); import talib; from multiprocessing import Pool
fetch(RID, "scan-*", "m15"); YY = (2020, 2021) if MODE == "y20" else YS; SEEN = {3, 7, 10}; HH = {1: 4, 4: 16, 12: 48, 24: 96}
if MODE == "y20": fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "data"); z = np.load(glob.glob("data/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); z["ok"] &= ~np.array([n in STB for n in z["names"]])[:, None]; ZZ = {"y20": z}
else: ZZ = load()
RU = [("К1 RSI 21 за 30/70", 21, 30), ("К3 RSI 21 за 25/75", 21, 25), ("К3 RSI 21 за 20/80", 21, 20), ("К3 RSI 21 за 15/85", 21, 15), ("сосед RSI 14 за 30/70", 14, 30), ("сосед RSI 14 за 20/80", 14, 20), ("сосед RSI 28 за 30/70", 28, 30), ("сосед RSI 28 за 25/75", 28, 25)]
def prep(a):
    i, H, L, C = a; g = np.where(np.isfinite(C))[0]
    if len(g) < 500: return i, [], None
    a0, b = g[0], g[-1]+1; c = C[a0:b].astype(float); f = np.maximum.accumulate(np.where(np.isfinite(c), np.arange(len(c)), 0)); c = c[f]; h = np.where(np.isfinite(H[a0:b]), H[a0:b], c).astype(float); l = np.where(np.isfinite(L[a0:b]), L[a0:b], c).astype(float); R = {n: talib.RSI(c, n) for n in (14, 21, 28)}; rg = talib.ATR(h, l, c, 10)/c; E = []
    def emit(k, idx, s):
        la = -99
        for j in idx:
            if j-la >= 16: E.append((k, a0+j, s)); la = j
    for k, (_, n, q) in enumerate(RU): r = R[n]; p = np.roll(r, 1); emit(k, np.where((r < q) & (p >= q))[0], 1); emit(k, np.where((r > 100-q) & (p <= 100-q))[0], -1)
    for kk, n in ((8, 21), (9, 14)):
        r = R[n]; p = np.roll(r, 1)
        for s, J in ((1, np.where((r > 30) & (p <= 30))[0]), (-1, np.where((r < 70) & (p >= 70))[0])):
            o = []
            for j in J:
                w = np.where(s*(c[j+1:j+13]/c[j]-1) <= -1.5*rg[j])[0]
                if len(w): o.append(j+1+w[0])
            emit(kk, sorted(set(o)), s)
    out = np.full(len(C), np.nan, np.float32); out[a0:b] = R[21]; return i, E, out
NMK = [r[0] for r in RU]+["К2 провал RSI 21", "К2 провал RSI 14"]; D = collections.defaultdict(list); RW = []; rg_ = np.random.default_rng(5)
for Y in YY:
    m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); nm = [str(x) for x in m["names"]]; X = m["X"]; T0 = int(m["T0"]); z = next(z for z in ZZ.values() if z["T0"] <= T0+86400*40 and T0+86400*300 < z["T0"]+z["ok"].shape[1]*3600); ix = {n: i for i, n in enumerate(z["names"])}; iz = np.array([ix[n] for n in nm]); DW = worlds(z)[0]; C = np.log(X[2].astype(float)); n = C.shape[1]
    with Pool(4) as p: P = p.map(prep, [(i, X[0, i], X[1, i], X[2, i]) for i in range(len(nm))], 8)
    RS = np.stack([x[2] if x[2] is not None else np.full(n, np.nan, np.float32) for x in P]); mo = np.array([time.gmtime(T0+d*86400).tm_mon for d in range(n//96+1)]); hz = (T0-z["T0"])//3600; bt = nm.index("BTC"); WC = {}
    def wat(j):
        h = hz+(j+1)//4-1                                                                    # последний закрытый час
        if h not in WC:
            if h < 740 or h >= z["ok"].shape[1]: WC[h] = None
            else: w = wof(at(DW, h))[iz]; WC[h] = np.where(z["ok"][iz, h], w, -1)
        return WC[h]
    for i, E, _ in P:
        for k, j, s in E:
            if j+1+96 >= n or not np.isfinite(C[i, j+1]): continue
            w = wat(j)
            if w is None or w[i] < 0: continue
            g = np.where(w == w[i])[0]; ch = np.where(w == 0)[0]; r = RS[ch, j]; r = r[np.isfinite(r)]
            if len(ch) < 5 or len(r) < 5: continue
            br = np.mean(r < 30) if s > 0 else np.mean(r > 70); o = rg_.choice(g); h0 = hz+(j+2)//4-1; v = []
            for hh, q in HH.items():
                e = j+1+q; f = z["cf"][iz[i], min(h0+hh, z["cf"].shape[1]-1)]-z["cf"][iz[i], h0]; v += [s*(np.expm1(C[i, e]-C[i, j+1])-f), s*np.expm1(C[o, e]-C[o, j+1]), s*np.expm1(C[bt, e]-C[bt, j+1])]
            RW.append((k, Y, mo[j//96] in SEEN, int(w[i]), s, br, T0//86400+j//96, i, *v))
    print(Y, "монет", len(nm), "случаев", len(RW), flush=True)
R = np.array(RW, float); os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/panic_{MODE}.npz", R=R.astype(np.float32), day=R[:, 6].astype(np.int32), names=np.array(NMK))
def dt(x, d): u, iv = np.unique(d, return_inverse=True); m = np.bincount(iv, x)/np.bincount(iv); return (x.mean(), m.mean(), m.mean()/max(m.std(ddof=1), 1e-12)*math.sqrt(len(m))) if len(u) > 5 else (x.mean() if len(x) else np.nan, np.nan, np.nan)
def line(g, h, lab, src=0):
    o, T, pl = [], [], 0
    for y in YY:
        q = g & (R[:, 1] == y) & np.isfinite(R[:, 8+3*h+src])
        if q.sum() < 20: o.append("—"); continue
        a, m, t = dt(R[q, 8+3*h+src], R[q, 6]); o.append("%+.2f(%.1f)" % (100*m, t)); T.append(t)
    q = g & np.isfinite(R[:, 8+3*h+src]); a = R[q, 8+3*h+src]; T = [t for t in T if np.isfinite(t)]; print("  %-34s %s | t %+.1f | на сделку %+.2f%%, после 0,4%% %+.2f%%, после 0,15%% %+.2f%% | n %d, дней %d" % (lab, " ".join(o), sum(T)/math.sqrt(max(len(T), 1)), 100*a.mean() if len(a) else 0, 100*a.mean()-.4 if len(a) else 0, 100*a.mean()-.15 if len(a) else 0, q.sum(), len(set(R[q, 6])))); return T
NEW = R[:, 2] == 0 if MODE != "y20" else np.ones(len(R), bool); HL = list(HH); print("\n", "НЕТРОНУТЫЕ 45 МЕСЯЦЕВ" if MODE != "y20" else "2020–2021, ОДИН РАЗ", ": среднее по дням, % до издержек (t по дням), по годам")
for k, nme in enumerate(NMK):
    for j in (0, 1, 2): print(nme, "|", WN[j]); [line(NEW & (R[:, 0] == k) & (R[:, 3] == j), h, f"выход через {HL[h]} ч") for h in ((1,) if k not in (0, 2, 8) else (0, 1, 2, 3))]
print("\nВВЕРХ И ВНИЗ ОТДЕЛЬНО, 4 часа")
for k in (0, 2, 3, 8):
    for j in (0, 2): [line(NEW & (R[:, 0] == k) & (R[:, 3] == j) & (R[:, 4] == s), 1, f"{NMK[k][:20]} {WN[j]} {'покупка' if s > 0 else 'продажа'}") for s in (1, -1)]
print("\nКРИЧАТ ВМЕСТЕ: доля хора за той же чертой, 4 часа и сутки")
for k in (0, 2, 8):
    for j in (0, 2):
        for a, b in ((0, .2), (.2, .5), (.5, 1.01)): [line(NEW & (R[:, 0] == k) & (R[:, 3] == j) & (R[:, 5] >= a) & (R[:, 5] < b), h, f"{NMK[k][:18]} {WN[j]} {int(100*a)}–{min(100, int(100*b))}% {HL[h]} ч") for h in (1, 3)]
print("\nСОПЕРНИКИ, 4 часа: сама монета / случайная того же мира в ту же минуту / биткоин")
for k in (0, 2, 8):
    for j in (0, 2): [line(NEW & (R[:, 0] == k) & (R[:, 3] == j), 1, f"{NMK[k][:18]} {WN[j]} {l}", s) for s, l in enumerate(("сама", "случайная", "биткоин"))]
print("конец")
