# xbdl.py — ШОРТ НА ДЕЛИСТИНГЕ BINANCE (исследование 04.12, гипотеза H11). По умолчанию БУМАГА + алерт.
#   Причина (инверсия): после анонса «Binance Will Delist X» держатели вынуждены продавать до даты делистинга,
#   а перп на Gate живёт ещё недели (EPIC: анонс Binance 14.10, перп Gate закрыт 03.12).
#   История 2022–2026 (149 монет, архив Binance): первые −14% проходят за 15 мин (боты), но ДАЛЬШЕ цена падает ещё:
#   только монеты с живым перпом Gate (52): вход в начале следующего часа, держать 4 ч → +7,40% на сделку, t=4,92,
#   в плюсе 79%, перестановочный p<0,0001; независимая выборка (54, спот) +7,47%, t=5,33; каждый год в плюсе;
#   устойчиво ко входу через 5–60 мин и удержанию 2–24 ч. Издержки 0,25% + фандинг 0,3%/сутки учтены.
#   Источник анонсов — публичный Telegram-канал Binance (t.me/s/binance_announcements), без аккаунта, раз в 45 с.
#   Берём только спот-делистинг («Binance Will Delist A, B on ДАТА»), не фьючерсы/маржу/Alpha (не проверялось).
#   Вход: перп Gate есть и не в делистинге. Держу XBD_HOLD (4 ч), стоп +XBD_SL. Отметки 1/2/4/8/24 ч — для выбора удержания.
#   Живой режим XBD_LIVE=1 (по умолчанию выкл.): позиция XBD_USD ($20) на монету, плечо XBD_LEV (2), стоп −50% маржи.
#   v1.1 (05.12): + ДЕЛИСТИНГ OKX — ТОЛЬКО ТИХАЯ БУМАГА (никогда не живой, без алертов). Источник — публичный API объявлений OKX
#   (/api/v5/support/announcements, раз в ~4 мин). История мала: 8 чистых событий 09.2025–12.2026 (цена перпа Binance),
#   шорт 4 ч +0,4%, 24 ч +4,3% (выбрано после просмотра — поэтому только копим вперёд, держу 24 ч, отметки 1–24 ч). XBD_OKX=0 — выкл.
#   v1.2 (05.12): + ТЕГ МОНИТОРИНГА Binance (гипотеза H13): «Binance Will Extend the Monitoring Tag to Include X» → шорт перпа Gate,
#   4 ч, стоп +25%. История 2023–2026 (150 монет, спот Binance; перп Gate по часам совпадает со спотом): вход через 2 мин +6,5%,
#   через 15 мин +4,5%, через 60 мин +2,6% за 4 ч (t≈6–7.5), каждый год в плюсе; с 06.2026 слабее: +1,7% (n=28) — важна скорость.
#   По умолчанию бумага + алерт; живой — XBD_MT_LIVE=1 (те же $XBD_USD и плечо). Источники: Telegram-канал + страница новостей Binance
#   (раз в 60 с, запасной; пишется, какой источник был первым). XBD_MT=0 — выкл.
#   v1.3 (05.12): + ДЕЛИСТИНГ ФЬЮЧЕРСА Binance («Binance Futures Will Delist XUSDT …», H14) — ТОЛЬКО ТИХАЯ БУМАГА, 4 ч, отметки до 24 ч.
#   История только по цене самого перпа Binance: с 07.2025 вход через 2 мин +10% за 4 ч (n=19, разброс огромный, 4 стопа), через 60 мин ≈ +1%;
#   до 07.2025 −0,9%. На Gate проверить нельзя (такие монеты потом уходят с Gate) — копим вперёд. XBD_FDL=0 — выкл.
#   Скорость (1-мин история делистинга 2023–2026, n=111, 4 ч): вход через 2 мин +17,2%, 5 мин +11,5%, 15 мин +11,7%, 30 мин +7,9%, 60 мин +4,7%.
#   Поэтому цикл 15 с; Телеграм и страница новостей Binance (раз в 20 с) — оба источника, кто первый, тот и открывает.
#   Объявления о делистинге/теге выходят в начале часа или получаса, 02–11 UTC по будням (2025–2026: 40 из 40), запуски фьючерсов —
#   в начале четверти часа; в эти минуты Телеграм опрашивается раз в 5 с (XBD_BURST=0 — выкл.). Страница Binance — кеш до 120 с.
#   v1.4: ЗАМЕР ЛИСТИНГОВ (без сделок): анонс листинга спота/запуска фьючерса Binance → записываю, через сколько секунд мы его увидели
#   и что сделала цена перпа Gate за 10 с…15 мин после этого (по сделкам Gate). История: памп проходит за 1–3 с (боты) — проверяю,
#   остаётся ли что-то при нашей задержке. XBD_LST=0 — выкл.
#   Живой режим (v1.3): стоп ставится на бирже (срабатывает и без сервера); закрытие проверяется по позиции на бирже и повторяется
#   раз в минуту до успеха (с алертом ⚠️); если биржа закрыла по стопу сама — это видно в итогах.
#   v1.6 (13.12): ВТОРАЯ СДЕЛКА «ЗА 24 Ч ДО ДЕЛИСТИНГА» (DL-2, E24) — БУМАГА + АЛЕРТ, живых ордеров нет. История 2022–2026 (114 монет,
#   5-мин спот Binance, research/job_delist.py): шорт за 24 ч до времени делистинга, держать до делистинга → +24,6% против +0,4% у
#   случайных альткоинов в те же часы, 89% в плюсе, t 11, каждый год 2023–2026. Со стопом 25%: +15,9%, 75% в плюсе. Здесь: при анонсе
#   записываю план (дата из заголовка, время 03:00 UTC — как у Binance обычно), в D−24 ч открываю бумажный шорт перпа Gate по bid,
#   стоп +25%, закрытие в момент делистинга (D) по последней цене; издержки 0,25% + фандинг-оценка 0,15% за сутки. Окно входа 1 ч
#   (после перезапуска поздно — пропуск с причиной). XBD_E24=0 — выкл.
#   Страницы (?t=STATS_TOKEN): /bdl — всё (JSON), /bdl/brief — коротко. XBD_ON=0 — выкл.
import os, re, time, json, threading, logging
import datetime
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xbdl v1.7 · 18.12"

