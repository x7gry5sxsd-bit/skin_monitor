# xlive.py — ⏱ ЖИВЫЕ МИНУТЫ, страница (31.12.2026). Сам рынок не слушает: запись идёт на GitHub (ветка claude/minutes-live), чтобы не мешать живым модулям. НИЧЕГО НЕ ТОРГУЕТ.
#   Раз в 75 секунд берёт готовый файл minutes/now.json: что прогнозируется сейчас, чем кончилось, счёт каждого голоса, экзамен до 21.01.2027.
#   В Telegram шлёт только прогнозы, сказанные ВСЛУХ и не старше 3 минут. Голос говорит вслух, когда его свежий живой доход после издержек уверенно больше нуля. Иначе молчит.
#   Правила: minutes/PREREG.md в той ветке. Страницы: /live, /live/brief, /live/log. Выключатель XLIVE_ON=0.
import html, logging, os, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm

log = logging.getLogger("xlive")
VERSION = "xlive v1.0 · 31.12"
ON = os.environ.get("XLIVE_ON", "1") == "1"
REPO, BR, FILE = "x7gry5sxsd-bit/skin_monitor", "claude/minutes-live", "minutes/now.json"
API, RAW = f"https://api.github.com/repos/{REPO}/contents/{FILE}", f"https://raw.githubusercontent.com/{REPO}/{BR}/{FILE}"
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
L, LOCK = {}, threading.RLock()
WHO = {"отставание": "робот-арбитражёр подтянет Gate к другой бирже", "обязан": "человек дал роботу задание на Hyperliquid", "вынос": "толпу вынесло за минуту, ждём возврат"}
CANCEL = {"отставание": "другая биржа вернётся сама, а Gate останется на месте", "обязан": "задание отменят: так кончаются 6 из 10", "вынос": "следующая минута продолжит вынос"}

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))
def pc(v, d=2): return "нет" if v is None else f"{v * 100:+.{d}f}%".replace(".", ",").replace("-", "−")
def esc(x): return html.escape(str(x), quote=True)
def num(v): return str(v).replace(".", ",").replace("-", "−")
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def fetch():
    """Сначала API (свежее), при отказе или лимите — обычная ссылка: она отстаёт до 5 минут."""
    for u, p, h in ((API, {"ref": BR}, {"Accept": "application/vnd.github.raw+json"}), (RAW, None, {})):
        try: r = S.get(u, params=p, headers=h, timeout=15); d = r.json() if r.status_code == 200 else None
        except Exception: d = None
        if isinstance(d, dict) and d.get("t"): return d
    return None

def words(g):
    k = g["г"].split()[0]; return (f"{g['c']}: {'ВВЕРХ' if g['s'] > 0 else 'ВНИЗ'} на {g['h']} мин. 🟡 ГИПОТЕЗА\nВ среднем остаётся {pc(g['жду'])} после издержек, круг стоит {pc(g['цена_круга']).lstrip('+')}.\nУзнала: {WHO.get(k, k)} ({g['кто']}).\nОтменит: {CANCEL.get(k, 'обратный ход')}.\nЗаписано {lt(g['t'], '%H:%M:%S')} Мск.")

def step(now=None, d=None, tell=None):
    now = now or time.time(); d = d or fetch()
    if not d: L["err"] = "файл записи не прочитал"; return False
    with LOCK: L["d"] = d; L.pop("err", None); sent = L.setdefault("sent", {})
    z = [g for g in d.get("сейчас") or [] if g.get("вслух") and now - g["t"] < 180 and (g["c"], g["t"]) not in sent]
    for g in z: sent[g["c"], g["t"]] = now
    for k in [k for k, t in sent.items() if now - t > 3600]: sent.pop(k)
    if z: (tell or send)("⏱ ЖИВЫЕ МИНУТЫ\n\n" + "\n\n".join(words(g) for g in z[:5]) + "\n\nСделок не открываю. Итоги и промахи: /live")
    return True

def send(t): mm.tg(t)                                                              # зовётся отсюда, чтобы отправитель был xlive

def loop():
    time.sleep(90); mm.TG_ALLOW.add("xlive")                                        # владелец просил говорить, когда видит (31.12)
    while True:
        try: step()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xlive")
        time.sleep(75)

