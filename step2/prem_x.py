"""Рассказ без счёта: переплата и листинги против рынка — рост рынка или исчезнувшая причина?"""
from sixlib import *
nm, P, W, Q = build(); lc, ok = Q["lc"], Q["ok"]; ix = {c: i for i, c in enumerate(nm)}; ix.update({c.replace("1000", "", 1): i for c, i in list(ix.items()) if c.startswith("1000")}); M = {}
def med(t, h):
    if (t, h) not in M: v = lc[ok[:, t], t+h]-lc[ok[:, t], t]; v = np.expm1(v[np.isfinite(v)]); M[(t, h)] = (np.median(v), v.mean()) if len(v) >= 40 else (np.nan, np.nan)
    return M[(t, h)]
E_ = [("переплата", x[0], int((x[1]-T0)//3600)+1, 72, x[2]) for x in json.load(open(f"step2/out/{'prem_old' if OLD else 'prem_new'}/events.json"))]+[("листинг", x[1], int((x[2]+3600+3599-T0)//3600)-1, 168, 1) for x in json.load(open("step2/out/list67/old.json"))]+([("листинг 95", x["c"], int((x["t"]+3600-T0)//3600), 168, 1) for x in json.load(open("step2/out/listing/history.json"))] if not OLD else [])
R = collections.defaultdict(list)
for k, c, t, h, nw in E_:
    i = ix.get(c)
    if i is None or not 0 <= t < lc.shape[1]-h-1 or not np.isfinite(lc[i, t]+lc[i, t+h]): continue
    r = np.expm1(lc[i, t+h]-lc[i, t]); a, b = med(t, h); y = 2023+(t//8760) if OLD else 2025+(t >= 8760)
    if np.isfinite(a): R[(k, y)].append((-r, a-r, b-r, t//168, nw)); R[(k, "все")].append((-r, a-r, b-r, t//168, nw))
for k, v in sorted(R.items(), key=str):
    v = np.array(v); print("  ", k, "n %d | сырой шорт %+.2f%% (t %.2f) | против медианной монеты %+.2f%% (t %.2f) | против средней монеты %+.2f%% (t %.2f)" % (len(v), 100*v[:, 0].mean(), ct(v[:, 0], v[:, 3]), 100*v[:, 1].mean(), ct(v[:, 1], v[:, 3]), 100*v[:, 2].mean(), ct(v[:, 2], v[:, 3])))
