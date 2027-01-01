# xfast.py — ⚡ БЫСТРЫЙ (01.01.2027). Монета взлетела, а её не покупают: бумажный шорт, маленький тейк, короткий стоп, следующая. НИЧЕГО НЕ ТОРГУЕТ.
#   Взлёты находит по правилу «Ученика» и его же функциями (xpupil не меняется), входит через те же 15 минут по цене покупателя на Gate. Варианты сразу: А 3/5, Б 3/10, В 5/10, Г 20/40 (тейк/стоп, %). Г выбран на ранней половине истории из 20 сеток и прошёл позднюю (docs/FAST.md). Через сутки выход по рынку.
#   Одна монета — одна сделка на вариант. Снова только если час нового взлёта начался после закрытия прошлой. 5% счёта. Минус 0,4% и фандинг.
#   Цена: закрытые минутные свечи Gate, раз в минуту. Задело и тейк, и стоп — стоп. Открылась выше стопа — выход по открытию. Сервер молчал — дочитает пропущенные минуты и решит так же, как если бы не молчал.
#   Telegram: каждый вход, каждый итог ответом, раз в день строка. Без предела, всегда «бумага». Разбор — docs/FAST.md. Страница: /fast и раздел на /decide. Выключатель XFAST_ON=0, сообщения отдельно XFAST_TG=0.
import json, logging, math, os, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay, xdecide as D, xpupil as U

log = logging.getLogger("xfast")
VERSION = "xfast v1.1 · 02.01"
ON = os.environ.get("XFAST_ON", "1") == "1"; TG = os.environ.get("XFAST_TG", "1") == "1"
VAR = {"А": (.03, .05), "Б": (.03, .10), "В": (.05, .10), "Г": (.20, .40)}; STAKE, COST, HOLD, Q, KEY = .05, .004, 86400, 900, "fast_v1"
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
        L["ждут"].remove(w)
        if now - w["t0"] > Q + 600 or w["c"] not in G: continue                                  # проспали вход: сделки не было
        px = G[w["c"]][0]; T = [dict(id=f"{w['c']}-{v}-{w['t0']}", в=v, t=int(now), T=int(now) + HOLD, px=px, тейк=px * (1 - a), стоп=px * (1 + b), **w) for v, (a, b) in VAR.items() if free(w["c"], v, w["t0"])]; L["log"] += T
        if T: o.append(T)
    return o
