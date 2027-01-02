"""Костёр: свечи Кореи по 15 минут (цена, оборот в вонах), рынки KRW. Открытые данные биржи. Аргументы: биржа кусок/всего"""
import sys; src = sys.argv[1]; KP, KN = map(int, sys.argv[2].split("/"))
from lib import *
U = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}[src]; T0 = ts(2021, 12, 15); T1 = ts(2027, 1, 1); N = (T1-T0)//900; GAP = .125 if src == "upbit" else .02; import threading; LK = threading.Lock(); LAST = [0.]
def rq(**p):
    for k in range(12):
        with LK:
            w = LAST[0]+GAP-time.time()
            if w > 0: time.sleep(w)
            LAST[0] = time.time()
        try: r = S.get(f"{U}/candles/minutes/15", params=p, timeout=30)
        except Exception: time.sleep(2); continue
        if r.status_code == 200: d = r.json(); return d if isinstance(d, list) else None
        if r.status_code == 404: return None
        time.sleep(1.5*(k+1))
    return None
al = sorted({m["market"][4:] for m in get(f"{U}/market/all") or [] if m["market"].startswith("KRW-")}); cs = [c for i, c in enumerate(al) if i % KN == KP]; print(src, "монет", len(al), "здесь", len(cs), flush=True)
def one(c):
    X = np.full((2, N), np.nan, np.float32); to = T1; n = 0
    while to > T0:
        d = rq(market=f"KRW-{c}", count=200, to=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(to)) if src == "upbit" else time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(to+9*3600)))
        if not d: break
        f = to
        for x in d:
            t = int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp()); f = min(f, t); i = (t-T0)//900
            if 0 <= i < N: X[0, i] = x["trade_price"]; X[1, i] = x["candle_acc_trade_price"]
        n += 1
        if f >= to or len(d) < 200: break
        to = f
    return c, X, n
t_ = time.time(); R = []
for r in pmap(one, cs, 8 if src == "upbit" else 10):
    if r: R.append(r)
os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/kr15_{src}_{KP:02d}.npz", names=np.array([r[0] for r in R]), T0=T0, X=np.stack([r[1] for r in R])); print("запросов", sum(r[2] for r in R), "баров в среднем", int(np.mean([np.isfinite(r[1][0]).sum() for r in R])), "за %.0f мин" % ((time.time()-t_)/60), "конец")
