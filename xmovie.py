# xmovie.py — 🎬 СТРЕЛКА (02.01.2027). Направление бури как кино: шанс «вверх раньше, чем вниз» пересматривается каждую минуту, видно, что его сдвинуло. НИЧЕГО НЕ ТОРГУЕТ.
#   Считает GitHub (ветка claude/movie-live, правила PREREG_LIVE.md, запись claude/movie-state), сервер только показывает. Мозг — обученная сеть, без ИИ на подписке и без ключей. Разбор — docs/MOVIE.md.
#   Telegram: до доказательства одна строка в день. Доказанная стрелка говорит сама: вход и итог ответом, в общем пределе дня. Время UTC+8.
#   Страницы: внутри раздела «Куда» (/decide и /where), подробно /where/arrow (и /where/arrow/log). Выключатель XMOVIE_ON=0.
import json, logging, os, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay, xdecide as D

log = logging.getLogger("xmovie")
VERSION = "xmovie v1.0 · 02.01"
ON = os.environ.get("XMOVIE_ON", "1") == "1"
BR, FILE, KEY = "claude/movie-state", "movie.json", "xmovie"; L = {"tg": {}}
esc, num, pc, my = D.esc, xsay.num, D.pc, xsay.my
def arrow(s): return "🔺 вверх" if s > 0 else "🔻 вниз" if s < 0 else "не знаю"
def of100(p): return f"{'вверх' if p > .5 else 'вниз'} {100 * max(p, 1 - p):.0f} из 100" if p is not None and round(100 * max(p, 1 - p)) > 50 else "50 на 50"
def short(p): return "50 на 50" if p is None or of100(p) == "50 на 50" else of100(p)[:-7]
def proven(d): return bool((d.get("экзамен") or {}).get("доказан"))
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
        if proven(d) and g["id"] not in L["tg"] and now - g["t1"] < 300 and D.left(now) > 1:
            i = D.say(hello(g), None, now, post)
            if i: L["tg"][g["id"]] = i; ch = True
    x = d.get("день")
    if x and L.get("день") != x["день"] and D.say(line(x), None, now, post): L["день"] = x["день"]; ch = True
    return ch
def levels(g): return [("Вход", num(g["px"])), ("Тейк", num(g["тейк"])), ("Стоп", num(g["стоп"])), ("Не позже", my(g["T"]) + " UTC+8")]
def hello(g): return "\n".join([f"🎬 Бумага: {g['c']} {arrow(g['s'])}", f"Шанс {100 * g['p']:.0f} из 100, минута бури {g['минута']}"] + [f"{k}: {v}" for k, v in levels(g)] + ["Отменит: стрелка перевернётся", D.END_])
def bye(g): return f"{'✅' if g['итог'] > 0 else '❌'} Бумага, {g['c']}: {pc(g['итог'])} после издержек, вышли: {g['почему']}.\n{D.END_}"
def line(x):
    b = x.get("минута"); return f"🎬 Бумага, «Стрелка» за {x['день'][8:]}.{x['день'][5:7]}. Бурь досмотрено {x['фильмов']}. " + (f"Сделок {x['сделок']}, верных {x['верно']}, в среднем {pc(x['итог'], 2)} после издержек." if x.get("сделок") else "Сделок не было.") + (f" Лучшая минута {b[0]}: верно {100 * b[1]:.0f} из 100 ({b[2]} случаев)." if b else "")
def loop():
    time.sleep(140)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xmovie load"); time.sleep(60)
    while True:
        try:
            if step(): save(); D.save()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xmovie")
        time.sleep(40)

