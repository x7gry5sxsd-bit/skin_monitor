from lib import *
A = "https://download.gatedata.org/futures_usdt/candlesticks_1m"; E = [e for e in json.load(open("step2/out/mind2/events.json")) if ts(2026, 1, 1) <= e[2] < ts(2026, 11, 26)]; seen = {}; Z = []
for e in sorted(E, key=lambda e: e[2]):
    if e[2]-seen.get(e[1], 0) >= 72*3600: seen[e[1]] = e[2]; Z.append(e)
E = Z; ym = lambda t: time.strftime("%Y%m", time.gmtime(t))
def m1(a):
    c, m = a; b = get(f"{A}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
    if not b: return a, None
    o = {}
    for l in gzip.decompress(b).decode().splitlines():
        p = l.split(",")
        try: o[int(float(p[0]))] = (float(p[2]), float(p[3]), float(p[4]))
        except Exception: pass
    return a, o
need = sorted({(e[1], ym(e[2]+d)) for e in E for d in (0, 73*3600)}); K = dict(r for r in pmap(m1, need, 8) if r and r[1]); print("событий", len(E), "файлов", len(K), "из", len(need))
def bar(c, t): return (K.get((c, ym(t))) or {}).get(t)
def px(c, t):                                                    # цена в момент t: закрытие минуты, начавшейся в t−60
    for d in range(0, 600, 60):
        b = bar(c, t-60-d)
        if b: return b[0]
rows = []
for e in E:
    c, t = e[1], e[2]+3600; p0, pE = px(c, t), px(c, t+72*3600)       # сигнал известен на закрытии часа
    if not p0 or not pE: continue
    r = {"t": t, "код": e[0], "0": p0}
    for d in (5, 15, 60, 240): r[str(d)] = px(c, t+d*60)
    q = [px(c, t+60*i) for i in range(0, 241)]
    if None in q: continue
    r["5мин вниз"] = next((q[i] for i in range(5, 241) if q[i] < q[i-5]), None); r["+1%"] = next((p0*1.01 for i in range(1, 241) if (bar(c, t+60*(i-1)) or (0, 0))[1] >= p0*1.01), None); r["+3%"] = next((p0*1.03 for i in range(1, 241) if (bar(c, t+60*(i-1)) or (0, 0))[1] >= p0*1.03), None); r["E"] = pE; r["до60"] = p0/px(c, t-3600)-1 if px(c, t-3600) else np.nan; r["макс60"] = max((bar(c, t-60*j) or (0, 0))[1] for j in range(1, 121))/p0-1; rows.append(r)
print("с минутками", len(rows), "| цена сигнала против максимума прошлых 2 часов: %+.2f%% (медиана %+.2f%%) — столько теряем, решая на закрытии часа" % (100*np.mean([r["макс60"] for r in rows]), 100*np.median([r["макс60"] for r in rows])))
g = [r["t"]//604800 for r in rows]
for k in ("5", "15", "60", "240", "5мин вниз", "+1%", "+3%"):
    z = [(r[k]/r["0"]-1, 1-r["E"]/r[k], 1-r["E"]/r["0"], q) for r, q in zip(rows, g) if r.get(k)]; miss = [1-r["E"]/r["0"] for r in rows if not r.get(k)]; a = np.array([x[:3] for x in z]); w = [x[3] for x in z]
    print("  вход %-10s: взяли %d из %d; цена лучше на %+.2f%% (t %.2f); итог шорта %+.2f%% против %+.2f%% сразу; пропущенные дали бы %s" % (k, len(z), len(rows), 100*a[:, 0].mean(), ct(a[:, 0], w), 100*a[:, 1].mean(), 100*a[:, 2].mean(), "%+.2f%% (%d)" % (100*np.mean(miss), len(miss)) if miss else "—"))
    full = np.mean([(1-r["E"]/r[k]) if r.get(k) else 0 for r in rows]); print("      на все события вместе: %+.2f%% против %+.2f%%" % (100*full, 100*np.mean([1-r["E"]/r["0"] for r in rows])))
