"""Общее для расчётов шага 2: публичные данные бирж, без ключей."""
import csv, datetime as dt, gzip, io, json, math, os, sys, time, zipfile, collections
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (skin_monitor research)"
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=32, pool_maxsize=32))
G = "https://api.gateio.ws/api/v4"; BN = "https://data-api.binance.vision/api/v3"
def get(u, tries=6, raw=False, **p):
    for i in range(tries):
        try:
            r = S.get(u, params=p, timeout=40)
            if r.status_code == 200: return r.content if raw else r.json()
            if r.status_code in (400, 403, 404, 451): return None
        except Exception: pass
        time.sleep(1.2 * (i + 1))
def pmap(f, xs, n=8):
    def g(x):
        try: return f(x)
        except Exception as e: print("ошибка", x, repr(e)[:120]); return None
    with ThreadPoolExecutor(n) as ex: return list(ex.map(g, xs))
def contracts():
    return [x for x in get(f"{G}/futures/usdt/contracts") or [] if x["name"].endswith("_USDT") and not x.get("contract_type")]
STEP = {"5m": 300, "1h": 3600, "4h": 14400, "1d": 86400}
def gcandles(c, iv, t0, t1):
    """→ {t: (o,h,l,c,quote)}"""
    out = {}; s = STEP[iv]; a = int(t0)
    while a < t1:
        b = min(int(t1), a + 1900 * s)
        for x in get(f"{G}/futures/usdt/candlesticks", contract=c, interval=iv, **{"from": a, "to": b}) or []:
            if float(x.get("c") or 0) > 0: out[int(x["t"])] = (float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0))
        a = b + s
    return out
def ct(x, g):
    """t среднего с группами (сделки одной группы зависимы)"""
    x = np.asarray(x, float); k = len(set(g)); n = len(x)
    if k < 4: return float("nan")
    m = x.mean(); d = collections.defaultdict(float)
    for a, b in zip(x - m, g): d[b] += a
    se = math.sqrt(sum(v * v for v in d.values()) * k / (k - 1)) / n
    return m / se if se > 0 else float("nan")
def slope_t(y, x, g):
    y = np.asarray(y, float); x = np.asarray(x, float); xc = x - x.mean(); b = (xc @ (y - y.mean())) / (xc @ xc); e = y - y.mean() - b * xc
    d = collections.defaultdict(float)
    for a, q in zip(e * xc, g): d[q] += a
    k = len(d); se = math.sqrt(sum(v * v for v in d.values()) * k / (k - 1)) / (xc @ xc); return b, b / se
def day(t): return time.strftime("%Y-%m-%d", time.gmtime(t))
def ts(*a): return int(dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp())
def out(job, name, o): json.dump(o, open(f"step2/out/{job}/{name}.json", "w"), ensure_ascii=False, indent=1, default=float)
def terc(name, r, s, g):
    r, s, g = map(np.asarray, (r, s, g)); q = np.quantile(s, [0, 1/3, 2/3, 1]); print(f"  {name}: по третям ожидаемого размаха")
    for i in range(3):
        m = (s >= q[i]) & (s <= q[i+1]); a = r[m]
        print("    размах %.1f–%.1f%%: n %d, среднее %+.2f%%, медиана %+.2f%%, в плюсе %.0f%%, среднее/разброс %.2f, худшие 5%% %.1f%%, t %.2f" % (100*q[i], 100*q[i+1], m.sum(), 100*a.mean(), 100*np.median(a), 100*(a > 0).mean(), a.mean()/a.std(), 100*np.quantile(a, .05), ct(a, g[m])))
