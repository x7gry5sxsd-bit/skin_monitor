"""Сдвиг начала отсчёта: листинг Кореи (шорт 96 ч, стоп 28%) и сутки до снятия с Binance. PREREG_HAND.md."""
from lib import *
V = "https://data.binance.vision/data/futures/um/monthly"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=48, pool_maxsize=48)); mo = lambda t: time.strftime("%Y-%m", time.gmtime(t))
def z(u):
    b = get(u, raw=True, tries=3)
    if not b: return []
    f = zipfile.ZipFile(io.BytesIO(b)); return [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines() if l[:1].isdigit()]
E = [e for e in json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt")) if e["t"]+100*3600 < ts(2026, 12, 1)]; OFF = (15, 30, 45, 60, 75, 90, 105, 120)
def one(e):
    s = e["f"]+"USDT"; t0 = e["t"]; k = {}; f = {}
    for m in sorted({mo(t0), mo(t0+100*3600)}):
        for p in z(f"{V}/klines/{s}/15m/{s}-15m-{m}.zip"): k[int(p[0])//1000] = (float(p[1]), float(p[2]), float(p[4]))
        for p in z(f"{V}/fundingRate/{s}/{s}-fundingRate-{m}.zip"): f[int(p[0])//1000] = float(p[2])
    h0 = z(f"{V}/klines/{s}/1d/{s}-1d-{mo(t0-32*86400)}.zip")
    if not k or not h0: return None
    o = {}
    for d in OFF:
        a = -(-(t0+d*60)//900)*900
        if a not in k: return None
        p0 = k[a][0]; r = None
        for q in range(a, a+96*3600, 900):
            if q in k and k[q][1] >= p0*1.28: r = -.28-.0128; x = q+900; break
        if r is None:
            x = a+96*3600; u = next((k[q][0] for q in range(x, x-7200, -900) if q in k), None)
            if u is None: return None
            r = 1-u/p0
        o[d] = r+sum(v for t, v in f.items() if a < t <= x)-.004
    return dict(c=e["c"], t=t0, o=o)
R = [r for r in pmap(one, E, 12) if r]; print("ЛИСТИНГ: событий", len(R)); g = [r["t"]//86400 for r in R]
for d in OFF: x = [r["o"][d] for r in R]; print("   вход через %3d мин: %+.2f%% (t %.1f), в плюс %.0f%%, медиана %+.1f%%, без лучших 3 %+.2f%%" % (d, 100*np.mean(x), ct(x, g), 100*np.mean(np.array(x) > 0), 100*np.median(x), 100*np.mean(np.sort(x)[:-3])))
for y in range(2020, 2027):
    q = [r for r in R if time.gmtime(r["t"]).tm_year == y]
    if len(q) > 5: print("   ", y, len(q), {d: round(100*np.mean([r["o"][d] for r in q]), 1) for d in OFF})
src = open("step2/delist_gate.py").read(); exec(src[src.index("A = "):src.index("def fund(")]); print("\nСНЯТИЕ: сдвиг входа")
def dl(a):
    c, T_, D_, _ = a; H = hours(c, D_-30*3600, D_+3600); D0 = D_//3600*3600
    if not H: return None
    o = {}
    for d in (28, 27, 26, 25, 24, 23, 22, 21, 20, 18):
        i0 = D0-d*3600
        if i0 not in H or T_ >= i0: continue
        p0 = H[i0][0]; r = None; end = i0
        for t in range(i0, D0, 3600):
            if t not in H: continue
            end = t
            if H[t][1] >= p0*1.25: r = -.2575; break
        o[d] = (1-H[end][3]/p0 if r is None else r)-.004                                       # фандинг не вычтен: он почти не зависит от сдвига
    return (c, D_, o) if 24 in o else None
Q = [x for x in pmap(dl, EV, 6) if x]; print("монет", len(Q))
for d in (28, 27, 26, 25, 24, 23, 22, 21, 20, 18):
    x = [(o[d], D_) for _, D_, o in Q if d in o]
    if len(x) > 10: print("   вход за %d ч: n %d, %+.2f%% (t %.1f), в плюс %.0f%%" % (d, len(x), 100*np.mean([a for a, _ in x]), ct([a for a, _ in x], [b for _, b in x]), 100*np.mean([a > 0 for a, _ in x])))
