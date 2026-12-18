# xfwd.py — СБОР ВПЕРЁД для карты поиска (17.12, решение владельца «сбор вперёд — тем же деплоем»). НИЧЕГО НЕ ТОРГУЕТ.
#   Где истории нет, копим её сами, раз в час, в таблицу fwd_snap (t, kind, js):
#     opt_BTC / opt_ETH (№12, №7, №15) — опционы Deribit: гамма дилеров по страйкам (наивная: коллы +, путы −) на текущей цене,
#        уровень нулевой гаммы, «стены» коллов и путов, точка макс. боли ближайшей экспирации, улыбка 30 дн (RR25, BF25, ATM),
#        базис срочных фьючерсов (годовых), поток опционов за час (чистая дельта тейкеров в $, покупки/продажи коллов и путов).
#     hl (№10) — Hyperliquid: позиции 150 лучших и 50 худших кошельков (список выбирается раз в сутки на GitHub — research/job_hl.py,
#        таблица лидеров слишком велика для сервера): по монетам чистая позиция $, число лонгов/шортов, объём ликвидаций в ±5% и ±10%.
#     ethq (№16) — очередь входа/выхода валидаторов ETH (beaconcha.in), раз в сутки.
#   Проверка — когда накопится (≥ 8 недель): тем же протоколом журнала (70/30, поправка на все проверки).
#   Страницы (?t=STATS_TOKEN или READ_TOKEN): /fwd — состояние (JSON), /fwd/export?kind=opt_BTC&since=<unix>&limit=500 — строки.
#   v1.1 (18.12): очередь ETH — если beaconcha.in не отдаёт (теперь просит ключ), публичный узел publicnode: считаю выходящих
#   валидаторов и ждущие депозиты потоком (без разбора всего ответа — память сервера). Ошибки — по видам в L["errs"],
#   в L["err"] — только непустые (сводка больше не считает модуль сломанным из-за пустого словаря).
#   XFW_ON=0 — выключить.
import os, sys, time, json, math, threading, logging, statistics, re, datetime as dt
import requests
from flask import request, jsonify
import mm_scanner as mm
import xpaper

VERSION = "xfwd v1.1 · 18.12"
ON = os.environ.get("XFW_ON", "1") == "1"
HL_URL = os.environ.get("XFW_HL_URL", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/hl/hl_top.json")
DRB = "https://www.deribit.com/api/v2/public"
HL = "https://api.hyperliquid.xyz/info"
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
log = logging.getLogger("xfwd")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (skin_monitor fwd)"})
L = {"ok": {}, "errs": {}, "err": None, "last": {}, "n": {}, "first": {}}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))

# ───────────── формулы ─────────────
def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def npdf(x): return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)

def expiry(name):
    m = re.match(r"[A-Z]+-(\d{1,2})([A-Z]{3})(\d{2})", name or "")
    if not m: return None
    return int(dt.datetime(2000 + int(m.group(3)), MON[m.group(2)], int(m.group(1)), 8, tzinfo=dt.timezone.utc).timestamp())

def parse_opt(x, now):
    """Строка сводки Deribit → (страйк, колл?, срок лет, IV, ОИ) или None."""
    n = x.get("instrument_name") or ""; p = n.split("-")
    if len(p) != 4: return None
    E = expiry(n)
    try: K = float(p[2]); iv = float(x.get("mark_iv") or 0) / 100; oi = float(x.get("open_interest") or 0)
    except (TypeError, ValueError): return None
    if not E or E - now < 3600 or iv <= 0 or K <= 0: return None
    return K, p[3] == "C", (E - now) / (365 * 86400), iv, oi, E

def bs_d1(S0, K, T, iv): return (math.log(S0 / K) + 0.5 * iv * iv * T) / (iv * math.sqrt(T))

def gamma_usd(S0, K, T, iv, oi):
    """Долларовая гамма позиции на 1% хода: γ·ОИ·S²·0,01."""
    g = npdf(bs_d1(S0, K, T, iv)) / (S0 * iv * math.sqrt(T))
    return g * oi * S0 * S0 * 0.01

