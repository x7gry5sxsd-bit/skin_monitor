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
#   v1.1: + перекос стакана Upbit/Bithumb в момент сигнала (доля покупок в первых 10 уровнях) — итог отдельно для «покупатели давят»;
#         + бумажный лонг по каждой новой метке корейской биржи из xupbit (XKL_FLAG=1), отметки до 4 ч, итог по видам меток.
#   v1.2: + ЗАЖИГАНИЕ НА GATE (XKL_IGN=1): за 5 мин ≥ +8%, оборот ≥ ×20, выше суточного максимума → алерт «🚀» и бумажный лонг
#         с тейком +20% и стопом −7% (не дольше 4 ч). Ловит разгоны, начатые не в Корее (VANA 30.11).
#   Страницы (?t=STATS_TOKEN): /krlag — всё (JSON), /krlag/brief — коротко. XKL_ON=0 — выкл.
import os, time, json, threading, logging, collections
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xkrlag v1.4 · 04.12"
IGN = env("XKL_IGN", "1") == "1"                      # (v1.2) «зажигание» на самом Gate
IGN_UP = float(env("XKL_IGN_UP", "0.08")); IGN_K = float(env("XKL_IGN_K", "20"))
IGN_TP = float(env("XKL_IGN_TP", "0.20")); IGN_SL = float(env("XKL_IGN_SL", "0.07"))
ON = env("XKL_ON", "1") == "1"
TG = env("XKL_TG", "1") == "1"
EVERY = max(30.0, float(env("XKL_EVERY_S", "60")))
WIN = float(env("XKL_WIN_M", "15")) * 60
UP = float(env("XKL_UP", "0.08"))
MINV = float(env("XKL_MINV", "300000"))
LAG = float(env("XKL_LAG", "0.04"))
TAKER = 0.00075
MARKS = [5, 15, 30, 60, 180, 240]
FLAG = env("XKL_FLAG", "0") == "1"                    # (04.12) выкл.: все метки вживую в минусе за час (−0,7…−2,3%)
GRID_TP = [0.05, 0.08, 0.10, 0.15, 0.20, 0.30]; GRID_SL = [0.05, 0.07, 0.10]   # (04.12) какой уровень цена достигла первой                    # (v1.1) бумажный лонг по меткам Upbit/Bithumb («скачки цены», «наплыв депозитов» и др.)
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xkrlag")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
BUF = collections.defaultdict(collections.deque)     # (биржа, монета) → (t, цена KRW, оборот 24ч KRW)
GB = collections.defaultdict(collections.deque)      # монета → (t, цена Gate)
GP = collections.defaultdict(collections.deque)      # (04.12) монета → (t, цена, оборот 24ч) раз в 5 мин, 2,5 ч — для «предпампа»
PRE = env("XKL_PRE", "0") == "1"                     # (04.12) выкл.: вне выборки (18.11–04.12) фильтр «OI ≥+10% и толпа в шорте» дал −1,49% на 28 сигналах
PRE_TP = float(env("XKL_PRE_TP", "0.08")); PRE_SL = float(env("XKL_PRE_SL", "0.07"))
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
    return {x["contract"][:-5]: (float(x["last"]), float(x.get("volume_24h_quote") or 0), float(x.get("high_24h") or 0)) for x in d
            if x["contract"].endswith("_USDT") and float(x.get("last") or 0) > 0}

def back(buf, t):
    """значение буфера ближе всего к моменту t (не позже)"""
    v = None
    for x in buf:
        if x[0] <= t: v = x
        else: break
    return v

