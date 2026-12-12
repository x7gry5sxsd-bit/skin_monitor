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

VERSION = "xpm5 v1.2 · 29.11"
# v1.2 (29.11): найдено правило расчёта. На 864 рынках BTC итог совпадает в 98,7% с «60-с TWAP в конце окна ≥ 60-с TWAP в начале»
#   (средняя за всё окно — лишь 82,8%). Модель переписана под это: старт = средняя цены за 60 с ДО окна, итог = средняя за последние
#   60 с окна. На истории новая модель точнее рынка на всех отрезках окна (Brier: середина 0,150 против 0,159; последняя минута 0,030
#   против 0,047). Прибыль на истории завышена сдвигом данных — живая бумага покажет реальную.
ON = env("XP5_ON", "0") == "1"
EVERY = max(2.0, float(env("XP5_EVERY_S", "3")))
MARG = float(env("XP5_MARG", "0.05"))
USD = float(env("XP5_USD", "10"))
FEE_RATE = 0.05
BASIS = float(env("XP5_BASIS", "0.0001"))           # доля цены: расхождение Gate и Chainlink (у BTC ≈ $15) — добавляю к неопределённости
# (v1.1) все монеты и окна, где у Polymarket есть такие рынки: монета:минуты
ASSETS = [(a.split(":")[0], int(a.split(":")[1])) for a in env("XP5_ASSETS", "btc:5,eth:5,sol:5,xrp:5,doge:5,btc:15,eth:15").split(",") if ":" in a]
log = logging.getLogger("xpm5")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {}; RT = {"px": {}, "win": {}, "seen": {}}
LOCK = threading.RLock()