def net_gex(opts, S0):
    return sum((1 if c else -1) * gamma_usd(S0, K, T, iv, oi) for K, c, T, iv, oi, E in opts if oi > 0)

def zero_gamma(opts, S0):
    """Ближайшая к цене точка (сетка ±25% шагом 1%), где наивная гамма дилеров меняет знак."""
    grid = [S0 * (1 + k / 100) for k in range(-25, 26)]
    vals = [net_gex(opts, s) for s in grid]
    best = None
    for i in range(len(grid) - 1):
        if vals[i] == 0 or vals[i] * vals[i + 1] < 0:
            x = grid[i] + (grid[i + 1] - grid[i]) * (abs(vals[i]) / (abs(vals[i]) + abs(vals[i + 1]) or 1))
            if best is None or abs(x - S0) < abs(best - S0): best = x
    return best

def walls(opts, S0):
    gc, gp = {}, {}
    for K, c, T, iv, oi, E in opts:
        d = gc if c else gp; d[K] = d.get(K, 0) + gamma_usd(S0, K, T, iv, oi)
    return (max(gc, key=gc.get) if gc else None), (max(gp, key=gp.get) if gp else None)

def max_pain(opts):
    """Точка макс. боли ближайшей экспирации, где ОИ ≥ 5% всего."""
    tot = sum(o[4] for o in opts) or 1
    by = {}
    for o in opts: by.setdefault(o[5], []).append(o)
    exps = sorted(E for E, xs in by.items() if sum(x[4] for x in xs) >= 0.05 * tot)
    if not exps: return None, None
    xs = by[exps[0]]; ks = sorted({x[0] for x in xs})
    pay = {X: sum(oi * (max(0, X - K) if c else max(0, K - X)) for K, c, T, iv, oi, E in xs) for X in ks}
    return min(pay, key=pay.get), exps[0]

def smile(opts, S0):
    c25, p25, atm = [], [], []
    for K, c, T, iv, oi, E in opts:
        if not (20 / 365 <= T <= 45 / 365): continue
        dl = ncdf(bs_d1(S0, K, T, iv)) - (0 if c else 1)
        if c and 0.18 <= dl <= 0.32: c25.append(iv)
        if not c and -0.32 <= dl <= -0.18: p25.append(iv)
        if 0.4 <= abs(dl) <= 0.6: atm.append(iv)
    if min(len(c25), len(p25), len(atm)) < 2: return None
    c, p, a = statistics.median(c25), statistics.median(p25), statistics.median(atm)
    return {"RR25": round(100 * (c - p), 2), "BF25": round(100 * ((c + p) / 2 - a), 2), "ATM": round(100 * a, 2)}

def flow(trades, now):
    """Поток опционов: чистая дельта тейкеров ($), объёмы коллов/путов по стороне тейкера."""
    nd = 0.0; v = {"call_buy": 0.0, "call_sell": 0.0, "put_buy": 0.0, "put_sell": 0.0}
    for x in trades:
        o = parse_opt({"instrument_name": x.get("instrument_name"), "mark_iv": x.get("iv"), "open_interest": 1}, x.get("timestamp", now * 1000) / 1000)
        S0 = x.get("index_price")
        if not o or not S0: continue
        K, c, T, iv, _, _ = o; sd = 1 if x.get("direction") == "buy" else -1; a = float(x.get("amount") or 0)
        dl = ncdf(bs_d1(S0, K, T, iv)) - (0 if c else 1)
        nd += sd * a * dl * S0
        v[("call_" if c else "put_") + ("buy" if sd > 0 else "sell")] += a
    return {"чистая_дельта_$": round(nd), **{k: round(x, 2) for k, x in v.items()}, "сделок": len(trades)}

