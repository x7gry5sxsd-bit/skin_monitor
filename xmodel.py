# xmodel.py — МОДЕЛИСТ-ПРОГНОЗИСТ (06.12). НИЧЕГО НЕ ТОРГУЕТ: прогнозы, журнал, сверка с ценой, обучение.
#
#   ФОРМА ПРОГНОЗА: «монета · направление · величина · горизонт · вероятность» + механизм, похожие случаи, что опровергнет.
#   Пример: «KAITO отстанет от рынка больше чем на 5% за 24 ч — 60%».
#
#   СЛОИ
#   1) Журнал: каждый прогноз пишется ДО исхода, сверяется с ценой Gate сам. Оценка — Брайер, сравнение с базовой
#      частотой (климатологией: как часто такое бывает у случайной монеты), калибровка по корзинам вероятности.
#   2) Событие → структура: тип, монета, время, когда увидели, ход до события (24 ч), фандинг, режим рынка.
#   3) Библиотека базовых частот (LIB, история 2023–2026, журнал блок M): с неё начинается любой прогноз.
#   4) Механизм — у каждого типа: кто вынужден покупать или продавать.
#   5) «Уже в цене» (ход до события, фандинг, режим) — пока ТОЛЬКО записывается: на истории мало событий, поправка
#      включится, когда журнал покажет, что она улучшает Брайер.
#   6) ИИ-аналитик (ANTHROPIC_API_KEY): по сильной новости xnews пишет гипотезу в той же форме. ИИ помнит исходы прошлого,
#      поэтому проверяется ТОЛЬКО вперёд, через этот журнал. Цифры базовых частот ему даём, цену после новости — нет.
#   7) Плановые события (ФРС, CPI, NFP): прогноз размаха и направления BTC из библиотеки + цены Polymarket (из xnews).
#   8) Обучение: раз в неделю точность по категориям и калибровка; категория с ≥30 прогнозами и навыком ≤ 0 — «выкл»
#      (её прогнозы пишутся, но не алертятся). Крупные промахи ИИ — короткий разбор причин (≤3 в сутки).
#   9) Торговли нет. Сделка возможна только по категории с доказанной точностью и после «да» пользователя.
#
#   Источники событий: xnews (анонсы Binance и OKX, сильные новости, календарь), xupbit (сигналы корейского пампа).
#   Алерты: 🔮 ПРОГНОЗ (не больше XMD_TG_MAX в сутки, только категории не «выкл»), 📅 СОБЫТИЕ (сценарии, за сутки),
#   еженедельный отчёт (понедельник, XMD_WEEK_H по Франкфурту). XMD_TG=0 — без Telegram, XMD_ON=0 — выкл.
#   Страницы (?t=STATS_TOKEN): /model, /model/brief, /model/lib.
import os, sys, re, time, json, hashlib, threading, logging, datetime as dt
from zoneinfo import ZoneInfo
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xmodel v1.4 · 06.12"
ON = env("XMD_ON", "1") == "1"
TG_ON = env("XMD_TG", "1") == "1"
TG_MAX = int(env("XMD_TG_MAX", "10"))
WEEK_H = int(env("XMD_WEEK_H", "9"))
AI_ON = env("XMD_AI", "0") == "1"                 # (v1.2) ИИ выключен по умолчанию: гипотезы по новостям — правилами (RULES)
AI_KEY = env("ANTHROPIC_API_KEY") or env("XEV_AI_KEY")
AI_MODEL = env("XMD_AI_MODEL", "claude-sonnet-5-5")
AI_DAY = int(env("XMD_AI_DAY", "30"))
AI_MIN_STRENGTH = float(env("XMD_AI_MIN", "3"))
FR = ZoneInfo("Europe/Berlin")
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xmodel")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
L = {"fc": [], "done_by": {}, "seen": [], "sent": {}, "ai_day": {}, "off": []}
CAP = {"свободное": 800, "свободное-контроль": 400}         # (v1.1) у каждой категории свой хвост в памяти — свободное плавание не вытесняет события и ИИ
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return dt.datetime.fromtimestamp(t, FR).strftime(f)

def say(text):
    if TG_ON:
        try: mm.tg(text)
        except Exception: log.exception("xmodel tg")

