# xmoment.py — ⚡ СЕЙЧАС В МОМЕНТЕ (01.01.2027). Третий раздел страницы «Решение»: кто в буре, что у монеты меняется прямо сейчас, какой закон рынка включился, стрелка или «ждём». НИЧЕГО НЕ ТОРГУЕТ.
#   Считает GitHub (ветка claude/moment-live, правила PREREG_LIVE.md, запись claude/moment-state), сервер только показывает. Без ИИ и без ключей. Разбор — docs/MOMENT.md.
#   Пока стрелка не доказана вживую, пишет «наблюдаю» и молчит в Telegram. Докажет — говорит вместе со всеми, не больше трёх сообщений в день на три счёта.
#   Страницы: раздел на /decide, подробно /decide/now (и /decide/now/log). Выключатель XMOMENT_ON=0.
import logging, math, os, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xsay, xdecide as D

log = logging.getLogger("xmoment")
VERSION = "xmoment v1.0 · 01.01"
ON = os.environ.get("XMOMENT_ON", "1") == "1"
BR, FILE = "claude/moment-state", "moment.json"; L = {"tg": {}}
esc, num, pc = D.esc, xsay.num, D.pc
def up(d): return "вверх" if d > 0 else "вниз"
def proven(d): return bool((d.get("экзамен") or {}).get("доказана"))
def arrow(s): return "🔺 вверх" if s > 0 else "🔻 вниз" if s < 0 else "ждём"
def step(now=None, d=None, post=None):
    now = now or time.time()
    if d is None: h, d = xsay.fresh(BR, FILE, L.get("sha")); L["sha"] = h
    if not d: L["err"] = None if L.get("d") else "запись не прочитал"; return False
    L["d"] = d; L["err"] = None
    if not proven(d) or now - d["t"] > 900: return False                               # «наблюдаю»: в Telegram тишина
    ch = False
    for g in d.get("закрытые") or []:
        if L["tg"].get(g["id"]) and g.get("итог") is not None: i = D.say(f"{'✅' if g['итог'] > 0 else '❌'} {g['c']}: {pc(g['итог'])} после издержек. В моменте.\n{D.END_}", L["tg"].pop(g["id"]), now, post); ch |= bool(i)
    for g in d.get("открытые") or []:
        if g["s"] and g["id"] not in L["tg"] and now - g["t1"] < 300 and D.left(now) > 1: L["tg"][g["id"]] = D.say(hello(g), None, now, post); ch = True
    return ch
def hello(g): return "\n".join([f"⚡ В моменте: {g['c']} {arrow(g['s'])}", f"Вход: {num(g['px'])}", f"Отмена: {num(g['отмена'])}", f"Выход: {num(g['цель'])} или через 4 часа", "Что изменилось: " + "; ".join(g["почему"]) + ".", D.END_])
def loop():
    time.sleep(110)
    while True:
        try:
            if step(): D.save()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xmoment")
        time.sleep(45)

# ───────────── слова и страница ─────────────
def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Круг {D.lt(d['t'])} Мск: монет {d['монет']}, в буре {d['бурь']}." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 12 else "")
def score(d):
    w = d.get("неделя") or {}; return f"За 7 дней мозг угадал {w['верно']} из {w['n']}, монетка угадала бы {w['монетка']:.0f}" if w.get("n") else "Сверок ещё нет"
def exam(d):
    e = d.get("экзамен") or {}
    if e.get("доказана"): return f"Стрелка доказана: {e['решений']} решений за {e['суток']} суток, остаток {pc(e['остаток'], 2)}."
    return f"Стрелка не доказана, поэтому только наблюдаю. Решений {e.get('решений', 0)} из 100, суток {e.get('суток', 0)} из 10, остаток на сделку {pc(e.get('остаток', 0), 2)}, у случайной монеты {pc(e.get('случайная', 0), 2)}."
def storm(x, d):
    """одна буря: что меняется, закон, мнение. Монетка — шанс по одним расстояниям; мнение есть, только если мозг отличается от неё"""
    p, q, v = x["p"], x["q"], x["d"]; side = -v if p > q else v; half = x["край"] * math.exp(-.5 * x["R"] * v)
    s = "Ждём: сторона не видна" if abs(p - q) < .02 else f"Ждём, склоняюсь {up(side)}: {100 * (p if side == -v else 1 - p):.0f} из 100, по одному расстоянию {100 * (q if side == -v else 1 - q):.0f}"
    st = {"идёт": "волна ещё идёт", "откат": "волна отдала четверть", "между": "волна остановилась"}[x["стадия"]]
    return f"<div class=c><div class=big>{esc(x['c'])}: волна {up(v)} {100 * x['R']:.0f}%</div><div class=m>{st}, крайняя точка {x['мин']} мин назад{' · ' + esc(x['мир']) if x.get('мир') else ''}</div><div>Меняется: {esc('; '.join(x['меняется']) or 'ничего заметного')}.</div><div>Закон: {esc('; '.join(x['законы']))}.</div><div><b>{esc(s)}.</b></div><div class=m>Разворот подтвердит цена {num(half)}, продолжение — {num(x['край'])}.</div></div>"
