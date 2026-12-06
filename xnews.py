# xnews.py — АНАЛИТИКА НОВОСТЕЙ (06.12). НИЧЕГО НЕ ТОРГУЕТ: сбор, оценка, календарь, бумага и алерты.
#
#   ЗАЧЕМ. На истории (журнал, блок N) незапланированная новость НЕ даёт преимущества с нашей задержкой: ход проходит
#   за 1–5 минут (кейс 05.12: +4,2% за 15 мин, вход через 5 мин — −1% за час, −3% за 4 ч). Плановые события
#   (ФРС, CPI, NFP) направления не предсказывают, но размах первого часа в 2–2,5 раза больше обычного.
#   Поэтому модуль (1) собирает ленту и пишет, куда пошла цена ПОСЛЕ каждой новости (+1/+4/+24 ч) — это и есть
#   история для будущих проверок, (2) ведёт календарь на 30 дней и предупреждает о событиях, (3) ведёт бумагу
#   единственного кандидата: анонс листинга OKX → шорт перпа Gate на 24 ч (история: 18 сделок, +5,05% сверх рынка,
#   t=2,6, обе половины в плюсе — ⚠️ мало данных).
#
#   ИСТОЧНИКИ (каждый можно выключить в XNW_OFF через запятую; статус, задержка и ошибки — /news/sources):
#     rss: CoinDesk, The Block, Cointelegraph, Decrypt, ФРС, SEC, CFTC, Минфин США, BLS, блог Coinbase;
#     биржи: Binance (новые листинги, делистинги), OKX (листинги, делистинги);
#     tg: публичные каналы XNW_TG (через t.me/s); gdelt: мировая лента; reddit: r/CryptoCurrency;
#     llama: взломы и выпуск стейблкоинов (DefiLlama); pm: цены Polymarket на решения ФРС;
#     cryptopanic: только с ключом XNW_CRYPTOPANIC_KEY.
#   ОЦЕНКА: дубль/новая (похожесть заголовков за 12 ч), категория, монеты, направление и сила — правилами;
#   важные новости дооценивает ИИ (ANTHROPIC_API_KEY, XNW_AI=1, не больше XNW_AI_DAY в сутки). Уверенность правил —
#   «🧪 не проверено», пока проверка вперёд (/news, «проверка_ценой») не наберёт ≥30 новостей в категории.
#   АЛЕРТЫ: 📰 НОВОСТЬ — сила ≥ XNW_ALERT_MIN (3), не больше XNW_TG_MAX (8) в сутки; 📅 СОБЫТИЕ — за сутки и за час;
#   сводка — раз в сутки в XNW_DAILY_H (9) по Франкфурту. XNW_TG=0 — без Telegram. XNW_ON=0 — модуль выключен.
#   Страницы (?t=STATS_TOKEN): /news, /news/brief, /news/sources, /news/calendar.
import os, re, time, json, html, hashlib, threading, logging, datetime as dt
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xnews v1.2 · 06.12"
ON = env("XNW_ON", "1") == "1"
TG_ON = env("XNW_TG", "1") == "1"
OFF = {s.strip() for s in env("XNW_OFF", "reddit,rss:treasury,rss:bls,rss:coinbase").split(",") if s.strip()}   # (v1.1) с Render эти отвечают 403/404
TG_CH = [s.strip() for s in env("XNW_TG_CH", "WatcherGuru,whale_alert_io").split(",") if s.strip()]
ALERT_MIN = float(env("XNW_ALERT_MIN", "3"))
TG_MAX = int(env("XNW_TG_MAX", "8"))
DAILY_H = int(env("XNW_DAILY_H", "9"))
AI_ON = env("XNW_AI", "0") == "1"                 # (v1.2) ИИ выключен по умолчанию: оценка — правилами
AI_KEY = env("ANTHROPIC_API_KEY") or env("XEV_AI_KEY")
AI_MODEL = env("XNW_AI_MODEL", "claude-haiku-5-5")
AI_DAY = int(env("XNW_AI_DAY", "60"))
CP_KEY = env("XNW_CRYPTOPANIC_KEY")
FRED_KEY = env("FRED_API_KEY")
OKX_SHORT_USD = float(env("XNW_OKX_USD", "20"))          # бумажный размер шорта на листинге OKX
COST = 0.0025
NY = ZoneInfo("America/New_York"); FR = ZoneInfo("Europe/Berlin")
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xnews")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (compatible; skin_monitor news reader)"})
L = {"news": [], "seen": [], "src": {}, "cal": [], "okx": [], "okx_done": [], "sent": {}, "ai_day": {}, "stbl": []}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return dt.datetime.fromtimestamp(t, FR).strftime(f)

def say(text):
    if not TG_ON: return
    try: mm.tg(text)
    except Exception: log.exception("xnews tg")

