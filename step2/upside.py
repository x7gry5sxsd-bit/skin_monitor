import re
from lib import *
src = open("step2/barrier.py").read(); exec(src[src.index("def tg("):src.index("SINCE = ")]); SINCE = ts(2024, 1, 1); now = int(time.time()); gc = {x["name"][:-5] for x in contracts()}; B = tg("binance_announcements", SINCE); U = tg("upbit_news", SINCE); print("постов", len(B), len(U))
R = [("снята метка мониторинга или Seed", r"(?i)remov\w+.{0,40}(monitoring|seed) tag|(monitoring|seed) tag.{0,40}remov"), ("обмен токена, ребрендинг", r"(?i)token swap|redenominat|rebrand|contract swap"), ("новые пары, маржа, заём", r"(?i)(adds?|added|will add).{0,80}(pair|margin|loan|earn|convert|portfolio|collateral)"), ("листинг спота Binance", r"(?i)binance will list"), ("фьючерс Binance", r"(?i)futures will launch|launch.{0,40}perpetual"), ("сжигание, выкуп", r"(?i)burn|buyback"), ("хардфорк, обновление сети", r"(?i)network upgrade|hard fork"), ("закрыты ввод и вывод (Binance)", r"(?i)(suspen|temporar).{0,60}(deposit|withdraw)")]
ST = {"USDT", "USDC", "BTC", "ETH", "BNB", "FDUSD", "TRY", "EUR", "BUSD", "TUSD", "USD", "THE", "AND", "API", "VIP", "NFT", "FAQ", "UTC", "ALL", "NEW", "USD1", "U"}; ev = collections.defaultdict(list); last = {}
for t, x in B:
    h = x[:220]
    for n, r in R:
        if re.search(r, h):
            cs = set(re.findall(r"\(([A-Z0-9]{2,12})\)", x[:700])) | set(re.findall(r"(?<![A-Z0-9])([A-Z0-9]{2,12})/?(?:USDT|USDC|TRY)(?![A-Z])", x[:700])) | (set(re.findall(r"(?<![A-Za-z0-9])([A-Z0-9]{2,10})(?![A-Za-z0-9])", h)) if n.startswith(("снята", "обмен")) else set())
            for c in cs:
                if c in gc and c not in ST and t-last.get((n, c), 0) > 7*86400 and len(cs) <= 25: last[(n, c)] = t; ev[n].append((c, int(t)))
            break
for t, x in U:
    n = "Upbit: метка снята" if re.search("유의 ?종목", x[:260]) and "해제" in x[:260] else "Upbit: новый рынок KRW" if "신규" in x[:260] and "거래지원" in x[:260] and "KRW" in x[:260] else None
    if n:
        for c in set(re.findall(r"\(([A-Z0-9]{2,12})\)", x[:600])):
            if c in gc and c not in ST and t-last.get((n, c), 0) > 7*86400: last[(n, c)] = t; ev[n].append((c, int(t)))
bask = [c for c in "ETH XRP SOL DOGE ADA AVAX LINK DOT LTC BCH NEAR ATOM FIL ARB OP APT SUI INJ TIA SEI UNI AAVE LDO CRV GALA SAND CHZ ALGO XLM HBAR ICP ETC IMX STX GMT APE JASMY".split() if c in gc]; BK = dict(zip(bask, pmap(lambda c: gcandles(c+"_USDT", "1h", SINCE-4*86400, now), bask, 8))); mo = (now-SINCE)/86400/30.4
def med(t0, h): x = [BK[c][t0+h*3600][3]/BK[c][t0][3]-1 for c in bask if BK[c] and t0 in BK[c] and t0+h*3600 in BK[c]]; return float(np.median(x)) if len(x) > 15 else None
def one(e):
    c, t = e; t0 = t//3600*3600+3600; k = gcandles(c+"_USDT", "1h", t0-30*3600, t0+76*3600); r = {}
    if t0 not in k: return None
    for h in (4, 24, 72):
        m = med(t0, h)
        if t0+h*3600 in k and m is not None: r[h] = k[t0+h*3600][3]/k[t0][3]-1-m
    m = med(t0-24*3600, 24); r["до"] = k[t0][3]/k[t0-24*3600][3]-1-m if t0-24*3600 in k and m is not None else np.nan; r["t"] = t; r["макс"] = max(k[q][1] for q in k if t0 < q <= t0+72*3600)/k[t0][3]-1 if t0+3600 in k else np.nan; return r
for n, z in ev.items():
    X = [x for x in pmap(one, z, 6) if x]; print("\n%s: монет %d (%.1f в месяц), с ценой %d; сутки до входа %+.2f%%" % (n, len(z), len(z)/mo, len(X), 100*np.nanmean([x["до"] for x in X]) if X else 0))
    for h in (4, 24, 72):
        q = sorted([(x["t"], x[h]) for x in X if h in x]); y = np.array([a for _, a in q]); k = len(y)//2
        if len(y) >= 15: print("   %2d ч: n %d, сверх корзины %+.2f%% (медиана %+.2f%%), вверх %.0f%%, t %.2f, половины %+.2f / %+.2f" % (h, len(y), 100*y.mean(), 100*np.median(y), 100*(y > 0).mean(), ct(y, [t//604800 for t, _ in q]), 100*y[:k].mean(), 100*y[k:].mean()))
