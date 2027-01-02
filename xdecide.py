# xdecide.py — 🧭 РЕШЕНИЕ, страница и Telegram (01.01.2027). Бумага: один счёт, одно решение в день. Считает GitHub (ветка claude/decide-live), сервер только показывает и пересказывает. НИЧЕГО НЕ ТОРГУЕТ.
#   Погода рынка разрешает вход, приборы выбирают одну монету из тех, что обновили максимум, размер даёт опасность, выход — когда умерла причина. Каждый прибор показан: что сказал и изменил ли решение.
#   Telegram: вход, выход ответом, смена погоды, по воскресеньям итог недели. Не больше десяти в день вместе с «Учеником», всегда «бумага, гипотеза». Правила: PREREG_DECIDE.md в той ветке, разбор — docs/DECIDE.md.
#   Страницы: /decide, /decide/brief, /decide/log. Выключатель XDECIDE_ON=0, сообщения отдельно XDECIDE_TG=0.
import html, json, logging, os, sys, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay

log = logging.getLogger("xdecide")
VERSION = "xdecide v1.0 · 01.01"
ON = os.environ.get("XDECIDE_ON", "1") == "1"; TG = os.environ.get("XDECIDE_TG", "1") == "1"
BR, FILE, KEY, DAYMAX, LATE = "claude/decide-state", "decide.json", "xdecide", 10, 10800
L, LOCK = {"sent": {}, "n": {}, "w": None, "wk": None}, threading.RLock()
# другие приборы проекта: почему у них нет голоса (docs/DECIDE.md и прежние разборы)
REST = (("Мысли аналитика правилами (шесть штук)", "в те же дни случайная монета дала столько же"), ("Рынок вниз (зеркало)", "в плюсе не во всех трёх отрезках времени, ведём только тенью"), ("Приток, толпа, боль лонгов и шортов", "знак у них меняется от года к году, вес 0, ждут живых теней"), ("Буря, ветер, минуты", "угадывают размах на минуты и часы, а здесь решение на дни и недели"), ("Новости", "по заголовкам решение не стало лучше"))

def lt(t, f="%d.%m %H:%M"): return xsay.lt(t, f)
def esc(x): return html.escape(str(x), quote=True)
def pc(v, d=1): return "—" if v is None else xsay.pc(v, d)
def R_(v, d=1): return "—" if v is None else "0 R" if not round(v, d) else f"{v:+.{d}f}".replace(".", ",").replace("-", "−") + " R"
def usd(v): return f"{v:.2f} $".replace(".", ",")
def ok(): return request.args.get("t") == mm.STATS_TOKEN
def why(g): return "; ".join(g.get("почему") or [])
def run_(g): return g["s"] * ((g.get("сейчас") or g["px"]) / g["px"] - 1) - g["s"] * (g.get("фанд") or 0) - .004

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); d = json.loads(r[0][0]) if r else {}; L.update(sent=d.get("sent") or {}, n=d.get("n") or {}, w=d.get("w"), wk=d.get("wk"), loaded=1)
def save():
    if L.get("loaded"): xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, json.dumps({k: L[k] for k in ("sent", "n", "w", "wk")}, ensure_ascii=False)))

