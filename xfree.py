# xfree.py — МОДЕЛИСТ В «СВОБОДНОМ ПЛАВАНИИ» (06.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Раз в час — все ликвидные перпы Gate (оборот за сутки ≥ $0,3M, как на истории): для каждой монеты вероятность
#   БОЛЬШОГО ХОДА за 24 ч: «вырастет на 10%+ (касание)» и «упадёт на 10%+ (касание)» от открытия следующего часа.
#   Модель (журнал, блок F): логистическая регрессия по 16 признакам цены, объёма и рынка в корзинах (подбор 10.2025–04.2026,
#   проверка 05–12.2026, 390 тыс. монето-часов): навык по Брайеру +0,15 (рост) и +0,18 (падение) в обеих половинах проверки,
#   калибровка ровная («60%» сбывается в ~62%). НАПРАВЛЕНИЕ модель различает слабо: AUC 0,55–0,57, торговля по перекосу
#   после издержек ❌. Поэтому прогноз — «где будет большой ход», а куда — смотреть на обе вероятности и на ИИ-проверку.
#   Лучшие прогнозы идут в журнал xmodel (категория «свободное», сверка по максимуму/минимуму свечей за 24 ч) и как
#   🔮 в Telegram (≤ XFR_TG в сутки). По каждой такой монете ИИ с поиском в интернете ищет причину (разлок, листинг,
#   делистинг, фонды, взлом, ETF) и пишет свой прогноз — он проверяется только вперёд.
#   Флаги: XFR_ON, XFR_TOP (5 лучших на цель в час в журнал), XFR_MIN (0,5), XFR_TG (4), XFR_TG_MIN (0,6),
#   XFR_AI (1), XFR_AI_DAY (6). Страница: /model/free (?t=STATS_TOKEN).
import os, re, time, json, math, random, threading, logging, datetime as dt
from array import array
from zoneinfo import ZoneInfo
import requests
from flask import jsonify, request
import mm_scanner as mm

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xfree v1.2 · 06.12"
ON = env("XFR_ON", "1") == "1"
TOP = int(env("XFR_TOP", "5")); PMIN = float(env("XFR_MIN", "0.5"))
TG_N = int(env("XFR_TG", "4")); TG_MIN = float(env("XFR_TG_MIN", "0.6"))
AI_ON = env("XFR_AI", "0") == "1"   # (v1.2) по умолчанию без ИИ — причины из анонсов бирж и DefiLlama; AI_DAY = int(env("XFR_AI_DAY", "6"))
AI_KEY = env("ANTHROPIC_API_KEY") or env("XEV_AI_KEY")
AI_MODEL = env("XFR_AI_MODEL", "claude-sonnet-5-5")
VMIN = 3e5; HIST = 721; KEEP = 730
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
FR = ZoneInfo("Europe/Berlin")
log = logging.getLogger("xfree")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
MODEL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "xfree_model.json")))
LAST_VOL = {}
CACHE = {}                    # монета → {"t","o","h","l","c","v"}: часовые свечи Gate (array), последние KEEP закрытых
L = {"last": [], "t": 0, "sent": {}, "ai_day": {}, "cool": {}, "err": None, "stat": {}}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return dt.datetime.fromtimestamp(t, FR).strftime(f)

# ───────────── свечи ─────────────
def fetch(coin, limit):
    r = S.get(f"{GATE}/candlesticks", params={"contract": f"{coin}_USDT", "interval": "1h", "limit": limit}, timeout=20).json()
    if not isinstance(r, list): return []
    now_h = int(time.time()) // 3600 * 3600
    return sorted((int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0))
                  for x in r if int(x["t"]) < now_h)