def say(t): mm.tg("🧪₿5м Polymarket [бумага]: " + t)
def Phi(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def lt(t): return time.strftime("%d.%m %H:%M", time.gmtime(t + 3600))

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

def prices():
    want = {a.upper() + "_USDT" for a, _ in ASSETS}
    return {x["currency_pair"].split("_")[0].lower(): float(x["last"]) for x in
            S.get("https://api.gateio.ws/api/v4/spot/tickers", timeout=10).json() if x["currency_pair"] in want}

def p0_candle(a, ts):
    try:
        r = S.get("https://api.gateio.ws/api/v4/spot/candlesticks", params={"currency_pair": a.upper() + "_USDT", "interval": "10s", "from": ts, "to": ts + 10}, timeout=10).json()
        return float(r[0][5]) if r else None             # open свечи, начавшейся в момент старта окна
    except Exception:
        return None

def window(a, mins, ts):
    e = S.get("https://gamma-api.polymarket.com/events", params={"slug": f"{a}-updown-{mins}m-{ts}"}, timeout=15).json()
    if not e or not e[0].get("markets"): return None
    m = e[0]["markets"][0]; tok = json.loads(m.get("clobTokenIds") or "[]")
    return {"ts": ts, "id": str(m.get("id")), "up": tok[0], "down": tok[1]} if len(tok) == 2 else None

def best_ask(tok):
    b = S.get("https://clob.polymarket.com/book", params={"token_id": tok}, timeout=10).json()
    a = sorted(((float(x["price"]), float(x["size"])) for x in b.get("asks", [])))
    bd = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids", [])), reverse=True)
    return (a[0] if a else (None, 0)), (bd[0][0] if bd else None)

def step(now):
    px = prices()
    for a, p in px.items():
        RT["px"][a] = [x for x in RT["px"].get(a, []) if now - x[0] < 1900] + [(now, p)]
    for a, mins in ASSETS:
        if a in px:
            try:
                one(a, mins, px[a], now)
            except Exception:
                log.exception("xpm5 %s %s", a, mins)

def avg(hist, t0, t1):
    v = [x[1] for x in hist if t0 <= x[0] < t1]
    return sum(v) / len(v) if v else None

def one(a, mins, p, now):
    W = mins * 60; key = f"{a}{mins}"; ts = int(now // W * W); tau = now - ts; hist = RT["px"][a]
    w = RT["win"].get(key)
    if not w or w["ts"] != ts:
        w = window(a, mins, ts)
        if not w: return
        n_pre = sum(1 for x in hist if ts - 60 <= x[0] < ts)
        w["p0"] = avg(hist, ts - 60, ts) if n_pre >= 60 / EVERY * 0.7 else None   # (v1.2) старт = средняя за 60 с до окна
        RT["win"][key] = w
    lo, hi = (15, W - 4)
    if w.get("p0") is None or not (lo <= tau <= hi) or len(hist) < 200: return
    r = [y[1] - x[1] for x, y in zip(hist, hist[1:]) if 0 < y[0] - x[0] < 2 * EVERY]
    if len(r) < 100: return
    sig = st.pstdev(r) / math.sqrt(EVERY)                   # $ за секунду
    T1 = W - 60                                             # с этого момента копится итоговая средняя
    if tau < T1:
        mu = p; sd = sig * math.sqrt((T1 - tau) + 60 / 3)
    else:
        k = tau - T1; A = avg(hist, ts + T1, now + 0.01) or p; Ln = W - tau
        mu = (k * A + Ln * p) / 60; sd = (Ln / 60) * sig * math.sqrt(max(Ln, 1) / 3)
    sd = math.hypot(sd, BASIS * p)
    pm = min(0.995, max(0.005, Phi((mu - w["p0"]) / sd)))
    (au, su), bu = best_ask(w["up"]); (ad, sd_), bdn = best_ask(w["down"])
    if au and bu and not w.get("cal_done") and tau > W / 2:
        L["cal"] = (L["cal"] + [{"id": w["id"], "ts": ts, "end": ts + W, "a": key, "pm": round(pm, 4), "mid": round((au + bu) / 2, 4)}])[-5000:]
        w["cal_done"] = 1
    if w.get("traded"): return
    for side, pr, ask, size in (("Up", pm, au, su), ("Down", 1 - pm, ad, sd_)):
        if not ask or not 0.05 < ask < 0.95: continue
        fee = FEE_RATE * ask * (1 - ask)
        if pr - ask - fee >= MARG and size * ask >= USD:
            L["open"].append({"id": w["id"], "ts": ts, "end": ts + W, "a": key, "side": side, "ask": ask, "fee": round(fee, 5), "pm": round(pr, 4),
                              "tau": round(tau), "t": int(now), "px": p, "p0": round(w["p0"], 6), "v": 2})
            w["traded"] = 1
            break

def settle(now):
    keep = []
    for o in L["open"]:
        if now < o.get("end", o["ts"] + 300) + 60: keep.append(o); continue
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
    n = 0
    for c in L["cal"]:
        if n >= 8: break                                   # не больше 8 запросов итогов за проход
        if "win" in c or now < c.get("end", c["ts"] + 300) + 60: continue
        m = S.get("https://gamma-api.polymarket.com/markets", params={"id": c["id"], "closed": "true"}, timeout=15).json()
        op = json.loads(m[0].get("outcomePrices") or "[]") if m else []
        if len(op) == 2 and sorted(op) == ["0", "1"]: c["win"] = op[0] == "1"
        n += 1

def stats():
    d = L.get("done", []); c = [x for x in L.get("cal", []) if "win" in x]
    out = {"сделок": len(d), "открыто": len(L.get("open", []))}
    by = {}
    for x in d:
        v = by.setdefault(x.get("a", "btc5"), []); v.append(x["ret"])
    out["по_рынкам"] = {k: {"сделок": len(v), "на_$1_%": round(st.mean(v) * 100, 1)} for k, v in sorted(by.items())}
    d2 = [x for x in d if x.get("v") == 2]
    if d2:
        late = [x["ret"] for x in d2 if x["tau"] >= (x["end"] - x["ts"]) - 60]; early = [x["ret"] for x in d2 if x["tau"] < (x["end"] - x["ts"]) - 60]
        out["модель_v2"] = {"сделок": len(d2), "на_$1_%": round(st.mean(x["ret"] for x in d2) * 100, 2),
                            "последняя_минута": [len(late), round(st.mean(late) * 100, 1) if late else None],
                            "раньше": [len(early), round(st.mean(early) * 100, 1) if early else None]}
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
    if s.get("модель_v2"):
        v = s["модель_v2"]; t += (f"\nМодель v2 (правило 60-с TWAP): {v['сделок']} сд., {v['на_$1_%']:+.2f}% на $1; последняя минута {v['последняя_минута'][0]} сд. "
                                  f"{v['последняя_минута'][1]}%, раньше {v['раньше'][0]} сд. {v['раньше'][1]}%")
    if s.get("по_рынкам"):
        t += "\nПо рынкам: " + ", ".join(f"{k} {v['сделок']} сд. {v['на_$1_%']:+.1f}%" for k, v in s["по_рынкам"].items())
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
                if k % 6 == 0: settle(t0); save()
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
    with LOCK: txt = brief() if L.get("loaded") else ("ещё загружается" if ON else "выключен (XP5_ON=0)")
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
