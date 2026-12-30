"""ЗАПИСЬ ВПЕРЁД ДЛЯ МОЗГА (19.12.2026, задача владельца «максимально широкий список признаков»). Ничего не торгует.

Правила (записаны до работы):
  Раз в час — в первом круге эксперта, начавшемся в минуты :40–:59 (Мск = UTC+3), снимок по монетам эксперта (до 101, оборот ≥ $3 млн).
  Файл research-results/brain/feed/ГГГГ-ММ-ДД/ЧЧ.json.gz (дата и час Мск момента снимка). Снимок сделан в момент _t и служит
  точке «начало следующего часа» H = (⌊_t/3600⌋+1)·3600: в точке H он уже известен, будущего в нём нет.
  Все источники бесплатные и без ключей; работает на GitHub (не на сервере Render); ~2–4 мин в час.
    Стакан Gate (фьючерс, 50 уровней): спред, глубина ±1% и ±2% в $, перекос глубины (покупка − продажа)/(сумма),
      доля самой крупной заявки в ±2% (стена), глубина ±1% к суточному обороту.
    Сделки Gate (последние до 1000 за час): перекос рыночных покупок и продаж в $, крупные сделки ≥ $25 тыс. в пересчёте на час.
    Деривативы: премия марк/индекс, прогноз фандинга, базис перп−спот Gate, доля спота в обороте; Hyperliquid — фандинг, ОИ,
      цена HL против Gate, оборот HL к Gate.
    DEX (GeckoTerminal, крупнейший пул «МОНЕТА / …» с ликвидностью ≥ $200 тыс.): покупки/продажи за час, оборот часа к суткам,
      ликвидность пула.
    Новости и упоминания за прошлый час: RSS 10 крипто-изданий + публичные Telegram-каналы (анонсы Binance, Whale Alert,
      Watcher Guru, Cointelegraph, CoinDesk): число упоминаний монеты ($ТИКЕР, #ТИКЕР, (ТИКЕР), тикер ≥ 3 букв не из общих слов,
      полное название), типы событий (листинг, делистинг, взлом, разблокировка, партнёрство, ETF, раздача), тон заголовков
      (+ и − слова), переводы китов на биржи и с бирж (Whale Alert). Заголовки — до 5 на монету — для «случай — контроль».
    Тренды CoinGecko (поиск): монета в списке — 1/0.
    Сектор: категории CoinGecko (20 секторов, обновление раз в неделю, до 4 запросов в час) → meta.json; ход сектора считается
      по свечам (есть и в истории — job_brainlab).
    Рынок: страх/жадность, доля BTC, капитализация рынка за сутки, стейблкоины за 7 дней (DefiLlama).
    Уже собранное сервером (2 лёгких запроса к боту в час): лента xnews за прошлый час — число новостей по монете и
    сумма «направление × сила»; xflow — переводы на биржи и с бирж за 4 ч (62 токена Ethereum), тыс. $.
"""
import gzip, json, math, os, re, time, html, calendar
from datetime import datetime
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
import requests
import mapkit as K

RAW = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/brain/"
GT = "https://api.geckoterminal.com/api/v2"
CG = "https://api.coingecko.com/api/v3"
RSS = ["https://www.coindesk.com/arc/outboundfeeds/rss/", "https://cointelegraph.com/rss", "https://decrypt.co/feed",
       "https://www.theblock.co/rss.xml", "https://cryptoslate.com/feed/", "https://cryptonews.com/news/feed/",
       "https://bitcoinmagazine.com/.rss/full/", "https://u.today/rss", "https://www.newsbtc.com/feed/", "https://bitcoinist.com/feed/"]
TG = ["binance_announcements", "whale_alert_io", "WatcherGuru", "cointelegraph", "coindesk"]
SECTORS = {"layer-1": "L1", "layer-2": "L2", "meme-token": "мемы", "artificial-intelligence": "ИИ", "decentralized-finance-defi": "DeFi",
           "gaming": "игры", "real-world-assets-rwa": "RWA", "depin": "DePIN", "solana-ecosystem": "экосистема Solana",
           "decentralized-exchange": "DEX", "liquid-staking-tokens": "стейкинг", "oracle": "оракулы", "privacy-coins": "приватность",
           "infrastructure": "инфраструктура", "zero-knowledge-zk": "ZK", "base-ecosystem": "экосистема Base",
           "bitcoin-ecosystem": "экосистема BTC", "exchange-based-tokens": "токены бирж", "storage": "хранилище", "metaverse": "метавселенная"}
