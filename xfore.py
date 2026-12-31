# xfore.py — 🌦 СЛУЖБА ПРОГНОЗОВ, страница (31.12.2026). Прогнозы пишутся и сверяются на GitHub (ветка claude/forecast-live), чтобы не мешать живым модулям. НИЧЕГО НЕ ТОРГУЕТ.
#   Каждый прогноз — одна фраза, которую можно проверить: монета, цена сейчас, срок, выше или ниже, вероятность, границы, отмена, причина. Сроки: 1, 5, 15 минут, 1 час, 4 часа, сутки.
#   Раз в 60 секунд берёт log/now.json. Главная мера — честность: обещала 64%, значит, и сбываться должно около 64 из 100. Доход здесь не считается.
#   Telegram: раз в час самые ясные прогнозы (от 55%), не больше восьми: до четырёх сторон и до четырёх касаний. Слабые видны на странице с пометкой.
#   Касание — «дойдёт ли до уровня за срок»: это служба видит острее всего. Уровень — один обычный ход монеты за этот срок.
#   Как устроена общая картина и чем проверена: docs/FRONT.md. Страницы: /fore, /fore/brief, /fore/log. Выключатель XFORE_ON=0.
import html, logging, os, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm

log = logging.getLogger("xfore")
VERSION = "xfore v1.0 · 31.12"
ON = os.environ.get("XFORE_ON", "1") == "1"
REPO, BR, FILE = "x7gry5sxsd-bit/skin_monitor", "claude/forecast-live", "log/now.json"
API, RAW = f"https://api.github.com/repos/{REPO}/contents/{FILE}", f"https://raw.githubusercontent.com/{REPO}/{BR}/{FILE}"
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
L, LOCK = {}, threading.RLock()
HZ = (1, 5, 15, 60, 240, 1440); NAME = {1: "1 минуту", 5: "5 минут", 15: "15 минут", 60: "1 час", 240: "4 часа", 1440: "сутки"}; SHORT = {1: "1 мин", 5: "5 мин", 15: "15 мин", 60: "1 час", 240: "4 часа", 1440: "сутки"}
MIN_N = 300

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))
def esc(x): return html.escape(str(x), quote=True)
def num(v, d=None): return ("—" if v is None else f"{v:.{d}f}" if d is not None else f"{v:.10g}").replace(".", ",").replace("-", "−")
def pp(v): return "—" if v is None else f"{v * 100:.0f}%"
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def fetch():
    """Сначала API (свежее), при отказе или лимите — обычная ссылка: она отстаёт до 5 минут."""
    for u, p, h in ((API, {"ref": BR}, {"Accept": "application/vnd.github.raw+json"}), (RAW, None, {})):
        try: r = S.get(u, params=p, headers=h, timeout=15); d = r.json() if r.status_code == 200 else None
        except Exception: d = None
        if isinstance(d, dict) and d.get("t"): return d
    return None

def phrase(g):
    """Одна фраза, которую можно проверить."""
    if g.get("вид") == "касание": return (f"{g['c']}, сейчас {num(g['px'])}. За {NAME[g['h']]} {'поднимется до' if g['вверх'] else 'опустится до'} {num(g['уровень'])} или {'выше' if g['вверх'] else 'ниже'}, вероятность {pp(g['p'])} (обычно {pp(g['обычно'])}). В конце срока жду {num(g['lo'])}–{num(g['hi'])}. Вижу это, потому что: {g['почему']}.")
    return (f"{g['c']}, сейчас {num(g['px'])}. Через {NAME[g['h']]} {'выше' if g['вверх'] else 'ниже'}, вероятность {pp(g['p'])}. Ожидаю {num(g['lo'])}–{num(g['hi'])}. Отменю, если {'ниже' if g['вверх'] else 'выше'} {num(g['отмена'])}. Вижу это, потому что: {g['почему']}.")

def clear(d, now):
    """Самые ясные для сообщения: не слабые, записаны недавно, сначала самые уверенные."""
    Z = [g for g in d.get("сейчас") or [] if not g.get("слабый") and g["h"] >= 60 and now - g["t"] < 900]; a = sorted((g for g in Z if g.get("вид") != "касание"), key=lambda g: -g["p"]); b = sorted((g for g in Z if g.get("вид") == "касание"), key=lambda g: -g["p"] / g["обычно"])
    one = lambda q, k: [g for i, g in enumerate(q) if k(g) not in {k(x) for x in q[:i]}][:4]; return one(a, lambda g: g["c"]) + one(b, lambda g: (g["c"], g["вверх"]))      # по одному на монету

