"""В какой день пришёл метроном: доля его сделок по дням, архив Gate, июнь–октябрь 2026."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
import net as X
A = X.A; LS = {"акции": ["HIMS", "LRCX", "APP", "XIAOMI", "QCOM", "ARM", "IBM", "GLW", "WDC", "RKLB", "ASTS", "MSFT", "TSM", "AMAT"], "крипта": ["ADA", "WIF", "TRUMP", "WLFI", "ZIL", "ARB", "FIL", "AXS", "DOT", "INJ", "GALA", "COMP", "THE", "KAITO"]}
def one(a):
    k, c, m = a; b = get(f"{A}/trades/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
    if not b: return []
    O = X.parse_tr(np.frombuffer(gzip.decompress(b), np.uint8)); r = X.metronome(O[:, 0]); d = (O[:, 0]//86400).astype(int); return [(k, c, int(q)*86400, int((d == q).sum()), float(r[d == q].mean()), float(np.abs(O[(d == q) & r, 2]).sum()/np.abs(O[d == q, 2]).sum())) for q in np.unique(d) if (d == q).sum() > 100]
R = [x for z in pmap(one, [(k, c, m) for k, L in LS.items() for c in L for m in ("202606", "202607", "202608", "202609", "202610")], 6) if z for x in z]; json.dump(R, open("step2/out/net_robot_day/r.json", "w"))
for k in LS:
    print(k); D = sorted({r[2] for r in R if r[0] == k}); print("  "+" ".join(f"{day(d)[5:]}:{100*np.median([r[4] for r in R if r[0] == k and r[2] == d]):.0f}" for d in D)); 
    for c in LS[k]: z = sorted([r for r in R if r[1] == c and r[4] > .3], key=lambda r: r[2]); print("  ", c, "первый день с метрономом > 30%:", day(z[0][2]) if z else "нет", "последний:", day(z[-1][2]) if z else "")