# ───────────── библиотека базовых частот (журнал, блоки H, N, M) ─────────────
# kind: lt — доход монеты сверх рынка ниже −thr; gt — выше +thr; abs — |доход BTC| выше thr; up — BTC выше 0.
# clim — та же цель у случайной монеты/часа (база для навыка). ok — проверено вне подбора и n ≥ 20.
LIB = {
    "делистинг_binance": dict(kind="lt", thr=0.0, h=4, p=0.79, clim=0.50, n=52, ok=True,
        hist="H11: перп Gate после анонса делистинга Binance, 4 ч: −7,4% к цене входа, 79% сделок в плюсе у шорта, t=4,9; независимая выборка (54) то же",
        mech="держатели на Binance вынуждены продать до даты делистинга, а перп Gate живёт ещё недели",
        falsify="за первые 15 мин после анонса цена не ниже цены анонса, объём покупок растёт"),
    "тег_мониторинга": dict(kind="lt", thr=0.0, h=4, p=0.57, clim=0.50, n=7, ok=False,
        hist="H13: спот Binance, 150 монет 2023–2026, шорт через 2 мин → +6,5% за 4 ч (t=7,3); на перпах Gate с историей — 7 случаев, 57% вниз",
        mech="тег — шаг к делистингу: фонды и маркетмейкеры сокращают позиции заранее",
        falsify="монета выросла в первый час после анонса — рынок уже не верит в делистинг"),
    "памп_корея": dict(kind="lt", thr=0.05, h=24, p=0.60, clim=0.123, n=148, ok=True, skill=0.44,
        hist="сигналы корейского пампа 07–11.2026 (148): отстала от рынка >5% за 24 ч в 60% случаев (у случайной монеты 12%); навык по Брайеру на второй половине +0,44",
        mech="корейская розница переплачивает на Upbit/Bithumb; премия схлопывается, перп Gate догоняет вниз",
        falsify="премия Кореи к Gate держится больше 2 ч или фандинг Gate ниже −2%/сутки (толпа уже в шорте)"),
    "листинг_okx": dict(kind="lt", thr=0.05, h=24, p=0.57, clim=0.123, n=14, ok=False,
        hist="анонсы листинга OKX → перп Gate (14 с историей): отстала >5% за 24 ч в 57%; шорт 24 ч +5,05% сверх рынка на 18 сделках (N6)",
        mech="анонс листинга покупают заранее и сразу; после анонса покупателей больше нет, ранние держатели фиксируют",
        falsify="монета растёт после начала торгов на OKX"),
    "листинг_спот_binance": dict(kind="lt", thr=0.05, h=72, p=0.59, clim=0.236, n=22, ok=False,
        hist="листинги спота Binance → перп Gate (22): отстала >5% за 72 ч в 59% (у случайной 24%); средняя −6,9% сверх рынка",
        mech="ажиотажный спрос в первые минуты, потом разблокировки аирдропов и продажи ранних держателей",
        falsify="через 24 ч монета выше цены анонса"),
    "фьючерс_binance": dict(kind="lt", thr=0.05, h=24, p=0.53, clim=0.123, n=19, ok=False,
        hist="запуск перпа на Binance → перп Gate (19): отстала >5% за 24 ч в 53% (у случайной 12%); медиана −10,6% сверх рынка",
        mech="перп на Binance даёт крупным держателям хедж и шорт — продавцы получают инструмент",
        falsify="фандинг Binance по монете сильно отрицательный (толпа в шорте → сквиз)"),
    "ФРС": dict(kind="abs", thr=0.01, h=1, p=0.32, clim=0.077, n=31, ok=True, coin="BTC",
        hist="решения ФРС 2023–2026 (31): |ход BTC| за первый час >1% в 32% случаев; размах ×2,3 к обычному часу (t=3,8); направление за 24 ч — вверх в 52%",
        mech="переоценка ставок: фонды и алгоритмы перекладываются за минуты", falsify="Polymarket даёт исходу >95% — сюрприза нет, размах меньше"),
    "CPI": dict(kind="abs", thr=0.01, h=1, p=0.36, clim=0.047, n=45, ok=True, coin="BTC",
        hist="CPI 2023–2026 (45): |ход BTC| за первый час >1% в 36%; размах ×2,6 (t=3,9); направление за 24 ч — вверх в 59% (незначимо)",
        mech="инфляция меняет ожидания по ставке ФРС", falsify="—"),
    "NFP": dict(kind="abs", thr=0.01, h=1, p=0.17, clim=0.039, n=46, ok=True, coin="BTC",
        hist="рынок труда 2023–2026 (46): |ход BTC| за первый час >1% в 17%; размах ×2,0 (t=2,9); направление — 53% вверх",
        mech="занятость меняет ожидания по ставке", falsify="—"),
}
CLIM = {("lt", 0.05, 4): 0.034, ("lt", 0.05, 24): 0.123, ("lt", 0.05, 72): 0.236,
        ("gt", 0.05, 4): 0.037, ("gt", 0.05, 24): 0.113, ("gt", 0.05, 72): 0.165}

# ───────────── цены ─────────────
def tickers():
    tk = S.get(f"{GATE}/tickers", timeout=20).json()
    px = {}; vol = {}
    for t in tk:
        if not t["contract"].endswith("_USDT"): continue
        c = t["contract"][:-5]
        try:
            if float(t.get("last") or 0) > 0:
                px[c] = float(t["last"]); vol[c] = float(t.get("volume_24h_quote") or 0)
                if t.get("funding_rate") is not None: FUND[c] = float(t["funding_rate"])
        except Exception: pass
    return px, vol

FUND = {}
BASKET_N = 30

def basket(px, vol):
    return {c: px[c] for c in sorted(vol, key=lambda k: -vol[k])[:BASKET_N] if c in px}

def pre24(coin):
    try:
        now = int(time.time()) // 3600 * 3600
        r = S.get(f"{GATE}/candlesticks", params={"contract": f"{coin}_USDT", "interval": "1h", "from": now - 25 * 3600, "to": now}, timeout=15).json()
        c = [float(x["c"]) for x in r if int(x["t"]) < now]
        return round(c[-1] / c[0] - 1, 4) if len(c) >= 20 else None
    except Exception:
        return None

# ───────────── журнал ─────────────
def add_fc(coin, kind, thr, h, p, cat, src, mech, falsify, hist="", clim=None, t_start=None, extra=None, alert=True):
    now = int(time.time())
    key = f"{coin}|{cat}|{src}|{kind}|{(t_start or now) // 3600}"
    if key in L["seen"]: return None
    L["seen"] = (L["seen"] + [key])[-3000:]
    f = {"id": key, "coin": coin, "kind": kind, "thr": thr, "h": h, "p": round(min(0.99, max(0.01, p)), 3), "cat": cat, "src": src,
         "mech": mech[:300], "falsify": falsify[:200], "hist": hist[:300], "clim": clim if clim is not None else CLIM.get((kind, thr, h), 0.5),
         "t": now, "t_start": t_start or now, "t_end": (t_start or now) + h * 3600}
    if extra: f.update(extra)
    if f["t_start"] <= now and kind not in ("hit_up", "hit_dn"): capture(f)
    if coin != "BTC" and f.get("pre24") is None and kind not in ("hit_up", "hit_dn"): f["pre24"] = pre24(coin)
    f["fund"] = FUND.get(coin); f["regime"] = regime()
    L["fc"].append(f)
    if alert: alert_fc(f)
    return f

