# xedge.py — ОЦЕНЩИК ИСХОДОВ Polymarket (29.11). НИЧЕГО НЕ ТОРГУЕТ.
#   Один инструмент вместо разрозненных: для каждого рынка Polymarket, который закроется в ближайшие XED_HOURS (10) ч,
#   считаю независимую вероятность исхода из лучших внешних источников и сравниваю с ценой Polymarket.
#   Источники вероятности (кто точнее рынка — покажет счёт, а не обещание):
#     · Pinnacle — самый точный букмекер мира (коэффициенты из The Odds API, собирает xbase, маржа снята);
#     · Kalshi — второй крупный рынок прогнозов США (бесплатно, без лимита): середина стакана, если спред ≤ XED_KS_SPR (6¢),
#       по всем исходам события, маржа снята; сопоставление по кодам команд и дате (nba-mia-cle-2026-11-29 ↔ KXNBAGAME-26NOV29MIACLE);
#     · консенсус — среднее Pinnacle и Kalshi, где есть оба.
#   Крипта «вверх/вниз» (5 и 15 мин) — модуль xpm5, его итог показываю здесь же отдельной строкой.
#   Тень: каждый рынок на победителя с ликвидностью ≥ XED_MIN_LIQ ($5000) — последняя цена и оценки перед стартом, потом исход.
#   Счёт (/edge/brief) по каждому источнику: как часто его фаворит выигрывает, точность (Brier, меньше — лучше) против цены рынка,
#   и бумажная ставка «купить по ask, если источник выше ask на ≥ порога после комиссии» — сколько дала бы на $1.
#   Сигнал (бумага, $XED_USD) — когда источник выше ask на ≥ XED_MARG (4 п.п.) после комиссии, до старта матча.
#   v2: + УМНЫЕ ДЕНЬГИ — лучшие спортивные трейдеры Polymarket (лидерборд, без маркетмейкеров): сколько их $ на каждом исходе
#       (держатели рынка, /v2/holders) за ≤ 3 ч до старта; счёт «их сторона угадана», ставка «за ними» при доле ≥ 60/70/80%.
#       + Pinnacle по футболу из API-Football (API_FOOTBALL_KEY): все лиги, без лимита The Odds API, раз в 2 ч → base_odds.
#   v2.3: алерты в Telegram (XED_TG=1): новый сигнал — сразу, один раз на рынок и источник; счёт — раз в день в 9:00 Франкфурта.
#   Страницы (?t=STATS_TOKEN): /edge/brief — коротко, /edge — JSON, /edge/signals — открытые сигналы. XED_ON=0 — выкл.
import os, re, sys, time, json, math, threading, logging, datetime as dt
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xedge v2.6 · 04.12"
ONLY_RULE = env("XED_ONLY_RULE", "1") == "1"            # (04.12) только правило v2: Pinnacle, Kalshi, API-Football не опрашиваю
TG_ONLY_RULE = True                                      # в Telegram — только правило v2
BET = float(env("XED_BET", "5"))                         # ставка для подсчёта, $
ON = env("XED_ON", "1") == "1"
EVERY = max(120.0, float(env("XED_EVERY_S", "300")))
HOURS = float(env("XED_HOURS", "10"))
MIN_LIQ = float(env("XED_MIN_LIQ", "5000"))
MARG = float(env("XED_MARG", "0.04"))
USD = float(env("XED_USD", "10"))
KS_SPR = float(env("XED_KS_SPR", "0.06"))
SKIP_LEAGUES = [w.strip().lower() for w in env("XED_SKIP_LEAGUES", "nhl").split(",") if w.strip()]
KS_SERIES = [s.strip() for s in env("XED_KS_SERIES",
    "KXNBAGAME,KXNFLGAME,KXNCAAFGAME,KXNCAAMBGAME,KXNCAAWBGAME,KXEPLGAME,KXLALIGAGAME,KXSERIEAGAME,KXBUNDESLIGAGAME,"
    "KXLIGUE1GAME,KXUCLGAME,KXUELGAME,KXUECLGAME,KXEFLCHAMPIONSHIPGAME,KXEREDIVISIEGAME,KXLIGAPORTUGALGAME,KXMLSGAME,KXLIGAMXGAME,"
    "KXATPMATCH,KXWTAMATCH,KXKHLGAME,KXSHLGAME,KXEUROLEAGUEGAME,KXNBLGAME,KXBBSERIEAGAME,KXBELGIANPLGAME,KXSUPERLIGGAME").split(",") if s.strip()]
SM_EVERY = float(env("XED_SM_EVERY_S", "900"))          # умные деньги: опрос держателей, не чаще
SM_HOURS = float(env("XED_SM_HOURS", "3"))              # только рынки со стартом в ближайшие 3 ч (позиции уже набраны)
SM_MIN = float(env("XED_SM_MIN", "1000"))               # сколько $ лучших трейдеров на рынке нужно для оценки
SM_SHARE = float(env("XED_SM_SHARE", "0.70"))           # сигнал: ≥ 70% денег лучших — на одной стороне
APIF_EVERY = float(env("XED_APIF_EVERY_S", "7200"))     # Pinnacle по футболу из API-Football
APIF_BOOK = env("XED_APIF_BOOK", "4")                   # id букмекера Pinnacle в API-Football
SOCCER = {"epl", "lal", "ucl", "uel", "uecl", "bun", "fl1", "sea", "bra", "mls", "unl", "ere", "por", "efl", "tur", "arg", "mex", "jap",
          "kor", "sau", "aus", "isp", "ukr1", "bel", "sco", "den", "nor", "swe", "sui", "aut", "gre", "pol", "cze", "chi", "col"}
TG_ON = env("XED_TG", "1") == "1"                      # алерты в Telegram: новый сигнал — сразу, счёт — раз в день
TG_HOUR_UTC = int(env("XED_TG_HOUR_UTC", "8"))          # 8 UTC = 9:00 Франкфурт
def is_soccer(slug, q):
    """Футбол: лига из списка ИЛИ формулировка «Will X win on …» / «… end in a draw» (так на Polymarket бывает только футбол)."""
    ql = (q or "").lower()
    return (slug or "").split("-")[0] in SOCCER or (ql.startswith("will ") and (" win on " in ql or "end in a draw" in ql))
