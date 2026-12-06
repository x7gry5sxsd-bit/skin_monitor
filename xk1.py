# xk1.py — K1 «ПЕРВЫЕ МИНУТЫ КОРЕИ» (06.12). ТОЛЬКО БУМАГА И АЛЕРТ, ничего не торгует.
#   Гипотеза: корейский памп начинается на Upbit/Bithumb, а перп Gate догоняет минутами (BSV 06.12: Gate +3% за первую
#   минуту, +8% за 6 мин, +15% за 2 ч). Если поймать старт за 1–3 мин, пока Gate ещё не ушёл, лонг на 30–60 мин в плюсе.
#   Чем отличается от xkrlag: xkrlag опрашивает раз в 60 с и ждёт +8% за 15 мин — к сигналу Gate уже +3…+9%. K1 слушает
#   сделки по WebSocket и срабатывает на +3% за 1–3 мин, пока Gate прибавил меньше 2%.
#   ПРАВИЛО (зафиксировано 06.12 до данных): Upbit или Bithumb, рынок KRW, монета торгуется в Корее ≥ 24 ч и есть перп Gate;
#   цена за 1, 2 или 3 мин выросла ≥ +3% от минимума окна; оборот окна ≥ ×10 обычного (оборот за 24 ч / 1440 × минут окна)
#   и ≥ XK1_MINKRW; Gate от начала движения (минута минимума в Корее) вырос < +2%. Бумажный лонг Gate по ask в момент
#   сигнала, выход через 30 и через 60 мин, стоп −3% (по минимумам минутных свечей Gate), издержки 0,25% за круг.
#   По монете — не чаще раза в 6 ч. Вывод — только при ≥ 30 случаях.
#   ИСТОРИЯ (06.12, то же правило, Upbit 1 мин 06.11–06.12, 243 монеты): 802 сигнала, у 338 Gate уже ушёл ≥2%; 404 сделки —
#   60 мин −0,57% (медиана −0,75%, в плюсе 34%, p 0,001), 30 мин −0,58%; случайный вход той же монеты в те же сутки −0,43%.
#   ❌ на истории. Сбор оставлен по решению пользователя: меряем реальные задержки WebSocket и две фазы пампа.
#   Задержки: старт в Корее (минимум окна) → сделка, на которой выполнилось условие → получили мы → цена Gate.
#   Две фазы одного пампа: если по монете потом пришёл сигнал корейского шорта xupbit (до 8 ч после K1), в запись идёт
#   его вход и итог — видно, как складываются лонг первых минут и шорт по закрытию часа.
#   Источник: WebSocket Upbit (и Bithumb, если доступен); не подключился — опрос REST раз в XK1_POLL_S (10 с).
#   Страницы (?t=STATS_TOKEN): /k1 — JSON, /k1/brief — коротко. XK1_ON=0 — выключить, XK1_TG=0 — без алертов.
import os, time, calendar, json, uuid, threading, logging, collections, statistics
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xk1 v1 · 06.12"
ON = env("XK1_ON", "1") == "1"
TG = env("XK1_TG", "1") == "1"
UP = float(env("XK1_UP", "0.03")); K = float(env("XK1_K", "10")); GLAG = float(env("XK1_GLAG", "0.02"))
SL = float(env("XK1_SL", "0.03")); COST = float(env("XK1_COST", "0.0025"))
MINKRW = float(env("XK1_MINKRW", "30000000"))        # ≥ ₩30 млн (~$20 тыс.) за окно
COOL = float(env("XK1_COOL_H", "6")) * 3600
POLL = float(env("XK1_POLL_S", "10"))
WS_ON = env("XK1_WS", "1") == "1"
TG_MAX = int(env("XK1_TG_MAX", "10"))               # на истории ~13 сигналов в сутки — больше 10 алертов не шлю
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xk1")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
L = {}
LOCK = threading.RLock()
TR = collections.defaultdict(collections.deque)      # (биржа, монета) → (t_мс, цена, оборот KRW) за последние 4 мин
BASE = {}                                            # (биржа, монета) → оборот за 24 ч, KRW
SEEN = {}                                            # (биржа, монета) → когда впервые увидели рынок
GC = {"t": 0, "s": set(), "warm": 0}                            # перпы Gate
CHK = {}                                             # (биржа, монета) → когда последний раз проверяли условие
ST = {"upbit": "нет", "bithumb": "нет", "msgs": 0, "lat": collections.deque(maxlen=500)}

