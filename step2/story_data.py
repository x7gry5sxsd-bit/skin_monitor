"""Двухлетняя часовая история фьючерсов Binance из открытого архива. Кусок i из n: story_data.py i n"""
from lib import *
import re
i, n = int(sys.argv[1]), int(sys.argv[2]); V = "https://data.binance.vision/data/futures/um"; Y0, Y1 = int(os.environ.get("Y0", 2025)), int(os.environ.get("Y1", 2026)); T0 = ts(Y0, 1, 1); T1 = ts(2026, 12, 30) if Y1 == 2026 else ts(Y1+1, 1, 1); N = (T1-T0)//3600
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64))
O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); G_ = get(f"{G}/futures/usdt/contracts") or []; tf = {x["name"][:-5] for x in G_ if x.get("contract_type")}
sy = sorted(s for s in O["bn_fut_symbols"] if s.endswith("USDT") and s[:-4] not in tf); sy = sy[i::n]; print("монет в куске", len(sy), flush=True)
def z(u):
    for k in range(5):
        try:
            r = S.get(u, timeout=40)
            if r.status_code == 200:
                f = zipfile.ZipFile(io.BytesIO(r.content)); return f.read(f.namelist()[0]).decode().splitlines()
            if r.status_code in (403, 404): return None
        except Exception: pass
        time.sleep(1+k)
MO = [f"{y}-{m:02d}" for y in range(Y0, Y1+1) for m in range(1, 13)]; DD = [f"2026-12-{d:02d}" for d in range(1, 30)] if Y1 == 2026 else []; ALL = [day(T0+86400*k) for k in range((T1-T0)//86400)]
F = ("o", "h", "l", "c", "q", "n", "tb", "oi", "lsr", "top", "prem")
def one(s):
    A = {k: np.full(N, np.nan, np.float32) for k in F}; ok = 0
    for per, L in (("monthly", MO[:-1] if Y1 == 2026 else MO), ("daily", DD)):
        for d in L:
            for kind, cols in (("klines", (("o", 1), ("h", 2), ("l", 3), ("c", 4), ("q", 7), ("n", 8), ("tb", 10))), ("premiumIndexKlines", (("prem", 4),))):
                x = z(f"{V}/{per}/{kind}/{s}/1h/{s}-1h-{d}.zip")
                if kind == "klines" and x is None: break
                for l in x or []:
                    p = l.split(",")
                    if not p[0].isdigit(): continue
                    j = (int(p[0])//1000-T0)//3600
                    if 0 <= j < N:
                        for a, b in cols: A[a][j] = float(p[b])
                ok += kind == "klines"
    if not ok: return None
    have = [] if os.environ.get("NOMET") else [d for d in ALL if np.isfinite(A["c"][(ts(*map(int, d.split("-")))-T0)//3600:][:24]).any()]
    def met(d):
        o = {}
        for l in z(f"{V}/daily/metrics/{s}/{s}-metrics-{d}.zip") or []:
            p = l.split(",")
            if not p[0].startswith("20"): continue
            t = int(dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()); j = (t-T0-1)//3600      # снимок в 13:00 закрывает час 12
            if 0 <= j < N and (j not in o or t > o[j][0]): o[j] = (t, p)
        return o
    with ThreadPoolExecutor(40) as ex:
        for o in ex.map(met, have):
            for j, (t, p) in o.items():
                for a, b in (("oi", 2), ("top", 5), ("lsr", 6)):
                    try: A[a][j] = float(p[b])
                    except Exception: pass
    return A
R = {}; b0 = time.time()
for k, s in enumerate(sy):
    try: a = one(s)
    except Exception as e: print(s, repr(e)[:150]); a = None
    if a is not None: R[s] = np.stack([a[f] for f in F])
    if k % 10 == 0: print(k, s, round(time.time()-b0), "с", "ОИ часов %.0f%%" % (100*np.isfinite(a["oi"]).sum()/max(np.isfinite(a["c"]).sum(), 1)) if a is not None else "нет", flush=True)
os.makedirs("data", exist_ok=True); np.savez_compressed(f"data/p{i}.npz", **R); print("готово", len(R), os.path.getsize(f"data/p{i}.npz")/1e6, "МБ")
