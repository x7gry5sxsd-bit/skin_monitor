"""15-минутные свечи всех монет за год, живых и умерших. Открытый архив Binance. Аргумент: год"""
import sys, io, zipfile, requests, calendar; Y = int(sys.argv[1])
from two_lib import *
from concurrent.futures import ThreadPoolExecutor; import threading
if Y < 2022: fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "data"); nm = [str(x) for x in np.load(glob.glob("data/**/hour_y20.npz", recursive=True)[0])["names"]]
else: nm = [str(x) for x in load(({2022: "y22", 2023: "old", 2024: "old"}.get(Y, "new"),)).popitem()[1]["names"]]
t0 = calendar.timegm((Y, 1, 1, 0, 0, 0)); n = (calendar.timegm((Y+1, 1, 1, 0, 0, 0))-t0)//900; X = np.full((3, len(nm), n), np.nan, np.float32); L = threading.local(); B = "https://data.binance.vision/data/futures/um/monthly/klines/%s/15m/%s-15m-%d-%02d.zip"
def one(a):
    i, m = a
    if not hasattr(L, "s"): L.s = requests.Session()
    for sy in ([nm[i]+"USDT"] if nm[i].startswith("1000") else [nm[i]+"USDT", "1000"+nm[i]+"USDT"]):
        for _ in range(4):
            try: r = L.s.get(B % (sy, sy, Y, m), timeout=60); break
            except Exception: time.sleep(2); r = None
        if r is None or r.status_code != 200: continue
        x = zipfile.ZipFile(io.BytesIO(r.content)); t = x.read(x.namelist()[0]).decode().strip().split("\n"); t = t[1:] if t[0].startswith("open") else t; a = np.array([[float(v) for v in l.split(",")[:5]] for l in t]); k = ((a[:, 0]/(1e3 if a[0, 0] < 1e14 else 1e6)-t0)//900).astype(int); g = (k >= 0) & (k < n); X[:, i, k[g]] = a[g][:, 2:5].T; return 1
    return 0
with ThreadPoolExecutor(24) as p: s = sum(p.map(one, [(i, m) for i in range(len(nm)) for m in range(1, 13)]))
os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/m15_{Y}.npz", names=np.array(nm), T0=t0, X=X); print(Y, "монет", len(nm), "файлов", s, "конец")