def merge(coin, rows):
    d = CACHE.get(coin)
    if d is None:
        d = {k: array("d") for k in "ohlcv"}; d["t"] = array("q"); CACHE[coin] = d
    last = d["t"][-1] if len(d["t"]) else 0
    for t, o, h, l, c, v in rows:
        if t <= last: continue
        if last and t - last > 3600:
            gap = (t - last) // 3600 - 1
            if gap <= 6 and len(d["c"]):                   # (14.12) короткая дыра Gate (обслуживание) — плоские свечи без оборота,
                pc = d["c"][-1]                            # а не сброс истории: из-за сброса крупные монеты (XRP) выпадали из расчёта
                for k in range(1, gap + 1):
                    d["t"].append(last + 3600 * k); d["o"].append(pc); d["h"].append(pc); d["l"].append(pc); d["c"].append(pc); d["v"].append(0.0)
            else:                                          # длинная дыра — начинаем заново
                for k in "tohlcv": del d[k][:]
        d["t"].append(t); d["o"].append(o); d["h"].append(h); d["l"].append(l); d["c"].append(c); d["v"].append(v); last = t
    if len(d["t"]) > KEEP:
        cut = len(d["t"]) - KEEP
        for k in "tohlcv": del d[k][:cut]

def refresh():
    tk = S.get(f"{GATE}/tickers", timeout=20).json()
    vol = {t["contract"][:-5]: float(t.get("volume_24h_quote") or 0) for t in tk if t["contract"].endswith("_USDT")}
    global LAST_VOL
    LAST_VOL = vol                                         # (14.12) для охвата ядра xcore
    want = {c for c, v in vol.items() if v >= VMIN} | {"BTC"}
    for c in list(CACHE):
        if c not in want and vol.get(c, 0) < VMIN / 3: CACHE.pop(c, None)
    now_h = int(time.time()) // 3600 * 3600; n_full = 0
    for c in sorted(want):
        d = CACHE.get(c)
        try:
            if d is None or len(d["t"]) < HIST or now_h - d["t"][-1] > 4 * 3600:
                if d is not None:
                    for k in "tohlcv": del d[k][:]
                merge(c, fetch(c, KEEP + 2)); n_full += 1
            elif now_h - d["t"][-1] > 3600:
                merge(c, fetch(c, 5))
        except Exception:
            pass
        time.sleep(0.12 if n_full else 0.05)
    return vol

def closes(c, n):
    """Для xregime: последние n закрытых цен из кеша (если свежий)."""
    d = CACHE.get(c)
    if not d or len(d["c"]) < n or int(time.time()) // 3600 * 3600 - d["t"][-1] > 3600: return None
    return list(d["c"][-n:])

