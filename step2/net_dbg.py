import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
import net as X
A = X.A
for c in ("ADA", "TRUMP", "WIF"):
    for m, ds in (("202607", (1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31)), ("202602", (1, 4, 7, 10, 13, 16)), ("202609", (1, 4, 7, 10, 13, 16, 19, 22, 25, 28))):
        for d in ds:
            F = pmap(lambda h: get(f"{A}/orderbooks/{m}/{c}_USDT-{m}{d:02d}{h:02d}.csv.gz", raw=True, tries=2), range(24), 12); t0 = ts(int(m[:4]), int(m[4:]), d); r = "нет"
            try: g = X.day_book([gzip.decompress(b) if b else None for b in F], t0); r = None if g is None else round(float((g["BB"] >= 0).mean()), 2)
            except Exception as e: r = repr(e)[:80]
            print(c, m, d, "КБ", [len(b or b"")//1000 for b in F], "видно", r, flush=True)