def step(now=None, d=None, tell=None):
    now = now or time.time(); d = d or fetch()
    if not d: L["err"] = "файл записи не прочитал"; return False
    with LOCK: L["d"] = d; L.pop("err", None); sent = L.setdefault("sent", {}); z = [g for g in clear(d, now) if g["id"] not in sent]
    if z and now - L.get("said", 0) >= 3000:
        L["said"] = now
        for g in z: sent[g["id"]] = now
        (tell or send)("🌦 САМЫЕ ЯСНЫЕ ПРОГНОЗЫ\n\n" + "\n\n".join(("🌊 " if g.get("вид") == "касание" else "⬆️ " if g["вверх"] else "⬇️ ") + phrase(g) for g in z) + "\n\n🌊 — дойдёт ли до уровня, это вижу лучше всего. Выше или ниже от часа и дольше — пока гипотеза. Сделок не открываю. Все сроки и сверка: /fore")
    for k in [k for k, t in sent.items() if now - t > 90000]: sent.pop(k)
    return True

def send(t): mm.tg(t)                                                              # зовётся отсюда, чтобы отправитель был xfore

def loop():
    time.sleep(100); mm.TG_ALLOW.add("xfore")                                       # владелец просил сообщение о самых ясных прогнозах (31.12)
    while True:
        try: step()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xfore")
        time.sleep(75)

def status(now):
    d = L.get("d")
    if not d: return "Файл записи ещё не прочитан." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Запись {lt(d['t'])} Мск, монет {d['монет']}, версия «{d['версия']}», прогнозов наружу {d['написано']}." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 25 else "")

def honest(v):
    """Словами: держит ли срок обещание."""
    if v["n"] < MIN_N: return f"рано судить: {v['n']} из {MIN_N}"
    x = (v["верно"] - v["обещал"]) * 100; return "держит слово" if abs(x) <= 5 else "обещает больше, чем сбывается" if x < 0 else "сбывается чаще обещанного"

def brief():
    if not ON: return "выключен (XFORE_ON=0)"
    now = time.time(); d = L.get("d") or {}; o = [f"🌦 СЛУЖБА ПРОГНОЗОВ · {VERSION}", status(now), ""]
    o += [("слабый · " if g["слабый"] else "") + phrase(g) for g in (d.get("сейчас") or [])[:12]] + [""] + [f"{SHORT[v['мин']]}: прогнозов {v['n']}, обещала {pp(v['обещал'])}, сбылось {pp(v['верно'])}; самые ясные {pp(v['ясных обещал'])} → {pp(v['ясных верно'])}; {honest(v)}" for v in d.get("таблица") or []]
    return "\n".join(o)

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.w{border-style:dashed;opacity:.85}.b{font-size:20px;font-weight:700}.m{opacity:.75;font-size:15px}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;white-space:nowrap}</style>"

def card(g, now):
    left = max(0, (g["t"] + g["h"] * 60 - now) / 60); w = f"{left:.0f} мин" if left < 90 else f"{left / 60:.1f} ч".replace(".", ",")
    return f"<div class='c{' w' if g['слабый'] else ''}'><div class=b>{'🌊' if g.get('вид') == 'касание' else ''}{'⬆️' if g['вверх'] else '⬇️'} {esc(g['c'])}, {SHORT[g['h']]}: {pp(g['p'])}</div>{esc(phrase(g))}<div class=m>Записан {lt(g['t'], '%d.%m %H:%M')} Мск, осталось {w}{' · слабый' if g['слабый'] else ''}{' · ОТМЕНЁН ' + lt(g['отменён'], '%H:%M') + ', сверю в срок' if g.get('отменён') else ''}</div></div>"

