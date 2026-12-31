# xfore.py — 🌦 СЛУЖБА ПРОГНОЗОВ, страница и сообщения (31.12.2026, v2.1). Прогнозы пишутся и сверяются на GitHub, сервер только показывает. НИЧЕГО НЕ ТОРГУЕТ.
#   «Сейчас» — ветка claude/now-live (правила PREREG_NOW.md): 1, 5 и 15 минут без остановки. Голоса: буря (качнёт ли), затишье (буря выдохлась), сторона (общая картина), первый шаг (куда дальше после рывка), ветер (что движется снаружи и до кого не дошло). Свежая запись — claude/now-state.
#   «Дольше» — ветка claude/forecast-live: час, 4 часа, сутки. Только на странице.
#   Telegram: пускает запись, а не страница: только голоса, доказавшие себя на закрытом времени или вживую на разных днях и движениях рынка. Только редкое и крупное: 5–8 в день, планку держит сама запись. Срок вышел — ответ на то же сообщение. Раз в день, в 21:00 Мск, итог.
#   Чем проверено: docs/FRONT.md и docs/LEAF.md. Страницы: /fore, /fore/brief, /fore/log. Выключатель XFORE_ON=0.
import html, json, logging, os, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay

log = logging.getLogger("xfore")
VERSION = "xfore v2.1 · 31.12"
ON = os.environ.get("XFORE_ON", "1") == "1"
L, LOCK = {}, threading.RLock()
NAME = {1: "1 минуту", 5: "5 минут", 15: "15 минут", 60: "1 час", 240: "4 часа", 1440: "сутки"}; SHORT = {1: "1 мин", 5: "5 мин", 15: "15 мин", 60: "1 час", 240: "4 часа", 1440: "сутки"}
MIN_N = 300; KEY = "fore_v2"; LATE = {1: 35, 5: 100, 15: 240}                     # сколько секунд спустя сообщение ещё честно: дальше срок уже наполовину прошёл
MARK = {"проверено": xsay.OK, "гипотеза": xsay.HYP, "слабый": xsay.WEAK}

def lt(t, f="%d.%m %H:%M"): return xsay.lt(t, f)
def esc(x): return html.escape(str(x), quote=True)
def num(v, d=None): return ("—" if v is None else f"{v:.{d}f}" if d is not None else f"{v:.10g}").replace(".", ",").replace("-", "−")
def pp(v): return "—" if v is None else f"{v * 100:.0f}%"
def ok(): return request.args.get("t") == mm.STATS_TOKEN

# ───────────── «Сейчас»: слова ─────────────
def words(g):
    """Единый формат."""
    if g["г"] == "буря": wait, cancel = f"уйдёт на {num(g['ход_жду'] * 100, 1)}% или дальше, до {xsay.num(g['lo'])} или {xsay.num(g['hi'])}. Куда, не знаю", None
    elif g["г"] == "затишье": wait, cancel = f"останется между {xsay.num(g['lo'])} и {xsay.num(g['hi'])}, это ±{num(g['ход_жду'] * 100, 1)}%", None
    else: wait, cancel = f"{xsay.num(g['lo'])}–{xsay.num(g['hi'])}", f"если {'ниже' if g['s'] > 0 else 'выше'} {xsay.num(g['отмена'])}"
    note = f"Обычно так бывает в {pp(g['обычно'])} случаев" if g["г"] in ("буря", "затишье") else None
    return xsay.card(g["c"], g["s"], g["h"], g["t"], g["px"], g["p"], wait, (g.get("таких", 0), g.get("сбылось", 0)), g["почему"], cancel, MARK.get(g.get("статус"), xsay.HYP), note, "утихнет" if g["г"] == "затишье" else None)

def verdict(g):
    if g.get("верно") is None: return xsay.result(None, g["c"], g["px"], g.get("конец"), None, g["h"])
    if g["г"] == "затишье": return f"{'✅ Сбылось' if g['верно'] else '❌ Промах'}. {g['c']}: было {xsay.num(g['px'])}, стало {xsay.num(g['конец'])}. " + (f"За {g['h']} минут дальше ±{num(g['ход_жду'] * 100, 1)}% не ушла." if g["верно"] else f"Вышла за границу {'вверх' if g['куда'] > 0 else 'вниз'}: буря не кончилась.")
    a = max(1, round((g.get("сверено", g["до"]) - g["t"]) / 60)); tail = (f"Качнуло {'вверх' if g['куда'] > 0 else 'вниз'}, {'меньше минуты' if g['сверено'] - g['t'] < 60 else f'за {a} мин'}." if g["верно"] else f"До {num(g['ход_жду'] * 100, 1)}% не дошла.") if g["г"] == "буря" else ("По дороге прогноз был отменён." if g.get("отменён") else "")
    if g["г"] == "буря" and g["верно"]: q = g["hi"] if g["куда"] > 0 else g["lo"]; return f"✅ Сбылось. {g['c']}: было {xsay.num(g['px'])}, дошла до {xsay.num(q)}, это {xsay.pc(q / g['px'] - 1, 1)}. {tail}"      # уровень, которого коснулась сделка
    return xsay.result(g["верно"], g["c"], g["px"], g["конец"], g["ход"], g["h"], tail)