# ───────────────────────── источники ─────────────────────────
RSS = {
    "coindesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "theblock": "https://www.theblock.co/rss.xml",
    "cointelegraph": "https://cointelegraph.com/rss",
    "decrypt": "https://decrypt.co/feed",
    "fed": "https://www.federalreserve.gov/feeds/press_all.xml",
    "sec": "https://www.sec.gov/news/pressreleases.rss",
    "cftc": "https://www.cftc.gov/RSS/RSSGP/rssgp.xml",
    "treasury": "https://home.treasury.gov/news/press-releases/feed",
    "bls": "https://www.bls.gov/feed/bls_latest.rss",
    "coinbase": "https://www.coinbase.com/blog/rss.xml",
}
NXT = {}
EVERY = {"rss": 120, "binance": 120, "okx": 120, "tg": 60, "gdelt": 900, "reddit": 300, "llama": 1800, "stbl": 6 * 3600,
         "pm": 3600, "cryptopanic": 300, "cal": 6 * 3600}

def mark(name, ok, n=0, err=None, lag=None):
    s = L["src"].setdefault(name, {"ok": 0, "err": 0, "n": 0})
    s["t"] = int(time.time())
    if ok: s["ok"] += 1; s["n"] += n; s["last_err"] = s.get("last_err") if s["err"] else None
    else: s["err"] += 1; s["last_err"] = str(err)[:160]
    s["status"] = "ok" if ok else "ошибка"
    if lag is not None:
        s["lag_s"] = lag                                   # задержка: время получения минус время публикации (медиана свежих)

def ptime(s):
    if not s: return None
    s = s.strip()
    for f in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            d = dt.datetime.strptime(s, f)
            if d.tzinfo is None: d = d.replace(tzinfo=dt.timezone.utc)
            return int(d.timestamp())
        except Exception: pass
    try: return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
    except Exception: return None

def parse_rss(text):
    out = []
    if isinstance(text, bytes): text = text.decode("utf-8", "replace")
    text = text.lstrip("\ufeff \r\n\t")                   # (v1.1) у ленты ФРС перед XML бывает мусор
    i = text.find("<"); text = text[i:] if i > 0 else text
    root = ET.fromstring(text.encode())
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"): continue
        g = {c.tag.split("}")[-1]: c for c in it}
        title = (g.get("title").text or "") if g.get("title") is not None else ""
        link = ""
        if g.get("link") is not None: link = g["link"].text or g["link"].get("href") or ""
        ts = None
        for k in ("pubDate", "published", "updated", "date"):
            if g.get(k) is not None and g[k].text: ts = ptime(g[k].text); break
        desc = (g.get("description").text or "") if g.get("description") is not None else ""
        out.append({"title": html.unescape(re.sub(r"<[^>]+>", " ", title)).strip(), "url": link.strip(), "ts": ts,
                    "body": html.unescape(re.sub(r"<[^>]+>", " ", desc))[:400]})
    return out

def src_rss(name, url):
    r = S.get(url, timeout=20)
    if r.status_code == 429:
        NXT[f"rss:{name}"] = time.time() + 900                # (v1.1) CoinDesk режет частые запросы — пауза 15 мин
    if r.status_code != 200: raise RuntimeError(f"HTTP {r.status_code}")
    return [dict(x, src=name) for x in parse_rss(r.content)[:30]]

def src_binance():
    out = []
    for cat, kind in ((48, "листинг"), (161, "делистинг")):
        d = S.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
                  params={"type": 1, "catalogId": cat, "pageNo": 1, "pageSize": 15}, timeout=20).json()
        for c in (d.get("data") or {}).get("catalogs") or []:
            for a in c.get("articles") or []:
                out.append({"src": "binance", "title": a.get("title", ""), "ts": int(a.get("releaseDate", 0)) // 1000 or None,
                            "url": f"https://www.binance.com/en/support/announcement/{a.get('code', '')}", "hint": kind})
    return out

def src_okx():
    out = []
    for t, kind in (("announcements-new-listings", "листинг"), ("announcements-delistings", "делистинг")):
        d = S.get("https://www.okx.com/api/v5/support/announcements", params={"annType": t, "page": 1}, timeout=20).json()
        for blk in d.get("data") or []:
            for a in blk.get("details") or []:
                out.append({"src": "okx", "title": a.get("title", ""), "ts": int(a.get("pTime", 0)) // 1000 or None,
                            "url": a.get("url", ""), "hint": kind})
    return out

def src_tg():
    out = []
    for ch in TG_CH:
        r = S.get(f"https://t.me/s/{ch}", timeout=20, headers={"Accept": "text/html"})
        if r.status_code != 200: raise RuntimeError(f"t.me/{ch} HTTP {r.status_code}")
        for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:][-20:]:
            txt = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
            tm = re.search(r'<time datetime="([^"]+)"', blk)
            pid = re.search(r'data-post="([^"]+)"', blk)
            if not txt: continue
            t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", " ", txt.group(1)))).strip()
            out.append({"src": f"tg:{ch}", "title": t[:300], "ts": ptime(tm.group(1)) if tm else None,
                        "url": f"https://t.me/{pid.group(1)}" if pid else ""})
        time.sleep(1)
    return out