def skew_block():
    """(18.12, «да» владельца) Ограничение перекоса из правил 16.12 (xreg.short_block): при страхе/жадности < 15 и перекосе
    живых шортов > 100% капитала новый шорт не открывается. Открытые позиции и размеры не меняются. Нет xreg — не мешает."""
    import sys as _sys
    R = _sys.modules.get("xreg")
    try: return R.short_block() if R and hasattr(R, "short_block") else None
    except Exception: return None

ON = env("XBD_ON", "1") == "1"
LIVE = env("XBD_LIVE", "0") == "1"
USD = float(env("XBD_USD", "20")); LEV = int(env("XBD_LEV", "2"))
HOLD_H = float(env("XBD_HOLD", "4"))
SL = float(env("XBD_SL", str(round(0.5 / max(1, LEV), 3))))     # −50% маржи
CH = env("XBD_TG_CH", "binance_announcements")
MARKS = {"1ч": 3600, "2ч": 7200, "4ч": 14400, "8ч": 28800, "24ч": 86400}
COST = 0.0025
TXT = "t-bdl"
E24 = env("XBD_E24", "1") == "1"
E24_SL = 0.25; E24_FUND = 0.0015                       # стоп +25%; оценка фандинга шорта за сутки
API = "https://api.gateio.ws/api/v4/futures/usdt"
PAT = re.compile(r"Binance Will Delist (.+?) on (\d{4}-\d{2}-\d{2})", re.I)
OKX = env("XBD_OKX", "1") == "1"
MT = env("XBD_MT", "1") == "1"
FDL = env("XBD_FDL", "1") == "1"
LST = env("XBD_LST", "1") == "1"
LST_SPOT = re.compile(r"Binance Will List [^()]*\(([A-Z0-9]{2,15})\)")
LST_FUT = re.compile(r"Futures Will Launch", re.I)
FDL_PAT = re.compile(r"Binance Futures Will Delist|Will Delist USD.?-?M", re.I)
MT_LIVE = env("XBD_MT_LIVE", "0") == "1"
MT_HOLD = float(env("XBD_MT_HOLD", "4")) * 3600
MT_PAT = re.compile(r"Monitoring Tag to Include (.+?)(?: on \d{4}-\d{2}-\d{2}|, Remove| and Remove|\.|$)", re.I)
CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query"
EVERY = float(env("XBD_EVERY", "15"))        # (v1.3) цикл 15 с: скорость решает — у делистинга вход через 2 мин +17%, через 60 мин +4,7%
CMS_EVERY = float(env("XBD_CMS_EVERY", "20"))
BURST = float(env("XBD_BURST", "5"))         # (v1.4) Телеграм раз в 5 с в минуты выхода объявлений (начало часа/четверти, 02–15 UTC, будни)
# (v1.4) страница новостей Binance отдаётся из кеша CloudFront до ~120 с (заголовок Age 0…120) — частый опрос её не ускоряет,
#        поэтому она раз в 20 с как запасной источник; скорость даёт только Телеграм.

def burst(now):
    t = time.gmtime(now)
    return BURST > 0 and t.tm_wday < 5 and 2 <= t.tm_hour <= 15 and t.tm_min % 15 in (14, 0, 1, 2)
OKX_PAT = re.compile(r"OKX (?:to|will) delist (.+?) (?:spot|perpetual|margin|trading)", re.I)
log = logging.getLogger("xbdl")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {}
LOCK = threading.RLock()

def lt(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3600))

def say(text, live=False, kind="dl"):
    if kind == "mt":
        mm.tg(("💰🏷 ТЕГ-МОНИТОРИНГА-ШОРТ · ЖИВОЙ: " if live else "🧪🏷 ТЕГ-МОНИТОРИНГА-ШОРТ · бумага: ") + text); return
    mm.tg(("💰⛔ ДЕЛИСТИНГ-BINANCE-ШОРТ · ЖИВОЙ: " if live else "🧪⛔ ДЕЛИСТИНГ-BINANCE-ШОРТ · бумага: ") + text)

def coins_mt(text):
    m = MT_PAT.search(text.replace("\n", " "))
    if not m: return []
    out = []
    for c in re.split(r",\s*|\s+and\s+|\s*&\s*", m.group(1)):
        c = re.sub(r"[^A-Z0-9]", "", c.strip().upper())
        if 2 <= len(c) <= 12: out.append(c)
    return out

