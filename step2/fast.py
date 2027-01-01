"""«Быстрый»: три тейка и стопа по минутам на взлётах без покупателей, одна причина отсеять худшие. PREREG_FAST.md"""
import sys, io, zipfile, requests, zlib; RID = int(sys.argv[1])
from two_lib import *
from concurrent.futures import ThreadPoolExecutor; import threading
fetch(RID, "scan-*", "m15"); ZZ = load(); fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "y20"); z = np.load(glob.glob("y20/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); z["ok"] &= ~np.array([n in STB for n in z["names"]])[:, None]; ZZ["y20"] = z; EV = []; L_ = threading.local(); B = "https://data.binance.vision/data/futures/um/monthly/klines/%s/15m/%s-15m-%s.zip"
def tk(a):
    """покупки по рынку и оборот по 15 минут за месяц монеты"""
    nm, mo = a; 
    if not hasattr(L_, "s"): L_.s = requests.Session()
    for sy in ([nm+"USDT"] if nm.startswith("1000") else [nm+"USDT", "1000"+nm+"USDT"]):
        for _ in range(4):
            try: r = L_.s.get(B % (sy, sy, mo), timeout=60); break
            except Exception: time.sleep(2); r = None
        if r is not None and r.status_code == 200: x = zipfile.ZipFile(io.BytesIO(r.content)); t = [l.split(",") for l in x.read(x.namelist()[0]).decode().split("\n") if l[:1].isdigit()]; return a, {int(float(q[0])/(1e3 if float(q[0]) < 1e14 else 1e6)): (float(q[10]), float(q[7])) for q in t}
    return a, {}
def pack(z, iz, nm, i, H_, t):
    g2 = [q for q in np.where(z["ok"][iz, H_])[0] if q != i]; r = np.random.default_rng(t*11+i).choice(g2, min(5, len(g2)), replace=False); return [(nm[q], z["cf"][iz[q], H_-1:H_+30].astype(float)) for q in (i, *r)], int(z["T0"])+H_*3600
RET = {}
for Y in (2020, 2021)+YS:
    m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); nm = [str(x) for x in m["names"]]; X = m["X"][2]; T0 = int(m["T0"]); z = next(z for z in ZZ.values() if z["T0"] <= T0+86400*40 and T0+86400*300 < z["T0"]+z["ok"].shape[1]*3600); ix = {n: i for i, n in enumerate(z["names"])}; iz = np.array([ix[n] for n in nm]); D = worlds(z)[0]; n = X.shape[1]; hz = (T0-z["T0"])//3600; NZ = z["ok"].shape[1]; k = np.maximum.accumulate(np.where(np.isfinite(X), np.arange(n), 0), 1); C = np.log(np.take_along_axis(X, k, 1).astype(float)); h = np.minimum(hz+(np.arange(n)+1)//4-1, NZ-1); cf = z["cf"][iz].astype(float)
    r1 = C[:, 4:]-C[:, :-4]; cand = np.argwhere(r1 >= math.log(1.06)); 
    for i, a in cand:
        t = a+4; H_ = h[t]
        if t < 740 or t+4+192 >= n or H_ < 740 or H_+50 >= NZ or not z["ok"][iz[i], H_]: continue
        r4 = C[:, t]-C[:, t-16]; zz = (r4[i]-np.nanmedian(r4[z["ok"][iz, H_]]))/(float(z["s7"][iz[i], H_])*math.sqrt(4/24))
        if zz < 5: continue
        w = int(wof(at(D, H_))[iz[i]])
        if w < 0: continue
        g = np.where((wof(at(D, H_))[iz] == w) & z["ok"][iz, H_])[0]; o = np.random.default_rng(t*7+i).choice(g); f = lambda d, q, j: float(np.expm1(C[j, t+d+4*q]-C[j, t+d])-(cf[j, H_+(d+3)//4+q]-cf[j, H_+(d+3)//4])); EV.append([Y, nm[i], T0+(t+1)*900, (t+1) % 4, w, float(r1[i, a]), f(1, 24, i), 0., 0., 0., 0., None, float(C[i, t]-C[i, t-96]), float(C[i, t]-C[i, t-1]), float(C[i, t+1]-C[i, t]), float(zz), float(np.nanmean(r4[z["ok"][iz, H_]] > .005)), pack(z, iz, nm, i, H_, t)])
    print(Y, "монет", len(nm), "кандидатов", len(EV), flush=True)
J = sorted({(e[1], time.strftime("%Y-%m", time.gmtime(t))) for e in EV for t in (e[2]-3600, e[2]-1)}); print("месяцев-монет", len(J), flush=True)
with ThreadPoolExecutor(24) as p: TK = dict(p.map(tk, J))
for e in EV:
    b = [TK[e[1], time.strftime("%Y-%m", time.gmtime(e[2]-900*q))].get(e[2]-900*q) for q in (1, 2, 3, 4)]
    if all(b): e[11] = sum(x[0] for x in b)/max(sum(x[1] for x in b), 1)
EV = [e for e in EV if e[11] is not None]; print("с покупками", len(EV)); CNT = 0

import pandas as pd
KC = ["t", "o", "h", "l", "c"]; A = "https://data.binance.vision/data/futures/um/daily/klines/%s/1m/%s-1m-%s.zip"; V = {"А": (.03, .05), "Б": (.03, .10), "В": (.05, .10)}; DAY = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t)); cf_at = lambda p, h0, T: float(p[1][min(max(int((T-h0)//3600)-1+1, 0), len(p[1])-1)])
def dk(a):
    nm, d = a
    if not hasattr(L_, "s"): L_.s = requests.Session()
    for sy in ([nm+"USDT"] if nm.startswith("1000") else [nm+"USDT", "1000"+nm+"USDT"]):
        r = None
        for _ in range(4):
            try: r = L_.s.get(A % (sy, sy, d), timeout=60); break
            except Exception: time.sleep(2)
        if r is not None and r.status_code == 200:
            x = zipfile.ZipFile(io.BytesIO(r.content)); b = x.read(x.namelist()[0]); f = pd.read_csv(io.BytesIO(b), header=0 if b[:4] == b"open" else None, names=KC, usecols=range(5)).to_numpy(float); t = f[:, 0]/(1e3 if f[0, 0] < 1e14 else 1e6); o = np.full((4, 1440), np.nan); k = ((t//60) % 1440).astype(int); o[:, k] = f[:, 1:].T; return a, o
    return a, None
def need(E, who): return {(p[0], DAY(e[2]+900+d)) for e in E for p in (e[-1][0][:1] if who == 0 else e[-1][0][1:]) for d in (0, 86400)}
MK = {}
def grab(S):
    S = sorted(S-set(MK))
    with ThreadPoolExecutor(32) as p: MK.update(p.map(dk, S))
    print("дней по минутам", len(S), "нет", sum(MK[a] is None for a in S), flush=True)
def sim(nm, t, tp, sl):
    """шорт с минуты t → (ход цены, минут, чем кончилось)"""
    a, b = MK.get((nm, DAY(t))), MK.get((nm, DAY(t+86400)))
    if a is None: return None
    X = np.concatenate([a, b if b is not None else np.full((4, 1440), np.nan)], 1); m = (t % 86400)//60; X = X[:, m:m+1440]; g = np.where(np.isfinite(X[3]))[0]
    if not len(g) or g[0] > 2: return None
    o, h, l, c = X; px = o[g[0]]; S_, T_ = px*(1+sl), px*(1-tp); i = np.where(h >= S_)[0]; j = np.where(l < T_)[0]; i = i[0] if len(i) else 9999; j = j[0] if len(j) else 9999
    if i == j == 9999: return c[g[-1]]/px-1, int(g[-1])+1, "время"
    return (max(S_, o[i])/px-1, int(i)+1, "стоп" if i < j else "обе") if i <= j else (-tp, int(j)+1, "тейк")
E = sorted((e for e in EV if e[11] <= .5 and (e[5] >= math.log(1.09) or e[4] == 2)), key=lambda e: e[2]); print("взлётов по правилу (четверти)", len(E), "разных монето-дней", len({(e[1], e[2]//86400) for e in E}), flush=True); grab(need(E, 0))
def run(v, E=E):
    tp, sl = V[v]; busy = {}; o = []
    for e in E:
        t = e[2]+900
        if e[2]-3600 < busy.get(e[1], 0): continue
        r = sim(e[1], t, tp, sl)
        if r is None: continue
        P, h0 = e[-1]; x = t+60*r[1]; busy[e[1]] = x; o.append([e, t, x, -r[0]-.004+cf_at(P[0], h0, x)-cf_at(P[0], h0, t), r[2], r[1]])
    return o
T = {v: run(v) for v in V}; grab(need([e for e in {id(q[0]): q[0] for v in V for q in T[v]}.values()], 1))
for v in V:
    for q in T[v]:
        R = []
        for p in q[0][-1][0][1:]:
            r = sim(p[0], q[1], *V[v])
            if r: x = q[1]+60*r[1]; R.append((-r[0]-.004+np.nan_to_num(cf_at(p, q[0][-1][1], x)-cf_at(p, q[0][-1][1], q[1])), r[2]))
        q.append(R); q[3] = q[3] if np.isfinite(q[3]) else 0.
def ct(x, d): u, iv = np.unique(d, return_inverse=True); s = np.bincount(iv, x-x.mean()); return x.mean()/max(math.sqrt((s**2).sum())/len(x), 1e-12)
def acct(Q, st=.05):
    """счёт: ставка 5% в момент выхода; худший день и месяц по выходам"""
    v = 100.; pk = v; dd = 0; D = collections.defaultdict(float); M = collections.defaultdict(float); Y = {}
    for q in sorted(Q, key=lambda q: q[2]): a = v*st*q[3]; D[DAY(q[2])] += a/v; M[DAY(q[2])[:7]] += a/v; v += a; pk = max(pk, v); dd = min(dd, v/pk-1); Y[DAY(q[2])[:4]] = v
    wd, wm = min(D, key=D.get), min(M, key=M.get); return v, dd, (wd, 100*D[wd]), (wm, 100*M[wm]), Y, sum(a < 0 for a in M.values()), len(M)
def rep(Q, lab):
    if len(Q) < 20: print("  ", lab, "мало", len(Q)); return
    x = np.array([q[3] for q in Q]); w = np.array([q[1]//604800 for q in Q]); r = np.array([a[0] for q in Q for a in q[6]]); rd = np.array([np.mean([a[0] for a in q[6]]) if q[6] else np.nan for q in Q]); g = np.isfinite(rd); c = collections.Counter(q[4] for q in Q); y = np.array([DAY(q[1])[:4] for q in Q]); a = acct(Q); ev = sorted([(q[1], 1) for q in Q]+[(q[2], -1) for q in Q]); mx = np.max(np.cumsum([k for _, k in ev]))
    print("  %-34s n %d | удачных %.1f из 100, случайная %.1f | остаток %+.2f%% (t %+.1f), случайная %+.2f%%, разница t %+.1f | тейк %d стоп %d обе в минуту %d время %d | минут до выхода медиана %.0f | худшая %+.1f%%" % (lab, len(Q), 100*(x > 0).mean(), 100*(r > 0).mean(), 100*x.mean(), ct(x, w), 100*r.mean(), ct((x-rd)[g], w[g]), c["тейк"], c["стоп"], c["обе"], c["время"], np.median([q[5] for q in Q]), 100*x.min()))
    print("       счёт 100 → %.1f, просадка %.1f%%, худший день %s %+.1f%%, худший месяц %s %+.1f%%, месяцев в минусе %d из %d | одновременно до %d | годы: %s" % (a[0], 100*a[1], a[2][0], a[2][1], a[3][0], a[3][1], a[5], a[6], mx, " ".join("%s: %+.2f%% (%d, удачных %.0f)" % (b, 100*x[y == b].mean(), (y == b).sum(), 100*(x[y == b] > 0).mean()) for b in np.unique(y))), flush=True)
print("\nТРИ ВАРИАНТА, все взлёты 2020–2026"); [rep(T[v], "%s тейк %.0f стоп %.0f" % (v, 100*V[v][0], 100*V[v][1])) for v in V]
print("\n2022–2026"); [rep([q for q in T[v] if q[1] >= 1640995200], v) for v in V]
print("\nпо видам"); [rep([q for q in T[v] if lo <= math.exp(q[0][5])-1 < hi], f"{v} {k}") for v in V for k, lo, hi in (("частый", .06, .09), ("обычный", .09, .2), ("резкий", .2, 9))]
n26 = collections.Counter(DAY(q[1]) for q in T["А"] if DAY(q[1])[:4] == "2026"); m26 = collections.Counter(DAY(q[1])[:7] for q in T["А"] if DAY(q[1])[:4] == "2026"); print("\nв 2026 сделок варианта А в сутки: в среднем %.1f, больше всего %d, пустых суток %d из 334; по месяцам %s" % (sum(n26.values())/334, max(n26.values()), 334-len(n26), dict(m26)))
print("\nЗАГАДКА: одна причина")
FT = {"покупок меньше": lambda e: -e[11], "рывок за час": lambda e: e[5], "рывок в обычных ходах": lambda e: e[15], "за сутки выросла": lambda e: e[12], "последняя четверть слабее": lambda e: -e[13]/max(e[5], 1e-9), "за 15 минут пошла вниз": lambda e: -e[14], "рынок стоит": lambda e: -e[16], "солист": lambda e: float(e[4] == 2), "ночь 0–12 UTC": lambda e: float((e[2] % 86400) < 43200)}
AL = sorted(q[1] for q in T["А"]); MID = AL[len(AL)//2]; print("граница половин", DAY(MID))
def dif(Q, f, m, up):
    k = np.array([(f(q[0]) > m) == up for q in Q]); x = np.array([q[3] for q in Q]); w = np.array([q[1]//604800 for q in Q])
    if min(k.sum(), (~k).sum()) < 30: return None
    u = np.where(k, (x-x[k].mean())/k.sum(), -(x-x[~k].mean())/(~k).sum()); _, iv = np.unique(w, return_inverse=True); se = math.sqrt((np.bincount(iv, u)**2).sum()); return x[k].mean(), x[~k].mean(), (x[k].mean()-x[~k].mean())/se, int(k.sum()), (x[k] > 0).mean(), (x[~k] > 0).mean()
O = []
for n, f in FT.items():
    Q0 = {v: [q for q in T[v] if q[1] < MID] for v in V}; Q1 = {v: [q for q in T[v] if q[1] >= MID] for v in V}; m = float(np.median([f(q[0]) for q in Q0["А"]])); m = .5 if n in ("солист", "ночь 0–12 UTC") else m; a = {v: dif(Q0[v], f, m, True) for v in V}
    if any(x is None for x in a.values()): print("  ", n, "мало"); continue
    up = sum(x[0]-x[1] for x in a.values()) > 0; a = {v: dif(Q0[v], f, m, up) for v in V}; b = {v: dif(Q1[v], f, m, up) for v in V}; s = np.mean([x[2] for x in a.values()]); O.append((s, n, m, up)); print("  %-28s порог %+.4f сторона %s | рано %s | поздно %s" % (n, m, "больше" if up else "меньше", "; ".join("%s: оставил %+.2f, выбросил %+.2f (t %+.1f)" % (v, 100*x[0], 100*x[1], x[2]) for v, x in a.items()), "; ".join("%s: %+.2f / %+.2f (t %+.1f, n %d)" % (v, 100*x[0], 100*x[1], x[2], x[3]) if x else "мало" for v, x in b.items())))
s, n, m, up = max(O); print("ВЫБРАНО по ранней половине:", n, "порог", m, "больше" if up else "меньше", "средний t %.1f" % s); f = FT[n]
for lab, g in (("выбранная причина", lambda e: (f(e) > m) == up), ("подсказка: покупок до 48%", lambda e: e[11] <= .48)):
    EE = [e for e in E if g(e)]
    for v in V:
        Q = run(v, EE); ix = {(q[0][1], q[1]): q for q in T[v]}; miss = [q for q in Q if (q[0][1], q[1]) not in ix]; grab(need([q[0] for q in miss], 1))
        for q in Q: q[3] = q[3] if np.isfinite(q[3]) else 0.; q.append([(-r[0]-.004, r[2]) for r in (sim(p[0], q[1], *V[v]) for p in q[0][-1][0][1:]) if r])
        rep([q for q in Q if q[1] < MID], f"{lab}, {v}, рано"); rep([q for q in Q if q[1] >= MID], f"{lab}, {v}, поздно")
print("конец")
