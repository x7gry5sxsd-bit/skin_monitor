"""Hyperliquid: открытые задания (TWAP). Кто обязан купить, сколько осталось и слышит ли это Binance. Правила — PREREG_HAND.md."""
from lib import *
def post(b, tries=5):
    for k in range(tries):
        try:
            r = S.post("https://api.hyperliquid.xyz/info", json=b, timeout=40)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(2+3*k)
L = get("https://api.hypurrscan.io/twap/*"); print("в открытом списке", len(L), "с", time.strftime("%d.%m %H:%M", time.gmtime(min(x["time"] for x in L)/1e3)), "по", time.strftime("%d.%m %H:%M", time.gmtime(max(x["time"] for x in L)/1e3))); U = sorted({x["user"] for x in L}); print("людей", len(U), "исходы", collections.Counter(str(x.get("ended")) for x in L).most_common(8))
meta = post({"type": "metaAndAssetCtxs"}); names = [x["name"] for x in meta[0]["universe"]]; W = {}
def hist(u): time.sleep(.6); return u, post({"type": "twapHistory", "user": u}) or []
for u, h in pmap(hist, U, 2):
    for x in h:
        s = x["state"]; k = (u, s["coin"], s["timestamp"]); w = W.setdefault(k, dict(u=u, c=s["coin"], t=s["timestamp"]/1e3, s=1 if s["side"] == "B" else -1, sz=float(s["sz"]), m=int(s["minutes"]), ro=bool(s["reduceOnly"]), rnd=bool(s.get("randomize")))); st = x["status"]["status"]
        if st != "activated": w.update(кон=st, tк=x["time"], ntl=float(s["executedNtl"]), исп=float(s["executedSz"]))