# ───────────── страница ─────────────
def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; n = (d.get("сбои") or {}).get("рано: ещё не слышал получаса"); return f"{my(d['t'])} UTC+8. Бурь за сутки {d['сутки']}, смотрит сейчас {sum(1 for x in d['стрелки'] if x['идёт'])}." + (" Ещё слушает первые полчаса." if not d["стрелки"] and not d["досмотрено"] and n else "") + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 12 else "")
def path(v, s):
    """как менялся шанс: минута за минутой, середина — монетка"""
    if len(v) < 2: return ""
    h = max(.06, max(abs(a - .5) for a in v) * 1.1); X = lambda i: 4 + 292 * i / 30; Y = lambda a: 27 - 23 * (a - .5) / h; return f"<svg viewBox='0 0 420 54' role=img aria-label='Шанс вверх по минутам: от {100 * v[0]:.0f} до {100 * v[-1]:.0f} из 100'><line x1=4 x2=296 y1=27 y2=27 stroke=currentColor stroke-opacity=.35 stroke-dasharray='4 4'/><polyline fill=none stroke-width=2 style='stroke:var({'--up' if v[-1] > .5 else '--dn'})' points='" + " ".join(f"{X(i):.1f},{Y(a):.1f}" for i, a in enumerate(v)) + f"'/><circle cx={X(len(v) - 1):.1f} cy={Y(v[-1]):.1f} r=3 style='fill:var({'--up' if v[-1] > .5 else '--dn'})'/><text x=304 y=31>50 — монетка</text></svg>"
def moved(x):
    n, k = x["сдвинуло"]; z = 100 * k; return f"{n} ({'+' if z > 0 else '−'}{abs(z):.1f} к «вверх»)".replace(".", ",") if abs(z) >= .05 else "ничего заметного"
def card(x):
    g = x.get("сделка"); was = of100(x["был"]) if x.get("был") is not None else "—"; h = f"<div class=c><div class=big>{esc(x['c'])} {arrow(g['s'] if g else x['s'])}</div><div class=m>Буря {'вверх' if x['d'] > 0 else 'вниз'} {100 * abs(x['ход']):.1f}% в {my(x['t'])}, ".replace(".", ",", 1) + f"минута {x['минута']}{'' if x['идёт'] else ', фильм окончен'}. С тех пор {pc(x.get('после'))}.</div><div class=g>" + "".join(f"<div class=m>{k}<b>{esc(v)}</b></div>" for k, v in [("Шанс сейчас", of100(x["шанс"])), ("Минуту назад", was)] + (levels(g) if g else [])) + f"</div>{path(x['путь'], x['s'])}<div class=m>Сдвинуло: {esc(moved(x))}.</div>"
    if g: h += f"<div class=m>{'⚠️ Стрелка перевернулась на минуте ' + str(g['переворот'][1]) if g.get('переворот') else 'Отменит: стрелка перевернётся'}. Сейчас {pc(g['s'] * ((g.get('сейчас') or g['px']) / g['px'] - 1))}.</div>"
    return h + "</div>"
def curve(d):
    K = [c for c in d.get("кривая") or [] if c["четвертей"]]; H = {int(a[0]): a for a in (d.get("история") or {}).get("громкие") or []}; M = sorted({c["m"] for c in K} | set(H)); K = {c["m"]: c for c in K}
    return D.tab(("Минута", "История", "Остаток", "Вживую", "Остаток", "Случаев"), [(m, f"{H[m][1]:.1f}".replace(".", ",") if m in H else "—", pc(H[m][2] / 100, 2) if m in H else "—", f"{100 * K[m]['верно']:.0f}" if m in K else "—", pc(K[m]["остаток"], 2) if m in K else "—", K[m]["четвертей"] if m in K else 0) for m in M], "n") if M else ""
def score(d):
    a, b, c = d["счета"], d["экзамен"], d["правило"]; R = [("Стрелка", a["стрелка"], f"{100 * b['верно']:.0f}" if b.get("верно") is not None else "—", f"{100 * b['обещал']:.0f}" if b.get("обещал") else "—", f"{b['четвертей']}/200"), ("За первыми 15 минутами", a["правило"], f"{100 * c['верно']:.0f}" if c.get("верно") is not None else "—", "—", str(c["четвертей"])), ("Такая же монета наугад", a["случайная"], "—", "—", "—"), ("Обратная стрелка", a["обратная"], "—", "—", "—")]; return D.tab(("Бумажный счёт", "Из 100 $", "Случаев", "Верно", "Обещала"), [(n, D.usd(v), z[2], z[0], z[1]) for n, v, *z in R], "n")