def deal(g, d): return f"<div class=c><div class=big>{esc(g['c'])}: {arrow(g['s'])}{'' if proven(d) else ', наблюдаю'}</div><div class=g>" + "".join(f"<div class=m>{k}<b>{esc(v)}</b></div>" for k, v in (("Вход", num(g["px"])), ("Отмена", num(g["отмена"])), ("Выход", num(g["цель"])), ("Не позже", D.lt(g["t"] + 14400, "%H:%M") + " Мск"))) + f"</div><div>Что изменилось: {esc('; '.join(g['почему']))}.</div></div>"
def section(now=None, full=False):
    now = now or time.time(); d = L.get("d"); b = f"<h2>⚡ Сейчас в моменте</h2><div class=m>{esc(status(now))} Бумага: настоящих сделок нет.</div>"
    if not d: return b
    o = [g for g in d.get("открытые") or [] if g["s"]]; has = {g["c"] for g in o}; z = [x for x in d.get("бури") or [] if x["c"] not in has]; b += f"<div class=big>{esc(score(d))}</div><div class=m>{esc(exam(d))}</div>" + "".join(deal(g, d) for g in o[::-1][:20 if full else 2])
    b += "".join(storm(x, d) for x in z[:30 if full else 3]) if z else "<div>Сейчас сильных бурь нет.</div>"
    return b + ("" if full else f"<p><a href='/decide/now?t={esc(request.args.get('t', ''))}'>Все бури, счёт и вопросы мозга</a></p>")
def table(d): a = d["счета"]; return D.tab(("Счёт на бумаге", "Из 100 $"), [(n, D.usd(a[k])) for n, k in (("Мозг", "мозг"), ("Случайная монета в ту же минуту", "случайная"), ("Обратная стрелка", "обратная"), ("Биткоин, купил и держу", "биткоин")) if k in a], "n")

@mm.app.route("/decide/now")
def now_page():
    if not D.ok(): return "forbidden", 403
    now = time.time(); d = L.get("d"); b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Сейчас в моменте</title>" + D.CSS + section(now, True).replace("<h2>⚡ Сейчас в моменте</h2>", "<h1>⚡ Сейчас в моменте</h1>")
    if not d: return b
    b += "<h2>Деньги на бумаге</h2>" + table(d) + "<div class=m>На каждое решение 2% счёта. Издержки 0,4% вычтены.</div>"
    b += f"<h2>Был ли мозг прав</h2><div>{esc(score(d))}. Монетка знает только расстояния до границ. Польза есть, если мозг угадывает заметно чаще неё.</div>"
    if d.get("дни"): b += D.tab(("День", "Угадал", "Сделок", "Средний итог", "Случайная"), [(x["день"][8:] + "." + x["день"][5:7], f"{x['верно']} из {x['n']}", x["сделок"], pc(x["итог"] / x["сделок"], 2) if x["сделок"] else "—", pc(x["случ"] / x["сделок"], 2) if x["сделок"] else "—") for x in reversed(d["дни"])], "n")
    if d.get("закрытые"): b += "<h2>Последние исходы</h2>" + D.tab(("Монета", "Волна", "Мозг, монетка", "Вышло", "Итог"), [(g["c"], f"{up(g['d'])} {100 * g['R']:.0f}%", f"{100 * g['p']:.0f} и {100 * g['q']:.0f}", "развернулась" if g["разворот"] > 0 else "пошла дальше" if g["разворот"] < 0 else "время вышло", pc(g["итог"], 1) if g["s"] else "не входил") for g in d["закрытые"][:25] if "разворот" in g], "n")
    u = d.get("угол") or {}; b += f"<h2>Отдельная догадка</h2><div>Взлёт от 20%, когда рынок почти стоит, разворачивается чаще монетки. Вживую: {u.get('назад', 0)} из {u.get('n', 0)}, монетка дала бы {u.get('монетка', 0):.0f}. Поверю не раньше 150 случаев за 20 суток.</div>"
    for k in ("вершина", "дно"):
        v = (d.get("голоса") or {}).get(k) or []; H = d["память"][k]
        if v: b += f"<h2>Что мозг слышит: {k}</h2>" + D.tab(("Изменение", "Что обещает", "Вес"), [(a["имя"], "разворот" if a["вес"] > 0 else "волна пойдёт дальше", f"{abs(a['вес']):.3f}".replace(".", ",")) for a in v]) + f"<div class=m>Вес 0,1 сдвигает шанс примерно на 2 из 100. {f'Прошлое весит вдвое меньше через {H} суток' if H < 999 else 'Помнит всё'}. Доверие к себе {100 * d['доверие'][k]:.0f} из 100.</div>"
    if d.get("вопросы"): b += "<h2>Вопросы из промахов</h2>" + D.tab(("Чаще ли ошибаюсь, когда…", "С этим", "Без этого", "Ответ"), [(f"{'вершина' if q['d'] > 0 else 'дно'}: {q['слова']}?", *(f"{n} случаев, {100 * (m or 0):+.0f} к монетке".replace("-", "−") for n, m in (q["с_ним"], q["без"])), q["ответ"]) for q in d["вопросы"][::-1]])
    return b + (f"<p class=m>Сбои: {esc(', '.join(f'{k} — {v}' for k, v in d['сбои'].items() if v))}.</p>" if any((d.get("сбои") or {}).values()) else "")
@mm.app.route("/decide/now/log")
def now_log():
    if not D.ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "ошибка": L.get("err"), "запись": L.get("d")})

if ON: threading.Thread(target=loop, daemon=True, name="xmoment").start()