def regime():
    try:
        import xregime
        return xregime.current().get("режим")
    except Exception:
        return None

PX = {"px": {}, "vol": {}}

def capture(f):
    px = PX["px"]
    if f["coin"] in px:
        f["p0"] = px[f["coin"]]; f["b0"] = basket(px, PX["vol"])

def text_fc(f):
    what = {"lt": f"отстанет от рынка больше чем на {f['thr'] * 100:g}%", "gt": f"обгонит рынок больше чем на {f['thr'] * 100:g}%",
            "abs": f"сдвинется больше чем на {f['thr'] * 100:g}% в любую сторону", "up": "вырастет",
            "down": "упадёт", "hit_up": f"коснётся +{f['thr'] * 100:g}% (вырастет)", "hit_dn": f"коснётся −{f['thr'] * 100:g}% (упадёт)"}[f["kind"]]
    if f["kind"] == "lt" and f["thr"] == 0: what = "отстанет от рынка"
    if f["kind"] == "gt" and f["thr"] == 0: what = "обгонит рынок"
    return f"{f['coin']} {what} за {f['h']} ч — {f['p'] * 100:.0f}%"

def live_on(coin):
    """(v1.4) Живые позиции модулей по монете — чтобы прогноз не писал «ничего не торгует», когда шорт уже открыт."""
    out = []
    for mod, name in (("xupbit", "корейский шорт"), ("xshortlive", "автошорт"), ("xbdl", "шорт на делистинге")):
        try:
            L2 = getattr(sys.modules.get(mod), "L", None) or {}
            pos = L2.get("pos") or {}
            if isinstance(pos, dict) and coin in pos and (pos[coin] or {}).get("mode") == "live":
                out.append(name)
            for p in (L2.get("open") or []):
                if isinstance(p, dict) and p.get("c") == coin and p.get("live"):
                    out.append(name)
        except Exception:
            pass
    return sorted(set(out))

def alert_fc(f):
    if f["cat"] in L.get("off", []): return
    day = lt(time.time(), "%Y-%m-%d")
    if L["sent"].get("day") != day: L["sent"]["day"] = day; L["sent"]["n"] = 0
    if L["sent"]["n"] >= TG_MAX: return
    L["sent"]["n"] += 1
    lib = LIB.get(f["cat"], {})
    tag = "✅ проверено на истории" if lib.get("ok") and f["src"] == "база" else ("⚠️ мало данных" if f["src"] == "база" else
           "🧪 правило, проверяется вперёд" if f["src"] == "правила" else "🧪 ИИ, проверяется вперёд")
    say(f"🔮 ПРОГНОЗ · {text_fc(f)} (у случайной монеты {f['clim'] * 100:.0f}%) · {tag}\n"
        f"Механизм: {f['mech']}\n" + (f"Похожие случаи: {f['hist']}\n" if f.get("hist") else "") +
        f"Опровергнет: {f['falsify']}\n"
        + (f"Уже в цене: ход за 24 ч {f['pre24'] * 100:+.1f}%" if f.get("pre24") is not None else "Уже в цене: —")
        + (f", фандинг {f['fund'] * 100:+.3f}%" if f.get("fund") is not None else "") + (f", режим {f['regime']}" if f.get("regime") else "")
        + f"\nСверка: {lt(f['t_end'])} Франкфурт. "
        + (f"Прогноз сам не торгует; по монете идёт живой {', '.join(live_on(f['coin']))}." if live_on(f["coin"])
           else "Система: по этому прогнозу ничего не торгует."))

def resolve(f, px):
    if "p0" not in f or f["coin"] not in px: return None
    r = px[f["coin"]] / f["p0"] - 1
    b = [px[c] / v - 1 for c, v in (f.get("b0") or {}).items() if c in px and v and c != f["coin"]]
    m = sum(b) / len(b) if b else 0
    ex = r - m
    y = {"lt": ex < -f["thr"], "gt": ex > f["thr"], "abs": abs(r) > f["thr"], "up": r > 0, "down": r < 0}[f["kind"]]
    f.update(r=round(r, 4), m=round(m, 4), ex=round(ex, 4), y=int(y), brier=round((f["p"] - y) ** 2, 4), brier_base=round((f["clim"] - y) ** 2, 4))
    return f

HIT = ("hit_up", "hit_dn")

def resolve_hit(f):
    """Касание ±thr за h часов по свечам Gate (xfree): нужен закрытый последний час окна."""
    try:
        import xfree
        r = xfree.hilo(f["coin"], f["t_start"], f["h"])
    except Exception:
        r = None
    if r is None: return None
    e, hi, lo = r
    y = hi >= f["thr"] if f["kind"] == "hit_up" else lo <= -f["thr"]
    f.update(p0=e, hi=round(hi, 4), lo=round(lo, 4), y=int(y), brier=round((f["p"] - y) ** 2, 4), brier_base=round((f["clim"] - y) ** 2, 4))
    return f

