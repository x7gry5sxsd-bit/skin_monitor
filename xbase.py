# xbase.py — БАЗА СОБЫТИЙ для поиска новых идей (29.11). НИЧЕГО НЕ ТОРГУЕТ.
#   Записывает события из разных источников и цену монеты в момент события и через 5 мин, 1 ч, 4 ч, 24 ч, 7 дней
#   (плюс BTC в те же моменты — чтобы видеть движение сверх рынка). Раз в день /base/brief ранжирует типы событий:
#   средний ход цены, доля в одну сторону, t-статистика, итог после издержек. Тип с ≥ XB_MIN_N (30) случаями,
#   |t| ≥ 2,5 и плюсом после издержек → «кандидат в идею» (дальше — отдельная проверка и бумажный модуль).
#   Источники (каждый сам по себе: сбой одного не мешает другим):
#     kr     — события корейских модулей: старт торгов на Upbit/Bithumb, метки бирж, памп (xupbit), объявления (xdelist)
#     macro  — выход макроданных США по расписанию FRED (CPI, NFP, PPI, PCE, ВВП, розница, JOLTS, заявки) + заседания ФРС XB_FOMC
#     cb     — премия Coinbase: BTC-USD на Coinbase против BTC_USDT на Gate (с поправкой на USDT-USD), выход за ±XB_CB_THR
#     deribit— скачок индекса страха DVOL (BTC, ETH) и крайний фандинг перпа Deribit
#     sec    — новые документы SEC по крипто-ETF (S-1, S-1/A, 8-A12B, EFFECT) по монетам
#     dex    — новые токены Solana с ликвидностью ≥ XB_DEX_LIQ (DexScreener), концентрация держателей (Helius);
#              раз в сутки — не появилась ли монета на Gate (связь «DEX → листинг на бирже»)
#     odds   — коэффициенты букмекеров (The Odds API, ключ ODDS_API_KEY) на матчи; сравнение с ценой Polymarket из pm_shadow
#              (xpmpaper) и итогом матча. Лимит 500 запросов в месяц: запрос только перед стартами, не больше XB_ODDS_DAY в сутки.
#   v2: newmkt — новый рынок на OKX (спот и перп), Bitget, MEXC, Hyperliquid, Coinbase, Kraken, Gate (спот и перп);
#       ann — объявления о листингах OKX и Bitget (API) и Telegram-каналов XB_TG (по умолчанию binance_announcements);
#       stable — выпуск/сжигание стейблкоинов ≥ $1 млрд за сутки (DefiLlama); fng — индекс страха и жадности в крайних зонах;
#       trend — монета вошла в топ-15 трендов CoinGecko (COINGECKO_KEY); wiki — всплеск просмотров Википедии ≥ 2,5×;
#       tga — счёт Минфина США в ФРС изменился ≥ $75 млрд за день (ликвидность).
#   Страницы (?t=STATS_TOKEN): /base/brief — коротко (кандидаты, состояние источников), /base — JSON (последние события,
#   таблица по типам), /base/odds — Polymarket против букмекеров подробно. XB_ON=0 — выкл.
import os, re, sys, time, json, math, threading, logging, datetime as dt
from zoneinfo import ZoneInfo
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xbase v2.2 · 30.11"
ON = env("XB_ON", "1") == "1"
MIN_N = int(env("XB_MIN_N", "30"))
CB_THR = float(env("XB_CB_THR", "0.0015"))
DEX_LIQ = float(env("XB_DEX_LIQ", "50000"))
ODDS_SPORTS = [s.strip() for s in env("XB_ODDS_SPORTS", "basketball_nba,americanfootball_nfl,soccer_epl,soccer_uefa_champs_league").split(",") if s.strip()]
ODDS_DAY = int(env("XB_ODDS_DAY", "14"))
FOMC = [s.strip() for s in env("XB_FOMC", "2026-12-09").split(",") if s.strip()]
SEC_UA = env("XB_SEC_UA", "skin_monitor research contact@skin-monitor.example")
H = [("5m", 300), ("1h", 3600), ("4h", 14400), ("24h", 86400), ("7d", 604800)]
GATE = "https://api.gateio.ws/api/v4"
NY = ZoneInfo("America/New_York")
log = logging.getLogger("xbase")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
ST = {}                       # состояние (paper_xarb id='base_v1')
PEND = {}                     # id → событие без всех отметок (в памяти)
LOCK = threading.RLock()
TICK = 15

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

# ---------- база ----------
def init_db():
    xpaper.q("""CREATE TABLE IF NOT EXISTS base_ev(id TEXT PRIMARY KEY, t BIGINT, seen BIGINT, kind TEXT, sub TEXT, sym TEXT,
                src TEXT, info TEXT, p0 DOUBLE PRECISION, b0 DOUBLE PRECISION, t0 BIGINT, m TEXT, done SMALLINT DEFAULT 0)""")
    xpaper.q("CREATE INDEX IF NOT EXISTS base_ev_kind ON base_ev(kind, t)")
    xpaper.q("CREATE INDEX IF NOT EXISTS base_ev_open ON base_ev(t) WHERE done = 0")
    xpaper.q("""CREATE TABLE IF NOT EXISTS base_odds(id TEXT PRIMARY KEY, t BIGINT, sport TEXT, eid TEXT, ct BIGINT,
                home TEXT, away TEXT, ph REAL, pa REAL, pd REAL, nb INT, pin TEXT)""")
    xpaper.q("CREATE INDEX IF NOT EXISTS base_odds_ct ON base_odds(ct)")

def load():
    init_db()
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'base_v1'", fetch=True)
    ST.update(json.loads(r[0][0]) if r else {})
    for k, v in (("last", {}), ("err", {}), ("cnt", {}), ("seen", {}), ("cb", {}), ("dv", {}), ("cool", {}),
                 ("odds_day", {}), ("odds_left", None), ("start", int(time.time()))):
        ST.setdefault(k, v)
    for row in xpaper.q("SELECT id, t, kind, sub, sym, src, p0, b0, t0, m FROM base_ev WHERE done = 0 ORDER BY t LIMIT 5000", fetch=True) or []:
        PEND[row[0]] = dict(id=row[0], t=row[1], kind=row[2], sub=row[3], sym=row[4], src=row[5], p0=row[6], b0=row[7],
                            t0=row[8], m=json.loads(row[9] or "{}"))
    if not ST.get("fix_mexc_v22"):                           # (v2.2) удаляю ложные «новые рынки»: тикер появлялся больше одного раза
        xpaper.q("""DELETE FROM base_ev WHERE kind = 'new_market' AND (sub, sym) IN
                    (SELECT sub, sym FROM base_ev WHERE kind = 'new_market' GROUP BY sub, sym HAVING COUNT(*) > 1)""")
        for k in [k for k in PEND if k.startswith("nm:")]:
            PEND.pop(k, None)
        for row in xpaper.q("SELECT id, t, kind, sub, sym, src, p0, b0, t0, m FROM base_ev WHERE done = 0 AND kind = 'new_market'", fetch=True) or []:
            PEND[row[0]] = dict(id=row[0], t=row[1], kind=row[2], sub=row[3], sym=row[4], src=row[5], p0=row[6], b0=row[7], t0=row[8], m=json.loads(row[9] or "{}"))
        ST["fix_mexc_v22"] = 1
    ST["loaded"] = 1

