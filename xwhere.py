# xwhere.py — 🧭 КУДА (01.01.2027). Живой мозг на потоках Gate: буря → имя ситуации до исхода → кто вынужден → вверх, вниз или «не знаю». Каждой буре паспорт. НИЧЕГО НЕ ТОРГУЕТ.
#   Считает GitHub (ветка claude/where-live, правила PREREG_LIVE.md, запись claude/where-state), сервер только показывает. Без ИИ и без ключей. Разбор — docs/WHERE.md.
#   Telegram: пока голос не доказан — одна строка в день. Доказанный голос говорит сам: вход и итог ответом, в общем пределе дня с «Решением» и «Учеником».
#   Страницы: раздел «Куда» на /decide, подробно /where (и /where/log). Выключатель XWHERE_ON=0.
import json, logging, os, sys, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay, xdecide as D

log = logging.getLogger("xwhere")
VERSION = "xwhere v1.0 · 01.01"
ON = os.environ.get("XWHERE_ON", "1") == "1"
BR, FILE, KEY = "claude/where-state", "where.json", "xwhere"; L = {"tg": {}}
esc, num, pc = D.esc, xsay.num, D.pc
def up(d): return "вверх" if d > 0 else "вниз"
def arrow(s): return "🔺 вверх" if s > 0 else "🔻 вниз" if s < 0 else "не знаю"
def proven(d, k): return bool(((d.get("экзамен") or {}).get(k) or {}).get("доказан"))
def load(): r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); L.update({k: v for k, v in (json.loads(r[0][0]) if r else {}).items() if k in ("tg", "день")}); L["loaded"] = 1
def save():
    if L.get("loaded"): xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, json.dumps({k: L.get(k) for k in ("tg", "день")}, ensure_ascii=False)))
def step(now=None, d=None, post=None):
    now = now or time.time()
    if d is None: h, d = xsay.fresh(BR, FILE, L.get("sha")); L["sha"] = h
    if not d: L["err"] = None if L.get("d") else "запись не прочитал"; return False
    L["d"] = d; L["err"] = None; ch = False
    if now - d["t"] > 900: return False
    for g in d.get("закрытые") or []:
        if L["tg"].get(g["id"]) and D.say(bye(g), L["tg"][g["id"]], now, post): L["tg"].pop(g["id"]); ch = True
    for g in d.get("открытые") or []:
        if proven(d, g["голос"]) and g["id"] not in L["tg"] and now - g["t1"] < 300 and D.left(now) > 1:
            i = D.say(hello(g), None, now, post)
            if i: L["tg"][g["id"]] = i; ch = True
    x = d.get("день")
    if x and L.get("день") != x["день"]:
        if L.get("день") is None and now - d["начало"] > 2 * 86400 or D.say(line(x), None, now, post): L["день"] = x["день"]; ch = True
    return ch
def levels(g): return [("Вход", num(g["px"])), ("Тейк", num(g["тейк"]) if g.get("тейк") else "по сроку"), ("Стоп", num(g["стоп"])), ("Не позже", D.lt(g["T"], "%H:%M") + " Мск")]
def hello(g): return "\n".join([f"🧭 Куда, бумага: {g['c']} {arrow(g['s'])}", f"Кто вынужден: {g['кто']}", f"Шанс {100 * g['p']:.0f} из 100"] + [f"{k}: {v}" for k, v in levels(g)] + [f"Отменит: {g['отменит']}", D.END_])
def bye(g): return f"{'✅' if g['итог'] > 0 else '❌'} Бумага, {g['c']}: {pc(g['итог'])} после издержек, вышли: {g['почему']}.\n{D.END_}"
def line(x):
    o = [f"🧭 Бумага, «Куда» за {x['день'][8:]}.{x['день'][5:7]}."]
    if x.get("главная"): o.append(f"Главная ситуация: {x['главная'][0]}, ход {up(x['главная'][1])}, бурь {x['главная'][2]}.")
    if x.get("видно"): n, e, p, q = x["видно"]; o.append(f"Виднее всего: {n}, ход {up(e)} → {'вверх' if p > .5 else 'вниз'} {100 * max(p, 1 - p):.0f} из 100 ({q} четвертей часа).")
    o.append(f"Стрелок {x['сделок']}, верных {x['верно']}." + (f" Был прав: {x['прав']}." if x.get("прав") else "") + (f" Обманулся: {x['обманулся']}." if x.get("обманулся") else "") if x.get("сделок") else "Стрелок не было: ни одна ситуация не подошла."); return " ".join(o)
def loop():
    time.sleep(125)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xwhere load"); time.sleep(60)
    while True:
        try:
            if step(): save(); D.save()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xwhere")
        time.sleep(40)