def candles(c, a, b): return [(int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in U.get(f"{U.GATE}/candlesticks", contract=f"{c}_USDT", interval="1m", **{"from": int(a), "to": int(b)})]
def bar(g, t, o, h, l, c):
    """Одна закрытая минута → (цена выхода, причина) или None"""
    first = t <= g["t"]                                                                          # минута входа: что было до входа, не знаю, поэтому тейк в ней не засчитываю
    if h >= g["стоп"]: return max(g["стоп"], g["стоп"] if first else o), "стоп"
    if l < g["тейк"] and not first: return g["тейк"], "тейк"
def watch(now, G, pay=None, K=None):
    """Раз в минуту: закрытые минуты каждой открытой монеты"""
    o = []; pay = pay or U.fund; K = K or candles; end = int(now) // 60 * 60
    for c in {g["c"] for g in opened()}:
        M = [g for g in opened() if g["c"] == c]; a = min(g.get("до", g["t"] // 60 * 60) for g in M); X = []
        if any(not g.get("вых") for g in M) and a < end:
            try: X = sorted(x for x in K(c, a, end) if x[0] + 60 <= end)
            except Exception as e: L["err"] = f"свечи {c}: {type(e).__name__}"; log.warning("xfast: свечи %s: %s", c, type(e).__name__)
        for g in M:
            if c in G: g["сейчас"] = G[c][1]
            for x in X:
                if g.get("вых") or x[0] < g.get("до", g["t"] // 60 * 60) or x[0] >= g["T"]: continue
                g["до"] = x[0] + 60; g["посл"] = x[4]; r = bar(g, *x)
                if r: g["вых"] = [r[0], x[0] + 60, r[1]]
            if not g.get("вых") and now >= g["T"] and (g.get("до", 0) >= g["T"] // 60 * 60 or now - g["T"] > 1800):
                p = G[c][1] if c in G and now - g["T"] < 300 else g.get("посл")
                if p: g["вых"] = [p, g["T"], "сутки прошли"]
                elif now - g["T"] > 7200: g["факт"] = {"t": int(now), "почему": "нет цены"}
            if g.get("вых"):
                p, t, w = g["вых"]; u = pay(c, g["t"], t)
                if u is None and now - t < 1800: continue                                        # фандинг не ответил: спрошу через минуту
                g["факт"] = {"t": int(t), "выход": p, "почему": w, "фандинг": u, "итог": round(1 - p / g["px"] - COST + (u or 0), 5)}; [g.pop(k, None) for k in ("вых", "посл", "до")]; o.append(g)
    return o

# ───────────── Telegram ─────────────
END_ = "🟡 Бумага. Настоящей сделки нет."
def hello(T): g = T[0]; return "\n".join([f"⚡ Быстрый, бумага: 🔻 {g['c']} вниз", f"За час {D.pc(g['час'], 0)}, а покупают {100 * g['покупки']:.0f} из 100 $", f"Вход: {xsay.num(g['px'])}"] + [f"{g['в']}: тейк {xsay.num(g['тейк'])} (−{100 * VAR[g['в']][0]:.0f}%), стоп {xsay.num(g['стоп'])} (+{100 * VAR[g['в']][1]:.0f}%)" for g in T] + [f"Не позже {D.lt(g['T'])} Мск.", END_])
def bye(g): r = g["факт"]["итог"]; return "\n".join([f"{'✅' if r > 0 else '❌'} Бумага, {g['c']}, вариант {g['в']}: {g['факт']['почему']}", f"{'Взяли' if r > 0 else 'Потеряли'} {D.pc(r)} на сделку после издержек. Вышли по {xsay.num(g['факт']['выход'])}.", f"Счёт {g['в']}: {D.usd(g['счёт'])} из 100 $."])
def day(d):
    """Строка за день по Москве: что закрылось"""
    Z = {v: [g["факт"]["итог"] for g in done(v) if D.lt(g["факт"]["t"], "%Y-%m-%d") == d] for v in VAR}; n = sum(map(len, Z.values())); return f"📒 Бумага, «Быстрый» за {d[8:]}.{d[5:7]}: " + (f"сделок {n}, в плюсе {sum(r > 0 for z in Z.values() for r in z)}. Итог дня: " + ", ".join(f"{v} {D.pc(purse(z) / 100 - 1, 2)}" for v, z in Z.items()) + "." if n else "закрытых сделок нет.")
def speak(now, post=None):
    post = post or (lambda t, r=None: xsay.post(t, "xfast", r)); ch = False
    for g in L["log"]:
        if "tg" not in g and not g.get("нем") and not g.get("факт") and now - g["t"] < 900:
            T = [x for x in L["log"] if x["c"] == g["c"] and x["t"] == g["t"]]; i = post(hello(T))
            if i: [x.update(tg=i) for x in T]; ch = True
        elif "итог" in (g.get("факт") or {}) and not g.get("сказал") and now - g["факт"]["t"] < 6 * 3600:
            if post(bye(g), g.get("tg")): g["сказал"] = 1; ch = True
    d = D.lt(now, "%Y-%m-%d")
    if L.get("день") != d:
        if not L.get("день") or post(day(D.lt(now - 86400, "%Y-%m-%d"))) or (now + 10800) % 86400 > 10800: L["день"] = d; ch = True      # не дошло за три часа — строка пропадает
    return ch

# ───────────── хранение и круг ─────────────
def load(): r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1
def save():
    if L.get("loaded"):
        with LOCK: js = json.dumps({k: L[k] for k in ("log", "ждут", "start", "день") if k in L}, ensure_ascii=False)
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
        if due: ch = bool(enter(now, G)) or True
        if look: L["q"] = q; n = scan(now, G); ch |= bool(n); log.info("xfast: новых взлётов %s, ждут %s, открыто %s", len(n), len(L["ждут"]), len(opened()))
        L["log"] = L["log"][-6000:]
    return bool((speak(now, post) if TG or post else False) | ch)
def loop():
    time.sleep(200)
    if TG: mm.TG_ALLOW.add("xfast")                                                              # владелец просил каждый вход и каждый итог, без предела (01.01)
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
def section(now=None):
    now = now or time.time(); o = opened()[::-1]; s = f"Сбой: {L['err']}." if L.get("err") else "Первый взгляд ещё не прошёл." if not L.get("t") else f"Цены на {D.lt(L['t'])} Мск."
    if L.get("t") and now - L["t"] > 300: s += f" ⚠️ Молчит {(now - L['t']) / 60:.0f} минут."
    b = f"<h2>⚡ Быстрый</h2><div class=m>{D.esc(s)} Бумага: настоящих сделок нет.</div>" + D.tab(("Тейк и стоп", "Сделок", "В плюсе", "Счёт из 100 $", "Худшая"), [line(f"{v}: {100 * a:.0f}% и {100 * c:.0f}%", [g["факт"]["итог"] for g in done(v)]) for v, (a, c) in VAR.items()] + [line("Ученик: сутки", pupil())], "n")
    return b + ("<h2>Открытые</h2>" + D.tab(("Монета", "Вход", "Сейчас", "Тейк", "Стоп"), [(f"{g['c']}, {g['в']}", *(xsay.num(g.get(k)) for k in ("px", "сейчас", "тейк", "стоп"))) for g in o], "n") if o else "<div>Открытых нет.</div>")
@mm.app.route("/fast")
def fast_page():
    if not D.ok(): return "forbidden", 403
    with LOCK: return "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Быстрый</title>" + D.CSS + section()
@mm.app.route("/fast/log")
def fast_log():
    if not D.ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, **{k: L.get(k) for k in ("t", "start", "err", "ждут", "log")}})

if ON: threading.Thread(target=loop, daemon=True, name="xfast").start()