EVENTS = {"листинг": r"\blist(s|ed|ing)\b|launchpool|launchpad|hodler airdrop|will add|adds? support|perpetual contract",
          "делистинг": r"delist|monitoring tag|will remove|removal of", "взлом": r"hack|exploit|drain|stolen|breach|attacker",
          "разблокировка": r"unlock|vesting|cliff", "партнёрство": r"partner|integrat|collaborat", "ETF": r"\betf\b", "раздача": r"airdrop"}
POS = r"surge|soar|rall|jump|bull|gain|record high|approv|launch|partner|upgrade|breakout|adopt"
NEG = r"plunge|crash|dump|bear|drop|fall|hack|exploit|lawsuit|charges|delist|outflow|liquidat|scam|probe"
EXCH = r"binance|coinbase|okx|okex|bybit|kraken|bitfinex|gate|kucoin|htx|huobi|bitget|mexc|upbit|bitstamp"
NETS = {"eth", "bsc", "solana", "base", "arbitrum", "polygon_pos", "avax", "optimism", "sui-network", "ton", "tron", "aptos", "sonic",
        "hyperevm", "berachain", "linea", "blast", "mantle", "zksync", "scroll", "cro", "ftm", "near", "osmosis", "injective", "sei-evm"}
COMMON = {"THE", "FOR", "AND", "ONE", "ALL", "NEW", "NOW", "BIG", "TOP", "WIN", "GAS", "USD", "CEO", "ETF", "SEC", "API", "DAO", "NFT",
          "MOVE", "JUST", "PEOPLE", "TRUMP", "BANK", "SAFE", "REAL", "MAGIC", "BLUR", "PUMP", "SUN", "HIGH", "LOW", "BEST", "GOAT", "SOLV",
          "NOT", "CAT", "DOG", "MEME", "ACE", "ACT", "AUCTION", "BAND", "CHESS", "CYBER", "ICE", "JOE", "KEY", "LIT", "MASK", "MINA", "OM",
          "PEOPLE", "PORTAL", "POWER", "RARE", "RED", "SAGA", "SIGN", "STORJ", "SWARM", "TRU", "TURBO", "VANA", "WAVES", "WOO", "ZRO"}
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (skin_monitor research)", "accept": "application/json"})

def f(x):
    try: return float(x)
    except Exception: return float("nan")

def get(url, params=None, timeout=20):
    try:
        r = S.get(url, params=params, timeout=timeout)
        return r if r.status_code == 200 else None
    except Exception:
        return None

def gj(url, params=None):
    r = get(url, params)
    try: return r.json() if r is not None else None
    except Exception: return None

def fin(v): return isinstance(v, (int, float)) and math.isfinite(v)

# ───────────── справочник: сектор, название и пул DEX монеты (кэш meta.json, обновляется понемногу) ─────────────
def load_meta(now):
    d = gj(RAW + f"meta.json?{int(now)}") or {}
    for k in ("сектор", "имя", "пул", "категории_t", "пул_t"): d.setdefault(k, {})
    if not d.get("пулы_v2"):                                                   # 20.12: старый разбор сети был неверным — ищем заново
        d["пул"], d["пул_t"], d["пулы_v2"] = {}, {}, 1
    return d

