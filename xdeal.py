# xdeal.py — 🩺 ЖИВАЯ СДЕЛКА, страница и Telegram (31.12.2026). Бумага: запись идёт на GitHub (ветка claude/deal-live), сервер только показывает и пересказывает. НИЧЕГО НЕ ТОРГУЕТ.
#   Вошли по ясной причине, каждую секунду следим за ней: крепнет — держим, слабеет — уменьшаем, пропала или два красных флага — выходим. Рядом та же сделка без живого выхода: видно, помогает ли он.
#   Telegram: только выбранные службой сделки (до двух в день): вход, первый красный флаг, итог. Не больше восьми сообщений в день, всегда «бумага, гипотеза». Правила: PREREG_DEAL.md в той ветке.
#   Страницы: /deal, /deal/brief, /deal/log. Выключатель XDEAL_ON=0, сообщения отдельно XDEAL_TG=0.
import html, json, logging, os, re, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay

log = logging.getLogger("xdeal")
VERSION = "xdeal v1.0 · 31.12"
ON = os.environ.get("XDEAL_ON", "1") == "1"; TG = os.environ.get("XDEAL_TG", "1") == "1"
BR, FILE, KEY, DAYMAX, LATE = "claude/deal-state", "deal.json", "xdeal", 8, 900
L, LOCK = {"sent": {}, "n": {}}, threading.RLock()
VARS = (("держать", "Без живого выхода"), ("стоп", "Стоп по цене 25%"), ("живая", "Живой выход, каждую секунду"), ("раз в минуту", "Живой выход, раз в минуту"))
# что было на истории с такой причиной, если держать 24 часа: остаток на сделку после издержек, случаев (docs/DEAL.md)
PAST = {1: "46 883 случая 2022–2026, в среднем −0,4% на сделку", 2: "16 907 случаев 2022–2026, в среднем −0,4% на сделку", 5: "7 027 случаев 2022–2026, в среднем +0,3%, не отличить от нуля", 6: "2 286 случаев 2020–2026, в среднем +1,7%, но на закрытой проверке +0,4%", 7: "отдельно не считала, беру для сравнения"}

def lt(t, f="%d.%m %H:%M"): return xsay.lt(t, f)
def esc(x): return html.escape(str(x), quote=True)
def pc(v, d=2): return "—" if v is None else xsay.pc(v, d)
def ok(): return request.args.get("t") == mm.STATS_TOKEN
def say_(x): return re.sub(r"(?<=\d)\.(?=\d)", ",", str(x))
def side(g): return "вверх" if g["s"] > 0 else "вниз"
def stand(g): w = g.get("доля", 1); return "вышли" if w == 0 else "уменьшили вдвое" if w < 1 else "держим"

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); d = json.loads(r[0][0]) if r else {}; L.update(sent=d.get("sent") or {}, n=d.get("n") or {}, loaded=1)
def save():
    if L.get("loaded"): xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, json.dumps({"sent": L["sent"], "n": L["n"]}, ensure_ascii=False)))

# ───────────── слова ─────────────
def hello(g): return "\n".join([f"{'🔺' if g['s'] > 0 else '🔻'} {g['c']} {side(g)}, 24 часа (до {lt(g['t'] + 86400)} Мск)", f"Вошли по цене: {xsay.num(g['px'])}", f"Причина: {g['причина'].split(',')[0]}. {g['почему'][0].upper()}{say_(g['почему'][1:])}.", "Слежу за причиной каждую секунду. Погаснет — выйду сразу.", f"На истории: {PAST.get(g['w'], '')}.", "🟡 Бумага, гипотеза. Настоящей сделки нет."])
def alarm(g, e): return "\n".join([f"🚩 {g['c']}: {'вышли' if e['доля'] == 0 else 'уменьшили вдвое'} по {xsay.num(e['px'])}, ход к этому мигу {pc(e['ход'])}", f"Красный флаг: {say_(e['почему'])}.", "Рядом считаю ту же сделку без выхода: в итоге сравню.", "🟡 Бумага, гипотеза."])
def total(g):
    a = g["итог"]; x, y = a["живая"], a["держать"]; return "\n".join([f"🏁 {g['c']} {side(g)}: срок вышел. Было {xsay.num(g['px'])}, стало {xsay.num(g['выход'])}", f"Живая сделка: {pc(x)} после издержек. Без живого выхода: {pc(y)}.", ("Выход помог." if x > y + .0005 else "Выход помешал." if x < y - .0005 else "Разницы нет.") + " Одна сделка ничего не доказывает.", "🟡 Бумага, гипотеза."])

