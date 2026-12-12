# xearly.py — БУМАГА «РАННИЙ РАЗГОН» (исследование 05.12, гипотеза M1). НИЧЕГО НЕ ТОРГУЕТ.
#   Причина: пампы делают там, где их дёшево делать (тонкий стакан, манипуляция ликвидностью), и волнами («горячий рынок»).
#   Правило (зафиксировано до проверки): монета из «группы риска» (верхние 20% перпов Gate по частоте пампов +10%/ч за прошлые
#   180 дней) + рынок горячий (за последние 6 ч на Gate ≥ XER_HOT пампов +10%/ч) + последний час монеты +2…5% при обороте ×3
#   к среднему часу → бумажный лонг, тейк +10%, стоп −7%, не дольше 48 ч.
#   История: Gate 05–12.2026 (проверка) +0,72%/сделку (n=138), Binance 2026 +0,93% (n=156); тейк раньше стопа 50% против 36%.
#   Проверка 05.12 (вторая): против честного нуля «склонная монета + горячий рынок, случайный час» (−0,05%) p=0,11; июль–ноябрь ≈ −0,2%.
#   Не доказано — поэтому ТИХАЯ бумага: сделки пишутся, в Телеграм не шлёт (XER_TG=1 — включить алерты).
#   v1.1: вход по закрытой часовой свече (граница «to» у Gate), тейк/стоп по 5-мин свечам (оба в одной — стоп), «горячо» = 6 ч,
#   на входе пишется тонкость продаж из xbook («стакан2») — проверить, помогает ли фильтр.
#   Страницы: /early, /early/brief (?t=STATS_TOKEN). XER_ON=0 — выкл.
import os, time, json, threading, logging, collections
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xearly v1.1 · 05.12"
ON = env("XER_ON", "0") == "1"
TG = env("XER_TG", "0") == "1"
HOT = int(env("XER_HOT", "7"))
PRONE_MIN = 50
TP, SL, HOLD_H = 0.10, 0.07, 48
COST = 0.0025
API = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xearly")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {}
LOCK = threading.RLock()
PX = collections.defaultdict(collections.deque)          # монета → (t, цена) раз в 5 мин, 7 ч

def lt(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3600))

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'early_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("open", []), ("done", []), ("prone", []), ("prone_t", 0), ("pumps", []), ("start", int(time.time()))):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('early_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (json.dumps(L),))
        except Exception:
            log.exception("xearly save")

