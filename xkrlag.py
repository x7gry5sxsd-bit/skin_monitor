# xkrlag.py — РАЗГОН В КОРЕЕ ПО МИНУТАМ + бумажный лонг на Gate «на догонялку» (30.11). НИЧЕГО НЕ ТОРГУЕТ.
#   Зачем: корейский памп модуль xupbit видит только по закрытому часу. Но разгон начинается раньше: например, RE 30.11 —
#   Upbit +30% за час, а Gate за тот же час лишь +12,6%, и рос ещё несколько часов. Часовыми свечами это не проверить —
#   нужны минутные данные, их и копит этот модуль.
#   Раз в XKL_EVERY_S (60 с): цены ВСЕХ монет Upbit и Bithumb (KRW, один запрос на биржу) и всех перпов Gate (один запрос).
#   Сигнал: цена в Корее за XKL_WIN_M (15) мин ≥ +XKL_UP (8%), оборот в Корее за это время ≥ $XKL_MINV (300 тыс.),
#   Gate за те же минуты отстал минимум на XKL_LAG (4 п.п.), у перпа Gate оборот за сутки ≥ $1 млн, монета на корейской бирже
#   не новая (была в первом опросе или видна ≥ 24 ч). По монете — не чаще раза в 6 ч.
#   → алерт в Telegram (XKL_TG=1) и бумажный лонг на Gate по ask; отметки цены через 5, 15, 30, 60, 180 мин, максимум и минимум;
#   итог после комиссии 0,075% ×2 и половины спреда. Итог по корзинам «отставание Gate». Решаем по данным, не на глаз.
#   Страницы (?t=STATS_TOKEN): /krlag — всё (JSON), /krlag/brief — коротко. XKL_ON=0 — выкл.
import os, time, json, threading, logging, collections
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xkrlag v1 · 30.11"
ON = env("XKL_ON", "1") == "1"
TG = env("XKL_TG", "1") == "1"
EVERY = max(30.0, float(env("XKL_EVERY_S", "60")))
WIN = float(env("XKL_WIN_M", "15")) * 60
UP = float(env("XKL_UP", "0.08"))
MINV = float(env("XKL_MINV", "300000"))
LAG = float(env("XKL_LAG", "0.04"))
TAKER = 0.00075
MARKS = [5, 15, 30, 60, 180]
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xkrlag")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
BUF = collections.defaultdict(collections.deque)     # (биржа, монета) → (t, цена KRW, оборот 24ч KRW)
GB = collections.defaultdict(collections.deque)      # монета → (t, цена Gate)
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'krlag_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("known", {}), ("open", []), ("done", []), ("cool", {}), ("n_sig", 0), ("start", int(time.time()))):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('krlag_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))

def kr_tickers():
    out = {}
    try:
        for x in S.get("https://api.upbit.com/v1/ticker/all", params={"quote_currencies": "KRW"}, timeout=15).json():
            out[("upbit", x["market"][4:])] = (float(x["trade_price"]), float(x["acc_trade_price_24h"]))
    except Exception as e:
        L["err_upbit"] = str(e)[:80]
    try:
        d = S.get("https://api.bithumb.com/public/ticker/ALL_KRW", timeout=15).json()["data"]
        for c, x in d.items():
            if c == "date" or not isinstance(x, dict): continue
            out[("bithumb", c)] = (float(x["closing_price"]), float(x["acc_trade_value_24H"]))
    except Exception as e:
        L["err_bithumb"] = str(e)[:80]
    return out

def gate_tickers():
    d = S.get(f"{GATE}/tickers", timeout=20).json()
    return {x["contract"][:-5]: (float(x["last"]), float(x.get("volume_24h_quote") or 0)) for x in d
            if x["contract"].endswith("_USDT") and float(x.get("last") or 0) > 0}

def back(buf, t):
    """значение буфера ближе всего к моменту t (не позже)"""
    v = None
    for x in buf:
        if x[0] <= t: v = x
        else: break
    return v

def book(coin):
    d = S.get(f"{GATE}/order_book", params={"contract": f"{coin}_USDT", "limit": 1}, timeout=10).json()
    return float(d["bids"][0]["p"]), float(d["asks"][0]["p"])