# ───────────── Telegram ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); d = json.loads(r[0][0]) if r else {}; L.update(sent=d.get("sent") or {}, day=d.get("day"), loaded=1)
def save():
    if L.get("loaded"): xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, json.dumps({"sent": L["sent"], "day": L.get("day")}, ensure_ascii=False)))

def speak(d, now, post=None):
    """Новые прогнозы — сообщением, итоги — ответом на него. → изменилось ли что-то"""
    post = post or (lambda t, r=None: xsay.post(t, "xfore", r, quiet=bool(r))); T = L.setdefault("sent", {}); ch = False; done = {g["id"]: g for g in d.get("итоги") or [] if "верно" in g}
    for k, x in T.items():
        if x.get("итог") is not None or not x.get("id"): continue
        g = done.get(k)
        if g is None and now < x["до"] + 2400: continue
        g = g or dict(x["g"], верно=None); post(verdict(g), x["id"]); x["итог"] = {1: 1, 0: 0}.get(g.get("верно"), -1); ch = True
    for g in sorted(d.get("сейчас") or [], key=lambda g: g["t"]):
        if not g.get("тг") or g["id"] in T or now - g["t"] > LATE.get(g["h"], 100): continue
        m = post(words(g)); T[g["id"]] = {"id": m, "t": g["t"], "до": g["до"], "г": g["г"], "h": g["h"], "p": g["p"], "g": {k: g[k] for k in ("c", "px", "h", "г", "t", "до", "s")}}; ch = True
    for k in [k for k, x in T.items() if now - x["t"] > 3 * 86400]: T.pop(k); ch = True
    return ch

def day_text(d, day):
    """Итог дня: сколько обещала, сколько сбылось."""
    X = [x for x in (L.get("sent") or {}).values() if lt(x["t"], "%Y-%m-%d") == day and x.get("id") and x.get("итог") in (0, 1)]; o = [f"📒 ИТОГ ДНЯ, {day[8:10]}.{day[5:7]}"]
    o.append(f"В Telegram: прогнозов {len(X)}, обещала {sum(x['p'] for x in X):.0f}, сбылось {sum(x['итог'] for x in X)}." if X else "В Telegram сверенных прогнозов сегодня не было."); D = (d.get("дни") or {}).get(day) or {}; o.append("\nВсе ясные прогнозы, вместе со страницей:")
    for k, (n, w, p, m) in sorted(D.items()):
        v, h, c = k.split("|")
        if c == "ясный" and n: o.append(f"{v.capitalize()}, {SHORT[int(h)]}: {n} прогнозов в {m} движениях рынка, обещала {pp(p / n)}, сбылось {pp(w / n)}")
    return "\n".join(o + ["\nЭто точность, а не доход. Сделок не открываю. Подробно: /fore"])

def step(now=None, d=None, post=None):
    now = now or time.time(); h = None
    if d is None: h, d = xsay.fresh("claude/now-state", "now.json", L.get("sha"))
    if d is None:
        if not L.get("d"): L["err"] = "запись не прочитал"
        d = L.get("d")
    else:
        with LOCK: L["d"] = d; L.pop("err", None)
        L["sha"] = h
    if not d: return False
    ch = speak(d, now, post) if now - d["t"] < 1800 else False; day = lt(now, "%Y-%m-%d")
    if lt(now, "%H") >= "21" and L.get("day") != day: L["day"] = day; (post or (lambda t, r=None: xsay.post(t, "xfore", r)))(day_text(d, day)); ch = True
    return ch

def loop():
    time.sleep(100); mm.TG_ALLOW.add("xfore")                                       # владелец просил сообщения о самых ясных прогнозах и ответы с итогом (31.12)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xfore load"); time.sleep(60)
    n = 0
    while True:
        try:
            if step(): save()
            if n % 24 == 0:
                h, x = xsay.fresh("claude/forecast-live", "log/now.json", L.get("sha2"))
                if x: L["old"], L["sha2"] = x, h
        except Exception as e: L["err"] = type(e).__name__; log.exception("xfore")
        n += 1; time.sleep(12)

# ───────────── страница ─────────────
def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Запись {lt(d['t'], '%d.%m %H:%M:%S')} Мск, монет {d['монет']}, прогнозов {d['написано']}." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 5 else "")

