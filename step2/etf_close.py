from lib import *
from zoneinfo import ZoneInfo
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar, GoodFriday
NY = ZoneInfo("America/New_York"); hol = set(USFederalHolidayCalendar().holidays("2020-01-01", "2027-01-01").date) | set(GoodFriday.dates("2020-01-01", "2027-01-01").date)
A = "https://data.binance.vision/data/spot"
def one(u):
    b = get(u, raw=True)
    if not b: return None
    z = zipfile.ZipFile(io.BytesIO(b)); o = {}
    for l in z.read(z.namelist()[0]).decode().splitlines():
        p = l.split(",")
        if p[0].isdigit(): t = int(p[0]); t = t//1000000 if t > 10**14 else t//1000; o[t] = float(p[1])
    return o
def load(s):
    us = [f"{A}/monthly/klines/{s}/5m/{s}-5m-{y}-{m:02d}.zip" for y in range(2021, 2027) for m in range(1, 13)] + [f"{A}/daily/klines/{s}/5m/{s}-5m-2026-12-{d:02d}.zip" for d in range(1, 29)]
    o = {}
    for r in pmap(one, us, 12):
        if r: o.update(r)
    return o
ERA = {"BTCUSDT": dt.date(2025,1,1), "ETHUSDT": dt.date(2025,1,1), "SOLUSDT": dt.date(2025,5,1), "XRPUSDT": dt.date(2025,5,1)}
rows = []; slots = collections.defaultdict(list)
for s in ERA:
    P = load(s); print(s, "5-мин цен", len(P)); d = dt.date(2021, 1, 5); prev = dt.date(2021, 1, 4)
    T = lambda d, h, m: int(dt.datetime(d.year, d.month, d.day, h, m, tzinfo=NY).timestamp())
    while d <= dt.date(2026, 12, 28):
        if d.weekday() < 5 and d not in hol:
            q = [P.get(x) for x in (T(prev,16,0), T(d,15,30), T(d,16,0), T(d,17,0))]
            if all(q):
                r = [q[1]/q[0]-1, q[2]/q[1]-1, q[3]/q[2]-1]; rows.append((s, d, *r))
                if abs(r[0]) >= .03 and d >= ERA[s]:
                    for k in range(48):                                   # плацебо: та же мера в остальные получасы следующих суток
                        a = T(d,16,0) + k*1800; x, y = P.get(a), P.get(a+1800); z = P.get(a - 1800*47)
                        if x and y and z and abs(x/z-1) >= .03: slots[k].append(np.sign(x/z-1)*(y/x-1))
            prev = d
        d += dt.timedelta(1)
def rep(nm, sel, thr):
    a = [r for r in rows if sel(r) and abs(r[2]) >= thr]
    if len(a) < 10: print(nm, "мало", len(a)); return
    u = np.array([np.sign(r[2])*r[3] for r in a]); v = np.array([np.sign(r[2])*r[4] for r in a]); g = [r[1] for r in a]
    print("%-34s |ход дня| ≥ %.0f%%: n %d (дней %d) | последние полчаса по ходу %+.3f%% (t %.2f, %.0f%% в сторону дня) | час после %+.3f%% (t %.2f)" % (nm, 100*thr, len(a), len(set(g)), 100*u.mean(), ct(u, g), 100*(u > 0).mean(), 100*v.mean(), ct(v, g)))
for thr in (.03, .05, .0):
    rep("ETF есть (2025–2026)", lambda r: r[1] >= ERA[r[0]], thr); rep("ETF нет (2021–2022)", lambda r: r[1] < dt.date(2023,1,1), thr); rep("переход 2023–2024", lambda r: dt.date(2023,1,1) <= r[1] < dt.date(2025,1,1), thr)
for s in ERA: rep(s + " с ETF", lambda r: r[0] == s and r[1] >= ERA[s], .03)
print("плацебо по получасам после закрытия США (по ходу прошлых суток):", {k: round(100*float(np.mean(v)), 3) for k, v in sorted(slots.items()) if len(v) > 30})
