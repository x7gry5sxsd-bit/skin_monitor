# mm_scanner.py — v2: спред «заявка → продажа» на MC + спрос и стабильность по Skinport (только данные)
import os, re, sys, time, hmac, html, threading, logging
from urllib.parse import parse_qs, quote
import requests
import psycopg2
from psycopg2.extras import execute_values
from flask import Flask, jsonify, request

def env(k, d=""):
    return os.getenv(k, d).strip()

DB_URL = env("DATABASE_URL")
TG_TOKEN = env("TG_BOT_TOKEN")
if TG_TOKEN.startswith("bot"):
    TG_TOKEN = TG_TOKEN[3:]
TG_CHAT = env("TG_CHAT_ID")
STATS_TOKEN = env("STATS_TOKEN")                # главный ключ: страницы и управление
READ_TOKEN = env("READ_TOKEN")                  # ключ только для чтения отчётов (см. _read_only_token ниже)

GAMES = {"cs2": ("https://market.csgo.com", 730), "dota2": ("https://market.dota2.net", 570),
         "rust": ("https://rust.tm", 252490), "tf2": ("https://tf2.tm", 440)}
ENABLED = [g.strip() for g in env("GAMES", "cs2,dota2,rust,tf2").split(",") if g.strip()]
MIN_PRICE = float(env("MIN_PRICE_USD", "0.5"))
MAX_PRICE = float(env("MAX_PRICE_USD", "300"))
MIN_VOL = int(env("MIN_VOL", "10"))            # мин. лотов в продаже на MC
MIN_SALES7 = int(env("MIN_SALES7", "30"))      # мин. продаж за 7 дней (Skinport) — спрос
MAX_RANGE7 = float(env("MAX_RANGE7", "0.3"))   # макс. разброс цены за 7 дней — риск холда
SELL_FEE = float(env("SELL_FEE", "0.05"))      # 5% с продажи на MC
MIN_EDGE = float(env("MIN_EDGE", "0.03"))
SCAN_MIN = float(env("SCAN_MIN", "30"))
HIST_H = float(env("HIST_H", "2"))             # как часто обновлять историю Skinport
REPORT_H = float(env("REPORT_H", "6"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("mm")

# ───── (30.12) Ключи не выходят наружу: ни в журнал Render, ни в ответы страниц ─────
#   Было: ключ чтения подменялся на главный, и /history вставляла главный в ссылки; ключи из адресов (?t=…) писались в журнал;
#   ошибка сети при отправке в Telegram содержала адрес с ключом бота. Теперь всё, что уходит в журнал, и каждый ответ проходят чистку.
_SECRET_NAME = re.compile(r"KEY|SECRET|TOKEN|PASS|PRIVATE|SEED|MNEMONIC|DATABASE_URL")
_SECRETS = sorted({v.strip() for k, v in os.environ.items() if _SECRET_NAME.search(k.upper()) and len(v.strip()) >= 12}
                  - {STATS_TOKEN, READ_TOKEN}, key=len, reverse=True)
_RX_BOT = re.compile(r"bot\d{6,}:[A-Za-z0-9_\-]+")                                        # и обрезанный ключ Telegram тоже
_RX_ARG = re.compile(r"([?&](?:api[_-]?key|token|auth_token|signature|sign)=)[^&\s\"'<>]+", re.I)
_RX_T = re.compile(r"([?&]t=)[^&\s\"'<>]+")

def mask(text):
    """Текст без ключей — для журнала и сообщений об ошибках."""
    text = str(text)
    for v in _SECRETS:
        if v in text: text = text.replace(v, "***")
    for v in (STATS_TOKEN, READ_TOKEN):
        if len(v) >= 6 and v in text: text = text.replace(v, "***")
    return _RX_T.sub(r"\1***", _RX_ARG.sub(r"\1***", _RX_BOT.sub("bot***", text)))

class _SafeFormatter(logging.Formatter):
    def format(self, record):
        return mask(super().format(record))            # вместе с текстом ошибки (traceback)

for _h in logging.getLogger().handlers:
    _h.setFormatter(_SafeFormatter("%(asctime)s %(levelname)s %(message)s"))
for _n, _v in (("STATS_TOKEN", STATS_TOKEN), ("READ_TOKEN", READ_TOKEN)):
    if _v and len(_v) < 24:
        log.warning("%s короткий — замените на 32 знака и больше", _n)
if STATS_TOKEN and STATS_TOKEN == READ_TOKEN:
    log.error("READ_TOKEN совпадает с STATS_TOKEN — это должны быть два разных ключа")

if not DB_URL:
    raise SystemExit("DATABASE_URL пустой")
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 uspex-mm", "Accept-Encoding": "br, gzip"})
STATE = {"src": {}, "hist": {}, "hist_ts": {}, "last_scan": 0, "last_counts": {},
         "funnel": {}, "probe": {}, "last_report": 0}

# ───── Telegram: очередь с повторами и журнал доставки (12.12) ─────
#   Раньше: один запрос, при ошибке сообщение терялось молча (сбой сети, 429 «слишком часто», текст > 4096 знаков).
#   Теперь tg() кладёт текст в очередь и сразу возвращается (живые модули не ждут сеть); отдельный поток шлёт по порядку,
#   режет длинные тексты, повторяет до 5 раз (429 — ждёт retry_after), пишет каждый итог в журнал TG_LOG (/alerts).
import collections, queue as _queue
TG_MAX = 4000
TG_Q = _queue.Queue(maxsize=1000)
TG_LOG = collections.deque(maxlen=300)
TG_STAT = {"в_очередь": 0, "доставлено": 0, "не_доставлено": 0, "очередь_полна": 0, "нет_настроек": 0, "старт": int(time.time())}
_TG_THREAD = {"t": None}
_TG_LOCK = threading.Lock()

def _chunks(text):
    text = str(text)
    if len(text) <= TG_MAX:
        return [text]
    out, cur = [], ""
    for line in text.split("\n"):
        while len(line) > TG_MAX:
            if cur: out.append(cur); cur = ""
            out.append(line[:TG_MAX]); line = line[TG_MAX:]
        if len(cur) + len(line) + 1 > TG_MAX:
            out.append(cur); cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur: out.append(cur)
    return out

def tg_send(text, tries=5):
    """Синхронная отправка одного куска с повторами. → (ok, message_id или None, причина)."""
    why = None
    for k in range(tries):
        try:
            r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                              json={"chat_id": TG_CHAT, "text": text, "disable_web_page_preview": True}, timeout=15)
            if r.status_code == 200:
                return True, (r.json().get("result") or {}).get("message_id"), None
            why = f"HTTP {r.status_code}: {mask(r.text)[:150]}"
            if r.status_code == 429:
                wait = float(((r.json() or {}).get("parameters") or {}).get("retry_after") or 5)
                time.sleep(min(60, wait + 1)); continue
            if 400 <= r.status_code < 500:
                break                                  # ошибка запроса (чат, токен, текст) — повтор не поможет
        except (requests.RequestException, ValueError) as e:
            why = f"{type(e).__name__}: {mask(e)[:120]}"
        time.sleep(min(30, 2 ** k))
    return False, None, why

def _tg_record(text, ok, mid, why, queued_at):
    TG_LOG.append({"t": int(time.time()), "ждало_с": round(time.time() - queued_at, 1), "ok": ok, "id": mid,
                   "ошибка": why, "текст": text[:80]})
    TG_STAT["доставлено" if ok else "не_доставлено"] += 1
    if not ok:
        log.error("tg НЕ ДОСТАВЛЕНО (%s): %s", why, text[:120])

def _tg_worker():
    while True:
        text, queued_at = TG_Q.get()
        try:
            ok, mid, why = tg_send(text)
            _tg_record(text, ok, mid, why, queued_at)
        except Exception as e:                         # поток отправки не должен умирать
            log.exception("tg worker")
        time.sleep(0.05)

# (14.12) Чистка Telegram: в чат идут только модули с живыми деньгами и здоровьем системы (TG_ALLOW, «*» — все).
#   Остальное (бумага, исследования) не теряется: журнал TG_HIDDEN на /alerts, итоги — в ежедневной сводке /daily.
#   Сообщения, где нужно решение человека (пауза, стоп не сработал, закрыто вручную?, ошибка), получают метку 👉.
TG_ALLOW = {x.strip() for x in env("TG_ALLOW", "mm_scanner,tm_bot,xupbit,xshortlive,xbdl,xhedge,xhealth,xsys,xdaily,xexec_api,xbal").split(",") if x.strip()}
TG_HIDDEN = collections.deque(maxlen=300)
TG_ACT = ("пауза", "⛔", "не сработал", "закрыл сам", "ошибк", "вручную")

def tg(text):
    """Поставить сообщение в очередь на отправку (не блокирует)."""
    try:
        src = sys._getframe(1).f_globals.get("__name__", "?")
    except Exception:
        src = "?"
    if "*" not in TG_ALLOW and src not in TG_ALLOW:
        TG_STAT["скрыто"] = TG_STAT.get("скрыто", 0) + 1
        TG_HIDDEN.append({"t": int(time.time()), "модуль": src, "текст": str(text)[:200]})
        return
    if any(w in str(text).lower() for w in TG_ACT) and not str(text).startswith("👉"):
        text = "👉 НУЖНО ВАШЕ РЕШЕНИЕ\n" + str(text)
    if not (TG_TOKEN and TG_CHAT):
        TG_STAT["нет_настроек"] += 1
        TG_LOG.append({"t": int(time.time()), "ok": False, "ошибка": "нет TG_BOT_TOKEN или TG_CHAT_ID", "текст": str(text)[:80]})
        return
    with _TG_LOCK:
        if _TG_THREAD["t"] is None or not _TG_THREAD["t"].is_alive():
            _TG_THREAD["t"] = threading.Thread(target=_tg_worker, daemon=True, name="tg-sender"); _TG_THREAD["t"].start()
    for part in _chunks(text):
        try:
            TG_Q.put_nowait((part, time.time())); TG_STAT["в_очередь"] += 1
        except _queue.Full:
            TG_STAT["очередь_полна"] += 1
            log.error("tg очередь полна — сообщение потеряно: %s", part[:120])

def tg_now(text):
    """Отправить сразу и вернуть подтверждение Telegram (для проверок доставки). → [(ok, message_id, причина)]."""
    if not (TG_TOKEN and TG_CHAT):
        return [(False, None, "нет TG_BOT_TOKEN или TG_CHAT_ID")]
    out = []
    for part in _chunks(text):
        t0 = time.time(); res = tg_send(part); _tg_record(part, *res, t0); out.append(res)
    return out

def db(sql, rows=None, fetch=False):
    conn = psycopg2.connect(DB_URL, connect_timeout=20)
    try:
        with conn:
            with conn.cursor() as cur:
                if rows is not None:
                    execute_values(cur, sql, rows, page_size=1000)
                else:
                    cur.execute(sql)
                return cur.fetchall() if fetch else None
    finally:
        conn.close()

db("""CREATE TABLE IF NOT EXISTS mm2(ts BIGINT, game TEXT, name TEXT, bid REAL, ask REAL,
      vol INT, sales7 INT, range7 REAL, edge REAL)""")
db("CREATE INDEX IF NOT EXISTS mm2_ts ON mm2(ts)")

def mc_prices(base, path):
    try:
        r = S.get(f"{base}/api/v2/prices/{path}", timeout=60)
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}"
        d = r.json()
    except Exception as e:
        return None, type(e).__name__
    items = d.get("items") if isinstance(d, dict) else None
    if isinstance(items, dict):
        items = list(items.values())
    out = {}
    for it in items or []:
        try:
            p, v = float(it.get("price") or 0), int(float(it.get("volume") or 0))
        except (TypeError, ValueError):
            continue
        if it.get("market_hash_name") and p > 0:
            out[it["market_hash_name"]] = (p, v)
    return out, f"ok {len(out)}"

