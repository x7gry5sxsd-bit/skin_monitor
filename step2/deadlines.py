from lib import *
import re
from scipy.stats import rankdata
O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); A = "https://download.gatedata.org/futures_usdt"; now = int(time.time())
def tm(s, t0, d=None):
    m = re.findall(r"(20\d\d)-(\d\d)-(\d\d)\s+(\d\d):(\d\d)", s); q = [ts(*map(int, x)) for x in m]; q = [x for x in q if t0 < x < t0+60*86400]; return q[0] if q else d
up = lambda s: [x for x in re.findall(r"\b[A-Z0-9]{1,12}\b", s) if x not in ("USDT", "AND", "ON", "USD", "UTC", "TRADFI", "M", "BINANCE", "MARGIN", "MULTIPLE", "COIN") and not re.fullmatch(r"20\d\d|\d\d|\d", x)]
E = collections.defaultdict(list)
for t, ti, b in O["bn_cms"]:
    t = int(t); ti = ti.replace("&amp;", "&"); b = re.sub(r"\s+", " ", b)
    if re.match(r"Binance Will Delist .* on 20", ti) or re.search(r"Vote to Delist Results and Will Delist", ti): E["К1"] += [(c, t, tm(b, t, t+14*86400), ti) for c in up(ti.split("Will Delist")[1].split(" on 20")[0])]
    elif re.search(r"Margin( and Loans?| & Loans?)? (Will Delist|Token Delist)", ti, re.I) and "Pairs" not in ti and "Postponed" not in ti:
        h = b[:b.find("Users are strongly")] if "Users are strongly" in b else b[:1500]; c = up(re.split(r"Delist", ti, maxsplit=1)[1].split(" on 20")[0]) or [x for x in re.findall(r"\(([A-Z0-9]{1,12})\)", h) if x != "UTC"]; E["К2"] += [(x, t, tm(b, t), ti) for x in dict.fromkeys(c)]
    elif "Removal of Spot Trading Pairs" in ti:
        h = b.split("Please Note")[0]; E["К3"] += [(x, t, tm(h, t), ti) for x in dict.fromkeys(a for a, q in re.findall(r"([A-Z0-9]{1,12})/([A-Z0-9]{1,8})", h))]
    elif ti.startswith("Binance Futures Will Delist") and "COIN-M" not in ti:
        h = b.split("Please Note")[0]; E["К4"] += [(re.sub(r"^1000+|^1M", "", x), t, tm(h, t), ti) for x in dict.fromkeys(re.findall(r"\b([A-Z0-9]{1,14})USDT\b", ti+" "+h))]
    elif "Alpha Will Remove" in ti: E["К5"] += [(x, t, t+76*3600, ti) for x in up(ti.split("Remove")[1].split("(20")[0])]
for t, x, *_ in json.load(gzip.open("step2/out/dl_api/ann.json.gz", "rt"))["okx|announcements-delistings"]:
    m = re.search(r"OKX to delist (.+?) spot trading pair", x)
    if m and "selected" not in x: E["К6"] += [(c, int(t), int(t)+76*3600, x) for c in up(m.group(1))]
for t, ti, b, st in O["ku"]:
    i = b.find("will be delisted"); h = b[max(0, i-200):i+2500] if i > 0 else b[:0]; E["К7"] += [(c, int(t), int(t)+76*3600, ti) for c in dict.fromkeys(re.findall(r"\(([A-Z0-9]{2,12})\)", h)) if c not in ("UTC", "ST")]
for t, x in O["bn_tg"]:
    m = re.search(r"Binance Will Support the .{0,80}?\(([A-Z0-9]{2,12})\).{0,60}?(Token Swap|Redenomination|Rebranding|Rebrand|Migration|Contract Swap|Token Merge)", x.replace("\n", " "), re.I)
    if m: E["К9"].append((m.group(1), int(t), int(t)+76*3600, x[:140].replace("\n", " ")))
for c, a, z, l, n in O["gate_gone"]:
    if z != "202611" and l and n > 30: E["К8"].append((c, l-25*3600, l+0, "Gate: конец торгов фьючерса"))