# ───────────── слова ─────────────
END_ = "🟡 Бумага, гипотеза. Настоящей сделки нет."
def hello(g): return "\n".join([f"🧭 Решение дня: 🔺 {g['c']} вверх", f"Вход: {xsay.num(g['px'])}", f"Отмена: {xsay.num(g['стоп'])} ({pc(g['стоп'] / g['px'] - 1)}), потеря около 1% счёта", "Выход: когда рост закончится (цена ниже средней за 50 дней или месяц без роста). Срок: дни и недели.", f"Почему: {why(g)}.", END_])
def bye(g, d): return "\n".join([f"🏁 {g['c']}: вышли по {xsay.num(g['выход'])}, {pc(g['итог'])} после издержек, {R_(g['R'])}", f"Причина: {g['почему_вышли']}. Держали {max(1, round((g['конец'] - g['t']) / 86400))} дн.", f"Счёт: {usd(d['стоит']['решение'])} из 100 $.", END_])
def weather(m): b = m["биткоин"]; x = pc(b["px"] / b["sma"] - 1); return f"🧭 Погода сменилась: можно входить.\nБиткоин выше своей средней за 50 дней ({x}).\n{END_}" if b["рост"] else f"🧭 Стоим в стороне.\nБиткоин ниже своей средней за 50 дней ({x}): новых входов не будет, пока он не вернётся. Открытые сделки живут по своим правилам.\n{END_}"
def week(d): a = d["счета"]["решение"]; s = d["стоит"]; return "\n".join(["🧭 Решение, итог недели", f"Счёт {usd(s['решение'])} из 100 $. Случайная монета {usd(s['случайная монета'])}, биткоин {usd(s['биткоин'])}.", f"Закрыто сделок {a['сделок']}, в плюсе {a['плюс']}, всего {R_(a['R'])}. Открыто {len(d['открытые'])}. Теней закрыто {len(d.get('тени_закрыты') or [])}.", END_])

def left(now): return DAYMAX - L["n"].get(lt(now, "%Y-%m-%d"), 0)
def say(t, r, now, post=None):
    """Один предел на «Решение» и «Ученика»: не больше десяти сообщений в день."""
    with LOCK:
        if left(now) <= 0: return None
        i = (post or (lambda t, r=None: xsay.post(t, "xdecide", r)))(t, r); day = lt(now, "%Y-%m-%d")
        if i: L["n"] = {day: L["n"].get(day, 0) + 1}
        return i

def speak(d, now, post=None):
    """выходы важнее входов; последнее место в пределе дня — для итогов, итог недели отдельно"""
    post = post or (lambda t, r=None: xsay.post(t, "xdecide", r)); T = L["sent"]; ch = False; m = d.get("утро")
    def tell(t, r=None): return say(t, r, now, post)
    for g in d.get("закрытые") or []:
        x = T.get(g["id"])
        if x and not x.get("итог") and tell(bye(g, d), x["id"]): x["итог"] = 1; ch = True
    for g in d.get("открытые") or []:
        if g["id"] not in T and now - g["t"] <= LATE and left(now) > 1:
            i = tell(hello(g))
            if i: T[g["id"]] = {"id": i, "t": now}; ch = True
    if m and L.get("w") != m["биткоин"]["рост"] and left(now) > 1 and tell(weather(m)): L["w"] = m["биткоин"]["рост"]; ch = True
    w = lt(now, "%Y-%W")
    if lt(now, "%w") == "0" and int(lt(now, "%H")) >= 10 and L.get("wk") != w and post(week(d)): L["wk"] = w; ch = True
    for k in [k for k, x in T.items() if x.get("итог") and now - x["t"] > 200 * 86400]: T.pop(k); ch = True
    return ch

def step(d=None, now=None, post=None):
    now = now or time.time()
    if d is None: h, d = xsay.fresh(BR, FILE, L.get("sha")); L["sha"] = h
    if not d:
        if not L.get("d"): L["err"] = "запись не прочитал"
        return False
    with LOCK: L["d"] = d; L.pop("err", None)
    return speak(d, now, post) if TG and now - d["t"] < 7200 else False

def loop():
    time.sleep(95)
    if TG: mm.TG_ALLOW.add("xdecide")                                                # владелец просил до десяти сообщений в день и итоги (01.01)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xdecide load"); time.sleep(60)
    while True:
        try:
            if step(): save()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xdecide")
        time.sleep(120)