def src_gdelt():
    r = S.get("https://api.gdeltproject.org/api/v2/doc/doc", timeout=30, params={
        "query": "(bitcoin OR crypto OR cryptocurrency OR ethereum) sourcelang:english", "mode": "artlist",
        "format": "json", "maxrecords": 50, "sort": "datedesc", "timespan": "1h"})
    if not r.text.lstrip().startswith("{"): raise RuntimeError("GDELT: лимит запросов — " + r.text[:60])
    d = r.json(); out = []
    for a in d.get("articles") or []:
        ts = None
        try: ts = int(dt.datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc).timestamp())
        except Exception: pass
        out.append({"src": "gdelt", "title": a.get("title", ""), "ts": ts, "url": a.get("url", ""), "dom": a.get("domain")})
    return out

def src_reddit():
    d = S.get("https://www.reddit.com/r/CryptoCurrency/new.json", params={"limit": 25}, timeout=20).json()
    return [{"src": "reddit", "title": x["data"].get("title", ""), "ts": int(x["data"].get("created_utc", 0)) or None,
             "url": "https://reddit.com" + x["data"].get("permalink", "")} for x in d["data"]["children"]]

def src_cryptopanic():
    d = S.get("https://cryptopanic.com/api/developer/v2/posts/", params={"auth_token": CP_KEY, "public": "true"}, timeout=20).json()
    return [{"src": "cryptopanic", "title": x.get("title", ""), "ts": ptime(x.get("published_at")), "url": x.get("url", "")}
            for x in d.get("results") or []]

def src_llama():
    d = S.get("https://api.llama.fi/hacks", timeout=30).json()
    now = time.time(); out = []
    for x in d:
        if now - x.get("date", 0) > 3 * 86400: continue
        amt = x.get("amount") or 0
        out.append({"src": "defillama", "title": f"Hack: {x.get('name')} — ${amt / 1e6:.1f}M ({x.get('technique') or x.get('classification')})",
                    "ts": x.get("date"), "url": x.get("source") or "", "hint": "взлом", "amount": amt, "proj": x.get("name")})
    return out

def src_stbl():
    d = S.get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=30).json()[-8:]
    L["stbl"] = [[int(x["date"]), round(x["totalCirculatingUSD"].get("peggedUSD", 0) / 1e9, 2)] for x in d]
    return []

def src_pm():
    """Цены Polymarket на ближайшее решение ФРС (прогноз толпы) — к календарю."""
    d = S.get("https://gamma-api.polymarket.com/events", params={"closed": "false", "limit": 100, "order": "volume",
                                                                   "ascending": "false"}, timeout=20).json()
    out = []
    for e in d:
        tt = (e.get("title") or "")
        if not re.search(r"\bfed\b|fomc|interest rate", tt, re.I): continue
        ms = []
        for m in e.get("markets") or []:
            try:
                pr = json.loads(m.get("outcomePrices") or "[]")
                ms.append([m.get("groupItemTitle") or m.get("question", "")[:60], round(float(pr[0]), 3)])
            except Exception: pass
        out.append({"title": tt, "end": e.get("endDate"), "рынки": sorted(ms, key=lambda x: -x[1])[:4]})
    L["pm"] = out[:5]
    return []

# ───────────────────────── оценка ─────────────────────────
CATS = [
    ("взлом", r"\bhack|exploit|drain|stolen|breach|attacker|взлом"),
    ("тег_мониторинга", r"monitoring tag"),
    ("делистинг", r"delist|will remove|cease trading|делист"),
    ("разлок", r"\bunlock|vesting|token release|cliff"),
    ("листинг", r"will list|to list|listing|launch(es)? (spot )?trading|perpetual contract|adds? support"),
    ("etf", r"\betf\b|etp\b|inflow|outflow|13f|treasury compan|strategic reserve"),
    ("регулирование", r"\bsec\b|cftc|lawsuit|\bsues?\b|charge[sd]|\bban\b|regulat|court|senate|congress|bill\b|sanction|approv"),
    ("макро", r"\bfed\b|fomc|\bcpi\b|inflation|payroll|jobs report|rate (cut|hike)|powell|warsh|treasury|tariff|recession|yields?"),
    ("сбой", r"outage|suspend|halt|paused|maintenance|degraded|incident"),
    ("ончейн", r"whale|transferred|minted|burned|\busdt\b|\busdc\b|tether|circle"),
    ("проект", r"partnership|upgrade|mainnet|airdrop|roadmap|launch|buyback|burn"),
]
UP = r"approv|inflow|will list|to list|listing|partnership|surge|soar|rally|rebound|record high|all-time high|adopt|buys?\b|purchas|reserve|rate cut|cuts rates|not an? (immediate )?threat|no threat|recover|bullish|upgrade"
DN = r"hack|exploit|drain|stolen|delist|lawsuit|\bsues?\b|charged|\bban\b|outflow|crash|plunge|tumbl|slump|liquidat|suspend|halt|reject|sell-?off|warn|threat|fraud|bankrupt|rate hike|hikes rates|bearish|investigat|arrest|outage"
NAMES = {"bitcoin": "BTC", "ethereum": "ETH", "ether": "ETH", "solana": "SOL", "ripple": "XRP", "xrp": "XRP", "dogecoin": "DOGE",
         "cardano": "ADA", "binance coin": "BNB", "bnb": "BNB", "tron": "TRX", "toncoin": "TON", "avalanche": "AVAX", "chainlink": "LINK",
         "polkadot": "DOT", "litecoin": "LTC", "shiba": "SHIB", "pepe": "PEPE", "sui": "SUI", "aptos": "APT", "arbitrum": "ARB",
         "hyperliquid": "HYPE", "near protocol": "NEAR", "uniswap": "UNI", "aave": "AAVE"}