GAMMA = "https://gamma-api.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
APIF = "https://v3.football.api-sports.io"
KAL = "https://api.elections.kalshi.com/trade-api/v2"
MON = {m: i for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}
log = logging.getLogger("xedge")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
L = {"stat": {}, "sig": {}, "sharp": {}, "sharp_t": 0, "sm": {}, "sm_t": 0, "apif_t": 0, "apif": {}}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))           # время Франкфурта (зимнее, UTC+1)

def ts(s):
    if not s: return None
    s = str(s).replace("Z", "+00:00").replace(" ", "T", 1)
    if len(s) >= 3 and s[-3] in "+-" and ":" not in s[-3:]: s += ":00"
    try: return dt.datetime.fromisoformat(s).timestamp()
    except ValueError: return None

# ---------- база ----------
SQL = """CREATE TABLE IF NOT EXISTS edge_sh(id TEXT PRIMARY KEY, t BIGINT, gs BIGINT, q TEXT, slug TEXT, liq REAL,
         bid REAL, ask REAL, rate REAL, p_pin REAL, p_ks REAL, ks_spr REAL, win SMALLINT, res_t BIGINT)"""
def init():
    xpaper.q(SQL)
    xpaper.q("CREATE INDEX IF NOT EXISTS edge_sh_open ON edge_sh(gs) WHERE win IS NULL")
    xpaper.q("ALTER TABLE edge_sh ADD COLUMN IF NOT EXISTS sm0 REAL")
    xpaper.q("ALTER TABLE edge_sh ADD COLUMN IF NOT EXISTS sm1 REAL")
    xpaper.q("ALTER TABLE edge_sh ADD COLUMN IF NOT EXISTS smn INT")
    xpaper.q("ALTER TABLE edge_sh ADD COLUMN IF NOT EXISTS smw REAL")

# ---------- Kalshi ----------
def ks_px(m):
    def f(k1, k2):
        v = m.get(k1)
        if v not in (None, ""): return float(v)
        v = m.get(k2)
        return float(v) / 100 if v not in (None, "") else None
    return f("yes_bid_dollars", "yes_bid"), f("yes_ask_dollars", "yes_ask")

def kalshi_games():
    """Открытые события Kalshi по сериям: дата, коды и вероятности исходов (середина стакана, маржа снята)."""
    out, errs = [], []
    for ser in KS_SERIES:
        cur = None
        for _ in range(5):
            p = {"series_ticker": ser, "status": "open", "with_nested_markets": "true", "limit": 200}
            if cur: p["cursor"] = cur
            try:
                d = S.get(KAL + "/events", params=p, timeout=25).json()
            except Exception as e:
                errs.append(ser); break
            for ev in d.get("events") or []:
                tk = ev.get("event_ticker", "")
                m = re.search(r"-(\d{2})([A-Z]{3})(\d{2})([A-Z0-9]*)$", tk)
                if not m or m.group(2) not in MON: continue
                day = dt.date(2000 + int(m.group(1)), MON[m.group(2)], int(m.group(3)))
                legs = []
                for mk in ev.get("markets") or []:
                    b, a = ks_px(mk)
                    code = mk.get("ticker", "").rsplit("-", 1)[-1]
                    if b is None or a is None or a <= 0: continue
                    legs.append({"code": code, "name": mk.get("yes_sub_title") or "", "bid": b, "ask": a})
                if len(legs) < 2: continue
                mids = [(x["bid"] + x["ask"]) / 2 for x in legs]
                s = sum(mids)
                spr = max(x["ask"] - x["bid"] for x in legs)
                if s <= 0: continue
                for x, mm_ in zip(legs, mids): x["p"] = mm_ / s
                out.append({"day": day, "codes": m.group(4), "legs": legs, "spr": spr, "ser": ser, "title": ev.get("title", "")})
            cur = d.get("cursor")
            if not cur: break
        time.sleep(0.15)
    return out, errs

STOP = {"fc", "sk", "cf", "afc", "the", "club", "de", "sc", "ac", "cd", "fk", "if", "bk", "vs", "will", "win", "on", "end",
        "in", "a", "draw", "ud", "sv", "us", "as", "rc", "state", "university", "st"}
def toks(s):
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).split() if w not in STOP and not w.isdigit()]

GEN = {"city", "united", "town", "county", "athletic", "sporting", "real", "club", "cf", "fc", "afc", "sc", "ac", "de", "the"}
def ntoks(s):
    return {w for w in toks(s) if w not in GEN and len(w) >= 3}

def ks_match(slug, q, outs, gs, games, pair=None):
    """Вероятность исхода №0 рынка Polymarket по Kalshi и спред Kalshi; None — не нашёл.
    США (НБА, НХЛ, НФЛ, NCAA): по кодам команд из адреса рынка. Футбол («Will X win», ничья): матч Kalshi должен совпасть
    по ОБЕИМ командам (их названия — из вопроса о ничьей), иначе пропуск."""
    parts = (slug or "").split("-")
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})$", slug or "")
    if not m: return None
    day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    codes = [c.upper() for c in parts[1:-3]] if len(parts) >= 6 else []
    ql = (q or "").lower()
    soccer = ql.startswith("will")
    for g in games:
        if abs((g["day"] - day).days) > 1: continue
        lc = {x["code"]: x for x in g["legs"]}
        if not soccer:
            if len(codes) == 2 and all(c in lc for c in codes) and "TIE" not in lc:
                return lc[codes[0]]["p"], g["spr"]
            continue
        if not pair or "TIE" not in lc: continue
        legs = [x for x in g["legs"] if x["code"] != "TIE"]
        if len(legs) != 2: continue
        A, B = ntoks(pair[0]), ntoks(pair[1])
        la, lb = ntoks(legs[0]["name"]), ntoks(legs[1]["name"])
        if (A & la and B & lb):
            ka, kb = legs[0], legs[1]
        elif (A & lb and B & la):
            ka, kb = legs[1], legs[0]
        else:
            continue
        if "draw" in ql:
            return lc["TIE"]["p"], g["spr"]
        qt = ntoks(q)
        ia, ib = bool(qt & A), bool(qt & B)
        if ia == ib: return None
        return (ka if ia else kb)["p"], g["spr"]
    return None