def deribit_snap(cur, now):
    d = S.get(f"{DRB}/get_book_summary_by_currency", params={"currency": cur, "kind": "option"}, timeout=25).json().get("result") or []
    S0 = float(S.get(f"{DRB}/get_index_price", params={"index_name": f"{cur.lower()}_usd"}, timeout=15).json()["result"]["index_price"])
    opts = [o for o in (parse_opt(x, now) for x in d) if o]
    if len(opts) < 50: raise RuntimeError(f"мало опционов ({len(opts)})")
    g = net_gex(opts, S0); z = zero_gamma(opts, S0); cw, pw = walls(opts, S0); mp, mpE = max_pain(opts)
    fu = S.get(f"{DRB}/get_book_summary_by_currency", params={"currency": cur, "kind": "future"}, timeout=20).json().get("result") or []
    term = []
    for x in fu:
        E = expiry(x.get("instrument_name"))
        if not E or E - now < 3 * 86400 or not x.get("mark_price"): continue
        Td = (E - now) / 86400; term.append([round(Td), round(100 * (float(x["mark_price"]) / S0 - 1) * 365 / Td, 2)])
    term.sort(); q = [b for T, b in term if 30 <= T <= 120]
    tr = []; a = int((now - 3600) * 1000)
    for _ in range(5):
        r = S.get(f"{DRB}/get_last_trades_by_currency_and_time", timeout=20, params={
            "currency": cur, "kind": "option", "start_timestamp": a, "end_timestamp": int(now * 1000), "count": 1000, "sorting": "asc"}).json().get("result") or {}
        x = r.get("trades") or []; tr += x
        if len(x) < 1000 or not r.get("has_more"): break
        a = x[-1]["timestamp"] + 1
    return {"цена": round(S0, 2), "опционов": len(opts), "ОИ": round(sum(o[4] for o in opts), 1),
            "гамма_$_на_1%": round(g), "нулевая_гамма": round(z, 1) if z else None,
            "до_нулевой_%": round(100 * (z / S0 - 1), 2) if z else None, "стена_коллов": cw, "стена_путов": pw,
            "макс_боль": mp, "макс_боль_экспирация": time.strftime("%d.%m", time.gmtime(mpE)) if mpE else None,
            "улыбка_30д": smile(opts, S0), "базис_кварт_%год": q[0] if q else None, "срочная_структура": term[:8], "поток_час": flow(tr, now)}

# ───────────── Hyperliquid ─────────────
def hl_list(now):
    if now - L.get("hl_list_t", 0) < 6 * 3600 and L.get("hl_list"): return L["hl_list"]
    L["hl_list_t"] = int(now)
    r = S.get(HL_URL, timeout=30)
    if r.status_code != 200: raise RuntimeError("список кошельков Hyperliquid ещё не готов (research-results/hl/hl_top.json)")
    d = r.json(); L["hl_list"] = {"good": [x["a"] for x in d.get("лучшие") or []], "bad": [x["a"] for x in d.get("худшие") or []],
                                  "выбор": d.get("выбор")}
    return L["hl_list"]

def hl_agg(states):
    """states = [(группа, clearinghouseState)] → по группам и монетам: чистая позиция $, лонги/шорты, ликвидации у цены."""
    out = {}
    for grp, st in states:
        G = out.setdefault(grp, {"кошельков": 0, "с_позициями": 0, "монеты": {}}); G["кошельков"] += 1
        ps = [p.get("position") or {} for p in (st or {}).get("assetPositions") or []]
        if ps: G["с_позициями"] += 1
        for p in ps:
            try:
                szi = float(p.get("szi") or 0); val = abs(float(p.get("positionValue") or 0))
            except (TypeError, ValueError): continue
            if not szi or not val: continue
            c = p.get("coin"); mk = val / abs(szi); m = G["монеты"].setdefault(c, {"нетто_$": 0.0, "брутто_$": 0.0, "лонгов": 0, "шортов": 0,
                                                                                  "ликв5_лонг_$": 0.0, "ликв5_шорт_$": 0.0, "ликв10_$": 0.0})
            sd = 1 if szi > 0 else -1
            m["нетто_$"] += sd * val; m["брутто_$"] += val; m["лонгов" if sd > 0 else "шортов"] += 1
            try: lq = float(p.get("liquidationPx") or 0)
            except (TypeError, ValueError): lq = 0
            if lq > 0:
                dd = abs(lq / mk - 1)
                if dd <= 0.05: m["ликв5_лонг_$" if sd > 0 else "ликв5_шорт_$"] += val
                if dd <= 0.10: m["ликв10_$"] += val
    for grp, G in out.items():
        top = sorted(G["монеты"].items(), key=lambda kv: -kv[1]["брутто_$"])[:40 if grp == "good" else 20]
        G["монеты"] = {c: {k: (round(v) if isinstance(v, float) else v) for k, v in m.items()} for c, m in top}
    return out