def step_journal(px):
    now = time.time(); keep = []
    for f in L["fc"]:
        if f["kind"] in HIT:
            if now >= f["t_end"] + 300:
                if resolve_hit(f) is not None: finish(f); review(f); continue
                if now > f["t_end"] + 12 * 3600: f["y"] = None; finish(f); continue
            keep.append(f); continue
        if "p0" not in f and now >= f["t_start"]:
            capture(f)
            if "p0" not in f and now > f["t_start"] + 3600: f["y"] = None; f["why_none"] = "нет цены"; finish(f); continue
        if now >= f["t_end"] and "p0" in f:
            if resolve(f, px) is not None:
                finish(f); review(f); continue
            if now > f["t_end"] + 6 * 3600: f["y"] = None; finish(f); continue
        keep.append(f)
    L["fc"] = keep

try:
    xpaper.q("CREATE TABLE IF NOT EXISTS model_fc(id TEXT PRIMARY KEY, cat TEXT, src TEXT, coin TEXT, t_start BIGINT, t_end BIGINT, "
             "p REAL, clim REAL, y INT, js TEXT)")                         # (v1.1) сверенные прогнозы — строками
except Exception:
    log.exception("xmodel table")

def finish(f):
    cat = f["cat"]; lst = L["done_by"].setdefault(cat, [])
    lst.append(f); del lst[:-CAP.get(cat, 300)]
    if f.get("y") is None: return
    try:
        xpaper.q("INSERT INTO model_fc VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING",
                 (f["id"], cat, f["src"], f["coin"], int(f["t_start"]), int(f["t_end"]), f["p"], f["clim"], f["y"], json.dumps(f, ensure_ascii=False)))
    except Exception:
        log.exception("xmodel row")

def done_all():
    return [f for v in L["done_by"].values() for f in v]

def db_rows(days=120):
    """Все сверенные прогнозы из таблицы (для недельного отчёта и автоотключения); при ошибке — то, что в памяти."""
    try:
        r = xpaper.q("SELECT cat, src, coin, t_start, t_end, p, clim, y FROM model_fc WHERE t_end > %s", (int(time.time()) - days * 86400,), fetch=True)
        return [{"cat": a, "src": b, "coin": c, "t_start": d, "t_end": e, "p": p, "clim": cl, "y": y,
                 "brier": (p - y) ** 2, "brier_base": (cl - y) ** 2} for a, b, c, d, e, p, cl, y in r]
    except Exception:
        return [f for f in done_all() if f.get("y") is not None]

def indep(rows):
    """Независимые случаи: не больше одного прогноза на категорию × источник × монету × сутки (первый)."""
    seen, out = set(), []
    for f in sorted(rows, key=lambda f: f["t_start"]):
        k = (f["cat"], f["src"], f["coin"], int(f["t_start"]) // 86400, f.get("kind"))
        if k in seen: continue
        seen.add(k); out.append(f)
    return out

def stats(rows=None):
    rows = indep([f for f in (rows if rows is not None else done_all()) if f.get("y") is not None])
    out = {}
    for f in rows:
        for key in (f"{f['cat']}·{f['src']}", f"все·{f['src']}", "все"):
            s = out.setdefault(key, {"n": 0, "сбылось": 0, "ср_вероятность": 0.0, "брайер": 0.0, "брайер_база": 0.0})
            s["n"] += 1; s["сбылось"] += f["y"]; s["ср_вероятность"] += f["p"]; s["брайер"] += f["brier"]; s["брайер_база"] += f["brier_base"]
    for s in out.values():
        n = s["n"]
        s["ср_вероятность"] = round(s["ср_вероятность"] / n, 3); s["частота"] = round(s["сбылось"] / n, 3)
        s["брайер"] = round(s["брайер"] / n, 4); s["брайер_база"] = round(s["брайер_база"] / n, 4)
        s["навык"] = round(1 - s["брайер"] / s["брайер_база"], 3) if s["брайер_база"] else None
        s["вывод"] = ("мало данных" if n < 30 else "лучше базы" if (s["навык"] or 0) > 0 else "не лучше базы → выкл")
    return out

def calibration(rows=None):
    rows = indep([f for f in (rows if rows is not None else done_all()) if f.get("y") is not None])
    bins = {}
    for f in rows:
        b = min(9, int(f["p"] * 10)); x = bins.setdefault(b, [0, 0])
        x[0] += 1; x[1] += f["y"]
    return {f"{b * 10}–{b * 10 + 10}%": {"n": n, "сбылось_%": round(k / n * 100)} for b, (n, k) in sorted(bins.items())}

def learn():
    """Категория с ≥30 прогнозами и навыком ≤ 0 → «выкл» (пишется, но не алертится)."""
    st = stats(db_rows()); off = []
    for k, s in st.items():
        if "·" in k and s["n"] >= 30 and (s["навык"] or 0) <= 0:
            off.append(k.split("·")[0])
    L["off"] = sorted(set(off))

# ───────────── ИИ-аналитик (только вперёд) ─────────────
def ai_call(prompt, max_tokens=700):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, json={
        "model": AI_MODEL, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]},
        headers={"x-api-key": AI_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}).json()
    if isinstance(r, dict) and r.get("error"):
        ai_error(L, "xmodel", r["error"]); raise RuntimeError(str(r["error"])[:150])
    return "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")

def ai_error(state, mod, err):
    """(v1.1) Ошибка API ИИ: пишем в ai_err и шлём алерт не чаще раза в сутки."""
    msg = (err.get("type", "") + ": " + err.get("message", "")) if isinstance(err, dict) else str(err)
    state["ai_err"] = {"t": int(time.time()), "ошибка": msg[:200]}
    day = time.strftime("%Y-%m-%d")
    if state.get("ai_err_alert") != day:
        state["ai_err_alert"] = day
        try: mm.tg(f"⚠️ ИИ · {mod}: ошибка API — {msg[:200]}. Прогнозы ИИ не пишутся, пока ошибка не уйдёт.")
        except Exception: pass

