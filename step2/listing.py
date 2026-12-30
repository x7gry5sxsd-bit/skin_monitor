from lib import *
import bisect
KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}; now = int(time.time())//3600*3600; A0 = ts(2025, 11, 1); LIVE0 = ts(2026, 11, 2); A = "https://download.gatedata.org/futures_usdt/candlesticks_5m"
CT = {x["name"][:-5]: int(x.get("create_time") or x.get("launch_time") or 0) for x in contracts()}
def tt(x): return int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())
def first(a):
    s, c = a; to = None; o = []
    while True:
        p = dict(market=f"KRW-{c}", count=200); time.sleep(.12)
        if to: p["to"] = to
        d = get(f"{KR[s]}/candles/days", **p)
        if not isinstance(d, list) or not d: break
        o += d; m = min(tt(x) for x in d)
        if len(d) < 200 or m < A0-86400: break
        to = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(m))
    if not o or min(tt(x) for x in o) < A0: return None
    d0 = min(tt(x) for x in o); h = get(f"{KR[s]}/candles/minutes/5", market=f"KRW-{c}", count=200, to=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(d0+200*300)))
    k = sorted((tt(x), float(x["trade_price"]), float(x["candle_acc_trade_price"])) for x in h or [] if tt(x) >= d0-86400)
    if not k: h = get(f"{KR[s]}/candles/minutes/60", market=f"KRW-{c}", count=48, to=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(d0+2*86400))); k = sorted((tt(x), float(x["trade_price"]), float(x["candle_acc_trade_price"])) for x in h or [])
    if not k: return None
    t0 = k[0][0]; e = [p for t, p, v in k if t < t0+3600]; return {"s": s, "c": c, "t": t0, "p1ч": e[-1] if e else None, "krw_млн_1ч": sum(v for t, p, v in k if t < t0+3600)/1e6}
L = []
for s in KR:
    ms = sorted({m["market"][4:] for m in get(f"{KR[s]}/market/all") or [] if m["market"].startswith("KRW-")}); g = [c for c in ms if c in CT]; r = [x for x in pmap(first, [(s, c) for c in g], 3) if x]; print(s, "рынков KRW", len(ms), "с фьючерсом Gate", len(g), "новых с", day(A0), len(r), flush=True); L += r
L.sort(key=lambda x: x["t"]); usdt = {}
def kusdt(s, t):
    d = get(f"{KR[s]}/candles/minutes/60", market="KRW-USDT", count=1, to=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t+3600))); return float(d[0]["trade_price"]) if d else None
