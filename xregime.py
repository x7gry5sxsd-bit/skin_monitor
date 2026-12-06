# xregime.py — РЕЖИМ РЫНКА (06.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Раз в час: «ширина» = доля ликвидных перпов Gate (оборот за сутки ≥ $0,3M) выше своей средней за 72 ч; BTC против средней за 7 дней.
#   рост: ширина ≥ 0,60 и BTC выше средней; падение: ширина ≤ 0,40 и BTC ниже; иначе боковик (правило зафиксировано до расчёта, журнал, блок A).
#   История (Gate 10.2025–12.2026): корейский шорт в «росте» −0,8% / −1,5% в обеих половинах против +8,0% / +8,9% в остальное время.
#   Другие модули берут режим через current(). Страницы (?t=STATS_TOKEN): /regime, /regime/brief. XRG_ON=0 — выкл.
#   v2 (06.12): ПЕРЕКЛЮЧАТЕЛЬ. Режим «подтверждён», если держится XRG_CONFIRM_H (12) часов подряд — тогда алерт в Telegram
#   (по истории ≈13 смен в месяц; без подтверждения — ≈2 в сутки, медиана эпизода 3 ч). XRG_TG=0 — без алертов.
#   Бумажные лонги «🧪 не проверено» (ничего не торгуют, только запись): «капитуляция» (ширина ≤ 0,08 → корзина топ-20, 24 ч)
#   и «пробой» (в подтверждённом росте — закрытие выше максимума 7 дней → тейк +2% / стоп −2% / 24 ч). На истории обе ❌
#   (журнал, блок L) — держим как контроль вперёд. Монету с открытым шортом в любом модуле лонгом не берём.
import os, time, json, threading, logging
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xregime v2 · 06.12"
TG_ON = env("XRG_TG", "1") == "1"
CONFIRM_H = int(env("XRG_CONFIRM_H", "12"))
LONG_TG = env("XRG_LONG_TG", "0") == "1"            # пробои — без Telegram (их много); капитуляция — с Telegram при XRG_TG=1
COST = 0.0025                                       # комиссии туда-обратно + проскальзывание
BRK_MAX = int(env("XRG_BRK_MAX", "5"))              # бумажных пробоев одновременно
ON = env("XRG_ON", "1") == "1"
API = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xregime")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {"hist": [], "conf": None, "longs": [], "done": []}
LOCK = threading.RLock()

def lt(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3600))