def lt(t, f="%d.%m %H:%M:%S"):
    return time.strftime(f, time.gmtime(t + 3600))

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'k1_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("open", []), ("done", []), ("skip", []), ("cool", {}), ("sent", {}), ("start", int(time.time()))):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        L["done"] = L["done"][-500:]; L["skip"] = L["skip"][-300:]
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('k1_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))

# ---------- справочники: обычный оборот, новые рынки, перпы Gate ----------
def refresh():
    now = time.time()
    try:
        for x in S.get("https://api.upbit.com/v1/ticker/all", params={"quote_currencies": "KRW"}, timeout=15).json():
            k = ("upbit", x["market"][4:]); BASE[k] = float(x["acc_trade_price_24h"]); SEEN.setdefault(k, now if GC["warm"] else 0)
    except Exception as e:
        L["err_upbit"] = str(e)[:100]
    try:
        d = S.get("https://api.bithumb.com/public/ticker/ALL_KRW", timeout=15).json()["data"]
        for c, x in d.items():
            if c == "date" or not isinstance(x, dict): continue
            k = ("bithumb", c); BASE[k] = float(x["acc_trade_value_24H"]); SEEN.setdefault(k, now if GC["warm"] else 0)
    except Exception as e:
        L["err_bithumb"] = str(e)[:100]
    GC["warm"] = 1 if BASE else 0
    if now - GC["t"] > 1800:
        try:
            GC["s"] = {x["name"][:-5] for x in S.get(f"{GATE}/contracts", timeout=30).json()
                       if x["name"].endswith("_USDT") and not x.get("in_delisting")}
            GC["t"] = now
        except Exception as e:
            L["err_gate"] = str(e)[:100]

def ref_loop():
    while True:
        try: refresh()
        except Exception: log.exception("xk1 refresh")
        time.sleep(600)

# ---------- поток сделок ----------
def on_trade(src, coin, t_ms, px, krw, recv):
    k = (src, coin)
    q = TR[k]; q.append((t_ms, px, krw))
    while q and t_ms - q[0][0] > 240000: q.popleft()
    ST["msgs"] += 1
    if ST["msgs"] % 50 == 0: ST["lat"].append(recv * 1000 - t_ms)
    if recv - CHK.get(k, 0) < 2: return               # проверяю условие не чаще раза в 2 с на монету
    CHK[k] = recv
    check(src, coin, q, t_ms, recv)

def check(src, coin, q, t_ms, recv):
    if coin not in GC["s"] or not L.get("loaded"): return
    base = BASE.get((src, coin))
    if not base: return
    seen = SEEN.get((src, coin), 0)
    if seen and recv - seen < 86400: return            # новый рынок — это листинг (xupbit), не K1
    if recv - L["cool"].get(coin, 0) < COOL: return
    last = q[-1][1]
    for w in (60, 120, 180):
        win = [x for x in q if t_ms - x[0] <= w * 1000]
        if len(win) < 3: continue
        lo = min(win, key=lambda x: x[1])
        rise = last / lo[1] - 1 if lo[1] > 0 else 0
        turn = sum(x[2] for x in win)
        need = max(K * base / 1440 * w / 60, MINKRW)
        if rise >= UP and turn >= need and lo[0] < t_ms:
            L["cool"][coin] = recv
            threading.Thread(target=signal, args=(src, coin, w, rise, turn, turn / (base / 1440 * w / 60), lo[0], t_ms, recv),
                             daemon=True).start()
            return

def gate_now(coin):
    d = S.get(f"{GATE}/tickers", params={"contract": f"{coin}_USDT"}, timeout=10).json()[0]
    return float(d["last"]), float(d.get("lowest_ask") or d["last"]), float(d.get("volume_24h_quote") or 0)

def gate_1m(coin, t0, t1):
    d = S.get(f"{GATE}/candlesticks", params={"contract": f"{coin}_USDT", "interval": "1m", "from": int(t0), "to": int(t1)},
              timeout=15).json()
    return [(int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in d]

def signal(src, coin, w, rise, turn, mult, t_start_ms, t_trig_ms, recv):
    try:
        last, ask, gv = gate_now(coin)
        t_gate = time.time()
        c = gate_1m(coin, t_start_ms / 1000 - 120, t_gate)
        m0 = int(t_start_ms / 1000) // 60 * 60
        g0 = next((x[1] for x in c if x[0] == m0), None) or next((x[1] for x in c if x[0] <= m0), None) or (c[0][1] if c else last)
        g_up = last / g0 - 1
        o = {"coin": coin, "src": src, "w_s": w, "kr_up": round(rise * 100, 2), "mult": round(mult, 1), "turn_krw": round(turn),
             "g0": g0, "g_last": last, "px": ask, "g_up": round(g_up * 100, 2), "gvol24": round(gv),
             "t_start": t_start_ms / 1000, "t_trig": t_trig_ms / 1000, "t": recv,
             "lat": {"старт→условие_с": round((t_trig_ms - t_start_ms) / 1000, 1), "биржа→мы_с": round(recv - t_trig_ms / 1000, 2),
                     "мы→цена_Gate_с": round(t_gate - recv, 2), "старт→цена_Gate_с": round(t_gate - t_start_ms / 1000, 1)}}
        with LOCK:
            if g_up >= GLAG:
                o["why"] = f"Gate уже {g_up * 100:+.1f}% от старта"
                L["skip"].append(o); save(); return
            L["open"].append(o); save()
        if TG and sent_ok():
            mm.tg(f"🧪⏱ K1 · бумага: {coin} {'Upbit' if src == 'upbit' else 'Bithumb'} {rise * 100:+.1f}% за {w // 60} мин, "
                  f"оборот ×{mult:.0f}; Gate от старта {g_up * 100:+.1f}% → бумажный лонг {ask:g}, выход 30/60 мин, стоп −{SL * 100:g}%.\n"
                  f"Задержка: старт→условие {o['lat']['старт→условие_с']:.0f} с, биржа→мы {o['lat']['биржа→мы_с']:.1f} с, "
                  f"мы→цена Gate {o['lat']['мы→цена_Gate_с']:.1f} с. Ничего не торгует.")
    except Exception as e:
        L["err_sig"] = f"{coin}: {str(e)[:100]}"

def sent_ok():
    d = lt(time.time(), "%Y-%m-%d")
    s = L["sent"]
    if s.get("d") != d: s["d"], s["n"] = d, 0
    if s["n"] >= TG_MAX: return False
    s["n"] += 1
    return True

# ---------- итог сделки: 30 и 60 мин, стоп −3% ----------
def outcome(o, c, hold):
    e = o["px"]; t_end = o["t"] + hold * 60
    for x in c:
        if x[0] + 60 <= o["t"]: continue
        if x[0] >= t_end: break
        if x[3] <= e * (1 - SL): return -SL - COST, "стоп"
    ex = next((x[1] for x in c if x[0] >= t_end), c[-1][4] if c else e)
    return ex / e - 1 - COST, "время"

def pump_phase(o):
    """(фаза 2) сигнал корейского шорта xupbit по той же монете в течение 8 ч после K1."""
    U = getattr(__import__("sys").modules.get("xupbit"), "L", None) or {}
    for s in (U.get("pump_sig") or []):
        if s.get("coin") == o["coin"] and o["t"] - 3600 <= s.get("t", 0) <= o["t"] + 8 * 3600:
            return {"t": s.get("t"), "вход": s.get("enter_at"), "px": s.get("px"), "state": str(s.get("state"))[:40], "r": s.get("r")}
    return None

def resolve_loop():
    while True:
        time.sleep(60)
        try:
            now = time.time()
            for o in list(L.get("open") or []):
                if now - o["t"] < 62 * 60: continue
                c = gate_1m(o["coin"], o["t"] - 60, o["t"] + 62 * 60)
                if not c: continue
                r30, h30 = outcome(o, c, 30); r60, h60 = outcome(o, c, 60)
                hi = max(x[2] for x in c if x[0] >= o["t"] - 59); lo = min(x[3] for x in c if x[0] >= o["t"] - 59)
                o.update(r30=round(r30, 4), r60=round(r60, 4), how30=h30, how60=h60,
                         max_pct=round((hi / o["px"] - 1) * 100, 2), min_pct=round((lo / o["px"] - 1) * 100, 2))
                with LOCK:
                    L["open"].remove(o); L["done"].append(o); save()
                if TG and env("XK1_TG_RES", "0") == "1" and sent_ok():   # итоги — на /k1, в Telegram только по флагу
                    mm.tg(f"🧪⏱ K1 · итог {o['coin']}: 30 мин {r30 * 100:+.1f}% ({h30}), 60 мин {r60 * 100:+.1f}% ({h60}), "
                          f"максимум {o['max_pct']:+.1f}%, минимум {o['min_pct']:+.1f}% (издержки 0,25% учтены). Бумага.")
            for o in (L.get("done") or [])[-60:]:      # вторая фаза — позже (сигнал шорта приходит по закрытию часа)
                if "pump" not in o or (o["pump"] is None and now - o["t"] < 9 * 3600):
                    o["pump"] = pump_phase(o)
        except Exception:
            log.exception("xk1 resolve")

# ---------- WebSocket / опрос ----------
def ws_upbit_like(src, url):
    import websocket
    codes = [f"KRW-{c}" for (s, c) in list(BASE) if s == src]
    ws = websocket.create_connection(url, timeout=30)
    ws.send(json.dumps([{"ticket": str(uuid.uuid4())}, {"type": "trade", "codes": codes, "isOnlyRealtime": True},
                        {"format": "SIMPLE"}]))
    ST[src] = f"WebSocket ({len(codes)} рынков)"
    t_ref = time.time()
    while True:
        m = ws.recv()
        recv = time.time()
        if not m: continue
        x = json.loads(m)
        if x.get("ty") != "trade": continue
        px, v = float(x["tp"]), float(x["tv"])
        on_trade(src, x["cd"][4:], int(x["ttms"]), px, px * v, recv)
        if recv - t_ref > 3600: return                 # раз в час переподключаюсь — подхватить новые рынки

def ws_bithumb_old():
    import websocket
    syms = [f"{c}_KRW" for (s, c) in list(BASE) if s == "bithumb"]
    ws = websocket.create_connection("wss://pubwss.bithumb.com/pub/ws", timeout=30)
    ws.send(json.dumps({"type": "transaction", "symbols": syms}))
    ST["bithumb"] = f"WebSocket старый ({len(syms)} рынков)"
    t_ref = time.time()
    while True:
        m = ws.recv(); recv = time.time()
        x = json.loads(m) if m else {}
        for d in ((x.get("content") or {}).get("list") or []):
            try:
                tm = calendar.timegm(time.strptime(d["contDtm"][:19], "%Y-%m-%d %H:%M:%S")) - 9 * 3600
                on_trade("bithumb", d["symbol"][:-4], int(tm * 1000), float(d["contPrice"]), float(d["contAmt"]), recv)
            except Exception:
                pass
        if recv - t_ref > 3600: return

def poll(src):
    """Запасной путь: снимок цен раз в POLL с; «оборот» — прирост суточного оборота между снимками."""
    prev = {}
    ST[src] = f"опрос раз в {POLL:g} с"
    for _ in range(int(3600 / POLL)):
        recv = time.time()
        try:
            if src == "upbit":
                snap = {x["market"][4:]: (float(x["trade_price"]), float(x["acc_trade_price_24h"])) for x in
                        S.get("https://api.upbit.com/v1/ticker/all", params={"quote_currencies": "KRW"}, timeout=10).json()}
            else:
                d = S.get("https://api.bithumb.com/public/ticker/ALL_KRW", timeout=10).json()["data"]
                snap = {c: (float(x["closing_price"]), float(x["acc_trade_value_24H"])) for c, x in d.items() if isinstance(x, dict)}
            for c, (p, a) in snap.items():
                if c in prev:
                    on_trade(src, c, int(recv * 1000), p, max(0.0, a - prev[c][1]), recv)
            prev = snap
        except Exception as e:
            L[f"err_{src}"] = str(e)[:100]
        time.sleep(POLL)

def feed(src):
    time.sleep(30)
    while not BASE:
        time.sleep(10)
    fails = 0
    while True:
        try:
            if WS_ON and fails < 3:
                if src == "upbit":
                    ws_upbit_like("upbit", "wss://api.upbit.com/websocket/v1")
                else:
                    try:
                        ws_upbit_like("bithumb", "wss://ws-api.bithumb.com/websocket/v1")
                    except Exception:
                        ws_bithumb_old()
                fails = 0
            else:
                poll(src); fails = 0                       # час опроса — и снова пробую WebSocket
        except Exception as e:
            fails += 1
            L[f"err_ws_{src}"] = str(e)[:100]; ST[src] = f"переподключаюсь ({fails})"
            time.sleep(5 * fails)

def loop():
    time.sleep(60)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xk1 load"); time.sleep(60)
    refresh()
    for src in ("upbit", "bithumb"):
        threading.Thread(target=feed, args=(src,), daemon=True).start()
    threading.Thread(target=ref_loop, daemon=True).start()
    threading.Thread(target=resolve_loop, daemon=True).start()
    while True:
        time.sleep(300)
        with LOCK:
            save()

# ---------- страницы ----------
def stats():
    D = [o for o in L.get("done") or [] if "r60" in o]
    out = {"случаев": len(D), "до_вывода_нужно": max(0, 30 - len(D))}
    for h in (30, 60):
        r = [o[f"r{h}"] for o in D]
        if r:
            k = len(r) // 2
            out[f"{h} мин"] = {"ср_%": round(statistics.mean(r) * 100, 2), "медиана_%": round(statistics.median(r) * 100, 2),
                               "в_плюсе_%": round(sum(x > 0 for x in r) / len(r) * 100), "стопов": sum(o[f"how{h}"] == "стоп" for o in D),
                               "половины_%": [round(statistics.mean(r[:k]) * 100, 2) if k else None, round(statistics.mean(r[k:]) * 100, 2)]}
    lat = [o["lat"] for o in D + (L.get("open") or []) + (L.get("skip") or [])]
    if lat:
        out["задержки_медиана_с"] = {k: round(statistics.median(x[k] for x in lat), 2) for k in lat[0]}
    if ST["lat"]:
        out["поток_биржа→мы_медиана_мс"] = round(statistics.median(ST["lat"]))
    both = [o for o in D if o.get("pump")]
    if both:
        out["две_фазы"] = [{"монета": o["coin"], "K1_лонг_60_%": round(o["r60"] * 100, 2), "шорт": o["pump"]} for o in both[-30:]]
    out["пропуски_Gate_уже_ушёл"] = len(L.get("skip") or [])
    return out

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/k1")
def k1_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "источники": {"upbit": ST["upbit"], "bithumb": ST["bithumb"], "сделок_получено": ST["msgs"]},
                        "правило": {"рост_%": UP * 100, "оборот_×": K, "Gate_меньше_%": GLAG * 100, "стоп_%": SL * 100,
                                    "издержки_%": COST * 100, "выход_мин": [30, 60], "мин_оборот_KRW": MINKRW},
                        "итог": stats(), "открыто": L.get("open"), "закрыто": (L.get("done") or [])[-100:],
                        "пропуски": (L.get("skip") or [])[-50:],
                        "ошибки": {k: v for k, v in L.items() if k.startswith("err")}})

@mm.app.route("/k1/brief")
def k1_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        s = stats()
    t = f"K1 · бумага: случаев {s['случаев']} (вывод при 30), источники: Upbit — {ST['upbit']}, Bithumb — {ST['bithumb']}"
    for h in (30, 60):
        if f"{h} мин" in s:
            v = s[f"{h} мин"]; t += f"\n{h} мин: в среднем {v['ср_%']:+.2f}%, медиана {v['медиана_%']:+.2f}%, в плюсе {v['в_плюсе_%']}%, стопов {v['стопов']}"
    if "задержки_медиана_с" in s: t += f"\nЗадержки (медиана, с): {s['задержки_медиана_с']}"
    return t, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
