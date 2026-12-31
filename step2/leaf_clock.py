"""Чьи часы у времени суток: зима и лето. Правила — PREREG_LEAF.md."""
from lib import *
V = "https://data.binance.vision/data/futures/um/monthly/klines"; C = "BTC ETH SOL XRP DOGE BNB ADA AVAX LINK LTC DOT UNI AAVE NEAR APT ARB OP SUI FIL ATOM ETC INJ TIA WLD GALA SAND CRV LDO DYDX ENS".split()
P = {"лето (США +4)": ["2024-05", "2024-06", "2024-07", "2025-05", "2025-06", "2025-07", "2026-05", "2026-06", "2026-07"], "зима (США +5)": ["2024-01", "2024-02", "2024-12", "2025-01", "2025-02", "2025-12", "2026-01", "2026-02", "2026-11"], "щель: США летом, Европа ещё зимой": ["2024-03", "2025-03", "2026-03"]}
def one(a):
    c, m = a; b = get(f"{V}/{c}USDT/5m/{c}USDT-5m-{m}.zip", raw=True)
    if not b: return None
    f = zipfile.ZipFile(io.BytesIO(b)); x = np.array([[float(v) for v in l.split(",")[:8]] for l in f.read(f.namelist()[0]).decode().splitlines() if l[0].isdigit()]); return m, x[:, 0]//1000, np.log(x[:, 2]/x[:, 3])+1e-5, x[:, 7]
def prof(ms, days, wd):
    A = np.zeros((288,)); N = np.zeros(288); W = []
    for r in pmap(one, [(c, m) for c in C for m in ms], 12):
        if not r: continue
        m, t, v, q = r; d = (t//86400).astype(int); s = ((t % 86400)//300).astype(int); w = np.isin((d+4) % 7, wd) & (np.array([time.gmtime(int(x)*86400).tm_mday for x in np.unique(d)])[np.searchsorted(np.unique(d), d)] >= days[0]) & (np.array([time.gmtime(int(x)*86400).tm_mday for x in np.unique(d)])[np.searchsorted(np.unique(d), d)] <= days[1]); 
        if w.sum() < 288: continue
        l = np.log(v); dm = np.bincount(d-d.min(), l)/np.maximum(np.bincount(d-d.min()), 1); l = l-dm[d-d.min()]; A += np.bincount(s[w], l[w], 288); N += np.bincount(s[w], minlength=288)
    return A/np.maximum(N, 1)
Q = {}
for k, ms in P.items(): dd = (10, 28) if "щель" in k else (1, 31); Q[k] = prof(ms, dd, [1, 2, 3, 4, 5])
Q["выходные лето"] = prof(P["лето (США +4)"], (1, 31), [6, 0]); hm = lambda i: f"{i//12:02d}:{i%12*5:02d}"
for k, a in Q.items(): print(f"{k}: сильнее всего (UTC):", " ".join(f"{hm(i)} ×{np.exp(a[i]):.2f}" for i in np.argsort(-a)[:10]), "| тише всего:", " ".join(f"{hm(i)} ×{np.exp(a[i]):.2f}" for i in np.argsort(a)[:4]))
s, w = Q["лето (США +4)"], Q["зима (США +5)"]
def best(lo, hi):
    """на сколько пятиминуток сдвинулся кусок суток от лета к зиме: наибольшая связь профиля без плавного хода"""
    f = lambda a: a-np.convolve(np.r_[a[-12:], a, a[:12]], np.ones(25)/25, "valid"); a, b = f(s), f(w); i = np.arange(lo, hi); c = {k: np.corrcoef(a[i % 288], b[(i+k) % 288])[0, 1] for k in range(-18, 19)}; k = max(c, key=c.get); return f"сдвиг {k*5} минут (связь {c[k]:.2f}; без сдвига {c[0]:.2f}; на час {c[12]:.2f})"
for n, a, b in (("ночь 21–03 UTC", 252, 324), ("Азия 00–06", 0, 72), ("Европа 05–11", 60, 132), ("Америка 12–17", 144, 204), ("Америка вечером 17–22", 204, 264)): print(n, best(a, b))
for i in (0, 96, 150, 162, 168, 174, 192, 240): print(hm(i), " ".join(f"{k.split()[0]} ×{np.exp(a[i]):.2f}" for k, a in Q.items()))
