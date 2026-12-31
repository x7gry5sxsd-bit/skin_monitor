"""Месяц минут всех монет Binance → признаки и исходы. front_get.py ГОД-МЕСЯЦ. Правила — PREREG_FRONT.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import numpy, requests; sys.path = _p
from lib import *
import front as Q, calendar
V = "https://data.binance.vision/data/futures/um"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64)); mm = sys.argv[1]; y, m = map(int, mm.split("-")); nd = calendar.monthrange(y, m)[1]; T0 = ts(y, m, 1); last = mm == "2026-12"; nd = 29 if last else nd; T = nd*1440
NON = {"TQQQ", "AMC", "HK0700", "HK0992", "HK1810", "HK0625", "LYTE", "STXX", "COPPER", "NATGAS", "FLEX", "BBX", "CRWD", "FWDI", "BNC", "ANTHROPIC", "BTCDOM", "USDC"}
tf = {x["name"][:-5] for x in get(f"{G}/futures/usdt/contracts") or [] if x.get("contract_type")}; O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); sy = sorted(s for s in O["bn_fut_symbols"] if s.endswith("USDT") and s[:-4] not in tf and s[:-4] not in NON); DAYS = [f"{mm}-{d:02d}" for d in range(1, nd+1)]
def z(u):
    for k in range(5):
        try:
            r = S.get(u, timeout=60)
            if r.status_code == 200: f = zipfile.ZipFile(io.BytesIO(r.content)); return f.read(f.namelist()[0]).decode().splitlines()
            if r.status_code in (403, 404): return None
        except Exception: pass
        time.sleep(1+k)
def one(s):
    A = {k: np.full(T, np.nan, np.float32) for k in ("c", "h", "l")}; A.update({k: np.zeros(T, np.float32) for k in ("q", "n", "tb")}); got = 0
    for u in ([f"{V}/monthly/klines/{s}/1m/{s}-1m-{mm}.zip"] if not last else [f"{V}/daily/klines/{s}/1m/{s}-1m-{d}.zip" for d in DAYS]):
        x = z(u)
        if x is None:
            if last and not got: return None
            continue
        a = np.array([[float(v) for v in l.split(",")[:11]] for l in x if l[0].isdigit()]); j = ((a[:, 0]//1000-T0)//60).astype(int); k = (j >= 0) & (j < T); j, a = j[k], a[k]; got += len(j)
        for n_, i in (("h", 2), ("l", 3), ("c", 4), ("q", 7), ("n", 8), ("tb", 10)): A[n_][j] = a[:, i]
    if got < 9*1440 or A["q"].sum()/(got/1440) < 1.5e6: return None
    A["oi"] = np.full(T, np.nan, np.float32); A["lsr"] = np.full(T, np.nan, np.float32); A["fr"] = np.zeros(T, np.float32)
    for d in DAYS:
        for l in z(f"{V}/daily/metrics/{s}/{s}-metrics-{d}.zip") or []:
            p = l.split(",")
            if not p[0].startswith("20"): continue
            t = int(dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()); j = (t-T0)//60+1                       # снимок виден со следующей минуты
            if 0 <= j < T:
                try: A["oi"][j] = math.log(float(p[2])); A["lsr"][j] = math.log(float(p[6]))
                except Exception: pass
    for l in ([] if last else z(f"{V}/monthly/fundingRate/{s}/{s}-fundingRate-{mm}.zip") or []):
        p = l.split(",")
        if p[0].isdigit(): j = (int(p[0])//1000-T0)//60; 0 <= j < T and A["fr"].__setitem__(slice(j, None), float(p[2]))
    if last:
        c = s[:-4]; c = c if get(f"{G}/futures/usdt/contracts/{c}_USDT") else c.replace("1000000", "").replace("1000", "").replace("1M", "")
        for x in sorted(get(f"{G}/futures/usdt/funding_rate", contract=f"{c}_USDT", limit=1000, **{"from": T0, "to": T0+T*60}) or [], key=lambda x: int(x["t"])): j = (int(x["t"])-T0)//60; 0 <= j < T and A["fr"].__setitem__(slice(j, None), float(x["r"]))
    return A
t_ = time.time(); R = {}
with ThreadPoolExecutor(12) as ex:
    for s, a in zip(sy, ex.map(one, sy)):
        if a is not None: R[s] = a
nm = sorted(R); print(mm, "монет", len(nm), "за", round(time.time()-t_), "с", flush=True)
def ff(a, fill=None):
    ix = np.where(np.isfinite(a), np.arange(a.shape[1]), 0); np.maximum.accumulate(ix, 1, out=ix); return a[np.arange(len(a))[:, None], ix]
P = {k: np.stack([R[s][k] for s in nm]) for k in ("c", "h", "l", "q", "n", "tb", "oi", "lsr", "fr")}; R.clear(); c = ff(P["c"]); live = np.isfinite(P["c"]); lc = np.log(c); M = dict(lc=lc, lh=np.where(live, np.log(P["h"]), lc), ll=np.where(live, np.log(P["l"]), lc), q=P["q"], n=P["n"], tb=P["tb"], oi=ff(P["oi"]), lsr=ff(P["lsr"]), fr=P["fr"], btc=nm.index("BTCUSDT"), eth=nm.index("ETHUSDT"), t0=T0)
first = np.where(np.isfinite(lc).any(1), np.isfinite(lc).argmax(1), T); lst = T-1-live[:, ::-1].argmax(1); rng = np.random.default_rng(y*100+m); X, Y, K = [], [], []; nb = None; t1 = time.time()
for u in range(Q.BACK+5, T-1441, 20):
    t = u+int(rng.integers(0, 20)); q24 = P["q"][:, t-1439:t+1].sum(1); ok = (first <= t-Q.BACK) & (q24 >= 3e6) & (lst > t+1441) & live[:, t-30:t+1].any(1)
    if t+1441 >= T or ok.sum() < 40: continue
    if nb is None or u % 1440 < 20: nb = Q.neighbors({**M, "lc": np.nan_to_num(lc)}, t, ok)
    N, x, sg = Q.feats({**M, "lc": np.nan_to_num(lc), "lh": np.nan_to_num(M["lh"]), "ll": np.nan_to_num(M["ll"])}, t, ok, nb); f = Q.future(M, t, ok, sg); i = np.where(ok)[0]; i = i[rng.random(len(i)) < min(1, 110/len(i))]; X.append(x[i]); Y.append(np.c_[f[i], sg[i]]); K.append(np.c_[np.full(len(i), T0//60+t), i])
X, Y, K = np.concatenate(X), np.concatenate(Y).astype(np.float32), np.concatenate(K).astype(np.int64); os.makedirs("data", exist_ok=True); print("строк", X.shape, "за", round(time.time()-t1), "с; пустых", np.isnan(X).mean().round(3), np.isnan(Y).mean().round(4)); np.savez_compressed(f"data/f{mm}.npz", X=X, Y=Y, K=K, F=np.array(N), S=np.array([s[:-4] for s in nm]))