def save():
    if ST.get("loaded"):
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('base_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""",
                 (json.dumps(ST),))

def add_event(eid, t, kind, sub, sym, info=None, src="gate", now=None):
    """Новое событие. t — время события (может быть в будущем: макро по расписанию). Повтор id — пропуск."""
    now = now or time.time()
    if eid in PEND:
        return False
    rows = xpaper.q("""INSERT INTO base_ev(id, t, seen, kind, sub, sym, src, info, m) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'{}')
                       ON CONFLICT (id) DO NOTHING RETURNING id""",
                    (eid, int(t), int(now), kind, sub, sym, src, json.dumps(info or {}, ensure_ascii=False)), fetch=True)
    if not rows:
        return False
    PEND[eid] = dict(id=eid, t=int(t), kind=kind, sub=sub, sym=sym, src=src, p0=None, b0=None, t0=None, m={})
    ST["cnt"][kind] = ST["cnt"].get(kind, 0) + 1
    return True

# ---------- цены ----------
def gate_px(sym, cache):
    if sym in cache:
        return cache[sym]
    p = None
    try:
        d = S.get(f"{GATE}/spot/tickers", params={"currency_pair": f"{sym}_USDT"}, timeout=10).json()
        if isinstance(d, list) and d and float(d[0].get("last") or 0) > 0:
            p = float(d[0]["last"])
    except Exception:
        pass
    if p is None:
        try:
            d = S.get(f"{GATE}/futures/usdt/tickers", params={"contract": f"{sym}_USDT"}, timeout=10).json()
            if isinstance(d, list) and d and float(d[0].get("last") or 0) > 0:
                p = float(d[0]["last"])
        except Exception:
            pass
    cache[sym] = p
    return p

def dex_px(addrs):
    """(v2.1) Цены токенов Solana через GeckoTerminal (DexScreener не отвечает серверам Render): адрес → (цена, None, None)."""
    out = {}
    for i in range(0, len(addrs), 30):
        part = addrs[i:i + 30]
        try:
            d = S.get("https://api.geckoterminal.com/api/v2/simple/networks/solana/token_price/" + ",".join(part), timeout=20).json()
            for a_, p in ((d.get("data") or {}).get("attributes") or {}).get("token_prices", {}).items():
                if p: out[a_] = (float(p), None, None)
        except Exception:
            continue
        time.sleep(2.1)                                 # бесплатный лимит GeckoTerminal — 30 запросов в минуту
    return out

def price_of(e, cache, dex):
    if e["src"].startswith("dex:"):
        x = dex.get(e["src"][4:])
        return x[0] if x else None
    return gate_px(e["sym"], cache)

def mark(now):
    """Цена в момент события (p0) и отметки 5м…7д. Опоздание отметки больше 10% горизонта (мин. 2 мин) — пропуск."""
    due = []
    for e in PEND.values():
        if e["t"] > now:
            continue
        if e["p0"] is None or any(k not in e["m"] and now >= e["t"] + s for k, s in H):
            due.append(e)
    if not due:
        return
    cache = {}
    dex = dex_px([e["src"][4:] for e in due if e["src"].startswith("dex:")])
    b = gate_px("BTC", cache)
    upd = []
    for e in due:
        p = price_of(e, cache, dex)
        ch = False
        if e["p0"] is None:
            if now - e["t"] > 900:                     # не успел к событию (сервер был выключен) — не пишу
                e["p0"] = -1; e["t0"] = int(now); ch = True
            elif p:
                e["p0"], e["b0"], e["t0"] = p, b, int(now); ch = True
        elif e["p0"] > 0:
            for k, s in H:
                if k in e["m"] or now < e["t"] + s:
                    continue
                late = now - (e["t"] + s)
                e["m"][k] = [p, b, int(now)] if (p and late <= max(120, 0.1 * s)) else None
                ch = True
        done = e["p0"] == -1 or all(k in e["m"] for k, _ in H) or now > e["t"] + 8 * 86400
        if ch or done:
            upd.append((e["p0"], e["b0"], e["t0"], json.dumps(e["m"]), 1 if done else 0, e["id"]))
        if done:
            PEND.pop(e["id"], None)
    if upd:
        conn = xpaper.psycopg2.connect(mm.DB_URL, connect_timeout=20)
        try:
            with conn, conn.cursor() as cur:
                cur.executemany("UPDATE base_ev SET p0=%s, b0=%s, t0=%s, m=%s, done=%s WHERE id=%s", upd)
        finally:
            conn.close()

# ---------- источники ----------
def src_kr(now):
    """События корейских модулей (берутся из их памяти). Старше 20 мин — не беру: цену в момент события уже не узнать."""
    xu, xd = sys.modules.get("xupbit"), sys.modules.get("xdelist")
    fresh = lambda t: t and 0 <= now - t < 600
    if xu is not None:
        L = getattr(xu, "L", {}) or {}
        for e in list(L.get("ev", []))[-50:]:
            if fresh(e.get("t_start")):
                add_event(f"kr:list:{e['src']}:{e['coin']}:{e['t_start']}", e["t_start"], "kr_listing", e["src"], e["coin"],
                          {"late_h": e.get("late_h")}, now=now)
        for e in list(L.get("fev", []))[-80:]:
            if fresh(e.get("t")):
                add_event(f"kr:flag:{e['src']}:{e['coin']}:{e['flag']}:{e['t']}", e["t"], "kr_flag", f"{e['src']}:{e['flag']}",
                          e["coin"], now=now)
        for e in list(L.get("pump_sig", []))[-50:]:
            if abs(now - e.get("enter_at", 0)) < 7200:   # время события — когда сигнал впервые увиден здесь
                add_event(f"kr:pump:{e['src']}:{e['coin']}:{e['t']}", now, "kr_pump", e["src"], e["coin"],
                          {"ur1": e.get("ur1"), "mult": e.get("mult")}, now=now)
    if xd is not None:
        for e in list((getattr(xd, "L", {}) or {}).get("events", []))[-50:]:
            if fresh(e.get("t_seen")):
                add_event(f"kr:notice:{e['kind']}:{e['coin']}:{e['t_ann']}", e["t_seen"], "kr_notice", e["kind"], e["coin"],
                          {"title": (e.get("title") or "")[:100], "late_s": e["t_seen"] - e["t_ann"]}, now=now)

MACRO = {10: ("CPI", "08:30"), 50: ("NFP", "08:30"), 46: ("PPI", "08:30"), 54: ("PCE", "08:30"), 53: ("GDP", "08:30"),
         9: ("Retail", "08:30"), 192: ("JOLTS", "10:00"), 180: ("Jobless", "08:30")}

