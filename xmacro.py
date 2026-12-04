# xmacro.py — БУМАГА «макроданные США» (бэктест 29.11, 2022–2026, издержки 0,15% на круг). НИЧЕГО НЕ ТОРГУЕТ.
#   Правило 1 «CPI-продолжение»: через XMC_ENT_M (5) мин после выхода инфляции США (8:30 Нью-Йорк) смотрю ход ETH и BTC
#     на перпе Gate от момента выхода. Ход ≥ XMC_THR (0,3%) → бумажная позиция в ту же сторону по лучшей цене стакана,
#     выход через XMC_HOLD_M (60) мин. История: ETH +0,71% в среднем, после издержек +0,56%, 67% в плюсе, t 3,3, плюс в каждом году;
#     BTC +0,48%, t 2,8.
#   Правило 2 «перед ФРС»: за XMC_PRE_M (55) мин до решения ФРС (14:00 NY) — бумажный лонг ETH и BTC, выход за 1 мин до решения.
#     История: ETH +0,42%, 77% в плюсе, t 3,5; BTC +0,27%, t 3,2; в обычные дни в тот же час роста нет. Перед CPI то же правило
#     пишется отдельной строкой (BTC +0,19%, 80% в плюсе — после издержек около нуля).
#   Вход и выход — по лучшей цене стакана Gate (спред учтён) + комиссия тейкера 0,075% с каждой стороны. Позиция $XMC_USD (300) ×3.
#   Пишу и спред ETH/BTC в первые 10 минут после выхода цифр — чтобы знать реальное проскальзывание.
#   Расписание: CPI — из FRED (ключ FRED_API_KEY), заседания ФРС — переменная XB_FOMC (через запятую, ГГГГ-ММ-ДД).
#   Страницы (?t=STATS_TOKEN): /macro — всё (JSON), /macro/brief — коротко (&tg=1 — в Telegram). XMC_ON=0 — выкл.
import os, time, json, threading, logging, datetime as dt
from zoneinfo import ZoneInfo
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xmacro v1 · 29.11"
ON = env("XMC_ON", "1") == "1"
USD = float(env("XMC_USD", "300")); LEV = 3
THR = float(env("XMC_THR", "0.003"))
ENT_M = float(env("XMC_ENT_M", "5")); HOLD_M = float(env("XMC_HOLD_M", "60")); PRE_M = float(env("XMC_PRE_M", "55"))
COINS = [c.strip() for c in env("XMC_COINS", "ETH,BTC").split(",") if c.strip()]
FOMC = [s.strip() for s in env("XB_FOMC", "2026-12-09").split(",") if s.strip()]
TAKER = 0.00075
LATE = 120                                             # действие опоздало больше чем на 2 мин — пропуск (сервер спал)
NY = ZoneInfo("America/New_York")
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xmacro")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def say(text):
    mm.tg("🧪🇺🇸 МАКРО-США · бумага: " + text)

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'macro_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("plan", []), ("ev", {}), ("open", []), ("done", []), ("net", {}), ("plan_t", 0), ("start", int(time.time()))):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('macro_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""",
                 (json.dumps(L),))

def ny_ts(day, hm):
    y, mo, d = map(int, day.split("-")); h, mi = map(int, hm.split(":"))
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=NY).timestamp())

def refresh_plan(now):
    plan = [{"kind": "FOMC", "t": ny_ts(d, "14:00")} for d in FOMC]
    k = env("FRED_API_KEY")
    err = None
    if k:
        try:
            a = time.strftime("%Y-%m-%d", time.gmtime(now - 86400)); b = time.strftime("%Y-%m-%d", time.gmtime(now + 45 * 86400))
            d = S.get("https://api.stlouisfed.org/fred/release/dates", timeout=20,
                      params={"release_id": 10, "api_key": k, "file_type": "json", "realtime_start": a, "realtime_end": b,
                              "include_release_dates_with_no_data": "true"}).json()
            plan += [{"kind": "CPI", "t": ny_ts(x["date"], "08:30")} for x in d.get("release_dates", [])]
        except Exception as e:
            err = str(e)[:100]
    else:
        err = "нет FRED_API_KEY — даты CPI неизвестны"
    L["plan"] = sorted([p for p in plan if p["t"] > now - 3 * 3600], key=lambda p: p["t"])
    L["plan_t"] = int(now); L["plan_err"] = err

def book(coin):
    d = S.get(f"{GATE}/order_book", params={"contract": f"{coin}_USDT", "limit": 1}, timeout=8).json()
    a, b = float(d["asks"][0]["p"]), float(d["bids"][0]["p"])
    return {"ask": a, "bid": b, "mid": (a + b) / 2, "spr_bp": round((a - b) / ((a + b) / 2) * 1e4, 2)}

def open_pos(rule, ev, coin, side, now, q, note=""):
    px = q["ask"] if side > 0 else q["bid"]
    p = {"rule": rule, "ev": ev, "coin": coin, "side": side, "t": int(now), "px": px, "spr_bp": q["spr_bp"], "note": note}
    L["open"].append(p)
    say(f"{rule} {ev}: {'лонг' if side > 0 else 'шорт'} {coin} по {px:g} {note}")
    return p

def close_pos(p, now, q):
    ex = q["bid"] if p["side"] > 0 else q["ask"]
    r = p["side"] * (ex / p["px"] - 1) - 2 * TAKER
    d = dict(p, ex=ex, t_out=int(now), ret=round(r, 5), pnl=round(r * USD * LEV, 2), spr_out_bp=q["spr_bp"])
    L["done"] = (L["done"] + [d])[-500:]
    key = f"{p['rule']} {p['coin']}"
    nt = L["net"].setdefault(key, {"n": 0, "pnl": 0.0, "win": 0, "sum_ret": 0.0})
    nt["n"] += 1; nt["pnl"] = round(nt["pnl"] + d["pnl"], 2); nt["win"] += r > 0; nt["sum_ret"] = round(nt["sum_ret"] + r, 5)
    say(f"закрыт {key} ({p['ev']}): {r * 100:+.2f}% = {d['pnl']:+.2f}$ на ${USD * LEV:g}")

def bls_cpi():
    """Последний месяц CPI (с сезонной поправкой): общий и без еды и энергии, % к прошлому месяцу."""
    k = env("BLS_KEY")
    body = {"seriesid": ["CUSR0000SA0", "CUSR0000SA0L1E"], "startyear": str(time.gmtime().tm_year - 1), "endyear": str(time.gmtime().tm_year)}
    if k:
        body["registrationkey"] = k
    d = S.post("https://api.bls.gov/publicAPI/v2/timeseries/data/", json=body, timeout=20).json()
    out = {}
    for s_ in d["Results"]["series"]:
        xs = sorted(s_["data"], key=lambda x: (x["year"], x["period"]))
        if len(xs) >= 2:
            a, b = float(xs[-1]["value"]), float(xs[-2]["value"])
            out["общий_м/м_%" if s_["seriesID"] == "CUSR0000SA0" else "базовый_м/м_%"] = round((a / b - 1) * 100, 2)
            out["месяц"] = f"{xs[-1]['year']}-{xs[-1]['period']}"
            out["period_t"] = int(xs[-1]["year"]) * 100 + int(xs[-1]["period"][1:])
    return out

def due(e, name, t_target, now):
    """Действие name в момент t_target: True — сделать сейчас; пропуск, если опоздал."""
    st = e.setdefault("act", {})
    if name in st or now < t_target:
        return False
    if now - t_target > LATE:
        st[name] = f"пропуск: опоздал на {round(now - t_target)} с"
        return False
    st[name] = int(now)
    return True

def step(now):
    if now - L["plan_t"] > 6 * 3600:
        refresh_plan(now)
    for pe in L["plan"]:
        t, kind = pe["t"], pe["kind"]
        if not (t - PRE_M * 60 - 300 <= now <= t + (ENT_M + HOLD_M) * 60 + 600):
            continue
        key = f"{kind} {lt(t, '%d.%m')}"
        e = L["ev"].setdefault(key, {"kind": kind, "t": t, "px": {}, "spr": []})
        qs = {}
        def q(c):
            if c not in qs:
                qs[c] = book(c)
            return qs[c]
        # правило 2: лонг за PRE_M мин до объявления, выход за 1 мин
        rule2 = "перед ФРС" if kind == "FOMC" else "перед CPI"
        if kind == "CPI" and "bls_prev_period" not in e and now < t:
            try:
                e["bls_prev_period"] = (bls_cpi() or {}).get("period_t", 0)
            except Exception:
                e["bls_prev_period"] = 0
        if due(e, "pre_in", t - PRE_M * 60, now):
            for c in COINS:
                open_pos(rule2, key, c, 1, now, q(c), f"(выход в {lt(t - 60, '%H:%M')} Франкфурт)")
        if due(e, "pre_out", t - 60, now):
            for p in [p for p in L["open"] if p["ev"] == key and p["rule"] == rule2]:
                close_pos(p, now, q(p["coin"])); L["open"].remove(p)
        # цена в момент объявления
        if due(e, "t0", t, now):
            for c in COINS:
                e["px"][c] = q(c)["mid"]
        # спред в первые 10 минут
        if t <= now <= t + 600 and (not e["spr"] or now - e["spr"][-1][0] >= 20):
            e["spr"].append([int(now)] + [q(c)["spr_bp"] for c in COINS])
        # (v1) цифры CPI из BLS (ключ BLS_KEY): месяц к месяцу, общий и базовый — чтобы потом сверить ход цены с самой цифрой
        if kind == "CPI" and t + 30 <= now <= t + 900 and "bls" not in e and now - e.get("bls_try", 0) >= 30:
            e["bls_try"] = int(now)
            try:
                v = bls_cpi()
                if v and v.get("period_t", 0) > e.get("bls_prev_period", 0) and now - t < 900:
                    e["bls"] = v
            except Exception:
                log.exception("xmacro bls")
        # правило 1: CPI-продолжение
        if kind == "CPI" and due(e, "cont_in", t + ENT_M * 60, now):
            for c in COINS:
                p0 = e["px"].get(c)
                if not p0:
                    e.setdefault("cont", {})[c] = "нет цены в момент выхода (сервер спал)"; continue
                m = q(c)["mid"] / p0 - 1
                if abs(m) < THR:
                    e.setdefault("cont", {})[c] = f"ход {m * 100:+.2f}% < {THR * 100:g}% — не вхожу"; continue
                e.setdefault("cont", {})[c] = f"ход {m * 100:+.2f}% → вход"
                open_pos("CPI-продолжение", key, c, 1 if m > 0 else -1, now, q(c), f"(ход за {ENT_M:g} мин {m * 100:+.2f}%)")
        if kind == "CPI" and due(e, "cont_out", t + (ENT_M + HOLD_M) * 60, now):
            for p in [p for p in L["open"] if p["ev"] == key and p["rule"] == "CPI-продолжение"]:
                close_pos(p, now, q(p["coin"])); L["open"].remove(p)
    # позиции, которые пропустили выход (сервер спал), закрываю по рынку с пометкой
    for p in list(L["open"]):
        if now - p["t"] > (HOLD_M + PRE_M + 30) * 60:
            try:
                p["note"] += " · выход с опозданием"; close_pos(p, now, book(p["coin"])); L["open"].remove(p)
            except Exception:
                log.exception("xmacro late close")
    L["ev"] = {k: v for k, v in L["ev"].items() if now - v["t"] < 120 * 86400}

def near(now):
    return any(p["t"] - PRE_M * 60 - 360 <= now <= p["t"] + (ENT_M + HOLD_M) * 60 + 660 for p in L.get("plan", []))

def brief():
    now = time.time()
    t = f"{VERSION}. Позиция ${USD:g} ×{LEV}, комиссия {TAKER * 100:g}% ×2 + спред стакана."
    if L.get("plan_err"):
        t += f"\nРасписание: {L['plan_err']}"
    nxt = [p for p in L.get("plan", []) if p["t"] > now][:4]
    t += "\nБлижайшие: " + (", ".join(f"{p['kind']} {lt(p['t'])} (Франкфурт)" for p in nxt) or "нет в расписании")
    for k, v in sorted((L.get("net") or {}).items()):
        t += (f"\n{k}: сделок {v['n']}, в плюсе {v['win']}, средний ход {v['sum_ret'] / max(1, v['n']) * 100:+.2f}%, "
              f"итог {v['pnl']:+.2f}$")
    for p in L.get("open", []):
        t += f"\nОткрыто: {p['rule']} {p['coin']} {'лонг' if p['side'] > 0 else 'шорт'} с {lt(p['t'])} по {p['px']:g}"
    for k, e in list((L.get("ev") or {}).items())[-3:]:
        sp = e.get("spr") or []
        if sp:
            mx = [max(r[i + 1] for r in sp) for i in range(len(COINS))]
            t += f"\n{k}: спред в первые 10 мин до " + ", ".join(f"{c} {m:.1f} б.п." for c, m in zip(COINS, mx))
        if e.get("bls"):
            t += f"\n{k}: CPI {e['bls'].get('месяц')} — общий {e['bls'].get('общий_м/м_%')}%, базовый {e['bls'].get('базовый_м/м_%')}% м/м"
        for c, s in (e.get("cont") or {}).items():
            t += f"\n{k} {c}: {s}"
    return t

def loop():
    time.sleep(90)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xmacro load"); time.sleep(60)
    while True:
        now = time.time()
        try:
            with LOCK:
                step(now); save()
        except Exception:
            log.exception("xmacro")
        time.sleep(2 if near(now) else 30)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/macro")
def macro_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "расписание": L.get("plan"), "итог": L.get("net"), "открыто": L.get("open"),
                        "закрыто": L.get("done", [])[-50:], "события": L.get("ev"),
                        "настройки": {"порог_%": THR * 100, "вход_мин": ENT_M, "держу_мин": HOLD_M, "до_ФРС_мин": PRE_M, "монеты": COINS}})

@mm.app.route("/macro/brief")
def macro_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else "ещё загружается"
    if request.args.get("tg") == "1": say(txt)
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