# ---------- Pinnacle (из базы xbase) ----------
def pin_rows(now):
    rows = xpaper.q("""SELECT t, sport, eid, ct, home, away, ph, pa, pd, nb, pin FROM base_odds
                       WHERE ct > %s AND ct < %s ORDER BY t""", (int(now - 6 * 3600), int(now + 14 * 3600)), fetch=True) or []
    by = {}
    for r in rows:
        by[r[2]] = r                                       # последний снимок по событию
    return list(by.values())

def pin_match(q, gs, rows, pair=None):
    """Вероятность исхода №0 по Pinnacle. Футбол («Will X win», ничья): событие должно совпасть по ОБЕИМ командам
    (их названия — из вопроса о ничьей); США — обе команды из вопроса «A vs. B» по отличительным словам."""
    if not gs: return None
    ql = (q or "").lower()
    soccer = ql.startswith("will")
    for r in rows:
        if abs(r[3] - gs) > 3 * 3600 or not r[10]: continue
        pin = json.loads(r[10])
        H, A = ntoks(r[4]), ntoks(r[5])
        if not H or not A: continue
        if soccer:
            if not pair: continue
            P0, P1 = ntoks(pair[0]), ntoks(pair[1])
            if P0 & H and P1 & A: m0, m1 = r[4], r[5]
            elif P0 & A and P1 & H: m0, m1 = r[5], r[4]
            else: continue
            if "draw" in ql: return pin.get("Draw")
            qt = ntoks(q); i0, i1 = bool(qt & P0), bool(qt & P1)
            if i0 == i1: return None
            return pin.get(m0 if i0 else m1)
        if (pin.get("Draw") or 0) > 0.02: continue
        parts = re.split(r"\s+vs\.?\s+", re.sub(r"^[^:]*:\s*", "", q or ""), maxsplit=1)
        if len(parts) != 2: continue
        T0, T1 = ntoks(parts[0]), ntoks(parts[1])
        if T0 & H and T1 & A: return pin.get(r[4])
        if T0 & A and T1 & H: return pin.get(r[5])
    return None

# ---------- проход ----------
def pm_moneylines(now):
    f = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
    cur, out = None, []
    for _ in range(40):
        p = {"closed": "false", "active": "true", "limit": 500, "sports_market_types": "moneyline",
             "end_date_min": f(now), "end_date_max": f(now + (HOURS + 4) * 3600)}
        if cur: p["after_cursor"] = cur
        d = S.get(GAMMA + "/markets/keyset", params=p, timeout=40).json()
        ms = d.get("markets") or []
        for m in ms:
            try:
                gs = ts(m.get("gameStartTime")) or (ts(m.get("endDate")) or 0) - 3 * 3600
                bid, ask = float(m.get("bestBid") or 0), float(m.get("bestAsk") or 0)
                liq = float(m.get("liquidityNum") or 0)
                outs = json.loads(m.get("outcomes") or "[]")
            except (TypeError, ValueError):
                continue
            if not (now < gs < now + HOURS * 3600) or liq < MIN_LIQ or not (0 < bid < ask < 1) or len(outs) != 2:
                continue
            fs = m.get("feeSchedule") or {}
            ev = m.get("events") or [{}]
            out.append({"id": str(m["id"]), "cid": m.get("conditionId"), "q": m.get("question", ""), "slug": ev[0].get("slug") or m.get("slug", ""), "gs": int(gs),
                        "bid": bid, "ask": ask, "liq": liq, "outs": outs,
                        "rate": float(fs.get("rate") or 0) if m.get("feesEnabled", True) else 0.0})
        cur = d.get("next_cursor")
        if not cur or not ms: break
    return out

def edge_of(p, bid, ask, rate):
    """Лучшая сторона по источнику: (сторона, перевес после комиссии, цена покупки)."""
    e0 = p - ask - rate * ask * (1 - ask)
    p1 = 1 - bid
    e1 = (1 - p) - p1 - rate * p1 * (1 - p1)
    return (0, e0, ask) if e0 >= e1 else (1, e1, p1)

# ---------- умные деньги: лучшие спортивные трейдеры Polymarket ----------
def load_sharp(now):
    """Лидерборд Polymarket по спорту (прибыль за месяц и за всё время). Маркетмейкеров отсекаю: прибыль < 1% оборота."""
    out = {}
    for per in ("MONTH", "ALL"):
        cur = None
        for _ in range(3):
            p = {"time_period": per, "category": "SPORTS", "sort_by": "PNL", "limit": 100}
            if cur: p["cursor"] = cur
            d = S.get(DATA + "/leaderboard", params=p, timeout=30).json()
            for r in d.get("data") or []:
                w = (r.get("user_id") or "").lower()
                pnl, vol = float(r.get("pnl") or 0), float(r.get("volume") or 0)
                if w and pnl > 0 and vol > 0 and pnl / vol >= 0.01:
                    x = out.setdefault(w, {"pnl": 0.0, "vol": 0.0, "name": r.get("user_name", "")[:30]})
                    if pnl > x["pnl"]: x.update(pnl=pnl, vol=vol)
            cur = (d.get("pagination") or {}).get("next_cursor")
            if not cur: break
    if len(out) >= 20:
        L["sharp"] = out; L["sharp_t"] = int(now)

def smart_money(cid):
    """$ лучших трейдеров на каждом исходе рынка (по текущей цене) и сколько их."""
    d = S.get(DATA + "/holders", params={"condition": cid, "limit": 100, "include_pnl": "true"}, timeout=25).json()
    usd, n, top = [0.0, 0.0], 0, [0.0, 0.0]
    sh = L.get("sharp") or {}
    for tok in d.get("data") or []:
        for h in tok.get("holders") or []:
            if (h.get("proxy_wallet") or "").lower() in sh:
                i = int(h.get("outcome_index") or 0)
                if i in (0, 1):
                    v = float(h.get("current_value") or float(h.get("amount") or 0) * float(h.get("current_price") or 0))
                    usd[i] += v; n += 1; top[i] = max(top[i], v)
    side = 0 if usd[0] >= usd[1] else 1
    whale = top[side] / usd[side] if usd[side] > 0 else None     # (v2.2) доля крупнейшего кошелька на их стороне
    return usd[0], usd[1], n, whale

# ---------- Pinnacle по футболу из API-Football (платный ключ API_FOOTBALL_KEY) ----------
def apif_get(path, params):
    r = S.get(APIF + path, params=params, headers={"x-apisports-key": env("API_FOOTBALL_KEY")}, timeout=30)
    d = r.json()
    if d.get("errors"):
        raise RuntimeError(f"API-Football {path}: {str(d['errors'])[:120]}")
    return d