def ny_ts(day, hm):
    y, mo, d = map(int, day.split("-")); h, mi = map(int, hm.split(":"))
    return dt.datetime(y, mo, d, h, mi, tzinfo=NY).timestamp()

def src_macro(now):
    k = env("FRED_API_KEY")
    a = time.strftime("%Y-%m-%d", time.gmtime(now - 86400)); b = time.strftime("%Y-%m-%d", time.gmtime(now + 15 * 86400))
    plan = []
    if k:
        for rid, (name, hm) in MACRO.items():
            d = S.get("https://api.stlouisfed.org/fred/release/dates", timeout=20,
                      params={"release_id": rid, "api_key": k, "file_type": "json", "realtime_start": a, "realtime_end": b,
                              "include_release_dates_with_no_data": "true", "limit": 40}).json()
            for x in d.get("release_dates", []):
                plan.append((name, ny_ts(x["date"], hm)))
    for day in FOMC:
        plan.append(("FOMC", ny_ts(day, "14:00")))
    for name, t in plan:
        if now - 600 < t < now + 15 * 86400:
            for sym in ("BTC", "ETH"):
                add_event(f"macro:{name}:{int(t)}:{sym}", t, "macro", name, sym, now=now)
    if not k:
        raise RuntimeError("нет FRED_API_KEY — только заседания ФРС из XB_FOMC")

def src_cb(now):
    cb = S.get("https://api.exchange.coinbase.com/products/BTC-USD/ticker", timeout=10).json()
    ut = S.get("https://api.exchange.coinbase.com/products/USDT-USD/ticker", timeout=10).json()
    g = S.get(f"{GATE}/spot/tickers", params={"currency_pair": "BTC_USDT"}, timeout=10).json()[0]
    c = (float(cb["bid"]) + float(cb["ask"])) / 2
    gg = (float(g["highest_bid"]) + float(g["lowest_ask"])) / 2
    prem = c / (gg * float(ut["price"])) - 1
    s = ST["cb"]
    s["now"] = round(prem * 100, 4); s["t"] = int(now)
    hist = s.setdefault("h", [])
    if not hist or now - hist[-1][0] >= 3600:
        hist.append([int(now), round(prem * 100, 4)]); s["h"] = hist[-500:]
    armed = s.get("armed", {"plus": True, "minus": True})
    for side, hit, rearm in (("plus", prem >= CB_THR, prem < CB_THR / 3), ("minus", prem <= -CB_THR, prem > -CB_THR / 3)):
        if hit and armed.get(side, True):
            armed[side] = False
            for sym in ("BTC", "ETH", "SOL"):
                add_event(f"cb:{side}:{int(now)}:{sym}", now, "cb_prem", side, sym, {"prem_%": round(prem * 100, 3)}, now=now)
        elif rearm:
            armed[side] = True
    s["armed"] = armed

def cool(key, now, hours):
    if now - ST["cool"].get(key, 0) < hours * 3600:
        return False
    ST["cool"][key] = int(now)
    return True

def src_deribit(now):
    for cur in ("BTC", "ETH"):
        d = S.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", timeout=15,
                  params={"currency": cur, "resolution": 3600, "start_timestamp": int((now - 26 * 3600) * 1000),
                          "end_timestamp": int(now * 1000)}).json()["result"]["data"]
        if len(d) >= 25:
            v, v1, v24 = d[-1][4], d[-2][4], d[-25][4]
            ST["dv"][cur] = {"dvol": v, "1h_%": round((v / v1 - 1) * 100, 2), "24h_%": round((v / v24 - 1) * 100, 2), "t": int(now)}
            if v / v1 - 1 >= 0.06 and cool(f"dvup:{cur}", now, 6):
                add_event(f"dv:up:{cur}:{int(now)}", now, "deribit", "dvol_up_1h", cur, ST["dv"][cur], now=now)
            if v / v24 - 1 <= -0.12 and cool(f"dvdn:{cur}", now, 24):
                add_event(f"dv:dn:{cur}:{int(now)}", now, "deribit", "dvol_down_24h", cur, ST["dv"][cur], now=now)
        r = S.get("https://www.deribit.com/api/v2/public/ticker", params={"instrument_name": f"{cur}-PERPETUAL"},
                  timeout=15).json()["result"]
        f8 = float(r.get("funding_8h") or 0)
        ST["dv"].setdefault(cur, {})["funding_8h_%"] = round(f8 * 100, 4)
        if f8 >= 0.0003 and cool(f"fhi:{cur}", now, 24):
            add_event(f"dv:fhi:{cur}:{int(now)}", now, "deribit", "funding_high", cur, {"f8_%": round(f8 * 100, 4)}, now=now)
        if f8 <= -0.0002 and cool(f"flo:{cur}", now, 24):
            add_event(f"dv:flo:{cur}:{int(now)}", now, "deribit", "funding_low", cur, {"f8_%": round(f8 * 100, 4)}, now=now)

SEC_COINS = {"Solana": "SOL", "XRP": "XRP", "Dogecoin": "DOGE", "Litecoin": "LTC", "Cardano": "ADA", "Avalanche": "AVAX",
             "Polkadot": "DOT", "Chainlink": "LINK", "Hedera": "HBAR", "Sui": "SUI", "Injective": "INJ", "Aptos": "APT",
             "Tron": "TRX", "Near": "NEAR", "Shiba Inu": "SHIB", "Pengu": "PENGU", "Bonk": "BONK", "Hyperliquid": "HYPE",
             "Stellar": "XLM", "Ondo": "ONDO", "Sei": "SEI", "Toncoin": "TON", "Bittensor": "TAO", "Ethereum": "ETH",
             "Bitcoin": "BTC", "BNB": "BNB", "Cronos": "CRO", "Algorand": "ALGO"}

def src_sec(now):
    seen = ST["seen"].setdefault("sec", [])
    first = not ST["seen"].get("sec_init")
    a = time.strftime("%Y-%m-%d", time.gmtime(now - 3 * 86400)); b = time.strftime("%Y-%m-%d", time.gmtime(now + 86400))
    for name, sym in SEC_COINS.items():
        r = S.get("https://efts.sec.gov/LATEST/search-index", headers={"User-Agent": SEC_UA}, timeout=20,
                  params={"q": f'"{name}"', "forms": "S-1,S-1/A,8-A12B,EFFECT,N-1A", "dateRange": "custom", "startdt": a, "enddt": b})
        if r.status_code != 200:
            raise RuntimeError(f"SEC HTTP {r.status_code}")
        for x in (r.json().get("hits") or {}).get("hits") or []:
            s = x.get("_source") or {}
            nm = " ".join(s.get("display_names") or [])
            key = f"{s.get('adsh')}:{sym}"
            if key in seen:
                continue
            seen.append(key)
            low = nm.lower()
            if not (("etf" in low or "trust" in low or "fund" in low) and
                    (name.lower() in low or re.search(rf"\b{sym}\b", nm))):
                continue
            if not first:
                add_event(f"sec:{key}", now, "sec_etf", s.get("form", "?"), sym,
                          {"кто": nm[:120], "дата": s.get("file_date")}, now=now)
        time.sleep(0.3)
    ST["seen"]["sec"] = seen[-4000:]
    ST["seen"]["sec_init"] = 1