def sp_hist(app):
    try:
        r = S.get("https://api.skinport.com/v1/sales/history",
                  params={"app_id": app, "currency": "USD"}, timeout=120)
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}"
        d = r.json()
    except Exception as e:
        return None, type(e).__name__
    out = {}
    for it in d or []:
        w = it.get("last_7_days") or {}
        med = w.get("median")
        if med:
            out[it["market_hash_name"]] = (int(w.get("volume") or 0), float(med),
                                           float(w.get("min") or 0), float(w.get("max") or 0))
    return out, f"ok {len(out)}"

def scan():
    now, rows, per = int(time.time()), [], {}
    for g in ENABLED:
        if g not in GAMES:
            continue
        base, app = GAMES[g]
        if now - STATE["hist_ts"].get(g, 0) >= HIST_H * 3600:
            h, s = sp_hist(app)
            STATE["src"][g + "_skinport"] = s
            if h:
                STATE["hist"][g], STATE["hist_ts"][g] = h, now
            time.sleep(40)                      # лимит Skinport: 8 запросов / 5 мин
        hist = STATE["hist"].get(g, {})
        asks, s1 = mc_prices(base, "USD.json")
        bids, s2 = mc_prices(base, "orders/USD.json")
        STATE["src"][g] = f"asks {s1} | bids {s2}"
        if not asks or not bids:
            continue
        if g == "cs2":
            STATE["probe"] = {"ask": asks.get("Glove Case"), "bid": bids.get("Glove Case"),
                              "skinport": hist.get("Glove Case")}
        f = {"spread": 0, "demand": 0, "stable": 0}
        for n, (ask, vol) in asks.items():
            b = bids.get(n)
            if not b or not (MIN_PRICE <= ask <= MAX_PRICE) or vol < MIN_VOL or b[0] >= ask:
                continue
            e = ask * 0.998 * (1 - SELL_FEE) / (b[0] * 1.002) - 1
            if e < MIN_EDGE or e > 0.6 or b[0] < 0.5 * ask:
                continue
            f["spread"] += 1
            hs = hist.get(n)
            if not hs or hs[0] < MIN_SALES7:
                continue
            f["demand"] += 1
            sales7, med, lo, hi = hs
            rng = (hi - lo) / med if med else 9
            if rng > MAX_RANGE7 or not (0.5 <= ask / med <= 2.0):
                continue
            f["stable"] += 1
            rows.append((now, g, n, b[0], ask, vol, sales7, rng, e))
        per[g], STATE["funnel"][g] = f["stable"], f
    if rows:
        db("INSERT INTO mm2 VALUES %s", rows)
    STATE.update(last_scan=now, last_counts=per)
    log.info("scan: %s | funnel %s", per, STATE["funnel"])