STOP = {"THE", "AND", "FOR", "USD", "USDT", "USDC", "CEO", "SEC", "ETF", "NEW", "ALL", "NOT", "NOW", "ONE", "TWO", "TOP", "BIG", "WILL",
        "CPI", "FED", "GDP", "API", "NFT", "DAO", "AI", "DEX", "CEX", "OUT", "OFF", "HAS", "ARE", "WAS", "WHO", "LIVE", "NEWS", "JUST",
        "UPDATE", "BREAKING", "FOMC", "PPI", "PCE", "UTC", "EST", "SPOT", "BUY", "SELL", "LONG", "SHORT", "HOT", "MAX", "PRO", "GAS", "IPO"}
SYMS = set()

def gate_syms():
    if SYMS and time.time() - L.get("syms_t", 0) < 6 * 3600: return SYMS
    tk = S.get(f"{GATE}/tickers", timeout=20).json()
    SYMS.clear(); SYMS.update(t["contract"][:-5] for t in tk if t["contract"].endswith("_USDT"))
    L["syms_t"] = time.time(); return SYMS

def coins_of(text):
    out = set()
    low = text.lower()
    for k, v in NAMES.items():
        if re.search(rf"\b{re.escape(k)}\b", low): out.add(v)
    for m in re.findall(r"\$([A-Za-z0-9]{2,10})\b", text): out.add(m.upper())
    for m in re.findall(r"\b([A-Z0-9]{3,10})\b", text):
        if m not in STOP and m in SYMS: out.add(m)
    m = re.search(r"\(([A-Z0-9]{2,10})\)", text)
    if m and m.group(1) in SYMS: out.add(m.group(1))
    return sorted(c for c in out if c in SYMS or c in NAMES.values())[:6]

def norm(t):
    return " ".join(sorted(set(re.findall(r"[a-z0-9]{3,}", t.lower()))))

def sim(a, b):
    a, b = set(a.split()), set(b.split())
    return len(a & b) / max(1, len(a | b))

def rate(x):
    text = f"{x['title']} {x.get('body', '')}"
    cat = x.get("hint")
    if cat == "листинг" and re.search(r"delist|monitoring tag", x["title"], re.I): cat = "делистинг"
    if not cat:
        for name, rx in CATS:
            if re.search(rx, text, re.I): cat = name; break
    cat = cat or "прочее"
    up, dn = len(re.findall(UP, text, re.I)), len(re.findall(DN, text, re.I))
    d = 0 if up == dn else (1 if up > dn else -1)
    if cat in ("делистинг", "взлом", "тег_мониторинга", "разлок"): d = -1
    if cat == "листинг" and x["src"] in ("binance", "okx"): d = 1            # первый ход вверх; потом на истории — угасание
    coins = coins_of(text)
    w = {"взлом": 2, "делистинг": 2, "тег_мониторинга": 2, "разлок": 1.5, "листинг": 2, "регулирование": 1.5, "etf": 1.5, "макро": 1.5, "сбой": 1.5, "ончейн": 1, "проект": 0.5}.get(cat, 0)
    amt = x.get("amount") or 0
    m = re.search(r"\$\s?([\d.,]+)\s?(b|bn|billion|m|mn|million)\b", text, re.I)
    if m:
        try:
            v = float(m.group(1).replace(",", "")); amt = max(amt, v * (1e9 if m.group(2).lower().startswith("b") else 1e6))
        except Exception: pass
    s = w + (1 if amt >= 1e8 else 0.5 if amt >= 1e7 else 0) + (0.5 if coins else 0) + (0.5 if d else 0)
    x.update(cat=cat, dir=d, coins=coins, strength=round(s, 1), conf=round(min(0.6, 0.3 + 0.1 * abs(up - dn)), 2), amount=amt or None)
    return x

