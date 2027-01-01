# xfast.py — ⚡ БЫСТРЫЙ (01.01.2027). Монета взлетела, а её не покупают: бумажный шорт, маленький тейк, короткий стоп, следующая. НИЧЕГО НЕ ТОРГУЕТ.
#   Взлёты находит по правилу «Ученика» и его же функциями (xpupil не меняется), входит через те же 15 минут по цене покупателя на Gate. Варианты сразу: А 3/5, Б 3/10, В 5/10, Г 20/40 (тейк/стоп, %). Г выбран на ранней половине истории из 20 сеток и прошёл позднюю (docs/FAST.md). Через сутки выход по рынку.
#   Д 8/30 и Е 12/30 (02.01) выбраны, когда обе половины истории уже видели: история за них не свидетель, судит только живой счёт.
#   Одна монета — одна сделка на вариант. Снова только если час нового взлёта начался после закрытия прошлой. 5% счёта. Минус 0,4% и фандинг.
#   Цена: закрытые минутные свечи Gate, раз в минуту. Задело и тейк, и стоп — стоп. Открылась выше стопа — выход по открытию. Сервер молчал — дочитает пропущенные минуты и решит так же, как если бы не молчал.
#   Telegram: только вариант Е: за 15 минут до входа, вход, отмена, итог ответом; раз в день строка по всем вариантам. Без предела, всегда «бумага», время владельца UTC+8. Остальные варианты — на странице.
#   У каждой сделки лучший и худший момент: насколько цена была за нас и против нас и когда (ход цены, без издержек). Разбор — docs/FAST.md. Страница: /fast и раздел на /decide. Выключатель XFAST_ON=0, сообщения отдельно XFAST_TG=0.
import json, logging, math, os, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay, xdecide as D, xpupil as U

log = logging.getLogger("xfast")
VERSION = "xfast v1.2 · 02.01"
ON = os.environ.get("XFAST_ON", "1") == "1"; TG = os.environ.get("XFAST_TG", "1") == "1"
VAR = {"А": (.03, .05), "Б": (.03, .10), "В": (.05, .10), "Г": (.20, .40), "Д": (.08, .30), "Е": (.12, .30)}; MAIN = "Е"; STAKE, COST, HOLD, Q, KEY = .05, .004, 86400, 900, "fast_v1"
L, LOCK = {"log": [], "ждут": []}, threading.RLock()

# ───────────── деньги ─────────────
def done(v): return sorted((g for g in L["log"] if g["в"] == v and "итог" in (g.get("факт") or {})), key=lambda g: g["факт"]["t"])
def opened(v=None): return [g for g in L["log"] if not g.get("факт") and (v is None or g["в"] == v)]
def purse(R):
    a = 100.
    for r in R: a *= 1 + STAKE * r
    return a
def money(v): return purse(g["факт"]["итог"] for g in done(v))
def free(c, v, t0):
    """Можно ли брать: прошлая сделка закрыта до того, как начался час нового взлёта"""
    return all((g.get("факт") or {}).get("t", 1e12) <= t0 - 3600 for g in L["log"] if g["c"] == c and g["в"] == v)

# ───────────── взлёт, вход, выход ─────────────
def scan(now, G):
    """Раз в четверть часа, сразу после «Ученика»: то же правило, те же функции, но без его запрета на повтор за сутки"""
    q = int(now) // Q * Q; ring = dict(U.L["ring"]); P, hour = ring.get(q), ring.get(q - 4 * Q); new = []
    if not P or not hour: return new
    sy = U.symbols(now); R = sorted((s for s in sy if P.get(s, 0) > 0 and hour.get(s, 0) > 0 and P[s] / hour[s] >= 1.055), key=lambda s: -P[s] / hour[s])[:12]; m4 = U.market(now, P)[0] if R else None
    if m4 is None: return new
    for s in R:
        c = U.twin(sy[s], G)
        if not c or any(x["c"] == c for x in L["ждут"]) or not any(free(c, v, q) for v in VAR): continue
        f = U.shape(U.get(f"{U.FAPI}/klines", symbol=s, interval="15m", limit=700), now)
        if not f: continue
        k, z = U.judge(f, m4)
        if not k: continue
        d = U.share(*([float(x[4]) for x in U.get(f"{U.FAPI}/klines", symbol=x, interval="4h", limit=181)] for x in (s, "BTCUSDT", "ETHUSDT")))
        if d is None or U.KIND[k].get("мир", U.world(d)) != U.world(d): continue
        g = {"c": c, "t0": q, "час": round(math.exp(f["час"]) - 1, 4), "покупки": round(f["покупки"], 4), "z": round(z, 1)}; L["ждут"].append(g); new.append(g)
    return new