def top_rows(limit):
    day = int(time.time()) - 86400
    return db(f"""SELECT game, name, COUNT(*), AVG(edge), MIN(sales7), MAX(range7),
        AVG(bid), AVG(ask), AVG(edge * ask * sales7 / 7.0) AS score
        FROM mm2 WHERE ts > {day} GROUP BY game, name HAVING COUNT(*) >= 3
        ORDER BY score DESC LIMIT {limit}""", fetch=True)

def report():
    top = top_rows(12)
    lines = [f"📊 MC маркетмейкинг, 24ч: спред ≥{MIN_EDGE*100:.0f}%, продаж ≥{MIN_SALES7}/нед, "
             f"разброс ≤{MAX_RANGE7*100:.0f}%", f"Воронка: {STATE['funnel']}"]
    for g, n, hits, e, s7, rng, bid, ask, sc in top:
        lines.append(f"{g} | {n} | +{e*100:.1f}% | {s7}/нед | ±{rng*100:.0f}% | "
                     f"${bid:.2f}→${ask:.2f}")
    tg("\n".join(lines))

def loop():
    tg("🟢 MM scanner v2 запущен (спред + спрос + стабильность)")
    while True:
        t0 = time.time()
        try:
            scan()
            if not STATE["last_report"]:
                STATE["last_report"] = time.time()
            elif time.time() - STATE["last_report"] >= REPORT_H * 3600:
                report()
                STATE["last_report"] = time.time()
        except Exception:
            log.exception("scan error")
        time.sleep(max(60, SCAN_MIN * 60 - (time.time() - t0)))