def hl_snap(now):
    lst = hl_list(now); states = []
    for grp in ("good", "bad"):
        for a in lst.get(grp) or []:
            try:
                r = S.post(HL, json={"type": "clearinghouseState", "user": a}, timeout=15)
                if r.status_code == 429: time.sleep(5); continue
                states.append((grp, r.json()))
            except Exception:
                pass
            time.sleep(0.25)
    if not states: raise RuntimeError("Hyperliquid не ответил ни по одному кошельку")
    res = hl_agg(states); res["выбор_списка"] = lst.get("выбор")
    return res

def stream_count(url, pat, cap=300 * 2 ** 20):
    """Число вхождений pat в ответе — потоком, без разбора JSON целиком."""
    n, tail, got = 0, b"", 0
    with S.get(url, timeout=120, stream=True, headers={"Accept": "application/json"}) as r:
        if r.status_code != 200: raise RuntimeError(f"HTTP {r.status_code}")
        for ch in r.iter_content(65536):
            got += len(ch)
            if got > cap: raise RuntimeError("ответ слишком большой")
            buf = tail + ch; n += buf.count(pat); tail = buf[-(len(pat) - 1):]
    return n

def ethq_snap(now):
    try:
        d = S.get("https://beaconcha.in/api/v1/validators/queue", timeout=20).json().get("data") or {}
    except Exception:
        d = {}
    if d:
        return {"источник": "beaconcha.in", **{k: d.get(k) for k in ("beaconchain_entering", "beaconchain_exiting", "validatorscount",
                                                                     "beaconchain_entering_balance", "beaconchain_exiting_balance") if k in d}}
    base = "https://ethereum-beacon-api.publicnode.com/eth/v1/beacon/states/head"
    ex = stream_count(f"{base}/validators?status=active_exiting", b'"index"')
    try: dep = stream_count(f"{base}/pending_deposits", b'"pubkey"')
    except Exception: dep = None
    return {"источник": "publicnode", "выходят_валидаторов": ex, "ждут_депозитов": dep}

# ───────────── хранение ─────────────
def init_db():
    xpaper.q("CREATE TABLE IF NOT EXISTS fwd_snap(t BIGINT, kind TEXT, js TEXT, PRIMARY KEY(t, kind))")

def put(kind, t, data):
    xpaper.q("INSERT INTO fwd_snap(t, kind, js) VALUES (%s, %s, %s) ON CONFLICT (t, kind) DO NOTHING",
             (int(t), kind, json.dumps(data, ensure_ascii=False, separators=(",", ":"))))

def counts():
    rows = xpaper.q("SELECT kind, count(*), min(t), max(t) FROM fwd_snap GROUP BY kind", fetch=True) or []
    with LOCK:
        for k, n, a, b in rows: L["n"][k] = int(n); L["first"][k] = int(a)

JOBS = {"opt_BTC": (3600, lambda now: deribit_snap("BTC", now)), "opt_ETH": (3600, lambda now: deribit_snap("ETH", now)),
        "hl": (3600, hl_snap), "ethq": (86400, ethq_snap)}

