# xpm5.py — БУМАГА Polymarket «Bitcoin Up or Down — 5 минут». НИЧЕГО НЕ ТОРГУЕТ.
#   Рынок: «Up» выигрывает, если средняя цена BTC (Chainlink TWAP) за 5 минут ≥ цены на старте окна. К середине окна часть
#   средней уже известна → вероятность можно считать. На истории (864 рынка) рынок точнее простой модели, а кажущаяся прибыль —
#   сдвиг во времени в данных. Честная проверка — только вживую: реальная цена покупки в стакане против цены BTC в ту же секунду.
#   Раз в XP5_EVERY_S (5 с): цена BTC (Gate спот), средняя с начала окна, σ за 30 мин → P(Up). Стакан CLOB обеих сторон.
#   Если модель выше лучшей цены продажи + комиссия рынка (0,05·p·(1−p)) на ≥ XP5_MARG (0,05) — бумажная покупка $XP5_USD (10)
#   по этой цене (одна сделка на окно). Итог — по результату рынка (Gamma). Заодно меряю точность модели и рынка (Brier).
#   Страницы (?t=STATS_TOKEN): /pm5 — всё (JSON), /pm5/brief — коротко. XP5_ON=0 — выкл.
import os, time, json, math, threading, logging, statistics as st
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xpm5 v1 · 29.11"
ON = env("XP5_ON", "1") == "1"
EVERY = max(2.0, float(env("XP5_EVERY_S", "5")))
MARG = float(env("XP5_MARG", "0.05"))
USD = float(env("XP5_USD", "10"))
FEE_RATE = 0.05
BASIS_SD = float(env("XP5_BASIS_SD", "15"))           # $: расхождение цены Gate и Chainlink — добавляю к неопределённости
log = logging.getLogger("xpm5")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {}; RT = {"px": [], "win": None}
LOCK = threading.RLock()

def say(t): mm.tg("🧪₿5м Polymarket [бумага]: " + t)
def Phi(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def lt(t): return time.strftime("%d.%m %H:%M", time.gmtime(t + 8 * 3600))

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'pm5_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("open", []), ("done", []), ("cal", []), ("start", int(time.time()))): L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('pm5_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))
        except Exception:
            log.exception("xpm5 save")

def btc():
    r = S.get("https://api.gateio.ws/api/v4/spot/tickers", params={"currency_pair": "BTC_USDT"}, timeout=10).json()
    return float(r[0]["last"])

def p0_candle(ts):
    try:
        r = S.get("https://api.gateio.ws/api/v4/spot/candlesticks", params={"currency_pair": "BTC_USDT", "interval": "10s", "from": ts, "to": ts + 10}, timeout=10).json()
        return float(r[0][5]) if r else None             # open свечи, начавшейся в момент старта окна
    except Exception:
        return None

def window(ts):
    e = S.get("https://gamma-api.polymarket.com/events", params={"slug": f"btc-updown-5m-{ts}"}, timeout=15).json()
    if not e or not e[0].get("markets"): return None
    m = e[0]["markets"][0]; tok = json.loads(m.get("clobTokenIds") or "[]")
    return {"ts": ts, "id": str(m.get("id")), "up": tok[0], "down": tok[1]} if len(tok) == 2 else None

def best_ask(tok):
    b = S.get("https://clob.polymarket.com/book", params={"token_id": tok}, timeout=10).json()
    a = sorted(((float(x["price"]), float(x["size"])) for x in b.get("asks", [])))
    bd = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids", [])), reverse=True)
    return (a[0] if a else (None, 0)), (bd[0][0] if bd else None)