def ai_rate(x):
    """ИИ дооценивает важную новость: категория, направление, уверенность, неожиданность. Цену ему не показываем."""
    day = time.strftime("%Y-%m-%d")
    if not (AI_ON and AI_KEY) or L["ai_day"].get(day, 0) >= AI_DAY: return
    L["ai_day"] = {day: L["ai_day"].get(day, 0) + 1}
    prompt = ("Crypto news headline. Return ONLY JSON: {\"category\": one of [macro, regulation, exchange_listing, exchange_delisting, "
              "hack, etf, onchain, outage, project, other], \"coins\": [tickers], \"direction\": -1|0|1 for price of those coins "
              "(or whole crypto market if none) over next 24h, \"confidence\": 0..1, \"surprise\": 0..1 (how unexpected), "
              "\"why\": short reason in Russian}.\nHeadline: " + x["title"][:400] + "\nSource: " + x["src"])
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=60, json={
            "model": AI_MODEL, "max_tokens": 300, "messages": [{"role": "user", "content": prompt}]},
            headers={"x-api-key": AI_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}).json()
        if isinstance(r, dict) and r.get("error"):
            import xmodel; xmodel.ai_error(L, "xnews", r["error"]); return
        t = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
        j = json.loads(re.search(r"\{.*\}", t, re.S).group(0))
        x["ai"] = {"dir": int(j.get("direction", 0)), "conf": float(j.get("confidence", 0)), "surp": float(j.get("surprise", 0)),
                   "cat": j.get("category"), "coins": [c.upper() for c in j.get("coins") or []][:6], "why": str(j.get("why", ""))[:200]}
    except Exception as e:
        x["ai_err"] = str(e)[:120]

# ───────────────────────── цена и проверка вперёд ─────────────────────────
def prices():
    tk = S.get(f"{GATE}/tickers", timeout=20).json()
    return {t["contract"][:-5]: float(t["last"]) for t in tk if t["contract"].endswith("_USDT") and float(t.get("last") or 0) > 0}

def check_forward(px):
    """+1/+4/+24 ч после новости: куда пошла цена монеты (или BTC для рынка). Записывает знак по прогнозу."""
    now = time.time()
    for x in L["news"]:
        if not x.get("p0"): continue
        for k, h in (("r1", 1), ("r4", 4), ("r24", 24)):
            if k in x or now - x["seen"] < h * 3600: continue
            if now - x["seen"] > h * 3600 + 1800: x[k] = None; continue
            p = px.get(x["p_coin"])
            x[k] = round(p / x["p0"] - 1, 4) if p else None

def verify_stats():
    out = {}
    for x in L["news"]:
        r = x.get("r4")
        if r is None or not x.get("dir"): continue
        for key in (x["cat"], "все"):
            s = out.setdefault(key, {"n": 0, "угадано": 0, "средний_ход_по_прогнозу_%": 0.0})
            s["n"] += 1; s["угадано"] += (r * x["dir"] > 0)
            s["средний_ход_по_прогнозу_%"] += r * x["dir"] * 100
    for s in out.values():
        s["средний_ход_по_прогнозу_%"] = round(s["средний_ход_по_прогнозу_%"] / s["n"], 2)
        s["доля"] = round(s["угадано"] / s["n"], 2)
    return out

# ───────────────────────── календарь ─────────────────────────
FOMC = ["2026-12-09", "2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15", "2027-11-17"]
CPI = ["2026-12-10", "2027-01-13", "2027-02-11", "2027-03-10"]
HIST = {  # BTC 2023–2026 (журнал, блок N): размах первого часа относительно обычного, направление
    "ФРС": "размах первого часа ×2,3 к обычному (t=3,8); направление до и после — не предсказуемо (вверх 15 из 31)",
    "CPI": "размах первого часа ×2,6 (t=3,9); за 3 дня до — в среднем рост +1,6%, но незначимо (t=1,65)",
    "NFP": "размах первого часа ×2,0 (t=2,9); направление не предсказуемо",
}
FRED_IDS = {10: "CPI", 50: "NFP", 46: "PPI", 54: "PCE"}

def ny_ts(day, hm):
    y, mo, d = map(int, day.split("-")); h, mi = hm
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=NY).timestamp())

