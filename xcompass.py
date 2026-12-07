# xcompass.py — 🧭 КОМПАС МОДЕЛЬЕРА (07.12). Только запись и страница, ничего не торгует и алертов не шлёт.
#   Зачем: модельер умеет предсказывать, ГДЕ будет большое движение (навык по Брайеру +0,32 на 109 сверках 06–07.12), но не
#   направление: все проверки «вверх или вниз» на истории не прошли (журнал: направления, G1–G4, LP1–LP2, N5–N6, K1).
#   Компас называет направление ТОЛЬКО там, где у нас есть проверенное преимущество, и честно пишет «нет преимущества» в
#   остальных случаях. Каждое направление сверяется через 24 и 72 ч с рынком (средняя по 8 крупным монетам) — видно,
#   сбывается ли оно вживую.
#   Источники направления (только проверенные):
#     ШОРТ · корейский памп — сигнал xupbit за последние 24 ч (история 07–11.2026: отстаёт от рынка >5% за 24 ч в 60%, случайная 12%).
#     ШОРТ · делистинг/тег — открытый шорт xbdl (история: +10–12% на сделку).
#     ЛОНГ · тренд — xtrend: закрытие > средней 50 дней и доходность 30 дней > 0 (история 2020–2026: ×37,9, просадка −45%).
#   Предупреждение (не меняет направление): xfree P(+10% за 24 ч) ≥ 0,3 у шорта — риск сквиза (наблюдение ⚠️, не доказано).
#   Страницы (?t=STATS_TOKEN): /compass, /compass/brief. XCP_ON=0 — выключить.
import os, sys, time, json, threading, logging, statistics
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xcompass v1 · 07.12"
ON = env("XCP_ON", "1") == "1"
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
MKT = ["BTC", "ETH", "SOL", "XRP", "DOGE", "BNB", "ADA", "LINK"]
log = logging.getLogger("xcompass")
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def mod(name):
    return getattr(sys.modules.get(name), "L", None) or {}

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'compass_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("calls", []), ("now", {})):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        L["calls"] = L["calls"][-1500:]
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('compass_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))

def prices():
    d = requests.get(f"{GATE}/tickers", timeout=20).json()
    return {x["contract"][:-5]: float(x["last"]) for x in d if x["contract"].endswith("_USDT") and float(x.get("last") or 0) > 0}

def xfree_up():
    rows = mod("xfree").get("last") or []
    return {r["coin"]: r.get("up", 0) for r in rows}

def current(now):
    """Монета → (направление, причина)."""
    out = {}
    for s in mod("xupbit").get("pump_sig") or []:
        if now - s.get("t", 0) < 24 * 3600 and "пропуск" not in str(s.get("state", "")):
            out[s["coin"]] = ("шорт", "корейский памп: история — отстаёт от рынка >5% за 24 ч в 60% (случайная 12%)")
    for p in mod("xbdl").get("open") or []:
        out[p["c"]] = ("шорт", "делистинг/тег мониторинга: история +10–12% на сделку")
    for c, st in (mod("xtrend").get("state") or {}).items():
        if st.get("выше_средней") and st.get("доходность_30д_%", 0) > 0 and c not in out:
            out[c] = ("лонг", "тренд: выше средней 50 дней и рост за 30 дней (история ×37,9 против ×20,5 у «держать»)")
    return out

def step():
    now = time.time(); px = prices(); up = xfree_up()
    cur = current(now)
    view = {}
    for c, (d, why) in cur.items():
        warn = "риск сквиза: P(+10% за 24 ч) ≥ 0,3" if d == "шорт" and up.get(c, 0) >= 0.3 else ""
        view[c] = {"направление": d, "почему": why, "предупреждение": warn, "P_вверх10": up.get(c)}
        last = next((x for x in reversed(L["calls"]) if x["coin"] == c and x["dir"] == d), None)
        if (not last or now - last["t"] > 24 * 3600) and c in px:
            L["calls"].append({"coin": c, "dir": d, "t": now, "px": px[c], "why": why.split(":")[0], "warn": bool(warn),
                               "mkt0": {m: px[m] for m in MKT if m in px}})
    L["now"] = view; L["t_run"] = now
    for x in L["calls"]:                      # сверка 24 / 72 ч: доход позиции минус доход рынка (средняя 8 монет)
        for h in (24, 72):
            k = f"r{h}"
            if k in x or now - x["t"] < h * 3600 or x["coin"] not in px: continue
            mk = [px[m] / x["mkt0"][m] - 1 for m in x["mkt0"] if m in px]
            rel = (px[x["coin"]] / x["px"] - 1) - (statistics.mean(mk) if mk else 0)
            x[k] = round(rel * (1 if x["dir"] == "лонг" else -1), 4)
    save()

def summary():
    out = {}
    for d in ("шорт", "лонг"):
        for why in sorted({x["why"] for x in L.get("calls", []) if x["dir"] == d}):
            for h in (24, 72):
                r = [x[f"r{h}"] for x in L["calls"] if x["dir"] == d and x["why"] == why and f"r{h}" in x]
                if r:
                    out[f"{d} · {why} · {h} ч"] = {"n": len(r), "сбылось_%": round(sum(v > 0 for v in r) / len(r) * 100),
                                                   "ср_относительно_рынка_%": round(statistics.mean(r) * 100, 2)}
    return out

def loop():
    time.sleep(240)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xcompass load"); time.sleep(60)
    while True:
        try:
            with LOCK:
                step()
        except Exception as e:
            L["err"] = str(e)[:150]
        time.sleep(3600)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/compass")
def compass_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "сейчас": L.get("now"), "сбываемость": summary(),
                        "направлений_всего": len(L.get("calls") or []), "последний_расчёт": lt(L["t_run"]) if L.get("t_run") else None,
                        "остальные_монеты": "нет проверенного преимущества по направлению", "ошибка": L.get("err"),
                        "последние": (L.get("calls") or [])[-50:]})

@mm.app.route("/compass/brief")
def compass_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        now = L.get("now") or {}; s = summary()
    t = "🧭 Компас: " + (", ".join(f"{c} — {v['направление']}" + (" ⚠️" if v["предупреждение"] else "") for c, v in now.items())
                       or "сейчас нет монет с проверенным направлением")
    for k, v in s.items():
        t += f"\n{k}: n={v['n']}, сбылось {v['сбылось_%']}%, относительно рынка {v['ср_относительно_рынка_%']:+.2f}%"
    return t, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