def step(now):
    p = btc(); RT["px"] = [x for x in RT["px"] if now - x[0] < 1900] + [(now, p)]
    ts = int(now // 300 * 300); tau = now - ts
    if not RT["win"] or RT["win"]["ts"] != ts:
        w = window(ts)
        if not w: return
        w["p0"] = p if tau < 8 else p0_candle(ts)          # цена на старте окна; если окно поймано не с начала — по 10-с свече Gate
        RT["win"] = w
        RT["seen"] = [x[1] for x in RT["px"] if x[0] >= ts]   # средняя с начала окна (что уже набрано)
    w = RT["win"]; RT["seen"].append(p)
    if w.get("p0") is None or not (20 <= tau <= 280) or len(RT["px"]) < 200: return
    r = [b[1] - a[1] for a, b in zip(RT["px"], RT["px"][1:]) if 0 < b[0] - a[0] < 2 * EVERY]
    if len(r) < 100: return
    sig = st.pstdev(r) / math.sqrt(EVERY)                 # $ за секунду
    A = sum(RT["seen"]) / len(RT["seen"]); Ln = 300 - tau
    mu = (tau * A + Ln * p) / 300; sd = math.hypot((Ln / 300) * sig * math.sqrt(max(Ln, 1) / 3), BASIS_SD)
    pm = min(0.98, max(0.02, Phi((mu - w["p0"]) / sd)))
    (au, su), bu = best_ask(w["up"]); (ad, sd_), bdn = best_ask(w["down"])
    if au and ad and bu:
        mid = (au + bu) / 2
        if not w.get("cal_done") and tau > 150:          # одна точка калибровки на окно (середина)
            L["cal"] = (L["cal"] + [{"id": w["id"], "ts": ts, "pm": round(pm, 4), "mid": round(mid, 4)}])[-3000:]; w["cal_done"] = 1
    if w.get("traded"): return
    for side, pr, ask, size in (("Up", pm, au, su), ("Down", 1 - pm, ad, sd_)):
        if not ask or not 0.05 < ask < 0.95: continue
        fee = FEE_RATE * ask * (1 - ask)
        if pr - ask - fee >= MARG and size * ask >= USD:
            L["open"].append({"id": w["id"], "ts": ts, "side": side, "ask": ask, "fee": round(fee, 5), "pm": round(pr, 4), "tau": round(tau),
                              "t": int(now), "btc": p, "p0": w["p0"]})
            w["traded"] = 1
            break

def settle(now):
    keep = []
    for o in L["open"]:
        if now < o["ts"] + 360: keep.append(o); continue
        m = S.get("https://gamma-api.polymarket.com/markets", params={"id": o["id"], "closed": "true"}, timeout=15).json()
        if not m:
            if now > o["ts"] + 86400: continue
            keep.append(o); continue
        op = json.loads(m[0].get("outcomePrices") or "[]")
        if len(op) != 2 or sorted(op) != ["0", "1"]: keep.append(o); continue
        win = (op[0] == "1") == (o["side"] == "Up")
        r = (1 if win else 0) / (o["ask"] + o["fee"]) - 1
        L["done"] = (L["done"] + [dict(o, win=win, ret=round(r, 4))])[-5000:]
    L["open"] = keep
    for c in L["cal"]:
        if "win" in c or now < c["ts"] + 360: continue
        m = S.get("https://gamma-api.polymarket.com/markets", params={"id": c["id"], "closed": "true"}, timeout=15).json()
        op = json.loads(m[0].get("outcomePrices") or "[]") if m else []
        if len(op) == 2 and sorted(op) == ["0", "1"]: c["win"] = op[0] == "1"
        break                                             # по одному за проход — не грузить API

def stats():
    d = L.get("done", []); c = [x for x in L.get("cal", []) if "win" in x]
    out = {"сделок": len(d), "открыто": len(L.get("open", []))}
    if d:
        rs = [x["ret"] for x in d]
        out.update({"на_$1_%": round(st.mean(rs) * 100, 2), "выигрышей_%": round(sum(x["win"] for x in d) / len(d) * 100, 1),
                    "итог_$": round(sum(rs) * USD, 2)})
        if len(rs) > 30:
            se = st.pstdev(rs) / math.sqrt(len(rs)); out["ДИ95_%"] = [round((st.mean(rs) - 1.96 * se) * 100, 1), round((st.mean(rs) + 1.96 * se) * 100, 1)]
    if c:
        out["Brier_модель"] = round(st.mean((x["pm"] - x["win"]) ** 2 for x in c), 4)
        out["Brier_рынок"] = round(st.mean((x["mid"] - x["win"]) ** 2 for x in c), 4)
        out["окон_для_точности"] = len(c)
    return out

def brief():
    s = stats()
    t = f"{VERSION}. С {lt(L.get('start', time.time()))}: бумажных сделок {s['сделок']}, открыто {s['открыто']}."
    if s.get("на_$1_%") is not None:
        t += f"\nИтог {s['итог_$']:+.2f}$ (по ${USD:g}), {s['на_$1_%']:+.2f}% на $1" + (f" (95% ДИ {s['ДИ95_%'][0]:+.1f}…{s['ДИ95_%'][1]:+.1f}%)" if s.get("ДИ95_%") else "") + f", выигрышей {s['выигрышей_%']}%."
    if s.get("Brier_модель") is not None:
        t += f"\nТочность в середине окна (меньше — лучше): модель {s['Brier_модель']}, рынок {s['Brier_рынок']} ({s['окон_для_точности']} окон)."
    return t

def loop():
    time.sleep(60)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xpm5 load"); time.sleep(60)
    k = 0
    while True:
        t0 = time.time()
        try:
            with LOCK:
                step(t0)
                k += 1
                if k % 12 == 0: settle(t0); save()
        except Exception:
            log.exception("xpm5")
        time.sleep(max(0.5, EVERY - (time.time() - t0)))

def ok(): return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/pm5")
def pm5_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "итог": stats(), "настройки": {"запас": MARG, "ставка_$": USD, "опрос_с": EVERY},
                        "открыто": L.get("open", [])[-20:], "последние": L.get("done", [])[-30:]})

@mm.app.route("/pm5/brief")
def pm5_brief():
    if not ok(): return "forbidden", 403
    with LOCK: txt = brief() if L.get("loaded") else "ещё загружается"
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
