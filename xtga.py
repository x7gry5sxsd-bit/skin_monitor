# xtga.py — АРХИВ ПУБЛИЧНЫХ TELEGRAM-КАНАЛОВ (06.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Для проверки «разницы языков» и «медленных новостей» нужна история новостей с точным временем — бесплатно её даёт
#   веб-просмотр t.me/s/<канал>: 20 постов на страницу, листаем назад параметром ?before=<id>. Время поста — до секунды.
#   1) Проба: для каждого канала из XTG_CH — есть ли публичный просмотр, номер последнего поста.
#   2) История: листаем назад до XTG_SINCE (по умолчанию 2025-12-01) или XTG_MAXP страниц на канал; 1 запрос в XTG_GAP с.
#   3) Дальше — новые посты раз в XTG_LIVE с (для замера задержки вперёд).
#   Хранение: таблица tg_arc (канал, номер, время, текст до 400 знаков). Страницы (?t=STATS_TOKEN): /tga/status, /tga/dump.
#   XTG_ON=0 — выключить. Память: держим только текущую страницу.
import os, re, time, json, html, threading, logging, datetime as dt
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xtga v1 · 06.12"
ON = env("XTG_ON", "1") == "1"
CH = [c.strip() for c in env("XTG_CH",
      # быстрые англ. ленты
      "WatcherGuru,tree_news_feed,BWEnews,wublockchainenglish,CoinNessGL,cointelegraph,lookonchain,whale_alert_io,"
      # китайские
      "wublockchain,BlockBeats,theblockbeats,PANewsLab,foresightnews,Odaily_News,odailychina,ChainCatcher,jinsecaijing,"
      # корейские
      "coinness_kr,coinnesskr,blockmedia,tokenpost_kr,"
      # биржи
      "binance_announcements,OKXAnnouncements,bybit_announcements,gateio_announcements,bitget_announcements,kucoin_news,"
      # безопасность
      "PeckShieldAlert,CertiKAlert,cyvers_alerts,SlowMistTeam").split(",") if c.strip()]
SINCE = int(dt.datetime.fromisoformat(env("XTG_SINCE", "2025-12-01")).replace(tzinfo=dt.timezone.utc).timestamp())
MAXP = int(env("XTG_MAXP", "900")); GAP = float(env("XTG_GAP", "1.5")); LIVE = int(env("XTG_LIVE", "60"))
log = logging.getLogger("xtga")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "text/html"})
ST = {"ch": {}, "state": "ожидание", "req": 0, "err": None}

try:
    xpaper.q("CREATE TABLE IF NOT EXISTS tg_arc(ch TEXT, id BIGINT, t BIGINT, txt TEXT, PRIMARY KEY (ch, id))")
except Exception:
    log.exception("xtga table")

def page(ch, before=None):
    url = f"https://t.me/s/{ch}" + (f"?before={before}" if before else "")
    r = S.get(url, timeout=25); ST["req"] += 1
    if r.status_code != 200: raise RuntimeError(f"HTTP {r.status_code}")
    out = []
    for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
        pid = re.search(r'data-post="[^"/]+/(\d+)"', blk)
        tm = re.search(r'<time datetime="([^"]+)"', blk)
        tx = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
        if not pid or not tm: continue
        t = int(dt.datetime.fromisoformat(tm.group(1)).timestamp())
        txt = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", " ", tx.group(1)))).strip() if tx else ""
        out.append((int(pid.group(1)), t, re.sub(r"\s+", " ", txt)[:400]))
    return out, ("tgme_channel_info" in r.text or "tgme_widget_message" in r.text)

def store(ch, rows):
    for i, t, txt in rows:
        try:
            xpaper.q("INSERT INTO tg_arc VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING", (ch, i, t, txt))
        except Exception:
            log.exception("xtga store")

def oldest(ch):
    r = xpaper.q("SELECT min(id), min(t), max(id), count(*) FROM tg_arc WHERE ch = %s", (ch,), fetch=True)
    return r[0] if r else (None, None, None, 0)

def backfill():
    ST["state"] = "проба каналов"
    alive = []
    for ch in CH:
        try:
            rows, ok_ = page(ch)
            ST["ch"][ch] = {"есть": bool(rows), "последний": rows[-1][0] if rows else None}
            if rows: store(ch, rows); alive.append(ch)
        except Exception as e:
            ST["ch"][ch] = {"есть": False, "ошибка": str(e)[:80]}
        time.sleep(GAP)
    ST["state"] = "история"
    pages = {ch: 0 for ch in alive}; done = set()
    while len(done) < len(alive):                     # по кругу, чтобы все каналы шли параллельно
        for ch in alive:
            if ch in done: continue
            mn, mt, mx, n = oldest(ch)
            if not mn or (mt and mt < SINCE) or pages[ch] >= MAXP or mn <= 1:
                done.add(ch); continue
            try:
                rows, _ = page(ch, before=mn)
                if not rows: done.add(ch); continue
                store(ch, rows); pages[ch] += 1
            except Exception as e:
                ST["err"] = f"{ch}: {str(e)[:80]}"; time.sleep(10)
            time.sleep(GAP)
    ST["state"] = "вперёд"

def forward():
    while True:
        for ch, s in list(ST["ch"].items()):
            if not s.get("есть"): continue
            try:
                rows, _ = page(ch); store(ch, rows)
            except Exception as e:
                ST["err"] = f"{ch}: {str(e)[:80]}"
            time.sleep(1)
        time.sleep(LIVE)

def loop():
    time.sleep(180)
    try:
        backfill()
    except Exception as e:
        ST["err"] = str(e)[:150]; log.exception("xtga")
    forward()

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/tga/status")
def tga_status():
    if not ok(): return "forbidden", 403
    rows = xpaper.q("SELECT ch, count(*), min(t), max(t) FROM tg_arc GROUP BY ch ORDER BY ch", fetch=True)
    f = lambda t: dt.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d %H:%M") if t else None
    return jsonify({"версия": VERSION, "состояние": ST["state"], "запросов": ST["req"], "ошибка": ST["err"], "проба": ST["ch"],
                    "в_базе": {ch: {"постов": n, "с": f(a), "по": f(b)} for ch, n, a, b in rows}})

@mm.app.route("/tga/dump")
def tga_dump():
    if not ok(): return "forbidden", 403
    ch = request.args.get("ch", ""); part = int(request.args.get("part", 0)); size = int(request.args.get("size", 5000))
    rows = xpaper.q("SELECT id, t, txt FROM tg_arc WHERE ch = %s ORDER BY id LIMIT %s OFFSET %s", (ch, size, part * size), fetch=True)
    return mm.app.response_class(json.dumps(rows, ensure_ascii=False), mimetype="application/json")

if ON:
    threading.Thread(target=loop, daemon=True).start()
