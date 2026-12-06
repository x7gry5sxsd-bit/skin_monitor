# xtrend.py — 📈 ЛОНГ-ТРЕНД (07.12). ТОЛЬКО БУМАГА И АЛЕРТ, ничего не торгует.
#   Правило (зафиксировано 07.12 до расчёта): BTC, ETH, SOL, XRP, DOGE, BNB, ADA, LINK — дневные свечи перпа Gate.
#   Лонг, если закрытие дня > средней за 50 дней и доходность за 30 дней > 0; выход, когда условие пропало.
#   Проверка на истории (фьючерсы Binance 01.2020–11.2026, комиссия+проскальзывание 0,1% за сторону, фактический фандинг):
#   портфель ×37,9 против ×20,5 «просто держать»; просадка −45% против −78%; Шарп 1,34 против 0,95; половины ×15,0 / ×2,5;
#   631 вход. В бычьи годы отстаёт от «держать», выигрывает за счёт обвалов (2022: ×0,69 против ×0,33; посл. 12 мес ×0,91 против ×0,53).
#   Оговорки: монеты выбраны по сегодняшней ликвидности (у победителей SOL/DOGE это завышает итог; BTC: ×9,7 против ×3,7).
#   Бумага: XTR_USD на монету (по умолчанию $25), вход/выход по цене Gate в момент расчёта (00:05 UTC), комиссия 0,1% за сторону,
#   фандинг — фактические расчёты Gate за время позиции. Страницы (?t=STATS_TOKEN): /trend, /trend/brief. XTR_ON=0 — выкл.
import os, time, json, threading, logging
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xtrend v1 · 07.12"
ON = env("XTR_ON", "1") == "1"
TG = env("XTR_TG", "1") == "1"
COINS = [c.strip() for c in env("XTR_COINS", "BTC,ETH,SOL,XRP,DOGE,BNB,ADA,LINK").split(",") if c.strip()]
SMA = int(env("XTR_SMA", "50")); MOM = int(env("XTR_MOM", "30")); USD = float(env("XTR_USD", "25")); FEE = 0.001
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xtrend")
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'trend_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("pos", {}), ("done", []), ("state", {}), ("day", "")):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        L["done"] = L["done"][-500:]
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('trend_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))

def daily(c):
    """Закрытые дневные свечи: [(t, close)], без текущего дня."""
    d = requests.get(f"{GATE}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1d", "limit": 140}, timeout=20).json()
    today = int(time.time()) // 86400 * 86400
    return [(int(x["t"]), float(x["c"])) for x in d if int(x["t"]) < today]

def last_px(c):
    return float(requests.get(f"{GATE}/tickers", params={"contract": f"{c}_USDT"}, timeout=10).json()[0]["last"])

def funding(c, t0, t1):
    d = requests.get(f"{GATE}/funding_rate", params={"contract": f"{c}_USDT", "limit": 1000}, timeout=20).json()
    return sum(float(x["r"]) for x in d if t0 < int(x["t"]) <= t1)

def want(cl):
    if len(cl) < max(SMA, MOM) + 1: return None
    x = [v for _, v in cl]
    sma = sum(x[-SMA:]) / SMA
    return x[-1] > sma and x[-1] / x[-1 - MOM] - 1 > 0, x[-1], sma, x[-1] / x[-1 - MOM] - 1

def step():
    now = time.time(); msgs = []
    for c in COINS:
        try:
            w = want(daily(c))
            if w is None: continue
            on, close, sma, mom = w
            L["state"][c] = {"выше_средней": close > sma, "доходность_30д_%": round(mom * 100, 1), "close": close, "sma": round(sma, 6)}
            p = L["pos"].get(c)
            if on and not p:
                px = last_px(c)
                L["pos"][c] = {"t": now, "px": px}
                msgs.append(f"вход {c} {px:g}")
            elif p and not on:
                px = last_px(c)
                fr = funding(c, p["t"], now)
                r = px / p["px"] - 1 - 2 * FEE - fr
                L["done"].append({"coin": c, "t": p["t"], "px": p["px"], "t_exit": now, "exit": px, "fund_%": round(fr * 100, 3),
                                  "r_%": round(r * 100, 2), "pnl_$": round(r * USD, 2), "дней": round((now - p["t"]) / 86400, 1)})
                del L["pos"][c]
                msgs.append(f"выход {c} {px:g}: {r * 100:+.1f}% (${r * USD:+.2f})")
        except Exception as e:
            L["err"] = f"{c}: {str(e)[:100]}"
    L["day"] = time.strftime("%Y-%m-%d", time.gmtime(now)); L["t_run"] = now
    save()
    if msgs and TG:
        mm.tg("📈 ЛОНГ-ТРЕНД · бумага (${:g} на монету): ".format(USD) + "; ".join(msgs) + ". Ничего не торгует.")

def loop():
    time.sleep(90)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xtrend load"); time.sleep(60)
    while True:
        try:
            g = time.gmtime()
            if L.get("day") != time.strftime("%Y-%m-%d", g) and (g.tm_hour > 0 or g.tm_min >= 5):
                with LOCK:
                    step()
        except Exception:
            log.exception("xtrend step")
        time.sleep(300)

def summary():
    D = L.get("done") or []
    open_ = {}
    for c, p in (L.get("pos") or {}).items():
        try:
            st = L["state"].get(c, {}); px = st.get("close") or p["px"]
            open_[c] = {"вход": lt(p["t"]), "цена_входа": p["px"], "к_закрытию_дня_%": round((px / p["px"] - 1) * 100, 2)}
        except Exception:
            pass
    return {"сделок": len(D), "итог_$": round(sum(x["pnl_$"] for x in D), 2),
            "в_плюсе": sum(x["pnl_$"] > 0 for x in D), "открыто": open_}

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/trend")
def trend_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "правило": {"SMA": SMA, "доходность_дней": MOM, "монеты": COINS, "$_на_монету": USD},
                        "итог": summary(), "условие_сейчас": L.get("state"), "сделки": (L.get("done") or [])[-100:],
                        "последний_расчёт": lt(L["t_run"]) if L.get("t_run") else None, "ошибка": L.get("err")})

@mm.app.route("/trend/brief")
def trend_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        s = summary()
    t = f"📈 ЛОНГ-ТРЕНД · бумага: сделок {s['сделок']}, итог ${s['итог_$']:+.2f}, открыто: {', '.join(s['открыто']) or 'нет'}"
    return t, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