def arch(a):
    c, m = a; b = get(f"{A}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=2); o = {}
    if b:
        for l in gzip.decompress(b).decode().splitlines():
            p = l.split(",")
            try: o[int(float(p[0]))] = (float(p[5]), float(p[3]), float(p[4]), float(p[2]), float(p[1]))      # время, объём, закрытие, высокая, низкая, открытие
            except Exception: pass
    return o
def load(x):
    c, t = x["c"], x["t"]; o = {}; a, b = t-8*86400, min(now, t+8*86400); u = a
    ms = sorted({time.strftime("%Y%m", time.gmtime(q)) for q in range(int(a), int(b)+1, 43200)})
    for m in ms: o.update(arch((c, m)))
    if b > now-34*86400: o.update(gcandles(c+"_USDT", "5m", max(a, now-34*86400), b))
    x["шаг"] = 300
    if not any(t+3600 <= q < t+3900 for q in o): o = gcandles(c+"_USDT", "1h", a, b); x["шаг"] = 3600
    f = {}
    for q in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": int(t-3*86400), "to": int(b)}) or []: f[int(q["t"])] = float(q["r"])
    d = gcandles(c+"_USDT", "1h", t-8*86400, t+7200); x["K"] = {q: v for q, v in o.items() if a <= q <= b}; x["F"] = sorted(f.items()); x["H1"] = d; return x
L = [x for x in pmap(load, L, 6) if x]
def px(K, st, t):
    for d in range(0, 7): 
        v = K.get(t//st*st + d*st)
        if v: return v[0]
def run(x, delay=3600, hold=168, sl=.28, usd=300, add=150, second=None, add2=150, tp=None, filt=True):
    K, st = x["K"], x["шаг"]; t0 = (x["t"]+delay)//st*st; p0 = px(K, st, t0)
    if not p0: return None
    F = x["F"]; r24 = sum(r for t, r in F if t0-86400 < t <= t0)*100; nx = [r for t, r in F if t > t0][:1]; iv = [b[0]-a[0] for a, b in zip(F, F[1:]) if b[0] > t0-86400][:1]; cur = nx[0]*100*86400/iv[0] if nx and iv else 0.0
    q = {"вход": p0, "фанд24_%": r24, "фанд_сейчас_%/сут": cur, "пропуск": r24 <= -2 or cur <= -2}
    if q["пропуск"] and filt: return q
    n = usd/p0; cost = usd; fu = 0.0; end = t0+hold*3600; full = now >= end; P = []; done = None; T = sorted(k for k in K if t0 <= k < end); ad = add > 0; s2 = second and add2 > 0; fi = [(t, r) for t, r in F if t0 < t <= end]; j = 0; hi = lo = 0.0
    for k in T:
        o, h, l, c, _ = K[k]
        if ad and k >= t0+24*3600:
            ad = False
            if o >= p0: n += add/o; cost += add; q["добор24"] = o
        if s2 and k >= second: s2 = False; n += add2/o; cost += add2; q["добор2"] = o
        while j < len(fi) and fi[j][0] <= k: fu += fi[j][1]*n*o; j += 1
        av = cost/n; hi = max(hi, h/p0-1); lo = min(lo, l/p0-1); P.append(((k-t0)/3600, 1-c/av))
        if h >= av*(1+sl): done = ("стоп", k, av*(1+sl)*1.01); break
        if tp and l <= av*(1-tp): done = ("тейк", k, av*(1-tp)); break
    if not done:
        if not T: return None
        done = ("время" if full else "ещё открыта", T[-1], K[T[-1]][3])
    q.update({"исход": done[0], "часов": (done[1]-t0)/3600, "выход": done[2], "вложено": cost, "фандинг_$": fu, "итог_$": cost-n*done[2]+fu-.004*cost, "против_%": 100*hi, "за_%": -100*lo, "путь": P}); q["итог_%"] = 100*q["итог_$"]/cost; return q
by = collections.defaultdict(list)
for x in L: by[x["c"]].append(x)
for c, v in by.items():
    v.sort(key=lambda x: x["t"])
    for i, x in enumerate(v): x["номер"] = i+1; x["второй"] = next((y["t"]+3600 for y in v[i+1:] if y["t"]-x["t"] <= 5*86400), None); x["повтор"] = i > 0 and x["t"]-v[i-1]["t"] <= 5*86400
for x in L:
    H = x["H1"]; t1 = (x["t"]+3600)//3600*3600; g = lambda d: H.get(t1-d*3600, (None,)*5)[0]; a = g(0)
    for nm, h in (("рост1", 1), ("рост24", 24), ("рост72", 72), ("рост168", 168)): x[nm] = 100*(a/g(h)-1) if a and g(h) else None
    pre = [v[4] for q, v in H.items() if x["t"]-7*86400 <= q < x["t"]-86400]; x["оборот_сут_млн"] = sum(pre)/len(pre)*24/1e6 if len(pre) > 48 else None; u = kusdt(x["s"], x["t"]+3600); x["переплата_%"] = 100*(x["p1ч"]/u/a-1) if u and a and x["p1ч"] else None; x["возраст_Gate_дн"] = (x["t"]-CT[x["c"]])/86400
keep = lambda x: {k: v for k, v in x.items() if k not in ("K", "F", "H1")}
HI = [x for x in L if x["t"] < LIVE0-0 and not x["повтор"] and x["возраст_Gate_дн"] >= 1]; LV = [x for x in L if x["t"] >= LIVE0]; print("история: событий", len(HI), "| живой период: рынков", len(LV))
def desc(nm, a, g): a = np.array(a, float); h = len(a)//2; print(f"  {nm}: n {len(a)}, среднее {a.mean():+.2f}%, медиана {np.median(a):+.2f}%, t {ct(a, g):.2f}, в плюсе {100*(a>0).mean():.0f}%, половины {a[:h].mean():+.2f}/{a[h:].mean():+.2f}, худший {a.min():+.0f}%")
W = lambda x: x["t"]//604800
R = [(x, run(x, second=x["второй"], filt=False)) for x in HI]; R = [(x, r) for x, r in R if r and r["исход"] != "ещё открыта"]; print("\nИСТОРИЯ, нынешние правила без фильтра фандинга"); desc("все", [r["итог_%"] for x, r in R], [W(x) for x, r in R]); print("  исходы", collections.Counter(r["исход"] for x, r in R), "итог $", round(sum(r["итог_$"] for x, r in R)))
print("\nЛ1. Фильтр фандинга")
for nm, f in (("взятые", False), ("пропущенные", True)):
    k = [(x, r) for x, r in R if r["пропуск"] == f]
    if len(k) > 3: desc(nm, [r["итог_%"] for x, r in k], [W(x) for x, r in k]); print("     фандинг в среднем $", round(np.mean([r["фандинг_$"] for x, r in k]), 1), "стопов", sum(r["исход"] == "стоп" for x, r in k))
print("\nЛ2. Раннее закрытие против «держать»")
for tp in (.05, .10, .20):
    a = [run(x, second=x["второй"], filt=False, tp=tp)["итог_$"]/3 for x, r in R]; b = [r["итог_$"]/3 for x, r in R]; g = [W(x) for x, r in R]; desc(f"тейк {100*tp:.0f}% (на 300 $)", a, g); d = np.array(a)-np.array(b); print("     разность %+.2f, t %.2f" % (d.mean(), ct(d, g)))
print("\nПуть среднего итога по часам (без издержек):"); hs = (1, 6, 12, 24, 48, 72, 96, 120, 144, 167); pt = np.array([[next((v for h, v in reversed(r["путь"]) if h <= q), 0) for q in hs] for x, r in R]); print("  ", {h: f"{100*m:+.1f}%" for h, m in zip(hs, pt.mean(0))})
print("\nЛ3. Что отличает лучшие (история)")
from scipy.stats import rankdata
FE = {"а рост 24 ч": ("рост24", 1), "б переплата": ("переплата_%", 1), "в малый оборот": ("оборот_сут_млн", -1), "г первый листинг": (None, 1), "д фандинг ≥ −0,3%": (None, 1)}
for nm, (k, s) in FE.items():
    z = [(x, r, x[k] if k else (float(x["номер"] == 1) if nm[0] == "г" else float(r["фанд24_%"] >= -.3))) for x, r in R]; z = [q for q in z if q[2] is not None]; y = rankdata([q[1]["итог_%"] for q in z]); v = s*rankdata([q[2] for q in z]); g = [W(q[0]) for q in z]
    if len(set(v)) < 2: print("  ", nm, "нет разнообразия"); continue
    b, t = slope_t(y/len(y), v/len(v), g); h = len(z)//2; c = [np.corrcoef(v[a_], y[a_])[0, 1] for a_ in (slice(0, h), slice(h, None))]; m = v > np.median(v) if k else v == v.max(); it = np.array([q[1]["итог_%"] for q in z]); print(f"   {nm}: n {len(z)}, связь {np.corrcoef(v, y)[0,1]:+.2f} (половины {c[0]:+.2f}/{c[1]:+.2f}), t {t:.2f}; лучшая сторона {it[m].mean():+.1f}% (n {m.sum()}), другая {it[~m].mean():+.1f}%")
print("\nЖИВОЙ ПЕРИОД, восстановление по правилам на дату"); Z = []
for x in LV:
    d = x["t"]; dl = 0 if d < ts(2026, 11, 28, 8) else 3600; v26 = d >= ts(2026, 11, 13); v27 = d >= ts(2026, 11, 22); r = run(x, delay=dl, hold=168 if v26 else 72, sl=.28 if v26 else .20, usd=300 if v27 else 200, add=(150 if v27 else 100) if v26 else 0, second=x["второй"] if d >= ts(2026, 11, 28, 8) else None, filt=d >= ts(2026, 12, 4, 5)); n = run(x, second=x["второй"], filt=False)
    x["r"] = r; x["n"] = n; st = "повтор той же монеты" if x["повтор"] else "нет цен Gate на входе" if not r else "ПРОПУСК фандинг" if "исход" not in r else r["исход"]; Z.append(x); f = lambda q: "—" if q is None else f"{q:+.1f}"
    print(time.strftime("%d.%m %H:%M", time.gmtime(d+3*3600)), x["c"], x["s"], f"№{x['номер']}", "|", st, "|", "итог %+.1f$ (%+.1f%%), вход %.6g выход %.6g, часов %.0f, против %+.0f%%, за %+.0f%%, фандинг %+.1f$%s%s" % (r["итог_$"], r["итог_%"], r["вход"], r["выход"], r["часов"], r["против_%"], r["за_%"], r["фандинг_$"], ", добор" if "добор24" in r else "", ", добор2" if "добор2" in r else "") if r and "исход" in r else "", "| рост 1/24/72/168 ч:", f(x["рост1"]), f(x["рост24"]), f(x["рост72"]), f(x["рост168"]), "| переплата", f(x["переплата_%"]), "| оборот млн", f(x["оборот_сут_млн"]), "| фандинг сутки/сейчас", "%.2f/%.2f" % (r["фанд24_%"], r["фанд_сейчас_%/сут"]) if r else "", "| держать по нынешним:", f(n and n.get("итог_%")), n and n.get("исход"))
q = [x for x in Z if x["r"] and "исход" in x["r"] and not x["повтор"]]; print("сделок по правилам", len(q), "итог $", round(sum(x["r"]["итог_$"] for x in q), 1), "исходы", collections.Counter(x["r"]["исход"] for x in q), "| вживую: 17, +329.80, по времени 2, стоп 1, прочее 14")
out("listing", "history", [{**keep(x), "r": {k: v for k, v in r.items()}} for x, r in R]); out("listing", "live", [keep(x) for x in Z])