def apif_pinnacle(now):
    """Матчи на сегодня и завтра + коэффициенты Pinnacle «победа/ничья/победа» → таблица base_odds (её читает и xbase)."""
    if not env("API_FOOTBALL_KEY"):
        L["apif"] = {"ошибка": "нет API_FOOTBALL_KEY"}; return
    rows, n_fx, n_odds, book = [], 0, 0, None
    for k in (0, 1):
        day = time.strftime("%Y-%m-%d", time.gmtime(now + k * 86400))
        fx = {}
        for f in apif_get("/fixtures", {"date": day}).get("response") or []:
            t0 = (f.get("fixture") or {}).get("timestamp") or 0
            if now - 1800 < t0 < now + 30 * 3600:
                fx[f["fixture"]["id"]] = (t0, f["teams"]["home"]["name"], f["teams"]["away"]["name"], (f.get("league") or {}).get("name", ""))
        n_fx += len(fx)
        page, total = 1, 1
        while page <= total and page <= 40:
            d = apif_get("/odds", {"date": day, "bookmaker": APIF_BOOK, "bet": 1, "page": page})
            total = int((d.get("paging") or {}).get("total") or 1)
            for o in d.get("response") or []:
                fid = (o.get("fixture") or {}).get("id")
                if fid not in fx: continue
                for bk in o.get("bookmakers") or []:
                    book = bk.get("name")
                    for bet in bk.get("bets") or []:
                        v = {x["value"]: float(x["odd"]) for x in bet.get("values") or [] if float(x.get("odd") or 0) > 1}
                        if not all(k_ in v for k_ in ("Home", "Draw", "Away")): continue
                        inv = {k_: 1 / v[k_] for k_ in ("Home", "Draw", "Away")}; s_ = sum(inv.values())
                        t0, hm, aw, lg = fx[fid]
                        ph, pdr, pa = inv["Home"] / s_, inv["Draw"] / s_, inv["Away"] / s_
                        rows.append((f"apif{fid}:{int(now)}", int(now), "apif:" + lg[:40], f"apif{fid}", int(t0), hm, aw, ph, pa, pdr, 1,
                                     json.dumps({hm: ph, aw: pa, "Draw": pdr})))
                        n_odds += 1
            page += 1
            time.sleep(0.2)
    if book and "pinnacle" not in book.lower():
        L["apif"] = {"ошибка": f"букмекер {APIF_BOOK} в API-Football — {book}, не Pinnacle; поправьте XED_APIF_BOOK"}; return
    if rows:
        conn = xpaper.psycopg2.connect(mm.DB_URL, connect_timeout=20)
        try:
            with conn, conn.cursor() as cur:
                cur.executemany("INSERT INTO base_odds VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", rows)
        finally:
            conn.close()
    L["apif"] = {"t": int(now), "матчей": n_fx, "с_Pinnacle": n_odds, "букмекер": book}

def step(now):
    if now - L.get("sharp_t", 0) > 6 * 3600:
        try: load_sharp(now)
        except Exception as e: L["stat"]["ошибка_лидерборда"] = str(e)[:100]
    if not ONLY_RULE and now - L.get("apif_t", 0) > APIF_EVERY:
        L["apif_t"] = int(now)
        try: apif_pinnacle(now)
        except Exception as e: L["apif"] = {"ошибка": str(e)[:150]}
    games, kerr = kalshi_games() if not ONLY_RULE else ([], [])
    pins = pin_rows(now) if not ONLY_RULE else []
    ms = [m for m in pm_moneylines(now) if m["slug"].split("-")[0].lower() not in SKIP_LEAGUES]   # (06.12) НХЛ выключена совсем
    rows, sig, n_pin, n_ks = [], {}, 0, 0
    pairs = {}
    for m in ms:                                       # футбол: названия обеих команд из вопроса о ничьей
        mm_ = re.match(r"Will (.+?) vs\.? (.+?) end in a draw", m["q"])
        if mm_: pairs[m["slug"]] = (mm_.group(1), mm_.group(2))
    do_sm = now - L.get("sm_t", 0) >= SM_EVERY and L.get("sharp")
    if do_sm: L["sm_t"] = int(now)
    n_sm = 0
    for m in ms:
        if do_sm and m.get("cid") and m["gs"] - now <= SM_HOURS * 3600 and m["liq"] >= 2 * MIN_LIQ:
            try:
                L["sm"][m["id"]] = smart_money(m["cid"]); n_sm += 1
                time.sleep(0.05)
            except Exception:
                pass
        pp = pin_match(m["q"], m["gs"], pins, pairs.get(m["slug"]))
        kk = ks_match(m["slug"], m["q"], m["outs"], m["gs"], games, pairs.get(m["slug"]))
        pk, kspr = (kk if kk else (None, None))
        n_pin += pp is not None; n_ks += pk is not None
        s0, s1, sn, sw = (list(L["sm"].get(m["id"], (None, None, None, None))) + [None])[:4]
        rows.append((m["id"], int(now), m["gs"], m["q"][:120], m["slug"][:80], m["liq"], m["bid"], m["ask"], m["rate"], pp, pk, kspr, s0, s1, sn, sw))
        if s0 is not None and s0 + s1 >= SM_MIN:
            sh = s0 / (s0 + s1); side = 0 if sh >= 0.5 else 1; share = max(sh, 1 - sh)
            px = m["ask"] if side == 0 else 1 - m["bid"]
            if px < 0.5 and not is_soccer(m["slug"], m["q"]) and (sw is None or sw < 0.7):
                sig[f"{m['id']}:правило"] = {"q": m["q"][:90], "исход": m["outs"][side], "источник": "правило v2",
                                           "доля_%": round(share * 100), "сумма_$": round(s0 + s1), "кошельков": sn,
                                           "кит": sw, "лига": m["slug"].split("-")[0],
                                           "цена": round(px, 3), "старт": lt(m["gs"]), "ликв": round(m["liq"]), "перевес_пп": 0}
            if share >= SM_SHARE and px <= 0.85 and (s0 + s1) >= 3 * SM_MIN and (sn or 0) >= 4:
                sig[f"{m['id']}:умные"] = {"q": m["q"][:90], "исход": m["outs"][side], "источник": "умные деньги",
                                         "доля_%": round(share * 100), "сумма_$": round(s0 + s1), "кошельков": sn,
                                         "кит": sw, "лига": m["slug"].split("-")[0],
                                         "цена": round(px, 3), "старт": lt(m["gs"]), "ликв": round(m["liq"]), "перевес_пп": 0}
        srcs = {} if ONLY_RULE else {"Pinnacle": pp, "Kalshi": pk if (pk is not None and kspr <= KS_SPR) else None}
        if srcs.get("Pinnacle") is not None and srcs.get("Kalshi") is not None:   # (05.12) при «только правило v2» srcs пуст — раньше падало
            srcs["консенсус"] = (srcs["Pinnacle"] + srcs["Kalshi"]) / 2
        for name, p in srcs.items():
            if p is None: continue
            side, e, px = edge_of(p, m["bid"], m["ask"], m["rate"])
            if e >= MARG:
                sig[f"{m['id']}:{name}"] = {"q": m["q"][:90], "исход": m["outs"][side], "источник": name, "вероятность": round(p if side == 0 else 1 - p, 3),
                                           "цена": round(px, 3), "перевес_пп": round(e * 100, 1), "старт": lt(m["gs"]), "ликв": round(m["liq"])}
    if rows:
        import psycopg2.extras
        conn = xpaper.psycopg2.connect(mm.DB_URL, connect_timeout=20)
        try:
            with conn, conn.cursor() as cur:
                psycopg2.extras.execute_values(cur, """INSERT INTO edge_sh(id, t, gs, q, slug, liq, bid, ask, rate, p_pin, p_ks, ks_spr, sm0, sm1, smn, smw) VALUES %s
                    ON CONFLICT (id) DO UPDATE SET t=EXCLUDED.t, gs=EXCLUDED.gs, liq=EXCLUDED.liq, bid=EXCLUDED.bid, ask=EXCLUDED.ask,
                    p_pin=EXCLUDED.p_pin, p_ks=COALESCE(EXCLUDED.p_ks, edge_sh.p_ks),
                    sm0=COALESCE(EXCLUDED.sm0, edge_sh.sm0), sm1=COALESCE(EXCLUDED.sm1, edge_sh.sm1), smn=COALESCE(EXCLUDED.smn, edge_sh.smn),
                    smw=COALESCE(EXCLUDED.smw, edge_sh.smw),
                    ks_spr=COALESCE(EXCLUDED.ks_spr, edge_sh.ks_spr) WHERE edge_sh.win IS NULL""", rows, page_size=500)
        finally:
            conn.close()
    if TG_ON:
        try: tg_alerts(sig, now)
        except Exception: log.exception("xedge tg")
    L["sig"] = sig
    L["stat"] = {"t": int(now), "рынков": len(ms), "с_Pinnacle": n_pin, "с_Kalshi": n_ks, "событий_Kalshi": len(games),
                 "ошибки_Kalshi": kerr[:5], "снимков_Pinnacle": len(pins), "умные_опрошено": n_sm,
                 "лучших_трейдеров": len(L.get("sharp") or {})}
    L["sm"] = {k: v for k, v in L["sm"].items() if k in {m["id"] for m in ms}}