def ai_budget():
    day = time.strftime("%Y-%m-%d")
    if not (AI_ON and AI_KEY) or L["ai_day"].get(day, 0) >= AI_DAY: return False
    L["ai_day"] = {day: L["ai_day"].get(day, 0) + 1}; return True

def ai_hypothesis(x):
    coins = (x.get("ai") or {}).get("coins") or x.get("coins") or []
    coin = coins[0] if coins else "BTC"
    if coin not in PX["px"] or not ai_budget(): return
    libtxt = "\n".join(f"- {k}: {v['hist']}" for k, v in LIB.items())
    p24 = pre24(coin) if coin != "BTC" else None
    prompt = (
        "You are a crypto market analyst. Build ONE testable forecast from this news. Think about money flows: who is FORCED to buy "
        "or sell, how big that is versus the coin's daily turnover, what is already priced in, positioning (funding), second-order effects.\n"
        f"News (seen {lt(x['seen'])} Frankfurt time, source {x['src']}): {x['title'][:400]}\n"
        f"Coin: {coin}. Gate perp 24h turnover ≈ ${PX['vol'].get(coin, 0) / 1e6:.1f}M. Move in the 24h BEFORE the news vs nothing: "
        f"{'n/a' if p24 is None else f'{p24 * 100:+.1f}%'}. Funding now: {FUND.get(coin)}. Market regime: {regime()}.\n"
        f"Historical base rates from our own data (use them for numbers; do not invent numbers):\n{libtxt}\n"
        "Base rate for a random coin: underperform market by >5% in 24h ≈ 12%, outperform by >5% ≈ 11%; in 72h ≈ 24% and 17%.\n"
        "Return ONLY JSON: {\"coin\": ticker, \"kind\": \"lt\" (underperform market) | \"gt\" (outperform market), \"thr\": 0.05, "
        "\"h\": 4|24|72, \"p\": probability 0..1, \"mechanism\": Russian, ≤200 chars, \"similar\": Russian, ≤150 chars, "
        "\"falsify\": Russian, ≤150 chars — what observable fact would refute it}. If there is no real mechanism, give p close to the base rate.")
    try:
        t = ai_call(prompt)
        j = json.loads(re.search(r"\{.*\}", t, re.S).group(0))
        c = str(j.get("coin") or coin).upper()
        if c not in PX["px"]: c = coin
        kind = j.get("kind") if j.get("kind") in ("lt", "gt") else "lt"
        h = int(j.get("h", 24)) if int(j.get("h", 24)) in (4, 24, 72) else 24
        add_fc(c, kind, 0.05, h, float(j.get("p", 0.5)), f"новость:{x['cat']}", "ИИ", str(j.get("mechanism", "")),
               str(j.get("falsify", "")), hist=str(j.get("similar", "")), extra={"news": x["title"][:160], "pre24": p24},
               alert=float(j.get("p", 0.5)) >= 0.35)
    except Exception as e:
        if not isinstance(L.get("ai_err"), dict) or time.time() - L["ai_err"].get("t", 0) > 60: L["ai_err"] = {"t": int(time.time()), "ошибка": str(e)[:150]}

def review(f):
    """Разбор крупного промаха ИИ (≤3 в сутки): почему ошибся — для еженедельного отчёта."""
    if f["src"] != "ИИ" or abs(f["p"] - f["y"]) < 0.6: return
    day = time.strftime("%Y-%m-%d")
    if L.get("rev_day", {}).get(day, 0) >= 3 or not ai_budget(): return
    L["rev_day"] = {day: L.get("rev_day", {}).get(day, 0) + 1}
    try:
        f["разбор"] = ai_call(f"Your forecast was wrong. Forecast: {text_fc(f)}. Mechanism: {f['mech']}. News: {f.get('news')}. "
                              + (f"Actual: coin {f['r'] * 100:+.1f}%, market {f['m'] * 100:+.1f}%." if "r" in f else f"Actual: max {f.get('hi', 0) * 100:+.1f}%, min {f.get('lo', 0) * 100:+.1f}% in {f['h']}h.") + " In Russian, ≤250 chars: most likely reason "
                              "and what to check next time.", 250).strip()[:300]
    except Exception:
        pass

# ───────────── события → прогнозы ─────────────
# (v1.2) Правила вместо ИИ: категория новости (xnews, по ключевым словам) → прогноз. Вероятности — априорные, зафиксированы
# 06.12 до проверки (у случайной монеты: отстать/обогнать >5% за 24 ч ≈ 12% / 11%, за 72 ч ≈ 24% / 17%). Пишутся отдельной
# категорией «правило:<категория>», источник «правила» — через 3–4 недели журнал покажет, лучше ли они базы.
RULES = {
    ("взлом", -1): ("lt", 0.05, 24, 0.25, "взлом протокола: держатели токена выходят, протокол может продавать резервы", "токен не падает 4 ч после новости"),
    ("делистинг", -1): ("lt", 0.05, 24, 0.30, "делистинг на бирже: держатели вынуждены продать до даты", "цена выше цены новости через 4 ч"),
    ("тег_мониторинга", -1): ("lt", 0.05, 24, 0.25, "тег мониторинга — шаг к делистингу, фонды сокращают позиции", "монета растёт в первый час"),
    ("разлок", -1): ("lt", 0.05, 72, 0.35, "разлок: новые токены у ранних инвесторов и команды, часть продаётся", "нет переводов на биржи в первые сутки"),
    ("листинг", 1): ("gt", 0.05, 24, 0.18, "листинг на крупной бирже: новый поток покупателей", "монета не растёт после начала торгов"),
    ("etf", 1): ("gt", 0.05, 72, 0.22, "приток в фонды / заявка на ETF: фонды вынуждены покупать базовый актив", "притоки не подтверждаются за 2 дня"),
    ("etf", -1): ("lt", 0.05, 72, 0.30, "отток из фондов: фонды продают базовый актив", "отток останавливается"),
    ("регулирование", -1): ("lt", 0.05, 24, 0.17, "жёсткое регулирование или иск: биржи и фонды снижают риск", "рынок не реагирует за 4 ч"),
    ("регулирование", 1): ("gt", 0.05, 24, 0.15, "одобрение регулятора: снимается риск для покупателей", "—"),
    ("сбой", -1): ("lt", 0.05, 24, 0.17, "сбой сети или биржи: вынужденные закрытия позиций", "сбой устранён за час"),
    ("проект", 1): ("gt", 0.05, 24, 0.14, "выкуп/сжигание/запуск: дополнительный спрос или меньше предложения", "—"),
}