# ───────────── страница ─────────────
def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; z = d.get("задержка"); return f"Слушает {d['монет']} монет, бурь за сутки {d['сутки']}." + (f" От биржи до решения {z['медиана'] / 1000:.1f}".replace(".", ",") + " с." if z else "") + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 12 else "")
def card(g, d): return f"<div class=c><div class=big>{esc(g['c'])} {arrow(g['s'])}{'' if proven(d, g['голос']) else ', наблюдаю'}</div><div>Кто вынужден: {esc(g['кто'])}.</div><div class=g>" + "".join(f"<div class=m>{k}<b>{esc(v)}</b></div>" for k, v in [("Шанс", f"{100 * g['p']:.0f} из 100")] + levels(g)) + f"</div><div class=m>{'⚠️ Причина сломалась: ' + esc(g['сломалась'][2]) if g.get('сломалась') else 'Отменит: ' + esc(g['отменит'])}.</div></div>"
def storms(z): return D.tab(("Буря", "Куда", "С тех пор", "Ситуация и кто вынужден"), [(f"{x['c']} {up(x['d'])} {100 * abs(x['ход']):.1f}%".replace(".", ","), arrow(x["s"]), pc(x.get("сейчас")), f"{x['ситуация'][0].upper() + x['ситуация'][1:]}. {x['кто'][0].upper() + x['кто'][1:]}.") for x in z])
def voices(d):
    o = []
    for k, v in (d.get("экзамен") or {}).items(): o.append((("✅ " if v["доказан"] else "") + v["имя"], f"{100 * v['верно']:.0f}" if v.get("верно") is not None else "—", f"{100 * v['обещал']:.0f}" if v.get("обещал") else "—", pc(v["остаток"], 2) if v["четвертей"] else "—", pc(v.get("случайная"), 2), f"{v['четвертей']}/200"))
    return D.tab(("Голос", "Случаев", "Верно", "Обещал", "На сделку", "Случайная"), [(x[0], x[5], *x[1:5]) for x in o])
def sits(d):
    T = d.get("ситуации") or []; r = lambda x: (x["ситуация"], x["четвертей"], f"{100 * x['вверх15']:.0f}", pc(x["ср15"], 2), f"{100 * x['вверх60']:.0f}" if x.get("вверх60") is not None else "—", pc(x.get("ср60"), 2)); H = ("Ситуация", "Случаев", "Вверх через 15 мин", "Ход", "Через час", "Ход "); return "".join(f"<h2>После хода {n}</h2>" + D.tab(H, [r(x) for x in T if x["ход"] == e], "n") for e, n in ((1, "вверх"), (-1, "вниз")) if any(x["ход"] == e for x in T))
def money(d):
    a = d["счета"]; s = d.get("сторона"); return D.tab(("Бумажный счёт", "Из 100 $"), [(n, D.usd(a[k])) for n, k in (("Мозг", "мозг"), ("Такая же монета наугад", "случайная"), ("Обратная стрелка", "обратная"))], "n") + (f"<div class=m>Голос «сторона» на тех же бурях: верно {100 * s['верно']:.0f} из 100, случаев {s['четвертей']}.</div>" if s else "")
def section(now=None, full=False):
    now = now or time.time(); M = sys.modules.get("xmovie"); return voices_part(now, full) + (M.section(now) if M and M.ON else "")     # 🎬 рядом своим счётом живёт динамичная стрелка
def voices_part(now, full):
    d = L.get("d"); b = f"<h2>🧭 Куда</h2><div class=m>{esc(status(now))} Бумага: настоящих сделок нет.</div>"
    if not d: return b
    o = d.get("открытые") or []; z = d.get("бури") or []; b += "".join(card(g, d) for g in o[:20 if full else 3]) if o else f"<div class=big>{'Последняя буря: ' + esc(z[0]['c']) + ', ' + esc(z[0]['ситуация']) + '. Куда дальше, не знаю' if z else 'Бурь нет'}</div>"
    b += voices(d) + ("" if all(v["доказан"] for v in (d.get("экзамен") or {}).values()) else "<div class=m>Пока 200 случаев за 7 дней не набрано и деньги не в плюсе, только наблюдаю.</div>") + money(d) + ("" if full else sits(d))
    return b + ("" if full else f"<p><a href='/where?t={esc(request.args.get('t', ''))}'>Бури, ситуации и вопросы мозга</a></p>")
@mm.app.route("/where")
def where_page():
    if not D.ok(): return "forbidden", 403
    d = L.get("d"); b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Куда</title>" + D.CSS + section(None, True).replace("<h2>🧭 Куда</h2>", "<h1>🧭 Куда</h1>")
    if not d: return b
    if d.get("бури"): b += "<h2>Последние бури</h2>" + storms(d["бури"][:15])
    b += sits(d) + ("<div class=m>Сто монет в одну четверть часа — один случай. 50 из 100 — монетка.</div>" if d.get("ситуации") else "")
    if d.get("закрытые"): b += "<h2>Закрытые</h2>" + D.tab(("Монета", "Куда", "Итог", "Если бы вышел, когда причина сломалась", "Почему закрыта", "Случайная"), [(g["c"], arrow(g["s"]), pc(g["итог"]), pc(g.get("если_бы_вышел")), g["почему"], pc(g.get("случайная"))) for g in d["закрытые"][:25]], "n")
    if d.get("вопросы"): b += "<h2>Вопросы ночи</h2>" + D.tab(("Мысль", "Случаев после рождения", "Верно"), [(f"{q['имя']}, ход {up(q['ход'])}: вверх, если «{q['признак']}» {q['вверх_если']} обычного?", q["четвертей"], f"{100 * q['верно']:.0f} из 100" if q.get("верно") is not None else "—") for q in d["вопросы"][::-1]]) + "<div class=m>Считаю только бури после рождения мысли.</div>"
    return b + "<h2>Что было на истории</h2>" + "".join(f"<div>{esc(v['имя'])}: {esc(v['история'])}.</div>" for v in (d.get("экзамен") or {}).values()) + (f"<p class=m>Сбои: {esc(', '.join(f'{k} — {v}' for k, v in d['сбои'].items() if v))}.</p>" if any((d.get("сбои") or {}).values()) else "")
@mm.app.route("/where/log")
def where_log():
    if not D.ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "ошибка": L.get("err"), "запись": L.get("d")})

if ON: threading.Thread(target=loop, daemon=True, name="xwhere").start()
