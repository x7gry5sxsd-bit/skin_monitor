from lib import *
A = "https://download.gatedata.org/futures_usdt/candlesticks_1m"; T1 = int(time.time()); ct_ = sorted(x["name"][:-5] for x in contracts()); MO = [(2026, m) for m in (6, 7, 8, 9, 10, 11)]; t0, t1 = ts(2026, 6, 1), ts(2026, 12, 1)
def fr(c):
    o = {}; a = t0
    while a < t1:
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(t1, a+20*86400)}) or []: o[int(x["t"])//60*60] = float(x["r"])
        a += 20*86400
    return c, o
FR = dict(pmap(fr, ct_, 8)); ev = [(c, t, r) for c, o in FR.items() for t, r in o.items() if abs(r) >= .003]; print("выплат со ставкой ≥0,3%:", len(ev), "минусовых", sum(r < 0 for *_, r in ev), "монет", len({c for c, *_ in ev}))
def m1(a):
    c, (y, m) = a; b = get(f"{A}/{y}{m:02d}/{c}_USDT-{y}{m:02d}.csv.gz", raw=True, tries=3)
    if not b: return a, None
    o = {}
    for l in gzip.decompress(b).decode().splitlines():
        p = l.split(",")
        try: o[int(float(p[0]))] = float(p[2])
        except Exception: pass
    return a, o
b = get(f"{A}/202610/BTC_USDT-202610.csv.gz", raw=True); print("пример строки архива:", gzip.decompress(b).decode().splitlines()[:2] if b else None)
need = sorted({(c, (dt.datetime.utcfromtimestamp(t).year, dt.datetime.utcfromtimestamp(t).month)) for c, t, _ in ev} | {("BTC", m) for m in MO}); K = dict(r for r in pmap(m1, need, 8) if r and r[1]); print("файлов", len(K), "из", len(need))
def px(c, t): q = dt.datetime.utcfromtimestamp(t); k = K.get((c, (q.year, q.month))) or {}; return k.get(t) or k.get(t-60) or k.get(t-120)
W = (("60…15 мин до", -3600, -900), ("15 мин до", -900, 0), ("5 мин до", -300, 0), ("5 мин после", 0, 300), ("15 мин после", 0, 900), ("15…60 мин после", 900, 3600), ("60 мин после", 0, 3600))
for nm, f in (("платят шорты, ставка −0,3…−1%", lambda r: -.01 < r <= -.003), ("платят шорты, ставка ≤ −1%", lambda r: r <= -.01), ("платят лонги, ≥ +0,3%", lambda r: r >= .003)):
    z = [e for e in ev if f(e[2])]; print("\n%s: выплат %d (%.0f в месяц), средняя ставка %+.2f%%" % (nm, len(z), len(z)/6, 100*np.mean([e[2] for e in z]) if z else 0))
    for w, a, b_ in W:
        x = []
        for c, t, r in z:
            # закрытие минуты с меткой s — это цена в s+60; берём s = t+a−60
            p, q, u, v = px(c, t+a-60), px(c, t+b_-60), px("BTC", t+a-60), px("BTC", t+b_-60)
            if all((p, q, u, v)): x.append((q/p-v/u, c+str(t//86400), t))
        if len(x) < 20: print("  ", w, "мало", len(x)); continue
        y = np.array([i[0] for i in x]); o = np.argsort([i[2] for i in x]); h = len(y)//2; print("   %-16s n %d, ход минус BTC %+.3f%% (медиана %+.3f%%), t %.2f, вверх %.0f%%, половины %+.3f / %+.3f" % (w, len(y), 100*y.mean(), 100*np.median(y), ct(y, [i[1] for i in x]), 100*(y > 0).mean(), 100*y[o[:h]].mean(), 100*y[o[h:]].mean()))