def tick(now):
    for kind, (period, fn) in JOBS.items():
        slot = int(now // period) * period
        if L["ok"].get(kind, 0) >= slot or now - L.get("try", {}).get(kind, 0) < 600: continue
        L.setdefault("try", {})[kind] = int(now)
        try:
            data = fn(now); put(kind, slot, data)
            with LOCK:
                L["ok"][kind] = int(now); L["errs"][kind] = None; L["last"][kind] = data
        except Exception as e:
            with LOCK: L["errs"][kind] = str(e)[:150]
            log.warning("xfwd %s: %s", kind, e)
        L["err"] = "; ".join(f"{k}: {v}" for k, v in L["errs"].items() if v) or None
    if now - L.get("cnt_t", 0) >= 3600:
        L["cnt_t"] = int(now)
        try: counts()
        except Exception as e: L["errs"]["db"] = str(e)[:120]

def loop():
    time.sleep(240)
    try: init_db(); counts()
    except Exception as e: L["errs"]["db"] = str(e)[:120]; L["err"] = L["errs"]["db"]; log.exception("xfwd init")
    while True:
        try: tick(time.time())
        except Exception: log.exception("xfwd")
        time.sleep(60)

# ───────────── текст для /map и сводки ─────────────
NAMES = {"opt_BTC": "опционы BTC", "opt_ETH": "опционы ETH", "hl": "Hyperliquid", "ethq": "очередь ETH"}

def fwd_text(now=None):
    now = now or time.time(); out = []
    with LOCK:
        parts = []
        for k, nm in NAMES.items():
            n = L["n"].get(k, 0); a = L["first"].get(k)
            parts.append(f"{nm} — {n} снимков" + (f" с {lt(a, '%d.%m')}" if a else "") + (f" ⚠️ {L['errs'][k]}" if L["errs"].get(k) else ""))
        out.append("Сбор вперёд (№10, №12, №15, №16 карты): " + "; ".join(parts) + ". Проверка — когда накопится ≥ 8 недель.")
        o = L["last"].get("opt_BTC")
        if o:
            out.append(f"BTC сейчас: гамма дилеров {o['гамма_$_на_1%'] / 1e6:+.1f} млн $ на 1%"
                       + (f", нулевая гамма {o['нулевая_гамма']:.0f} ({o['до_нулевой_%']:+.1f}%)" if o.get("нулевая_гамма") else "")
                       + (f", макс. боль {o['макс_боль']:.0f} ({o['макс_боль_экспирация']})" if o.get("макс_боль") else "")
                       + (f", RR25 {o['улыбка_30д']['RR25']:+.1f}" if o.get("улыбка_30д") else "") + " — только наблюдение.")
        h = (L["last"].get("hl") or {}).get("good") or {}
        if h.get("монеты"):
            top = sorted(h["монеты"].items(), key=lambda kv: -abs(kv[1]["нетто_$"]))[:3]
            out.append("Лучшие кошельки Hyperliquid сильнее всего в: " + ", ".join(
                f"{c} {'лонг' if m['нетто_$'] > 0 else 'шорт'} {abs(m['нетто_$']) / 1e6:.1f} млн $" for c, m in top) + " — только наблюдение.")
    return out

# ───────────── страницы ─────────────
def ok(): return request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/fwd")
def fwd_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "вкл": ON, "снимков": L["n"], "первый": {k: lt(v) for k, v in L["first"].items()},
                        "последний_успех": {k: lt(v) for k, v in L["ok"].items()}, "ошибки": L["errs"], "последние": L["last"],
                        "текст": fwd_text()})

@mm.app.route("/fwd/export")
def fwd_export():
    if not ok(): return "forbidden", 403
    kind = request.args.get("kind", "opt_BTC"); since = int(request.args.get("since", "0") or 0)
    lim = max(1, min(2000, int(request.args.get("limit", "500") or 500)))
    rows = xpaper.q("SELECT t, js FROM fwd_snap WHERE kind = %s AND t >= %s ORDER BY t LIMIT %s", (kind, since, lim), fetch=True) or []
    return jsonify({"kind": kind, "rows": [{"t": int(t), "d": json.loads(js)} for t, js in rows]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xfwd").start()