def verdict(s):
    """Итог для человека: ставить или нет — по тому, что показал счёт на истории (2845 ставок) и вживую."""
    side = f"«{s['исход']}»" + (f" в рынке «{s['q'][:60]}»" if s["исход"] in ("Yes", "No") else "")
    if s["источник"] not in ("умные деньги", "правило v2"):
        return f"❌ НЕ СТАВИТЬ — {s['источник']} на счёте не точнее рынка"
    if is_soccer(s.get("лига", ""), s.get("q", "")):
        return "❌ НЕ СТАВИТЬ — футбол: за умными деньгами в истории −12%"
    if str(s.get("лига", "")).lower().startswith("nhl"):            # (05.12) история 2845 ставок: НХЛ в правиле v2 −17% (n=57, обе половины в минусе)
        return "❌ НЕ СТАВИТЬ — НХЛ: по правилу v2 в истории −17% (обе половины в минусе)"
    if s.get("кит") is not None and s["кит"] >= 0.7:
        return "❌ НЕ СТАВИТЬ — почти все деньги одного кошелька (в истории −8%)"
    if s["цена"] > 0.85:
        return "❌ НЕ СТАВИТЬ — цена выше 85¢, выигрыш мал"
    lim = min(0.99, s["цена"] + 0.01)
    if s["исход"] in ("Yes", "No"):
        what = "НА «ДА» (Yes)" if s["исход"] == "Yes" else "НА «НЕТ» (No)"
    else:
        what = f"НА «{s['исход']}»"
    return (f"✅ СТАВЬ {what} — по цене не выше {lim * 100:.0f}¢; у букмекера — только при коэффициенте "
            f"не ниже {1 / lim:.2f}")

def tg_alerts(sig, now):
    """Новый сигнал → одно сообщение на рынок (повторно — нет), в конце каждого — СТАВИТЬ / НЕ СТАВИТЬ."""
    sent = L.setdefault("tg_sent", {})
    for k in [k for k, t in sent.items() if now - t > 3 * 86400]:
        sent.pop(k, None)
    by_m = {}
    for k, s in sig.items():
        mid = k.split(":")[0]
        if mid in sent: continue
        cur = by_m.get(mid)
        rank = {"правило v2": 0, "умные деньги": 1}.get(s["источник"], 2)
        if cur is None or rank < cur[0]:
            by_m[mid] = (rank, s)
    if not by_m:
        return
    blocks = []
    for mid, (_, s) in list(by_m.items()):
        sent[mid] = int(now)
        v = verdict(s)
        if not v.startswith("✅"):                      # (v2.5) в Telegram — только сигналы, куда ставить
            continue
        if TG_ONLY_RULE and s["источник"] != "правило v2":   # (04.12) «умные деньги ≥60%» на счёте −1,4% — не шлём
            continue
        if s["источник"] in ("умные деньги", "правило v2"):
            head = (f"{s['q']}\nУмные деньги: {s['доля_%']}% из ${s['сумма_$']:,} ({s['кошельков']} кошельков) на «{s['исход']}», "
                    f"цена {s['цена'] * 100:.0f}¢, старт {s['старт']}")
        else:
            head = (f"{s['q']}\n{s['источник']}: «{s['исход']}» {s['вероятность'] * 100:.0f}% против цены {s['цена'] * 100:.0f}¢, старт {s['старт']}")
        blocks.append(head + "\n" + v)
    for i in range(0, len(blocks), 6):
        mm.tg("🎯 СТАВКА-СПОРТ · правило v2 · вручную (время Франкфурта):\n\n" + "\n\n".join(blocks[i:i + 6]))

