# xopen.py — 🔓 ОТКРЫТЫЕ ИСТОЧНИКИ ВМЕСТО КАНАЛОВ TELEGRAM (01.01.2027). Правила Telegram запрещают собирать посты каналов роботом, а шесть модулей их читают: xbdl, xreg, xbase, xdelist, xnews, xtga.
#   ВЫКЛЮЧЕНО по умолчанию: ничего не меняет и ничего не запрашивает. Включает только владелец: XOPEN=1 в настройках сервера.
#   Включённый подменяет у каждого модуля одну функцию чтения, остальное в них не тронуто. Выключили обратно — всё как было.
#     xbdl.posts       → пусто: остаётся его же второй источник, страница объявлений Binance (раз в 20 с, у неё кеш до 2 минут)
#     xreg.ann_binance → та же страница объявлений Binance (только заголовки: плечо и маржа из текста поста пропадут)
#     xbase.tg_posts   → новые листинги с той же страницы; другие каналы из XB_TG молчат
#     xdelist.fetch_tg → список рынков Upbit (api.upbit.com, открытый API): новый рынок, снятый рынок, пометка «осторожно». Текста и времени объявления нет
#     xnews.src_tg     → ленты RSS, которые сайты раздают сами
#     xtga.page        → архив каналов не пополняется; записанное раньше остаётся
#   Страница /open: что включено, что видно, что отвечает. Ключей не нужно.
import email.utils, logging, os, re, sys, threading, time, xml.etree.ElementTree as ET
import requests
from flask import request, jsonify
import mm_scanner as mm

log = logging.getLogger("xopen")
VERSION = "xopen v1.0 · 01.01"
ON = os.environ.get("XOPEN", "0") == "1"
CMS, UPBIT = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query", "https://api.upbit.com/v1/market/all"
RSS = {"cryptoslate": "https://cryptoslate.com/feed/", "beincrypto": "https://beincrypto.com/feed/", "newsbtc": "https://www.newsbtc.com/feed/", "cryptopotato": "https://cryptopotato.com/feed/", "utoday": "https://u.today/rss", "forklog": "https://forklog.com/feed"}   # CoinDesk, Cointelegraph, Decrypt и The Block xnews читает и так
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; L = {"upbit": {}, "events": [], "заменено": [], "ответы": {}, "rss_t": 0, "rss": []}; LOCK = threading.RLock()

def mark(k, ok): L["ответы"][k] = {"t": int(time.time()), "ответ": ok}
def cms(cats=(48, 49, 161)):
    """[(id, заголовок, время)] со страницы объявлений Binance: листинги, новости, снятия"""
    o = []
    for cat in cats:
        r = S.get(CMS, params={"type": 1, "catalogId": cat, "pageNo": 1, "pageSize": 15}, timeout=20)
        if r.status_code != 200: mark("Binance", f"HTTP {r.status_code}"); raise RuntimeError(f"Binance HTTP {r.status_code}")
        for c in (r.json().get("data") or {}).get("catalogs") or []: o += [(str(a["id"]), a.get("title") or "", int(a.get("releaseDate") or 0) // 1000) for a in c.get("articles") or []]
    mark("Binance", "ок"); return o
def ann_binance(): return [("binance", t, "binance", title) for _, title, t in cms() if t]
def new_listings(ch="binance_announcements"): return [("cms" + i, title) for i, title, _ in cms((48,))] if ch == "binance_announcements" else []
def upbit_items(now=None):
    """Список рынков Upbit против прошлого раза → события тем же видом, что у объявлений. Заголовки корейские, чтобы их понял xdelist."""
    now = now or time.time(); r = S.get(UPBIT, params={"isDetails": "true"}, timeout=15)
    if r.status_code != 200: mark("Upbit", f"HTTP {r.status_code}"); return None, f"Upbit HTTP {r.status_code}"
    M = {x["market"]: bool((x.get("market_event") or {}).get("warning")) for x in r.json()}; iso = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(now))
    with LOCK:
        P = L["upbit"]
        if P and len(M) > .8 * len(P):                                                   # обрезанный ответ не считаю массовым снятием
            for m in sorted(set(M) ^ set(P)) + sorted(m for m in M if m in P and M[m] and not P[m]):
                q, c = m.split("-", 1); k = "신규 거래지원 안내" if m not in P else "거래지원 종료 안내" if m not in M else "거래 유의 종목 지정 안내"; L["events"] = (L["events"] + [{"id": f"mk{int(now)}{m}{k[:2]}", "title": f"({c}) {q} {k}", "listed_at": iso}])[-60:]
        if not P or len(M) > .8 * len(P): L["upbit"] = M
        mark("Upbit", f"ок, рынков {len(M)}"); return list(L["events"]), "ок (список рынков Upbit)"
def rss_items():
    """ленты раз в 3 минуты, между ними — прошлый ответ"""
    if time.time() - L["rss_t"] < 180: return list(L["rss"])
    o = []
    for n, u in RSS.items():
        try:
            r = S.get(u, timeout=15); b = r.content
            if r.status_code != 200: mark(n, f"HTTP {r.status_code}"); continue
            for i in list(ET.fromstring(b[b.find(b"<"):]).iter("item"))[:20]:
                p = i.findtext("pubDate"); ts = None
                try: ts = int(email.utils.parsedate_to_datetime(p).timestamp()) if p else None
                except Exception: pass
                o.append({"src": f"rss:{n}", "title": re.sub(r"<[^>]+>", " ", i.findtext("title") or "").strip()[:300], "ts": ts, "url": (i.findtext("link") or "").strip()})
            mark(n, "ок")
        except Exception as e: mark(n, type(e).__name__)
    L.update(rss=o, rss_t=time.time()); return list(o)
PLAN = (("xbdl", "posts", lambda: []), ("xreg", "ann_binance", ann_binance), ("xbase", "tg_posts", new_listings), ("xdelist", "fetch_tg", upbit_items), ("xnews", "src_tg", rss_items), ("xtga", "page", lambda ch, before=None: ([], True)))
def patch():
    """Подменить чтение каналов. Только по слову владельца."""
    for m, f, g in PLAN:
        M = sys.modules.get(m)
        if M is not None and hasattr(M, f) and getattr(M, f) is not g: setattr(M, "_tg_" + f, getattr(M, f)); setattr(M, f, g); L["заменено"].append(f"{m}.{f}")
    log.info("xopen: заменено %s", L["заменено"])
def unpatch():
    for m, f, g in PLAN:
        M = sys.modules.get(m)
        if M is not None and hasattr(M, "_tg_" + f): setattr(M, f, getattr(M, "_tg_" + f)); delattr(M, "_tg_" + f)
    L["заменено"] = []
def compare():
    """Скорость, которую модули уже измерили сами: канал против страницы Binance, секунды"""
    X = sys.modules.get("xbdl"); D = getattr(X, "L", {}) if X else {}; md = lambda v: None if not v else sorted(v)[len(v) // 2]; return {"канал Telegram": md(D.get("tg_lag")), "сверок канала": len(D.get("tg_lag") or []), "страница Binance": md(D.get("cms_lag")), "сверок страницы": len(D.get("cms_lag") or [])}

@mm.app.route("/open")
def open_page():
    if request.args.get("t") != mm.STATS_TOKEN: return "forbidden", 403
    return jsonify({"версия": VERSION, "включено": ON, "заменено": L["заменено"], "что_заменит": [f"{m}.{f}" for m, f, _ in PLAN], "ответы": L["ответы"], "события_Upbit": L["events"][-10:], "задержка_объявлений_Binance_с": compare()})

if ON: patch()