def kr_book(src, coin):
    """(v1.1) перекос стакана в Корее: доля заявок на покупку в первых уровнях (0,5 — поровну, > 0,6 — покупатели давят)."""
    try:
        if src == "upbit":
            d = S.get("https://api.upbit.com/v1/orderbook", params={"markets": f"KRW-{coin}"}, timeout=10).json()[0]
            u = d.get("orderbook_units") or []
            b = sum(float(x["bid_size"]) * float(x["bid_price"]) for x in u[:10]); a = sum(float(x["ask_size"]) * float(x["ask_price"]) for x in u[:10])
        else:
            d = S.get(f"https://api.bithumb.com/public/orderbook/{coin}_KRW", params={"count": 10}, timeout=10).json()["data"]
            b = sum(float(x["quantity"]) * float(x["price"]) for x in d["bids"][:10]); a = sum(float(x["quantity"]) * float(x["price"]) for x in d["asks"][:10])
        return round(b / (a + b), 3) if a + b > 0 else None
    except Exception:
        return None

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
    for c, (p, v, h24) in gt.items():
        b = GB[c]; b.append((now, p, v, L.setdefault("hi", {}).get(c, h24)))
        L["hi"][c] = h24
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
        if a[1] <= 0 or p1 <= 0: continue
        up = p1 / a[1] - 1
        if up < UP: continue
        turn = max(0.0, v1 - a[2]) / usdt
        if turn < MINV: continue
        g0 = back(GB[c], now - WIN)
        if not g0 or g0[1] <= 0: continue
        gup = gt[c][0] / g0[1] - 1
        if up - gup < LAG: continue
        try:
            bid, ask = book(c)
        except Exception:
            continue
        L["cool"][c] = int(now); L["n_sig"] += 1
        prem = (p1 / usdt) / gt[c][0] - 1
        ob = kr_book(src, c)
        o = {"kind": "разгон", "ob": ob, "coin": c, "src": src, "t": int(now), "kr_up": round(up * 100, 1), "g_up": round(gup * 100, 1), "lag": round((up - gup) * 100, 1),
             "turn": round(turn), "prem": round(prem * 100, 1), "px": ask, "spr": (ask - bid) / ask, "m": {}, "hi": ask, "lo": ask}
        L["open"].append(o)
        if TG:
            mm.tg(f"🧪⚡ РАЗГОН-КОРЕЯ · бумага: {c} {('Upbit' if src == 'upbit' else 'Bithumb')} {o['kr_up']:+.1f}% за {WIN / 60:.0f} мин "
                  f"(оборот ${turn / 1e3:,.0f} тыс.), Gate {o['g_up']:+.1f}% — отстаёт на {o['lag']} п.п., премия Кореи {o['prem']:+.1f}%"
                  + (f", стакан: покупки {ob * 100:.0f}%" if ob is not None else "") + ". "
                  f"Бумажный лонг Gate по {ask:g}. Шорт-памп xupbit сработает позже, по закрытому часу.")
    if FLAG:
        flags(now, gt)
    if IGN:
        ignite(now, gt)
    if PRE:
        try: prepump(now, gt)
        except Exception: log.exception("xkrlag prepump")
    keep = []
    for o in L["open"]:
        px = gt.get(o["coin"], (None,))[0]
        if px and o.get("tp") and "итог" not in o:            # (v1.2) тейк/стоп для зажигания и предпампа
            tpp, slp = o.get("tpp", IGN_TP), o.get("slp", IGN_SL)
            if px >= o["tp"]: o["итог"] = round(tpp - 2 * TAKER - o["spr"] / 2, 4)
            elif px <= o["sl"]: o["итог"] = round(-slp - 2 * TAKER - o["spr"] / 2 - 0.002, 4)
            elif now - o["t"] >= 4 * 3600: o["итог"] = round(px * (1 - o["spr"] / 2) / o["px"] - 1 - 2 * TAKER, 4)
        if px:
            o["hi"] = max(o["hi"], px); o["lo"] = min(o["lo"], px)
            fh = o.setdefault("first", {})               # (04.12) первое касание уровней тейка/стопа — для выбора оптимального тейка
            for tp in GRID_TP:
                if f"t{tp}" not in fh and px >= o["px"] * (1 + tp): fh[f"t{tp}"] = int(now)
            for sl in GRID_SL:
                if f"s{sl}" not in fh and px <= o["px"] * (1 - sl): fh[f"s{sl}"] = int(now)
            for mk in MARKS:
                if str(mk) not in o["m"] and now - o["t"] >= mk * 60:
                    o["m"][str(mk)] = round(px * (1 - o["spr"] / 2) / o["px"] - 1 - 2 * TAKER, 4)
        if len(o["m"]) < len(MARKS) and now - o["t"] < 4 * 3600:
            keep.append(o); continue
        o["max_%"] = round((o["hi"] / o["px"] - 1) * 100, 1); o["min_%"] = round((o["lo"] / o["px"] - 1) * 100, 1)
        L["done"] = (L["done"] + [o])[-500:]
        if TG and o.get("kind") == "зажигание Gate":
            mm.tg(f"🧪🚀 ЗАЖИГАНИЕ-GATE · итог {o['coin']}: {o.get('итог', 0) * 100:+.1f}% (тейк/стоп/4 ч), максимум {o['max_%']:+.1f}%, минимум {o['min_%']:+.1f}%")
        if TG and o.get("kind") == "предпамп":
            mm.tg(f"🧪🔮 ПРЕДПАМП · итог {o['coin']}: {o.get('итог', 0) * 100:+.1f}% (тейк/стоп/4 ч), максимум {o['max_%']:+.1f}%, минимум {o['min_%']:+.1f}%")
        if TG and o.get("kind", "разгон") == "разгон":
            mm.tg(f"🧪⚡ РАЗГОН-КОРЕЯ · итог {o['coin']}: через 15 мин {o['m'].get('15', 0) * 100:+.1f}%, 60 мин {o['m'].get('60', 0) * 100:+.1f}%, "
                  f"3 ч {o['m'].get('180', 0) * 100:+.1f}% (максимум {o['max_%']:+.1f}%, минимум {o['min_%']:+.1f}%)")
    L["open"] = keep
    if len(L["known"]) > 4000:
        L["known"] = dict(list(L["known"].items())[-3000:])

