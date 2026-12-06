# xbook.py — ЗАПИСЬ СТАКАНА Gate для поиска «предпампа» (источник 3, исследование 04.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Гипотеза: перед пампом из стакана исчезают продажи в пределах 2–5% от цены (цену легко поднять малыми деньгами).
#   Истории стакана нигде нет — копим сами. Раз в XBK_EVERY (120 с) по перпам Gate с оборотом $0,2–30 млн за сутки
#   снимаю стакан (50 уровней): продажи и покупки в $ в пределах 2% и 5%, спред. В памяти — последние 3 ч по каждой монете.
#   Сохраняю в базу только нужное: (1) ПАМП — цена ≥ +10% к минимуму за последний час → 3 ч стакана ДО начала роста;
#   (2) КОНТРОЛЬ — каждые 10 мин две случайные монеты без пампа (то же окно 3 ч). Так сравнение честное: признаки считаются
#   одинаково для пампов и контроля, без заглядывания вперёд. Через 2–3 недели: /book — чем стакан перед пампом отличается.
#   Страницы (?t=STATS_TOKEN): /book — сравнение (JSON), /book/brief — коротко. XBK_ON=0 — выкл.
import os, time, json, random, threading, logging, collections, statistics as st
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xbook v1.2 · 05.12"
ON = env("XBK_ON", "0") == "1"
EVERY = int(env("XBK_EVERY", "120"))
VMIN, VMAX = float(env("XBK_VMIN", "2e5")), float(env("XBK_VMAX", "3e7"))
API = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xbook")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
H = collections.defaultdict(collections.deque)        # монета → (t, mid, a2, a5, b2, b5, spr)
ST = {"cool": {}, "n": 0, "ev": 0, "ctl": 0, "err": None, "last_ctl": 0}
CT = {"t": 0, "m": {}}
LOCK = threading.RLock()

def lt(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3600))

def init():
    xpaper.q("""CREATE TABLE IF NOT EXISTS book_ev(id TEXT PRIMARY KEY, c TEXT, t BIGINT, kind TEXT, js TEXT)""")

def mult():
    if time.time() - CT["t"] > 3600:
        r = S.get(f"{API}/contracts", timeout=30).json()
        if isinstance(r, list) and r:
            CT["m"] = {c["name"][:-5]: float(c.get("quanto_multiplier") or 0) for c in r if c.get("name", "").endswith("_USDT")}
            CT["t"] = time.time()
    return CT["m"]

def snap(c, k):
    r = S.get(f"{API}/order_book", params={"contract": f"{c}_USDT", "limit": 50}, timeout=15).json()
    a = [(float(x["p"]), float(x["s"])) for x in r.get("asks") or []]
    b = [(float(x["p"]), float(x["s"])) for x in r.get("bids") or []]
    if not a or not b: return None
    mid = (a[0][0] + b[0][0]) / 2
    dep = lambda side, lim, up: sum(p * s * k for p, s in side if (p <= mid * (1 + lim) if up else p >= mid * (1 - lim)))
    return (mid, dep(a, 0.02, True), dep(a, 0.05, True), dep(b, 0.02, False), dep(b, 0.05, False), (a[0][0] - b[0][0]) / mid)

def dump(c, now, kind):
    rows = [x for x in H[c] if x[0] <= now]
    if len(rows) < 60: return
    xpaper.q("INSERT INTO book_ev(id, c, t, kind, js) VALUES (%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING",
             (f"{kind}:{c}:{int(now)}", c, int(now), kind, json.dumps([[int(x[0])] + [round(v, 6) for v in x[1:]] for x in rows])))
    ST["ev" if kind == "памп" else "ctl"] += 1

def step():
    now = time.time()
    tk = S.get(f"{API}/tickers", timeout=30).json()
    uni = [t["contract"][:-5] for t in tk if t.get("contract", "").endswith("_USDT")
           and VMIN <= float(t.get("volume_24h_quote") or 0) <= VMAX]
    m = mult()
    for c in uni:
        k = m.get(c)
        if not k: continue
        try:
            x = snap(c, k)
        except Exception:
            continue
        if not x: continue
        b = H[c]; b.append((now,) + x)
        while b and now - b[0][0] > 3 * 3600 + 300: b.popleft()
        hour = [y[1] for y in b if now - y[0] <= 3600]
        if len(hour) >= 20 and x[0] >= min(hour) * 1.10 and now - ST["cool"].get(c, 0) > 6 * 3600:
            ST["cool"][c] = now
            t0 = next(y[0] for y in b if now - y[0] <= 3600 and y[1] == min(hour))   # начало роста — минимум часа
            dump(c, t0, "памп")
        time.sleep(0.05)
    ST["n"] += 1
    if now - ST["last_ctl"] >= 600:
        ST["last_ctl"] = now
        cand = [c for c in uni if len(H[c]) >= 80 and now - ST["cool"].get(c, 0) > 6 * 3600]
        for c in random.sample(cand, min(2, len(cand))):
            dump(c, now, "контроль")

def feats(js, t):
    """Признаки за 30 и 5 мин до момента t против базы (3 ч … 1 ч до t)."""
    base = [r for r in js if t - 3 * 3600 <= r[0] <= t - 3600]
    if len(base) < 15: return None
    med = lambda i: st.median([r[i] for r in base]) or 1e-9
    r30 = max((r for r in js if r[0] <= t - 1800), key=lambda r: r[0], default=None)
    r5 = max((r for r in js if r[0] <= t - 300), key=lambda r: r[0], default=None)
    out = {"провал": round(r5[1] / r30[1] - 1, 4) if r30 and r5 and r30[1] else 0}
    for lab, dt_ in (("за30", 1800), ("за5", 300)):
        r = max((r for r in js if r[0] <= t - dt_), key=lambda r: r[0], default=None)
        if not r: return None
        out[lab] = {"продажи2_к_базе": round(r[2] / med(2), 2), "продажи5_к_базе": round(r[3] / med(3), 2),
                    "покупки2_к_продажам2": round(r[4] / max(r[2], 1e-9), 2), "спред_к_базе": round(r[6] / med(6), 2)}
    return out