def honest(v):
    """Словами: держит ли срок обещание."""
    if v["n"] < MIN_N: return f"рано судить: {v['n']} из {MIN_N}"
    x = (v["верно"] - v["обещал"]) * 100; return "держит слово" if abs(x) <= 5 else "обещает больше, чем сбывается" if x < 0 else "сбывается чаще обещанного"

def now_(d, now): return [g for g in d.get("сейчас") or [] if g["до"] > now]

def brief():
    if not ON: return "выключен (XFORE_ON=0)"
    now = time.time(); d = L.get("d") or {}; return "\n\n".join([f"🌦 СЛУЖБА ПРОГНОЗОВ · {VERSION}\n{status(now)}"] + [words(g) for g in now_(d, now) if not g["слабый"]][:10] + ["\n".join(f"{v['голос'].capitalize()}, {SHORT[v['мин']]}, {v['вид']}: {v['n']} прогнозов в {v['движений']} движениях, обещала {pp(v['обещала'])}, сбылось {pp(v['сбылось'])}, {v['почему']}" for v in d.get("таблица") or [])])

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.w{border-style:dashed;opacity:.85}.b{font-size:20px;font-weight:700}.m{opacity:.75;font-size:15px}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;white-space:nowrap}</style>"

def phrase(g):
    """Одна фраза, которую можно проверить."""
    if g.get("вид") == "касание": return (f"{g['c']}, сейчас {num(g['px'])}. За {NAME[g['h']]} {'поднимется до' if g['вверх'] else 'опустится до'} {num(g['уровень'])} или {'выше' if g['вверх'] else 'ниже'}, вероятность {pp(g['p'])} (обычно {pp(g['обычно'])}). В конце срока жду {num(g['lo'])}–{num(g['hi'])}. Вижу это, потому что: {g['почему']}.")
    return (f"{g['c']}, сейчас {num(g['px'])}. Через {NAME[g['h']]} {'выше' if g['вверх'] else 'ниже'}, вероятность {pp(g['p'])}. Ожидаю {num(g['lo'])}–{num(g['hi'])}. Отменю, если {'ниже' if g['вверх'] else 'выше'} {num(g['отмена'])}. Вижу это, потому что: {g['почему']}.")

def old_card(g, now):
    left = max(0, (g["t"] + g["h"] * 60 - now) / 60); w = f"{left:.0f} мин" if left < 90 else f"{left / 60:.1f} ч".replace(".", ",")
    return f"<div class='c{' w' if g['слабый'] else ''}'><div class=b>{'🌊' if g.get('вид') == 'касание' else ''}{'⬆️' if g['вверх'] else '⬇️'} {esc(g['c'])}, {SHORT[g['h']]}: {pp(g['p'])}</div>{esc(phrase(g))}<div class=m>Записан {lt(g['t'], '%d.%m %H:%M')} Мск, осталось {w}{' · слабый' if g['слабый'] else ''}{' · ОТМЕНЁН ' + lt(g['отменён'], '%H:%M') + ', сверю в срок' if g.get('отменён') else ''}</div></div>"