def meta_step(meta, coins, now, budget_cg=4, budget_gt=20, tmax=110):
    t0, n = time.time(), 0
    for cat in SECTORS:
        if n >= budget_cg or time.time() - t0 > tmax / 2: break
        if now - float(meta["категории_t"].get(cat, 0)) < 7 * 86400: continue
        d = gj(f"{CG}/coins/markets", {"vs_currency": "usd", "category": cat, "per_page": 250, "page": 1}); n += 1
        if isinstance(d, list):
            for x in d:
                sym = str(x.get("symbol", "")).upper()
                if not sym: continue
                meta["сектор"].setdefault(sym, [])
                if SECTORS[cat] not in meta["сектор"][sym]: meta["сектор"][sym].append(SECTORS[cat])
                meta["имя"].setdefault(sym, str(x.get("name", ""))[:40])
            meta["категории_t"][cat] = now
        time.sleep(13)
    m = 0
    for c in coins:
        if m >= budget_gt or time.time() - t0 > tmax: break
        sym = c[:-5].upper()
        if now - float(meta["пул_t"].get(sym, 0)) < 7 * 86400: continue
        d = gj(f"{GT}/search/pools", {"query": sym, "page": 1}); m += 1
        if d is None: time.sleep(5); continue
        meta["пул_t"][sym] = now; best = None
        for p in d.get("data") or []:
            a = p.get("attributes") or {}; name = str(a.get("name", "")).upper()
            if not name.startswith(sym + " /"): continue
            liq = f(a.get("reserve_in_usd")); pid = str(p.get("id", "")); adr = str(a.get("address", ""))
            net = pid[:-len(adr) - 1] if adr and pid.endswith("_" + adr) else None
            if net not in NETS or not fin(liq) or liq > 3e8: continue            # только обычные сети; мосты и «пулы» на $1 млрд — мимо
            if best is None or liq > best[2]: best = (net, adr, liq)
        if best and best[2] >= 2e5: meta["пул"][sym] = {"сеть": best[0], "адрес": best[1], "ликв": round(best[2])}
        else: meta["пул"].pop(sym, None)
        time.sleep(2.2)
    return meta

# ───────────── новости и упоминания ─────────────
def _ts_rss(s):
    try: return int(parsedate_to_datetime(s.strip()).timestamp())
    except Exception: return None

def _ts_iso(s):
    try: return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
    except Exception: return None

def news(now):
    items, src = [], {}
    for u in RSS:
        r = get(u, timeout=15); k = u.split("/")[2]; src[k] = -1
        if r is None: continue
        src[k] = 0
        try:
            root = ET.fromstring(r.content)
            src["всего:" + k] = len(list(root.iter("item")))
            for it in root.iter("item"):
                t = _ts_rss(it.findtext("pubDate") or "")
                if not t or not (now - 3600 <= t <= now + 300): continue
                desc = html.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or ""))[:500]
                items.append({"t": t, "src": k, "title": html.unescape((it.findtext("title") or "").strip())[:220], "text": desc}); src[k] += 1
        except Exception:
            continue
    for ch in TG:
        r = get(f"https://t.me/s/{ch}", timeout=15); src["tg:" + ch] = -1
        if r is None: continue
        src["tg:" + ch] = 0; src["всего:tg:" + ch] = len(r.text.split('class="tgme_widget_message_wrap')) - 1
        src["размер:tg:" + ch] = len(r.text)
        for blk in r.text.split('class="tgme_widget_message_wrap')[1:]:
            mt = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
            tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
            if not mt or not tm: continue
            t = _ts_iso(tm.group(1))
            if not t or not (now - 3600 <= t <= now + 300): continue
            txt = html.unescape(re.sub(r"<[^>]+>", " ", mt.group(1)))
            txt = re.sub(r"\s+", " ", txt).strip()
            items.append({"t": t, "src": "tg:" + ch, "title": txt[:220], "text": txt[:700]}); src["tg:" + ch] += 1
    seen, uniq = set(), []
    for x in items:                                                    # один и тот же заголовок из разных лент — один раз
        k = re.sub(r"\W+", " ", x["title"].lower()).strip()[:80]
        if k and k not in seen: seen.add(k); uniq.append(x)
    return uniq, src

def coin_rx(sym, name):
    sym = sym.upper(); pats = [rf"\${re.escape(sym)}\b", rf"#{re.escape(sym)}\b", rf"\({re.escape(sym)}\)"]
    if len(sym) >= 3 and sym not in COMMON: pats.append(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])")
    rx_sym = re.compile("|".join(pats))                                         # тикер — с учётом регистра
    nm = (name or "").strip()
    rx_nm = re.compile(rf"\b{re.escape(nm)}\b", re.I) if len(nm) >= 4 and nm.upper() not in COMMON and nm.upper() != sym else None
    return rx_sym, rx_nm