def hilo(coin, t0, h):
    """Касания за h часов от открытия часа t0: (вход, максимум/вход−1, минимум/вход−1) или None, если свечей ещё нет."""
    d = CACHE.get(coin)
    rows = None
    if d and len(d["t"]) and d["t"][0] <= t0 and d["t"][-1] >= t0 + (h - 1) * 3600:
        i = list(d["t"]).index(t0) if t0 in d["t"] else None
        if i is not None: rows = [(d["o"][j], d["h"][j], d["l"][j]) for j in range(i, i + h)]
    if rows is None:
        try:
            r = S.get(f"{GATE}/candlesticks", params={"contract": f"{coin}_USDT", "interval": "1h", "from": t0, "to": t0 + (h - 1) * 3600},
                      timeout=20).json()
            r = sorted((int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"])) for x in r if t0 <= int(x["t"]) <= t0 + (h - 1) * 3600)
            if len(r) < h: return None
            rows = [(o, hh, ll) for _, o, hh, ll in r]
        except Exception:
            return None
    e = rows[0][0]
    if e <= 0: return None
    return e, max(x[1] for x in rows) / e - 1, min(x[2] for x in rows) / e - 1

# ───────────── признаки (как на истории, fr1.py) ─────────────
def feats(c, mkt24, btc24):
    d = CACHE.get(c)
    if not d or len(d["c"]) < HIST: return None
    cl, h, l, v = d["c"], d["h"], d["l"], d["v"]; i = len(cl) - 1
    v24 = sum(v[i - 24:i])
    if v24 < VMIN: return None
    lg = lambda a, b: math.log(max(a, 1e-12) / max(b, 1e-12))
    r = [lg(cl[k], cl[k - 1]) for k in range(i - 167, i + 1)]
    w24 = r[-24:]
    sd = lambda x: math.sqrt(sum((y - sum(x) / len(x)) ** 2 for y in x) / len(x))
    v7l = [sum(v[k - 24:k]) for k in range(i - 167, i + 1, 24)]
    v7 = sum(v7l) / len(v7l)
    hi7, lo7, hi30 = max(h[i - 167:i + 1]), min(l[i - 167:i + 1]), max(h[i - 719:i + 1])
    r24 = lg(cl[i], cl[i - 24])
    x = [lg(cl[i], cl[i - 1]), lg(cl[i], cl[i - 4]), r24, lg(cl[i], cl[i - 72]), lg(cl[i], cl[i - 168]),
         sd(w24), sd(r), max(abs(y) for y in w24), math.log(v24 + 1), math.log((v24 + 1) / (v7 + 1)),
         (cl[i] - lo7) / (hi7 - lo7 + 1e-12), cl[i] / hi30 - 1, btc24, mkt24, r24 - mkt24, (h[i] - l[i]) / max(cl[i], 1e-12)]
    return x

def prob(x, tgt):
    m = MODEL[tgt]; z = m["b"]; k = 0
    for j, e in enumerate(MODEL["edges"]):
        b = 0
        while b < len(e) and x[j] >= e[b]: b += 1          # searchsorted(side="right")
        z += m["coef"][k + b]; k += len(e) + 1
    return 1 / (1 + math.exp(-z))

def drivers(x):
    n = dict(zip(MODEL["features"], x)); out = []
    if abs(n["r72"]) > 0.15: out.append(f"ход за 72 ч {math.expm1(n['r72']) * 100:+.0f}%")
    if abs(n["r24"]) > 0.08: out.append(f"за 24 ч {math.expm1(n['r24']) * 100:+.0f}%")
    if n["vratio"] > 0.7: out.append(f"оборот ×{math.exp(n['vratio']):.1f} к средней недели")
    out.append(f"волатильность {n['vol24'] * 100:.1f}%/ч")
    if n["dd30"] < -0.4: out.append(f"{n['dd30'] * 100:.0f}% от максимума 30 дн.")
    if n["pos7"] > 0.95: out.append("у максимума недели")
    elif n["pos7"] < 0.05: out.append("у минимума недели")
    return ", ".join(out[:4])

def scan():
    vol = refresh()
    now_h = int(time.time()) // 3600 * 3600
    r24 = []
    for c, d in CACHE.items():
        if len(d["c"]) >= 25 and d["t"][-1] >= now_h - 3600 and sum(d["v"][-25:-1]) >= VMIN:
            r24.append(d["c"][-1] / d["c"][-25] - 1)
    mkt24 = sum(r24) / len(r24) if len(r24) >= 30 else 0.0
    b = CACHE.get("BTC"); btc24 = math.log(b["c"][-1] / b["c"][-25]) if b and len(b["c"]) >= 25 else 0.0
    rows = []
    for c in list(CACHE):
        if c == "BTC" and vol.get(c, 0) < VMIN: continue
        d = CACHE[c]
        if not len(d["t"]) or d["t"][-1] < now_h - 3600: continue
        x = feats(c, mkt24, btc24)
        if x is None: continue
        rows.append({"coin": c, "up": round(prob(x, "up10"), 3), "dn": round(prob(x, "dn10"), 3), "why": drivers(x), "t_entry": d["t"][-1] + 3600})
    L["jcool"] = {k: v for k, v in L.get("jcool", {}).items() if time.time() - v < 26 * 3600}
    L["last"] = sorted(rows, key=lambda r: -max(r["up"], r["dn"])); L["t"] = int(time.time())
    L["stat"] = {"монет": len(rows), "в_кеше": len(CACHE), "рынок_24ч_%": round(mkt24 * 100, 2)}
    return rows

# ───────────── причины без ИИ (v1.2): анонсы бирж (xnews) и бесплатные данные DefiLlama ─────────────
LLAMA = {"t": 0, "sym": {}, "name": {}}
LLAMA_TVL = env("XFR_LLAMA_TVL", "1") == "1"     # список протоколов ~10 МБ, разбор ≈70 МБ памяти на секунды раз в 12 ч; 0 — выкл
BEAR = ("делистинг", "тег_мониторинга", "взлом", "разлок")
BULL = ("листинг",)

def llama_refresh():
    """Раз в 12 ч: протоколы DefiLlama → по тикеру крупнейший протокол (TVL и изменение за 1/7 дней), имя → тикер (для взломов)."""
    if not LLAMA_TVL or time.time() - LLAMA["t"] < 12 * 3600: return
    LLAMA["t"] = time.time()
    try:
        d = S.get("https://api.llama.fi/protocols", timeout=60).json()
        sym, name = {}, {}
        for p in d:
            s = str(p.get("symbol") or "").upper()
            if not s or s == "-" or s not in CACHE: continue
            tvl = p.get("tvl") or 0
            if tvl > (sym.get(s) or {}).get("tvl", 0):
                sym[s] = {"name": p.get("name"), "tvl": tvl, "d1": p.get("change_1d"), "d7": p.get("change_7d")}
            name[re.sub(r"[^a-z0-9]", "", str(p.get("name", "")).lower())] = s
        LLAMA["sym"], LLAMA["name"] = sym, name
        del d
    except Exception as e:
        L["llama_err"] = str(e)[:120]

def causes(coin):
    """Список (сторона, текст) из анонсов бирж и новостей за 72 ч и данных DefiLlama. Сторона: −1 медвежья, +1 бычья."""
    out = []
    try:
        import xnews
        now = time.time()
        for x in list(xnews.L.get("news", []))[-400:]:
            if now - x["seen"] > 72 * 3600: continue
            hit = coin in (x.get("coins") or [])
            if not hit and x.get("src") == "defillama" and x.get("proj"):
                hit = LLAMA["name"].get(re.sub(r"[^a-z0-9]", "", x["proj"].lower())) == coin
            if not hit: continue
            side = -1 if x.get("cat") in BEAR else 1 if (x.get("cat") in BULL or (x.get("dir") or 0) > 0) else (x.get("dir") or 0)
            if side: out.append((side, f"{x['cat']} ({x['src']}, {lt(x['seen'])}): {x['title'][:90]}"))
    except Exception:
        pass
    p = LLAMA["sym"].get(coin)
    if p and p.get("d7") is not None and p["tvl"] >= 1e6:
        if p["d7"] <= -20: out.append((-1, f"TVL {p['name']} {p['d7']:+.0f}% за 7 дн. (DefiLlama, ${p['tvl'] / 1e6:.0f}M)"))
        elif p["d7"] >= 20: out.append((1, f"TVL {p['name']} {p['d7']:+.0f}% за 7 дн. (DefiLlama, ${p['tvl'] / 1e6:.0f}M)"))
    return out

RULE_SHIFT = 0.10        # правило зафиксировано 06.12: есть причина — вероятность хода в её сторону +0,10 к модели

def rule_journal(rows):
    """Причины → прогноз отдельной категорией «свободное-правила» (источник «правила»): модель ± сдвиг в сторону причины."""
    try:
        import xmodel as M
    except Exception:
        return
    now = time.time(); jc = L.setdefault("jcool", {})
    for r in rows:
        if max(r["up"], r["dn"]) < 0.3: continue
        cs = causes(r["coin"])
        if not cs: continue
        side = 1 if sum(s for s, _ in cs) > 0 else -1 if sum(s for s, _ in cs) < 0 else 0
        if not side: continue
        kind = "hit_up" if side > 0 else "hit_dn"; key = f"п|{r['coin']}|{kind}"
        if now - jc.get(key, 0) < 24 * 3600: continue
        jc[key] = int(now); r["causes"] = [t for _, t in cs][:3]
        p = min(0.95, (r["up"] if side > 0 else r["dn"]) + RULE_SHIFT)
        with M.LOCK:
            M.add_fc(r["coin"], kind, 0.10, 24, p, "свободное-правила", "правила", "; ".join(r["causes"])[:300],
                     "причина не подтверждается ценой за 24 ч", hist="модель xfree + сдвиг 0,10 в сторону причины (правило 06.12)",
                     clim=MODEL["up10" if side > 0 else "dn10"]["clim"], t_start=r["t_entry"], alert=False)

# ───────────── журнал, алерты, ИИ ─────────────
def journal(rows):
    try:
        import xmodel as M
    except Exception:
        return
    clim = {"up": MODEL["up10"]["clim"], "dn": MODEL["dn10"]["clim"]}
    with M.LOCK:
        for side, kind in (("up", "hit_up"), ("dn", "hit_dn")):
            now = time.time(); jc = L.setdefault("jcool", {})
            fresh = lambda r, cat: now - jc.get(f"{cat}|{r['coin']}|{kind}", 0) >= 24 * 3600
            top = [r for r in sorted(rows, key=lambda r: -r[side]) if r[side] >= PMIN and fresh(r, "с")][:TOP]
            for r in top:
                jc[f"с|{r['coin']}|{kind}"] = int(now)
                M.add_fc(r["coin"], kind, 0.10, 24, r[side], "свободное", "модель", f"большой ход по графику: {r['why']}",
                         "за 24 ч цена не выходит из ±10%", hist=f"калибровка на 2026: прогноз {r[side] * 100:.0f}% ≈ факт",
                         clim=clim[side], t_start=r["t_entry"], alert=False, extra={"p_up": r["up"], "p_dn": r["dn"]})
            pool = [r for r in rows if fresh(r, "к")]
            for r in random.sample(pool, min(3, len(pool))):          # контрольная выборка — для честной калибровки по всем монетам
                jc[f"к|{r['coin']}|{kind}"] = int(now)
                M.add_fc(r["coin"], kind, 0.10, 24, r[side], "свободное-контроль", "модель", "контроль калибровки", "—",
                         clim=clim[side], t_start=r["t_entry"], alert=False)

def ai_catalyst(r):
    day = time.strftime("%Y-%m-%d")
    if not (AI_ON and AI_KEY) or L["ai_day"].get(day, 0) >= AI_DAY: return None
    L["ai_day"] = {day: L["ai_day"].get(day, 0) + 1}
    prompt = (f"Current time (UTC): {time.strftime('%Y-%m-%d %H:%M', time.gmtime())}. Crypto token {r['coin']} (perpetual on Gate). "
              f"Our statistical model expects a BIG move within 24h: P(touch +10%) = {r['up']:.0%}, P(touch −10%) = {r['dn']:.0%}. "
              f"Chart drivers: {r['why']}.\nSearch the web for catalysts from the last 72 hours and the next 7 days: token unlocks "
              "(size vs circulating supply and vs daily volume), exchange listings/delistings/monitoring tags, fund or treasury buying/selling, "
              "hacks, ETF filings, team/foundation news, airdrops, burns/buybacks. Think about who is FORCED to buy or sell and how big "
              "that is relative to daily turnover, and what is already priced in.\nFinish with ONE line of JSON: {\"p_up\": 0..1, \"p_dn\": 0..1 "
              "(probabilities of touching +10% / −10% in 24h; stay close to the model unless you found a concrete catalyst), "
              "\"catalyst\": \"<Russian, ≤200 chars, with dates>\", \"falsify\": \"<Russian, ≤120 chars>\"}")
    body = {"model": AI_MODEL, "max_tokens": 6000, "messages": [{"role": "user", "content": prompt}],
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]}
    try:
        d = requests.post("https://api.anthropic.com/v1/messages", json=body, timeout=240,
                          headers={"x-api-key": AI_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}).json()
        if isinstance(d, dict) and d.get("error"):
            import xmodel; xmodel.ai_error(L, "xfree", d["error"]); return None
        txt = "\n".join(b.get("text", "") for b in d.get("content") or [] if b.get("type") == "text")
        js = re.findall(r"\{[^{}]*\"p_up\"[^{}]*\}", txt)
        return json.loads(js[-1]) if js else None
    except Exception as e:
        L["ai_err"] = str(e)[:150]; return None

def alerts(rows):
    day = lt(time.time(), "%Y-%m-%d")
    if L["sent"].get("day") != day: L["sent"] = {"day": day, "n": 0}
    now = time.time()
    for r in rows:
        if L["sent"]["n"] >= TG_N: break
        p = max(r["up"], r["dn"])
        if p < TG_MIN or now - L["cool"].get(r["coin"], 0) < 24 * 3600: continue
        L["cool"][r["coin"]] = int(now); L["sent"]["n"] += 1
        ai = ai_catalyst(r) if (AI_ON and AI_KEY) else None
        cs = causes(r["coin"])
        txt = (f"🔮 ПРОГНОЗ · свободное плавание · {r['coin']}: большой ход за 24 ч\n"
               f"Коснётся +10% — {r['up'] * 100:.0f}%, коснётся −10% — {r['dn'] * 100:.0f}% (у случайной монеты {MODEL['up10']['clim'] * 100:.0f}% и {MODEL['dn10']['clim'] * 100:.0f}%)."
               f" ✅ размах проверен на истории; направление модель различает слабо.\nПо графику: {r['why']}.")
        if ai:
            try:
                import xmodel as M
                with M.LOCK:
                    for side, kind in (("p_up", "hit_up"), ("p_dn", "hit_dn")):
                        M.add_fc(r["coin"], kind, 0.10, 24, float(ai[side]), "свободное", "ИИ+поиск", str(ai.get("catalyst", "")),
                                 str(ai.get("falsify", "")), clim=MODEL["up10" if side == "p_up" else "dn10"]["clim"],
                                 t_start=r["t_entry"], alert=False)
            except Exception:
                pass
            txt += (f"\nИИ с поиском (🧪 проверяется вперёд): +10% — {float(ai['p_up']) * 100:.0f}%, −10% — {float(ai['p_dn']) * 100:.0f}%. "
                    f"Причина: {ai.get('catalyst', '—')}\nОпровергнет: {ai.get('falsify', '—')}")
        if not ai:
            txt += ("\nПричины (анонсы бирж и DefiLlama, 🧪 правило проверяется вперёд): " + " | ".join(t for _, t in cs[:3])
                    if cs else "\nПричин в анонсах бирж, новостях и DefiLlama за 72 ч не найдено — ход только по графику.")
        txt += f"\nСверка: {lt(r['t_entry'] + 24 * 3600)} Франкфурт. Система: ничего не торгует."
        try: mm.tg(txt)
        except Exception: log.exception("xfree tg")

def loop():
    time.sleep(240)
    while True:
        try:
            now = time.time()
            if now - L["t"] >= 3600 - 60 and time.gmtime(now).tm_min >= 2:
                with LOCK:
                    rows = scan()
                journal(rows)
                try:
                    llama_refresh(); rule_journal(L["last"])
                except Exception as e:
                    L["rule_err"] = str(e)[:120]
                alerts(L["last"])
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xfree")
        time.sleep(60)

@mm.app.route("/model/free")
def free_page():
    if request.args.get("t") != mm.STATS_TOKEN: return "forbidden", 403
    n = int(request.args.get("n", 40))
    return jsonify({"версия": VERSION, "посчитано": lt(L["t"]) if L["t"] else None, "итог": L["stat"],
                    "модель": {"рост_навык": MODEL["up10"]["skill"], "падение_навык": MODEL["dn10"]["skill"],
                               "калибровка_рост": MODEL["up10"]["cal"], "калибровка_падение": MODEL["dn10"]["cal"]},
                    "топ": L["last"][:n], "ошибка": L["err"], "ии_ошибка": L.get("ai_err"),
                    "причины": "ИИ с поиском" if (AI_ON and AI_KEY) else "правила: анонсы бирж + DefiLlama (XFR_AI=0)",
                    "defillama_протоколов": len(LLAMA["sym"]), "ошибка_правил": L.get("rule_err") or L.get("llama_err")})

if ON:
    threading.Thread(target=loop, daemon=True).start()