def tg_daily(now):
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    if L.get("tg_day") == day or time.gmtime(now).tm_hour != TG_HOUR_UTC:
        return
    L["tg_day"] = day
    sc = score()
    d = sc.get("умные деньги") or {}
    if ONLY_RULE:
        v = d.get("правило_v2")
        if v:
            mm.tg(f"🎯 СТАВКА-СПОРТ · правило v2 · счёт: {v['ставок']} ставок, угадано {v['угадано_%']}%, на $1 {v['на_$1_%']:+}% "
                  f"(ДИ {v['ДИ95_%'][0]}…{v['ДИ95_%'][1]}). По ${BET:g} на ставку: поставлено ${v['ставок'] * BET:.0f}, "
                  f"итог {v['ставок'] * BET * v['на_$1_%'] / 100:+.2f}$")
        return
    t = f"🎯 Polymarket — счёт за всё время ({sc.get('рынков_с_исходом', 0)} рынков с исходом):"
    for k, lab in (("ставка_за_ними_доля≥60%", "умные деньги ≥60%"), ("ставка_за_ними_доля≥70%", "умные деньги ≥70%"),
                   ("правило_v2", "правило v2"), ("контроль_аутсайдер", "контроль: любой аутсайдер")):
        v = d.get(k)
        if v:
            t += f"\n• {lab}: {v['ставок']} ставок, угадано {v['угадано_%']}%, на $1 {v['на_$1_%']:+}% (ДИ {v['ДИ95_%'][0]}…{v['ДИ95_%'][1]})"
    for name in ("Pinnacle", "Kalshi"):
        v = sc.get(name)
        if v:
            t += f"\n• {name}: точность {v['Brier']} против рынка {v['Brier_рынка_на_тех_же']} ({v['рынков']} рынков)"
    v = d.get("ставка_за_ними_доля≥60%")
    if v and v["ставок"] >= 150:
        t += ("\n✅ Умные деньги: нижняя граница ДИ выше нуля — можно делать ставки" if v["ДИ95_%"][0] > 0
              else "\n⏳ Умные деньги: нижняя граница ДИ пока ниже нуля — копим")
    mm.tg(t)

def resolve(now):
    ids = [r[0] for r in xpaper.q("SELECT id FROM edge_sh WHERE win IS NULL AND gs < %s ORDER BY gs LIMIT 1500",
                                    (int(now) - 2 * 3600,), fetch=True) or []]
    upd = []
    for i in range(0, len(ids), 50):
        part = ids[i:i + 50]
        try:
            d = S.get(GAMMA + "/markets", params=[("id", x) for x in part] + [("closed", "true"), ("limit", 100)], timeout=40).json()
        except Exception:
            continue
        for m in d if isinstance(d, list) else []:
            try: op = [float(x) for x in json.loads(m.get("outcomePrices") or "[]")]
            except ValueError: continue
            w = 0 if op == [1.0, 0.0] else 1 if op == [0.0, 1.0] else -1 if len(op) == 2 and abs(op[0] - 0.5) < 0.01 else None
            if w is not None: upd.append((w, int(now), str(m.get("id"))))
    if upd:
        conn = xpaper.psycopg2.connect(mm.DB_URL, connect_timeout=20)
        try:
            with conn, conn.cursor() as cur:
                cur.executemany("UPDATE edge_sh SET win = %s, res_t = %s WHERE id = %s", upd)
        finally:
            conn.close()
    xpaper.q("UPDATE edge_sh SET win = -2 WHERE win IS NULL AND gs < %s", (int(now) - 5 * 86400,))

