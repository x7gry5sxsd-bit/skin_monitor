import re
from lib import *
def q_(ch, q, pages=60):
    o, bf = {}, None
    for _ in range(pages):
        try: r = S.get(f"https://t.me/s/{ch}", params={"q": q, **({"before": bf} if bf else {})}, timeout=30)
        except Exception: time.sleep(3); continue
        if r.status_code != 200: break
        ids = []
        for b in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
            p = re.search(r'data-post="[^"/]+/(\d+)"', b); x = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', b, re.S); t = re.search(r'<time[^>]*datetime="([^"]+)"', b)
            if p: ids.append(int(p.group(1)))
            if p and x and t: o[int(p.group(1))] = (dt.datetime.fromisoformat(t.group(1).replace("Z", "+00:00")).timestamp(), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x.group(1))).replace("&amp;", "&")[:700])
        if not ids or min(ids) == bf: break
        bf = min(ids); time.sleep(.4)
    return sorted(o.values())
gc = {x["name"][:-5] for x in contracts()}; P = []
for ch in ("BWEnews", "TreeNewsFeed", "NewListingsFeed", "cryptolistings", "wublockchainenglish", "theblockbeats"):
    for q in ("coinbase", "Coinbase roadmap"): z = q_(ch, q); P += [(t, x, ch) for t, x in z]; print(ch, q, len(z), day(z[0][0]) if z else "")
P = sorted(set(P)); R = [(t, x, ch) for t, x, ch in P if re.search(r"(?i)coinbase", x[:250]) and re.search(r"(?i)roadmap|coinbase listing|will (list|add|launch)|to list|adds? support|will be available|路线图|上线|上架|将上", x[:350]) and not re.search(r"(?i)delist|suspend|下架|暂停|premium|etf|q[1-4] |earnings", x[:250])]
print("постов о Coinbase", len(P), "про добавление", len(R)); [print("  ", day(t), ch, x[:170]) for t, x, ch in R[-14:]]
ST = {"USDT", "USDC", "BTC", "ETH", "COIN", "USD", "ETF", "SEC", "CEO", "US", "NFT", "API", "AI", "BASE", "UTC", "ET", "PT", "SOL", "NEWS"}; ev, last = [], {}
for t, x, ch in R:
    k = "дорожная карта" if re.search(r"(?i)roadmap|路线图", x[:350]) else "листинг"; cs = set(re.findall(r"\(\$?([A-Z0-9]{2,12})\)|\$([A-Z0-9]{2,12})\b", x[:350])); cs = {a or b for a, b in cs} or set(re.findall(r"(?<![A-Za-z0-9])([A-Z0-9]{3,10})(?![A-Za-z0-9])", x[:200]))
    for c in cs-ST:
        if c in gc and len(cs) <= 8 and t-last.get(c, 0) > 10*86400: last[c] = t; ev.append((c, int(t), k))
bask = [c for c in "ETH XRP SOL DOGE ADA AVAX LINK DOT LTC BCH NEAR ATOM FIL ARB OP APT SUI INJ TIA SEI UNI AAVE LDO CRV GALA SAND CHZ ALGO XLM HBAR ICP ETC IMX STX".split() if c in gc]; t0 = min(t for _, t, _ in ev)-4*86400 if ev else 0; now = int(time.time()); BK = dict(zip(bask, pmap(lambda c: gcandles(c+"_USDT", "1h", t0, now), bask, 8)))
def med(a, h): x = [BK[c][a+h*3600][3]/BK[c][a][3]-1 for c in bask if BK[c] and a in BK[c] and a+h*3600 in BK[c]]; return float(np.median(x)) if len(x) > 15 else None
def one(e):
    c, t, k = e; a = t//3600*3600+3600; K = gcandles(c+"_USDT", "1h", a-30*3600, a+172*3600); b = t//3600*3600-3600; r = {"c": c, "t": t, "k": k}
    if a not in K or b not in K: return None
    r["первый час"] = K[a][3]/K[b][3]-1; m = med(b-24*3600, 24); r["сутки до"] = K[b][3]/K[b-24*3600][3]-1-m if b-24*3600 in K and m is not None else np.nan
    for h in (24, 72, 168):
        m = med(a, h)
        if a+h*3600 in K and m is not None: r[h] = K[a+h*3600][3]/K[a][3]-1-m
    r["старт"] = None; d = get(f"https://api.exchange.coinbase.com/products/{c}-USD/candles", granularity=3600, start=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t+12*86400)))
    if isinstance(d, list) and d: r["старт"] = min(x[0] for x in d)
    return r
X = [x for x in pmap(one, ev, 4) if x]; print("монет", len(ev), "с фьючерсом и ценой", len(X)); out("cb_up", "rows", X)
for k in ("дорожная карта", "листинг", None):
    Z = [x for x in X if k is None or x["k"] == k]
    if len(Z) < 8: print(k, "мало", len(Z)); continue
    print("\n%s: n %d, сутки до %+.1f%%, вокруг поста (час) %+.1f%%" % (k or "вместе", len(Z), 100*np.nanmean([x["сутки до"] for x in Z]), 100*np.mean([x["первый час"] for x in Z])))
    for h in (24, 72, 168):
        q = sorted((x["t"], x[h]) for x in Z if h in x); y = np.array([v for _, v in q]); n = len(y)//2
        if len(y) >= 8: print("   %3d ч: n %d, сверх корзины %+.2f%% (медиана %+.2f%%), вверх %.0f%%, t %.2f, половины %+.2f / %+.2f" % (h, len(y), 100*y.mean(), 100*np.median(y), 100*(y > 0).mean(), ct(y, [t//604800 for t, _ in q]), 100*y[:n].mean(), 100*y[n:].mean()))
