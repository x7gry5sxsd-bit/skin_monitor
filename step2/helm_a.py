"""Стрелка сделки, часть 1: список взлётов и сделок варианта Е (12/30) для съёмки по минутам. PREREG_HELM.md"""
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
        g = np.where((wof(at(D, H_))[iz] == w) & z["ok"][iz, H_])[0]; o = np.random.default_rng(t*7+i).choice(g); f = lambda d, q, j: float(np.expm1(C[j, t+d+4*q]-C[j, t+d])-(cf[j, H_+(d+3)//4+q]-cf[j, H_+(d+3)//4])); EV.append([Y, nm[i], T0+(t+1)*900, (t+1) % 4, w, float(r1[i, a]), f(1, 24, i), 0., 0., 0., 0., None, float(C[i, t]-C[i, t-96]), float(C[i, t]-C[i, t-1]), float(C[i, t+1]-C[i, t]), float(zz), float(np.nanmean(r4[z["ok"][iz, H_]] > .005)), float(z["s7"][iz[i], H_]), pack(z, iz, nm, i, H_, t)])
    print(Y, "монет", len(nm), "кандидатов", len(EV), flush=True)
J = sorted({(e[1], time.strftime("%Y-%m", time.gmtime(t))) for e in EV for t in (e[2]-3600, e[2]-1)}); print("месяцев-монет", len(J), flush=True)
with ThreadPoolExecutor(24) as p: TK = dict(p.map(tk, J))
for e in EV:
    b = [TK[e[1], time.strftime("%Y-%m", time.gmtime(e[2]-900*q))].get(e[2]-900*q) for q in (1, 2, 3, 4)]
    if all(b): e[11] = sum(x[0] for x in b)/max(sum(x[1] for x in b), 1)
EV = [e for e in EV if e[11] is not None]; print("с покупками", len(EV)); CNT = 0

KC = ["t", "o", "h", "l", "c"]; A = "https://data.binance.vision/data/futures/um/daily/klines/%s/1m/%s-1m-%s.zip"; TPS = (.12,); SLS = (.3,); V = {(a, b): (a, b) for a in TPS for b in SLS}; DAY = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t)); cf_at = lambda p, h0, T: float(p[1][min(max(int((T-h0)//3600)-1+1, 0), len(p[1])-1)])
def dk(a):
    nm, d = a
    if not hasattr(L_, "s"): L_.s = requests.Session()
    for sy in ([nm+"USDT"] if nm.startswith("1000") else [nm+"USDT", "1000"+nm+"USDT"]):
        r = None
        for _ in range(4):
            try: r = L_.s.get(A % (sy, sy, d), timeout=60); break
            except Exception: time.sleep(2)
        if r is not None and r.status_code == 200:
            x = zipfile.ZipFile(io.BytesIO(r.content)); b = x.read(x.namelist()[0]); f = np.array([[float(q) for q in l.split(",", 5)[:5]] for l in b.decode().split("\n") if l[:1].isdigit()]); t = f[:, 0]/(1e3 if f[0, 0] < 1e14 else 1e6); o = np.full((4, 1440), np.nan); k = ((t//60) % 1440).astype(int); o[:, k] = f[:, 1:].T; return a, o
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
T = run((.12, .3)); print("сделок Е", len(T)); MID = 1761523200; x = np.array([q[3] for q in T]); t_ = np.array([q[1] for q in T]); print("ранняя %d %+.2f%% | поздняя %d %+.2f%%" % ((t_ < MID).sum(), 100*np.nanmean(x[t_ < MID]), (t_ >= MID).sum(), 100*np.nanmean(x[t_ >= MID])), collections.Counter(q[4] for q in T))
O = []; last = {}
for e in sorted(EV, key=lambda e: e[2]):                                                       # все взлёты: первая четверть эпизода, монета раз в сутки
    if e[2]-last.get(e[1], 0) < 86400: continue
    last[e[1]] = e[2]; O.append(dict(c=e[1], t=int(e[2]+900), w=e[4], r1=round(e[5], 5), sh=round(e[11], 4), z=round(e[15], 2), br=round(e[16], 3), s7=round(e[17], 5), d1=round(e[12], 4), E=0))
ix = {(o["c"], o["t"]): o for o in O}
for q in T:
    e = q[0]; k = (e[1], int(q[1])); o = ix.get(k)
    if o is None: o = dict(c=e[1], t=int(q[1]), w=e[4], r1=round(e[5], 5), sh=round(e[11], 4), z=round(e[15], 2), br=round(e[16], 3), s7=round(e[17], 5), d1=round(e[12], 4)); O.append(o); ix[k] = o
    o.update(E=1, итог=round(float(q[3]), 5), чем=q[4], мин=int(q[5]))
O = [o for o in O if o["c"] != "AVNT"]; O.sort(key=lambda o: o["t"]); print("к съёмке", len(O), "из них сделок Е", sum(o["E"] for o in O), collections.Counter(DAY(o["t"])[:4] for o in O)); os.makedirs("step2/out/helm_a", exist_ok=True); json.dump(O, open("step2/out/helm_a/ev.json", "w"), ensure_ascii=False)