def flags(now, gt):
    """(v1.1) Новая метка корейской биржи (из модуля xupbit) → бумажный лонг на Gate: проверяем, что метка ставится в начале движения."""
    import sys
    xu = sys.modules.get("xupbit")
    if xu is None: return
    seen = L.setdefault("flag_seen", [])
    for e in list((getattr(xu, "L", {}) or {}).get("fev", []))[-60:]:
        key = f"{e.get('src')}:{e.get('coin')}:{e.get('flag')}:{e.get('t')}"
        if key in seen or now - (e.get("t") or 0) > 600: continue
        seen.append(key)
        c = e.get("coin")
        if c not in gt or gt[c][1] < 1e6: continue
        try:
            bid, ask = book(c)
        except Exception:
            continue
        L["open"].append({"kind": f"метка: {e.get('flag')}", "coin": c, "src": e.get("src"), "t": int(now), "kr_up": 0, "g_up": 0, "lag": 0,
                          "turn": 0, "prem": 0, "ob": kr_book(e.get("src"), c), "px": ask, "spr": (ask - bid) / ask, "m": {}, "hi": ask, "lo": ask})
    L["flag_seen"] = seen[-500:]

def ignite(now, gt):
    """(v1.2) Зажигание на Gate: за 5 мин ≥ +8%, оборот за 5 мин ≥ ×20 к обычным 5 мин, цена выше суточного максимума до рывка.
    На истории (994 перпа Gate, 34 дня, 63 сигнала): лонг со следующей свечи, тейк +20% / стоп −7% / 4 ч — +1,6% на сделку,
    обе половины периода +1,6%; в 34% случаев цена прибавляла ещё ≥ +20%. Не доказано — поэтому бумага."""
    for c, (p, v, h24) in gt.items():
        if v < 1e6 or now - L["cool"].get("ign:" + c, 0) < 6 * 3600: continue
        a = back(GB[c], now - 300)
        if not a or now - a[0] < 240 or a[1] <= 0: continue
        up = p / a[1] - 1
        if up < IGN_UP: continue
        turn5 = v - a[2]
        if turn5 < IGN_K * (a[2] / 288): continue
        if a[3] and p <= a[3]: continue                       # не выше суточного максимума, бывшего до рывка
        try:
            bid, ask = book(c)
        except Exception:
            continue
        L["cool"]["ign:" + c] = int(now)
        L["open"].append({"kind": "зажигание Gate", "coin": c, "src": "gate", "t": int(now), "kr_up": round(up * 100, 1), "g_up": round(up * 100, 1),
                          "lag": 0, "turn": round(turn5), "prem": 0, "ob": None, "px": ask, "spr": (ask - bid) / ask, "m": {}, "hi": ask, "lo": ask,
                          "tp": ask * (1 + IGN_TP), "sl": ask * (1 - IGN_SL)})
        if TG:
            mm.tg(f"🧪🚀 ЗАЖИГАНИЕ-GATE · бумага: {c} {up * 100:+.1f}% за 5 мин, оборот ${turn5 / 1e3:,.0f} тыс. (×{turn5 / max(1, a[2] / 288):.0f} к обычному), "
                  f"выше суточного максимума. Бумажный лонг по {ask:g}, тейк {ask * (1 + IGN_TP):g} (+{IGN_TP * 100:g}%), стоп {ask * (1 - IGN_SL):g} (−{IGN_SL * 100:g}%), не дольше 4 ч.")

