"""Живая сделка: минуты каждой сделки от −24 ч до +24 ч. trade_min.py ЭПОХА i n. Правила — PREREG_TRADE.md."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
era, i_, n_ = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); J = {"new": "trade_ev", "old": "trade_ev_old", "y22": "trade_ev_22", "n6": "trade_ev6", "o6": "trade_ev6_old", "y6": "trade_ev6_22", "z6": "trade_ev6_20"}[era]; V = "https://data.binance.vision/data/futures/um/daily"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64))
E = json.load(gzip.open(f"step2/out/{J}/ev.json.gz")); [e.update(id=k) for k, e in enumerate(E)]; import zlib; E = [e for e in E if e['w'] != 4 or zlib.crc32(e['c'].encode()) % 3 == 0]; coins = sorted({e["c"] for e in E}); by = collections.defaultdict(list); [by[e["c"]].append(e) for e in E]; PRE, POST = 1440, 1446; TL = PRE+POST
def z(u):
    for k in range(6):
        try:
            r = S.get(u, timeout=40)
            if r.status_code == 200: f = zipfile.ZipFile(io.BytesIO(r.content)); return f.read(f.namelist()[0]).decode().splitlines()
            if r.status_code in (403, 404): return None
        except Exception: pass
        time.sleep(1+k)
def kl(s, d):
    x = z(f"{V}/klines/{s}/1m/{s}-1m-{d}.zip")
    if not x: return None
    a = np.full((1440, 7), np.nan); t0 = ts(*map(int, d.split("-")))
    for l in x:
        p = l.split(",")
        if p[0].isdigit():
            j = (int(p[0])//1000-t0)//60
            if 0 <= j < 1440: a[j] = [float(p[q]) for q in (1, 2, 3, 4, 7, 8, 10)]
    return a
def pm(s, d):
    a = np.full(1440, np.nan); t0 = ts(*map(int, d.split("-")))
    for l in z(f"{V}/premiumIndexKlines/{s}/1m/{s}-1m-{d}.zip") or []:
        p = l.split(",")
        if p[0].isdigit():
            j = (int(p[0])//1000-t0)//60
            if 0 <= j < 1440: a[j] = 1e4*float(p[4])
    return a
def mt(s, d):
    a = np.full((288, 4), np.nan); t0 = ts(*map(int, d.split("-")))
    for l in z(f"{V}/metrics/{s}/{s}-metrics-{d}.zip") or []:
        p = l.split(",")
        if not p[0].startswith("20"): continue
        t = int(dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()); j = (t-t0)//300
        if 0 <= j < 288:
            for k, q in enumerate((2, 5, 6, 7)):
                try: a[j, k] = float(p[q])
                except Exception: pass
    return a
def dense(D, d0, n, w):
    """склейка дней в сплошной ряд"""
    o = [D.get(day(d0+86400*k)) for k in range(n)]; return np.concatenate([x if x is not None else np.full(w, np.nan) for x in o])
Z = collections.defaultdict(list); t_0 = time.time(); bad = 0
def cp(x, lo=-3.2, hi=3.2): return np.round(1e4*np.clip(np.nan_to_num(x, nan=0), lo, hi)).astype(np.int16)
def coin(c):
    global bad
    s = c+"USDT"; L = by[c]; days = sorted({day(e["t"]+e["m"]*60+60*k) for e in L for k in (-PRE-6, 0, POST)})
    with ThreadPoolExecutor(12) as ex: K = dict(zip(days, ex.map(lambda d: kl(s, d), days))); PM = dict(zip(days, ex.map(lambda d: pm(s, d), days))); MT = dict(zip(days, ex.map(lambda d: mt(s, d), days)))
    R = []
    for e in L:
        t0 = e["t"]+e["m"]*60; a = t0-PRE*60; d0 = (a-360)//86400*86400; n = 4; k = dense(K, d0, n, (1440, 7)); j = (a-d0)//60; w = k[j:j+TL]
        if len(w) < TL or not np.isfinite(w[PRE, 0]) or np.isfinite(w[PRE:PRE+1440, 3]).sum() < 5: bad += 1; continue
        ref = w[PRE, 0]; cl = w[:, 3].copy(); m = np.isfinite(cl); f = np.maximum.accumulate(np.where(m, np.arange(TL), -1)); g = np.argmax(m); f = np.where(f < 0, g, f); cl = cl[f]; o = np.where(m, w[:, 0], cl); h = np.where(m, w[:, 1], cl); l = np.where(m, w[:, 2], cl); q = np.nan_to_num(w[:, 4]); b = np.where(q > 0, w[:, 6]/np.where(q > 0, q, 1), .5); pr = dense(PM, d0, n, 1440)[j:j+TL]; x = dense(MT, d0, n, (288, 4)); tt = a+300*np.arange(TL//5); ix = (tt-60-d0)//300; x = x[ix]
        for q_ in range(4):                                                         # пустые снимки — последнее известное, не старше 30 минут
            y = x[:, q_]; ok = np.isfinite(y) & (y > 0); r = np.maximum.accumulate(np.where(ok, np.arange(len(y)), -1)); x[:, q_] = np.where((r >= 0) & (np.arange(len(y))-r <= 6), y[np.maximum(r, 0)], np.nan)
        P5 = PRE//5; Q5 = np.log1p(q[:PRE].reshape(P5, 5).sum(1)); B5 = (q*b)[:PRE].reshape(P5, 5).sum(1)/np.maximum(q[:PRE].reshape(P5, 5).sum(1), 1e-9); B5 = np.where(q[:PRE].reshape(P5, 5).sum(1) > 0, B5, .5); C5 = cl[4:PRE:5]; nn = np.nan_to_num(w[:, 5]); lx = np.log(x); r0 = lx[P5]; r0 = np.where(np.isfinite(r0), r0, 0)
        R.append((e["id"], ref, cp(np.log(np.stack([o, h, l, cl])[:, PRE:]/ref)), cp(np.log(C5/ref)), np.log1p(q[PRE:]).astype(np.float16), np.clip(np.nan_to_num(b[PRE:], nan=.5), 0, 1).astype(np.float16), np.log1p(nn[PRE:]).astype(np.float16), pr[PRE:].astype(np.float16), Q5.astype(np.float16), B5.astype(np.float16), np.log1p(nn[:PRE].reshape(P5, 5).sum(1)).astype(np.float16), r0.astype(np.float64), (lx-r0).astype(np.float32), int(m[PRE:PRE+1440].sum())))
    return R
mine = coins[i_::n_]; print(era, "монет", len(mine), "сделок", sum(len(by[c]) for c in mine), flush=True)
for k, r in enumerate(pmap(coin, mine, 5)):
    for x in r or []: [Z[q].append(v) for q, v in zip(("id", "ref", "p", "p5", "q", "b", "n", "pm", "q5", "b5", "n5", "m0", "m", "live"), x)]
print("готово", len(Z["id"]), "нет данных", bad, round(time.time()-t_0), "с", flush=True); os.makedirs("data", exist_ok=True); np.savez_compressed(f"data/tm_{era}_{i_}.npz", **{q: np.stack(v) if np.ndim(v[0]) else np.array(v) for q, v in Z.items()})
if i_ == 0:
    for c in ("BTC", "ETH"):
        D = sorted({day(e["t"]+86400*k) for e in E for k in (-1, 0, 1)}); r = pmap(lambda d: kl(c+"USDT", d), D, 24); np.savez_compressed(f"data/mk_{era}_{c}.npz", t=np.array([ts(*map(int, d.split("-"))) for d in D]), c=np.stack([np.log(x[:, 3]) if x is not None else np.full(1440, np.nan) for x in r]).astype(np.float32))
print(os.listdir("data"))