# ---------- счёт ----------
def score(days=60):
    rows = xpaper.q("""SELECT bid, ask, rate, p_pin, p_ks, ks_spr, win, liq, sm0, sm1, slug, smw, q FROM edge_sh WHERE win IN (0, 1) AND t > %s""",
                    (int(time.time() - days * 86400),), fetch=True) or []
    srcs = {"рынок Polymarket": lambda r: (r[0] + r[1]) / 2, "Pinnacle": lambda r: r[3],
            "Kalshi": lambda r: r[4] if (r[4] is not None and (r[5] or 1) <= KS_SPR) else None,
            "консенсус": lambda r: (r[3] + r[4]) / 2 if (r[3] is not None and r[4] is not None and (r[5] or 1) <= KS_SPR) else None}
    out = {"рынков_с_исходом": len(rows)}
    for name, f in srcs.items():
        sub = [(f(r), r) for r in rows if f(r) is not None]
        if not sub: continue
        y = lambda r: 1.0 if r[6] == 0 else 0.0
        fav = sum(1 for p, r in sub if (p > 0.5) == (r[6] == 0)) / len(sub)
        bri = sum((p - y(r)) ** 2 for p, r in sub) / len(sub)
        bri_m = sum(((r[0] + r[1]) / 2 - y(r)) ** 2 for p, r in sub) / len(sub)
        d = {"рынков": len(sub), "фаворит_угадан_%": round(fav * 100, 1), "Brier": round(bri, 4), "Brier_рынка_на_тех_же": round(bri_m, 4)}
        if name != "рынок Polymarket":
            for thr in (0.02, 0.04, 0.06):
                rs = []
                for p, r in sub:
                    side, e, px = edge_of(p, r[0], r[1], r[2])
                    if e >= thr:
                        won = (r[6] == side)
                        rs.append((1.0 if won else 0.0) / (px * (1 + r[2] * (1 - px))) - 1)
                if rs:
                    mu = sum(rs) / len(rs); sd = (sum((x - mu) ** 2 for x in rs) / max(1, len(rs) - 1)) ** 0.5
                    se = sd / len(rs) ** 0.5
                    d[f"ставка_перевес≥{int(thr * 100)}пп"] = {"ставок": len(rs), "угадано_%": round(sum(x > 0 for x in rs) / len(rs) * 100, 1),
                                                              "на_$1_%": round(mu * 100, 1), "ДИ95_%": [round((mu - 1.96 * se) * 100, 1), round((mu + 1.96 * se) * 100, 1)]}
        out[name] = d
    # умные деньги: сторона, где больше $ лучших трейдеров
    sm = [r for r in rows if r[8] is not None and (r[8] + r[9]) >= SM_MIN]
    if sm:
        d = {"рынков": len(sm)}
        hit = sum(1 for r in sm if (r[8] >= r[9]) == (r[6] == 0)) / len(sm)
        fav = sum(1 for r in sm if ((r[0] + r[1]) / 2 >= 0.5) == (r[6] == 0)) / len(sm)
        d.update({"их_сторона_угадана_%": round(hit * 100, 1), "фаворит_рынка_угадан_%": round(fav * 100, 1)})
        for thr in (0.6, 0.7, 0.8):
            rs = []
            for r in sm:
                sh = r[8] / (r[8] + r[9]); side = 0 if sh >= 0.5 else 1
                if max(sh, 1 - sh) < thr: continue
                px = r[1] if side == 0 else 1 - r[0]
                rs.append((1.0 if r[6] == side else 0.0) / (px * (1 + r[2] * (1 - px))) - 1)
            if rs:
                mu = sum(rs) / len(rs); sd = (sum((x - mu) ** 2 for x in rs) / max(1, len(rs) - 1)) ** 0.5; se = sd / len(rs) ** 0.5
                d[f"ставка_за_ними_доля≥{int(thr * 100)}%"] = {"ставок": len(rs), "угадано_%": round(sum(x > 0 for x in rs) / len(rs) * 100, 1),
                                                         "на_$1_%": round(mu * 100, 1), "ДИ95_%": [round((mu - 1.96 * se) * 100, 1), round((mu + 1.96 * se) * 100, 1)]}
        # (v2.2) правило из истории (2845 ставок): не футбол + их сторона — аутсайдер (< 50¢) + не один «кит» (< 70% их суммы).
        #   На истории +16% на $1 (t 2,5, все четверти в плюсе), но «просто аутсайдер» там же +12% — проверяем, добавляют ли что-то умные деньги.
        soccer = lambda r: is_soccer(r[10], r[12])
        rs_rule, rs_ctrl = [], []
        for r in sm:
            sh = r[8] / (r[8] + r[9]); side = 0 if sh >= 0.5 else 1
            px = r[1] if side == 0 else 1 - r[0]
            if px < 0.5 and not soccer(r) and (r[11] is None or r[11] < 0.7):
                rs_rule.append((1.0 if r[6] == side else 0.0) / (px * (1 + r[2] * (1 - px))) - 1)
        for r in rows:                                       # контроль: любой аутсайдер < 50¢ вне футбола по реальной цене
            if soccer(r): continue
            for side, px in ((0, r[1]), (1, 1 - r[0])):
                if 0.05 < px < 0.5:
                    rs_ctrl.append((1.0 if r[6] == side else 0.0) / (px * (1 + r[2] * (1 - px))) - 1)
        for name, rs in (("правило_v2", rs_rule), ("контроль_аутсайдер", rs_ctrl)):
            if rs:
                mu = sum(rs) / len(rs); sd = (sum((x - mu) ** 2 for x in rs) / max(1, len(rs) - 1)) ** 0.5; se = sd / len(rs) ** 0.5
                d[name] = {"ставок": len(rs), "угадано_%": round(sum(x > 0 for x in rs) / len(rs) * 100, 1), "на_$1_%": round(mu * 100, 1),
                           "ДИ95_%": [round((mu - 1.96 * se) * 100, 1), round((mu + 1.96 * se) * 100, 1)]}
        out["умные деньги"] = d
    # (v2.1) честная калибровка: покупка КАЖДОЙ стороны по реальной цене перед стартом (исход 0 — по ask, исход 1 — по 1−bid)
    #   по корзинам цены и видам спорта. Отбор рынков — по ликвидности ДО матча, поэтому без ошибки «сенсации торгуют больше».
    grp = lambda sl: ("теннис" if sl.split("-")[0] in ("atp", "wta") else "НБА/НХЛ/НФЛ" if sl.split("-")[0] in ("nba", "nhl", "nfl")
                      else "студенч." if sl.split("-")[0] in ("cbb", "cfb", "cwbb") else "киберспорт" if sl.split("-")[0] in ("cs2", "lol", "dota2", "val")
                      else "футбол/прочее")
    cal = {}
    for r in rows:
        for side, px in ((0, r[1]), (1, 1 - r[0])):
            if not (0.02 < px < 0.98): continue
            k = ("аутсайдер <35¢" if px < 0.35 else "середина 35–65¢" if px < 0.65 else "фаворит ≥65¢")
            v = (1.0 if r[6] == side else 0.0) / (px * (1 + r[2] * (1 - px))) - 1
            for key in (k, f"{k} · {grp(r[10] or '')}"):
                cal.setdefault(key, []).append(v)
    out["калибровка"] = {k: {"сторон": len(v), "на_$1_%": round(sum(v) / len(v) * 100, 1),
                             "ДИ95_%": [round((sum(v) / len(v) - 1.96 * ((sum((x - sum(v) / len(v)) ** 2 for x in v) / max(1, len(v) - 1)) ** 0.5) / len(v) ** 0.5) * 100, 1),
                                        round((sum(v) / len(v) + 1.96 * ((sum((x - sum(v) / len(v)) ** 2 for x in v) / max(1, len(v) - 1)) ** 0.5) / len(v) ** 0.5) * 100, 1)]}
                        for k, v in sorted(cal.items()) if len(v) >= 10}
    return out