def candles(c, frm, to):
    out = []; t = frm
    while t < to:
        # «to» ровно на начале свечи Gate отдаёт пустую заглушку (o=c, объём 0) — поэтому граница на секунду раньше
        r = S.get(f"{API}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "from": t, "to": min(to, t + 1999 * 3600 - 1)}, timeout=20).json()
        if not isinstance(r, list): break
        out += r; t += 1999 * 3600; time.sleep(0.15)
    return out

def refresh_prone(now):
    """Группа риска: частота часовых пампов +10% (оборот ≥$0,3 млн/сутки) за прошлые 180 дней, верхние 20%."""
    tk = S.get(f"{API}/tickers", timeout=30).json()
    cs = [t["contract"][:-5] for t in tk if t.get("contract", "").endswith("_USDT") and float(t.get("volume_24h_quote") or 0) >= 3e5]
    rate = {}
    for c in cs:
        try:
            k = candles(c, int(now) - 180 * 86400, int(now))
        except Exception:
            continue
        if len(k) < 24 * 60: continue
        v = [float(x.get("sum") or 0) for x in k]; n = 0; last = -99
        for i, x in enumerate(k):
            o, cl = float(x["o"]), float(x["c"])
            if i >= 24 and o > 0 and cl / o - 1 >= 0.10 and sum(v[i - 24:i]) >= 3e5 and i - last >= 4:
                n += 1; last = i
        rate[c] = n / (len(k) / 720)
    if len(rate) >= PRONE_MIN:
        top = sorted(rate, key=lambda c: -rate[c])[:max(10, len(rate) // 5)]
        L["prone"] = top; L["prone_t"] = int(now); L["prone_rate"] = {c: round(rate[c], 2) for c in top}

def sample(now):
    tk = S.get(f"{API}/tickers", timeout=30).json()
    cur = {}
    for t in tk:
        c = t.get("contract", "")
        if not c.endswith("_USDT"): continue
        try:
            px = float(t["last"]); v = float(t.get("volume_24h_quote") or 0)
        except Exception:
            continue
        b = PX[c[:-5]]; b.append((now, px, v))
        while b and now - b[0][0] > 7 * 3600: b.popleft()
        cur[c[:-5]] = (px, v)
    return cur

def hour_ret(c, t1):
    """Ход за последний час по выборкам раз в 5 мин (до t1)."""
    b = PX.get(c)
    if not b: return None
    a = min(b, key=lambda x: abs(x[0] - (t1 - 3600))); z = min(b, key=lambda x: abs(x[0] - t1))
    if abs(a[0] - (t1 - 3600)) > 420 or abs(z[0] - t1) > 420 or a[1] <= 0: return None
    return z[1] / a[1] - 1

def on_hour(now, cur):
    t1 = int(now) // 3600 * 3600
    if L.get("last_hour") == t1: return
    L["last_hour"] = t1
    for c, (px, v) in cur.items():                       # пампы прошлого часа по всему рынку (для «горячего рынка»)
        r = hour_ret(c, t1)
        if r is not None and r >= 0.10 and v >= 3e5: L["pumps"].append([t1, c])
    L["pumps"] = [p for p in L["pumps"] if t1 - p[0] < 6 * 3600]          # 6 закрытых часов, включая час сигнала (как в исследовании)
    hot = len(L["pumps"]); L["hot_now"] = hot
    if hot < HOT or not L["prone"]: return
    for c in L["prone"]:
        if c not in cur or any(o["c"] == c for o in L["open"]): continue
        if now - L.get("cool", {}).get(c, 0) < 48 * 3600: continue
        r = hour_ret(c, t1)                              # быстрый отбор по выборкам; точная проверка ниже
        if r is None or not (0.015 <= r <= 0.06): continue
        try:                                             # подтверждение по закрытой часовой свече (как в исследовании)
            k = S.get(f"{API}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "from": t1 - 25 * 3600, "to": t1}, timeout=15).json()
            k = {int(x["t"]): x for x in k}
            h1 = k.get(t1 - 3600)
            if not h1: continue
            o1, c1 = float(h1["o"]), float(h1["c"])
            r = c1 / o1 - 1 if o1 > 0 else 0
            if not (0.02 <= r <= 0.05): continue
            v1 = float(h1.get("sum") or 0)
            v24 = sum(float(k[t].get("sum") or 0) for t in range(t1 - 25 * 3600, t1 - 3600, 3600) if t in k)
            if v24 < 3e5 or v1 < 3 * v24 / 24: continue
            ob = S.get(f"{API}/order_book", params={"contract": f"{c}_USDT", "limit": 1}, timeout=15).json()
            ask, bid = float(ob["asks"][0]["p"]), float(ob["bids"][0]["p"])
        except Exception:
            continue
        L.setdefault("cool", {})[c] = int(now)
        o = {"c": c, "t": int(now), "px": ask, "spr": (ask - bid) / ask, "r1": round(r * 100, 1), "vx": round(v1 / (v24 / 24), 1), "hot": hot,
             "hi": ask, "lo": ask}
        try:                                             # тонкость продаж в стакане на входе (xbook) — для разбора: помогает ли фильтр
            import xbook
            o["стакан2"] = xbook.ratio_now(c)
        except Exception:
            pass
        L["open"].append(o)
        if TG:
            mm.tg(f"🧪🎯 РАННИЙ-РАЗГОН · бумага: {c} — монета из группы риска пампов, рынок горячий ({hot} пампов за 6 ч), "
                  f"за час {r * 100:+.1f}% при обороте ×{o['vx']:g}. Бумажный лонг по {ask:g}, тейк +10%, стоп −7%, до 48 ч. "
                  f"(История: тейк раньше стопа в 50% против 36% у случайного входа; не доказано — проверяем.)")

def path(o, now):
    """Путь цены по 5-минутным свечам с прошлой проверки: тейк/стоп по максимумам и минимумам внутри свечи.
    Если тейк и стоп задеты в одной свече — считаем стоп (осторожно)."""
    frm = max(o["t"], o.get("seen", o["t"])) // 300 * 300
    k = S.get(f"{API}/candlesticks", params={"contract": f"{o['c']}_USDT", "interval": "5m", "from": frm, "to": int(now)}, timeout=15).json()
    why = None
    for x in sorted(k, key=lambda x: int(x["t"])):
        t = int(x["t"])
        if t + 300 > now: break                          # только закрытые свечи
        hi, lo = float(x["h"]), float(x["l"])
        if t < o["t"] // 300 * 300 + 300:                 # свеча входа: берём только хвост после входа — пропускаем
            o["seen"] = t + 300; continue
        o["hi"] = max(o["hi"], hi); o["lo"] = min(o["lo"], lo); o["seen"] = t + 300
        up, dn = hi >= o["px"] * (1 + TP), lo <= o["px"] * (1 - SL)
        if dn: why = "стоп"; break
        if up: why = "тейк"; break
    return why

def manage(now, cur):
    keep = []
    for o in L["open"]:
        px = (cur.get(o["c"]) or (None,))[0]
        try:
            why = path(o, now)
        except Exception:
            why = None
        if not why and now - o["t"] >= HOLD_H * 3600:
            why = "время"
        if not why:
            keep.append(o); continue
        o["why"] = why
        o["итог"] = round((TP if why == "тейк" else -SL - 0.003 if why == "стоп" else (px or o["px"]) / o["px"] - 1) - COST - o["spr"] / 2, 4)
        L["done"] = (L["done"] + [o])[-500:]
        if TG:
            mm.tg(f"🧪🎯 РАННИЙ-РАЗГОН · итог {o['c']}: {why}, {o['итог'] * 100:+.1f}% после издержек (максимум {(o['hi'] / o['px'] - 1) * 100:+.1f}%)")
    L["open"] = keep

def brief():
    d = [o["итог"] for o in L.get("done", [])]
    t = (f"{VERSION} · бумага. Группа риска: {len(L.get('prone', []))} монет (обновлена {lt(L.get('prone_t', 0)) if L.get('prone_t') else '—'}), "
         f"пампов на рынке за 6 ч: {L.get('hot_now', '—')} (горячо от {HOT}). Сделок {len(d)}")
    if d:
        t += f", в среднем {sum(d) / len(d) * 100:+.2f}%, в плюсе {round(100 * sum(x > 0 for x in d) / len(d))}%"
    t += f". Открыто {len(L.get('open', []))}."
    for o in L.get("open", []):
        t += f"\nоткрыт {o['c']} с {lt(o['t'])} по {o['px']:g}, максимум {(o['hi'] / o['px'] - 1) * 100:+.1f}%"
    return t

def loop():
    time.sleep(300)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xearly load"); time.sleep(60)
    while True:
        try:
            now = time.time()
            if now - L.get("prone_t", 0) > 86400:
                refresh_prone(now)                       # раз в сутки, ~3–5 мин запросов
            with LOCK:
                now = time.time(); cur = sample(now)
                if now % 3600 < 360: on_hour(now, cur)
                manage(now, cur); save()
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xearly")
        time.sleep(300)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/early")
def early_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "ошибка": L.get("err"), "группа_риска": L.get("prone_rate"), "пампов_6ч": L.get("hot_now"),
                        "открыто": L.get("open"), "закрыто": (L.get("done") or [])[-100:]})

@mm.app.route("/early/brief")
def early_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else ("ещё загружается" if ON else "выключен (XER_ON=0)")
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