def enter(now, G):
    o = []
    for w in [w for w in L["ждут"] if now - w["t0"] >= Q]:
        L["ждут"].remove(w); why = "Сервер молчал и опоздал ко входу" if now - w["t0"] > Q + 600 else "На Gate нет цены" if w["c"] not in G else None
        if why:                                                                                  # проспали вход: сделки не было
            if w.get("око"): L.setdefault("отмена", []).append({"c": w["c"], "око": w["око"], "why": why, "t": int(now)})
            continue
        px = G[w["c"]][0]; T = [dict(id=f"{w['c']}-{v}-{w['t0']}", в=v, t=int(now), T=int(now) + HOLD, px=px, тейк=px * (1 - a), стоп=px * (1 + b), **w) for v, (a, b) in VAR.items() if free(w["c"], v, w["t0"])]; L["log"] += T
        if T: o.append(T)
    return o
def candles(c, a, b): return [(int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in U.get(f"{U.GATE}/candlesticks", contract=f"{c}_USDT", interval="1m", **{"from": int(a), "to": int(b)})]
def bar(g, t, o, h, l, c):
    """Одна закрытая минута → (цена выхода, причина) или None"""
    first = t <= g["t"]                                                                          # минута входа: что было до входа, не знаю, поэтому тейк в ней не засчитываю
    if h >= g["стоп"]: return max(g["стоп"], g["стоп"] if first else o), "стоп"
    if l < g["тейк"] and not first: return g["тейк"], "тейк"
def start_(g): return g["t"] // 60 * 60
def watch(now, G, pay=None, K=None):
    """Раз в минуту: закрытые минуты каждой открытой монеты. У сделок без лучшего и худшего момента восстанавливаю их от входа"""
    o = []; pay = pay or U.fund; K = K or candles; end = int(now) // 60 * 60
    for c in {g["c"] for g in opened()}:
        M = [g for g in opened() if g["c"] == c]; a = min(min(g.get("до", start_(g)), g.get("мдо", start_(g))) for g in M); X = []
        if any(not g.get("вых") for g in M) and a < end:
            try: X = sorted(x for x in K(c, a, end) if x[0] + 60 <= end)
            except Exception as e: L["err"] = f"свечи {c}: {type(e).__name__}"; log.warning("xfast: свечи %s: %s", c, type(e).__name__)
        for g in M:
            if c in G: g["сейчас"] = G[c][1]
            for x in X:
                if g.get("вых") or x[0] < g.get("мдо", start_(g)) or x[0] >= g["T"]: continue
                r = None
                if x[0] >= g.get("до", start_(g)): g["до"] = x[0] + 60; g["посл"] = x[4]; r = bar(g, *x)
                if r: g["вых"] = [r[0], x[0] + 60, r[1]]
                U.peak(g, x[0], x[2], x[3], x[4], r); g["мдо"] = x[0] + 60
            if not g.get("вых") and now >= g["T"] and (g.get("до", 0) >= g["T"] // 60 * 60 or now - g["T"] > 1800):
                p = G[c][1] if c in G and now - g["T"] < 300 else g.get("посл")
                if p: g["вых"] = [p, g["T"], "сутки прошли"]
                elif now - g["T"] > 7200: g["факт"] = {"t": int(now), "почему": "нет цены"}
            if g.get("вых"):
                p, t, w = g["вых"]; u = pay(c, g["t"], t)
                if u is None and now - t < 1800: continue                                        # фандинг не ответил: спрошу через минуту
                g["факт"] = {"t": int(t), "выход": p, "почему": w, "фандинг": u, "итог": round(1 - p / g["px"] - COST + (u or 0), 5)}; [g.pop(k, None) for k in ("вых", "посл", "до", "мдо")]; o.append(g)
    return o
def repair(now, K=None):
    """Закрытые до этой правки: лучший и худший момент по тем же свечам, по одной монете в минуту. Итоги не трогаю"""
    g = next((g for g in L["log"] if "итог" in (g.get("факт") or {}) and "верх" not in g and g.get("рем", 0) < 5), None)
    if not g: return False
    f = g["факт"]; g["рем"] = g.get("рем", 0) + 1
    try: X = sorted(x for x in (K or candles)(g["c"], start_(g), f["t"]) if x[0] + 60 <= f["t"] // 60 * 60)
    except Exception as e: log.warning("xfast: моменты %s: %s", g["c"], type(e).__name__); return True
    for n, x in enumerate(X): U.peak(g, x[0], x[2], x[3], x[4], (f["выход"], f["почему"]) if n == len(X) - 1 and f["почему"] in ("тейк", "стоп") else None)
    if X: g.pop("рем", None)
    return True

# ───────────── Telegram ─────────────
my = xsay.my; Z8 = "UTC+8"
def per(x, d=1): return f"{100 * abs(x):.{d}f}%".replace(".", ",")
def left_(g, f="%H:%M"): x = g["факт"]; return my(x["t"] - (60 if x["почему"] in ("тейк", "стоп") else 0), f)        # минута на графике, в которой вышли
def soon(w): return "\n".join([f"👀 {w['c']}: в {my(w['t0'] + Q)} вход ВНИЗ", "Бумага. Жду 15 минут, сделки ещё нет.", f"За час взлетела на {per(w['час'], 0)}, а её не покупают: покупок {100 * w['покупки']:.0f} из 100 $.", f"Время {Z8}."])
def off(x): return f"⚪️ {x['c']}: вход отменён\nБумага. {x['why']}. Сделки нет."
def hello(g): a, b = VAR[g["в"]]; return "\n".join([f"🔻 {g['c']} ВНИЗ", f"Бумага, вариант {g['в']}", f"Вход: {xsay.num(g['px'])}", f"Тейк: {xsay.num(g['тейк'])} (−{100 * a:.0f}%)", f"Стоп: {xsay.num(g['стоп'])} (+{100 * b:.0f}%)", f"Не позже: {my(g['T'], '%d.%m, %H:%M')} ({Z8})", f"Доля: {100 * STAKE:.0f}% счёта", f"Опоздал: ниже {xsay.num(g['px'] * .99)} уже не догонять"])
def bye(g):
    f = g["факт"]; r = f["итог"]; return "\n".join([f"{'✅' if r > 0 else '❌'} {g['c']}: {'взяли' if r > 0 else 'потеряли'} {per(r)}", f"Бумага, вариант {g['в']}, после издержек", f"Вышли по {xsay.num(f['выход'])} в {left_(g)} ({Z8}): {f['почему']}", f"Лучший момент: {U.when(g, 'верх', '%H:%M')}", f"Счёт: {D.usd(g['счёт'])} из 100 $"])
def day(d):
    """Строка за день владельца (UTC+8): что закрылось, по всем вариантам; в скобках число сделок"""
    Z = {v: [g["факт"]["итог"] for g in done(v) if my(g["факт"]["t"], "%Y-%m-%d") == d] for v in VAR}; return f"📒 Бумага, итог дня {d[8:]}.{d[5:7]}: " + (", ".join(f"{v} {D.pc(purse(z) / 100 - 1, 2)} ({len(z)})" for v, z in Z.items()) + ". В скобках сделки." if any(Z.values()) else "закрытых сделок нет.")
def covers(c, now):
    """Говорю ли об этой монете сам: «Ученик» тогда молчит"""
    return ON and TG and (any(w["c"] == c for w in L["ждут"]) or any(g["c"] == c and g["в"] == MAIN and (not g.get("факт") or now - g["t"] < 4 * 3600) for g in L["log"]))
def speak(now, post=None):
    """Только главный вариант: скоро вход, отмена, вход, итог; и строка дня"""
    post = post or (lambda t, r=None: xsay.post(t, "xfast", r, bold=not t.startswith("📒"))); ch = False
    for w in L["ждут"]:
        if not w.get("око") and now - w["t0"] < Q - 60 and free(w["c"], MAIN, w["t0"]):
            i = post(soon(w))
            if i: w["око"] = i; ch = True
    for x in list(L.get("отмена") or []):
        if now - x["t"] > 3600 or post(off(x), x["око"]): L["отмена"].remove(x); ch = True
    for g in L["log"]:
        if g["в"] != MAIN: continue
        if "tg" not in g and not g.get("факт") and now - g["t"] < 900:
            i = post(hello(g), g.get("око"))
            if i: g["tg"] = i; ch = True
        elif "итог" in (g.get("факт") or {}) and not g.get("сказал") and now - g["факт"]["t"] < 6 * 3600:
            if post(bye(g), g.get("tg")): g["сказал"] = 1; ch = True
    d = my(now, "%Y-%m-%d")
    if L.get("день") != d:
        if not L.get("день") or post(day(my(now - 86400, "%Y-%m-%d"))) or (now + 28800) % 86400 > 10800: L["день"] = d; ch = True      # не дошло за три часа — строка пропадает
    return ch

# ───────────── хранение и круг ─────────────
def load(): r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1
def save():
    if L.get("loaded"):
        with LOCK: js = json.dumps({k: L[k] for k in ("log", "ждут", "start", "день", "отмена") if k in L}, ensure_ascii=False)
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, js))
def step(now=None, G=None, post=None, pay=None, K=None):
    """Каждые 10 секунд: новая минута — смотрю открытые, пора — вхожу, «Ученик» прошёл четверть — ищу взлёты"""
    now = now or time.time(); m, q = int(now) // 60, int(now) // Q * Q; ch = False; due = any(now - w["t0"] >= Q for w in L["ждут"]); look = L.get("q") != q and (U.L.get("t") or 0) >= q
    if L.get("m") == m and not due and not look: return False
    G = G or U.gate()
    with LOCK:
        L.setdefault("start", int(now)); L.pop("err", None)
        if L.get("m") != m and now % 60 >= 3:
            L["m"] = m; L["t"] = int(now)
            for g in watch(now, G, pay, K): g["счёт"] = round(money(g["в"]), 3); ch = True
            ch |= repair(now, K)
        if due: ch = bool(enter(now, G)) or True
        if look: L["q"] = q; n = scan(now, G); ch |= bool(n); log.info("xfast: новых взлётов %s, ждут %s, открыто %s", len(n), len(L["ждут"]), len(opened()))
        L["log"] = L["log"][-6000:]
    return bool((speak(now, post) if TG or post else False) | ch)
def loop():
    time.sleep(200)
    if TG: mm.TG_ALLOW.add("xfast")                                                              # владелец просил без предела (01.01), с 02.01 только вариант Е
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xfast load"); time.sleep(60)
    while True:
        try:
            if step(): save()
        except U.Closed as e: L["err"] = str(e); time.sleep(60)
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xfast")
        time.sleep(10)

# ───────────── страница ─────────────
def line(n, R): return n, len(R), sum(r > 0 for r in R), D.usd(purse(R)), D.pc(min(R)) if R else "—"
def pupil(): return [g["факт"]["итог"] for g in sorted((g for g in U.done() if g["t"] >= L.get("start", 1e12)), key=lambda g: g["T"])]
def deals(T, last):
    """Открытые или закрытые: главный вариант первым"""
    T = sorted(T, key=lambda g: (-g["t"], g["в"] != MAIN, g["в"]))
    return [(f"{g['c']}, {g['в']}", *last(g)) for g in T]
def section(now=None, full=False):
    now = now or time.time(); o = opened(); s = f"Сбой: {L['err']}." if L.get("err") else "Первый взгляд ещё не прошёл." if not L.get("t") else f"Цены на {my(L['t'], '%d.%m %H:%M')}, {Z8}."
    if L.get("t") and now - L["t"] > 300: s += f" ⚠️ Молчит {(now - L['t']) / 60:.0f} минут."
    b = f"<h2>⚡ Быстрый</h2><div class=m>{D.esc(s)} Бумага: настоящих сделок нет.</div>" + D.tab(("Тейк и стоп", "Сделок", "В плюсе", "Счёт из 100 $", "Худшая"), [line(f"{v}: {100 * a:.0f}% и {100 * c:.0f}%", [g["факт"]["итог"] for g in done(v)]) for v, (a, c) in VAR.items()] + [line("Ученик: сутки", pupil())], "n") + "<div class=m>В Telegram идёт вариант Е. Д и Е выбраны, когда всю историю уже видели, поэтому судит только живой счёт.</div>"
    b += "<h2>Открытые</h2>" + D.tab(("Монета", "Вход", "Сейчас", "Лучший момент", "Худший момент", "Тейк", "Стоп"), deals(o, lambda g: (xsay.num(g["px"]), xsay.num(g.get("сейчас")), U.when(g, "верх"), U.when(g, "низ"), xsay.num(g["тейк"]), xsay.num(g["стоп"]))), "n") if o else "<div>Открытых нет.</div>"
    z = [g for g in L["log"] if g.get("факт")][-60:]
    if full and z: b += "<h2>Закрытые</h2>" + D.tab(("Монета", "Итог", "Лучший момент", "Худший момент", "Вышли", "Почему"), deals(z, lambda g: (D.pc(g["факт"].get("итог")), U.when(g, "верх"), U.when(g, "низ"), left_(g, "%d.%m %H:%M"), g["факт"]["почему"])), "n")
    return b + ("<div class=m>Лучший и худший момент: насколько цена была за нас и против нас, без издержек.</div>" if o or full and z else "") + ("" if full else f"<p><a href='/fast?t={D.esc(request.args.get('t', ''))}'>Все сделки «Быстрого»</a></p>")
@mm.app.route("/fast")
def fast_page():
    if not D.ok(): return "forbidden", 403
    with LOCK: return "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Быстрый</title>" + D.CSS + section(full=True)
@mm.app.route("/fast/log")
def fast_log():
    if not D.ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, **{k: L.get(k) for k in ("t", "start", "err", "ждут", "log")}})

if ON: threading.Thread(target=loop, daemon=True, name="xfast").start()