def t_min(js, t):
    """Момент минимума цены за последний час до t — у пампа так выбрано начало роста; для контроля берём так же (05.12)."""
    hr = [r for r in js if t - 3600 <= r[0] <= t]
    return min(hr, key=lambda r: r[1])[0] if hr else None

def report():
    rows = xpaper.q("SELECT kind, c, t, js FROM book_ev ORDER BY t", fetch=True) or []
    by = {"памп": [], "контроль": [], "контроль_у_минимума": []}
    for kind, c, t, js in rows:
        js = json.loads(js)
        f = feats(js, t)
        if f: by.setdefault(kind, []).append(f)
        if kind == "контроль":
            tm = t_min(js, t)
            g = feats(js, tm) if tm else None
            if g: by["контроль_у_минимума"].append(g)
    out = {"пампов": len(by["памп"]), "контроль": len(by["контроль"]), "контроль_у_минимума": len(by["контроль_у_минимума"])}
    for lab in ("за30", "за5"):
        for key in ("продажи2_к_базе", "продажи5_к_базе", "покупки2_к_продажам2", "спред_к_базе"):
            p = [f[lab][key] for f in by["памп"]]; q = [f[lab][key] for f in by["контроль"]]; m = [f[lab][key] for f in by["контроль_у_минимума"]]
            if p and q:
                out[f"{lab} · {key}"] = {"медиана_пампы": round(st.median(p), 2), "медиана_контроль": round(st.median(q), 2),
                                         "медиана_контроль_у_минимума": round(st.median(m), 2) if m else None}
    # простое правило: продажи в пределах 2% упали ≥ 30% к базе за 30 мин до старта — какая доля пампов и контроля
    for lab in ("за30", "за5"):
        p = by["памп"]; q = by["контроль"]
        if p and q:
            hp = sum(f[lab]["продажи2_к_базе"] <= 0.7 for f in p) / len(p); hq = sum(f[lab]["продажи2_к_базе"] <= 0.7 for f in q) / len(q)
            m = by["контроль_у_минимума"]; hm = sum(f[lab]["продажи2_к_базе"] <= 0.7 for f in m) / len(m) if m else None
            out[f"{lab} · продажи2 упали ≥30%"] = {"доля_пампов_%": round(hp * 100), "доля_контроля_%": round(hq * 100),
                                                    "доля_контроля_у_минимума_%": round(hm * 100) if hm is not None else None}
    # 05.12: в день обвала почти все «пампы» были отскоком после провала −9%. Делю: «чистый памп» (провал за 25 мин до начала > −3%)
    # против контроля у минимума с таким же малым провалом; «отскок» — против контроля с провалом ≤ −3%.
    for nm, f in (("чистый памп", lambda x: x["провал"] > -0.03), ("отскок", lambda x: x["провал"] <= -0.03)):
        p = [x for x in by["памп"] if f(x)]; m = [x for x in by["контроль_у_минимума"] if f(x)]
        if p and m:
            out[f"за5 · {nm}: продажи2 упали ≥30%"] = {"пампов": len(p), "доля_пампов_%": round(100 * sum(x["за5"]["продажи2_к_базе"] <= 0.7 for x in p) / len(p)),
                                                     "контроль": len(m), "доля_контроля_%": round(100 * sum(x["за5"]["продажи2_к_базе"] <= 0.7 for x in m) / len(m))}
    return out

def ratio_now(c):
    """Продажи в пределах 2% сейчас к медиане за 3…1 ч назад (None, если истории мало). Только чтение памяти."""
    b = list(H.get(c) or [])
    if not b: return None
    now = b[-1][0]; base = [r[2] for r in b if now - 3 * 3600 <= r[0] <= now - 3600]
    if len(base) < 15: return None
    m = st.median(base) or 1e-9
    return round(b[-1][2] / m, 2)

def loop():
    time.sleep(240)
    while True:
        try:
            init(); break
        except Exception:
            log.exception("xbook init"); time.sleep(60)
    while True:
        t0 = time.time()
        try:
            with LOCK: step()
            ST["err"] = None
        except Exception as e:
            ST["err"] = str(e)[:150]; log.exception("xbook")
        time.sleep(max(10, EVERY - (time.time() - t0)))

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/book")
def book_page():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "проходов": ST["n"], "монет_в_памяти": len(H), "ошибка": ST["err"], "сравнение": report()})

@mm.app.route("/book/raw")
def book_raw():
    """Сырые окна стакана для разбора вне сервера (последние n, по умолчанию 300)."""
    if not ok(): return "forbidden", 403
    n = max(10, min(1000, int(request.args.get("n", "300"))))
    rows = xpaper.q("SELECT kind, c, t, js FROM book_ev ORDER BY t DESC LIMIT %s", (n,), fetch=True) or []
    return jsonify([[k, c, int(t), json.loads(js)] for k, c, t, js in rows])

@mm.app.route("/book/brief")
def book_brief():
    if not ok(): return "forbidden", 403
    r = report()
    t = (f"{VERSION}: проходов {ST['n']}, монет {len(H)}, в базе пампов {r.get('пампов', 0)}, контроля {r.get('контроль', 0)}"
         + (f", ошибка: {ST['err']}" if ST["err"] else ""))
    for k, v in r.items():
        if isinstance(v, dict): t += f"\n{k}: {v}"
    return t, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
