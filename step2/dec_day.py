"""Дневные свечи и фандинг всех USDT-фьючерсов Binance с 2019-12, вместе со снятыми. dec_day.py → data/day.npz"""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
import re
B = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"; V = "https://data.binance.vision/data/futures/um"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64))
def ls(pre, delim="/"):
    o, m = [], ""
    while True:
        t = get(B, raw=True, **{"delimiter": delim, "prefix": pre, "marker": m}).decode(); o += re.findall(r"<CommonPrefixes><Prefix>(.*?)</Prefix>", t) if delim else re.findall(r"<Key>(.*?)</Key>", t)
        if "<IsTruncated>true" not in t: return o
        m = re.findall(r"<NextMarker>(.*?)</NextMarker>", t); m = m[0] if m else re.findall(r"<Key>(.*?)</Key>", t)[-1]
sy = [x.split("/")[-2] for x in ls("data/futures/um/monthly/klines/")]; sy = [s for s in sy if s.endswith("USDT") and "_" not in s]; print("символов", len(sy), flush=True)
T0 = ts(2019, 12, 1); N = (ts(2027, 1, 1)-T0)//86400
def rd(u):
    for k in range(5):
        try:
            r = S.get(u, timeout=40)
            if r.status_code == 200: f = zipfile.ZipFile(io.BytesIO(r.content)); return [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines()]
            if r.status_code in (403, 404): return None
        except Exception: pass
        time.sleep(1+k)
def one(s):
    a = np.full((8, N), np.nan); a[7] = 0.; ks = [k for k in ls(f"data/futures/um/monthly/klines/{s}/1d/", "") if k.endswith(".zip")]; fs = [k for k in ls(f"data/futures/um/monthly/fundingRate/{s}/", "") if k.endswith(".zip")]; mo = {k[-11:-4] for k in ks}
    for k in ks:
        for p in rd("https://data.binance.vision/"+k) or []:
            if p[0].isdigit():
                j = (int(p[0])//1000-T0)//86400
                if 0 <= j < N: a[:7, j] = [float(p[q]) for q in (1, 2, 3, 4, 7, 8, 10)]
    for d in range(1, 32):                                                                   # декабрь 2026 — по дням, месяца ещё нет
        if "2026-12" in mo or "2026-11" not in mo: break
        for p in rd(f"{V}/daily/klines/{s}/1d/{s}-1d-2026-12-{d:02d}.zip") or []:
            if p[0].isdigit(): a[:7, (int(p[0])//1000-T0)//86400] = [float(p[q]) for q in (1, 2, 3, 4, 7, 8, 10)]
    for k in fs:
        for p in rd("https://data.binance.vision/"+k) or []:
            if p[0].isdigit():
                j = (int(p[0])//1000-60-T0)//86400                                           # выплата в 00:00 — за прошедший день
                if 0 <= j < N: a[7, j] += float(p[2])
    return s, a.astype(np.float64)
R = [r for r in pmap(one, sy, 24) if r]; R = [r for r in R if np.isfinite(r[1][3]).sum() > 0]; os.makedirs("data", exist_ok=True); np.savez_compressed("data/day.npz", names=np.array([r[0][:-4] for r in R]), X=np.stack([r[1] for r in R]).astype(np.float32), c=np.stack([r[1][3] for r in R]))
X = np.stack([r[1] for r in R]); live = np.isfinite(X[:, 3]); print("монет", len(R), "живых в последний день", live[:, -2].sum(), "; снятых", (~live[:, -3:].any(1)).sum()); [print("  ", y, "монет", live[:, (ts(y, 7, 1)-T0)//86400].sum(), "фандинг есть у %.0f%% монето-дней" % (100*((X[:, 7] != 0) & live)[:, (ts(y, 1, 1)-T0)//86400:(ts(y+1, 1, 1)-T0)//86400].sum()/max(1, live[:, (ts(y, 1, 1)-T0)//86400:(ts(y+1, 1, 1)-T0)//86400].sum()))) for y in range(2020, 2027)]