def refresh_cal():
    now = time.time(); ev = []
    fomc = [s.strip() for s in env("XB_FOMC").split(",") if s.strip()] or []
    for d in sorted(set(FOMC + fomc)): ev.append({"t": ny_ts(d, (14, 0)), "name": "ФРС", "what": "решение по ставке"})
    got = set()
    if FRED_KEY:
        a = time.strftime("%Y-%m-%d", time.gmtime(now - 86400)); b = time.strftime("%Y-%m-%d", time.gmtime(now + 31 * 86400))
        for rid, nm in FRED_IDS.items():
            try:
                d = S.get("https://api.stlouisfed.org/fred/release/dates", timeout=20, params={
                    "release_id": rid, "api_key": FRED_KEY, "file_type": "json", "realtime_start": a, "realtime_end": b,
                    "include_release_dates_with_no_data": "true", "limit": 40}).json()
                for x in d.get("release_dates", []):
                    ev.append({"t": ny_ts(x["date"], (8, 30)), "name": nm, "what": "данные США"}); got.add(nm)
            except Exception as e:
                mark("fred", False, err=e)
        if got: mark("fred", True, len(got))
    if "CPI" not in got:
        for d in CPI: ev.append({"t": ny_ts(d, (8, 30)), "name": "CPI", "what": "инфляция США"})
    for x in L.get("okx", []):                                      # открытые бумажные шорты листинга — тоже события
        ev.append({"t": x["t"] + 86400, "name": "OKX-листинг", "what": f"закрытие бумажного шорта {x['coin']}"})
    L["cal"] = sorted([e for e in ev if now - 3600 < e["t"] < now + 30 * 86400], key=lambda e: e["t"])

def cal_alerts(now):
    for e in L["cal"]:
        if e["name"] not in HIST: continue
        for lead, tag in ((86400, "завтра"), (3600, "через час")):
            key = f"{e['name']}:{e['t']}:{lead}"
            if 0 <= e["t"] - now <= lead and e["t"] - now > lead - 1800 and key not in L["sent"]:
                L["sent"][key] = int(now)
                pm = ""
                if e["name"] == "ФРС" and L.get("pm"):
                    m = L["pm"][0]; pm = "\nPolymarket: " + "; ".join(f"{a} — {b * 100:.0f}%" for a, b in m["рынки"][:3])
                say(f"📅 СОБЫТИЕ · {e['name']} {tag} ({lt(e['t'])} Франкфурт) — {e['what']}.\n"
                    f"История BTC: {HIST[e['name']]}.{pm}\n"
                    f"Система: ничего не меняет (новости не влияют на живую торговлю); после события запишу ход за 1 ч.")

# ───────────────────────── бумага: листинг OKX → шорт Gate 24 ч ─────────────────────────
def okx_paper(x, px):
    if x["src"] != "okx" or x.get("hint") != "листинг": return
    m = re.search(r"OKX (?:to|will) list ([A-Z0-9]+)", x["title"])
    if not m: return
    c = m.group(1)
    if c not in px or any(o["coin"] == c for o in L["okx"] + L["okx_done"][-50:]): return
    if time.time() - (x.get("ts") or time.time()) > 3600: return          # старый анонс — не берём
    o = {"coin": c, "t": int(time.time()), "px": px[c], "title": x["title"][:120], "ann_t": x.get("ts")}
    L["okx"].append(o)
    say(f"🧪 ЛИСТИНГ-OKX-ШОРТ · бумага · ⚠️ мало данных: {c} {px[c]:g} — анонс «{x['title'][:90]}». "
        f"Шорт перпа Gate на 24 ч (${OKX_SHORT_USD:g}). История: 18 сделок, +5,05% сверх рынка, обе половины в плюсе.")

def okx_track(px):
    keep = []
    for o in L["okx"]:
        if time.time() - o["t"] < 86400: keep.append(o); continue
        p = px.get(o["coin"])
        o["pnl"] = round(-(p / o["px"] - 1) - COST - 0.0005, 4) if p else None
        o["usd"] = round(o["pnl"] * OKX_SHORT_USD, 2) if o["pnl"] is not None else None
        L["okx_done"].append(o)
        if o["pnl"] is not None:
            say(f"🧪 ЛИСТИНГ-OKX-ШОРТ · бумага: {o['coin']} закрыт через 24 ч: {o['pnl'] * 100:+.2f}% (${o['usd']:+.2f})")
    L["okx"] = keep; L["okx_done"] = L["okx_done"][-200:]