def rule_hypothesis(x):
    d = x.get("dir") or 0
    r = RULES.get((x.get("cat"), d))
    coins = [c for c in (x.get("coins") or []) if c in PX["px"]]
    if not r or not coins: return
    kind, thr, h, p, mech, fal = r
    for c in coins[:3]:
        add_fc(c, kind, thr, h, p, f"правило:{x['cat']}", "правила", mech, fal, hist="априорное правило 06.12, проверяется журналом",
               extra={"news": x["title"][:160]}, alert=x["cat"] in ("взлом", "делистинг", "тег_мониторинга", "разлок"))

def classify(x):
    t = x["title"]
    if x["src"] == "binance":
        if re.search(r"Monitoring Tag", t, re.I) and re.search(r"Include|Add", t): return "тег_мониторинга"
        if re.search(r"Will Delist", t, re.I): return "делистинг_binance"
        if re.search(r"Will List", t, re.I): return "листинг_спот_binance"
        if re.search(r"Futures Will Launch", t, re.I): return "фьючерс_binance"
    if x["src"] == "okx" and re.search(r"OKX (to|will) list ", t): return "листинг_okx"
    return None

def coins_in(t, typ):
    if typ in ("тег_мониторинга",):
        m = re.search(r"(?:Include|Add)\s+(.+?)(?:\s+on\s|\s+to\s|,\s*Remove|$)", t)
    elif typ == "делистинг_binance":
        m = re.search(r"Will Delist\s+(.+?)\s+on\s", t)
    elif typ == "листинг_okx":
        m = re.search(r"OKX (?:to|will) list ([A-Z0-9]+)", t)
    else:
        m = None
    out = re.findall(r"\(([A-Z0-9]{2,12})\)", t)
    if m: out += re.findall(r"\b[A-Z0-9]{2,12}\b", m.group(1))
    if typ == "фьючерс_binance":
        out += [s[:-4] for s in re.findall(r"\b([A-Z0-9]{2,12}USDT)\b", t)]
    return [c for c in dict.fromkeys(out) if c in PX["px"]][:8]

def from_news():
    try:
        import xnews
    except Exception:
        return
    now = time.time()
    for x in list(xnews.L.get("news", []))[-80:]:
        if now - x["seen"] > 3600: continue
        key = "n:" + hashlib.md5((x["src"] + x["title"]).encode()).hexdigest()[:12]
        if key in L["seen"]: continue
        L["seen"].append(key)
        typ = classify(x)
        if typ:
            lib = LIB[typ]
            for c in coins_in(x["title"], typ):
                add_fc(c, lib["kind"], lib["thr"], lib["h"], lib["p"], typ, "база", lib["mech"], lib["falsify"], hist=lib["hist"],
                       clim=lib["clim"], extra={"news": x["title"][:160]})
        elif x.get("strength", 0) >= AI_MIN_STRENGTH and x["src"] != "reddit":
            if AI_ON and AI_KEY: ai_hypothesis(x)
            else: rule_hypothesis(x)

def from_korea():
    try:
        import xupbit
        sigs = list(xupbit.L.get("pump_sig", []))[-20:]
    except Exception:
        return
    lib = LIB["памп_корея"]
    for s in sigs:
        t0 = int(s.get("enter_at") or s.get("t") or 0); c = s.get("coin")
        if not c or time.time() - t0 > 3600: continue
        add_fc(c, lib["kind"], lib["thr"], lib["h"], lib["p"], "памп_корея", "база", lib["mech"], lib["falsify"], hist=lib["hist"],
               clim=lib["clim"], t_start=max(t0, int(time.time())))

# (v1.3) Календарь разлоков Tokenomist (data/tokenomist/events.json.gz + обновление xtok в конце месяца) — только журнал.
# История (журнал, блок T): крупный разлок фондов/команды (≥100% суточного оборота Gate) — за 3 дня до разлока монета отстала
# от рынка в 69% (64 события, не доказано: p=0,157); через 7–14 дней после — в 59% (t −2,85, разведка). Прогнозы пишутся
# категориями «разлок-до» и «разлок-после», алертов нет — проверка вперёд.
UNL = {"t": 0, "ev": []}

