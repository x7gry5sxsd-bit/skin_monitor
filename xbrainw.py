# xbrainw.py — СТОРОЖ ЭКСПЕРТА (19.12, аудит → «да» владельца, п. 7). НИЧЕГО НЕ ТОРГУЕТ.
#   Эксперт v2 работает на GitHub цепочкой (каждые ~10 мин круг, research-results/brain/run_log.json). Расписание GitHub
#   ненадёжно (19.12: за ночь 4 запуска из ~34, за 5 ч — ни одного), а если цепочка оборвётся — этого никто не заметит.
#   Раз в 5 минут бот читает время последнего круга (маленький run_log.json, не тяжёлый cards.json):
#     молчит > XBW_STALE_MIN (30) мин → тревога в Telegram (повтор не чаще XBW_REPEAT_H (3) ч);
#     после тревоги снова работает → «✅ эксперт снова работает».
#   Страница (?t=STATS_TOKEN или READ_TOKEN): /brainw — состояние (JSON). XBW_ON=0 — выключить.
#   v1.1 (19.12 вечер, задача владельца): /brain — каждая точка совета: картинка с разметкой, мнение каждого из 7 экспертов,
#   сценарии, решение и чем закончилось; сверху — тени, разбор пропущенных движений, уроки. Данные — research-results/brain/page.json.
import os, time, threading, logging
import requests
from flask import request, jsonify
import mm_scanner as mm

VERSION = "xbrainw v1.1 · 19.12"
ON = os.environ.get("XBW_ON", "1") == "1"
URL = os.environ.get("XBW_URL", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/brain/run_log.json")
STALE = float(os.environ.get("XBW_STALE_MIN", "30")) * 60
REPEAT = float(os.environ.get("XBW_REPEAT_H", "3")) * 3600
PAGE_URL = os.environ.get("XBW_PAGE", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/brain/page.json")
IMG = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/brain/"
STEP = 300
PAGE = {"t": 0, "d": None}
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

def esc(x):
    import html
    return html.escape(str(x if x is not None else ""))

def page_data():
    if PAGE["d"] is None or time.time() - PAGE["t"] > 300:
        r = requests.get(PAGE_URL, params={"_": int(time.time())}, timeout=30); r.raise_for_status()
        PAGE.update({"t": time.time(), "d": r.json()})
    return PAGE["d"]

def render(d):
    out = ["<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Мозг</title>",
           "<style>body{font-family:system-ui,sans-serif;max-width:980px;margin:auto;padding:12px;background:#fafafa}"
           ".c{background:#fff;border:1px solid #ddd;border-radius:10px;padding:12px;margin:14px 0}img{max-width:100%;border-radius:6px}"
           "td{padding:3px 8px;border-bottom:1px solid #eee;vertical-align:top}.g{color:#2e7d32}.r{color:#c62828}.n{color:#757575}"
           "h2{margin:6px 0}small{color:#666}</style></head><body>",
           f"<h1>🧠 Мозг: решения совета</h1><small>обновлено {lt(d.get('t'))} Мск · теней {d.get('теней')} · ничего не торгует</small>",
           f"<div class='c'><b>Тени (все точки без отбора, после комиссий):</b> {esc(d.get('тени_итог'))}</div>"]
    if d.get("разбор_движений"): out.append(f"<div class='c'><pre style='white-space:pre-wrap'>{esc(d['разбор_движений'])}</pre></div>")
    if d.get("уроки"): out.append("<div class='c'><b>📚 Уроки недели</b><ul>" + "".join(f"<li>{esc(x)}</li>" for x in d["уроки"]) + "</ul></div>")
    for c in d.get("решения") or []:
        dec = c.get("решение") or ""; cls = "g" if dec == "ЛОНГ" else "r" if dec == "ШОРТ" else "n"
        ish = c.get("исход") or {}
        res = f"{esc(ish.get('итог'))} {100 * float(ish.get('р') or 0):+.2f}%" if ish else "ещё идёт / не проверено"
        out.append(f"<div class='c'><h2 class='{cls}'>{esc(dec)} · {esc(str(c.get('монета', ''))[:-5])} · {esc(c.get('пара'))} · {esc(c.get('сетап'))}</h2>"
                   f"<small>{lt(c.get('t'))} Мск · {esc(c.get('модель'))} · вероятность цели 1: {esc(c.get('вероятность'))}% · "
                   f"ожидание: {esc(c.get('ожидание_%'))}% · итог: <b>{res}</b></small>")
        if c.get("картинка"): out.append(f"<p><img src='{IMG}{esc(c['картинка'])}' loading='lazy'></p>")
        if dec in ("ЛОНГ", "ШОРТ"):
            out.append(f"<p>Вход {esc(c.get('вход_от'))}–{esc(c.get('вход_до'))} · цель 1 {esc(c.get('цель1'))} · цель 2 {esc(c.get('цель2'))} · стоп {esc(c.get('стоп'))}</p>")
        out.append(f"<p>{esc(' '.join(c.get('что_произошло') or []))}</p>")
        sc = [x for x in (c.get("сценарии") or []) if isinstance(x, dict)]
        if sc: out.append("<p><b>Сценарии:</b> " + " · ".join(f"{esc(x.get('картина'))} {esc(x.get('вероятность'))}% — {esc(x.get('что_дальше'))}" for x in sc) + "</p>")
        cs = [x for x in (c.get("совет") or []) if isinstance(x, dict)]
        if cs:
            out.append("<table>" + "".join(
                f"<tr><td>{'✅' if str(x.get('голос', '')).upper().startswith('ЗА') else '❌' if str(x.get('голос', '')).upper().startswith('ПРОТ') else '➖'}</td>"
                f"<td><b>{esc(x.get('эксперт'))}</b></td><td>{esc(x.get('довод'))}</td><td>{esc(x.get('уверенность'))}%</td></tr>" for x in cs) + "</table>")
        out.append(f"<p><small>За: {esc(c.get('за'))}<br>Против: {esc(c.get('против'))}<br>Главный риск: {esc(c.get('главный_риск'))}"
                   f"{'<br>Правило: ' + esc(c.get('правило')) if c.get('правило') else ''}{'<br>Разбор: ' + esc(c.get('разбор')) if c.get('разбор') else ''}</small></p></div>")
    out.append("</body></html>")
    return "".join(out)

@mm.app.route("/brain")
def brain_page():
    if not ok_token(): return "forbidden", 403
    try: return render(page_data())
    except Exception as e: return f"нет данных эксперта: {esc(e)}", 503

if ON:
    threading.Thread(target=loop, daemon=True, name="xbrainw").start()