# ───────────────────────── приём новостей ─────────────────────────
def ingest(items, px):
    now = time.time(); fresh = []; lags = []
    seen = set(L["seen"])
    recent = [(n["norm"], n) for n in L["news"] if now - n["seen"] < 12 * 3600]
    for x in items:
        if not x.get("title"): continue
        h = hashlib.md5((x["src"] + x["title"]).encode()).hexdigest()[:12]
        if h in seen: continue
        seen.add(h); L["seen"].append(h)
        if x.get("ts") and now - x["ts"] > 6 * 3600: continue                    # старое при первом запуске
        if x.get("ts"): lags.append(now - x["ts"])
        nm = norm(x["title"])
        dup = next((n for k, n in recent if sim(k, nm) >= 0.6), None)
        if dup is not None:                                                      # дубль — считаем скорость распространения
            if x["src"] not in dup["srcs"]:
                dup["srcs"].append(x["src"])
                if len(dup["srcs"]) == 3: dup["spread_min"] = round((now - dup["seen"]) / 60, 1)
            continue
        x = rate(dict(x, seen=int(now), norm=nm, srcs=[x["src"]]))
        x.pop("body", None)
        pc = x["coins"][0] if x["coins"] else "BTC"
        if pc in px: x["p_coin"], x["p0"] = pc, px[pc]
        L["news"].append(x); recent.append((nm, x)); fresh.append(x)
    L["seen"] = L["seen"][-6000:]; L["news"] = L["news"][-800:]
    return fresh, (sorted(lags)[len(lags) // 2] if lags else None)

def alert(x):
    day = lt(time.time(), "%Y-%m-%d")
    if L["sent"].get("day") != day: L["sent"]["day"] = day; L["sent"]["n"] = 0
    if L["sent"]["n"] >= TG_MAX: return
    L["sent"]["n"] += 1
    a = x.get("ai") or {}
    d = a.get("dir", x["dir"]); conf = a.get("conf", x["conf"])
    arrow = {1: "вверх ↑", -1: "вниз ↓", 0: "нейтрально →"}.get(d, "→")
    coins = ", ".join(a.get("coins") or x["coins"]) or "рынок"
    say(f"📰 НОВОСТЬ · {x['cat']} · {coins} · ожидаемо {arrow} · уверенность {conf:.0%} (🧪 не проверено)\n"
        f"{x['title'][:220]}\nИсточник: {x['src']}" + (f" · {a['why']}" if a.get("why") else "") +
        "\nСистема: ничего не меняет. На истории ход после незапланированной новости проходит за 1–5 мин — догонять не стоит; "
        "запишу, куда пошла цена через 1/4/24 ч.")

def mood(hours=24):
    """Настроение по новостям за N часов: сумма направлений × силу (ИИ, если оценил). Для режима рынка — справочно."""
    now = time.time(); s = n = 0
    for x in L["news"]:
        if now - x["seen"] > hours * 3600: continue
        a = x.get("ai") or {}
        d = a.get("dir", x["dir"])
        if d: s += d * x["strength"]; n += 1
    return {"оценка": round(s, 1), "новостей": n, "вывод": "позитив" if s >= 5 else "негатив" if s <= -5 else "нейтрально"}

def coin_news(coin, hours=6):
    """Сильные новости по монете за N часов — для будущих фильтров живых модулей (пока только справочно)."""
    now = time.time()
    return [{"t": x["seen"], "cat": x["cat"], "dir": (x.get("ai") or {}).get("dir", x["dir"]), "s": x["strength"], "title": x["title"][:120]}
            for x in L["news"] if coin in x["coins"] and now - x["seen"] < hours * 3600]

def daily(now):
    key = lt(now, "%Y-%m-%d")
    if dt.datetime.fromtimestamp(now, FR).hour != DAILY_H or L["sent"].get("daily") == key: return
    L["sent"]["daily"] = key
    m = mood(24); v = verify_stats().get("все")
    cal = "; ".join(f"{lt(e['t'], '%d.%m %H:%M')} {e['name']}" for e in L["cal"][:6]) or "нет"
    st = L.get("stbl") or []
    stb = f"; стейблкоины {st[-1][1]} млрд $ ({(st[-1][1] / st[-2][1] - 1) * 100:+.2f}% за сутки)" if len(st) >= 2 else ""
    done = [o for o in L["okx_done"] if o.get("pnl") is not None]
    okx = f"\nЛистинг-OKX-шорт (бумага): {len(done)} сделок, {sum(o['pnl'] for o in done) * 100:+.1f}% суммарно" if done else ""
    say(f"🗞 СВОДКА НОВОСТЕЙ · {key}\nНастроение за сутки: {m['вывод']} ({m['оценка']:+}, {m['новостей']} новостей с направлением){stb}\n"
        f"Ближайшие события: {cal}\n"
        + (f"Проверка ценой (4 ч): {v['угадано']} из {v['n']} угадано, ход по прогнозу {v['средний_ход_по_прогнозу_%']:+.2f}%" if v else "Проверка ценой: копится")
        + okx)

# ───────────────────────── цикл ─────────────────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'news_v1'", fetch=True)
    if r: L.update(json.loads(r[0][0]))
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('news_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js",
                     (json.dumps(L, ensure_ascii=False),))
        except Exception:
            log.exception("xnews save")

def jobs():
    j = [(f"rss:{k}", "rss", (lambda k=k, u=u: src_rss(k, u))) for k, u in RSS.items()]
    j += [("binance", "binance", src_binance), ("okx", "okx", src_okx), ("tg", "tg", src_tg), ("gdelt", "gdelt", src_gdelt),
          ("reddit", "reddit", src_reddit), ("defillama", "llama", src_llama), ("stablecoins", "stbl", src_stbl), ("polymarket", "pm", src_pm)]
    if CP_KEY: j.append(("cryptopanic", "cryptopanic", src_cryptopanic))
    return [x for x in j if x[0] not in OFF and x[0].split(":")[0] not in OFF]

def step(now, nxt):
    px = None
    try:
        gate_syms(); px = prices()
    except Exception as e:
        mark("gate", False, err=e); return
    for name, kind, fn in jobs():
        if now < max(nxt.get(name, 0), NXT.get(name, 0)): continue
        nxt[name] = now + EVERY[kind]
        try:
            items = fn()
            with LOCK:
                fresh, lag = ingest(items, px)
                mark(name, True, len(fresh), lag=round(lag) if lag is not None else None)
                for x in fresh:
                    okx_paper(x, px)
                    if x["strength"] >= ALERT_MIN - 1: ai_rate(x)
                    s = x["strength"] + (1 if (x.get("ai") or {}).get("conf", 0) >= 0.7 else 0)
                    if s >= ALERT_MIN and x["src"] != "reddit": alert(x)
        except Exception as e:
            mark(name, False, err=e)
        time.sleep(0.5)
    with LOCK:
        if now >= nxt.get("cal", 0):
            nxt["cal"] = now + EVERY["cal"]
            try: refresh_cal()
            except Exception as e: mark("calendar", False, err=e)
        check_forward(px); okx_track(px); cal_alerts(now); daily(now)

def loop():
    time.sleep(150)
    try: load()
    except Exception: log.exception("xnews load")
    nxt = {}; last_save = 0
    while True:
        try:
            now = time.time()
            step(now, nxt)
            if now - last_save > 300:
                with LOCK: save()
                last_save = now
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xnews")
        time.sleep(60)

# ───────────────────────── страницы ─────────────────────────
def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def brief():
    m = mood(24); v = verify_stats()
    srcs = L.get("src", {})
    bad = [k for k, s in srcs.items() if s.get("status") != "ok"]
    imp = [x for x in L["news"] if time.time() - x["seen"] < 86400 and x["strength"] >= ALERT_MIN][-5:]
    done = [o for o in L["okx_done"] if o.get("pnl") is not None]
    return (f"{VERSION}. Источников работает {len(srcs) - len(bad)} из {len(srcs)}" + (f" (ошибки: {', '.join(bad)})" if bad else "") + ".\n"
            f"Новостей в памяти {len(L['news'])}; настроение за сутки: {m['вывод']} ({m['оценка']:+}).\n"
            f"Важные за сутки: " + (" | ".join(f"{lt(x['seen'])} {x['cat']} {','.join(x['coins']) or 'рынок'}: {x['title'][:70]}" for x in imp) or "нет") + "\n"
            f"Календарь: " + ("; ".join(f"{lt(e['t'])} {e['name']}" for e in L["cal"][:6]) or "пусто") + "\n"
            f"Проверка ценой (4 ч, по категориям): " + (json.dumps(v, ensure_ascii=False) if v else "копится") + "\n"
            f"Листинг-OKX-шорт (бумага): открыто {len(L['okx'])}, закрыто {len(done)}" + (f", {sum(o['pnl'] for o in done) * 100:+.1f}% суммарно" if done else ""))

@mm.app.route("/news")
def news_page():
    if not ok(): return "forbidden", 403
    n = int(request.args.get("n", 100))
    return jsonify({"версия": VERSION, "настроение_24ч": mood(24), "проверка_ценой": verify_stats(),
                    "новости": [{k: v for k, v in x.items() if k != "norm"} for x in L["news"][-n:]],
                    "листинг_okx_шорт": {"открыто": L["okx"], "закрыто": L["okx_done"][-50:]},
                    "стейблкоины_млрд": L.get("stbl"), "polymarket_фрс": L.get("pm"), "ошибка": L.get("err")})

@mm.app.route("/news/brief")
def news_brief():
    if not ok(): return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

@mm.app.route("/news/sources")
def news_sources():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "источники": L.get("src", {}), "выключены": sorted(OFF), "каналы_tg": TG_CH,
                    "ии": {"вкл": bool(AI_ON and AI_KEY), "модель": AI_MODEL, "за_сутки": L.get("ai_day"), "ошибка": L.get("ai_err"),
                           "режим": "ИИ" if (AI_ON and AI_KEY) else "правила (XNW_AI=0)"},
                    "cryptopanic": bool(CP_KEY), "fred": bool(FRED_KEY)})

@mm.app.route("/news/calendar")
def news_calendar():
    if not ok(): return "forbidden", 403
    return jsonify({"события": [dict(e, время=lt(e["t"]), история=HIST.get(e["name"])) for e in L["cal"]], "polymarket_фрс": L.get("pm")})

if ON:
    threading.Thread(target=loop, daemon=True).start()