def prepump(now, gt):
    """(04.12) ПРЕДПАМП (гипотеза, бумага). На истории Gate (994 перпа, 19.10–22.11): цена +5…9% за 2 ч, оборот за 30 мин ≥ ×5
    к обычному, +10% ещё не было → в 29% случаев дальше +10% к базе; с фильтром «открытый интерес за 2 ч ≥ +10% и большинство
    счетов в шорте (lsr_account ≤ 0,8)» — 49% (55 сигналов, тейк 8% / стоп 7%: +0,56% на сделку, ДИ ниже нуля). Только бумага."""
    if now - L.get("gp_t", 0) >= 300:
        L["gp_t"] = int(now)
        for c, (p, v, h24) in gt.items():
            b = GP[c]; b.append((now, p, v))
            while b and now - b[0][0] > 9000: b.popleft()
    else:
        return
    for c, (p, v, h24) in gt.items():
        if v < 2e5 or now - L["cool"].get("pre:" + c, 0) < 6 * 3600: continue
        a, b = back(GP[c], now - 7200), back(GP[c], now - 1800)
        if not a or not b or now - a[0] < 6900 or a[1] <= 0: continue
        up = p / a[1] - 1
        if not (0.05 <= up <= 0.09): continue
        if max(x[1] for x in GP[c] if x[0] >= a[0]) >= a[1] * 1.10: continue
        turn = v - b[2]
        if turn < 5 * v / 48: continue
        r = S.get("https://api.gateio.ws/api/v4/futures/usdt/contract_stats",
                  params={"contract": f"{c}_USDT", "interval": "5m", "from": int(now - 9000), "limit": 40}, timeout=15).json()
        if not isinstance(r, list) or len(r) < 20: continue
        s0 = min(r, key=lambda x: abs(x["time"] - (now - 7200))); s1 = r[-1]
        oi = s1["open_interest_usd"] / s0["open_interest_usd"] - 1 if s0.get("open_interest_usd") else 0
        L["cool"]["pre:" + c] = int(now)
        if oi < 0.10 or s1["lsr_account"] > 0.8: continue
        bid, ask = book(c)
        L["open"].append({"kind": "предпамп", "coin": c, "src": "gate", "t": int(now), "kr_up": round(up * 100, 1), "g_up": round(up * 100, 1),
                          "lag": 0, "turn": round(turn), "prem": 0, "ob": None, "px": ask, "spr": (ask - bid) / ask, "m": {}, "hi": ask, "lo": ask,
                          "tp": ask * (1 + PRE_TP), "sl": ask * (1 - PRE_SL), "tpp": PRE_TP, "slp": PRE_SL,
                          "oi": round(oi * 100, 1), "lsr_acc": round(s1["lsr_account"], 2)})
        if TG:
            mm.tg(f"🧪🔮 ПРЕДПАМП · бумага: {c} {up * 100:+.1f}% за 2 ч, оборот за 30 мин ×{turn / max(1, v / 48):.0f}, открытый интерес "
                  f"{oi * 100:+.0f}%, счетов в лонге/шорте {s1['lsr_account']:.2f} (толпа в шорте). Бумажный лонг по {ask:g}, "
                  f"тейк +{PRE_TP * 100:g}%, стоп −{PRE_SL * 100:g}%, не дольше 4 ч.")

def grid(kind):
    """(04.12) Что дала бы каждая пара тейк/стоп (не дольше 4 ч) по реальным сигналам этого вида."""
    d = [o for o in (L.get("done") or []) if o.get("kind", "разгон") == kind and "first" in o and "240" in o["m"]]
    out = []
    for tp in GRID_TP:
        for sl in GRID_SL:
            rs = []
            for o in d:
                a, b = o["first"].get(f"t{tp}"), o["first"].get(f"s{sl}")
                if a and (not b or a < b): r = tp - 2 * TAKER - o["spr"] / 2
                elif b: r = -sl - 2 * TAKER - o["spr"] / 2 - 0.002
                else: r = o["m"]["240"]
                rs.append(r)
            if rs:
                out.append({"тейк_%": tp * 100, "стоп_%": sl * 100, "n": len(rs), "ср_%": round(sum(rs) / len(rs) * 100, 2),
                            "тейк_сработал_%": round(sum(1 for o in d if o["first"].get(f"t{tp}") and (not o["first"].get(f"s{sl}") or o["first"][f"t{tp}"] < o["first"][f"s{sl}"])) / len(d) * 100)})
    return sorted(out, key=lambda x: -x["ср_%"])