def box(g, now): return f"<div class='c{' w' if g['слабый'] or g.get('статус') != 'проверено' else ''}'>{esc(words(g)).replace(chr(10), '<br>')}<div class=m>{esc(g['г'])}, записан {lt(g['t'], '%H:%M:%S')} Мск{', отправлен в Telegram' if g.get('тг') else ''}{', ОТМЕНЁН в ' + lt(g['отменён'], '%H:%M:%S') if g.get('отменён') else ''}</div></div>"
def tab(head, rows): return "<div class=s><table><tr>" + "".join(f"<th>{x}" for x in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{x}" for x in r) + "</tr>" for r in rows) + "</table></div>"

@mm.app.route("/fore")
def fore_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        d, x = L.get("d") or {}, L.get("old") or {}; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><meta http-equiv=refresh content=30><title>Служба прогнозов</title>" + CSS + f"<h1>Служба прогнозов</h1><div class=m>{esc(status(now))} Сделок нет.</div>"
        if d:
            Z = now_(d, now)
            for h in (1, 5, 15): z = [g for g in Z if g["h"] == h and not g["слабый"]]; z.sort(key=lambda g: (g.get("статус") != "проверено", -g["p"])); b += f"<h2>На {NAME[h]}</h2>" + ("".join(box(g, now) for g in z[:6]) or "<p>Ясных прогнозов сейчас нет.</p>")
            v = d.get("ветер") or {}
            if v.get("дует"): b += "<h2>Ветер снаружи</h2><p class=m>Индексы, акции, металлы и нефть на той же бирже. Стрелка — куда дуло последние 10 минут.</p>" + tab(("Кто", "За 10 минут", "За минуту"), [(("⬆️ " if x_["десять"] > 0 else "⬇️ ") + esc(x_["имя"]), xsay.pc(x_["десять"], 2), xsay.pc(x_["минута"], 2)) for x_ in sorted(v["дует"], key=lambda q: -abs(q["десять"]))]) + "".join(f"<p><b>{n}:</b> {esc(', '.join(v[k]))}</p>" for n, k in (("Ветер вверх, до них ещё не дошёл", "ждут вверх"), ("Ветер вниз, до них ещё не дошёл", "ждут вниз")) if v.get(k)) + ("<p class=m>Сейчас штиль: снаружи дует слабо, монетам от этого ничего не положено.</p>" if "ждут вверх" in v and not v["ждут вверх"] and not v["ждут вниз"] else "")
            if d.get("планка"): b += f"<p class=m>В Telegram сейчас идут бури от {num(d['планка'] * 100, 1)}% с вероятностью от 70%. Сегодня отправлено {d.get('сегодня_в_тг', 0)}, больше восьми в день не бывает.</p>"
            b += "<h2>Обещала и сбылось</h2><p class=m>Все прогнозы одной четверти часа — одно движение рынка. Сто монет, которые качнул один рынок, не считаются за сто.</p>" + tab(("Голос", "Срок", "Обещала", "Сбылось", "Прогнозов", "Движений", "Дней", "Обычно", "В Telegram"), [(esc(v["голос"]) + ("" if v["вид"] == "ясный" else ", слабый"), SHORT[v["мин"]], pp(v["обещала"]), f"<b>{pp(v['сбылось'])}</b>", v["n"], v["движений"], v["дней"], pp(v["обычно"]), ("да: " if v["тг"] else "нет: ") + esc(v["почему"])) for v in d.get("таблица") or []])
            R = [g for g in (d.get("итоги") or [])[::-1] if g.get("верно") is not None][:40]; b += "<h2>Что вышло</h2>" + (tab(("Монета", "Прогноз", "Срок", "Итог", "Ход", "Обещала", "Было", "Стало", "Записан, Мск"), [(f"<b>{esc(g['c'])}</b>", (f"{'качнёт на' if g['г'] == 'буря' else 'утихнет, до'} {num(g['ход_жду'] * 100, 1)}%" if g["г"] in ("буря", "затишье") else "вверх" if g["s"] > 0 else "вниз") + (", слабый" if g["слабый"] else ""), SHORT[g["h"]], "✅ сбылось" if g["верно"] else "❌ промах", xsay.pc(g["ход"], 2), pp(g["p"]), xsay.num(g["px"]), xsay.num(g["конец"]), lt(g["t"], "%H:%M:%S")) for g in R]) if R else "<p>Первые итоги появятся через минуту после первых прогнозов.</p>")
            if d.get("приборы"): b += "<h2>Какой прибор смотрит на сторону</h2><p class=m>Каждые 5 минут громкие приборы показывают, вверх или вниз. Вывод не раньше 500 движений рынка и t от 3,5.</p>" + tab(("Прибор", "Срок", "Случаев", "Движений", "Верно", "Ход, сотые %", "t"), [(esc(v["прибор"]), SHORT[v["мин"]], v["n"], v["движений"], f"<b>{num(v['верно'] * 100, 1)}%</b>", num(v["ход"] * 1e4, 1), num(v["t"], 1)) for v in d["приборы"]])
            W = [g for g in Z if g["слабый"]]
            if W: b += "<h2>Слабые: чуть лучше монетки</h2>" + "".join(box(g, now) for g in W[:8])
        if x:
            Y = sorted((g for g in x.get("сейчас") or [] if g["h"] >= 60 and g["t"] + g["h"] * 60 > now and not g["слабый"]), key=lambda g: (g["h"], -g["p"])); b += "<h2>Дольше: час, 4 часа, сутки</h2><p class=m>Прежняя служба, в Telegram не идёт. Сторона на этих сроках — гипотеза.</p>" + ("".join(old_card(g, now) for g in Y[:10]) or "<p>Ясных прогнозов сейчас нет.</p>")
            b += tab(("Срок", "Прогнозов", "Обещала", "Сбылось", "Вывод"), [(SHORT[v["мин"]], v["n"], f"{num(v['обещал'] * 100, 1)}%", f"<b>{num(v['верно'] * 100, 1)}%</b>", esc(honest(v))) for v in x.get("таблица") or []])
    return b

@mm.app.route("/fore/brief")
def fore_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/fore/log")
def fore_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "состояние": status(time.time()), "запись": L.get("d"), "дольше": L.get("old"), "в_telegram": L.get("sent")})

if ON:
    threading.Thread(target=loop, daemon=True, name="xfore").start()
