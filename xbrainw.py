# xbrainw.py — СТОРОЖ ЭКСПЕРТА (19.12, аудит → «да» владельца, п. 7). НИЧЕГО НЕ ТОРГУЕТ.
#   Эксперт v2 работает на GitHub цепочкой (каждые ~10 мин круг, research-results/brain/run_log.json). Расписание GitHub
#   ненадёжно (19.12: за ночь 4 запуска из ~34, за 5 ч — ни одного), а если цепочка оборвётся — этого никто не заметит.
#   Раз в 5 минут бот читает время последнего круга (маленький run_log.json, не тяжёлый cards.json):
#     молчит > XBW_STALE_MIN (30) мин → тревога в Telegram (повтор не чаще XBW_REPEAT_H (3) ч);
#     после тревоги снова работает → «✅ эксперт снова работает».
#   Страница (?t=STATS_TOKEN или READ_TOKEN): /brainw — состояние (JSON). XBW_ON=0 — выключить.
import os, time, threading, logging
import requests
from flask import request, jsonify
import mm_scanner as mm

VERSION = "xbrainw v1.0 · 19.12"
ON = os.environ.get("XBW_ON", "1") == "1"
URL = os.environ.get("XBW_URL", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/brain/run_log.json")
STALE = float(os.environ.get("XBW_STALE_MIN", "30")) * 60
REPEAT = float(os.environ.get("XBW_REPEAT_H", "3")) * 3600
STEP = 300
log = logging.getLogger("xbrainw")
L = {"last_circle": None, "checked": None, "alert_at": None, "alerts": 0, "err": None, "ok_job": None}
LOCK = threading.RLock()

def lt(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3 * 3600)) if t else "—"

def fetch():
    r = requests.get(URL, params={"_": int(time.time())}, timeout=30)
    r.raise_for_status(); d = r.json()
    ok = all((v or {}).get("ok") for v in (d.get("jobs") or {}).values()) if d.get("jobs") else None
    return int(d.get("t") or 0), ok

def check(now=None):
    """Один шаг сторожа. → текст отправленного сообщения или None."""
    now = now or time.time()
    try:
        t, ok = fetch()
    except Exception as e:
        with LOCK: L["err"] = str(e)[:150]; L["checked"] = int(now)
        return None
    msg = None
    with LOCK:
        L.update({"last_circle": t, "checked": int(now), "err": None, "ok_job": ok})
        age = now - t if t else 1e9
        if age > STALE:
            if not L["alert_at"] or now - L["alert_at"] >= REPEAT:
                msg = (f"⚠️ Эксперт на GitHub молчит {int(age // 60)} мин (последний круг {lt(t)} Мск) — цепочка могла оборваться. "
                       "Запуск вручную: GitHub → Actions → brain → Run workflow.")
                L["alert_at"] = now; L["alerts"] += 1
        elif L["alert_at"]:
            msg = f"✅ Эксперт снова работает: последний круг {lt(t)} Мск."
            L["alert_at"] = None
    if msg:
        try: mm.tg(msg)
        except Exception as e: log.warning("tg: %s", e)
    return msg

def loop():
    time.sleep(120)
    while True:
        try: check()
        except Exception: log.exception("xbrainw")
        time.sleep(STEP)

def ok_token():
    return request.args.get("t") == mm.STATS_TOKEN               # READ_TOKEN подменяется на STATS_TOKEN в mm (только чтение)

@mm.app.route("/brainw")
def brainw_page():
    if not ok_token(): return "forbidden", 403
    with LOCK:
        age = (time.time() - L["last_circle"]) / 60 if L["last_circle"] else None
        return jsonify({"версия": VERSION, "вкл": ON, "последний_круг": lt(L["last_circle"]),
                        "минут_назад": round(age) if age is not None else None, "проверено": lt(L["checked"]),
                        "тревога_с": lt(L["alert_at"]), "тревог": L["alerts"], "круг_без_ошибки": L["ok_job"], "ошибка": L["err"]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xbrainw").start()
