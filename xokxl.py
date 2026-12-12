# xokxl.py — БУМАГА «шорт после листинга новой монеты на споте OKX» (исследование 30.11). НИЧЕГО НЕ ТОРГУЕТ.
#   История (14 мес., 36 настоящих новых монет, у которых перп на Gate был ≥ 2 суток ДО листинга): с 1-го часа после старта
#   торгов на OKX до 7 дней монета на Gate отстала от BTC в среднем на 6,9% (медиана −5,5%, вниз в 69%, t −2,2).
#   Новые ПАРЫ к старым монетам (OKX добавляет USD/USDC пачками) эффекта не дают — их пропускаю.
#   Что делает: раз в XOK_EVERY_S (120 с) берёт список спот-инструментов OKX (поле listTime — время старта торгов).
#   Новая монета (у этого тикера на OKX не было ни одной пары раньше) → если на Gate есть перп и он торгуется ≥ 48 ч →
#   бумажный шорт через XOK_ENTRY_M (60) мин после старта по лучшему bid Gate, выход через XOK_HOLD_H (168) ч по ask.
#   Итог: после комиссии 0,075% ×2 и РЕАЛЬНОГО фандинга Gate за время позиции; отдельно — ход сверх BTC и «что было бы со стопом
#   +XOK_SL (30%)». $XOK_USD (300) ×3. Первый запуск: всё, что уже есть на OKX, запоминаю и не трогаю.
#   Страницы (?t=STATS_TOKEN): /okxl — всё (JSON), /okxl/brief — коротко. XOK_ON=0 — выкл.
import os, time, json, threading, logging
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xokxl v1 · 30.11"
ON = env("XOK_ON", "0") == "1"
EVERY = max(60.0, float(env("XOK_EVERY_S", "120")))
ENTRY_M = float(env("XOK_ENTRY_M", "60")); HOLD_H = float(env("XOK_HOLD_H", "168"))
USD = float(env("XOK_USD", "300")); LEV = 3
SL = float(env("XOK_SL", "0.30"))
TAKER = 0.00075
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xokxl")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def say(text):
    mm.tg("🧪🅾️ OKX-ЛИСТИНГ-ШОРТ · бумага: " + text)

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'okxl_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("first", {}), ("plan", []), ("open", []), ("done", []), ("skip", []), ("net", {"n": 0, "pnl": 0.0, "win": 0, "rel": 0.0}),
                 ("start", int(time.time()))):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('okxl_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))

def okx_spot():
    d = S.get("https://www.okx.com/api/v5/public/instruments", params={"instType": "SPOT"}, timeout=20).json()["data"]
    out = {}
    for x in d:
        b = (x.get("baseCcy") or "").upper(); t = int(x.get("listTime") or 0) // 1000
        if b and t > 0:
            out[b] = min(out.get(b, 10 ** 12), t)
    return out

def gate_perp_ok(coin, t0):
    """Перп на Gate есть и торговался ≥ 48 ч до листинга на OKX."""
    try:
        c = S.get(f"{GATE}/contracts/{coin}_USDT", timeout=15).json()
        if not c.get("name") or c.get("in_delisting"):
            return "на Gate нет перпа"
        ct = int(c.get("create_time") or c.get("launch_time") or 0)
        if ct and ct > t0 - 48 * 3600:
            return "перп на Gate появился меньше чем за 48 ч до листинга"
        return None
    except Exception:
        return "Gate не ответил"

def book(coin):
    d = S.get(f"{GATE}/order_book", params={"contract": f"{coin}_USDT", "limit": 1}, timeout=10).json()
    return float(d["bids"][0]["p"]), float(d["asks"][0]["p"])

def last(coin):
    d = S.get(f"{GATE}/tickers", params={"contract": f"{coin}_USDT"}, timeout=10).json()
    return float(d[0]["last"]) if isinstance(d, list) and d else None

def funding_sum(coin, a, b):
    """Сумма ставок фандинга Gate между a и b (для шорта: плюс — получает, минус — платит)."""
    try:
        d = S.get(f"{GATE}/funding_rate", params={"contract": f"{coin}_USDT", "limit": 100}, timeout=15).json()
        return sum(float(x["r"]) for x in d if a < int(x["t"]) <= b)
    except Exception:
        return 0.0

def step(now):
    cur = okx_spot()
    if not L["first"]:                                  # первый запуск — только запоминаю
        L["first"] = cur; return
    for b, t0 in cur.items():
        if b in L["first"]:
            continue
        L["first"][b] = t0
        if now - t0 > 6 * 3600:                         # старое (сервер был выключен) — не беру
            L["skip"] = (L["skip"] + [{"coin": b, "t0": t0, "why": "увидел позже 6 ч после старта"}])[-100:]; continue
        why = gate_perp_ok(b, t0)
        if why:
            L["skip"] = (L["skip"] + [{"coin": b, "t0": t0, "why": why}])[-100:]; continue
        L["plan"].append({"coin": b, "t0": t0, "enter": t0 + ENTRY_M * 60})
        say(f"новая монета {b} на OKX (старт {lt(t0)}), бумажный шорт на Gate в {lt(t0 + ENTRY_M * 60)}")
    keep = []
    for p in L["plan"]:
        if now < p["enter"]:
            keep.append(p); continue
        if now - p["enter"] > 1800:
            L["skip"] = (L["skip"] + [{"coin": p["coin"], "t0": p["t0"], "why": "пропустил время входа"}])[-100:]; continue
        try:
            bid, ask = book(p["coin"]); btc = last("BTC")
        except Exception:
            keep.append(p); continue
        L["open"].append({"coin": p["coin"], "t0": p["t0"], "t": int(now), "px": bid, "btc": btc, "hi": bid, "exit": int(p["t0"] + HOLD_H * 3600)})
        say(f"шорт {p['coin']} по {bid:g} (бумага), закрою {lt(p['t0'] + HOLD_H * 3600)}")
    L["plan"] = keep
    still = []
    for o in L["open"]:
        try:
            px = last(o["coin"])
        except Exception:
            px = None
        if px:
            o["hi"] = max(o["hi"], px)
        if now < o["exit"] or px is None:
            still.append(o); continue
        try:
            bid, ask = book(o["coin"]); btc = last("BTC")
        except Exception:
            still.append(o); continue
        f = funding_sum(o["coin"], o["t"], int(now))
        r = 1 - ask / o["px"] - 2 * TAKER + f
        rel = (o["px"] / ask) * (btc / o["btc"]) - 1 if btc and o.get("btc") else None
        stop = o["hi"] >= o["px"] * (1 + SL)
        d = dict(o, ex=ask, t_out=int(now), ret=round(r, 4), fund=round(f, 5), rel=round(rel, 4) if rel is not None else None,
                 pnl=round(r * USD * LEV, 2), stop_hit=stop)
        L["done"] = (L["done"] + [d])[-300:]
        n = L["net"]; n["n"] += 1; n["pnl"] = round(n["pnl"] + d["pnl"], 2); n["win"] += r > 0; n["rel"] = round(n["rel"] + (rel or 0), 4)
        say(f"закрыт {o['coin']}: {r * 100:+.1f}% (фандинг {f * 100:+.2f}%) = {d['pnl']:+.2f}$ на ${USD * LEV:g}" + (" · стоп +30% был бы задет" if stop else ""))
    L["open"] = still

def brief():
    n = L.get("net") or {}
    t = (f"{VERSION}. Слежу за спотом OKX: {len(L.get('first') or {})} монет. Бумага ${USD:g} ×{LEV}, вход через {ENTRY_M:g} мин после старта, "
         f"держу {HOLD_H:g} ч, комиссия и реальный фандинг учтены.\nИтог: сделок {n.get('n', 0)}, в плюсе {n.get('win', 0)}, {n.get('pnl', 0):+.2f}$"
         + (f", в среднем сверх BTC {n['rel'] / n['n'] * 100:+.1f}% (шорт)" if n.get("n") else ""))
    for p in L.get("plan", []):
        t += f"\nЖду входа: {p['coin']} в {lt(p['enter'])}"
    for o in L.get("open", []):
        t += f"\nОткрыт: {o['coin']} с {lt(o['t'])} по {o['px']:g}, максимум {o['hi']:g}, закрою {lt(o['exit'])}"
    for d in L.get("done", [])[-5:]:
        t += f"\nЗакрыт {d['coin']}: {d['ret'] * 100:+.1f}% (фандинг {d['fund'] * 100:+.2f}%), {d['pnl']:+.2f}$"
    for s in L.get("skip", [])[-5:]:
        t += f"\nПропуск {s['coin']} ({lt(s['t0'])}): {s['why']}"
    return t

def loop():
    time.sleep(110)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xokxl load"); time.sleep(60)
    while True:
        try:
            with LOCK:
                step(time.time()); save()
        except Exception:
            log.exception("xokxl")
        time.sleep(EVERY)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/okxl")
def okxl_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "итог": L.get("net"), "ждёт": L.get("plan"), "открыто": L.get("open"),
                        "закрыто": L.get("done", [])[-50:], "пропуски": L.get("skip", [])[-50:]})

@mm.app.route("/okxl/brief")
def okxl_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else ("ещё загружается" if ON else "выключен (XOK_ON=0)")
    if request.args.get("tg") == "1": say(txt)
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