def stats():
    d = L.get("done") or []
    out = {}
    for kind in sorted({o.get("kind", "разгон") for o in d}):
        for mk in MARKS:
            v = [o["m"][str(mk)] for o in d if str(mk) in o["m"] and o.get("kind", "разгон") == kind]
            if v:
                out[f"{kind} · {mk} мин"] = {"n": len(v), "ср_%": round(sum(v) / len(v) * 100, 2), "в_плюсе_%": round(sum(x > 0 for x in v) / len(v) * 100)}
    v = [o["итог"] for o in d if o.get("kind") == "предпамп" and "итог" in o]
    if v:
        out[f"предпамп · тейк +{PRE_TP * 100:g}% / стоп −{PRE_SL * 100:g}%"] = {"n": len(v), "ср_%": round(sum(v) / len(v) * 100, 2), "в_плюсе_%": round(sum(x > 0 for x in v) / len(v) * 100)}
    v = [o["итог"] for o in d if o.get("kind") == "зажигание Gate" and "итог" in o]
    if v:
        out["зажигание Gate · тейк +20% / стоп −7%"] = {"n": len(v), "ср_%": round(sum(v) / len(v) * 100, 2), "в_плюсе_%": round(sum(x > 0 for x in v) / len(v) * 100)}
    # перекос стакана в момент сигнала: покупатели давят (> 60%) или нет
    for lab, f in (("стакан: покупки > 60%", lambda o: (o.get("ob") or 0) > 0.6), ("стакан: покупки ≤ 60%", lambda o: o.get("ob") is not None and o["ob"] <= 0.6)):
        v = [o["m"]["60"] for o in d if "60" in o["m"] and o.get("kind", "разгон") == "разгон" and f(o)]
        if v:
            out[f"разгон · {lab} · 60 мин"] = {"n": len(v), "ср_%": round(sum(v) / len(v) * 100, 2), "в_плюсе_%": round(sum(x > 0 for x in v) / len(v) * 100)}
    return out

def brief():
    t = (f"{VERSION}. Слежу за Кореей раз в {EVERY:.0f} с: {len(BUF)} монет. Сигнал: Корея ≥ +{UP * 100:g}% за {WIN / 60:.0f} мин, "
         f"оборот ≥ ${MINV / 1e3:.0f} тыс., Gate отстал ≥ {LAG * 100:g} п.п. Сигналов: {L.get('n_sig', 0)}, открыто {len(L.get('open', []))}, "
         f"закрыто {len(L.get('done', []))}.")
    for kind in ("разгон", "зажигание Gate", "предпамп"):
        g = grid(kind)
        if g:
            b = g[0]
            t += (f"\nЛучший тейк/стоп «{kind}» по реальным сделкам ({b['n']} сд.): тейк +{b['тейк_%']:g}% / стоп −{b['стоп_%']:g}% → "
                  f"{b['ср_%']:+.2f}% на сделку, тейк срабатывал в {b['тейк_сработал_%']}%")
    for k, v in stats().items():
        t += f"\nЛонг Gate — {k}: {v['n']} сд., в среднем {v['ср_%']:+.2f}%, в плюсе {v['в_плюсе_%']}%"
    for o in (L.get("open") or [])[-5:]:
        t += f"\nОткрыт {o['coin']} [{o.get('kind', 'разгон')}] с {lt(o['t'])}: рост {o['kr_up']:+}%, вход {o['px']:g}"
    for o in (L.get("done") or [])[-5:]:
        t += f"\n{lt(o['t'])} {o['coin']} [{o.get('kind', 'разгон')}]: → 15 мин {o['m'].get('15', 0) * 100:+.1f}%, 60 мин {o['m'].get('60', 0) * 100:+.1f}%, макс {o.get('max_%')}%" + (f", итог {o['итог'] * 100:+.1f}%" if "итог" in o else "")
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
        return jsonify({"версия": VERSION, "итог": stats(), "тейк_стоп_разгон": grid("разгон"), "тейк_стоп_зажигание": grid("зажигание Gate"), "тейк_стоп_предпамп": grid("предпамп"), "открыто": L.get("open"), "закрыто": (L.get("done") or [])[-100:]})

@mm.app.route("/krlag/brief")
def krlag_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else "ещё загружается"
    if request.args.get("tg") == "1": mm.tg(txt)
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