def on_mt(src, text, now):
    """Тег мониторинга: шорт перпа Gate. Дубли из двух источников отсекаются по монете за 24 ч."""
    for c in coins_mt(text):
        prev = [o for o in L["open"] + L["done"][-100:] if o.get("src") == "mt" and o["c"] == c and now - o["t"] < 86400]
        if prev:
            continue
        if any(o["c"] == c and o.get("src") in (None, "mt") and "итог" not in o for o in L["open"]): continue
        try:
            d = contract(c)
        except Exception:
            d = None
        if not d or d.get("in_delisting"):
            L["done"].append({"c": c, "t": int(now), "src": "mt", "via": src, "пропуск": "нет живого перпа на Gate"}); continue
        try:
            bid, ask = bid_ask(c)
        except Exception:
            continue
        p = {"c": c, "t": int(now), "px": bid, "spr": (ask - bid) / ask, "cs": float(d.get("quanto_multiplier") or 1), "dday": None,
             "sl": bid * (1 + SL), "hi": bid, "lo": bid, "m": {}, "live": MT_LIVE, "pid": f"mt:{src}", "src": "mt", "via": src,
             "hold": MT_HOLD, "title": text[:120]}
        if MT_LIVE:
            try: live_open(p, d)
            except Exception as x: p["live_err"] = str(x)[:120]
        L["open"].append(p)
        say(f"Binance повесил тег мониторинга на {c}. ШОРТ перпа Gate по {bid:g}, держать {MT_HOLD / 3600:g} ч — закрою {lt(now + MT_HOLD)} по Франкфурту; "
            f"стоп {p['sl']:g} (+{SL * 100:.0f}%). История 2023–2026: 150 случаев, при входе за 2–15 мин +4,5…6,5% за 4 ч, в плюсе ~77%; "
            f"с июня 2026 слабее (+1,7%)." + (f" Живой: {p.get('live_n', 0)} конт. на ~${USD:g}" + (f" — ошибка: {p['live_err']}" if p.get("live_err") else "") if MT_LIVE else ""),
            live=MT_LIVE and not p.get("live_err"), kind="mt")

