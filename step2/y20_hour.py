"""Нетронутое время: часы 2020–2021, все USDT-фьючерсы Binance с публичного архива, вместе со снятыми"""
from lib import *
import io, zipfile, re
from concurrent.futures import ThreadPoolExecutor
S_ = requests.Session(); S_.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=24)); BK = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"; T0 = ts(2020, 1, 1); N = (ts(2022, 1, 1)-T0)//3600
def ls(p, d="/"):
    o, m = [], ""
    while True:
        t = S_.get(BK, params={"prefix": p, "delimiter": d, "marker": m}, timeout=40).text; x = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:] or re.findall(r"<Key>([^<]+)</Key>", t); o += x
        if "<IsTruncated>true" not in t or not x: return o
        m = x[-1]
sy = [p.split("/")[-2] for p in ls("data/futures/um/monthly/klines/")]; sy = [s for s in sy if s.endswith("USDT")]; print("символов", len(sy), flush=True)
def one(a):
    s, y, m = a
    for _ in range(3):
        try:
            r = S_.get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{y}-{m:02d}.zip", timeout=40)
            if r.status_code == 404: return None
            z = zipfile.ZipFile(io.BytesIO(r.content)); R = [l.split(",") for l in z.read(z.namelist()[0]).decode().split("\n") if l[:1].isdigit()]; return s, np.array([[float(x[0]), *map(float, x[1:5]), float(x[7]), float(x[10])] for x in R])
        except Exception: time.sleep(2)
def fund(a):
    s, y, m = a
    try:
        r = S_.get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{y}-{m:02d}.zip", timeout=40)
        if r.status_code != 200: return None
        z = zipfile.ZipFile(io.BytesIO(r.content)); return s, [(int(x[0])//1000, float(x[2])) for x in (l.split(",") for l in z.read(z.namelist()[0]).decode().split("\n")) if x[0][:1].isdigit()]
    except Exception: return None
J = [(s, y, m) for s in sy for y in (2020, 2021) for m in range(1, 13)]
with ThreadPoolExecutor(20) as ex: A = [x for x in ex.map(one, J) if x]; F = [x for x in ex.map(fund, J) if x]
nm = sorted({x[0] for x in A}); ix = {s: i for i, s in enumerate(nm)}; H = np.full((len(nm), 4, N), np.nan, np.float32); q = np.zeros((len(nm), N), np.float32); tb = np.full((len(nm), N), np.nan, np.float32); fr = np.zeros((len(nm), N+1))
for s, a in A: k = ((a[:, 0]/1000-T0)//3600).astype(int); g = (k >= 0) & (k < N); i = ix[s]; H[i][:, k[g]] = a[g, 1:5].T; q[i, k[g]] = a[g, 5]; tb[i, k[g]] = a[g, 6]/np.maximum(a[g, 5], 1)
for s, L in F:
    for t, r in L:
        k = int(round((t-T0)/3600))
        if s in ix and 0 <= k <= N: fr[ix[s], k] += r
H[np.repeat((q <= 0)[:, None], 4, 1)] = np.nan; cf = np.cumsum(fr, 1); nn = np.array([s[:-4] for s in nm]); c = np.log(H[:, 3].astype(float)); r = np.diff(c, axis=1, prepend=np.nan); cs = np.cumsum(np.nan_to_num(r)**2, 1); s7 = np.full(c.shape, np.nan, np.float32); s7[:, 168:] = np.sqrt((cs[:, 168:]-cs[:, :-168])/7); cq = np.cumsum(q.astype(float), 1); q7 = np.zeros(c.shape); q7[:, 168:] = (cq[:, 168:]-cq[:, :-168])/7; ok = np.isfinite(c) & (q7 >= 3e6) & np.isfinite(s7) & (np.cumsum(np.isfinite(c), 1) >= 336)
os.makedirs("give", exist_ok=True); np.savez_compressed("give/hour_y20.npz", names=nn, T0=T0, H=H, q=q, tb=tb.astype(np.float16), cf=cf.astype(np.float32), s7=s7, ok=ok); print("монет", len(nn), "в игре в середине 2020, 2021:", ok[:, N//4].sum(), ok[:, 3*N//4].sum(), "конец")
