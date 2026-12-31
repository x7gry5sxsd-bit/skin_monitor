"""Монеты, которых на Gate больше нет: без них список живых монет обманывает. Плюс вселенная для страшных дней прошлых лет."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
src = open("step2/net_wx.py").read(); exec(src.split("U = {}; XS")[0].split("\n", 2)[2].replace("import net as X, netwx as W, sklearn", "import net as X, netwx as W").replace("from sklearn.ensemble import HistGradientBoostingRegressor as HR", ""))
GO = json.load(open("step2/net_gone.json")); U = {}; os.makedirs("step2/out/net_uni2", exist_ok=True)
def qm(c, O): return QM.get(c) or 10.**round(-math.log10(np.nanmedian(O[:, 3])))
def month(m, ns, days=((11, 3), (18, 14), (25, 20))):
    C = [x for x in pmap(one, [(c, m) for c in ns], 32) if x]; q = [(c, float((O[:, 4]*O[:, 3]).sum()*qm(c, O)/((T1(m)-T0(m))/86400))/1e6, live) for c, _, O, live in C]; cand = [z for z in q if z[1] >= .3]; sp = pmap(lambda z: spread(z[0], m), cand, 16); return [dict(c=z[0], оборот=round(z[1], 3), живых=round(z[2], 2), трад=c_tr(z[0]), спред=s[0], шаг=s[1]) for z, s in zip(cand, sp) if s]
c_tr = lambda c: c in TY and TY[c] != ""
for m in MO: y, mm = nx(m); nm = f"{y}{mm:02d}"; gs = [c for c, e in GO.items() if e >= f"{y}-{mm:02d}-02"]; U["gone"+nm] = month(m, gs); print(nm, "снятых потом", len(gs), "годны", len([d for d in U["gone"+nm] if d["спред"] >= 4]), [(d["c"], d["оборот"], d["спред"]) for d in U["gone"+nm]][:8], flush=True); json.dump(U, open("step2/out/net_uni2/universe.json", "w"), ensure_ascii=False)
# страшные дни: медианное падение (или рост) монет за худший час, с августа 2024 года, часовые свечи 60 самых торгуемых сейчас и снятых
cc = [x["name"][:-5] for x in CT if not x.get("contract_type")]; vol = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; cc = sorted(cc, key=lambda c: -vol.get(c, 0))[:150]; t0, t1 = ts(2024, 8, 1), ts(2026, 11, 1); H = {c: k for c, k in zip(cc, pmap(lambda c: gcandles(c+"_USDT", "1h", t0, t1), cc, 16)) if k}; R = {}
for t in range(t0, t1, 3600): r = [k[t][2]/k[t][0]-1 for k in H.values() if t in k]; u = [k[t][1]/k[t][0]-1 for k in H.values() if t in k]; R[t] = (np.median(r), np.median(u), len(r)) if len(r) >= 25 else (0, 0, 0)
dd = collections.defaultdict(lambda: (0, 0)); 
for t, v in R.items(): dd[t//86400*86400] = min(dd[t//86400*86400], (float(v[0]), t))
W12 = sorted(dd.items(), key=lambda z: z[1][0])[:14]; print("страшные сутки:", [(day(d), round(100*v[0], 1), time.strftime("%H", time.gmtime(v[1]))) for d, v in W12]); json.dump([[day(d), v[0]] for d, v in W12], open("step2/out/net_uni2/worst.json", "w"))
for m in sorted({day(d)[:7].replace("-", "") for d, _ in W12}):
    pm = f"{int(m[:4])-(m[4:] == '01')}{(int(m[4:])-2)%12+1:02d}"; U["bad"+m] = sorted(month(pm, sorted(TY)+[c for c, e in GO.items() if e.replace("-", "") >= m]), key=lambda d: -d["оборот"]); print("для", m, "годны", len([d for d in U["bad"+m] if d["спред"] >= 4]), flush=True); json.dump(U, open("step2/out/net_uni2/universe.json", "w"), ensure_ascii=False)