@mm.app.route("/fore")
def fore_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        d = L.get("d") or {}; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Служба прогнозов</title>" + CSS + f"<h1>Служба прогнозов</h1><div class=m>{esc(status(now))} Сделок нет.</div>"
        if d:
            Z = [g for g in d.get("сейчас") or [] if g["t"] + g["h"] * 60 > now]; A = sorted((g for g in Z if not g["слабый"] and g.get("вид") != "касание"), key=lambda g: -g["p"]); K = sorted((g for g in Z if not g["слабый"] and g.get("вид") == "касание"), key=lambda g: -g["p"] / g["обычно"]); W = [g for g in Z if g["слабый"]]
            b += "<h2>Выше или ниже: самые ясные</h2><p class=m>Проверено слабое зрение на 1–15 минутах. От часа до суток это гипотеза: её проверяет живой счёт.</p>" + ("".join(card(g, now) for g in A[:10]) or "<p>Ясных прогнозов стороны сейчас нет: все слабее 55%. Это честный ответ: сторону видно хуже всего.</p>")
            b += "<h2>Дойдёт ли до уровня</h2><p class=m>Это служба видит острее всего. Показываю, когда вероятность вдвое выше обычной.</p>" + ("".join(card(g, now) for g in K[:10]) or "<p>Сейчас таких нет: рынок спокоен.</p>")
            b += "<h2>Держит ли служба слово</h2><p class=m>Обещала 64%, значит, и сбываться должно около 64 из 100. Счёт по всем монетам. Решение о честности — 21.01.2027.</p><div class=s><table><tr><th>Срок<th>Прогнозов<th>Обещала<th>Сбылось<th>Ясные 5%: обещала<th>Сбылось<th>Внутри границ (нужно 80%)<th>«Куда шло»<th>«Как рынок»<th>Вывод</tr>" + "".join(f"<tr><td>{SHORT[v['мин']]}<td>{v['n']}<td>{num(v['обещал'] * 100, 1)}%<td><b>{num(v['верно'] * 100, 1)}%</b><td>{num(v['ясных обещал'] * 100, 1)}%<td><b>{num(v['ясных верно'] * 100, 1)}%</b><td>{pp(v['внутри'])}<td>{num(v['куда шло'] * 100, 1)}%<td>{num(v['как рынок'] * 100, 1)}%<td>{esc(honest(v))}</tr>" for v in d.get("таблица") or []) + "</table></div>"
            V = [v for v in d.get("таблица") or [] if v.get("к")]
            if V: b += "<h2>Дойдёт ли до уровня: счёт</h2><div class=s><table><tr><th>Срок<th>Прогнозов<th>Обещала<th>Сбылось<th>Ясные: обещала<th>Сбылось<th>Сколько ясных<th>Точнее простой частоты на</tr>" + "".join(f"<tr><td>{SHORT[v['мин']]}<td>{k['n']}<td>{pp(k['обещал'])}<td><b>{pp(k['было'])}</b><td>{pp(k['ясных обещал']) if k['ясных'] else '—'}<td><b>{pp(k['ясных было']) if k['ясных'] else '—'}</b><td>{k['ясных']}<td>{num(k['лучше простого'] * 100, 1)}%</tr>" for v in V for k in [v["к"]]) + "</table></div>"
            R = [g for g in (d.get("итоги") or [])[::-1] if g.get("верно") is not None][:40]; b += "<h2>Что вышло</h2>" + ("<div class=s><table><tr><th>Записан, Мск<th>Монета<th>Срок<th>Прогноз<th>Обещала<th>Было<th>Стало<th>Ход<th>Итог<th>В границах</tr>" + "".join(f"<tr><td>{lt(g['t'])}<td><b>{esc(g['c'])}</b><td>{SHORT[g['h']]}<td>{('дойдёт до ' + num(g['уровень'])) if g.get('вид') == 'касание' else 'выше' if g['вверх'] else 'ниже'}{', слабый' if g['слабый'] else ''}<td>{pp(g['p'])}<td>{num(g['px'])}<td>{num(g.get('конец'))}<td>{num(None if g.get('ход') is None else g['ход'] * 100, 2)}%<td>{'✅ верно' if g['верно'] else '❌ промах'}{', был отменён' if g.get('отменён') else ''}<td>{'—' if g.get('внутри') is None else 'да' if g['внутри'] else 'нет'}</tr>" for g in R) + "</table></div>" if R else "<p>Первые итоги появятся через минуту после первых прогнозов.</p>")
            if W: b += "<h2>Слабые: чуть лучше монетки</h2>" + "".join(card(g, now) for g in W[:12])
    return b

@mm.app.route("/fore/brief")
def fore_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/fore/log")
def fore_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "состояние": status(time.time()), "запись": L.get("d")})

if ON:
    threading.Thread(target=loop, daemon=True, name="xfore").start()