def speak(d, now, post=None):
    """вход → красный флаг → итог, ответами на первое сообщение. Не больше DAYMAX в день"""
    post = post or (lambda t, r=None: xsay.post(t, "xdeal", r, quiet=bool(r))); T = L["sent"]; day = lt(now, "%Y-%m-%d"); ch = False
    def say(t, r=None):
        if L["n"].get(day, 0) >= DAYMAX: return None
        i = post(t, r)
        if i: L["n"] = {day: L["n"].get(day, 0) + 1}
        return i
    for g in d.get("открытые") or []:
        if not g.get("тг"): continue
        x = T.get(g["id"])
        if x is None:
            if now - g["t"] > LATE: continue
            i = say(hello(g))
            if i: T[g["id"]] = {"id": i, "t": g["t"]}; ch = True
            continue
        if not x.get("флаг") and g.get("флаги"):
            e = g["флаги"][0]
            if say(alarm(g, e), x["id"]): x["флаг"] = 1; ch = True
    for g in d.get("закрытые") or []:
        x = T.get(g["id"])
        if x and not x.get("итог") and g.get("итог") and say(total(g), x["id"]): x["итог"] = 1; ch = True
    for k in [k for k, x in T.items() if now - x["t"] > 4 * 86400]: T.pop(k); ch = True
    return ch

def step(d=None, now=None, post=None):
    now = now or time.time()
    if d is None: h, d = xsay.fresh(BR, FILE, L.get("sha")); L["sha"] = h
    if not d:
        if not L.get("d"): L["err"] = "запись не прочитал"
        return False
    with LOCK: L["d"] = d; L.pop("err", None)
    return speak(d, now, post) if TG and now - d["t"] < 1800 else False

def loop():
    time.sleep(85)
    if TG: mm.TG_ALLOW.add("xdeal")                                                  # владелец просил вход, красный флаг и итог в Telegram (31.12)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xdeal load"); time.sleep(60)
    while True:
        try:
            if step(): save()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xdeal")
        time.sleep(15)

# ───────────── страница ─────────────
def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Запись {lt(d['t'], '%d.%m %H:%M:%S')} Мск, слежу за {d['монет']} монетами, круг {d['круг']:.0f} с." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 10 else "")
def row(a):
    if not a or not a["n"]: return ("0", "—", "—", "—", "—", "—")
    D = [x[1] for x in a["дни"].values()]; return (a["n"], pc(a["сумма"] / a["n"]), f"{100 * a['плюс'] / a['n']:.0f}%", pc(a["худший"], 1), f"{sum(x > 0 for x in D)} из {len(D)}", f"{10 * a['сумма']:+.2f} $".replace(".", ",").replace("-", "−"))