def closes(c, n):
    """Последние n закрытых часовых цен (по метке времени; текущий незакрытый час не берём)."""
    now = int(time.time()) // 3600 * 3600
    r = S.get(f"{API}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "from": now - n * 3600, "to": now}, timeout=20).json()
    if not isinstance(r, list): return []
    k = {int(x["t"]): float(x["c"]) for x in r}
    return [k[t] for t in sorted(k) if t < now]

CL = {}   # последние часовые закрытия ликвидных монет (для пробоев)

def compute():
    tk = S.get(f"{API}/tickers", timeout=20).json()
    VOL.clear(); VOL.update({t["contract"][:-5]: float(t.get("volume_24h_quote") or 0) for t in tk if t["contract"].endswith("_USDT")})
    cs = [t["contract"][:-5] for t in tk if t["contract"].endswith("_USDT") and float(t.get("volume_24h_quote") or 0) >= 3e5]
    up = n = 0
    CL.clear()
    for c in cs:
        x = None
        try:
            import xfree                                   # (06.12) свечи уже в кеше xfree — не дёргаем API второй раз
            x = xfree.closes(c, 169)
        except Exception:
            x = None
        if x is None:
            try:
                x = closes(c, 169)
            except Exception:
                x = []
        if len(x) >= 72:
            ma = sum(x[-72:]) / 72; n += 1; up += x[-1] > ma
            CL[c] = x
        if x is None or len(x) < 169: time.sleep(0.08)
    b = closes("BTC", 169)
    btc_up = (b[-1] > sum(b[-168:]) / 168) if len(b) >= 168 else None
    br = up / n if n >= 50 else None
    if br is None or btc_up is None: reg = None
    elif br >= 0.60 and btc_up: reg = "рост"
    elif br <= 0.40 and not btc_up: reg = "падение"
    else: reg = "боковик"
    return {"t": int(time.time()), "режим": reg, "ширина": round(br, 3) if br is not None else None, "btc_выше_7д": btc_up, "монет": n}

def current():
    """Последний посчитанный режим (или пустой словарь, если ещё не считали / устарел >3 ч)."""
    h = L.get("hist") or []
    return h[-1] if h and time.time() - h[-1]["t"] < 3 * 3600 else {}

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'regime_v1'", fetch=True)
    if r: L.update(json.loads(r[0][0]))
    L.setdefault("hist", []); L.setdefault("longs", []); L.setdefault("done", []); L.setdefault("conf", None); L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('regime_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (json.dumps(L),))
        except Exception:
            log.exception("xregime save")

PAUSE_TXT = {"рост": "📈 РЫНОК РАСТЁТ", "падение": "📉 РЫНОК ПАДАЕТ", "боковик": "↔️ РЫНОК В БОКОВИКЕ"}

def switch_text(reg, c):
    up_pause = os.getenv("XUP_PAUSE_UP", "0").strip() == "1"
    head = f"{PAUSE_TXT.get(reg, reg)} (держится {CONFIRM_H} ч; ширина {c.get('ширина')}, BTC {'выше' if c.get('btc_выше_7д') else 'ниже'} 7-дн. средней)"
    if reg == "рост":
        return (head + "\n— шорт корейского пампа: " + ("на паузе (XUP_PAUSE_UP=1)" if up_pause else "работает; на истории в росте он в минусе — пауза флагом XUP_PAUSE_UP=1")
                + "\n— шорт «окно»: сам не берётся, пока рынок за сутки растёт (XSL_MKT_MAX_BY)"
                + "\n— делистинг и тег мониторинга: без изменений (от режима не зависят)"
                + "\n— лонги: только бумага 🧪 не проверено (на истории рост рынка не дал прибыльного лонга)")
    if reg == "падение":
        return head + "\n— все шорты работают как обычно" + ("; корейский шорт пампа снова вкл." if up_pause else "") + "\n— лонги: только бумага 🧪"
    return head + "\n— шорты как обычно" + ("; корейский шорт пампа снова вкл." if up_pause else "")

def confirm():
    """Подтверждённый режим: последние CONFIRM_H часовых значений одинаковы. Смена → алерт."""
    h = [x.get("режим") for x in (L.get("hist") or [])[-CONFIRM_H:]]
    if len(h) < CONFIRM_H or h[0] is None or any(x != h[0] for x in h): return
    if h[0] == L.get("conf"): return
    prev, L["conf"], L["conf_t"] = L.get("conf"), h[0], int(time.time())
    if prev is not None and TG_ON:
        try:
            mm.tg(switch_text(h[0], L["hist"][-1]) + f"\n(было: {prev})")
        except Exception:
            log.exception("xregime tg")

def shorts_open():
    """Монеты с открытым шортом в любом модуле (живым или бумажным)."""
    out = set()
    for mod, key in (("xupbit", "pos"), ("xshortlive", "pos"), ("xbdl", "open"), ("xrelay", "live")):
        try:
            m = __import__(mod); v = m.L.get(key) or {}
            for x in (v.values() if isinstance(v, dict) else v):
                c = x.get("coin") or x.get("c")
                if c and "итог" not in x: out.add(str(c).replace("_USDT", ""))
            if isinstance(v, dict): out.update(str(k).replace("_USDT", "") for k in v)
        except Exception:
            pass
    return out

def longs_open():
    return {p["coin"] for p in L.get("longs", []) if p["kind"] == "пробой"} | {c for p in L.get("longs", []) if p["kind"] == "капитуляция" for c in p["basket"]}

def say_long(text, loud):
    if TG_ON and (loud or LONG_TG):
        try: mm.tg("🧪 ЛОНГ · бумага · не проверено: " + text)
        except Exception: log.exception("xregime tg")

def open_longs(c):
    now = int(time.time()); hist = L.get("hist") or []
    br = [x.get("ширина") for x in hist[-4:]]
    sh = shorts_open()
    # капитуляция: ширина впервые ≤ 0,08 (три предыдущих часа выше), не чаще раза в 72 ч
    if (len(br) == 4 and None not in br and br[-1] <= 0.08 and all(b > 0.08 for b in br[:3])
            and now - L.get("cap_t", 0) >= 72 * 3600 and CL):
        top = [k for k in sorted(CL, key=lambda k: -VOL.get(k, 0)) if k not in sh][:20]
        if top:
            L["cap_t"] = now
            L["longs"].append({"kind": "капитуляция", "t": now, "basket": {k: CL[k][-1] for k in top}, "ширина": br[-1]})
            say_long(f"КАПИТУЛЯЦИЯ РЫНКА (ширина {br[-1]}) — корзина {len(top)} монет на 24 ч: {', '.join(top[:8])}…", True)
    # пробой 7-дн. максимума в подтверждённом росте
    if L.get("conf") == "рост":
        for k, x in CL.items():
            if sum(1 for p in L["longs"] if p["kind"] == "пробой") >= BRK_MAX: break
            if len(x) < 169 or k in sh or k in longs_open(): continue
            try:                                       # (06.12) защита лонга: крупный разлок фондов/команды в ближайшие 3 дня — не берём
                import xmodel
                if xmodel.unlock_soon(k, 3): continue
            except Exception:
                pass
            if x[-1] > max(x[-169:-1]) and x[-2] <= max(x[-169:-2]):
                L["longs"].append({"kind": "пробой", "t": now, "coin": k, "px": x[-1]})
                say_long(f"{k} пробил максимум 7 дней в растущем рынке — лонг {x[-1]:g}, тейк +2% / стоп −2% / 24 ч", False)

VOL = {}

def track_longs():
    """Проверка бумажных лонгов по последней цене Gate (раз в 5 мин)."""
    if not L.get("longs"): return
    tk = S.get(f"{API}/tickers", timeout=20).json()
    px = {t["contract"][:-5]: float(t["last"]) for t in tk if t["contract"].endswith("_USDT") and float(t.get("last") or 0) > 0}
    now = int(time.time()); keep = []
    for p in L["longs"]:
        if p["kind"] == "пробой":
            x = px.get(p["coin"])
            if x is None: keep.append(p); continue
            r = x / p["px"] - 1
            if r >= 0.02 or r <= -0.02 or now - p["t"] >= 24 * 3600:
                res = 0.02 if r >= 0.02 else -0.02 - 0.003 if r <= -0.02 else r
                p.update(t_close=now, pnl=round(res - COST - 0.0005, 4), итог="тейк" if r >= 0.02 else "стоп" if r <= -0.02 else "время")
                L["done"].append(p); continue
        else:
            if now - p["t"] < 24 * 3600: keep.append(p); continue
            rs = [px[k] / v - 1 for k, v in p["basket"].items() if k in px and v]
            p.update(t_close=now, pnl=round(sum(rs) / len(rs) - COST - 0.0005, 4) if rs else None, итог="24 ч")
            L["done"].append(p)
            say_long(f"капитуляция от {lt(p['t'])} закрыта: корзина {p['pnl'] * 100:+.2f}% после издержек" if p["pnl"] is not None else "капитуляция закрыта: нет цен", True)
            continue
        keep.append(p)
    L["longs"] = keep; L["done"] = L["done"][-300:]

def longs_summary():
    out = {}
    for p in L.get("done", []):
        if p.get("pnl") is None: continue
        s = out.setdefault(p["kind"], {"n": 0, "плюс": 0, "сумма_%": 0.0})
        s["n"] += 1; s["плюс"] += p["pnl"] > 0; s["сумма_%"] = round(s["сумма_%"] + p["pnl"] * 100, 2)
    for s in out.values(): s["среднее_%"] = round(s["сумма_%"] / s["n"], 2)
    return out

def loop():
    time.sleep(120)
    try:
        load()
    except Exception:
        log.exception("xregime load")
    while True:
        try:
            if time.time() - (L["hist"][-1]["t"] if L.get("hist") else 0) >= 3600 - 30:
                x = compute()
                with LOCK:
                    L["hist"] = (L["hist"] + [x])[-24 * 30:]
                    confirm()
                    try:
                        open_longs(x)
                    except Exception:
                        log.exception("xregime longs")
                    save()
            with LOCK:
                n0 = len(L.get("done", []))
                track_longs()
                if len(L.get("done", [])) != n0: save()
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xregime")
        time.sleep(300)

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def news_line():
    try:
        import xnews
        m = xnews.mood(24)
        return f"Новости за сутки (справочно, не проверено): {m['вывод']} ({m['оценка']:+}, {m['новостей']} шт.).\n"
    except Exception:
        return ""

def brief():
    c = current()
    if not c: return f"{VERSION}: режим ещё не посчитан" + (f" (ошибка: {L.get('err')})" if L.get("err") else "")
    h = L.get("hist") or []
    cnt = {}
    for x in h[-24 * 7:]:
        cnt[x.get("режим")] = cnt.get(x.get("режим"), 0) + 1
    return (f"{VERSION}. Сейчас ({lt(c['t'])}): {c['режим']} · ширина {c['ширина']} ({c['монет']} монет) · BTC выше 7-дн. средней: {'да' if c['btc_выше_7д'] else 'нет'}.\n"
            f"Подтверждённый режим ({CONFIRM_H} ч подряд): {L.get('conf') or 'ещё нет'}" + (f" с {lt(L['conf_t'])}" if L.get("conf_t") else "") + ".\n"
            f"За 7 дней (часов): " + ", ".join(f"{k}: {v}" for k, v in cnt.items()) + ".\n"
            + news_line() +
            f"Бумажные лонги 🧪: открыто {len(L.get('longs', []))}; итог " + (json.dumps(longs_summary(), ensure_ascii=False) or "—"))

@mm.app.route("/regime")
def regime_page():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "сейчас": current(), "подтверждён": L.get("conf"), "с": L.get("conf_t"),
                    "лонги_открыто": L.get("longs", []), "лонги_итог": longs_summary(), "лонги_последние": L.get("done", [])[-30:],
                    "шорты_открыты": sorted(shorts_open()), "история": (L.get("hist") or [])[-168:], "ошибка": L.get("err")})

@mm.app.route("/regime/brief")
def regime_brief():
    if not ok(): return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

if ON:
    threading.Thread(target=loop, daemon=True).start()