def brief():
    st = L.get("stat") or {}
    t = (f"{VERSION} (время Франкфурта). Рынков на победителя ≤{HOURS:g} ч с ликвидностью ≥ ${MIN_LIQ:,.0f}: {st.get('рынков', '—')}, "
         f"из них с оценкой Pinnacle {st.get('с_Pinnacle', '—')}, Kalshi {st.get('с_Kalshi', '—')} (событий Kalshi {st.get('событий_Kalshi', '—')}). "
         f"Проход {lt(st['t']) if st.get('t') else '—'}.")
    if st.get("ошибки_Kalshi"): t += f"\nKalshi не ответил по: {', '.join(st['ошибки_Kalshi'])}"
    sc = score()
    t += f"\n\nСЧЁТ на рынках с исходом ({sc.get('рынков_с_исходом', 0)}):"
    for name in ("рынок Polymarket", "Pinnacle", "Kalshi", "консенсус"):
        d = sc.get(name)
        if not d: continue
        t += (f"\n· {name}: рынков {d['рынков']}, фаворит угадан {d['фаворит_угадан_%']}%, точность {d['Brier']} "
              f"(рынок на тех же {d['Brier_рынка_на_тех_же']})")
        for k, v in d.items():
            if k.startswith("ставка"):
                t += f"\n    {k.replace('_', ' ')}: {v['ставок']} ставок, угадано {v['угадано_%']}%, на $1 {v['на_$1_%']:+}% (ДИ {v['ДИ95_%'][0]}…{v['ДИ95_%'][1]})"
    d = sc.get("умные деньги")
    if d:
        t += (f"\n· умные деньги (лучшие спортивные трейдеры Polymarket): рынков {d['рынков']}, их сторона угадана {d['их_сторона_угадана_%']}% "
              f"(фаворит рынка на тех же {d['фаворит_рынка_угадан_%']}%)")
        for k, v in d.items():
            if k.startswith("ставка"):
                t += f"\n    {k.replace('_', ' ')}: {v['ставок']} ставок, угадано {v['угадано_%']}%, на $1 {v['на_$1_%']:+}% (ДИ {v['ДИ95_%'][0]}…{v['ДИ95_%'][1]})"
    if d:
        for k, lab in (("правило_v2", "правило v2 (не футбол, их сторона — аутсайдер, не один кит)"), ("контроль_аутсайдер", "контроль: любой аутсайдер вне футбола")):
            v = d.get(k)
            if v:
                t += f"\n    {lab}: {v['ставок']} ставок, угадано {v['угадано_%']}%, на $1 {v['на_$1_%']:+}% (ДИ {v['ДИ95_%'][0]}…{v['ДИ95_%'][1]})"
    cb = {k: v for k, v in (sc.get("калибровка") or {}).items() if "·" not in k}
    if cb:
        t += "\n· покупка по реальной цене перед стартом (все рынки): " + "; ".join(
            f"{k}: {v['на_$1_%']:+}% на $1 ({v['сторон']} ст., ДИ {v['ДИ95_%'][0]}…{v['ДИ95_%'][1]})" for k, v in cb.items())
    ap = L.get("apif") or {}
    t += ("\nAPI-Football (Pinnacle по футболу): " + (f"ОШИБКА {ap['ошибка']}" if ap.get("ошибка") else
          f"матчей {ap.get('матчей', '—')}, с коэффициентами {ap.get('с_Pinnacle', '—')} ({ap.get('букмекер', '—')}), {lt(ap['t']) if ap.get('t') else 'ещё не опрашивал'}"))
    t += f"\nЛучших трейдеров в списке: {st.get('лучших_трейдеров', '—')}, рынков с проверкой их денег за проход: {st.get('умные_опрошено', '—')}"
    xp = sys.modules.get("xpm5")
    if xp is not None:
        try:
            s5 = xp.brief().split("\n")
            t += "\n\nКрипта «вверх/вниз» 5/15 мин (xpm5): " + " ".join(s5[1:3])
        except Exception:
            pass
    sig = sorted((L.get("sig") or {}).values(), key=lambda s: -s["перевес_пп"])
    t += f"\n\nСИГНАЛЫ сейчас — Pinnacle/Kalshi выше цены на ≥ {MARG * 100:g} п.п. после комиссии: {sum(1 for x in sig if x['источник'] not in ('умные деньги', 'правило v2'))}"
    for s in [x for x in sig if x["источник"] not in ("умные деньги", "правило v2")][:8]:
        t += f"\n→ {s['q']} — «{s['исход']}»: {s['источник']} {s['вероятность'] * 100:.0f}% против цены {s['цена'] * 100:.0f}¢ (+{s['перевес_пп']} п.п.), старт {s['старт']}, ликв ${s['ликв']:,}"
    rl = [x for x in sig if x["источник"] == "правило v2"]
    t += f"\nПравило v2 (не футбол, их сторона — аутсайдер < 50¢, не один кит): {len(rl)}"
    for s in rl[:6]:
        t += f"\n→ {s['q']} — «{s['исход']}»: {s['доля_%']}% из ${s['сумма_$']:,} ({s['кошельков']} кошельков), цена {s['цена'] * 100:.0f}¢, старт {s['старт']}"
    smi = sorted([x for x in sig if x["источник"] == "умные деньги"], key=lambda x: -x["сумма_$"])
    t += f"\nУмные деньги (≥ {SM_SHARE * 100:.0f}% денег лучших на одной стороне, ≥ ${3 * SM_MIN:,.0f}, ≥ 4 кошелька): {len(smi)}"
    for s in smi[:8]:
        t += f"\n→ {s['q']} — «{s['исход']}»: {s['доля_%']}% из ${s['сумма_$']:,} ({s['кошельков']} кошельков), цена {s['цена'] * 100:.0f}¢, старт {s['старт']}"
    return t

def loop():
    time.sleep(150)
    while True:
        try:
            init(); break
        except Exception:
            log.exception("xedge init"); time.sleep(60)
    last_res = 0
    while True:
        now = time.time()
        try:
            with LOCK:
                step(now)
            if now - last_res > 1800:
                resolve(now); last_res = now
            if TG_ON:
                tg_daily(now)
        except Exception as e:
            log.exception("xedge"); L["stat"]["ошибка"] = str(e)[:150]
        time.sleep(EVERY)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/edge")
def edge_page():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "проход": L.get("stat"), "счёт": score(int(request.args.get("days", 60))),
                    "сигналы": list((L.get("sig") or {}).values())})

@mm.app.route("/edge/signals")
def edge_signals():
    if not ok(): return "forbidden", 403
    return jsonify(sorted((L.get("sig") or {}).values(), key=lambda s: -s["перевес_пп"]))

@mm.app.route("/edge/brief")
def edge_brief():
    if not ok(): return "forbidden", 403
    txt = brief()
    if request.args.get("tg") == "1": mm.tg("🎯 Оценщик исходов: " + txt[:3500])
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
