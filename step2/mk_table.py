"""Ступени × годы → таблица страницы. Правило из условий Л10: сторона называется, если в ХУДШЕМ из четырёх времён сбылось ≥ 55%."""
import re, json, collections
L = json.load(open("step2/out/any_two/lin.json")); T = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0., 0.]))
for f in ("any_two", "any_22", "any_old"):
    for l in open(f"step2/out/{f}/log.txt"):
        m = re.match(r"\s+СТУПЕНЬ (\S+) \| (\d+) ч \| ([+-]1) \| от (\S+) \| n (\d+) \| верно верно (\S+)%.*доллары (\S+)%", l)
        if not m or m[6] == "nan": continue
        h, s, th, n = m[2], m[3], float(m[4]), int(m[5]); q = L[h]["th"]; lv = "высокая" if th >= q[2]-1e-9 else "средняя" if th >= q[1]-1e-9 else None
        if lv: a = T[h+"|"+s+"|"+lv][m[1]]; a[0] += n; a[1] += n*float(m[6]); a[2] += n*float(m[7])
O = {}
for k, v in sorted(T.items()): y = {a: [b[0], round(b[1]/b[0], 1), round(b[2]/b[0], 1)] for a, b in sorted(v.items())}; r, d = min(x[1] for x in y.values()), min(x[2] for x in y.values()); O[k] = dict(годы=y, рынок=r, доллары=d, сторона=r >= 55, в_долларах=d >= 55)
json.dump(O, open("step2/out/any_two/table.json", "w"), ensure_ascii=False, indent=0)
for k, v in O.items(): print(k, v)