def mentions(items, sym, name):
    rs, rn = coin_rx(sym, name)
    hit = [x for x in items if rs.search(x["title"] + " " + x["text"]) or (rn and rn.search(x["title"] + " " + x["text"]))]
    low = [(x["title"] + " " + x["text"]).lower() for x in hit]
    m = {"упоминаний_1ч": len(hit), "тон_1ч": sum(len(re.findall(POS, x["title"].lower())) - len(re.findall(NEG, x["title"].lower())) for x in hit)}
    for k, p in EVENTS.items():
        v = sum(bool(re.search(p, s)) for s in low)
        if v: m[f"событие_{k}"] = v
    wa = [x["text"] for x in hit if x["src"] == "tg:whale_alert_io"]
    m["киты_на_биржи_1ч"] = sum(bool(re.search(rf"\bto\s+#?({EXCH})", s, re.I)) for s in wa)
    m["киты_с_бирж_1ч"] = sum(bool(re.search(rf"\bfrom\s+#?({EXCH})", s, re.I)) for s in wa)
    return m, [{"src": x["src"], "t": x["t"], "title": x["title"][:180]} for x in hit[:5]]

# ───────────── снимок часа ─────────────
def snapshot(coins, now, meta, bot=None, tmax=330):
    t0 = time.time(); out = {"_t": now, "_рынок": {}, "монеты": {}, "_новости": {}}
    ct = {x["name"]: x for x in (K.get(f"{K.GATE}/futures/usdt/contracts") or []) if isinstance(x, dict)}
    tk = {x["contract"]: x for x in (K.get(f"{K.GATE}/futures/usdt/tickers") or []) if isinstance(x, dict)}
    sp = {x["currency_pair"]: x for x in (K.get(f"{K.GATE}/spot/tickers") or []) if isinstance(x, dict)}
    hl = {}
    try:
        r = S.post("https://api.hyperliquid.xyz/info", json={"type": "metaAndAssetCtxs"}, timeout=20).json()
        for u, cx in zip(r[0]["universe"], r[1]):
            nm = u["name"]
            if nm.startswith("k") and nm[1:].isupper(): hl[nm[1:]] = (cx, 1000.0)
            else: hl[nm.upper()] = (cx, 1.0)
    except Exception:
        pass
    items, src = news(now)
    xn, xf = [], {}
    if bot:
        try: xn = [x for x in (bot("/news", n=200) or {}).get("новости") or [] if now - 3600 <= int(x.get("seen") or 0) <= now]
        except Exception: xn = []
        try: xf = (bot("/flow") or {}).get("за_4ч") or {}
        except Exception: xf = {}
        src["бот:xnews"] = len(xn); src["бот:xflow"] = len(xf)
    tr_set = set()
    try: tr_set = {str(x["item"]["symbol"]).upper() for x in (gj(f"{CG}/search/trending") or {}).get("coins") or []}
    except Exception: pass
    px_ = {}
    for c in coins:
        if time.time() - t0 > tmax * 0.7: K.log("запись вперёд: не успел все монеты"); break
        sym = c[:-5].upper(); m = {}
        try:
            x = tk.get(c) or {}; mult = f((ct.get(c) or {}).get("quanto_multiplier") or 1); last = f(x.get("last")); vq = f(x.get("volume_24h_quote"))
            m["оборот_сутки_млн"] = vq / 1e6
            # (30.12) цена в момент снимка: без неё записанные признаки нельзя сверить с ходом. Не округляю — у дешёвых монет 4 знака мало.
            if last > 0: px_[c] = {"цена": last, "марк": f(x.get("mark_price")), "индекс": f(x.get("index_price")), "цена_t": int(time.time())}
            if f(x.get("index_price")) > 0: m["премия_марк_индекс_бп"] = (f(x.get("mark_price")) / f(x.get("index_price")) - 1) * 1e4
            m["фандинг_прогноз_%"] = f(x.get("funding_rate_indicative") or x.get("funding_rate")) * 100
            s_ = sp.get(f"{sym}_USDT") or {}
            if f(s_.get("last")) > 0 and last > 0:
                m["базис_перп_спот_бп"] = (last / f(s_.get("last")) - 1) * 1e4
                m["доля_спота_в_обороте"] = f(s_.get("quote_volume")) / max(1.0, f(s_.get("quote_volume")) + vq)
            if sym in hl:
                h, k = hl[sym]; px = f(h.get("markPx")) / k
                m["HL_фандинг_%"] = f(h.get("funding")) * 100; m["HL_ОИ_млн"] = f(h.get("openInterest")) * f(h.get("markPx")) / 1e6
                if last > 0: m["HL_против_Gate_бп"] = (px / last - 1) * 1e4
                m["HL_оборот_к_Gate"] = f(h.get("dayNtlVlm")) / max(1.0, vq)
            ob = K.get(f"{K.GATE}/futures/usdt/order_book", {"contract": c, "limit": 50}) or {}
            bids = [(f(q["p"]), f(q["s"]) * mult * f(q["p"])) for q in ob.get("bids") or []]
            asks = [(f(q["p"]), f(q["s"]) * mult * f(q["p"])) for q in ob.get("asks") or []]
            if bids and asks:
                mid = (bids[0][0] + asks[0][0]) / 2; m["спред_бп"] = (asks[0][0] / bids[0][0] - 1) * 1e4
                for w in (1, 2):
                    b = sum(v for p, v in bids if p >= mid * (1 - w / 100)); a = sum(v for p, v in asks if p <= mid * (1 + w / 100))
                    m[f"глубина_{w}%_тыс"] = (a + b) / 1e3; m[f"перекос_{w}%"] = (b - a) / max(1.0, a + b)
                m["глубина_1%_к_обороту_‰"] = 1000 * m["глубина_1%_тыс"] * 1e3 / max(1.0, vq)
                b2 = [v for p, v in bids if p >= mid * 0.98]; a2 = [v for p, v in asks if p <= mid * 1.02]
                if b2: m["стена_покупки_доля"] = max(b2) / max(1.0, sum(b2))
                if a2: m["стена_продажи_доля"] = max(a2) / max(1.0, sum(a2))
            tr = [q for q in (K.get(f"{K.GATE}/futures/usdt/trades", {"contract": c, "limit": 1000}) or [])
                  if isinstance(q, dict) and now - 3600 <= f(q.get("create_time")) <= now]
            if tr:
                span = max(60.0, now - min(f(q["create_time"]) for q in tr)) if len(tr) >= 1000 else 3600.0
                usd = [f(q["size"]) * mult * f(q["price"]) for q in tr]
                buy = sum(u for u in usd if u > 0); sell = -sum(u for u in usd if u < 0)
                m["тейкер_перекос_1ч"] = (buy - sell) / max(1.0, buy + sell)
                m["крупных_сделок_1ч"] = sum(1 for u in usd if abs(u) >= 25000) * 3600 / span
                m["крупные_перекос_1ч"] = (sum(u for u in usd if u >= 25000) + sum(u for u in usd if u <= -25000)) / max(1.0, sum(abs(u) for u in usd if abs(u) >= 25000))
        except Exception as e:
            m["_ошибка"] = str(e)[:60]
        mm, heads = mentions(items, sym, (meta.get("имя") or {}).get(sym, "")); m.update(mm)
        if heads: out["_новости"][c] = heads
        m["в_трендах_CoinGecko"] = int(sym in tr_set)
        if bot:
            mx = [x for x in xn if sym in [str(q).upper() for q in x.get("coins") or []]]
            m["xnews_1ч"] = len(mx); m["xnews_напр_1ч"] = round(sum(((x.get("ai") or {}).get("dir", x.get("dir")) or 0) * f(x.get("strength") or 0) for x in mx), 2)
            if mx: out["_новости"].setdefault(c, []).extend({"src": "xnews", "t": x.get("seen"), "title": str(x.get("title", ""))[:180]} for x in mx[:3])
            fl = xf.get(sym)
            if fl: m["сеть_на_биржи_4ч_тыс"] = f(fl.get("на_биржи")) / 1e3; m["сеть_с_бирж_4ч_тыс"] = f(fl.get("с_бирж")) / 1e3
        sec = (meta.get("сектор") or {}).get(sym)
        if sec: m["сектор"] = sec
        out["монеты"][c] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items() if not (isinstance(v, float) and not math.isfinite(v))}
    for c, p in px_.items():
        if c in out["монеты"]: out["монеты"][c].update({k: v for k, v in p.items() if math.isfinite(v) and v > 0})
    # DEX: пачками по сети, до 30 пулов за запрос
    by = {}
    for c in out["монеты"]:
        p = (meta.get("пул") or {}).get(c[:-5].upper())
        if p: by.setdefault(p["сеть"], []).append((c, p["адрес"]))
    for net, lst in by.items():
        for k in range(0, len(lst), 30):
            if time.time() - t0 > tmax: break
            part = lst[k:k + 30]
            d = gj(f"{GT}/networks/{net}/pools/multi/{','.join(str(a) for c, a in part)}") or {}
            ad = {str((x.get("attributes") or {}).get("address", "")).lower(): x.get("attributes") or {} for x in d.get("data") or []}
            for c, a in part:
                A = ad.get(str(a).lower())
                if not A: continue
                tx = (A.get("transactions") or {}).get("h1") or {}; vol = A.get("volume_usd") or {}; M = out["монеты"][c]
                if f(tx.get("buys")) + f(tx.get("sells")) >= 5: M["DEX_покупки_продажи_1ч"] = round(f(tx.get("buys")) / max(1.0, f(tx.get("sells"))), 3)
                if f(vol.get("h24")) > 0: M["DEX_оборот_1ч_к_суткам"] = round(f(vol.get("h1")) * 24 / f(vol.get("h24")), 3)
                M["DEX_ликвидность_тыс"] = round(f(A.get("reserve_in_usd")) / 1e3, 1)
            time.sleep(2.2)
    R = out["_рынок"]
    try: R["страх_жадность"] = int((gj("https://api.alternative.me/fng/") or {})["data"][0]["value"])
    except Exception: pass
    g = (gj(f"{CG}/global") or {}).get("data") or {}
    if g:
        R["доля_BTC_%"] = round(f((g.get("market_cap_percentage") or {}).get("btc")), 2)
        R["рынок_за_сутки_%"] = round(f(g.get("market_cap_change_percentage_24h_usd")), 2)
    st_ = gj("https://stablecoins.llama.fi/stablecoincharts/all")
    if isinstance(st_, list) and len(st_) > 8:
        try: R["стейблкоины_7д_%"] = round((f(st_[-1]["totalCirculatingUSD"]["peggedUSD"]) / f(st_[-8]["totalCirculatingUSD"]["peggedUSD"]) - 1) * 100, 3)
        except Exception: pass
    R["новостей_за_час"] = len(items); R["источники"] = src; R["в_трендах"] = sorted(tr_set)[:20]
    R["с_ценой"] = sum("цена" in v for v in out["монеты"].values())
    R["монет"] = len(out["монеты"]); R["с_DEX"] = sum("DEX_ликвидность_тыс" in v for v in out["монеты"].values())
    R["со_стаканом"] = sum("спред_бп" in v for v in out["монеты"].values()); R["секунд"] = round(time.time() - t0)
    return out

def path_for(t):
    lt = time.gmtime(t + 3 * 3600)
    return f"feed/{time.strftime('%Y-%m-%d', lt)}/{time.strftime('%H', lt)}.json.gz"

def save(snap, out_dir):
    p = os.path.join(out_dir, path_for(snap["_t"])); os.makedirs(os.path.dirname(p), exist_ok=True)
    with gzip.open(p, "wt", encoding="utf-8") as fh: json.dump(snap, fh, ensure_ascii=False)
    return p

def load_feed(now, hours=54):
    """Снимки за прошлые часы → {H (UTC, начало часа, которому служит снимок): снимок}."""
    out = {}
    for h in range(hours, -1, -1):
        t = (now // 3600 - h) * 3600
        r = get(RAW + path_for(t), timeout=15)
        if r is None: continue
        try:
            d = json.loads(gzip.decompress(r.content).decode())
            out[(int(d["_t"]) // 3600 + 1) * 3600] = d
        except Exception:
            continue
    return out
