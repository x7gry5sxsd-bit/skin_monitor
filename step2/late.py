"""Опоздавшие: кто продаёт в последние сутки перед снятием с Binance; и есть ли открытая история ставок займа на Gate."""
from lib import *
D = [x for x in json.load(open("step2/out/deadlines/rows.json")) if x["k"] == "К1" and x.get("24ч")]; V = "https://data.binance.vision/data/spot/daily/aggTrades"
def trades(c, d):
    b = get(f"{V}/{c}USDT/{c}USDT-aggTrades-{d}.zip", raw=True, tries=3)
    if not b: return None
    f = zipfile.ZipFile(io.BytesIO(b)); q = []
    for l in f.read(f.namelist()[0]).decode().splitlines():
        p = l.split(",")
        try: t = int(p[5]); q.append((t/1e6 if t > 1e14 else t/1e3, float(p[1]), float(p[1])*float(p[2]), p[6].strip().lower() == "true"))
        except Exception: pass
    return np.array(q, float) if q else None
def seg(c, a, b):
    z = [x for x in (trades(c, day(t)) for t in range(int(a)//86400*86400, int(b), 86400)) if x is not None]
    if not z: return None
    z = np.concatenate(z); z = z[(z[:, 0] >= a) & (z[:, 0] < b)]
    if len(z) < 300: return None
    v, s = z[:, 2], z[:, 3] > 0; sm, bg = v < 100, v >= 5000; tot = v.sum(); u = lambda m: v[m & s].sum()/max(v[m].sum(), 1e-9); pr = z[:, 1]; imp = abs(np.diff(np.log(pr))).sum()
    h = ((z[:, 0]-a)//3600).astype(int); px = [pr[h == k][-1] for k in range(24) if (h == k).any()]; dn = [(math.log(q/p)) for p, q in zip(px, px[1:])]; tb = [1-v[(h == k) & s].sum()/max(v[h == k].sum(), 1e-9) for k in range(24) if (h == k).any()][1:]
    return {"n": len(z), "оборот": tot, "мелких": sm.mean(), "мелких_об": v[sm].sum()/tot, "крупных_об": v[bg].sum()/tot, "прод_мелкие": u(sm), "прод_крупные": u(bg), "прод": u(np.ones(len(v), bool)), "ход": math.log(pr[-1]/pr[0]), "падение_при_покупках": sum(d for d, q in zip(dn, tb) if q > .5), "падение": sum(dn), "покупали_часов": np.mean([q > .5 for q in tb])}
def one(x):
    t, e = x["t"], int(x["D"])//3600*3600; a = seg(x["c"], t+3600, t+3600+86400); b = seg(x["c"], e-86400, e); p = seg(x["c"], t-4*86400, t-3*86400); return (x, p, a, b) if a and b else None
R = [r for r in pmap(one, D, 6) if r]; print("снятий", len(R)); g = [r[0]["t"]//86400 for r in R]
for k in ("оборот", "n", "мелких", "мелких_об", "крупных_об", "прод", "прод_мелкие", "прод_крупные", "ход", "покупали_часов"):
    a, b = np.array([r[2][k] for r in R]), np.array([r[3][k] for r in R]); p = np.array([r[1][k] if r[1] else np.nan for r in R]); d = b-a; print("   %-16s до объявления %.3g | сутки после %.3g | последние сутки %.3g | выросло в %.0f%%, t разности %.2f" % (k, np.nanmedian(p), np.median(a), np.median(b), 100*(d > 0).mean(), ct(d, g)))
f = [(r[3]["падение"], r[3]["падение_при_покупках"]) for r in R]; print("   последние сутки: всё падение %.3f, из него в часы, когда рыночных покупок больше продаж: %.3f (%.0f%%)" % (np.mean([a for a, _ in f]), np.mean([b for _, b in f]), 100*np.sum([b for _, b in f])/np.sum([a for a, _ in f])))
out("late", "rows", [(r[0]["c"], r[0]["D"], r[1], r[2], r[3]) for r in R])
print("\nСтавка займа на Gate")
for u, p in (("/unified/history_loan_rate", dict(currency="BTC", tier="1")), ("/unified/history_loan_rate", dict(currency="TRX")), ("/margin/uni/estimate_rate", dict(currencies="BTC")), ("/earn/uni/currencies/BTC", {}), ("/earn/uni/rate", {}), ("/earn/uni/chart", dict(asset="BTC", **{"from": int(time.time())-30*86400, "to": int(time.time())})), ("/margin/uni/currency_pairs/BTC_USDT", {})):
    try: r = S.get(G+u, params=p, timeout=20); print("  ", u, r.status_code, r.text[:260].replace("\n", " "))
    except Exception as e: print("  ", u, repr(e)[:100])