def load_unlocks():
    import gzip
    out = []
    try:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tokenomist", "events.json.gz")
        srcs = [json.load(gzip.open(f, "rt"))]
        try:
            r = xpaper.q("SELECT js FROM tok_raw WHERE kind = 'upcoming' ORDER BY t DESC LIMIT 1", fetch=True)
            if r: srcs.append({"up:": {"data": json.loads(r[0][0]).get("data") or []}})
        except Exception:
            pass
        FTN = ("Private Investors", "Public Investors", "Founder / Team")
        for blob in srcs:
            for k, v in blob.items():
                for e in v.get("data") or []:
                    c = (k.split(":", 1)[1] if k.startswith("ev:") else str(e.get("tokenSymbol") or "")).upper()
                    br = (e.get("cliffUnlocks") or {}).get("allocationBreakdown") or []
                    if {b.get("unlockPrecision") for b in br} & {"month", "quarter", "year"}: continue
                    amt = sum(float(b.get("cliffAmount") or 0) for b in br if b.get("standardAllocationName") in FTN)
                    if amt <= 0: continue
                    t = int(dt.datetime.fromisoformat(e["unlockDate"].replace("Z", "+00:00")).timestamp())
                    if t > time.time() - 15 * 86400: out.append((c, t, amt))
    except Exception:
        log.exception("xmodel unlocks")
    UNL["ev"] = sorted(set(out), key=lambda x: x[1]); UNL["t"] = time.time()

def from_unlocks():
    if time.time() - UNL["t"] > 6 * 3600: load_unlocks()
    now = time.time()
    for c, t, amt in UNL["ev"]:
        if c not in PX["px"]: continue
        v24 = PX["vol"].get(c, 0)
        if v24 < 3e5 or amt * PX["px"][c] / v24 < 1.0: continue
        th = t // 3600 * 3600
        if 0 <= now - (th - 72 * 3600) < 3600:
            add_fc(c, "lt", 0.0, 72, 0.69, "разлок-до", "база", "крупный разлок фондов/команды через 3 дня (≥ суточного оборота Gate)",
                   "монета не отстаёт от рынка до разлока", hist="64 разлока 12.2025–12.2026: отстала в 69% (не доказано, p=0,157)",
                   clim=0.5, alert=False, extra={"разлок": lt(t)})
        if 0 <= now - (th + 168 * 3600) < 3600:
            add_fc(c, "lt", 0.0, 168, 0.59, "разлок-после", "база", "через неделю после крупного разлока продажи продолжаются",
                   "монета обгоняет рынок неделю спустя", hist="64 разлока: отстала в 59% на неделе +7…+14 дн. (разведка, t −2,85)",
                   clim=0.5, alert=False, extra={"разлок": lt(t)})

def unlock_soon(coin, days=3):
    """Есть ли крупный разлок фондов/команды по монете в ближайшие N дней (для защиты лонгов)."""
    now = time.time()
    return any(c == coin and 0 < t - now < days * 86400 for c, t, _ in UNL["ev"])

# (06.12) Бумага вперёд, без торговли: пара «лонг низкой инфляции / шорт высокой» по графику выпуска Tokenomist
# (data/tokenomist/infl_weeks.json.gz: выпуск на неделю вперёд и разлочено на начало недели). Раз в неделю (понедельник 00:xx UTC)
# — верхняя и нижняя пятые по инфляции среди перпов Gate с оборотом ≥ $0,3M; итог через неделю, после издержек 0,3% на ногу.
# На истории (12 мес.) ❌ — проверяем на новых данных через 2–3 месяца, на старых не подгоняем.
IW = {}

