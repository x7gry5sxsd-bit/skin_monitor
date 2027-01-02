"""Последний рывок: проскальзывание рыночного шорта на Gate в минуту входа, архив стаканов. Сделки Е с 2024 года. PREREG_PUSH.md, раздел 2"""
from lib import *
A = "https://download.gatedata.org/futures_usdt"; QM = {x["name"][:-5]: float(x.get("quanto_multiplier") or 0) for x in contracts()}; E = [e for e in json.load(open("step2/out/helm_a/ev.json")) if e["E"] and e["t"] >= ts(2024, 1, 1) and e["c"] != "AVNT"]; print("сделок с 2024:", len(E))
def one(e):
    c = e["c"]; c = c if c in QM else c[4:] if c.startswith("1000") and c[4:] in QM else c; m = QM.get(c)
    if not m: return None
    t = e["t"]+2; g = time.gmtime(t); b = get(f"{A}/orderbooks/{time.strftime('%Y%m', g)}/{c}_USDT-{time.strftime('%Y%m%d%H', g)}.csv.gz", raw=True, tries=2)
    if not b: return None
    B = {}
    for l in gzip.decompress(b).decode().splitlines():
        p = l.split(",", 4)
        if float(p[0]) > t: break
        k, v = float(p[2]), float(p[3])
        if p[1] == "set": B[k] = v
        else: B[k] = B.get(k, 0)+(v if p[1] == "make" else -v)
    bid = sorted(((k, v*m) for k, v in B.items() if v > 0), reverse=True); ask = sorted((k, -v*m) for k, v in B.items() if v < 0)
    if not bid or not ask or bid[0][0] >= ask[0][0]: return None
    mid = (bid[0][0]+ask[0][0])/2; o = [e["t"], e["r1"], ask[0][0]/bid[0][0]-1]
    for S_ in (50, 230, 1000):
        for side in (bid, ask):
            left, got = float(S_), 0.
            for k, v in side:
                z = min(left, k*v); got += z/k; left -= z
                if left <= 1e-9: break
            o.append(abs(S_/got/mid-1) if left <= 1e-9 and got else np.nan)
    return o
R = np.array([r for r in pmap(one, E, 12) if r], float); print("стаканов", len(R)); nm = ["спред", "шорт 50 $", "лонг 50 $", "шорт 230 $", "лонг 230 $", "шорт 1000 $", "лонг 1000 $"]
for lab, g in (("все", R[:, 0] > 0), ("2024", R[:, 0] < ts(2025, 1, 1)), ("2025", (R[:, 0] >= ts(2025, 1, 1)) & (R[:, 0] < ts(2026, 1, 1))), ("2026", R[:, 0] >= ts(2026, 1, 1))):
    print(lab, g.sum(), "|", "; ".join("%s: среднее %.3f%%, середина %.3f%%, у худшей десятой %.2f%%" % (n, 100*np.nanmean(R[g, 2+i]), 100*np.nanmedian(R[g, 2+i]), 100*np.nanquantile(R[g, 2+i], .9)) for i, n in enumerate(nm)))
os.makedirs("step2/out/push_book", exist_ok=True); json.dump(dict(n=len(R), шорт230=float(np.nanmean(R[:, 5])), лонг230=float(np.nanmean(R[:, 6])), шорт50=float(np.nanmean(R[:, 3])), шорт1000=float(np.nanmean(R[:, 7]))), open("step2/out/push_book/slip.json", "w"), ensure_ascii=False)
