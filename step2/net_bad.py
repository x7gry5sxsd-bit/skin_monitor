"""Страшные сутки с августа 2024 года из архива свечей (сервер отдаёт только 416 дней) и вселенная монет для них. Правило то же: медианное падение монет за худший час."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
U2S = open("step2/net_uni2.py").read(); exec(U2S.split("GO = json")[0].split("\n", 2)[2]); GO = json.load(open("step2/net_gone.json"))
def qm(c, O): return QM.get(c) or 10.**round(-math.log10(np.nanmedian(O[:, 3])))
c_tr = lambda c: c in TY and TY[c] != ""
exec("def month("+U2S.split("def month(")[1].split("\nc_tr")[0])
MM = [f"{y}{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13) if 202408 <= y*100+m <= 202610]; base_ = [x["name"][:-5] for x in CT if not x.get("contract_type")]; vol = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; cc = sorted(base_, key=lambda c: -vol.get(c, 0))[:160]+sorted(GO)[::5]; H = collections.defaultdict(dict)
def rd(a):
    c, m = a; b = get(f"{A}/candlesticks_1h/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
    for l in gzip.decompress(b).decode().splitlines() if b else []:
        x = l.split(",")
        if x[0].isdigit() and float(x[5]) > 0: H[int(x[0])][c] = float(x[4])/float(x[5])-1
pmap(rd, [(c, m) for c in cc for m in MM], 32); dd = {}
for t, r in H.items():
    if len(r) >= 25: d = t//86400*86400; v = (float(np.median(list(r.values()))), t); dd[d] = min(dd.get(d, v), v)
W12 = sorted(dd.items(), key=lambda z: z[1][0])[:12]; print("часов", len(H), "страшные сутки:", [(day(d), round(100*v[0], 1), time.strftime("%H", time.gmtime(v[1]))) for d, v in W12], "дальше", [(day(d), round(100*v[0], 1)) for d, v in sorted(dd.items(), key=lambda z: z[1][0])[12:22]]); json.dump([[day(d), v[0]] for d, v in W12], open("step2/out/net_bad/worst.json", "w")); U = {}
for m in sorted({day(d)[:7].replace("-", "") for d, _ in W12}):
    pm = f"{int(m[:4])-(m[4:] == '01')}{(int(m[4:])-2)%12+1:02d}"; U["bad"+m] = sorted(month(pm, sorted(TY)+[c for c, e in GO.items() if e.replace("-", "") >= m]), key=lambda d: -d["оборот"]); print("для", m, "годны", len([d for d in U["bad"+m] if d["спред"] >= 4]), flush=True); json.dump(U, open("step2/out/net_bad/universe.json", "w"), ensure_ascii=False)
