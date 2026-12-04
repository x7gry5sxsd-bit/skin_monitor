# xann.py — БУМАГА «вход на анонсе листинга» (источник 6, исследование 04.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Берёт новые события базы (xbase): анонсы Upbit/Bithumb о листинге (kr_notice: листинг), анонсы Binance/OKX/Bitget
#   (listing_ann) и новые пары на биржах (new_market). Если у монеты есть перп на Gate — бумажный лонг по ask Gate:
#   маржа XAN_USD ($5), плечо XAN_LEV (7) → стоп −7% цены = −50% маржи (правило пользователя). Пишу первое касание тейков
#   +3/5/10/20/30/50% и стопов −5/7/10% за 24 ч, отметки 5 мин / 1 ч / 4 ч / 24 ч — лучший тейк выбирается по данным.
#   Итог отдельно по источнику анонса и по «молодости» перпа на Gate (новая монета или старая).
#   Задержка: xbase опрашивает анонсы раз в 30–60 с, я базу — раз в 20 с → вход через ~1–1,5 мин после анонса (честная оценка).
#   Страницы (?t=STATS_TOKEN): /ann — всё (JSON), /ann/brief — коротко. XAN_ON=0 — выкл.
import os, time, json, threading, logging
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xann v1.1 · 04.12"
ON = env("XAN_ON", "1") == "1"
TG = env("XAN_TG", "1") == "1"
USD = float(env("XAN_USD", "5")); LEV = float(env("XAN_LEV", "7"))
SL_MAIN = 0.5 / LEV                                    # −50% маржи
TPS = [0.03, 0.05, 0.10, 0.20, 0.30, 0.50]; SLS = [0.05, 0.07, 0.10]
MARKS = {"5m": 300, "1h": 3600, "4h": 14400, "24h": 86400}
TAKER = 0.00075
KINDS = ("kr_notice", "listing_ann", "new_market")
API = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xann")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {}
LOCK = threading.RLock()
CT = {"t": 0, "d": {}}

def lt(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3600))

def contracts():
    if time.time() - CT["t"] > 3600:
        r = S.get(f"{API}/contracts", timeout=30).json()
        if isinstance(r, list) and r:
            CT["d"] = {c["name"][:-5]: c for c in r if c.get("name", "").endswith("_USDT") and not c.get("in_delisting")}
            CT["t"] = time.time()
    return CT["d"]

def ask_bid(c):
    r = S.get(f"{API}/order_book", params={"contract": f"{c}_USDT", "limit": 1}, timeout=15).json()
    return float(r["asks"][0]["p"]), float(r["bids"][0]["p"])

def last(c):
    r = S.get(f"{API}/tickers", params={"contract": f"{c}_USDT"}, timeout=15).json()
    return float(r[0]["last"]) if r else None

def age_days(c, d):
    for k in ("create_time", "launch_time"):
        try:
            v = float(d.get(k) or 0)
            if v > 1e9: return round((time.time() - v) / 86400, 1)
        except Exception:
            pass
    try:                                               # нет поля — по самой ранней дневной свече за ~3 мес.
        r = S.get(f"{API}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1d", "limit": 90}, timeout=15).json()
        if isinstance(r, list) and r:
            return round((time.time() - int(r[0]["t"])) / 86400, 1) if len(r) < 90 else 90.0
    except Exception:
        pass
    return None

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'ann_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    L.setdefault("open", []); L.setdefault("done", []); L.setdefault("cool", {}); L.setdefault("start", int(time.time()))
    if "seen" not in L:                                # первый запуск: старые события не берём
        r = xpaper.q("SELECT COALESCE(MAX(seen), 0) FROM base_ev", fetch=True)
        L["seen"] = int(r[0][0] or 0) if r else 0
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('ann_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""",
                     (json.dumps(L),))
        except Exception:
            log.exception("xann save")

