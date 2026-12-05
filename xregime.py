# xregime.py — РЕЖИМ РЫНКА (06.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Раз в час: «ширина» = доля ликвидных перпов Gate (оборот за сутки ≥ $0,3M) выше своей средней за 72 ч; BTC против средней за 7 дней.
#   рост: ширина ≥ 0,60 и BTC выше средней; падение: ширина ≤ 0,40 и BTC ниже; иначе боковик (правило зафиксировано до расчёта, журнал, блок A).
#   История (Gate 10.2025–12.2026): корейский шорт в «росте» −0,8% / −1,5% в обеих половинах против +8,0% / +8,9% в остальное время.
#   Другие модули берут режим через current(). Страницы (?t=STATS_TOKEN): /regime, /regime/brief. XRG_ON=0 — выкл.
import os, time, json, threading, logging
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xregime v1 · 06.12"
ON = env("XRG_ON", "1") == "1"
API = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xregime")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {"hist": []}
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

def compute():
    tk = S.get(f"{API}/tickers", timeout=20).json()
    cs = [t["contract"][:-5] for t in tk if t["contract"].endswith("_USDT") and float(t.get("volume_24h_quote") or 0) >= 3e5]
    up = n = 0
    for c in cs:
        try:
            x = closes(c, 73)
        except Exception:
            x = []
        if len(x) >= 72:
            ma = sum(x[-72:]) / 72; n += 1; up += x[-1] > ma
        time.sleep(0.08)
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
    L.setdefault("hist", []); L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('regime_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (json.dumps(L),))
        except Exception:
            log.exception("xregime save")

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
                    save()
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xregime")
        time.sleep(300)

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def brief():
    c = current()
    if not c: return f"{VERSION}: режим ещё не посчитан" + (f" (ошибка: {L.get('err')})" if L.get("err") else "")
    h = L.get("hist") or []
    cnt = {}
    for x in h[-24 * 7:]:
        cnt[x.get("режим")] = cnt.get(x.get("режим"), 0) + 1
    return (f"{VERSION}. Сейчас ({lt(c['t'])}): {c['режим']} · ширина {c['ширина']} ({c['монет']} монет) · BTC выше 7-дн. средней: {'да' if c['btc_выше_7д'] else 'нет'}.\n"
            f"За 7 дней (часов): " + ", ".join(f"{k}: {v}" for k, v in cnt.items()))

@mm.app.route("/regime")
def regime_page():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "сейчас": current(), "история": (L.get("hist") or [])[-168:], "ошибка": L.get("err")})

@mm.app.route("/regime/brief")
def regime_brief():
    if not ok(): return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

if ON:
    threading.Thread(target=loop, daemon=True).start()