spot = collections.defaultdict(list); [spot[c].append(t) for c, t, D, ti in E["К1"]]
for k in list(E):
    v = []; last = {}
    for c, t, D, ti in sorted(E[k], key=lambda x: x[1]):
        if not D or t-last.get(c, -9e9) < 10*86400 or (k != "К1" and any(abs(t-q) <= 14*86400 for q in spot[c])) or t < ts(2023, 12, 1): continue
        last[c] = t; v.append((c, t, D, ti))
    print(k, "в объявлениях", len(E[k]), "после чистки", len(v), day(v[0][1]) if v else "", day(v[-1][1]) if v else "", "| пример", v[-1][:1]+(day(v[-1][1]), time.strftime("%Y-%m-%d %H:%M", time.gmtime(v[-1][2])), v[-1][3][:70]) if v else "", flush=True); E[k] = v
memo = {}
def arc(kind, c, m):
    if (kind, c, m) not in memo: b = get(f"{A}/{kind}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3); memo[(kind, c, m)] = [l.split(",") for l in gzip.decompress(b).decode().splitlines() if l] if b else []
    return memo[(kind, c, m)]
ms = lambda a, b: sorted({time.strftime("%Y%m", time.gmtime(q)) for q in list(range(int(a), int(b), 86400))+[int(b)]})
def hours(c, a, b):
    o = {}
    for m in ms(a, b):
        for p in arc("candlesticks_1h", c, m):
            try: o[int(float(p[0]))] = (float(p[5]), float(p[3]), float(p[4]), float(p[2]), float(p[1]))
            except Exception: pass
    if b >= ts(2026, 12, 1): o.update(gcandles(c+"_USDT", "1h", max(a, ts(2026, 12, 1)), min(b, now)))
    return {t: v for t, v in o.items() if a <= t <= b}
def fund(c, a, b):
    o = {}
    for m in ms(a, b):
        for p in arc("funding_applies", c, m):
            try: o[int(float(p[0]))] = float(p[1])
            except Exception: pass
    if b >= ts(2026, 12, 1):
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": int(max(a, ts(2026, 12, 1))), "to": int(min(b, now))}) or []: o[int(x["t"])] = float(x["r"])
    return sorted((t, r) for t, r in o.items() if a < t <= b)
BK = ["ETH", "XRP", "ADA", "DOGE", "LINK", "AVAX", "DOT", "ATOM", "NEAR", "FIL", "ETC", "LTC", "UNI", "AAVE", "SAND"]
BH = dict(zip(BK, pmap(lambda k: hours(k, ts(2023, 12, 1), now), BK, 5)))
def bask(a, b): q = [v[b][0]/v[a][0]-1 for v in BH.values() if a in v and b in v]; return float(np.median(q)) if q else 0.0
def trade(H, F, a, b, s, sl=.25):
    """s=+1 лонг, −1 шорт; вход и выход по открытию часа"""
    if a not in H: return None
    p = H[a][0]; ex = b
    while ex > a and ex not in H: ex -= 3600
    if ex-a < 3*3600: return None
    r = None
    for t in range(a, ex, 3600):
        if t in H and ((s < 0 and H[t][1] >= p*(1+sl)) or (s > 0 and H[t][2] <= p*(1-sl))): r = -sl-.01; ex = t; break
    if r is None: r = s*(H[ex][0]/p-1)
    fu = -s*sum(x for t, x in F if a < t <= ex); return {"ход": r, "фандинг": fu, "итог": r-.004+fu, "сверх": r-s*bask(a, min(ex, max(BH["ETH"]))), "часов": (ex-a)/3600, "против": max([(H[t][1]/p-1) if s < 0 else (1-H[t][2]/p) for t in range(a, ex+1, 3600) if t in H])}
def one(z):
    k, (c, t, D, ti) = z; a = (int(t)+3600+3599)//3600*3600; b = min(int(D)//3600*3600, a+7*86400); H = hours(c, a-8*86400, max(b, D)+4*86400)
    if a not in H or b-a < 4*3600 or b > now: return None
    F = fund(c, a-3*86400, b); pr = sum(r for q, r in F if a-86400 < q <= a); r = {"k": k, "c": c, "t": t, "D": D, "ti": ti, "a": a, "b": b, "фанд": pr, "шорт": trade(H, F, a, b, -1), "лонг": trade(H, F, a, b, 1), "оборот": sum(v[4]*v[0] for q, v in H.items() if a-7*86400 <= q < a)/7}
    if k == "К1":
        i = (int(D)-86400)//3600*3600; e = int(D)//3600*3600; r["24ч"] = trade(H, fund(c, i-2*86400, e), i, e, -1) if i >= a else None; r["фанд24"] = sum(x for q, x in fund(c, i-2*86400, i) if q > i-86400); pt = [H[q][0] if q in H else None for q in (int(t)//3600*3600, a, a+23*3600, i, e, e+72*3600)]; r["точки"] = pt; r["упало_до_входа"] = 1-pt[3]/pt[0] if pt[0] and pt[3] else None
        kl = get(f"{BN}/klines", symbol=c+"USDT", interval="1h", startTime=(int(t)//3600-168)*3600000, endTime=int(D)*1000, limit=1000, tries=2) or []; q = {x[0]//1000: (float(x[7]), float(x[8]), float(x[10])) for x in kl}
        if len(q) > 170:
            def seg(x, y): w = [q[u] for u in range(x, y, 3600) if u in q]; v, n, u = (sum(z_[j] for z_ in w) for j in range(3)); return [v/len(w), v/max(n, 1), 1-u/max(v, 1e-9)] if w and v > 0 else None
            h0 = int(t)//3600*3600; r["биржа"] = {"до": seg(h0-168*3600, h0), "1й час": seg(h0, h0+3600), "2–24 ч": seg(h0+3600, h0+86400), "середина": seg(h0+86400, i), "последние 24 ч": seg(i, e-3600), "последний час": seg(e-3600, e)}; bv = r["биржа"]["до"]; gv = [v[4]*v[0] for u, v in H.items() if h0-168*3600 <= u < h0]; r["доля_Binance"] = bv[0]/(bv[0]+np.mean(gv)*CTM.get(c, 1)) if bv and gv else None
    return r
CTM = {x["name"][:-5]: float(x.get("quanto_multiplier") or 1) for x in contracts()}
R = [x for x in pmap(one, [(k, e) for k in E for e in E[k]], 6) if x]; print("\nс ценами Gate:", collections.Counter(x["k"] for x in R)); out("deadlines", "rows", R)
def rep(nm, z, f):
    q = [(f(x), x) for x in z]; q = [(v, x) for v, x in q if v]
    if len(q) < 4: print(f"{nm}: n {len(q)} — мало"); return
    g = [x["t"]//86400 for v, x in q]; a = np.array([v["итог"] for v, x in q]); s = np.array([v["сверх"] for v, x in q]); o = np.argsort([x["t"] for v, x in q]); h = len(o)//2; mo = (max(x["t"] for v, x in q)-min(x["t"] for v, x in q))/2.63e6
    print("%s: n %d (дней %d, %.1f в месяц) | ход %+.2f%%, фандинг %+.2f%% | итог %+.2f%%, медиана %+.2f%%, t %.2f, в плюсе %.0f%%, половины %+.2f/%+.2f | сверх корзины %+.2f%%, t %.2f | худший %+.0f%%, часов %.0f" % (nm, len(q), len(set(g)), len(q)/max(mo, 1), 100*np.mean([v["ход"] for v, x in q]), 100*np.mean([v["фандинг"] for v, x in q]), 100*a.mean(), 100*np.median(a), ct(a, g), 100*(a > 0).mean(), 100*a[o[:h]].mean(), 100*a[o[h:]].mean(), 100*s.mean(), ct(s, g), 100*a.min(), np.median([v["часов"] for v, x in q])), flush=True)
K = lambda k: [x for x in R if x["k"] == k]; sh, lo = (lambda x: x["шорт"]), (lambda x: x["лонг"]); crowd = lambda x: x["лонг"] if x["фанд"] < 0 else x["шорт"] if x["фанд"] > 0 else None
print(); rep("К1 спот Binance, от объявления до срока, шорт (сверка)", K("К1"), sh); rep("К1 за 24 ч до срока, шорт (сверка)", K("К1"), lambda x: x.get("24ч")); rep("К2 маржа и займы, ЛОНГ", K("К2"), lo); rep("К3 одна пара, шорт (ожидаем ноль)", K("К3"), sh); rep("К4а фьючерс Binance, против толпы", K("К4"), crowd); rep("К4б фьючерс Binance, шорт", K("К4"), sh); rep("К5 Alpha, шорт", K("К5"), sh); rep("К6 OKX, шорт", K("К6"), sh); rep("К7 KuCoin, шорт", K("К7"), sh); rep("К8а фьючерс Gate, против толпы", K("К8"), crowd); rep("К8б фьючерс Gate, шорт", K("К8"), sh); rep("К9 обмен токена, шорт", K("К9"), sh)
for k in ("К2", "К4", "К8"):
    for nm, f in (("фандинг < −0,1%", lambda x: x["фанд"] < -.001), ("около нуля", lambda x: abs(x["фанд"]) <= .001), ("> +0,1%", lambda x: x["фанд"] > .001)): z = [x for x in K(k) if f(x) and x["лонг"]]; print("   ", k, nm, "n", len(z), "ход лонга %+.1f%%, сверх %+.1f%%" % (100*np.mean([x["лонг"]["ход"] for x in z]), 100*np.mean([x["лонг"]["сверх"] for x in z])) if z else "")
Z = [x for x in K("К1") if x.get("24ч")]; print("\nК10. Фандинг прошлых суток до входа за 24 ч"); g = [x["D"]//86400 for x in Z]; d = np.array([x["фанд24"] <= -.003 for x in Z]); v = np.array([x["24ч"]["итог"] for x in Z])
if d.sum() > 3: b, t = slope_t(v, d.astype(float), g); print("   дорогой n %d: %+.1f%%, дешёвый n %d: %+.1f%%, разность %+.1f, t %.2f" % (d.sum(), 100*v[d].mean(), (~d).sum(), 100*v[~d].mean(), 100*b, t))
print("К11–К13. Когда закон не срабатывает"); s = np.array([x["24ч"]["сверх"] for x in Z]); cn = collections.Counter(x["t"] for x in Z)
for nm, f in (("упало до входа", [x["упало_до_входа"] for x in Z]), ("доля оборота Binance", [x.get("доля_Binance") for x in Z]), ("монет в объявлении", [cn[x["t"]] for x in Z])):
    k = [i for i, q in enumerate(f) if q is not None]
    if len(k) < 20: print("  ", nm, "мало", len(k)); continue
    a, y = rankdata([f[i] for i in k]), rankdata(s[k]); gg = [g[i] for i in k]; b, t = slope_t(y, a, gg); h = len(k)//2; m = a > np.median(a); print("   %s: n %d, связь %+.2f (половины %+.2f/%+.2f), t %.2f; больше → %+.1f%%, меньше → %+.1f%%" % (nm, len(k), np.corrcoef(a, y)[0, 1], np.corrcoef(a[:h], y[:h])[0, 1], np.corrcoef(a[h:], y[h:])[0, 1], t, 100*s[k][m].mean(), 100*s[k][~m].mean()))
print("\nКогда падает (К1): медиана цены к цене часа объявления"); P = np.array([[q/x["точки"][0]-1 for q in x["точки"]] for x in Z if all(x["точки"][:5]) and x["точки"][5]] , float); P5 = np.array([[q/x["точки"][0]-1 for q in x["точки"][:5]] for x in Z if all(x["точки"][:5])], float); print("   через час, сутки, за 24 ч до срока, срок:", (100*np.median(P5, 0)[1:]).round(1).tolist(), "n", len(P5), "| ещё через 72 ч", (100*np.median(P[:, 5])).round(1) if len(P) else "—", "n", len(P))
print("Кто продаёт (Binance спот), медианы: оборот к обычному часу, размер сделки к обычному, доля рыночных продаж"); W = [x["биржа"] for x in Z if x.get("биржа")]
for sg in ("до", "1й час", "2–24 ч", "середина", "последние 24 ч", "последний час"): q = [(w[sg], w["до"]) for w in W if w.get(sg) and w.get("до")]; print("   %s: n %d, ×%.1f, ×%.2f, %.1f%%" % (sg, len(q), np.median([a[0]/b[0] for a, b in q]), np.median([a[1]/b[1] for a, b in q]), 100*np.median([a[2] for a, b in q]))) if q else print("  ", sg, "нет")
print("\nНеудачи К1 за 24 ч:"); [print("  ", x["c"], day(x["D"]), "%+.1f%%" % (100*x["24ч"]["итог"]), "упало до входа %+.0f%%" % (100*(x["упало_до_входа"] or 0)), "фандинг %.2f%%" % (100*x["фанд24"]), "против %+.0f%%" % (100*x["24ч"]["против"])) for x in Z if x["24ч"]["итог"] < 0]