def new_events(now):
    rows = xpaper.q("""SELECT id, t, seen, kind, sub, sym, info FROM base_ev WHERE seen > %s AND kind = ANY(%s) ORDER BY seen""",
                    (L["seen"], list(KINDS)), fetch=True) or []
    for r in rows:
        L["seen"] = max(L["seen"], int(r[2]))
        eid, t, seen, kind, sub, sym, info = r
        if kind == "kr_notice" and "листинг" not in (sub or ""): continue
        if kind == "new_market" and (sub or "").startswith("gate"): continue      # новая пара на самом Gate — это не чужой анонс
        c = (sym or "").upper()
        d = contracts().get(c)
        if not d or now - L["cool"].get(c, 0) < 24 * 3600: continue
        if now - int(seen) > 600: continue                                       # событие старше 10 мин — вход уже не «на анонсе»
        try:
            ask, bid = ask_bid(c)
        except Exception:
            continue
        L["cool"][c] = int(now)
        src = {"kr_notice": f"Корея:{sub}", "listing_ann": f"анонс:{sub}", "new_market": f"новая пара:{sub}"}[kind]
        o = {"id": eid, "c": c, "src": src, "t_ev": int(t), "t": int(now), "px": ask, "spr": (ask - bid) / ask, "hi": ask, "lo": ask,
             "first": {}, "m": {}, "age": age_days(c, d), "vol": float(d.get("trade_size") or 0)}
        L["open"].append(o)
        if TG:
            mm.tg(f"🧪📢 АНОНС-ЛИСТИНГ · бумага: {c} — {src} (задержка {int(now - int(t))} с). Бумажный лонг Gate по {ask:g}, "
                  f"${USD:g} × {LEV:g}, стоп −{SL_MAIN * 100:.0f}% цены (−50% маржи); пишу, какой тейк +3…50% сработал бы первым, 24 ч."
                  + (f" Перпу на Gate {o['age']:g} дн." if o["age"] is not None else ""))

def kr_start(c, after):
    """(v1.1) Время старта торгов в Корее по монете — из модуля xupbit (когда торги реально открылись)."""
    try:
        import xupbit
        ts = [int(e["t_start"]) for e in (xupbit.L.get("ev") or []) if e.get("coin") == c and int(e.get("t_start") or 0) >= after - 3600]
        return min(ts) if ts else None
    except Exception:
        return None

def track(now):
    keep = []
    for o in L["open"]:
        if o["src"].startswith("Корея") and "до_старта" not in o:      # (v1.1) правило P1: выход через 1 ч после старта торгов
            ts = o.get("t_start") or kr_start(o["c"], o["t_ev"])
            if ts: o["t_start"] = ts
            if (ts and now >= ts + 3600) or now - o["t"] >= 12 * 3600:
                try:
                    p_ = last(o["c"])
                except Exception:
                    p_ = None
                if p_:
                    o["до_старта"] = round(p_ / o["px"] - 1 - 2 * TAKER - o["spr"] / 2, 4)
                    if TG:
                        mm.tg(f"🧪📢 АНОНС-ЛИСТИНГ · итог «до старта» {o['c']}: лонг от анонса до +1 ч после старта торгов в Корее → "
                              f"{o['до_старта'] * 100:+.1f}% после издержек" + ("" if ts else " (старт не увидел — закрыл через 12 ч)"))
        try:
            p = last(o["c"])
        except Exception:
            p = None
        if p:
            o["hi"] = max(o["hi"], p); o["lo"] = min(o["lo"], p)
            for tp in TPS:
                if f"t{tp}" not in o["first"] and o["hi"] >= o["px"] * (1 + tp): o["first"][f"t{tp}"] = int(now)
            for sl in SLS:
                if f"s{sl}" not in o["first"] and o["lo"] <= o["px"] * (1 - sl): o["first"][f"s{sl}"] = int(now)
            for k, sec in MARKS.items():
                if k not in o["m"] and now - o["t"] >= sec:
                    o["m"][k] = round(p / o["px"] - 1, 4)
        if "24h" in o["m"] or now - o["t"] > 30 * 3600:
            o["max_%"] = round((o["hi"] / o["px"] - 1) * 100, 1); o["min_%"] = round((o["lo"] / o["px"] - 1) * 100, 1)
            L["done"] = (L["done"] + [o])[-1000:]
            if TG:
                mm.tg(f"🧪📢 АНОНС-ЛИСТИНГ · итог {o['c']} ({o['src']}): 1 ч {o['m'].get('1h', 0) * 100:+.1f}%, 24 ч {o['m'].get('24h', 0) * 100:+.1f}%, "
                      f"максимум {o['max_%']:+.1f}%, минимум {o['min_%']:+.1f}%")
            continue
        keep.append(o)
    L["open"] = keep