def status(now):
    d = L.get("d")
    if not d: return "Файл записи ещё не прочитан." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Запись {lt(d['t'])} Мск, монет {d['монет']}, сверено прогнозов {d['всего']}." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 20 else "")

def exam(d):
    e = d.get("экзамен") or {}; n = e.get("сказано", 0); return f"Экзамен {e.get('итог', 'идёт')}: вслух сказано {n}, решение {e.get('решение', '')}." + (f" Остаётся {pc(e.get('остаётся'))}, t {num(e.get('t'))}, пустышка {pc(e.get('пустышка'))}." if n else " Пока молчу: ни один голос не зарабатывает больше издержек.")

def brief():
    if not ON: return "выключен (XLIVE_ON=0)"
    now = time.time(); d = L.get("d") or {}; o = [f"⏱ ЖИВЫЕ МИНУТЫ · {VERSION}", status(now)]
    if d: o += [exam(d), ""] + [f"{v['голос']}, {v['мин']} мин: {v['n']} прогнозов, верно {v['верно'] * 100:.0f}%, ход {pc(v['ход'])}, остаётся {pc(v['остаётся'])}, пустышка {pc(v['пустышка'])}" for v in d.get("голоса") or []]; z = [g for g in d.get("сейчас") or [] if g.get("вслух")]; o += [""] + [words(g) for g in z]
    return "\n".join(o)

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.m{opacity:.75;font-size:15px}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;white-space:nowrap}</style>"

def row(g, now):
    h = str(g["h"]); q = (g.get("и") or {}).get(h); return f"<tr><td>{lt(g['t'], '%d.%m %H:%M:%S')}<td><b>{esc(g['c'])}</b><td>{'вверх' if g['s'] > 0 else 'вниз'}<td>{h}<td>{esc(g['г'])}<td>{esc(g['кто'])}<td>{pc(g['жду'])}<td>" + ("ждёт" if h not in (g.get("и") or {}) else "не сверил" if q is None else f"{pc(q[0])}, {'верно' if q[1] > 0 else 'промах' if q[1] < 0 else 'на месте'}") + f"<td>{'вслух' if g.get('вслух') else 'тень'}</tr>"

@mm.app.route("/live")
def live_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        d = L.get("d") or {}; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Живые минуты</title>" + CSS + f"<h1>Живые минуты</h1><div class=m>{esc(status(now))} Сделок нет.</div>"
        if d:
            z = [g for g in d.get("сейчас") or [] if g.get("вслух")]; b += f"<div class=c><b>{esc(exam(d))}</b><br>Правила записаны 31.12.2026 и не меняются.</div>" + "".join(f"<div class=c>{esc(words(g)).replace(chr(10), '<br>')}</div>" for g in z)
            th = "<tr><th>Когда, Мск<th>Монета<th>Куда<th>Минут<th>Голос<th>Кого узнала<th>Ждала<th>Вышло<th>Как</tr>"
            b += "<h2>Счёт голосов</h2><p class=m>«Остаётся» — после настоящих цен стакана и комиссии 0,10%. Пустышка — те же моменты, сторона случайна.</p><div class=s><table><tr><th>Голос<th>Минут<th>Прогнозов<th>Монет<th>Верно<th>Ход<th>Остаётся<th>t<th>Пустышка<th>Худший</tr>" + "".join(f"<tr><td>{esc(v['голос'])}<td>{v['мин']}<td>{v['n']}<td>{v['монет']}<td>{v['верно'] * 100:.0f}%<td>{pc(v['ход'])}<td><b>{pc(v['остаётся'])}</b><td>{'—' if v['t'] is None else num(v['t'])}<td>{pc(v['пустышка'])}<td>{pc(v['худший'], 1)}</tr>" for v in d.get("голоса") or []) + "</table></div>"
            b += "<h2>Последние итоги вместе с промахами</h2><div class=s><table>" + th + "".join(row(g, now) for g in (d.get("итоги") or [])[::-1][:40]) + "</table></div><h2>Ждут исхода</h2><div class=s><table>" + th + "".join(row(g, now) for g in (d.get("сейчас") or [])[:20]) + "</table></div>"
    return b

@mm.app.route("/live/brief")
def live_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/live/log")
def live_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "состояние": status(time.time()), "запись": L.get("d")})

if ON:
    threading.Thread(target=loop, daemon=True, name="xlive").start()
