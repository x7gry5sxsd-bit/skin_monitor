import re, traceback
from lib import *
def tg(ch, since):
    o, bf = [], None
    for _ in range(900):
        try: r = S.get(f"https://t.me/s/{ch}", params={"before": bf} if bf else None, timeout=30)
        except Exception: time.sleep(3); continue
        if r.status_code == 429: time.sleep(10); continue
        if r.status_code != 200: print(ch, "HTTP", r.status_code); break
        ids, old = [], False
        for b in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
            p = re.search(r'data-post="[^"/]+/(\d+)"', b); x = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', b, re.S); t = re.search(r'<time[^>]*datetime="([^"]+)"', b)
            if not p: continue
            ids.append(int(p.group(1)))
            if x and t: u = dt.datetime.fromisoformat(t.group(1).replace("Z", "+00:00")).timestamp(); o.append((u, re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", x.group(1))).replace("&amp;", "&")[:2500])); old |= u < since
        if not ids or old or min(ids) == bf: break
        bf = min(ids); time.sleep(.35)
    return sorted(set(o))
SINCE = ts(2024, 1, 1); gc = {x["name"][:-5] for x in contracts()}; now = int(time.time())
U = tg("upbit_news", SINCE); B = tg("binance_announcements", SINCE); print("постов Upbit", len(U), day(U[0][0]) if U else "", "Binance", len(B), day(B[0][0]) if B else "")
def kind(x):
    h = x[:260]
    if re.search("거래지원 종료|거래 지원 종료", h): return "делистинг"
    if re.search("유의 ?종목", h): return "метка"
    if "신규" in h and "거래지원" in h: return "листинг"
    if not re.search("입금|출금", h): return None
    both = "입출금" in h or ("입금" in h.replace("입출금", "") and "출금" in h.replace("입출금", "")); d = "оба" if both else "ввод" if "입금" in h else "вывод"
    if re.search("재개|완료", h): return "открыли_" + d
    if re.search("중단|중지|제한|지연|종료", h): return "закрыли_" + d
    return "прочее_" + d
ev = collections.defaultdict(list); smp = collections.defaultdict(list); last = {}
for t, x in U:
    k = kind(x)
    if not k: continue
    smp[k].append(re.sub(r"\s+", " ", x)[:150])
    for c in dict.fromkeys(re.findall(r"\(([A-Z0-9]{2,12})\)", x[:1500])):
        if c in gc and c not in ("BTC", "KRW", "USDT", "ETH") and t - last.get((k, c), 0) > 7*86400: last[(k, c)] = t; ev[k].append((c, int(t), x))
mo = (now-SINCE)/86400/30.4
for k in sorted(smp): print("%-18s постов %4d, монет с фьючерсом %4d (%.1f в месяц) | %s" % (k, len(smp[k]), len(ev[k]), len(ev[k])/mo, " || ".join(smp[k][:3])))
F9 = sum("입출금" in x[:260] and "중단" in x[:260] for _, x in U); print("старая проверка F09/F10 брала только «입출금 … 중단» (ввод И вывод сразу): таких постов", F9)
bask = [c for c in "ETH XRP SOL DOGE ADA AVAX LINK DOT LTC BCH NEAR ATOM FIL ARB OP APT SUI INJ TIA SEI UNI AAVE LDO CRV GALA SAND MANA AXS CHZ ALGO XLM HBAR ICP ETC EGLD IMX STX GMT APE JASMY".split() if c in gc]; BK = dict(zip(bask, pmap(lambda c: gcandles(c+"_USDT", "1h", SINCE-4*86400, now), bask, 8)))
def med(t0, h): x = [BK[c][t0+h*3600][3]/BK[c][t0][3]-1 for c in bask if BK[c] and t0 in BK[c] and t0+h*3600 in BK[c]]; return float(np.median(x)) if len(x) > 15 else None
def fr(c, a, b): return sum(float(x["r"]) for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": b}) or [] if a < int(x["t"]) <= b)
def prem(c, t):
    f = lambda m: get("https://api.upbit.com/v1/candles/minutes/60", market=m, count=1, to=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t+3600))); a, b = f("KRW-"+c), f("KRW-USDT"); return (a[0]["trade_price"]/b[0]["trade_price"]) if a and b else None
def one(e):
    c, t, x = e; t0 = t//3600*3600; t0 += 0 if False else 3600                 # вход: закрытие часа, следующего за объявлением
    k = gcandles(c+"_USDT", "1h", t0-80*3600, t0+172*3600); r = {"c": c, "t": t}
    if t0 not in k: return None
    for h in (24, 72, 168):
        m = med(t0, h)
        if t0+h*3600 in k and m is not None: r[str(h)] = k[t0+h*3600][3]/k[t0][3]-1-m
    m = med(t0-72*3600, 72)
    if t0-72*3600 in k and m is not None: r["до72"] = k[t0][3]/k[t0-72*3600][3]-1-m
    r["фанд72"] = fr(c, t0, t0+72*3600); p0, p1 = prem(c, t0), prem(c, t0+24*3600)
    if p0 and p1 and t0+24*3600 in k: r["перепл0"] = p0/k[t0][3]-1; r["перепл24"] = p1/k[t0+24*3600][3]-1
    r["макс72"] = max(k[q][1] for q in k if t0 < q <= t0+72*3600)/k[t0][3]-1 if t0+72*3600 in k else None
    return r
R = {}
for k in ("закрыли_ввод", "закрыли_вывод", "закрыли_оба", "открыли_ввод", "открыли_вывод", "открыли_оба", "делистинг", "метка"):
    z = [x for x in pmap(one, ev[k], 4) if x]; R[k] = z
    for h in ("24", "72", "168"):
        x = [q[h] for q in z if h in q]; g = [q["t"]//604800 for q in z if h in q]; o = np.argsort([q["t"] for q in z if h in q]); y = np.array(x)[o]; n = len(x)
        if n >= 8: print("%-15s %3s ч: n %3d, ход Gate сверх корзины %+.2f%% (медиана %+.2f%%), вверх %.0f%%, t %.2f, половины %+.2f / %+.2f" % (k, h, n, 100*np.mean(x), 100*np.median(x), 100*np.mean(np.array(x) > 0), ct(x, g), 100*y[:n//2].mean(), 100*y[n//2:].mean()))
        else: print("%-15s %3s ч: мало (%d) %s" % (k, h, n, [round(100*q, 1) for q in x]))
    p = [(q["перепл0"], q["перепл24"]) for q in z if "перепл0" in q and abs(q["перепл0"]) < 1]; d = [q["до72"] for q in z if "до72" in q]
    if len(p) > 4: print("    переплата к USDT: сразу %+.2f%%, через сутки %+.2f%% (медианы, n %d); за 72 ч ДО события %+.2f%%; фандинг за 72 ч %+.2f%%" % (100*np.median([a for a, _ in p]), 100*np.median([b for _, b in p]), len(p), 100*np.mean(d), 100*np.mean([q["фанд72"] for q in z])))
for h in ("24", "72"):
    a, b = [(q[h], q["t"]//604800) for q in R["закрыли_ввод"] if h in q], [(q[h], q["t"]//604800) for q in R["закрыли_вывод"] if h in q]
    if min(len(a), len(b)) >= 5: s = slope_t([x for x, _ in a+b], [1]*len(a)+[0]*len(b), [g for _, g in a+b]); print("БАРЬЕР %s ч: ввод минус вывод %+.2f п.п., t %.2f" % (h, 100*s[0], s[1]))
print("\n=== делистинги Upbit: что с вводом и выводом ===")
for c, t, x in ev["делистинг"]:
    b = re.sub(r"\s+", " ", x); q = next((z for z in R["делистинг"] if z["c"] == c and z["t"] == t), {}); print(c, day(t), {h: round(100*q[h], 1) for h in ("24", "72", "168") if h in q}, "макс против %+.0f%%" % (100*q["макс72"]) if q.get("макс72") is not None else "", "| ввод/вывод в тексте:", re.findall(r"[^.]{0,30}(?:입금|출금)[^.]{0,30}", b)[:3])
print("\n=== объявления перед взрывами спокойных монет — потом, по events ==="); out("barrier", "posts", [[int(t), "U", sorted(set(re.findall(r"\(([A-Z0-9]{2,12})\)", x[:1500])))] for t, x in U] + [[int(t), "B", sorted(set(re.findall(r"\(([A-Z0-9]{2,12})\)|(?<![A-Z0-9])([A-Z0-9]{2,12})USDT", x[:1500])) and {a or b for a, b in re.findall(r"\(([A-Z0-9]{2,12})\)|(?<![A-Z0-9])([A-Z0-9]{2,12})USDT", x[:1500])})] for t, x in B]); out("barrier", "result", R)
print("\n=== поводы Binance: сколько в месяц ===")
for nm, rx in (("снятие спота", r"(?i)will delist (?!.*(perpetual|futures|margin|loan))"), ("снятие фьючерса", r"(?i)delist.{0,80}(perpetual|USDⓈ-M)"), ("снятие маржи", r"(?i)delist.{0,60}margin|margin.{0,40}delist"), ("тег мониторинга", r"(?i)monitoring tag"), ("раздача", r"(?i)hodler airdrop|launchpool|megadrop"), ("смена плеча", r"(?i)leverage.{0,40}(tier|margin)"), ("новый фьючерс", r"(?i)futures will launch"), ("обмен токена", r"(?i)token swap|redenominat|rebrand")): z = [x for _, x in B if re.search(rx, x[:200])]; print("  %s: %d (%.1f в месяц)" % (nm, len(z), len(z)/mo))