def brief():
    if not ON: return "выключен (XDEAL_ON=0)"
    d = L.get("d") or {}; o = [f"🩺 ЖИВАЯ СДЕЛКА, бумага · {VERSION}", status(time.time())]
    for g in d.get("открытые") or []: o.append(f"{g['c']} {side(g)} от {xsay.num(g['px'])}, сейчас {xsay.num(g.get('сейчас'))}: {stand(g)}, живая {pc((g.get('счёт') or {}).get('живая'))}, без выхода {pc((g.get('счёт') or {}).get('держать'))}. {g['причина']}" + (f" | {'; '.join(g['горит'])}" if g.get("горит") else ""))
    S = (d.get("счёт") or {}).get("все") or {}; o += [f"{n}: сделок {r[0]}, на сделку {r[1]}, в плюсе {r[2]}, худшая {r[3]}" for k, n in VARS for r in (row(S.get(k)),)]; return "\n".join(o)

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.t{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}.t b{font-size:19px}.z{padding:1px 10px;border-radius:9px;border:1px solid #8888;font-size:15px;white-space:nowrap}.z0{background:#c0392b;color:#fff;border:0}.z5{background:#b7791f;color:#fff;border:0}.z1{background:#2f7d4f;color:#fff;border:0}.g{display:grid;grid-template-columns:1fr 1fr;gap:4px 16px;margin:8px 0}.g b{display:block;font-size:20px}.m{opacity:.75;font-size:15px}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;white-space:nowrap}details{margin-top:6px}</style>"
def tab(h, R): return "<div class=s><table><tr>" + "".join(f"<th>{esc(x)}" for x in h) + "</tr>" + "".join("<tr>" + "".join(f"<td>{esc(x)}" for x in r) + "</tr>" for r in R) + "</table></div>"
def near(q): return "; ".join(f"{k}: {str(v).replace('.', ',')}" + ("%" if "покупок" in k or k == "вошли" or "буря" in k or "Nasdaq" in k else "") for k, v in (q or {}).items() if v is not None and k != "толпа")
def card(g, now):
    a = g.get("счёт") or g.get("итог") or {}; w = g.get("доля", 1); z = "z0" if w == 0 else "z5" if w < 1 else "z1"; px = g.get("выход") or g.get("сейчас"); b = f"<div class=c><div class=t><b>{esc(g['c'])} {side(g)}</b><span class='z {z}'>{stand(g)}</span></div><div class=m>{esc(g['причина'])} · вошли {lt(g['t'])} Мск" + (f" · осталось {str(g['осталось_ч']).replace('.', ',')} ч" if g.get("осталось_ч") is not None else "") + "</div>"
    b += f"<div class=g><div class=m>Вошли<b>{esc(xsay.num(g['px']))}</b></div><div class=m>{'Вышли бы' if g.get('итог') else 'Сейчас'}<b>{esc(xsay.num(px))}</b></div><div class=m>Живая сделка<b>{pc(a.get('живая'))}</b></div><div class=m>Без живого выхода<b>{pc(a.get('держать'))}</b></div></div><div>{esc(say_(g['почему'][0].upper() + g['почему'][1:]))}.</div>"
    if not g.get("итог"): b += "<div>" + (f"🚩 Горит: {esc(say_('; '.join(g['горит'])))}." if g.get("горит") else "Причина на месте: новых красных флагов нет.") + "</div>"
    for e in g.get("флаги") or []: b += f"<div class=m>{lt(e['t'], '%H:%M:%S')} {'вышли' if e['доля'] == 0 else 'уменьшили вдвое'} по {esc(xsay.num(e['px']))} ({pc(e['ход'])}): {esc(say_(e['почему']))}</div>"
    return b + f"<details><summary class=m>Что с причиной сейчас</summary><div class=m>{esc(say_('; '.join(g.get('приборы') or [])))}.</div><div class=m>При входе: {esc(near(g.get('кругом')))}.</div></details></div>"

@mm.app.route("/deal")
def deal_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        d = L.get("d") or {}; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Живая сделка</title>" + CSS + f"<h1>Живая сделка</h1><div class=m>{esc(status(now))} Бумага, гипотеза: настоящих сделок нет.</div>"
        if d:
            S = d.get("счёт") or {}; O = d.get("открытые") or []; b += "<h2>Помогает ли живой выход</h2>" + tab(("Как выходим", "Сделок", "На сделку", "В плюсе", "Худшая", "Дней в плюсе", "По 10 $"), [(n, *row((S.get("все") or {}).get(k))) for k, n in VARS]) + f"<p class=m>Одни и те же сделки, разные выходы. После спреда, комиссии и фандинга. Решение {lt(d['решение'], '%d.%m.%Y')}: помогает, если живой выход лучше на t ≥ 2,5 за 30 и больше дней. На истории он среднего не поднял: после красного флага цена в среднем не идёт против сделки.</p>"
            b += f"<h2>Сейчас открыто: {len(O)}</h2>" + "".join(card(g, now) for g in O[:40])
            P = d.get("причины") or {}; R = [(P.get(k, k), n, *row(q.get(v))[:4]) for k, q in sorted(S.items()) if k != "все" for v, n in VARS[:3]]
            if R: b += "<h2>По причинам</h2>" + tab(("Причина", "Как выходим", "Сделок", "На сделку", "В плюсе", "Худшая"), R)
            C = d.get("закрытые") or []
            if C: b += "<h2>Закрытые</h2>" + "".join(card(g, now) for g in C[:25])
            if d.get("сбои"): b += f"<p class=m>Сбои за эту часть записи: {esc(', '.join(f'{k} — {v}' for k, v in d['сбои'].items()))}.</p>"
    return b

@mm.app.route("/deal/brief")
def deal_brief():
    if not ok(): return "forbidden", 403
    return "<pre style='font:15px/1.5 system-ui;white-space:pre-wrap'>" + esc(brief()) + "</pre>"

@mm.app.route("/deal/log")
def deal_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "ошибка": L.get("err"), "в_телеграм_сегодня": L["n"], "запись": L.get("d")})

if ON: threading.Thread(target=loop, daemon=True, name="xdeal").start()