app = Flask(__name__)

# READ_TOKEN — второй ключ только для чтения отчётов (можно давать ассистенту/другим).
# Пускает лишь GET без побочных действий; управление (close/pause/resume/test, ключи,
# отправка в Telegram, сброс счётчиков) по-прежнему только с STATS_TOKEN.
# (30.12) Ключ можно прислать и заголовком X-Key — тогда он не попадает в адрес и в журнал запросов Render.
_RO_DENY_LAST = {"close", "pause", "resume", "test", "ask", "keys", "dump", "myip", "config"}
_RO_DENY_ARGS = {"tg", "go", "day", "set", "reset"}          # (30.12) set — /balance?set=1 меняет точку отсчёта капитала

def _same(a, b):
    return bool(a and b) and hmac.compare_digest(a.encode(), b.encode())

def given_key():
    """Ключ так, как его прислали. Только его можно вставлять в ссылки страниц: request.args["t"] для ключа чтения подменён."""
    return ((parse_qs(request.environ.get("QUERY_STRING", "")).get("t") or [""])[0] or request.headers.get("X-Key", "")).strip()

@app.before_request
def _read_only_token():
    key = given_key(); ro = _same(key, READ_TOKEN) and bool(STATS_TOKEN)
    request.environ["skin.ro"] = ro
    if ro:
        path = request.path.rstrip("/")
        if (request.method != "GET" or path.rsplit("/", 1)[-1] in _RO_DENY_LAST
                or path.startswith(("/data", "/hedge")) or _RO_DENY_ARGS & set(request.args)):
            return "forbidden (read-only token)", 403
    if ro or (_same(key, STATS_TOKEN) and "t" not in request.args):
        args = request.args.copy()
        args["t"] = STATS_TOKEN                          # страницы сверяют только главный ключ
        request.args = args
    return None