def section(now=None, full=False):
    now = now or time.time(); d = L.get("d"); b = f"<h2>🎬 Стрелка: направление бури минута за минутой</h2><div class=m>{esc(status(now))} Бумага: настоящих сделок нет.</div>"
    if not d: return b
    Z = d["стрелки"]; A = [x for x in Z if x.get("сделка") or (x["идёт"] and x["s"])]; b += "".join(card(x) for x in A[:12 if full else 2]) or f"<div class=big>{'Стрелок нет: бури идут, но шанс около монетки' if any(x['идёт'] for x in Z) else 'Бурь нет'}</div>"
    W = [x for x in Z if x["идёт"] and x not in A[:12 if full else 2]][:12 if full else 4]
    if W: b += D.tab(("Буря", "Минута", "Шанс из 100", "Был", "Что сдвинуло"), [(f"{x['c']} {'↑' if x['d'] > 0 else '↓'}", x["минута"], short(x["шанс"]), short(x["был"]) if x.get("был") is not None else "—", moved(x)) for x in W])
    b += score(d) + ("" if proven(d) else "<div class=m>Не доказана: нужно 200 случаев за 7 суток, верных больше половины, деньги в плюсе и лучше случайной монеты.</div>")
    return b + ("" if full else f"<p><a href='/where/arrow?t={esc(request.args.get('t', ''))}'>Все стрелки, кривая по минутам и память</a></p>")
@mm.app.route("/where/arrow")
def arrow_page():
    if not D.ok(): return "forbidden", 403
    d = L.get("d"); b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Стрелка</title>" + D.CSS + section(None, True).replace("<h2>🎬 Стрелка: направление бури минута за минутой</h2>", "<h1>🎬 Стрелка</h1><div>Направление бури минута за минутой.</div>")
    if not d: return b
    b += "<h2>На какой минуте видно направление</h2>" + curve(d) + "<div class=m>Верно из 100, 50 — монетка. История: только громкие 2% минут 2026 года. Вживую: все бури. Остаток: сколько хода осталось после издержек 0,4%. Сто монет в одну четверть часа — один случай.</div>"
    if d.get("честность"): b += "<h2>Говорит и сбывается</h2>" + D.tab(("Говорит", "Сбылось", "Случаев"), [(f"{100 * a:.0f} из 100", f"{100 * q:.0f} из 100", n) for a, q, n in d["честность"]], "n")
    if d.get("закрытые"): b += "<h2>Закрытые</h2>" + D.tab(("Монета", "Куда", "Минута", "Итог", "Если бы вышел на перевороте", "Почему", "Случайная"), [(g["c"], arrow(g["s"]), g["минута"], pc(g["итог"]), pc(g["переворот"][2]) if g.get("переворот") else "—", g["почему"], pc(g.get("случайная"))) for g in d["закрытые"][:25]], "n")
    m = d.get("память"); N = {"старое": "только история", "всё": "история и всё живое", "свежее громче": "живое громче истории"}
    if m: b += f"<h2>Сколько помнить</h2><div>Каждую ночь модель учится заново. Сейчас верю памяти «{esc(N.get(m['помнит'], m['помнит']))}». Ночей проверено: {m.get('ночей') or 0}, живых бурь в учёбе: {m.get('фильмов') or 0}.</div>" + (D.tab(("Память", "Ошибка на следующем дне"), [(N.get(k, k), f"{v:+.3f}".replace(".", ",").replace("-", "−")) for k, v in m["счёт"].items()], "n") + "<div class=m>Чем меньше, тем лучше; меньше нуля — лучше, чем молчать. Выбираю память с пятой ночи.</div>" if m.get("ночей") else "")
    h = d.get("история") or {}; return b + (f"<h2>Что было на истории</h2><div>{esc(h['текст'])}</div>" if h.get("текст") else "") + (f"<p class=m>Сбои: {esc(', '.join(f'{k} — {v}' for k, v in d['сбои'].items() if v))}.</p>" if any((d.get("сбои") or {}).values()) else "")
@mm.app.route("/where/arrow/log")
def arrow_log():
    if not D.ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "ошибка": L.get("err"), "запись": L.get("d")})

if ON: threading.Thread(target=loop, daemon=True, name="xmovie").start()