# ───────────── страница ─────────────
CSS = "<style>:root{color-scheme:light dark;--up:#2f7d4f;--dn:#c0392b;--ma:#b7791f}body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.big{font-size:22px;font-weight:600;margin:14px 0 4px}.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px 16px;margin:8px 0}.g b{display:block;font-size:19px}.m{opacity:.75;font-size:15px}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;vertical-align:top}.n td:not(:first-child),.n th{white-space:nowrap}svg{width:100%;height:auto;display:block;margin:8px 0}svg text{font:13px system-ui;fill:currentColor}details{margin-top:6px}</style>"
def tab(h, R, n=""): return f"<div class='s {n}'><table><tr>" + "".join(f"<th>{esc(x)}" for x in h) + "</tr>" + "".join("<tr>" + "".join(f"<td>{esc(x)}" for x in r) + "</tr>" for r in R) + "</table></div>"
def chart(b, g=None):
    """свечи за 90 дней, средняя за 50, вход и отмена"""
    K = b["график"]; A = b["средняя"]; px, st = (g["px"], g["стоп"]) if g else (b["px"], b["стоп"]); lo, hi = min(min(k[3] for k in K), st), max(max(k[2] for k in K), px); W, H, P = 420, 270, 118; y = lambda v: 14 + (H - 42) * (1 - (v - lo) / ((hi - lo) or 1)); w = (W - P) / len(K); o = []
    for i, (t, a, h, l, c) in enumerate(K): x = i * w + w / 2; u = "--up" if c >= a else "--dn"; o.append(f"<line x1={x:.1f} x2={x:.1f} y1={y(h):.1f} y2={y(l):.1f} style='stroke:var({u})'/><rect x={x - w * .35:.1f} y={y(max(a, c)):.1f} width={w * .7:.1f} height={max(1, abs(y(a) - y(c))):.1f} style='fill:var({u})'/>")
    o.append("<polyline fill=none style='stroke:var(--ma)' stroke-width=1.6 points='" + " ".join(f"{i * w + w / 2:.1f},{y(v):.1f}" for i, v in enumerate(A)) + "'/>"); yp, ys = y(px), y(st); X = W - P
    o += [f"<line x1=0 x2={X} y1={yp:.1f} y2={yp:.1f} stroke=currentColor stroke-dasharray='6 4'/><text x={X + 6} y={yp + 4:.1f}>вход {xsay.num(px)}</text>", f"<line x1=0 x2={X} y1={ys:.1f} y2={ys:.1f} style='stroke:var(--dn)' stroke-dasharray='6 4'/><text x={X + 6} y={(ys if abs(ys - yp) > 16 else yp + 16) + 4:.1f}>отмена {xsay.num(st)}</text>", f"<path d='M{X - 8} {yp - 8:.1f} L{X - 8} {max(8, yp - 44):.1f} m-7 9 l7 -9 l7 9' fill=none stroke-width=3 style='stroke:var(--up)'/>"]
    for i in (0, len(K) // 2, len(K) - 1): o.append(f"<text x={min(X - 36, max(0, i * w - 14)):.0f} y={H - 6}>{lt(K[i][0], '%d.%m')}</text>")
    return f"<svg viewBox='0 0 {W} {H}' role=img aria-label='График {esc(b['c'])} за 90 дней'>" + "".join(o) + "</svg><div class=m>Жёлтая линия: средняя цена за 50 дней. Пока цена выше неё, причина жива.</div>"
def head(d):
    m = d.get("утро")
    if not m: return "Первое решение ещё не посчитано", ""
    q = m["очередь"][0]["c"] if m.get("очередь") else None
    if m["вошли"]: return f"{d['открытые'][-1]['c'] if d.get('открытые') else q} вверх", "Сегодня вошли на бумаге."
    return "Стоим в стороне", m["почему_нет"][0].upper() + m["почему_нет"][1:] + "." + (f" Первая в очереди {q}, но сегодня её не берём." if q else "")
def heard(x):
    v = x.get("сказал"); return "—" if v is None else f"место {100 * v:.0f} из 100"
def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Проверено {lt(d['t'])} Мск. Решение раз в день в 03:04 Мск, отмены проверяю каждые 10 минут." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 130 else "")
def trade(g, done=False): return (g["c"], lt(g["t"], "%d.%m"), xsay.num(g["px"]), xsay.num(g["выход"] if done else g.get("сейчас")), pc(g["итог"] if done else run_(g)), R_(g["R"]) if done else xsay.num(g["стоп"]), g["почему_вышли"] if done else pc(g.get("доля"), 0).lstrip("+"))
def brief():
    if not ON: return "выключен (XDECIDE_ON=0)"
    d = L.get("d") or {}; o = [f"🧭 РЕШЕНИЕ, бумага · {VERSION}", status(time.time())]
    if d: h, t = head(d); s = d["стоит"]; o += [f"{h}. {t}", f"Счёт {usd(s['решение'])}, случайная монета {usd(s['случайная монета'])}, биткоин {usd(s['биткоин'])}"] + [f"{g['c']} от {xsay.num(g['px'])}, сейчас {xsay.num(g.get('сейчас'))} ({pc(run_(g))}), отмена {xsay.num(g['стоп'])}" for g in d["открытые"]]
    return "\n".join(o)

@mm.app.route("/decide")
def decide_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        d = L.get("d") or {}; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Решение</title>" + CSS + f"<h1>Решение</h1><div class=m>{esc(status(now))} Бумага, гипотеза: настоящих сделок нет.</div>"
        if not d: return b
        m = d.get("утро") or {}; h, t = head(d); b += f"<div class=big>{esc(h)}</div><div>{esc(t)}</div>"; x = m.get("лучший")
        if x:
            g = next((g for g in d["открытые"] if g["c"] == x["c"]), None); b += f"<h2>{'Лучший график' if g else 'Первая в очереди, не берём'}: {esc(x['c'])} 🔺</h2>" + chart(x, g); w = (g or x); z = g["доля"] if g else x["доля"]
            b += "<div class=g>" + "".join(f"<div class=m>{k}<b>{esc(v)}</b></div>" for k, v in (("Вход", xsay.num(w["px"])), ("Отмена", f"{xsay.num(w['стоп'])} ({pc(w['стоп'] / w['px'] - 1)})"), ("Размер", f"{100 * z:.0f}% счёта"), ("Риск", "1% счёта"), ("Срок", "дни и недели"), ("Выход", "когда умрёт причина"))) + f"</div><div>Почему: {esc(why(x))}.</div><div class=m>Причина умирает, когда день закрылся ниже жёлтой линии или за месяц больше нет роста. Цели нет: выигрышу даём расти.</div>"
        s, a = d["стоит"], d["счета"]; P = [("Решение", "решение"), ("Случайная монета", "случайная монета"), ("Думающий аналитик", "аналитик")]; b += "<h2>Один общий счёт, начали со 100 $</h2>" + tab(("Кто", "Сейчас", "В плюсе", "Всего", "Просадка"), [(n, usd(s[k]), f"{a[k]['плюс']} из {a[k]['сделок']}", R_(a[k]["R"]), f"{100 * a[k]['просадка']:.0f}%".replace("-", "−")) for n, k in P if k in a] + [("Биткоин, купил и держу", usd(s["биткоин"]), "—", "—", "—")], "n") + f"<div class=m>Случайная монета берётся из той же очереди с тем же размером и выходом. R — риск одной сделки, 1% счёта. Ждём: правым примерно в 1 случае из 4, выигрыш около 5 R, ошибка около 1 R. Итог подведём {lt(d['решение'] if isinstance(d.get('решение'), (int, float)) else 1809129600, '%d.%m.%Y')} или после 60 сделок.</div>"
        if d["открытые"]: b += f"<h2>Открыто: {len(d['открытые'])} из 5</h2>" + tab(("Монета", "Вошли", "Вход", "Сейчас", "Итог", "Отмена", "Доля счёта"), [trade(g) for g in d["открытые"]], "n")
        H = sys.modules.get("xhelm"); b += H.section(now) if H and H.ON else ""
        Y = sys.modules.get("xsky"); b += Y.section(now) if Y and Y.ON else ""
        W = sys.modules.get("xwhere"); b += W.section(now) if W and W.ON else ""
        N = sys.modules.get("xmoment"); b += N.section(now) if N and N.ON else ""; F = sys.modules.get("xfast"); b += F.section(now) if F and F.ON else ""; U = sys.modules.get("xpupil"); b += U.section(now) if U else ""
        if m: b += "<h2>Кто как повлиял сегодня</h2>" + tab(("Прибор", "За что отвечает", "Что сказал", "Изменил решение?"), [("Погода: биткоин и его средняя", "разрешает новые входы", f"{'выше' if m['биткоин']['рост'] else 'ниже'} на {pc(abs(m['биткоин']['px'] / m['биткоин']['sma'] - 1)).lstrip('+')}", "нет, вход разрешён" if m["биткоин"]["рост"] else "да, запретила вход" if m.get("очередь") else "нет, брать и так нечего"), ("Тренд и новый максимум", "оставляет живые монеты", f"{m['вверх']} из {m['монет']}", f"да, отсеял {m['монет'] - m['вверх']}"), *[(y["имя"], f"выбор, доверие {y['вес']:g}".replace(".", ","), heard(y), f"да, без него была бы {y['без_него']}" if y["изменил"] else "нет голоса, слушаю тенью" if not y["вес"] else "нет, выбор тот же") for y in m["приборы"]], ("Опасность: дневной размах", "размер и отмена", pc(x["s"]).lstrip("+") if x else "—", f"да, доля {100 * x['доля']:.0f}% счёта" if x else "—")]) + "<details><summary class=m>Остальные приборы проекта и почему у них нет голоса</summary>" + tab(("Прибор", "Почему молчит"), REST) + "</details>"
        q = m.get("очередь") or []
        if len(q) > 1: b += "<h2>Кто ещё в очереди</h2>" + tab(("Монета", "Балл", "Цена", "За 30 дней"), [(y["c"], str(y["балл"]).replace(".", ","), xsay.num(y["px"]), pc(y["r30"], 0)) for y in q[1:]])
        if d.get("закрытые"): b += "<h2>Закрытые</h2>" + tab(("Монета", "Вошли", "Вход", "Выход", "Итог", "R", "Почему вышли"), [trade(g, True) for g in d["закрытые"][:30]], "n")
        u = len(d.get("тени") or []); v = len(d.get("тени_закрыты") or []); b += f"<h2>Как машина учится</h2><div>Записываю каждого кандидата, даже если не входим: {u} ещё идут, {v} закрыты. После 30 закрытых приборы начнут получать и терять доверие.</div>"
        if d.get("вопросы"): b += tab(("Вопрос из промаха", "Случаев с этим", "Средний итог", "Без этого", "Ответ"), [(f"Хуже ли, когда «{y['прибор']}» {'высоко' if y['верх'] else 'низко'}? ({', '.join(y['монеты'])})", y.get("n", 0), R_(y.get("R"), 2), R_(y.get("R0"), 2), y["ответ"]) for y in d["вопросы"][-12:]])
        b += "<h2>Что было на истории</h2>" + tab(("Годы", "Машина", "Просадка", "Биткоин"), [("2020–2022", "×2,71", "−22%", "×1,77"), ("2023–2024", "×1,75", "−35%", "×5,66"), ("2025–2026, закрытая проверка", "×0,97", "−32%", "×0,53")]) + "<div class=m>100 $ через год, если годы похожи на 2020–2026: обычно 123 $, в плохом случае (1 из 20) 73 $. Если как 2025–2026: 99 $ и 60 $. Преимущество не доказано.</div><p class=m>Думающий аналитик выключен. На 32 прошлых моментах без имён и дат он заработал +0,06 R на решение, простое правило +0,05 R: разницы нет. Включить можно только ключом API, около 4–8 $ в месяц.</p>"
        if d.get("сбои"): b += f"<p class=m>Сбои: {esc(', '.join(f'{k} — {v}' for k, v in d['сбои'].items()))}.</p>"
    return b

@mm.app.route("/decide/brief")
def decide_brief():
    if not ok(): return "forbidden", 403
    return "<pre style='font:15px/1.5 system-ui;white-space:pre-wrap'>" + esc(brief()) + "</pre>"

@mm.app.route("/decide/log")
def decide_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "ошибка": L.get("err"), "в_телеграм_сегодня": L["n"], "запись": L.get("d")})

if ON: threading.Thread(target=loop, daemon=True, name="xdecide").start()
