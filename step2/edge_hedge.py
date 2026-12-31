from edgelib import *
nm, P, W, Q, G2, cf = prep(); lc, ok = Q["lc"], Q["ok"]; N = lc.shape[1]; ix = {c: i for i, c in enumerate(nm)}; ev = {(x["s"], x["c"], x["t"]): x["f"] for x in json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt"))}; a_ = {"new": "new", "old": "old", "y22": "22", "y20": "20"}[ERA]; O = []
for x in json.load(open(f"step2/out/edoor_{a_}/rows.json"))["строки"]:
    i = ix[ev[x["s"], x["c"], x["t"]]]; a = (x["t"]+7199-T0)//3600; r = dict(c=x["c"], s=x["s"], t=x["t"])
    k = np.where(ok[:, a-2] & np.isfinite(lc[:, a-1]))[0]; k = k[k != i]; v = np.nansum(P["q"][k, a-169:a-1], 1); top = k[np.argsort(-v)][:30]
    for H in (96, 168):
        x1 = a+H; p0 = P["o"][i, a]
        for z in range(a, a+H):
            if P["h"][i, z] >= p0*1.28: x1 = z+1; break                                        # шорт выбило стопом — защиту закрываю тогда же
        def leg(q): e = np.array([lc[j, x1-1] if np.isfinite(lc[j, x1-1]) else lc[j, a-1:x1][np.isfinite(lc[j, a-1:x1])][-1] for j in q]); return float(np.mean(np.expm1(e-lc[q, a-1])-(cf[q, x1]-cf[q, a])))
        r[H] = [x["шорт"][str(H)], leg(top), leg(np.array([ix["BTC"], ix["ETH"]])), leg(k)]
    O.append(r)
json.dump(O, open(f"step2/out/{os.path.basename(sys.argv[0])[:-3]}/h.json", "w")); print(len(O))