def step(now):
    kr = kr_tickers()
    gt = gate_tickers()
    usdt = (kr.get(("upbit", "USDT")) or kr.get(("bithumb", "USDT")) or (1400.0, 0))[0]
    first = not L["known"]
    for (src, c), (p, v) in kr.items():
        b = BUF[(src, c)]; b.append((now, p, v))
        while b and now - b[0][0] > WIN + 600: b.popleft()
        L["known"].setdefault(f"{src}:{c}", 0 if first else int(now))
    for c, (p, v) in gt.items():
        b = GB[c]; b.append((now, p))
        while b and now - b[0][0] > WIN + 600: b.popleft()
    if first:
        return
    for (src, c), b in list(BUF.items()):
        if c not in gt or gt[c][1] < 1e6: continue
        if now - L["known"].get(f"{src}:{c}", 0) < 86400 and L["known"].get(f"{src}:{c}", 0) != 0: continue
        if now - L["cool"].get(c, 0) < 6 * 3600: continue
        a = back(b, now - WIN)
        if not a or now - a[0] < WIN - 120: continue
        p1, v1 = b[-1][1], b[-1][2]
        up = p1 / a[1] - 1
        if up < UP: continue
        turn = max(0.0, v1 - a[2]) / usdt
        if turn < MINV: continue
        g0 = back(GB[c], now - WIN)
        if not g0: continue
        gup = gt[c][0] / g0[1] - 1
        if up - gup < LAG: continue
        try:
            bid, ask = book(c)
        except Exception:
            continue
        L["cool"][c] = int(now); L["n_sig"] += 1
        prem = (p1 / usdt) / gt[c][0] - 1
        o = {"coin": c, "src": src, "t": int(now), "kr_up": round(up * 100, 1), "g_up": round(gup * 100, 1), "lag": round((up - gup) * 100, 1),
             "turn": round(turn), "prem": round(prem * 100, 1), "px": ask, "spr": (ask - bid) / ask, "m": {}, "hi": ask, "lo": ask}
        L["open"].append(o)
        if TG:
            mm.tg(f"🇰🇷⚡ Разгон в Корее: {c} {('Upbit' if src == 'upbit' else 'Bithumb')} {o['kr_up']:+.1f}% за {WIN / 60:.0f} мин "
                  f"(оборот ${turn / 1e3:,.0f} тыс.), Gate {o['g_up']:+.1f}% — отстаёт на {o['lag']} п.п., премия Кореи {o['prem']:+.1f}%. "
                  f"Бумажный лонг Gate по {ask:g}. Шорт-памп xupbit сработает позже, по закрытому часу.")
    keep = []
    for o in L["open"]:
        px = gt.get(o["coin"], (None,))[0]
        if px:
            o["hi"] = max(o["hi"], px); o["lo"] = min(o["lo"], px)
            for mk in MARKS:
                if str(mk) not in o["m"] and now - o["t"] >= mk * 60:
                    o["m"][str(mk)] = round(px * (1 - o["spr"] / 2) / o["px"] - 1 - 2 * TAKER, 4)
        if len(o["m"]) < len(MARKS) and now - o["t"] < 4 * 3600:
            keep.append(o); continue
        o["max_%"] = round((o["hi"] / o["px"] - 1) * 100, 1); o["min_%"] = round((o["lo"] / o["px"] - 1) * 100, 1)
        L["done"] = (L["done"] + [o])[-500:]
        if TG:
            mm.tg(f"🇰🇷⚡ Итог догонялки {o['coin']}: через 15 мин {o['m'].get('15', 0) * 100:+.1f}%, 60 мин {o['m'].get('60', 0) * 100:+.1f}%, "
                  f"3 ч {o['m'].get('180', 0) * 100:+.1f}% (максимум {o['max_%']:+.1f}%, минимум {o['min_%']:+.1f}%)")
    L["open"] = keep
    if len(L["known"]) > 4000:
        L["known"] = dict(list(L["known"].items())[-3000:])

def stats():
    d = L.get("done") or []
    out = {}
    for mk in MARKS:
        v = [o["m"][str(mk)] for o in d if str(mk) in o["m"]]
        if v:
            out[f"{mk} мин"] = {"n": len(v), "ср_%": round(sum(v) / len(v) * 100, 2), "в_плюсе_%": round(sum(x > 0 for x in v) / len(v) * 100)}
    return out

def brief():
    t = (f"{VERSION}. Слежу за Кореей раз в {EVERY:.0f} с: {len(BUF)} монет. Сигнал: Корея ≥ +{UP * 100:g}% за {WIN / 60:.0f} мин, "
         f"оборот ≥ ${MINV / 1e3:.0f} тыс., Gate отстал ≥ {LAG * 100:g} п.п. Сигналов: {L.get('n_sig', 0)}, открыто {len(L.get('open', []))}, "
         f"закрыто {len(L.get('done', []))}.")
    for k, v in stats().items():
        t += f"\nЛонг Gate, выход через {k}: {v['n']} сд., в среднем {v['ср_%']:+.2f}%, в плюсе {v['в_плюсе_%']}%"
    for o in (L.get("open") or [])[-5:]:
        t += f"\nОткрыт {o['coin']} ({o['src']}) с {lt(o['t'])}: Корея {o['kr_up']:+}%, Gate {o['g_up']:+}%, вход {o['px']:g}"
    for o in (L.get("done") or [])[-5:]:
        t += f"\n{lt(o['t'])} {o['coin']}: Корея {o['kr_up']:+}%, отставание {o['lag']} п.п. → 15 мин {o['m'].get('15', 0) * 100:+.1f}%, 60 мин {o['m'].get('60', 0) * 100:+.1f}%, макс {o.get('max_%')}%"
    for k in ("err_upbit", "err_bithumb"):
        if L.get(k): t += f"\nОшибка {k}: {L[k]}"
    return t

def loop():
    time.sleep(100)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xkrlag load"); time.sleep(60)
    n = 0
    while True:
        try:
            with LOCK:
                step(time.time())
                n += 1
                if n % 5 == 0: save()
        except Exception:
            log.exception("xkrlag")
        time.sleep(EVERY)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/krlag")
def krlag_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "итог": stats(), "открыто": L.get("open"), "закрыто": (L.get("done") or [])[-100:]})

@mm.app.route("/krlag/brief")
def krlag_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else "ещё загружается"
    if request.args.get("tg") == "1": mm.tg(txt)
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
