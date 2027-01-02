"""Стрелка сделки, часть 2: съёмка взлётов по минутам, от −240 до +1460. PREREG_HELM.md. Аргумент: кусок/всего"""
import sys, io, os, zipfile, time, math, json, collections, threading, warnings; warnings.simplefilter("ignore"); KP, KN = map(int, sys.argv[1].split("/"))
import numpy as np, requests
from concurrent.futures import ThreadPoolExecutor
EV = json.load(open("step2/out/helm_a/ev.json")); EV = EV[len(EV)*KP//KN:len(EV)*(KP+1)//KN]; A = "https://data.binance.vision/data/"; TL = threading.local(); DAY = lambda d: time.strftime("%Y-%m-%d", time.gmtime(d*86400)); B0, B1 = 240, 1460; t_ = time.time()
def zget(u):
    if not hasattr(TL, "s"): TL.s = requests.Session()
    for a in range(4):
        try:
            r = TL.s.get(u, timeout=60)
            if r.status_code == 404: return None
            if r.status_code == 200: z = zipfile.ZipFile(io.BytesIO(r.content)); return z.read(z.namelist()[0]).decode()
        except Exception: pass
        time.sleep(1+2*a)
def kl(path, s, d, full=True):
    """сутки по минутам: o h l c q bq"""
    b = zget(f"{A}{path}/{s}/1m/{s}-1m-{DAY(d)}.zip"); 
    if b is None: return None
    X = np.full((6, 1440), np.nan, np.float64)
    for l in b.split("\n"):
        if l[:1].isdigit(): p = l.split(","); t = float(p[0]); t = t/(1e3 if t < 1e14 else 1e6); k = int(t//60) % 1440; X[:, k] = (float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7]), float(p[10]))
    return X
def met(s, d):
    b = zget(f"{A}futures/um/daily/metrics/{s}/{s}-metrics-{DAY(d)}.zip"); 
    if b is None: return None
    X = np.full((4, 288), np.nan); R = [l.split(",") for l in b.strip().split("\n")]; h = R[0]; ix = [h.index(n) for n in ("sum_open_interest", "count_long_short_ratio", "sum_toptrader_long_short_ratio")]
    for p in R[1:]:
        try: hh, mm = p[0].split(" ")[1].split(":")[:2]; X[:3, int(hh)*12+int(mm)//5] = [float(p[i] or "nan") for i in ix]
        except Exception: pass
    return X
FU = "futures/um/daily/klines"; SY = {}
def sym(a):
    nm, d = a
    for s in ([nm+"USDT"] if nm.startswith("1000") else [nm+"USDT", "1000"+nm+"USDT"]):
        x = kl(FU, s, d)
        if x is not None: return a, s, x
    return a, None, None
need = collections.defaultdict(set)
for e in EV: [need[e["c"]].add(d) for d in range((e["t"]-B0*60)//86400, (e["t"]+B1*60)//86400+1)]
J = [(c, d) for c, v in need.items() for d in sorted(v)]; K = {}; print("событий", len(EV), "монето-суток", len(J), flush=True)
with ThreadPoolExecutor(32) as p:
    for a, s, x in p.map(sym, J):
        if x is not None: K[a] = x; SY[a[0]] = s
print("фьючерс", len(K), "за %.0f с" % (time.time()-t_), flush=True)
with ThreadPoolExecutor(32) as p:
    PR = dict(zip(J, p.map(lambda a: (lambda x: None if x is None else x[3])(kl("futures/um/daily/premiumIndexKlines", SY.get(a[0], a[0]+"USDT"), a[1])), J))); ME = dict(zip(J, p.map(lambda a: met(SY.get(a[0], a[0]+"USDT"), a[1]), J))); SP = dict(zip(J, p.map(lambda a: kl("spot/daily/klines", (a[0][4:] if a[0].startswith("1000") else a[0])+"USDT", a[1]), J)))
print("премия", sum(x is not None for x in PR.values()), "позиции", sum(x is not None for x in ME.values()), "спот", sum(x is not None for x in SP.values()), "за %.0f с" % (time.time()-t_), flush=True)
def fnd(a):
    s, mo = a; b = zget(f"{A}futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{mo}.zip"); return a, [] if b is None else [(float(l.split(",")[0])/1e3, float(l.split(",")[2])) for l in b.split("\n") if l[:1].isdigit()]
MO = sorted({(SY[c], DAY(d)[:7]) for c, d in J if c in SY})
with ThreadPoolExecutor(24) as p: FD = dict(p.map(fnd, MO))
BIG = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "DOT", "BCH", "TRX", "ETC", "FIL", "ATOM", "UNI", "NEAR", "AAVE", "XLM", "EOS", "THETA", "ALGO", "VET", "SAND", "AXS", "CRV", "SUSHI", "ZEC", "DASH", "XTZ", "ICP"]; DS = sorted({d for _, d in J}); JB = [(c, d) for d in DS for c in BIG]
with ThreadPoolExecutor(32) as p: BK = {a: (np.log(x[3]) if x is not None else None) for a, x in zip(JB, p.map(lambda a: kl(FU, a[0]+"USDT", a[1]), JB))}
def ff(x): i = np.where(np.isfinite(x), np.arange(len(x)), 0); np.maximum.accumulate(i, out=i); return x[i]
def rets(c, d): x, y = BK[c, d], BK.get((c, d-1)); return None if x is None else np.diff(ff(x), prepend=(ff(y)[-1] if y is not None else ff(x)[0]))
MK, BT = {}, {}
for d in DS: R = [r for r in (rets(c, d) for c in BIG[1:]) if r is not None]; MK[d] = np.nanmean(np.clip(np.stack(R), -.05, .05), 0) if R else np.zeros(1440); b = rets("BTC", d); BT[d] = b if b is not None else np.zeros(1440)
print("рынок, суток", len(DS), "за %.0f с" % (time.time()-t_), flush=True); CH = ["o", "h", "l", "c", "q", "bq", "sc", "sq", "sb", "prem", "oi", "lsr", "top", "mk", "btc", "fund"]; O, I = [], []
for e in EV:
    c, t = e["c"], e["t"]; d0, d1 = (t-B0*60)//86400, (t+B1*60)//86400; D = range(d0, d1+1); na = lambda n, m=1440: np.full((n, m), np.nan) if n > 1 else np.full(m, np.nan)
    if (c, t//86400) not in K: continue
    k0 = (t-B0*60-d0*86400)//60; z = slice(k0, k0+B0+B1); cat = lambda M, n, m=1440: np.concatenate([M.get((c, d)) if M.get((c, d)) is not None else na(n, m) for d in D], -1)
    F = cat(K, 6)[:, z]; S = cat(SP, 6)[:, z]; P = cat(PR, 1)[z]; M5 = cat(ME, 4, 288); j = np.arange(k0, k0+B0+B1); M = M5[:, np.minimum((j+1)//5, M5.shape[1]-1)]; mk = np.cumsum(np.concatenate([MK[d] for d in D]))[z]; bt = np.cumsum(np.concatenate([BT[d] for d in D]))[z]; fu = np.zeros(len(j)); ts = d0*86400+(j+1)*60
    for mo in {DAY(d)[:7] for d in D}:
        for a, r in FD.get((SY[c], mo), []): fu[ts >= a] += r if ts[0] <= a else 0.
    if F.shape[1] < B0+B1 or not np.isfinite(F[0, B0:B0+4]).any(): continue
    O.append(np.stack([*F, S[3], S[4], S[5], P, M[0], M[1], M[2], mk, bt, fu]).astype(np.float32)); I.append(e)
X = np.stack(O); os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/helm_{KP:02d}.npz", X=X, I=np.array(json.dumps(I, ensure_ascii=False)), CH=np.array(CH)); print("снято", X.shape, "пустых", {n: round(float(np.isnan(X[:, i]).mean()), 2) for i, n in enumerate(CH)}, "МБ", os.path.getsize(f"give/helm_{KP:02d}.npz")//10**6, "за %.0f с" % (time.time()-t_))