@app.after_request
def _no_secrets_out(resp):
    """Последний рубеж: главный ключ не уходит тому, кто пришёл с ключом чтения; прочие ключи не уходят никому."""
    resp.headers["Referrer-Policy"] = "no-referrer"          # чужие сайты (картинки, ссылки) не видят адрес с ключом
    resp.headers["Cache-Control"] = "no-store"
    if resp.direct_passthrough or resp.is_streamed:
        return resp
    old = body = resp.get_data()
    if request.environ.get("skin.ro") and len(STATS_TOKEN) >= 6:
        for f in (str, quote, html.escape):
            body = body.replace(f(STATS_TOKEN).encode(), f(READ_TOKEN).encode())
        if body != old:
            log.warning("страница %s пыталась показать главный ключ — заменён на ключ чтения", request.path)
    for v in _SECRETS:
        if v.encode() in body: body = body.replace(v.encode(), b"***")
    if b"bot" in body: body = re.sub(rb"bot\d{6,}:[A-Za-z0-9_\-]+", b"bot***", body)
    if body != old:
        resp.set_data(body)
    return resp

@app.route("/")
def health():
    return "ok"

@app.route("/alerts")
def alerts_page():
    """Журнал доставки Telegram: сколько ушло, что не дошло и почему (?t=STATS_TOKEN или READ_TOKEN)."""
    if not (STATS_TOKEN and request.args.get("t") == STATS_TOKEN):
        return "forbidden", 403
    bad = [x for x in TG_LOG if not x["ok"]]
    return jsonify({"настроено": bool(TG_TOKEN and TG_CHAT), "счётчики": TG_STAT, "в_очереди_сейчас": TG_Q.qsize(),
                    "поток_отправки_жив": bool(_TG_THREAD["t"] and _TG_THREAD["t"].is_alive()),
                    "не_доставлено_последние": bad[-30:], "последние": list(TG_LOG)[-30:],
                    "скрыто_из_telegram": {"пускаю_модули": sorted(TG_ALLOW), "последние": list(TG_HIDDEN)[-40:]}})

@app.route("/alerts/test")
def alerts_test():
    """Тест доставки: шлёт сообщение и показывает подтверждение Telegram (message_id). Только STATS_TOKEN."""
    if not (STATS_TOKEN and request.args.get("t") == STATS_TOKEN):
        return "forbidden", 403
    res = tg_now(f"✅ Тест доставки алертов · {time.strftime('%d.%m %H:%M:%S', time.gmtime())} UTC")
    return jsonify({"доставлено": all(r[0] for r in res), "telegram_message_id": [r[1] for r in res], "ошибка": [r[2] for r in res if r[2]]})

@app.route("/stats")
def stats():
    if not STATS_TOKEN or request.args.get("t") != STATS_TOKEN:
        return "forbidden", 403
    return jsonify({
        "last_scan": STATE["last_scan"], "sources": STATE["src"], "funnel": STATE["funnel"],
        "probe_glove_case": STATE["probe"],
        "top_24h": [{"game": g, "name": n, "hours": round(h * SCAN_MIN / 60, 1),
                     "edge": round(e, 4), "sales7": s7, "range7": round(r, 3),
                     "bid": round(b, 2), "ask": round(a, 2), "score": round(sc, 2)}
                    for g, n, h, e, s7, r, b, a, sc in top_rows(30)],
    })

if env("MM_SCAN", "0") == "1":                     # скины выключены (05.11); MM_SCAN=1 — включить сканер скинов
    threading.Thread(target=loop, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