T = [w for w in W.values() if w["m"] >= 5]; print("заданий из истории", len(W), "от 5 минут", len(T), "людей", len({w["u"] for w in T}), "с", time.strftime("%Y-%m-%d", time.gmtime(min(w["t"] for w in T)))); print("исходы", collections.Counter(w.get("кон") for w in T)); print("сроки, минут: медиана", np.median([w["m"] for w in T]), "четверти", np.quantile([w["m"] for w in T], [.25, .75])); json.dump(T, gzip.open("step2/out/hl_twap/twaps.json.gz", "wt"))
V = "https://data.binance.vision/data/futures/um/daily/klines"; mp = lambda c: ("1000"+c[1:] if c[0] == "k" else c)+"USDT"
def kl(a):
    s, d = a; b = get(f"{V}/{s}/1m/{s}-1m-{d}.zip", raw=True, tries=3)
    if not b: return a, None
    f = zipfile.ZipFile(io.BytesIO(b)); x = [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines()]; return a, np.array([(int(l[0])//1000, float(l[1]), float(l[4]), float(l[7]), float(l[10])) for l in x if l[0].isdigit()])
T = [w for w in T if ":" not in w["c"] and not w["c"].startswith("@") and "/" not in w["c"] and w["t"] >= ts(2025, 1, 1)]; need = sorted({(mp(w["c"]), day(w["t"]+k*86400)) for w in T for k in (-1, 0, 1)}); need = [x for x in need if x[1] <= "2026-12-30"]; print("монето-дней", len(need), flush=True); K = {}
for (s, d), x in pmap(kl, need, 24):
    if x is not None and len(x): K.setdefault(s, []).append(x)
P = {}
for s, v in K.items(): x = np.concatenate(v); x = x[np.unique(x[:, 0], return_index=True)[1]]; P[s] = x
B = P["BTCUSDT"] if "BTCUSDT" in P else None; HZ = (1, 5, 10, 15, 60); R = []
def px(s, t):
    x = P.get(s); i = None if x is None else np.searchsorted(x[:, 0], t); return None if x is None or i >= len(x) or x[i, 0] != t else i
for w in T:
    s = mp(w["c"]); t0 = (int(w["t"])//60+1)*60; i = px(s, t0)
    if i is None or i < 1441 or P[s][i-1440, 0] != t0-86400: continue
    x = P[s]; tv = x[i-1440:i, 3].mean(); fin = w.get("tк") or (w["t"]+w["m"]*60); real = min(fin, w["t"]+w["m"]*60); pr = x[i, 1]; ntl = w["sz"]*pr/(1000 if s.startswith("1000") else 1); r = dict(c=w["c"], t=t0, s=w["s"], m=w["m"], ntl=ntl, dl=ntl/w["m"]/max(tv, 1), u=w["u"], ro=w["ro"], кон=w.get("кон"), прош=(fin-w["t"])/60, sig=float(np.std(np.diff(np.log(x[i-60:i, 2])))*math.sqrt(10)))
    for h in HZ:
        j = px(s, t0+h*60); r[f"r{h}"] = None if j is None else w["s"]*(x[j, 1]/pr-1); q = px(s, t0-h*60); r[f"до{h}"] = None if q is None else w["s"]*(pr/x[q, 1]-1)
    e = (int(real)//60+1)*60; j = px(s, e)
    if j is not None:
        r["rк"] = w["s"]*(x[j, 1]/pr-1)
        for h in (5, 15, 60): q = px(s, e+h*60); r[f"п{h}"] = None if q is None else w["s"]*(x[q, 1]/x[j, 1]-1)
    for k in (-1, 1):
        a, b = px(s, t0+k*86400), px(s, t0+k*86400+900)
        if a is not None and b is not None: r[f"к{k}"] = w["s"]*(x[b, 1]/x[a, 1]-1)
    R.append(r)
print("с ценой", len(R), "монет", len({r["c"] for r in R}), "людей", len({r["u"] for r in R})); json.dump(R, gzip.open("step2/out/hl_twap/rows.json.gz", "wt"))
def line(n, Z):
    if len(Z) < 25: return print("  ", n, "мало", len(Z))
    o = []
    for k in ("до15", "r1", "r5", "r10", "r15", "r60", "rк", "п5", "п15", "п60", "к-1"):
        v = [(r[k], f"{r['c']}{r['t']//3600}") for r in Z if r.get(k) is not None]
        if len(v) > 20: a = [x for x, _ in v]; o.append("%s %+.3f (t %.1f)" % (k, 100*np.mean(a), ct(a, [g for _, g in v])))
    print("  ", n, "n", len(Z), "верно за 15 мин %.0f%%" % (100*np.mean([r["r15"] > 0 for r in Z if r["r15"] is not None])), "|", " ".join(o), flush=True)
CUT = ts(2026, 11, 1)
for nm, f in (("поиск до 01.11", lambda r: r["t"] < CUT), ("проверка ноябрь–декабрь", lambda r: r["t"] >= CUT)):
    print("\n"+nm); Z = [r for r in R if f(r)]; line("все", Z)
    for a, b, l in ((0, .01, "доля до 1%"), (.01, .05, "доля 1–5%"), (.05, .2, "доля 5–20%"), (.2, 1e9, "доля от 20%")): line(l, [r for r in Z if a <= r["dl"] < b])
    for sg, l in ((1, "покупка"), (-1, "продажа")): line(l+", доля от 5%", [r for r in Z if r["s"] == sg and r["dl"] >= .05])
    line("дошли до конца, доля от 5%", [r for r in Z if r["кон"] == "finished" and r["dl"] >= .05]); line("прерваны, доля от 5%", [r for r in Z if r["кон"] in ("terminated", "error") and r["dl"] >= .05]); line("без BTC/ETH/HYPE, доля от 5%", [r for r in Z if r["c"] not in ("BTC", "ETH", "HYPE") and r["dl"] >= .05])
fr = [min(r["прош"]/r["m"], 1) for r in R if r["кон"]]; print("\nсколько доходит: дошли %.0f%%, медиана пройденного у прерванных %.0f%%" % (100*np.mean([r["кон"] == "finished" for r in R if r["кон"]]), 100*np.median([min(r["прош"]/r["m"], 1) for r in R if r["кон"] in ("terminated",)] or [np.nan])))
