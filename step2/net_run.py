"""Прогон сетей: месяц и доля монет из аргумента «ГГГГММ:доля/всего[:дни]». Этап 1 — все наборы; этап 2 (файл step2/NETFIN) — один набор и разрезы."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]; import pickle, warnings, gc, resource; warnings.simplefilter("ignore")
from lib import *
import net as X, netwx as W, netrun as N
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=48, pool_maxsize=48)); A = X.A; a = sys.argv[1].split(":"); BAD = a[0][0] == "b"; m = a[0].lstrip("b"); sh, K = map(int, a[1].split("/")); y, mm = int(m[:4]), int(m[4:]); T0 = ts(y, mm, 1); T1 = ts(y+(mm == 12), mm % 12+1, 1); pm = f"{y-(mm == 1)}{(mm-2)%12+1:02d}"; TM = ts(int(pm[:4]), int(pm[4:]), 1)
D = [T0+86400*(int(x)-1) for x in a[2].split(",")] if len(a) > 2 and a[2] else [T0+86400*i for i in range(0, 31, 3) if T0+86400*i < T1]
LADR = os.environ.get("NETPH") == "3"; CF_ = N.LAD if LADR else N.CFG; FIN = json.load(open("step2/NETFIN")) if os.path.exists("step2/NETFIN") and os.environ.get("NETPH") == "2" else None
UN = json.load(open("step2/out/net_wx/universe.json")); U2 = json.load(open("step2/out/net_uni2/universe.json")); un = json.load(open("step2/out/net_bad/universe.json"))["bad"+m] if BAD else [d for d in UN[m] if d["оборот"] > 0]; L = [d for d in un if d["спред"] >= 4][:200]+([] if BAD else [d for d in U2["gone"+m] if d["спред"] >= 4]); CT = {x["name"][:-5]: x for x in get(f"{G}/futures/usdt/contracts")}; L = [d for d in L if len(a) < 4 or bool(d["трад"]) == (a[3] == "t")][sh::K]; mod = pickle.load(open("step2/out/net_wx/wx.pkl", "rb"))["mod"]; print(m, "монет", len(L), "дней", len(D), flush=True); t_0 = time.time()
gz = lambda u, tries=4: (lambda b: gzip.decompress(b) if b else None)(get(u, raw=True, tries=tries)); raw = lambda u, tries=3: get(u, raw=True, tries=tries)
cn = lambda c: W.candles([get(f"{A}/candlesticks_1m/{q}/{c}_USDT-{q}.csv.gz", raw=True, tries=4) for q in (pm, m)], TM, T1)
BR = W.base(cn("BTC")); b = np.frombuffer(gz(f"{A}/trades/{m}/BTC_USDT-{m}.csv.gz"), np.uint8); BO = X.parse_tr(b); del b; BG = {}
for d in D: BG[d] = N.btc_grid(BO, d)
del BO; print("биткоин готов", round(time.time()-t_0), flush=True); M, Z, F, ST, TR = [], [], [], [], []
ex = ThreadPoolExecutor(24); cx = ThreadPoolExecutor(4)
for ci, u in enumerate(L):
    c = u["c"]; QM = float(CT[c]["quanto_multiplier"] or 0) if c in CT else 0; mn = float(CT[c].get("order_size_min") or 1) if c in CT else 1
    try:
        O = cn(c); tr = gz(f"{A}/trades/{m}/{c}_USDT-{m}.csv.gz")
        if O is None or tr is None: continue
        if not QM: QM = 10.**round(-math.log10(np.median(O[:, 3])))                    # снята с тех пор: размер контракта не отдают, беру такой, чтобы контракт стоил около 1 $
        R = W.base(O); tr = X.parse_tr(np.frombuffer(tr, np.uint8)); fa = gz(f"{A}/funding_applies/{m}/{c}_USDT-{m}.csv.gz", 2); fund = [tuple(map(float, l.split(",")[:2])) for l in (fa or b"").decode().splitlines() if l]
    except Exception as e: print("нет", c, repr(e)[:100]); continue
    days = [d for d in D if (O[(d-TM)//60-1440:(d-TM)//60, 4] > 0).sum() > 300]; fl = {(d, h): ex.submit(raw, f"{A}/orderbooks/{m}/{c}_USDT-{time.strftime('%Y%m%d', time.gmtime(d))}{h:02d}.csv.gz", 3) for d in days for h in range(24)}
    for d in days:
        try: g = N.day([(lambda b: gzip.decompress(b) if b else None)(fl.pop((d, h)).result()) for h in range(24)], tr, R, BR, mod, d, TM, int(u["трад"]), BG.get(d), fund, deep=LADR or FIN is not None)
        except Exception as e: print("сбой", c, d, repr(e)[:120]); continue
        if g is None: continue
        px = float(np.exp(np.median(g["lm"])))*g["tick"]; 
        if QM*px*mn > 50: continue
        U = max(round(50/(QM*px*mn)), 1)*QM*px*mn; sp = float(np.median((1e4*(g["BA"]-g["BB"])/((g["BB"]+g["BA"])/2+g["lo"]))[g["v"]])); M.append((c, d, sp, float(np.median(g["WW"][1])), float(np.median(g["WW"][2])), float(g["v"].mean()), len(g["tt"]), float(np.abs(g["tq"]).sum()*QM*px), int(u["трад"]), g["tick"]/px*1e4)); F.append(N.fisher(g, QM).astype(np.float32))
        if FIN is None:
            z = np.zeros((len(CF_), 9), np.float32)
            def go(i):
                r, qt = (N.run4 if LADR else N.run)(g, CF_[i], U, QM)
                if len(r): p = 1e4*r[:, 3]; cs = np.cumsum(p); z[i] = (len(p), p.sum(), (p**2).sum(), p.min(), (r[:, 4] > 0).sum(), qt/7200, (cs-np.maximum.accumulate(np.maximum(cs, 0))).min(), (p > 0).sum(), r[:, 7].sum()/U)
                else: z[i, 5] = qt/7200
            list(cx.map(go, range(len(CF_))))
            Z.append(z)
        else:
            import netfin; netfin.day(FIN, g, c, d, U, QM, px, TR, N, X)
    del tr, R, O; gc.collect()
    if ci % 5 == 0: print(ci, c, "монето-дней", len(M), round(time.time()-t_0), "память ГБ", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, 1), flush=True)
os.makedirs("art", exist_ok=True); pickle.dump(dict(M=M, Z=np.stack(Z) if Z else None, F=np.stack(F) if F else None, TR=TR), open(f"art/{a[0]}_{''.join(a[3:])}{sh}.pkl", "wb")); print("готово", len(M), round(time.time()-t_0))
