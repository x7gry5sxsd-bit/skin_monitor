from sixlib import *
nm, P, W, Q, G2, cf = base(); lc = Q["lc"]; ix = {}
for i, c in enumerate(nm): ix[c.replace("1000", "", 1) if c.startswith("1000") else c] = i
E = collections.defaultdict(list)
for e in json.load(open("step2/out/mind2/events.json")): E[e[0]].append((e[1], e[2], e[3]))
E["листинг, 95"] = [(x["c"], x["t"]+3600, 168) for x in json.load(open("step2/out/listing/history.json"))]
for x in json.load(open("step2/out/deadlines/rows.json")):
    if x["k"] == "К1": E["снятие Binance, последние 24 ч"].append((x["c"], int(x["D"])//3600*3600-86400, 24)); E["снятие Binance, от объявления"].append((x["c"], int(x["t"])+3600, max(24, min(168, (int(x["D"])-int(x["t"]))//3600))))
print("\n=== Ш5. Причина и приток до события ===")
for k, v in E.items():
    o = []
    for c, t, H in v:
        i, h = ix.get(c), int(t-T0)//3600-1
        if i is None or not 750 <= h < NF-H-3 or not np.isfinite(lc[i, h]) or not np.isfinite(W[i, 7, h]): continue
        r, _ = pay(P, lc, cf, [i], [h], int(H), -1, .5); sc = np.nansum(G2[i, 0, h-5:h+1])
        if np.isfinite(r[0]): o.append((r[0], W[i, 7, h], Q["s7"][i, h], sc, t, H))
    if len(o) < 30: print("  ", k, "мало", len(o)); continue
    o = np.array(sorted(o, key=lambda x: x[4])); g = o[:, 4]//604800; y = 100*o[:, 0]; hf = np.arange(len(o)) < len(o)//2; ter = np.quantile(o[:, 1], [1/3, 2/3])
    s = [slope_t(rankdata(y)/len(y), rankdata(o[:, j])/len(y), g) for j in (1, 2, 3)]; ch = [np.corrcoef(rankdata(y[m]), rankdata(o[m, 1]))[0, 1] for m in (hf, ~hf)]
    print("   %s: n %d, все %+.2f%% (t %.2f) | мало новых %+.2f, средне %+.2f, много %+.2f | связь с притоком %+.2f (t %.2f, половины %+.2f/%+.2f) | с размахом t %.2f, с притоком 6 ч t %.2f | медиана новых %.0f%%" % (k, len(o), y.mean(), ct(y, g), y[o[:, 1] <= ter[0]].mean(), y[(o[:, 1] > ter[0]) & (o[:, 1] <= ter[1])].mean(), y[o[:, 1] > ter[1]].mean(), s[0][0], s[0][1], *ch, s[1][1], s[2][1], 100*np.median(o[:, 1])))
print("\nПриток новых по суткам после листинга (доля позиций, открытых за сутки, медиана):"); L_ = [(ix[c], int(t-T0)//3600) for c, t, H in E["листинг, 95"] if c in ix and 200 < int(t-T0)//3600 < NF-200]
print("  ", {d: round(100*float(np.nanmedian([W[i, 7, h+24*d] for i, h in L_]))) for d in range(-2, 8)}, "n", len(L_)); print("   счета лонг/шорт:", {d: round(float(np.nanmedian([P["lsr"][i, h+24*d] for i, h in L_])), 2) for d in range(-2, 8)}); print("   ОИ к часу листинга:", {d: round(100*float(np.nanmedian([P["oi"][i, h+24*d]/P["oi"][i, h-2]-1 for i, h in L_]))) for d in range(-2, 8)})