def res(o, tp, sl):
    a, b = o["first"].get(f"t{tp}"), o["first"].get(f"s{sl}")
    cost = 2 * TAKER + o["spr"] / 2
    if a and (not b or a < b): return tp - cost
    if b: return -sl - cost - 0.003
    return o["m"].get("24h", 0) - cost

def grid(sub):
    out = []
    for tp in TPS:
        for sl in SLS:
            rs = [res(o, tp, sl) for o in sub]
            if rs:
                out.append({"тейк_%": round(tp * 100), "стоп_%": round(sl * 100), "n": len(rs), "ср_%": round(sum(rs) / len(rs) * 100, 2),
                            "в_плюсе_%": round(sum(r > 0 for r in rs) / len(rs) * 100),
                            "$_на_сделку": round(sum(rs) / len(rs) * USD * LEV, 2)})
    return sorted(out, key=lambda x: -x["ср_%"])

def stats():
    d = L.get("done") or []
    groups = {"все": d}
    for o in d:
        groups.setdefault("источник " + o["src"].split(":")[0], []).append(o)
        if o.get("age") is not None:
            groups.setdefault("перп моложе 30 дн." if o["age"] < 30 else "перп старше 30 дн.", []).append(o)
    return {k: {"n": len(v), "лучшие": grid(v)[:3]} for k, v in groups.items() if v}

def brief():
    s = stats()
    pre = [o["до_старта"] for o in (L.get("done") or []) + (L.get("open") or []) if "до_старта" in o]
    t = f"{VERSION}. С {lt(L.get('start', time.time()))}: сделок закрыто {len(L.get('done') or [])}, открыто {len(L.get('open') or [])}."
    for k, v in s.items():
        b = v["лучшие"][0] if v["лучшие"] else None
        if b:
            t += (f"\n{k}: {v['n']} сд., лучший тейк +{b['тейк_%']}% / стоп −{b['стоп_%']}% → {b['ср_%']:+.2f}% на сделку "
                  f"(≈${b['$_на_сделку']:+.2f} при ${USD:g}×{LEV:g}), в плюсе {b['в_плюсе_%']}%")
    if pre:
        t += (f"\nКорея «вход до старта» (анонс → +1 ч после старта): {len(pre)} сд., в среднем {sum(pre) / len(pre) * 100:+.2f}%, "
              f"в плюсе {round(100 * sum(x > 0 for x in pre) / len(pre))}% (история Upbit: +10,8%, не доказано — копим)")
    for o in (L.get("open") or [])[-5:]:
        t += f"\nоткрыт {o['c']} ({o['src']}) с {lt(o['t'])}: максимум {(o['hi'] / o['px'] - 1) * 100:+.1f}%"
    return t

def loop():
    time.sleep(200)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xann load"); time.sleep(60)
    n = 0
    while True:
        try:
            with LOCK:
                now = time.time()
                new_events(now)
                if n % 3 == 0: track(now)
                save()
        except Exception:
            log.exception("xann")
        n += 1
        time.sleep(20)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/ann")
def ann_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "итог": stats(), "открыто": L.get("open"), "закрыто": (L.get("done") or [])[-100:]})

@mm.app.route("/ann/brief")
def ann_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else "ещё загружается"
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