def infl_pair(now):
    import gzip
    if not IW:
        try:
            IW.update(json.load(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tokenomist", "infl_weeks.json.gz"), "rt")))
        except Exception:
            log.exception("xmodel infl"); IW["_"] = {}
    g = time.gmtime(now)
    ws = int(now) // 86400 * 86400 - ((g.tm_wday) * 86400)              # понедельник этой недели, 00:00 UTC
    P_ = L.setdefault("ipair", {"open": None, "done": []})
    o = P_.get("open")
    if o and now >= o["t"] + 7 * 86400 - 600:
        px = PX["px"]
        lo = [px[c] / v - 1 for c, v in o["long"].items() if c in px and v]; hi = [px[c] / v - 1 for c, v in o["short"].items() if c in px and v]
        if lo and hi:
            P_["done"].append({"t": o["t"], "pnl": round(sum(lo) / len(lo) - sum(hi) / len(hi) - 0.006, 4), "n": [len(lo), len(hi)]})
            P_["done"] = P_["done"][-120:]
        P_["open"] = o = None
    if o is None and 0 <= now - ws < 3 * 3600:
        rows = []
        for c, wk in IW.items():
            x = wk.get(str(ws)) if isinstance(wk, dict) else None
            if not x or c not in PX["px"] or PX["vol"].get(c, 0) < 3e5 or x[1] <= 0: continue
            rows.append((x[0] / x[1], c))
        if len(rows) >= 20:
            rows.sort(); k = len(rows) // 5
            P_["open"] = {"t": ws, "long": {c: PX["px"][c] for _, c in rows[:k]}, "short": {c: PX["px"][c] for _, c in rows[-k:]}}

def from_calendar():
    try:
        import xnews
        cal = list(xnews.L.get("cal", [])); pm = xnews.L.get("pm") or []
    except Exception:
        return
    now = time.time()
    for e in cal:
        lib = LIB.get(e["name"])
        if not lib or not (0 < e["t"] - now <= 86400): continue
        f = add_fc("BTC", "abs", lib["thr"], 1, lib["p"], e["name"], "база", lib["mech"], lib["falsify"], hist=lib["hist"],
                   clim=lib["clim"], t_start=e["t"], alert=False)
        if f:
            scen = ""
            if e["name"] == "ФРС" and pm:
                scen = "\nСценарии Polymarket: " + "; ".join(f"{a} — {b * 100:.0f}%" for a, b in pm[0].get("рынки", [])[:3]) + \
                       ".\nРеакция BTC по исходам на истории не различается значимо: ожидаемое движение ≈ 0, асимметрии не видно."
            say(f"📅 СОБЫТИЕ · {e['name']} через {(e['t'] - now) / 3600:.0f} ч ({lt(e['t'])} Франкфурт)\n"
                f"🔮 {text_fc(f)} (в обычный час {lib['clim'] * 100:.0f}%) · ✅ проверено на истории\n{lib['hist']}.{scen}\n"
                "Система: ничего не меняет; сверю с ценой через час после события.")

# ───────────── отчёт ─────────────
def weekly(now):
    d = dt.datetime.fromtimestamp(now, FR)
    key = d.strftime("%G-%V")
    if d.weekday() != 0 or d.hour != WEEK_H or L["sent"].get("week") == key: return
    L["sent"]["week"] = key
    learn()
    rows = db_rows()
    wk = [f for f in rows if now - f.get("t_end", 0) < 7 * 86400]
    allst = stats(rows)
    lines = [f"{k}: n={s['n']}, сбылось {s['частота'] * 100:.0f}% при прогнозе {s['ср_вероятность'] * 100:.0f}%, навык {s['навык']:+.2f} — {s['вывод']}"
             for k, s in sorted(allst.items(), key=lambda kv: -kv[1]["n"])[:10] if s["навык"] is not None]
    rv = [f"{f['coin']}: {f['разбор']}" for f in done_all() if f.get("разбор") and now - f.get("t_end", 0) < 7 * 86400][:3]
    say(f"📊 ПРОГНОЗЫ · неделя {key}: сверено {sum(1 for f in wk if f.get('y') is not None)}\n" + "\n".join(lines) +
        "\nКалибровка (всё время): " + ", ".join(f"{k}: {v['сбылось_%']}% (n={v['n']})" for k, v in calibration(rows).items()) +
        (f"\nВыключены алерты: {', '.join(L['off'])}" if L["off"] else "") + ("\nРазбор промахов ИИ:\n" + "\n".join(rv) if rv else ""))

def brief():
    st = stats(); a = st.get("все")
    open_ = sorted(L["fc"], key=lambda f: f["t_end"])[:8]
    return (f"{VERSION}. Открыто прогнозов {len(L['fc'])}, сверено {len([f for f in done_all() if f.get('y') is not None])}.\n"
            + (f"Всего: сбылось {a['частота'] * 100:.0f}% при среднем прогнозе {a['ср_вероятность'] * 100:.0f}%, Брайер {a['брайер']} против базы {a['брайер_база']} (навык {a['навык']:+.2f}).\n" if a else "Сверенных пока нет.\n")
            + "Открытые: " + (" | ".join(f"{text_fc(f)} [{f['src']}, до {lt(f['t_end'])}]" for f in open_) or "нет") + "\n"
            + "По категориям: " + ("; ".join(f"{k} n={s['n']} навык {s['навык']:+.2f}" for k, s in st.items() if "·" in k and s["навык"] is not None) or "копится")
            + (f"\nВыкл: {', '.join(L['off'])}" if L["off"] else "")
            + ("" if (AI_ON and AI_KEY) else "\nИИ выключен (XMD_AI=0): гипотезы по новостям строят правила."))

# ───────────── цикл ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'model_v1'", fetch=True)
    if r: L.update(json.loads(r[0][0]))
    old = L.pop("done", None) or []                                   # (v1.1) перенос старого общего списка по категориям
    for f in old: L["done_by"].setdefault(f["cat"], []).append(f)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('model_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js",
                     (json.dumps(L, ensure_ascii=False),))
        except Exception:
            log.exception("xmodel save")

def step(now):
    px, vol = tickers()
    PX["px"], PX["vol"] = px, vol
    with LOCK:
        from_news(); from_korea(); from_calendar()
        try: infl_pair(time.time())
        except Exception: log.exception("xmodel infl_pair")
        try: from_unlocks()
        except Exception: log.exception("xmodel from_unlocks")
        step_journal(px); weekly(now)

def loop():
    time.sleep(200)
    try: load()
    except Exception: log.exception("xmodel load")
    last = 0
    while True:
        try:
            now = time.time(); step(now)
            if now - last > 300:
                with LOCK: save()
                last = now
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xmodel")
        time.sleep(60)

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/model")
def model_page():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "итог": stats(), "калибровка": calibration(), "выкл": L.get("off"),
                    "открытые": L["fc"], "сверенные": {k: v[-int(request.args.get("n", 20)):] for k, v in L["done_by"].items()}, "ошибка": L.get("err"), "ии_ошибка": L.get("ai_err"),
                    "пара_инфляции": {"открыта": bool((L.get("ipair") or {}).get("open")), "недель": len((L.get("ipair") or {}).get("done", [])),
                                     "сумма_%": round(sum(d["pnl"] for d in (L.get("ipair") or {}).get("done", [])) * 100, 2)},
                    "гипотезы": "ИИ" if (AI_ON and AI_KEY) else "правила (XMD_AI=0)", "правила": {f"{k[0]}:{k[1]:+d}": v[:4] for k, v in RULES.items()}})

@mm.app.route("/model/brief")
def model_brief():
    if not ok(): return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

@mm.app.route("/model/lib")
def model_lib():
    if not ok(): return "forbidden", 403
    return jsonify({"библиотека": LIB, "климатология": {f"{k[0]}{k[1]}_{k[2]}ч": v for k, v in CLIM.items()}})

if ON:
    threading.Thread(target=loop, daemon=True).start()
