"""Долг: старое правило «корейского пампа» (ветка res, research/job_take.py) повторено на Gate, потом по одному отличию. PREREG_PUSH.md, раздел 8. Аргументы: запуск_Кореи запуск_мира"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
from lib import get, pmap, contracts, ts, S
import gzip
import lib
A = "https://download.gatedata.org/futures_usdt"; T0 = ts(2021, 12, 15); T1 = ts(2027, 1, 1); NH = (T1-T0)//3600; API0 = ts(2025, 12, 1); OLD0, OLD1 = ts(2025, 12, 19, 5), ts(2026, 12, 16, 12)
G, kc, ix = grid(RK, RW, ()); W = G["W"]; K = {}
for s in ("upbit", "bithumb"):
    for f in sorted(glob.glob(f"kr/**/kr15_{s}_*.npz", recursive=True)):
        q = np.load(f); assert int(q["T0"]) == T0; X = q["X"]; n = X.shape[2]//4*4
        for j, c in enumerate(q["names"]):
            a = X[j, 0, :n].reshape(-1, 4); v = np.nansum(X[j, 1, :n].reshape(-1, 4), 1); i = np.isfinite(a); k = 3-np.argmax(i[:, ::-1], 1); K[s, str(c)] = (np.where(i.any(1), a[np.arange(len(a)), k], np.nan).astype(float)[:NH], v.astype(float)[:NH], X[j, 0].copy(), np.nan_to_num(X[j, 1]).copy())
CT = {x["name"][:-5]: float(x.get("quanto_multiplier") or 0) for x in contracts()}; cs = sorted({c for _, c in K if c != "USDT"}); CT_OLD = {c: float((r or {}).get("quanto_multiplier") or 0) for c, r in pmap(lambda c: (c, get(f"{lib.G}/futures/usdt/contracts/{c}_USDT", tries=2)), [c for c in cs if c not in CT], 12)}; CT_OLD = {c: v for c, v in CT_OLD.items() if v}; print("размер контракта у снятых отдаёт биржа:", len(CT_OLD)); print("пар Кореи", len(K), "монет", len(cs), "из них фьючерс Gate сейчас", sum(c in CT for c in cs), flush=True); MO = [f"{y}{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if 202112 <= y*100+m <= 202611]
def gate(c):
    """часы Gate: верх, низ, конец, оборот $; фандинг накопленный; до 12.2025 — архив, потом API биржи"""
    H = np.full((3, NH), np.nan); V = np.zeros(NH); f = np.zeros(NH+1); m = CT.get(c) or CT_OLD.get(c) or 0.; nz = 0
    miss = 0
    for q in reversed(MO):
        b = get(f"{A}/candlesticks_1h/{q}/{c}_USDT-{q}.csv.gz", raw=True, tries=3)
        if not b:
            miss += 1
            if nz and miss >= 12: break
            continue
        miss = 0
        for l in gzip.decompress(b).decode().splitlines():
            p = l.split(",")
            try: k = (int(float(p[0]))-T0)//3600
            except ValueError: continue
            if 0 <= k < NH and T0+k*3600 < API0: H[:, k] = float(p[3]), float(p[4]), float(p[2]); V[k] = float(p[1])*(m or 1.)*float(p[2]); nz += 1
        b = get(f"{A}/funding_applies/{q}/{c}_USDT-{q}.csv.gz", raw=True, tries=3)
        for l in (gzip.decompress(b).decode().splitlines() if b else ()):
            p = l.split(",")
            try: t = int(float(p[0]))
            except ValueError: continue
            if T0 <= t < API0: f[(t-T0)//3600] += float(p[1])
    if c in CT:
        a = API0
        while a < T1:
            b = min(T1-3600, a+1900*3600)
            for x in get(f"{lib.G}/futures/usdt/candlesticks", contract=c+"_USDT", interval="1h", **{"from": a, "to": b}) or []:
                k = (int(x["t"])-T0)//3600
                if 0 <= k < NH: H[:, k] = float(x["h"]), float(x["l"]), float(x["c"]); V[k] = float(x.get("sum") or 0); nz += 1
            a = b+3600
        a = API0
        while a < T1:
            for x in get(f"{lib.G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(T1, a+30*86400)-1}) or []:
                k = (int(x["t"])-T0)//3600
                if 0 <= k < NH: f[k] += float(x["r"])
            a += 30*86400
    return (c, H, V, np.cumsum(f)) if nz else None
t_ = time.time(); GA = {r[0]: r[1:] for r in pmap(gate, cs, 24) if r}; print("Gate: монет с данными", len(GA), "снятых с Gate", sum(c not in CT for c in GA), "| минут %.0f" % ((time.time()-t_)/60), "| архив до 12.2025 есть у", sum(np.isfinite(g[0][2, :(API0-T0)//3600]).any() for g in GA.values()), flush=True)
bq = {c: G["Q7"][G["bix"][i]] for c, i in ix.items()}; WC = {c: ffill(W[i, 2:3].astype(float))[0] for c, i in ix.items()}; bt = WC["BTC"]
rt = [np.nanmedian(np.where(GA[c][1] > 0, GA[c][1], np.nan))*24/np.nanmedian(bq[c]) for c in GA if c in CT and c in bq and np.nanmedian(bq[c]) > 0]; RT = float(np.nanmedian(rt)); un = [c for c in GA if c not in CT and c not in CT_OLD]; print("оборот Gate к Binance, середина %.3f; размер контракта неизвестен у" % RT, len(un), un)
for c in un:                                                                                         # снятые с неизвестным размером: оборот приравнен к обычной доле от Binance
    g = np.isfinite(GA[c][0][2]); q = bq.get(c); GA[c][1][:] *= (RT*np.nanmedian(q[:NH][g[:len(q)]])/24/np.nanmedian(GA[c][1][g])) if q is not None and g.any() and np.nanmedian(GA[c][1][g]) > 0 else 0.
U = {}
for s in ("upbit", "bithumb"):
    u = K[s, "USDT"][0].copy(); b = K[s, "BTC"][0]/bt[3::4][:NH]; print(s, "USDT с", DAY(T0+3600*int(np.argmax(np.isfinite(u)))), "расхождение с курсом по биткоину %.2f%%" % (100*np.nanmedian(np.abs(u/b-1)))); U[s] = np.where(np.isfinite(u), u, b)
GV = {c: np.convolve(np.nan_to_num(g[1]), np.ones(24))[:NH] for c, g in GA.items()}; FST = {c: int(np.argmax(np.isfinite(g[0][2]))) for c, g in GA.items()}
BASE = dict(uni="gate", wr="gate", px="gate", quarter=False, dup=False, ff=True, slip=.01, fund=True)
def signals(o):
    """сигналы: (час, биржа, монета); правила старого расчёта"""
    E = []
    for (s, c), (k, v, k15, v15) in K.items():
        if c == "USDT" or c not in GA or c == "AVNT" and o.get("no"): continue
        if o["uni"] != "gate" and c not in ix: continue
        g = GA[c][0][2]; u = U[s]; avg = np.convolve(v, np.ones(168))[:NH]/168
        with np.errstate(all="ignore"):
            if not o["quarter"]:
                ur = np.r_[np.nan, k[1:]/k[:-1]-1]; w = WC[c][3::4][:NH] if o["wr"] == "bin" and c in ix else g; gr = np.r_[np.nan, w[1:]/w[:-1]-1]; r = k/u/g; h = (ur >= .03) & (v/u >= 3e5) & (np.r_[0, avg[:-1]] > 0) & (v >= 5*np.r_[np.inf, avg[:-1]]) & (ur-gr >= .02) & (r >= .8) & (r <= 1.25); H = np.where(h)[0]; q = H
            else:
                kk = ffill(k15[None].astype(float))[0]; n = NH*4; v4 = np.convolve(v15, np.ones(4))[:n]; a7 = np.convolve(v15, np.ones(672))[:n]/168; w = WC[c][:n]; kk = kk[:n]; ur = np.r_[[np.nan]*4, kk[4:]/kk[:-4]-1]; gr = np.r_[[np.nan]*4, w[4:]/w[:-4]-1]; u4 = np.repeat(u, 4); r = kk/u4/np.repeat(ffill(g[None])[0], 4); h = (ur >= .03) & (v4/u4 >= 3e5) & (np.r_[[0]*4, a7[:-4]] > 0) & (v4 >= 5*np.r_[[np.inf]*4, a7[:-4]]) & (ur-gr >= .02) & (r >= .8) & (r <= 1.25); q = np.where(h)[0]; H = (q+1)//4-1
        fk = int(np.argmax(np.isfinite(k))); last = -10**9; B = bq.get(c) if o["uni"] == "big" else None
        for i, z in zip(H, q):
            if i < max(336, fk+336, FST[c]+336) or i >= NH-2 or not GV[c][i] >= 1e6: continue
            if B is not None and not B[i] >= 3e6: continue
            zz = z if o["quarter"] else 4*z+3
            if zz-last < 96: continue
            last = zz; E.append((int(zz), s, c))
    E.sort()
    if o["dup"]:
        L = {}; B = []
        for e in E:
            if e[0]-L.get(e[2], -999) >= 96: L[e[2]] = e[0]; B.append(e)
        E = B
    return E
def run(o):
    """→ время сигнала, итог, монета, пропущено фандингом"""
    R = []; sk = 0; lost = 0
    for z, s, c in signals(o):
        f = GA[c][2]; z1 = z+4; he = (z1+1)//4                                                                             # вход — конец следующего часа; he — граница часа входа
        if he+72 >= NH: continue
        if o["ff"] and ((f[he]-f[he-24])*100 <= -2 or (lambda d: len(d) and 300*d[-1] <= -2)(np.diff(f[max(he-9, 0):he+1])[np.abs(np.diff(f[max(he-9, 0):he+1])) > 0])): sk += 1; continue
        if o["px"] == "bin" and c in ix:
            p = W[ix[c], 2, z1]; h = W[ix[c], 0, z1+1:z1+289].astype(float); cl = W[ix[c], 2, z1+1:z1+289].astype(float); d = 4
        else: g = GA[c][0]; e = he-1; p = g[2, e]; h = g[0, e+1:e+73]; cl = g[2, e+1:e+73]; d = 1
        if not np.isfinite(p) or len(cl) < 72*d or not np.isfinite(cl).all(): lost += 1; continue
        a = np.where(h >= p*1.2)[0]; k = (a[0] if len(a) else len(cl)-1); r = -(.2+o["slip"]) if len(a) else 1-cl[-1]/p; fx = f[min(he+(k+1+d-1)//d, NH-1)]-f[he]; R.append((T0+(z+1)*900-3600, r-COST+(fx if o["fund"] else 0), c, s, fx, GV[c][he-1]))
    return R, sk, lost
def show(nm, R, lo, hi):
    g = [r for r in R if lo <= r[0] < hi]; x = np.array([r[1] for r in g]); t = np.array([r[0] for r in g]); return "%-44s %s" % (nm, line("", x, t) if len(x) >= 20 else "n %d%s" % (len(x), ", %+.2f%%" % (100*x.mean()) if len(x) else ""))
PER = (("время старого расчёта 19.12.2025–16.12.2026", OLD0, OLD1-4*86400+86400), ("невиданное: 2022 — 19.12.2025", T0, OLD0), ("невиданное: после 13.12.2026", OLD1-3*86400, T1))
R0, sk, lost = run(BASE); print("\nПОВТОР. Было: 545 сделок, +5.13%, t 5.36, в плюсе 67%. пропуск фандинга", sk, "дыры в свечах", lost); [print("  ", show(a, R0, b, c)) for a, b, c in PER]
m = collections.defaultdict(list); [m[DAY(r[0])[:7]].append(r[1]) for r in R0]; print("   по месяцам:", " ".join("%s:%+.1f(%d)" % (k[2:], 100*np.mean(v), len(v)) for k, v in sorted(m.items())))
try:
    OT = json.load(open("step2/old_take.json")); a = collections.Counter(x[0] for x in OT); b = collections.defaultdict(list); [b[time.strftime("%Y-%m-%d %H:00", time.gmtime(r[0]))].append(100*r[1]) for r in R0]; c = [(x[1], min(b[x[0]], key=lambda v: abs(v-x[1]))) for x in OT if x[0] in b]; d = np.array(c); print("   сверка со старым списком: совпало по часу %d из %d; старый итог %+.2f%%, мой %+.2f%%, середина разницы %.2f п.п.; не нашёл %+.2f%%" % (len(c), len(OT), d[:, 0].mean(), d[:, 1].mean(), np.median(np.abs(d[:, 0]-d[:, 1])), np.mean([x[1] for x in OT if x[0] not in b]) if len(c) < len(OT) else 0))
except Exception as e: print("   сверка не вышла:", repr(e)[:200])
V = [("без фандинга в итоге (проверка старого кода)", dict(fund=False)), ("1а. только монеты, что есть на Binance", dict(uni="bin")), ("1б. Binance, оборот от 3 млн $ в сутки", dict(uni="big")), ("2. цены входа, стопа, выхода с Binance (монеты Binance)", dict(uni="bin", px="bin")), ("3. ход мира в сигнале по Binance (монеты Binance)", dict(uni="bin", wr="bin")), ("4. сигнал на любой четверти часа (монеты Binance)", dict(uni="bin", px="bin", wr="bin", quarter=True)), ("4а. то же на ровном часу", dict(uni="bin", px="bin", wr="bin")), ("5. монета на двух биржах — одна сделка", dict(dup=True)), ("6. без пропуска дорогого фандинга", dict(ff=False)), ("7. стоп без лишнего 1%", dict(slip=0.)), ("ВСЕ сразу (как в fire_e)", dict(uni="big", px="bin", wr="bin", quarter=True, dup=True, ff=False, slip=0.))]
print("\nПО ОДНОМУ ОТЛИЧИЮ"); OUT = {"повтор": R0}
for nm, d in V:
    R, sk, lost = run({**BASE, **d}); OUT[nm] = R; print(nm, "| пропуск фандинга", sk, "дыры", lost); [print("     ", show(a, R, b, c)) for a, b, c in PER]
print("\nКТО КОРМИТ (повтор, время старого расчёта | невиданное до 19.12.2025)")
for nm, f in (("есть на Binance", lambda r: r[2] in ix), ("нет на Binance", lambda r: r[2] not in ix), ("Upbit", lambda r: r[3] == "upbit"), ("Bithumb", lambda r: r[3] == "bithumb"), ("оборот Gate 1–3 млн $", lambda r: r[5] < 3e6), ("3–10 млн $", lambda r: 3e6 <= r[5] < 1e7), ("от 10 млн $", lambda r: r[5] >= 1e7), ("фандинг за сделку хуже −1%", lambda r: r[4] < -.01), ("фандинг не хуже −1%", lambda r: r[4] >= -.01)): g = [r for r in R0 if f(r)]; print("  ", nm); [print("     ", show(a, g, b, c)) for a, b, c in PER[:2]]
for nm, lo, hi in PER[:2]: g = [r for r in R0 if lo <= r[0] < hi]; C = collections.defaultdict(float); [C.__setitem__(r[2], C[r[2]]+r[1]) for r in g]; w = sorted(C.items(), key=lambda a: -a[1]); print("  ", nm, "средний фандинг за сделку %+.2f%%; лучшие монеты:" % (100*np.mean([r[4] for r in g])), " ".join("%s %+.0f%%" % (a, 100*b) for a, b in w[:8]), "| худшие:", " ".join("%s %+.0f%%" % (a, 100*b) for a, b in w[-6:]), "| без 10 лучших монет %+.2f%%" % (100*np.mean([r[1] for r in g if r[2] not in {a for a, _ in w[:10]}])))
rg = np.random.default_rng(5); print("\nСЛУЧАЙНЫЙ ЧАС тех же монет в те же полтора месяца (шорт 72 ч, стоп 20%)")
for nm, lo, hi in PER[:2]:
    x = []
    for r in [r for r in R0 if lo <= r[0] < hi]:
        for d in rg.integers(-20*24, 20*24, 4):
            e = (r[0]-T0)//3600+1+int(d); g = GA[r[2]][0]; f = GA[r[2]][2]
            if e < 1 or e+73 >= NH or abs(d) < 24 or not np.isfinite(g[2, e:e+73]).all(): continue
            p = g[2, e]; a = np.where(g[0, e+1:e+73] >= 1.2*p)[0]; k = a[0]+1 if len(a) else 72; x.append((T0+e*3600, (-.21 if len(a) else 1-g[2, e+72]/p)-COST+f[e+1+k]-f[e+1]))
    x = np.array(x); print("  ", nm, line("", x[:, 1], x[:, 0].astype(int)))
os.makedirs("give", exist_ok=True); json.dump({k: [[int(r[0]), round(float(r[1]), 5), r[2], r[3], round(float(r[4]), 5)] for r in v] for k, v in OUT.items()}, open("give/push_kr.json", "w"), ensure_ascii=False)
