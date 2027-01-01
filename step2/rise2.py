"""Взлёт без покупателей по мирам и по всем четвертям часа. PREREG_PUPIL.md, раздел 10"""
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
        g = np.where((wof(at(D, H_))[iz] == w) & z["ok"][iz, H_])[0]; o = np.random.default_rng(t*7+i).choice(g); f = lambda d, q, j: float(np.expm1(C[j, t+d+4*q]-C[j, t+d])-(cf[j, H_+(d+3)//4+q]-cf[j, H_+(d+3)//4])); EV.append([Y, nm[i], T0+(t+1)*900, (t+1) % 4, w, float(r1[i, a]), f(1, 24, i), f(4, 24, i), f(1, 12, i), f(1, 48, i), f(1, 24, o), None])
    print(Y, "монет", len(nm), "кандидатов", len(EV), flush=True)
J = sorted({(e[1], time.strftime("%Y-%m", time.gmtime(t))) for e in EV for t in (e[2]-3600, e[2]-1)}); print("месяцев-монет", len(J), flush=True)
with ThreadPoolExecutor(24) as p: TK = dict(p.map(tk, J))
for e in EV:
    b = [TK[e[1], time.strftime("%Y-%m", time.gmtime(e[2]-900*q))].get(e[2]-900*q) for q in (1, 2, 3, 4)]
    if all(b): e[11] = sum(x[0] for x in b)/max(sum(x[1] for x in b), 1)
EV = [e for e in EV if e[11] is not None]; print("с покупками", len(EV)); CNT = 0
def ct(x, d): u, iv = np.unique(d, return_inverse=True); s = np.bincount(iv, x-x.mean()); return x.mean()/max(math.sqrt((s**2).sum())/len(x), 1e-12)
def pick(w=None, q=None, lo=.09, hi=9, buy=(0, .5), ys=YS, half=None):
    o = []; la = {}
    for e in sorted(EV, key=lambda e: e[2]):
        if e[0] not in ys or (w is not None and e[4] != w) or (q is not None and e[3] != q) or not math.log(1+lo) <= e[5] < math.log(1+hi) or not buy[0] <= e[11] <= buy[1] or (half is not None and zlib.crc32(e[1].encode()) % 2 != half) or e[2]-la.get(e[1], 0) < 86400: continue
        la[e[1]] = e[2]; o.append(e)
    return o
def show(E, lab, c=6, sd=-1, ys=YS):
    global CNT; CNT += 1
    if len(E) < 8: print("  %-46s мало %d" % (lab, len(E))); return
    x = np.array([sd*e[c] for e in E])-.004; y = np.array([e[0] for e in E]); d = np.array([e[2]//604800 for e in E]); mo = collections.Counter(); [mo.update({time.strftime("%Y-%m", time.gmtime(e[2])): v*.1}) for e, v in zip(E, x)]; wm = min(mo, key=mo.get); s = np.sort(x); print("  %-46s %+.2f%% (t %+.1f) | %s | n %d, плюс %d%%, медиана %+.1f, без лучшей %+.2f, худшая %+.0f%%, хуже −50%%: %d, худший месяц %s %+.0f%% при ставке 10%%" % (lab, 100*x.mean(), ct(x, d), " ".join("%+.1f(%d)" % (100*x[y == a].mean(), (y == a).sum()) if (y == a).any() else "—" for a in ys), len(x), 100*(x > 0).mean(), 100*np.median(x), 100*s[:-1].mean(), 100*x.min(), (x < -.5).sum(), wm, 100*mo[wm]))
for w in (2, 1, 0, None):
    L = WN[w] if w is not None else "все"; print("\n"+L.upper()+", шорт через 15 минут на 24 часа"); [show(pick(w, q), f"час начат в :{15*q:02d}") for q in range(4)]; show(pick(w), "любая четверть, первый случай")
    if w == 1 or w == 0: show(pick(w, buy=(.5001, 1)), "соперник: взлёт С покупателями"); continue
    show(pick(w), "вход через 60 минут", 7); show(pick(w), "держать 12 часов", 8); show(pick(w), "держать 48 часов", 9); [show(pick(w, lo=a, hi=b), f"рост за час {int(100*a)}–{int(100*b) if b < 9 else '∞'}%") for a, b in ((.06, .09), (.07, 9), (.09, .12), (.12, .2), (.2, 9))]; [show(pick(w, buy=(0, b)), f"покупок до {int(100*b)}%") for b in (.48, .52)]; [show(pick(w, half=a), f"половина монет {a+1}") for a in (0, 1)]; show(pick(w, buy=(.5001, 1)), "соперник: взлёт С покупателями"); show(pick(w), "соперник: случайная монета того же мира", 10); show(pick(w), "обратная стрелка", 6, 1); show(pick(w, ys=(2020, 2021)), "2020–2021", ys=(2020, 2021))

print("\nКАРТА ВХОДОВ: вид × мир, 2022–2026")
for lab, lo, hi in (("Частый, 6–9%", .06, .09), ("Обычный, 9–20%", .09, .2), ("Резкий, 20%+", .2, 9), ("Обычный и резкий", .09, 9), ("Все от 6%", .06, 9)):
    for w in (None, 2, 1, 0): show(pick(w, lo=lo, hi=hi), f"{lab} | {WN[w] if w is not None else 'все'}"); E = pick(w, lo=lo, hi=hi); m = collections.Counter(time.strftime("%Y-%m", time.gmtime(e[2])) for e in E if e[0] == 2026); print("      в месяц за 2026: в среднем %.0f, от %d до %d" % (sum(m.values())/11, min(m.values() or [0]), max(m.values() or [0])))
btc = {}
for Y in (2020, 2021)+YS: m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); x = m["X"][2][[str(q) for q in m["names"]].index("BTC")]; x = x[np.isfinite(x)]; btc[Y] = x[-1]/x[0]
def eq(E, st, mx, c=6, sd=-1, seed=100.):
    """общий счёт: доля st от счёта на вход, не больше mx открытых"""
    ev = []; 
    for i, e in enumerate(E): ev += [(e[2]+900, 1, i), (e[2]+900+86400, 0, i)]
    cash = seed; op = {}; pk = seed; dd = 0; by = {}; mo = {}; n = 0
    for t, k, i in sorted(ev):
        if k and len(op) < mx: op[i] = cash*st; n += 1
        elif not k and i in op: p = op.pop(i)*(sd*E[i][c]-.004); cash += p; pk = max(pk, cash); dd = min(dd, cash/pk-1); m = time.strftime("%Y-%m", time.gmtime(t)); mo[m] = mo.get(m, 0)+p/max(cash-p, 1)
        by[time.gmtime(t).tm_year] = cash
        if cash <= 1: break
    return cash, dd, by, mo, n
print("\nДЕНЬГИ: 100 $, доля на вход и не больше 10 открытых; год к году")
for lab, lo, hi in (("Частый", .06, .09), ("Обычный", .09, .2), ("Резкий", .2, 9), ("Обычный и резкий", .09, 9), ("Все от 6%", .06, 9)):
    for st in (.05, .1):
        for nm_, c, sd in (("правило", 6, -1), ("случайная монета", 10, -1), ("обратная стрелка", 6, 1)):
            if nm_ != "правило" and st == .1: continue
            E = pick(lo=lo, hi=hi); o = []; 
            for y in YS: q = [e for e in E if e[0] == y]; r = eq(q, st, 10, c, sd); o.append("%d: %.0f $ (просадка %.0f%%)" % (y, r[0], 100*r[1]))
            r = eq(E, st, 10, c, sd); wm = min(r[3], key=r[3].get); print("  %-18s ставка %d%%, %-16s %s | подряд %.0f $, просадка %.0f%%, худший месяц %s %.0f%%, месяцев в минусе %d из %d" % (lab, 100*st, nm_, "; ".join(o), r[0], 100*r[1], wm, 100*r[3][wm], sum(v < 0 for v in r[3].values()), len(r[3])))
r = eq(pick(lo=.09, ys=(2020, 2021)), .05, 10); print("  2020–2021, обычный и резкий, 5%%: %.0f $, просадка %.0f%%" % (r[0], 100*r[1])); print("  биткоин, 100 $ на год:", {y: round(100*v) for y, v in btc.items()})
E_ = pick(2); print("\nсолисты по кварталам 2025–2026:", {k: "%+.1f%% (%d)" % (100*np.mean(v), len(v)) for k, v in sorted({q: [-e[6]-.004 for e in E_ if time.strftime("%Y", time.gmtime(e[2]))+"-%d" % ((time.gmtime(e[2]).tm_mon+2)//3) == q] for q in {time.strftime("%Y", time.gmtime(e[2]))+"-%d" % ((time.gmtime(e[2]).tm_mon+2)//3) for e in E_ if e[0] >= 2025}}.items())}); print("худшие:", ", ".join("%s %s −%d%%" % (e[1], time.strftime("%d.%m.%y", time.gmtime(e[2])), 100*e[6]) for e in sorted(E_, key=lambda e: -e[6])[:8])); print("проверок", CNT); print("конец")