def helius_top10(addr):
    k = env("HELIUS_API_KEY")
    if not k:
        return None
    u = "https://mainnet.helius-rpc.com/?api-key=" + k
    try:
        la = S.post(u, json={"jsonrpc": "2.0", "id": 1, "method": "getTokenLargestAccounts", "params": [addr]}, timeout=15).json()
        su = S.post(u, json={"jsonrpc": "2.0", "id": 1, "method": "getTokenSupply", "params": [addr]}, timeout=15).json()
        top = sum(float(x.get("uiAmount") or 0) for x in la["result"]["value"][:10])
        tot = float(su["result"]["value"]["uiAmount"] or 0)
        return round(top / tot * 100, 1) if tot else None
    except Exception:
        return None

def src_dex(now):
    """(v2.1) Новые пулы Solana на GeckoTerminal с ликвидностью ≥ XB_DEX_LIQ."""
    seen = ST["seen"].setdefault("dex", [])
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    n_day = ST["seen"].setdefault("dex_day", {}).get(day, 0)
    for page in (1, 2):
        d = S.get("https://api.geckoterminal.com/api/v2/networks/solana/new_pools", params={"page": page}, timeout=20).json()
        for p in d.get("data") or []:
            at = p.get("attributes") or {}
            base = (((p.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "")
            a = base.split("_", 1)[-1]
            if not a or a in seen:
                continue
            seen.append(a)
            liq = float(at.get("reserve_in_usd") or 0)
            if liq < DEX_LIQ or n_day >= 60 or not at.get("base_token_price_usd"):
                continue
            n_day += 1
            sym = (at.get("name") or "?").split(" / ")[0][:20]
            add_event(f"dex:{a}", now, "dex_new", "solana", sym,
                      {"liq": round(liq), "fdv": at.get("fdv_usd"), "vol24": (at.get("volume_usd") or {}).get("h24"),
                       "created": at.get("pool_created_at"), "top10_%": helius_top10(a), "addr": a}, src="dex:" + a, now=now)
        time.sleep(2.1)
    ST["seen"]["dex"] = seen[-5000:]
    ST["seen"]["dex_day"] = {day: n_day}

def src_dex_cex(now):
    """Раз в сутки: какие токены из dex_new за 30 дней появились на Gate (по тикеру — возможны совпадения имён)."""
    pairs = S.get(f"{GATE}/spot/currency_pairs", timeout=40).json()
    have = {p["base"] for p in pairs if p.get("quote") == "USDT" and p.get("trade_status") == "tradable"}
    rows = xpaper.q("SELECT id, sym, info FROM base_ev WHERE kind = 'dex_new' AND t > %s", (int(now - 30 * 86400),), fetch=True) or []
    for eid, sym, inf in rows:
        d = json.loads(inf or "{}")
        if "gate_t" not in d and sym.upper() in have:
            d["gate_t"] = int(now)
            xpaper.q("UPDATE base_ev SET info = %s WHERE id = %s", (json.dumps(d, ensure_ascii=False), eid))

# ---------- букмекеры ----------
def odds_events(now):
    """Бесплатный список матчей (не тратит лимит): когда стартуют."""
    k = env("ODDS_API_KEY")
    nxt = ST.setdefault("odds_next", {})
    for sp in ODDS_SPORTS:
        r = S.get(f"https://api.the-odds-api.com/v4/sports/{sp}/events", params={"apiKey": k}, timeout=20)
        if r.status_code != 200:
            continue
        cts = sorted(ts for ts in (iso(e.get("commence_time")) for e in r.json()) if ts and ts > now)
        nxt[sp] = cts[:60]

def iso(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None

def devig(outs):
    inv = {o["name"]: 1 / float(o["price"]) for o in outs if float(o.get("price") or 0) > 1}
    s = sum(inv.values())
    return {k: v / s for k, v in inv.items()} if s > 0 else {}

def src_odds(now):
    k = env("ODDS_API_KEY")
    if not k:
        raise RuntimeError("нет ODDS_API_KEY")
    if now - ST["last"].get("odds_ev", 0) > 1800:
        odds_events(now); ST["last"]["odds_ev"] = int(now)
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    used = ST["odds_day"].get(day, 0)
    left = ST.get("odds_left")
    for sp in ODDS_SPORTS:
        if used >= ODDS_DAY or (left is not None and int(left) < 30):
            break
        cts = ST.get("odds_next", {}).get(sp, [])
        last = ST["last"].get("odds:" + sp, 0)
        soon = any(now < c < now + 5400 for c in cts)
        if not ((soon and now - last >= 4800) or (now - last >= 12 * 3600 and any(c < now + 86400 for c in cts))):
            continue
        r = S.get(f"https://api.the-odds-api.com/v4/sports/{sp}/odds", timeout=30,
                  params={"apiKey": k, "regions": "eu", "markets": "h2h", "oddsFormat": "decimal"})
        used += 1; ST["last"]["odds:" + sp] = int(now)
        ST["odds_left"] = left = r.headers.get("x-requests-remaining", left)
        if r.status_code != 200:
            raise RuntimeError(f"Odds {sp} HTTP {r.status_code}")
        rows = []
        for ev in r.json():
            ct = iso(ev.get("commence_time"))
            if not ct or ct < now:
                continue
            per, pin = [], None
            for bk in ev.get("bookmakers") or []:
                for mk in bk.get("markets") or []:
                    if mk.get("key") == "h2h":
                        p = devig(mk.get("outcomes") or [])
                        if p:
                            per.append(p)
                            if bk.get("key") == "pinnacle":
                                pin = p
            if not per:
                continue
            avg = lambda nm: sum(p.get(nm, 0) for p in per) / len(per)
            hm, aw = ev.get("home_team"), ev.get("away_team")
            rows.append((f"{ev['id']}:{int(now)}", int(now), sp, ev["id"], int(ct), hm, aw, avg(hm), avg(aw), avg("Draw"),
                         len(per), json.dumps(pin) if pin else None))
        if rows:
            conn = xpaper.psycopg2.connect(mm.DB_URL, connect_timeout=20)
            try:
                with conn, conn.cursor() as cur:
                    cur.executemany("INSERT INTO base_odds VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", rows)
            finally:
                conn.close()
        ST["cnt"]["odds_rows"] = ST["cnt"].get("odds_rows", 0) + len(rows)
    ST["odds_day"] = {day: used}

STOP = {"fc", "sk", "cf", "afc", "the", "club", "de", "sc", "ac", "cd", "fk", "if", "bk", "vs", "will", "win", "on", "end",
        "in", "a", "draw", "ud", "sv", "us", "as", "rc", "real", "city", "united", "town", "county", "athletic", "sporting", "state"}

def toks(s):
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())
    return [w for w in s.split() if w not in STOP and not w.isdigit()]

def find(team, qt):
    """Позиция команды в вопросе (по самому длинному совпавшему слову ≥ 4 букв) или None."""
    best = None
    for w in toks(team):
        if len(w) >= 4 and w in qt:
            i = qt.index(w)
            if best is None or len(w) > best[1]:
                best = (i, len(w))
    return best[0] if best else None

def odds_match(days=30):
    since = int(time.time() - days * 86400)
    pm = xpaper.q("""SELECT id, q, gs, end_t, t, bid, ask, rate, win FROM pm_shadow
                     WHERE smt = 'moneyline' AND win IN (0, 1) AND t > %s""", (since,), fetch=True) or []
    od = xpaper.q("SELECT t, sport, eid, ct, home, away, ph, pa, pd, nb, pin FROM base_odds WHERE ct > %s ORDER BY t", (since,), fetch=True) or []
    by_ct = {}
    for r in od:
        by_ct.setdefault(r[3] // 3600, []).append(r)
    out = []
    for mid, q, gs, end_t, t, bid, ask, rate, win in pm:
        g = gs or end_t
        cand = [r for h in range(g // 3600 - 3, g // 3600 + 4) for r in by_ct.get(h, []) if abs(r[3] - g) < 3 * 3600 and r[0] <= t]
        qt = toks(q)
        ql = (q or "").lower()
        best = None
        for r in cand:
            ih, ia = find(r[4], qt), find(r[5], qt)
            if "draw" in ql and ql.startswith("will"):
                if ih is None or ia is None: continue
                pb, nm = r[8], "Draw"
            elif ql.startswith("will"):
                if (ih is None) == (ia is None): continue
                pb, nm = (r[6], r[4]) if ih is not None else (r[7], r[5])
            else:
                if ih is None or ia is None or ih == ia or r[8] > 0.02: continue
                pb, nm = (r[6], r[4]) if ih < ia else (r[7], r[5])
            pin = json.loads(r[10]) if r[10] else None
            pp = pin.get(nm) if pin else None
            if best is None or r[0] > best["t_book"]:
                best = {"pm": mid, "q": q[:80], "sport": r[1], "t_book": r[0], "t_pm": t, "pb": pb, "pin": pp, "nb": r[9],
                        "bid": bid, "ask": ask, "rate": rate or 0, "win": win}
        if best and best["pb"]:
            out.append(best)
    return out

def odds_report(days=30):
    ms = odds_match(days)
    if not ms:
        return {"матчей": 0}
    y = lambda m: 1.0 if m["win"] == 0 else 0.0
    br = lambda f: round(sum((f(m) - y(m)) ** 2 for m in ms) / len(ms), 4)
    rep = {"сопоставлено_рынков": len(ms),
           "Brier_Polymarket": br(lambda m: (m["bid"] + m["ask"]) / 2), "Brier_букмекеры": br(lambda m: m["pb"])}
    pins = [m for m in ms if m["pin"]]
    if pins:
        rep["Brier_Pinnacle"] = round(sum((m["pin"] - y(m)) ** 2 for m in pins) / len(pins), 4)
        rep["рынков_с_Pinnacle"] = len(pins)
    rep["расхождение_ср_п.п."] = round(sum(abs((m["bid"] + m["ask"]) / 2 - m["pb"]) for m in ms) / len(ms) * 100, 2)
    sim = []
    for thr in (0.02, 0.04, 0.06, 0.08):
        rs = []
        for m in ms:
            a, b, f = m["ask"], m["bid"], m["rate"]
            if m["pb"] - a - f * a * (1 - a) >= thr:
                rs.append(y(m) / (a * (1 + f * (1 - a))) - 1)
            elif (1 - m["pb"]) - (1 - b) - f * b * (1 - b) >= thr:
                p = 1 - b
                rs.append((1 - y(m)) / (p * (1 + f * (1 - p))) - 1)
        if rs:
            mu = sum(rs) / len(rs); sd = (sum((r - mu) ** 2 for r in rs) / max(1, len(rs) - 1)) ** 0.5
            sim.append({"порог_п.п.": thr * 100, "ставок": len(rs), "на_$1_%": round(mu * 100, 2),
                        "ДИ95_%": [round((mu - 1.96 * sd / len(rs) ** 0.5) * 100, 1), round((mu + 1.96 * sd / len(rs) ** 0.5) * 100, 1)]})
    rep["ставка_в_сторону_букмекеров"] = sim
    rep["примеры"] = sorted(ms, key=lambda m: -abs((m["bid"] + m["ask"]) / 2 - m["pb"]))[:10]
    return rep

# ---------- v2: листинги на других биржах, объявления, стейблкоины, страх и жадность, тренды, Википедия, Минфин ----------
MK = {}                                                # биржа → множество тикеров (отдельная строка base_mk, пишется при изменении)

def mk_load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'base_mk'", fetch=True)
    if r:
        MK.update({k: set(v) for k, v in json.loads(r[0][0]).items()})

def mk_save():
    xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('base_mk', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""",
             (json.dumps({k: sorted(v) for k, v in MK.items()}),))

def _base(sym, quotes=("USDT", "USD", "USDC")):
    for q in quotes:
        if sym.endswith(q) and len(sym) > len(q):
            return sym[:-len(q)]
    return None

def markets_of(ex):
    if ex == "okx":
        d = S.get("https://www.okx.com/api/v5/public/instruments", params={"instType": "SPOT"}, timeout=20).json()["data"]
        return {x["baseCcy"] for x in d if x.get("quoteCcy") in ("USDT", "USD", "USDC") and x.get("state") == "live"}
    if ex == "okx_perp":
        d = S.get("https://www.okx.com/api/v5/public/instruments", params={"instType": "SWAP"}, timeout=20).json()["data"]
        return {x["instFamily"].split("-")[0] for x in d if x.get("state") == "live" and x.get("instFamily", "").endswith("-USDT")}
    if ex == "bitget":
        d = S.get("https://api.bitget.com/api/v2/spot/public/symbols", timeout=20).json()["data"]
        return {x["baseCoin"] for x in d if x.get("quoteCoin") == "USDT" and x.get("status") == "online"}
    if ex == "mexc":
        d = S.get("https://api.mexc.com/api/v3/defaultSymbols", timeout=20).json()["data"]
        return {b for b in (_base(s, ("USDT",)) for s in d) if b}
    if ex == "hyperliquid":
        d = S.post("https://api.hyperliquid.xyz/info", json={"type": "meta"}, timeout=20).json()
        return {x["name"] for x in d.get("universe", []) if not x.get("isDelisted")}
    if ex == "coinbase":
        d = S.get("https://api.exchange.coinbase.com/products", timeout=20).json()
        return {x["base_currency"] for x in d if x.get("quote_currency") in ("USD", "USDC") and x.get("status") == "online"}
    if ex == "kraken":
        d = S.get("https://api.kraken.com/0/public/AssetPairs", timeout=20).json()["result"]
        return {v["wsname"].split("/")[0] for v in d.values() if v.get("wsname", "").endswith(("/USD", "/USDT"))}
    if ex == "gate":
        d = S.get(f"{GATE}/spot/currency_pairs", timeout=40).json()
        return {x["base"] for x in d if x.get("quote") == "USDT" and x.get("trade_status") == "tradable"}
    if ex == "gate_perp":
        d = S.get(f"{GATE}/futures/usdt/contracts", timeout=40).json()
        return {x["name"][:-5] for x in d if x.get("name", "").endswith("_USDT") and not x.get("in_delisting")}
    raise ValueError(ex)

MK_EX = ["okx", "okx_perp", "bitget", "mexc", "hyperliquid", "coinbase", "kraken", "gate", "gate_perp"]

def src_newmkt(now):
    """Новый рынок на бирже = листинг уже начался. Первый опрос биржи — только запоминаю."""
    if not MK:
        mk_load()
    ch, errs = False, []
    for ex in MK_EX:
        try:
            cur = markets_of(ex)
        except Exception as e:
            errs.append(f"{ex}: {str(e)[:40]}"); continue
        if len(cur) < 20:
            errs.append(f"{ex}: мало рынков ({len(cur)})"); continue
        old = MK.get(ex)
        if ex + ":ever" not in MK:                         # (v2.2) всё, что биржа когда-либо показывала (+ уже записанные события)
            past = {r[0] for r in xpaper.q("SELECT DISTINCT sym FROM base_ev WHERE kind = 'new_market' AND sub = %s", (ex,), fetch=True) or []}
            MK[ex + ":ever"] = set(old or ()) | past
        ever = MK[ex + ":ever"]
        if old is not None:
            new = sorted(cur - ever)                       # MEXC прячет токены акций на ночь и возвращает утром — это не листинг
            if len(new) <= 15:                         # больше 15 разом — сбой/смена формата, не листинг
                for s in new:
                    add_event(f"nm:{ex}:{s}:{int(now) // 3600}", now, "new_market", ex, s,
                              {"на_Gate": s in MK.get("gate", set()) or s in MK.get("gate_perp", set())}, now=now)
        if not cur <= ever:
            ever |= cur; ch = True
        if old != cur:
            MK[ex] = cur; ch = True
    if ch:
        mk_save()
    if errs:
        raise RuntimeError("; ".join(errs))

TG_CH = [c.strip() for c in env("XB_TG", "binance_announcements").split(",") if c.strip()]
ANN_WORDS = ("will list", "to list", "will launch", "launchpool", "hodler airdrop", "perpetual contract", "futures will launch",
             "will add", "new listing", "listing")

def tickers(text):
    out = re.findall(r"\(([A-Z0-9]{2,12})\)", text) + re.findall(r"\b([A-Z0-9]{2,12})/(?:USDT|USD|USDC)\b", text) + \
          re.findall(r"\b([A-Z0-9]{2,12})USDT\b", text)
    return [t for t in dict.fromkeys(out) if t not in ("USDT", "USDC", "USD", "BTC", "ETH", "BNB", "FDUSD", "TRY", "EUR")][:6]

def tg_posts(ch):
    r = S.get(f"https://t.me/s/{ch}", timeout=20, headers={"Accept": "text/html"})
    if r.status_code != 200:
        raise RuntimeError(f"t.me/{ch} HTTP {r.status_code}")
    out = []
    for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
        pid = re.search(r'data-post="[^"/]+/(\d+)"', blk)
        txt = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
        if pid and txt:
            t = re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", txt.group(1))).replace("&amp;", "&")
            out.append((pid.group(1), t[:500]))
    return out

def src_ann(now):
    """Объявления о листингах: OKX и Bitget (API), Binance и др. (публичные Telegram-каналы). Первый опрос — запоминаю."""
    seen = ST["seen"].setdefault("ann", [])
    init = ST["seen"].setdefault("ann_init", {})
    items, errs = [], []
    try:
        d = S.get("https://www.okx.com/api/v5/support/announcements", params={"annType": "announcements-new-listings"}, timeout=20).json()
        items += [("okx", f"okx{x['pTime']}", x["title"]) for x in d["data"][0]["details"]]
    except Exception as e:
        errs.append(f"okx: {str(e)[:40]}")
    try:
        d = S.get("https://api.bitget.com/api/v2/public/annoucements", params={"language": "en_US", "annType": "coin_listings"}, timeout=20).json()
        items += [("bitget", f"bg{x['annId']}", x["annTitle"]) for x in d["data"] if "copy" not in x["annTitle"].lower()]
    except Exception as e:
        errs.append(f"bitget: {str(e)[:40]}")
    for ch in TG_CH:
        try:
            items += [(f"tg:{ch}", f"{ch}{pid}", txt) for pid, txt in tg_posts(ch)]
        except Exception as e:
            errs.append(str(e)[:60])
    for src, pid, title in items:
        if pid in seen:
            continue
        seen.append(pid)
        if not init.get(src):
            continue
        low = title.lower()
        if not any(w in low for w in ANN_WORDS):
            continue
        sub = src + (":перп" if ("perpetual" in low or "futures" in low) else ":спот")
        for tk in tickers(title):
            add_event(f"ann:{pid}:{tk}", now, "listing_ann", sub, tk, {"текст": title[:160]}, now=now)
    for src in {i[0] for i in items}:
        init[src] = 1
    ST["seen"]["ann"] = seen[-3000:]
    if errs:
        raise RuntimeError("; ".join(errs))

def src_stable(now):
    d = S.get("https://stablecoins.llama.fi/stablecoins", params={"includePrices": "false"}, timeout=30).json()["peggedAssets"]
    top = sorted(d, key=lambda x: -float((x.get("circulating") or {}).get("peggedUSD") or 0))[:15]
    cur = sum(float((x.get("circulating") or {}).get("peggedUSD") or 0) for x in top)
    prev = sum(float((x.get("circulatingPrevDay") or {}).get("peggedUSD") or 0) for x in top)
    ch = cur - prev
    ST["stable"] = {"всего_$млрд": round(cur / 1e9, 1), "за_сутки_$млрд": round(ch / 1e9, 2), "t": int(now)}
    if abs(ch) >= float(env("XB_STABLE_D", "1e9")) and cool("stable", now, 20):
        for sym in ("BTC", "ETH"):
            add_event(f"stable:{int(now) // 86400}:{sym}", now, "stablecoins", "выпуск" if ch > 0 else "сжигание", sym,
                      {"за_сутки_$млрд": round(ch / 1e9, 2)}, now=now)

def src_fng(now):
    d = S.get("https://api.alternative.me/fng/", params={"limit": 1}, timeout=20).json()["data"][0]
    v = int(d["value"]); s = ST.setdefault("fng", {})
    first = "v" not in s
    zone = "страх≤15" if v <= 15 else "жадность≥85" if v >= 85 else None
    if zone and s.get("zone") != zone and not first:
        for sym in ("BTC", "ETH"):
            add_event(f"fng:{zone}:{int(now) // 86400}:{sym}", now, "fear_greed", zone, sym, {"индекс": v}, now=now)
    s.update(v=v, zone=zone, t=int(now))

def src_trend(now):
    k = env("COINGECKO_KEY")
    h = {"x-cg-demo-api-key": k} if k else {}
    d = S.get("https://api.coingecko.com/api/v3/search/trending", headers=h, timeout=20).json()
    cur = [(c["item"]["symbol"].upper(), c["item"].get("market_cap_rank")) for c in d.get("coins", [])][:15]
    prev = set(ST.get("trend", []))
    if prev:
        for i, (sym, rk) in enumerate(cur):
            if sym not in prev and cool(f"trend:{sym}", now, 72):
                add_event(f"trend:{sym}:{int(now) // 3600}", now, "cg_trending", "вошёл в топ-15", sym,
                          {"место": i + 1, "ранг_капитализации": rk}, now=now)
    ST["trend"] = [s for s, _ in cur]

WIKI = {"BTC": "Bitcoin", "ETH": "Ethereum", "DOGE": "Dogecoin", "SOL": "Solana_(blockchain_platform)", "XRP": "XRP_Ledger",
        "ADA": "Cardano_(blockchain_platform)", "LTC": "Litecoin", "SHIB": "Shiba_Inu_(cryptocurrency)", "DOT": "Polkadot_(cryptocurrency)",
        "TRX": "Tron_(cryptocurrency)", "AVAX": "Avalanche_(blockchain_platform)", "LINK": "Chainlink_(blockchain)", "XMR": "Monero",
        "PEPE": "Pepe_(cryptocurrency)", "TON": "Toncoin", "BNB": "Binance", "HBAR": "Hedera_(distributed_ledger)", "XLM": "Stellar_(payment_network)"}

def src_wiki(now):
    """Раз в сутки: просмотры статей Википедии вчера против медианы 28 дней; ≥ 2,5× — всплеск интереса толпы."""
    a = time.strftime("%Y%m%d", time.gmtime(now - 31 * 86400)); b = time.strftime("%Y%m%d", time.gmtime(now - 86400))
    hd = {"User-Agent": "skin_monitor-research/1.0 (contact: research@skin-monitor.example)"}
    errs, out = [], {}
    for sym, art in WIKI.items():
        try:
            r = S.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{art}/daily/{a}/{b}",
                      headers=hd, timeout=20)
            v = [x["views"] for x in r.json().get("items", [])]
            if len(v) >= 20:
                med = sorted(v[:-1])[len(v[:-1]) // 2]
                out[sym] = round(v[-1] / med, 2) if med else None
                if med and v[-1] >= 2.5 * med and cool(f"wiki:{sym}", now, 72):
                    add_event(f"wiki:{sym}:{b}", now, "wiki_views", "всплеск ≥2,5×", sym, {"вчера": v[-1], "медиана": med}, now=now)
            else:
                errs.append(f"{sym}: {r.status_code}")
        except Exception as e:
            errs.append(f"{sym}: {str(e)[:30]}")
        time.sleep(1.5)
    ST["wiki"] = out
    if len(errs) > len(WIKI) // 2:
        raise RuntimeError("; ".join(errs[:5]))

def src_tga(now):
    """Счёт Минфина США в ФРС (TGA): резкое падение = деньги уходят в экономику (ликвидность), рост — наоборот."""
    d = S.get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance",
              params={"sort": "-record_date", "page[size]": 20, "filter": "account_type:eq:Treasury General Account (TGA) Opening Balance"},
              timeout=30).json()["data"]
    v = [(x["record_date"], float(x["open_today_bal"])) for x in d if x.get("open_today_bal") not in (None, "null")]
    if len(v) >= 2:
        (d0, b0), (d1, b1) = v[0], v[1]
        ST["tga"] = {"дата": d0, "$млрд": round(b0 / 1e3), "за_день_$млрд": round((b0 - b1) / 1e3)}
        last = ST["seen"].get("tga_d")
        if last and d0 != last and abs(b0 - b1) >= 75e3:
            for sym in ("BTC", "ETH"):
                add_event(f"tga:{d0}:{sym}", now, "tga", "падение" if b0 < b1 else "рост", sym, {"за_день_$млрд": round((b0 - b1) / 1e3)}, now=now)
        ST["seen"]["tga_d"] = d0

# ---------- итог по типам ----------
def cost_of(sym, src):
    if src.startswith("dex:"): return 0.02
    if sym in ("BTC", "ETH"): return 0.001
    return 0.004

def table(days=180):
    rows = xpaper.q("""SELECT kind, sub, sym, src, p0, b0, m FROM base_ev WHERE p0 > 0 AND t > %s""",
                    (int(time.time() - days * 86400),), fetch=True) or []
    g = {}
    for kind, sub, sym, src, p0, b0, m in rows:
        m = json.loads(m or "{}")
        for k, _ in H:
            x = m.get(k)
            if not x or not x[0]:
                continue
            r = x[0] / p0 - 1
            if sym != "BTC" and b0 and x[1]:
                r = (1 + r) / (x[1] / b0) - 1         # сверх BTC
            for key in ((kind, "все"), (kind, sub)):
                d = g.setdefault(key + (k,), {"r": [], "c": []})
                d["r"].append(r); d["c"].append(cost_of(sym, src))
    out = []
    for (kind, sub, k), d in g.items():
        rs = d["r"]; n = len(rs)
        mu = sum(rs) / n
        sd = (sum((r - mu) ** 2 for r in rs) / max(1, n - 1)) ** 0.5
        tt = mu / (sd / n ** 0.5) if sd > 0 and n > 1 else 0
        c = sum(d["c"]) / n
        same = sum(1 for r in rs if (r > 0) == (mu > 0)) / n
        out.append({"тип": kind, "вид": sub, "горизонт": k, "n": n, "ход_%": round(mu * 100, 2), "t": round(tt, 2),
                    "в_одну_сторону_%": round(same * 100), "издержки_%": round(c * 100, 2),
                    "после_издержек_%": round((abs(mu) - c) * 100, 2), "сторона": "лонг" if mu > 0 else "шорт",
                    "кандидат": n >= MIN_N and abs(tt) >= 2.5 and abs(mu) > c})
    out.sort(key=lambda r: (-r["кандидат"], -abs(r["t"])))
    return out

def brief():
    t = (f"{VERSION}. Событий записано: " + (", ".join(f"{k} {v}" for k, v in sorted(ST.get("cnt", {}).items())) or "пока нет")
         + f". Ждут отметок цены: {len(PEND)}.")
    for name, _, _ in SRC:
        last = ST["last"].get(name); err = ST["err"].get(name)
        t += f"\n· {name}: {'опрошен ' + lt(last) if last else 'ещё не опрашивал'}" + (f" — ОШИБКА: {err}" if err else "")
    cb = ST.get("cb", {})
    if "now" in cb:
        t += f"\nПремия Coinbase сейчас {cb['now']:+.3f}% (порог события ±{CB_THR * 100:g}%)."
    for cur, v in (ST.get("dv") or {}).items():
        if "dvol" in v:
            t += f"\nDVOL {cur} {v['dvol']:.1f} (за час {v['1h_%']:+.1f}%, за сутки {v['24h_%']:+.1f}%), фандинг 8ч {v.get('funding_8h_%', 0):+.4f}%."
    if ST.get("stable"):
        t += f"\nСтейблкоины: ${ST['stable']['всего_$млрд']} млрд, за сутки {ST['stable']['за_сутки_$млрд']:+} млрд."
    if ST.get("fng"):
        t += f"\nСтрах и жадность: {ST['fng'].get('v')}."
    if ST.get("tga"):
        t += f"\nСчёт Минфина (TGA): ${ST['tga']['$млрд']} млрд, за день {ST['tga']['за_день_$млрд']:+} млрд."
    if MK:
        t += "\nСлежу за рынками: " + ", ".join(f"{k} {len(v)}" for k, v in MK.items() if ":ever" not in k) + "."
    if ST.get("odds_left") is not None:
        t += f"\nThe Odds API: осталось {ST['odds_left']} запросов в месяце, сегодня {sum(ST['odds_day'].values())} из {ODDS_DAY}."
    try:
        tb = table()
        cand = [r for r in tb if r["кандидат"]]
        t += f"\n\nКАНДИДАТЫ В ИДЕИ (n ≥ {MIN_N}, |t| ≥ 2,5, плюс после издержек): " + ("пока нет" if not cand else "")
        for r in cand[:10]:
            t += (f"\n★ {r['тип']}/{r['вид']} {r['горизонт']}: {r['сторона']}, ход {r['ход_%']:+.2f}% (t={r['t']}), "
                  f"после издержек {r['после_издержек_%']:+.2f}%, n={r['n']}, в одну сторону {r['в_одну_сторону_%']}%")
        near = [r for r in tb if not r["кандидат"] and r["вид"] == "все" and r["горизонт"] in ("1h", "24h")][:8]
        if near:
            t += "\nПо типам (1 ч и 24 ч, сверх BTC для альтов):"
            for r in near:
                t += f"\n  {r['тип']} {r['горизонт']}: n={r['n']}, ход {r['ход_%']:+.2f}%, t={r['t']}"
        o = odds_report(30)
        if o.get("сопоставлено_рынков"):
            t += (f"\n\nPolymarket против букмекеров: рынков {o['сопоставлено_рынков']}, Brier PM {o['Brier_Polymarket']} / "
                  f"букмекеры {o['Brier_букмекеры']}" + (f" / Pinnacle {o['Brier_Pinnacle']}" if "Brier_Pinnacle" in o else "")
                  + f", среднее расхождение {o['расхождение_ср_п.п.']} п.п.")
            for s in o["ставка_в_сторону_букмекеров"]:
                t += f"\n  порог {s['порог_п.п.']:g} п.п.: ставок {s['ставок']}, на $1 {s['на_$1_%']:+.1f}% (ДИ {s['ДИ95_%'][0]}…{s['ДИ95_%'][1]})"
    except Exception as e:
        log.exception("xbase brief")
        t += f"\nитог не посчитан: {str(e)[:120]}"
    return t

# ---------- цикл ----------
SRC = [("kr", src_kr, 30), ("cb", src_cb, 60), ("deribit", src_deribit, 300), ("sec", src_sec, 900), ("dex", src_dex, 600),
       ("macro", src_macro, 6 * 3600), ("dex_cex", src_dex_cex, 86400), ("odds", src_odds, 300),
       ("newmkt", src_newmkt, 300), ("ann", src_ann, 60), ("stable", src_stable, 3600), ("fng", src_fng, 3600),
       ("trend", src_trend, 1800), ("wiki", src_wiki, 86400), ("tga", src_tga, 6 * 3600)]
OFF = {x.strip() for x in env("XB_OFF", "odds").split(",") if x.strip()}   # (04.12) odds — спорт выкл.; (14.12) CoinGecko trending снова
#   включён: шорт плюса не дал (04.12), но лонг на 7 дней — кандидат (+9,5% после издержек, n=149, 70% в одну сторону на старых
#   данных) → бумага ядра xcore «cg_лонг» до 30+ сделок на новых данных. Без ключа COINGECKO_KEY — публичный API (раз в 30 мин).
SRC = [x for x in SRC if x[0] not in OFF]

def loop():
    time.sleep(120)
    while not ST.get("loaded"):
        try:
            with LOCK: load()
        except Exception:
            log.exception("xbase load"); time.sleep(60)
    while True:
        now = time.time()
        try:
            with LOCK:
                mark(now)
        except Exception:
            log.exception("xbase mark")
        for name, fn, every in SRC:
            if now - ST["last"].get(name, 0) < every:
                continue
            try:
                fn(now)                                # без блокировки: страница не ждёт сетевых запросов
                ST["err"].pop(name, None)
            except Exception as e:
                ST["err"][name] = str(e)[:150]
                if not isinstance(e, RuntimeError):
                    log.warning("xbase %s: %s", name, e)
            ST["last"][name] = int(now)
        try:
            with LOCK: save()
        except Exception:
            log.exception("xbase save")
        time.sleep(TICK)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/base")
def base_page():
    if not ok(): return "forbidden", 403
    if not ST.get("loaded"): return "ещё загружается"
    rows = xpaper.q("SELECT id, t, kind, sub, sym, info, p0, m, done FROM base_ev ORDER BY seen DESC LIMIT %s",
                    (min(500, int(request.args.get("n", 100))),), fetch=True) or []
    ev = [{"id": r[0], "время": lt(r[1]), "тип": r[2], "вид": r[3], "монета": r[4], "инфо": json.loads(r[5] or "{}"),
           "p0": r[6], "отметки": json.loads(r[7] or "{}"), "готово": r[8]} for r in rows]
    return jsonify({"версия": VERSION, "события": ev, "по_типам": table(int(request.args.get("days", 180))),
                    "ошибки": ST.get("err"), "счётчики": ST.get("cnt")})

@mm.app.route("/base/odds")
def base_odds_page():
    if not ok(): return "forbidden", 403
    return jsonify(odds_report(int(request.args.get("days", 30))))

@mm.app.route("/base/brief")
def base_brief():
    if not ok(): return "forbidden", 403
    try:
        txt = brief() if ST.get("loaded") else "ещё загружается"
    except RuntimeError:                               # словарь меняется во время чтения — повторю
        time.sleep(1); txt = brief()
    if request.args.get("tg") == "1": mm.tg("🗂 База событий: " + txt[:3500])
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