def cms_titles():
    out = []
    for cat in (48, 49, 161):
        d = S.get(CMS, params={"type": 1, "catalogId": cat, "pageNo": 1, "pageSize": 10}, timeout=20).json()
        c = (d.get("data") or {}).get("catalogs") or []
        out += [(str(a["id"]), a.get("title") or "", int(a.get("releaseDate") or 0) // 1000) for a in (c[0]["articles"] if c else [])]
    return out

def coins_of(text):
    m = PAT.search(text.replace("\n", " "))
    if not m or re.search(r"Futures|Margin|Alpha|Perpetual", text[:200], re.I): return [], None
    out = []
    for c in re.split(r",\s*|\s+and\s+|\s*&\s*", m.group(1)):
        c = re.sub(r"[^A-Z0-9]", "", c.strip().upper())
        if 2 <= len(c) <= 12: out.append(c)
    return out, m.group(2)

def posts():
    r = S.get(f"https://t.me/s/{CH}", timeout=20, headers={"Accept": "text/html"})
    if r.status_code != 200: raise RuntimeError(f"t.me HTTP {r.status_code}")
    out = []
    for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
        pid = re.search(r'data-post="[^"/]+/(\d+)"', blk)
        txt = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
        tm = re.search(r'<time datetime="([^"]+)"', blk)
        ts = None
        if tm:
            try: ts = int(datetime.datetime.fromisoformat(tm.group(1)).timestamp())
            except Exception: ts = None
        if pid and txt:
            out.append((pid.group(1), re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", txt.group(1))).replace("&amp;", "&"), ts))
    return out

CT = {"t": 0, "d": {}}

def prefetch_contracts():
    """(v1.5) Все контракты Gate одним запросом раз в 10 мин — в момент анонса не тратим запрос на каждую монету."""
    if time.time() - CT["t"] < 600: return
    try:
        d = S.get(f"{API}/contracts", timeout=30).json()
        if isinstance(d, list) and d:
            CT["d"] = {x["name"][:-5]: x for x in d if x.get("name", "").endswith("_USDT")}; CT["t"] = time.time()
    except Exception:
        pass

def contract(c):
    if c in CT["d"] and time.time() - CT["t"] < 900: return CT["d"][c]
    d = S.get(f"{API}/contracts/{c}_USDT", timeout=15).json()
    return d if isinstance(d, dict) and d.get("name") else None

def bid_ask(c):
    r = S.get(f"{API}/order_book", params={"contract": f"{c}_USDT", "limit": 1}, timeout=15).json()
    return float(r["bids"][0]["p"]), float(r["asks"][0]["p"])

def last(c):
    r = S.get(f"{API}/tickers", params={"contract": f"{c}_USDT"}, timeout=15).json()
    return float(r[0]["last"]) if isinstance(r, list) and r else None

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'bdl_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    L.setdefault("seen", []); L.setdefault("open", []); L.setdefault("done", []); L.setdefault("start", int(time.time()))
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('bdl_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (json.dumps(L),))
        except Exception:
            log.exception("xbdl save")

def _ps(x, tick):
    from decimal import Decimal, ROUND_HALF_UP
    try:
        t = Decimal(str(tick))
        v = (Decimal(str(x)) / t).quantize(Decimal(1), rounding=ROUND_HALF_UP) * t if t > 0 else Decimal(str(x))
    except Exception:
        v = Decimal(str(x))
    return format(v.normalize(), "f")

def live_stop(p, tick):
    """(v1.3) Стоп на бирже: справедливая цена ≥ стопа → закрыть шорт по рынку. Работает и когда сервер лежит."""
    import xexec_api as api
    api.gt("POST", "/futures/usdt/price_orders", body={
        "initial": {"contract": f"{p['c']}_USDT", "size": 0, "price": "0", "close": True, "tif": "ioc", "reduce_only": True, "text": TXT},
        "trigger": {"strategy_type": 0, "price_type": 1, "price": _ps(p["sl"], tick), "rule": 1, "expiration": 3 * 86400},
        "order_type": "close-short-position"})
    p["stop_ok"] = True

def live_size(p):
    import xexec_api as api
    for x in api.gt("GET", "/futures/usdt/positions") or []:
        if x.get("contract") == f"{p['c']}_USDT":
            return abs(float(x.get("size") or 0))
    return 0.0

ACC = {"t": 0, "ok": False}
LEVSET = set()

def live_open(p, d=None):
    import xexec_api as api
    why = skew_block()                                 # (v1.7) ограничение перекоса
    if why:
        p["live_err"] = why; return
    if time.time() - ACC["t"] > 600:                  # (v1.5) режим счёта проверяем раз в 10 мин, а не в момент анонса
        a = api.gt("GET", "/futures/usdt/accounts") or {}
        ACC["ok"] = not (a.get("in_dual_mode") or a.get("position_mode", "single") != "single"); ACC["t"] = time.time()
    if not ACC["ok"]:
        p["live_err"] = "двусторонний режим позиций"; return
    if any(x.get("contract") == f"{p['c']}_USDT" and float(x.get("size") or 0) for x in (api.gt("GET", "/futures/usdt/positions") or [])):
        p["live_err"] = "по монете уже есть позиция"; return
    n = int(USD / (p["px"] * p["cs"]))
    if n < 1: p["live_err"] = "1 контракт дороже позиции"; return
    if p["c"] not in LEVSET:
        api.gt("POST", f"/futures/usdt/positions/{p['c']}_USDT/leverage", {"leverage": str(LEV)}); LEVSET.add(p["c"])
    api.gt("POST", "/futures/usdt/orders", body={"contract": f"{p['c']}_USDT", "size": -n, "price": "0", "tif": "ioc", "text": TXT})
    p["live_n"] = n; p["t_order"] = round(time.time(), 2)
    try:
        live_stop(p, (d or {}).get("order_price_round") or 0)
    except Exception as x:
        p["stop_err"] = str(x)[:120]

def live_close(p):
    import xexec_api as api
    try:
        api.gt("DELETE", "/futures/usdt/price_orders", {"contract": f"{p['c']}_USDT"})   # снять свой стоп
    except Exception:
        pass
    api.gt("POST", "/futures/usdt/orders", body={"contract": f"{p['c']}_USDT", "size": 0, "price": "0", "close": True, "tif": "ioc", "text": TXT})
    p["live_closed"] = True

def okx_posts():
    r = S.get("https://www.okx.com/api/v5/support/announcements", params={"annType": "announcements-delistings", "page": 1}, timeout=20).json()
    d = (r.get("data") or [{}])[0].get("details") or []
    return [(str(x.get("pTime")), x.get("title") or "") for x in d]

def okx_coins(title):
    m = OKX_PAT.search(title)
    if not m or re.search(r"selected|USD |USDC|migration", title, re.I): return []
    out = []
    for c in re.split(r",\s*|\s+and\s+|\s*&\s*", m.group(1)):
        c = re.sub(r"[^A-Z0-9]", "", c.strip().upper())
        if 2 <= len(c) <= 12: out.append(c)
    return out

def on_silent(coins, src, hold, title, now, pid):
    """Тихая бумага (без алертов, никогда не живой): OKX-делистинг, делистинг фьючерса Binance."""
    for c in coins:
        if any(o["c"] == c and o.get("src") == src for o in L["open"]): continue
        if any(o["c"] == c and o.get("src") == src and now - o["t"] < 6 * 3600 for o in L["done"][-50:]): continue
        try:
            d = contract(c)
        except Exception:
            d = None
        if not d or d.get("in_delisting"):
            L["done"].append({"c": c, "t": int(now), "src": src, "пропуск": "нет живого перпа на Gate"}); continue
        try:
            bid, ask = bid_ask(c)
        except Exception:
            continue
        L["open"].append({"c": c, "t": int(now), "px": bid, "spr": (ask - bid) / ask, "cs": float(d.get("quanto_multiplier") or 1),
                          "dday": None, "sl": bid * (1 + SL), "hi": bid, "lo": bid, "m": {}, "live": False, "pid": pid,
                          "src": src, "hold": hold, "title": title[:120]})
        log.info("xbdl %s paper short %s %s", src, c, title[:80])

def on_okx(pt, title, now):
    if now - int(pt) / 1000 > 6 * 3600: return                 # старое объявление — не входим
    on_silent(okx_coins(title), "okx", 86400, title, now, "okx:" + pt)

def fdl_coins(text):
    if not FDL_PAT.search(text): return []
    out = []
    for c in re.findall(r"\b([A-Z0-9]{2,20}?)USD[TC]\b", text.replace("USDⓈ", "")):
        c = re.sub(r"^1000+", "", c)
        if c not in out: out.append(c)
    return out

def lst_coins(text):
    out = LST_SPOT.findall(text)
    if LST_FUT.search(text):
        out += [re.sub(r"^1000+", "", c) for c in re.findall(r"\b([A-Z0-9]{2,20}?)USD[TC]\b", text.replace("USDⓈ", ""))]
    return [c for i, c in enumerate(out) if c not in out[:i] and c not in ("USD", "USDT", "USDC")]

def on_lst(text, now, ts, src):
    """(v1.4) Замер: без сделок. Видим анонс → цена Gate сейчас, итоги по сделкам Gate через 16 мин."""
    for c in lst_coins(text):
        if any(x["c"] == c and now - x["t"] < 3600 for x in L.setdefault("lst", [])): continue
        try:
            d = contract(c)
        except Exception:
            d = None
        rec = {"c": c, "t": round(now, 1), "pub": ts, "src": src, "kind": "фьючерс" if LST_FUT.search(text) else "спот", "title": text[:100]}
        if d and not d.get("in_delisting"):
            try:
                rec["bid"], rec["ask"] = bid_ask(c)
            except Exception:
                pass
        else:
            rec["нет"] = "перпа на Gate нет"
        L["lst"] = (L["lst"] + [rec])[-200:]

def gate_trades(c, t0, t1, pages=25):
    """Сделки перпа Gate за [t0, t1] (API отдаёт последние 1000 до «to» — листаю назад)."""
    out = {}; to = int(t1)
    for _ in range(pages):
        d = S.get(f"{API}/trades", params={"contract": f"{c}_USDT", "from": int(t0), "to": to, "limit": 1000}, timeout=20).json()
        if not isinstance(d, list) or not d: break
        for y in d: out[y["id"]] = (float(y["create_time_ms"]), float(y["price"]))
        mn = min(float(y["create_time_ms"]) for y in d)
        if len(d) < 1000 or mn <= t0: break
        to = int(mn) if int(mn) < to else to - 1
        time.sleep(0.1)
    return sorted(out.values())

def lst_marks(now):
    for x in L.get("lst", []):
        if "m" in x or "ask" not in x or now - x["t"] < 960: continue
        try:
            t0 = min(x["t"], x.get("pub") or x["t"]) - 30
            tr = gate_trades(x["c"], t0, x["t"] + 905)
            x["m"] = {}
            for lab, dt_ in (("10с", 10), ("30с", 30), ("1м", 60), ("5м", 300), ("15м", 900)):
                p = [pp for tt, pp in tr if tt <= x["t"] + dt_]
                if p: x["m"][lab] = round(p[-1] / x["ask"] - 1 - 0.001, 4)         # вход по ask, комиссия тейкера ×2
            pk = [pp for tt, pp in tr if x["t"] < tt <= x["t"] + 900]
            x["m"]["пик15м"] = round(max(pk) / x["ask"] - 1, 4) if pk else None
            if x.get("pub"):
                pre = [pp for tt, pp in tr if tt <= x["pub"]]
                if pre: x["m"]["прошло_до_нас"] = round(x["ask"] / pre[-1] - 1, 4)   # насколько цена ушла от момента публикации до нашего входа
        except Exception as e:
            x["m_err"] = str(e)[:80]

def on_post(pid, text, now, src="telegram", ts=None):
    if LST and (LST_SPOT.search(text) or LST_FUT.search(text)):
        on_lst(text, now, ts, src)
    if FDL and FDL_PAT.search(text):
        on_silent(fdl_coins(text), "fdl", 4 * 3600, text, now, "fdl:" + str(pid))
    if MT and MT_PAT.search(text.replace("\n", " ")):
        on_mt(src, text, now)                     # делистинг в том же посте (если есть) разбирается ниже как обычно
    cs, dday = coins_of(text)
    if E24 and cs and dday:
        e24_plan(cs, dday, now, pid)
    todo = []
    for c in cs:
        if any(o["c"] == c and not o.get("src") for o in L["open"]): continue   # бумага OKX/тега не мешает доказанному шорту делистинга
        if any(o["c"] == c and not o.get("src") and "пропуск" in o and now - o["t"] < 6 * 3600 for o in L["done"][-50:]): continue
        todo.append(c)
    def one(c):                                        # (v1.5) монеты одного анонса — параллельно: последняя не ждёт первых
        try:
            d = contract(c)
        except Exception:
            d = None
        if not d:
            return {"c": c, "t": int(now), "пропуск": "нет перпа на Gate"}
        if d.get("in_delisting"):
            return {"c": c, "t": int(now), "пропуск": "Gate уже делистит перп"}
        try:
            bid, ask = bid_ask(c)
        except Exception:
            return None
        p = {"c": c, "t": int(now), "px": bid, "spr": (ask - bid) / ask, "cs": float(d.get("quanto_multiplier") or 1), "dday": dday,
             "sl": bid * (1 + SL), "hi": bid, "lo": bid, "m": {}, "live": LIVE, "pid": pid, "via": src,
             "lat": {"пост→мы_с": round(now - ts, 1) if ts else None}}
        if LIVE:
            try: live_open(p, d)
            except Exception as x: p["live_err"] = str(x)[:120]
            if p.get("t_order"): p["lat"]["мы→ордер_с"] = round(p["t_order"] - now, 2)
        return p
    res = []
    if todo:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(min(6, len(todo))) as ex:
            res = list(ex.map(one, todo))
    for p in res:
        if p is None: continue
        if "пропуск" in p: L["done"].append(p); continue
        L["open"].append(p); c, bid = p["c"], p["px"]
        say(f"Binance делистит {c} ({dday}). ШОРТ перпа Gate по {bid:g}, держать {HOLD_H:g} ч — закрою {lt(now + HOLD_H * 3600)} по Франкфурту; "
            f"стоп {p['sl']:g} (+{SL * 100:.0f}%). История 2023–2026 (111): вход через 2 мин +17%, через 15 мин +12%, через 60 мин +4,7% за 4 ч."
            + (f" Живой: {p.get('live_n', 0)} конт. на ~${USD:g}" + (f" — ошибка: {p['live_err']}" if p.get("live_err") else "") if LIVE else ""), live=LIVE and not p.get("live_err"))

def e24_time(dday):
    """Время делистинга: дата из заголовка, 03:00 UTC (у Binance так почти всегда; точное время из текста не всегда доступно)."""
    return int(datetime.datetime.strptime(dday + " 03:00", "%Y-%m-%d %H:%M").replace(tzinfo=datetime.timezone.utc).timestamp())

def e24_plan(cs, dday, now, pid):
    P = L.setdefault("e24", [])
    try:
        D = e24_time(dday)
    except ValueError:
        return
    for c in cs:
        if any(x["c"] == c and x["dday"] == dday for x in P): continue
        P.append({"c": c, "dday": dday, "D": D, "t_plan": D - 86400, "state": "ждёт", "pid": str(pid), "t_ann": int(now)})
    L["e24"] = P[-300:]

def e24_step(now):
    """Бумажная вторая сделка: вход в D−24 ч, стоп +25%, выход в D. Алерты на вход и выход."""
    if not L.get("e24_seeded"):                         # объявления до v1.6 (например MOVR, GLMR — 22.12) тоже получают план
        for p in L.get("open", []) + L.get("done", []):
            if p.get("dday") and not p.get("src") and now - p.get("t", 0) < 30 * 86400:
                e24_plan([p["c"]], p["dday"], now, p.get("pid", "старт"))
        L["e24_seeded"] = 1
    for x in L.get("e24") or []:
        try:
            if x["state"] == "ждёт" and now >= x["t_plan"]:
                if now > x["t_plan"] + 3600 or now >= x["D"]:
                    x["state"] = "пропуск"; x["why"] = f"поздно: увидел через {(now - x['t_plan']) / 3600:.1f} ч после D−24 ч"; continue
                d = contract(x["c"])
                if not d:
                    x["state"] = "пропуск"; x["why"] = "нет перпа на Gate"; continue
                if d.get("in_delisting"):
                    x["state"] = "пропуск"; x["why"] = "Gate уже делистит перп"; continue
                bid, ask = bid_ask(x["c"])
                x.update(state="открыт", px=bid, t_in=int(now), hi=bid, sl=bid * (1 + E24_SL))
                say(f"ЗА 24 Ч ДО ДЕЛИСТИНГА {x['c']} ({x['dday']}): ШОРТ перпа Gate по {bid:g} (бумага), стоп {x['sl']:g} (+25%), "
                    f"закрою в момент делистинга {lt(x['D'])} по Франкфурту. История 2022–2026 (114): +24,6% против +0,4% у случайных "
                    f"альтов, 89% в плюсе; со стопом 25% — +15,9%.")
            elif x["state"] == "открыт":
                px = last(x["c"])
                if px is None: continue
                x["hi"] = max(x.get("hi", px), px)
                why = "стоп +25%" if px >= x["sl"] else "делистинг" if now >= x["D"] else None
                if not why: continue
                fill = x["sl"] if why.startswith("стоп") else px
                r = 1 - fill / x["px"] - COST - E24_FUND * (now - x["t_in"]) / 86400
                x.update(state="закрыт", out=fill, t_out=int(now), why=why, итог=round(r, 4))
                say(f"ЗА 24 Ч ДО ДЕЛИСТИНГА {x['c']}: закрыт ({why}) {r * 100:+.2f}% после издержек (бумага).")
        except Exception as e:
            x["err"] = str(e)[:100]

def manage(now):
    keep = []
    for p in L["open"]:
        px = None
        try: px = last(p["c"])
        except Exception: pass
        if px:
            p["hi"] = max(p["hi"], px); p["lo"] = min(p["lo"], px)
            for k, s in MARKS.items():
                if k not in p["m"] and now - p["t"] >= s: p["m"][k] = round(1 - px / p["px"], 4)
        why = "стоп" if px and px >= p["sl"] else "время" if now - p["t"] >= p.get("hold", HOLD_H * 3600) and "итог" not in p else None
        if why and "итог" not in p:
            p["итог"] = round((-SL if why == "стоп" else 1 - px / p["px"]) - COST - p["spr"] / 2, 4); p["why"] = why
            if p.get("live_n"):
                try: live_close(p)
                except Exception as x: p["live_close_err"] = str(x)[:120]
            if p.get("src") not in ("okx", "fdl"):
                say(f"{p['c']} закрыт ({why}): {p['итог'] * 100:+.1f}% после издержек; максимум против {(p['hi'] / p['px'] - 1) * 100:+.1f}%",
                    live=bool(p.get("live_n")), kind="mt" if p.get("src") == "mt" else "dl")
        if p.get("live_n") and "итог" in p and not p.get("live_done"):     # (v1.3) убедиться, что на бирже позиции нет; иначе повторить
            try:
                if live_size(p) == 0:
                    p["live_done"] = True; p.pop("live_close_err", None)
                elif now - p.get("live_retry", 0) >= 60:
                    p["live_retry"] = now; live_close(p)
            except Exception as x:
                p["live_close_err"] = str(x)[:120]
                if not p.get("close_alarm"):
                    p["close_alarm"] = True
                    say(f"⚠️ {p['c']}: не удалось закрыть позицию на бирже ({p['live_close_err']}) — пробую снова раз в минуту; проверь вручную",
                        live=True, kind="mt" if p.get("src") == "mt" else "dl")
        if p.get("live_n") and "итог" not in p and now - p.get("chk_t", 0) >= 120:
            p["chk_t"] = now                                              # (v1.3) позицию закрыл стоп на бирже?
            try:
                if live_size(p) == 0:
                    p["итог"] = round(-SL - COST - p["spr"] / 2 - 0.003, 4); p["why"] = "стоп на бирже"; p["live_done"] = True
                    say(f"{p['c']}: позицию закрыл стоп на бирже, ≈{p['итог'] * 100:+.1f}%", live=True, kind="mt" if p.get("src") == "mt" else "dl")
            except Exception:
                pass
        if p.get("live_n") and "итог" not in p and not p.get("stop_ok") and now - p.get("stop_try", 0) >= 120:
            p["stop_try"] = now                                           # (v1.3) стоп на бирже не встал — повторить
            try: live_stop(p, (contract(p["c"]) or {}).get("order_price_round") or 0); p.pop("stop_err", None)
            except Exception as x: p["stop_err"] = str(x)[:120]
        if ("24ч" in p["m"] or now - p["t"] > 30 * 3600) and (not p.get("live_n") or p.get("live_done")):
            L["done"] = (L["done"] + [p])[-300:]; continue
        keep.append(p)
    L["open"] = keep

def step(now):
    ps = None
    if now - L.get("tg_t", 0) >= (BURST if burst(now) else EVERY) - 1:
        L["tg_t"] = now
        try:
            ps = posts()                                  # сначала Binance (доказанный шорт) — OKX не может его задержать
            L["tg_err"] = None
        except Exception as e:                            # (v1.3) Телеграм недоступен — страница Binance ниже всё равно опрашивается
            ps = None; L["tg_err"] = str(e)[:120]
    if ps is None:
        pass
    elif not L.get("init"):
        L["seen"] = [x[0] for x in ps]; L["init"] = 1
    else:
        for x in ps:
            pid, text = x[0], x[1]
            if pid in L["seen"]: continue
            L["seen"] = (L["seen"] + [pid])[-300:]
            ts = x[2] if len(x) > 2 else None
            if ts and (PAT.search(text) or MT_PAT.search(text.replace("\n", " ")) or FDL_PAT.search(text) or LST_SPOT.search(text) or LST_FUT.search(text)):
                L.setdefault("tg_lag", []).append(round(now - ts)); L["tg_lag"] = L["tg_lag"][-50:]   # задержка от поста в канале до нас
            on_post(pid, text, now, ts=ts)
    if now - L.get("cms_t", 0) >= CMS_EVERY - 0.5:
        L["cms_t"] = now
        try:
            arts = cms_titles()
            if not L.get("cms_init"):
                L["cms_seen"] = [a for a, _, _ in arts]; L["cms_init"] = 1
            for aid, title, rt in arts:
                if aid in L.setdefault("cms_seen", []): continue
                L["cms_seen"] = (L["cms_seen"] + [aid])[-300:]
                if now - rt < 3 * 3600:                          # (v1.3) страница Binance — запасной источник для всех трёх видов
                    if MT_PAT.search(title) or PAT.search(title):
                        L.setdefault("cms_lag", []).append(round(now - rt)); L["cms_lag"] = L["cms_lag"][-50:]
                    on_post("cms:" + aid, title, now, src="binance.com", ts=rt)
            L["cms_err"] = None
        except Exception as e:
            L["cms_err"] = str(e)[:120]
    if OKX and now - L.get("okx_t", 0) >= 240:
        L["okx_t"] = now
        try:
            op = okx_posts()
            if not L.get("okx_init"):
                L["okx_seen"] = [pt for pt, _ in op]; L["okx_init"] = 1
            for pt, title in op:
                if pt in L.setdefault("okx_seen", []): continue
                L["okx_seen"] = (L["okx_seen"] + [pt])[-200:]
                on_okx(pt, title, now)
        except Exception:
            log.exception("xbdl okx")

def brief():
    allp = L.get("done", []) + L.get("open", [])
    d = [p for p in allp if "итог" in p and p.get("src") not in ("okx", "mt", "fdl")]
    fd_ = [p for p in allp if "итог" in p and p.get("src") == "fdl"]
    mt_ = [p for p in allp if "итог" in p and p.get("src") == "mt"]
    ok_ = [p for p in allp if "итог" in p and p.get("src") == "okx"]
    t = f"{VERSION} · {'ЖИВОЙ' if LIVE else 'бумага'} · держу {HOLD_H:g} ч, стоп +{SL * 100:.0f}%. Сделок {len(d)}"
    if d:
        v = [p["итог"] for p in d]; t += f", в среднем {sum(v) / len(v) * 100:+.2f}%, в плюсе {round(100 * sum(x > 0 for x in v) / len(v))}%"
    t += f". Открыто {sum(1 for p in L.get('open', []) if 'итог' not in p)}. Пропусков: {sum(1 for p in L.get('done', []) if 'пропуск' in p)}."
    t += (f"\nТЕГ МОНИТОРИНГА ({'ЖИВОЙ' if MT_LIVE else 'бумага'}, {MT_HOLD / 3600:g} ч): сделок {len(mt_)}"
          + (f", в среднем {sum(p['итог'] for p in mt_) / len(mt_) * 100:+.2f}%, в плюсе {round(100 * sum(p['итог'] > 0 for p in mt_) / len(mt_))}%" if mt_ else "")
          + (f"; страница Binance: ошибка {L['cms_err']}" if L.get("cms_err") else "; страница Binance читается" if L.get("cms_init") else "")
          + (f"; Телеграм: ошибка {L['tg_err']}" if L.get("tg_err") else ""))
    if L.get("tg_lag") or L.get("cms_lag"):
        t += (f"\nЗадержка до нас (медиана, с): Телеграм {sorted(L.get('tg_lag') or [0])[len(L.get('tg_lag') or [0]) // 2]} "
              f"(n={len(L.get('tg_lag') or [])}), страница Binance {sorted(L.get('cms_lag') or [0])[len(L.get('cms_lag') or [0]) // 2]} (n={len(L.get('cms_lag') or [])})")
    lm = [x for x in L.get("lst", []) if x.get("m")]
    if L.get("lst"):
        lag = sorted(round(x["t"] - x["pub"]) for x in L["lst"] if x.get("pub"))
        t += f"\nЗАМЕР ЛИСТИНГОВ (без сделок): анонсов {len(L['lst'])}, с перпом Gate и итогом {len(lm)}"
        if lag: t += f", задержка до нас медиана {lag[len(lag) // 2]} с"
        pp = [x["m"]["прошло_до_нас"] for x in lm if x["m"].get("прошло_до_нас") is not None]
        if pp: t += f", цена ушла до нашего входа (медиана) {sorted(pp)[len(pp) // 2] * 100:+.1f}%"
        for lab in ("10с", "1м", "5м", "15м"):
            v = [x["m"][lab] for x in lm if x["m"].get(lab) is not None]
            if v: t += f"; лонг до {lab}: {sum(v) / len(v) * 100:+.2f}%"
    if fd_:
        t += f"\nДЕЛИСТИНГ ФЬЮЧЕРСА Binance (тихая бумага, 4 ч): сделок {len(fd_)}, в среднем {sum(p['итог'] for p in fd_) / len(fd_) * 100:+.2f}%"
    if ok_:
        v4 = [p["m"].get("4ч") for p in ok_ if p["m"].get("4ч") is not None]
        t += (f"\nOKX (тихая бумага, 24 ч): сделок {len(ok_)}, в среднем {sum(p['итог'] for p in ok_) / len(ok_) * 100:+.2f}%"
              + (f", отметка 4 ч {sum(v4) / len(v4) * 100:+.2f}% до издержек" if v4 else ""))
    if E24:
        e = L.get("e24") or []; z = [x for x in e if "итог" in x]
        t += (f"\nЗА 24 Ч ДО ДЕЛИСТИНГА (бумага, стоп 25%): закрыто {len(z)}"
              + (f", в среднем {sum(x['итог'] for x in z) / len(z) * 100:+.2f}%, в плюсе {round(100 * sum(x['итог'] > 0 for x in z) / len(z))}%" if z else "")
              + f"; открыто {sum(x['state'] == 'открыт' for x in e)}; ждут {sum(x['state'] == 'ждёт' for x in e)}"
              + "".join(f" · {x['c']} вход {lt(x['t_plan'])}" for x in e if x["state"] == "ждёт")[:300])
    for p in L.get("open", []):
        if "итог" in p: continue
        t += f"\nоткрыт{' (OKX)' if p.get('src') == 'okx' else ' (тег)' if p.get('src') == 'mt' else ' (фьючерс)' if p.get('src') == 'fdl' else ''} {p['c']} с {lt(p['t'])} по {p['px']:g}, сейчас макс. против {(p['hi'] / p['px'] - 1) * 100:+.1f}%"
    return t

def loop():
    time.sleep(180)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xbdl load"); time.sleep(60)
    n = 0; last_save = 0
    while True:
        try:
            with LOCK:
                now = time.time()
                k0 = len(L["open"]) + len(L["done"])
                step(now); manage(now)
                if E24: e24_step(now)
                if LST: lst_marks(now)
                prefetch_contracts()
                if now - last_save >= 60 or len(L["open"]) + len(L["done"]) != k0:
                    save(); last_save = now
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xbdl")
        n += 1
        time.sleep(min(BURST, EVERY) if burst(time.time()) else EVERY)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/bdl")
def bdl_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "живой": LIVE, "ошибка": L.get("err"), "открыто": L.get("open"), "закрыто": (L.get("done") or [])[-50:]})

@mm.app.route("/bdl/brief")
def bdl_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else "ещё загружается"
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
