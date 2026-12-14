# xpsy.py — 🧠 ПСИХОЛОГИЯ РЫНКА: мировая команда и карта толпы по монетам (v1, 12.12). НИЧЕГО НЕ ТОРГУЕТ, алертов не шлёт.
#   Психология здесь — измеримые следы поведения людей: позиции толпы, агрессия, внимание, тон, переплата, реакция цены.
#   План и гипотезы — docs/market_psychology.md (предрегистрация 12.12). Раз в час (после свечей xfree):
#   1) МИР: страх/жадность, DVOL, стейблкоины, премия Coinbase (xbase), тон новостей (xnews), режим и ширина (xregime),
#      доля растущих монет, фандинг и толпа по рынку. Композит «эмоция рынка» −100…+100 — только описание, не сигнал.
#   2) МОНЕТЫ (кеш xfree, без новых запросов свечей): ход 1/4/6/24 ч, оборот к норме, серия роста, проколы вчерашних
#      максимумов/минимумов; новости по монете (число, тон, внимание к своей норме); для XPS_TOP самых ликвидных и монет
#      с новостями — позиции толпы Gate (contract_stats: доля счетов в лонге к своей неделе, ОИ, тейкеры, ликвидации).
#      Индексы 0–100 (ранг среди монет этого часа, нужно ≥ 3 составляющих): FOMO = рост 24 ч, оборот, внимание, тон,
#      толпа в лонге к своей неделе, фандинг; ПАНИКА = падение 24 ч, оборот, отрицательный фандинг, негатив, ликвидации
#      лонгов. «Перегруз лонгов/шортов» — доля счетов в лонге выше 90% / ниже 10% своей недели.
#   3) ГИПОТЕЗЫ ПС1–ПС10 (формулы ниже зафиксированы 12.12 ДО данных; менять — только новой версией с новой записью в
#      журнале): срабатывание → событие в xbase (kind «psy»): xbase сам пишет цену через 5 мин/1/4/24 ч/7 дней сверх BTC
#      и ранжирует с издержками. Здесь — проверка вперёд в ОЖИДАЕМУЮ сторону. Одна монета × гипотеза — не чаще раза в сутки.
#   4) xcompass берёт отсюда аналитика «психология» со статусом «довод» (в решение не входит, пока ПС не доказана)
#      и снимок индексов к каждому прогнозу — для разбора промахов (ПС5).
#   Нагрузка: ≤ XPS_TOP + 20 запросов contract_stats в час с паузой, один запрос тикеров; ИИ не вызывается.
#   Страницы (?t=STATS_TOKEN или READ_TOKEN): /psy, /psy/brief, /psy/coin?c=BTC. XPS_ON=0 — выключить; XPS_BASE=0 — не писать в xbase.
import os, sys, time, json, math, threading, logging, statistics
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xpsy v1 · 12.12"
ON = env("XPS_ON", "1") == "1"
TO_BASE = env("XPS_BASE", "1") == "1"
TOP = int(env("XPS_TOP", "60"))
GAP = float(env("XPS_GAP", "0.4"))
COOL = 24 * 3600
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
log = logging.getLogger("xpsy")
L = {}
LOCK = threading.RLock()

# код → (название, ожидаемая сторона, механизм). Предрегистрация 12.12.
HYP = {
    "ПС1": ("хорошее не растит", -1, "позитив по монете, а цена после него не выросла при повышенном обороте — покупки поглощает продавец"),
    "ПС2": ("плохое не роняет", 1, "негатив по монете, а цена за 4–6 ч не упала больше 1% — продавцы выдохлись"),
    "ПС3": ("лонги в ловушке", -1, "толпа в лонге выше 90% своей недели, ОИ +5% за 6 ч, цена не растёт — стопы лонгов под ценой"),
    "ПС3з": ("шорты в ловушке", 1, "толпа в шорте ниже 10% своей недели, ОИ +5% за 6 ч, цена не падает"),
    "ПС4": ("азарт и погоня", -1, "+15% за сутки, внимание ×3 к норме, лонги платят фандинг — розница гонится"),
    "ПС6": ("продают, а цена стоит", 1, "тейкеры-продавцы ≥ 60% часа при обороте не ниже нормы, а цена за час не упала — поглощение"),
    "ПС6з": ("покупают, а цена не растёт", -1, "тейкеры-покупатели ≥ 60% часа, а цена за час не выросла — поглощение сверху"),
    "ПС8в": ("прокол максимума суток и возврат", -1, "цена сняла стопы над максимумом прошлых 24 ч (оборот часа ≥ 1,5 нормы) и закрылась ниже — ловушка покупателей пробоя"),
    "ПС8н": ("прокол минимума суток и возврат", 1, "цена сняла стопы под минимумом прошлых 24 ч (оборот часа ≥ 1,5 нормы) и закрылась выше — ловушка продавцов"),
    "ПС10": ("истощение роста", -1, "≥ 6 часов роста подряд, +4% и больше, а оборот в конце серии < 70% начала"),
}

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def mod(name):
    return sys.modules.get(name)

# ───────────── признаки (чистые функции) ─────────────
def candle_feats(d, now_h):
    """Признаки по закрытым часовым свечам. None — мало данных или свечи устарели (последняя закрытая > 2 ч назад)."""
    n = len(d["c"])
    if n < 24 * 8 + 2 or now_h - d["t"][-1] > 2 * 3600:
        return None
    o, h, l, c, v = d["o"], d["h"], d["l"], d["c"], d["v"]
    r = lambda k: c[-1] / c[-1 - k] - 1 if c[-1 - k] > 0 else 0.0
    med_h = statistics.median(v[-24 * 7 - 1:-1]) or 0.0
    days = [sum(v[i:i + 24]) for i in range(n - 24 * 8, n - 24, 24)]
    med_d = statistics.median(days) if days else 0.0
    k = 0
    while k < min(48, n) and c[-1 - k] > o[-1 - k]:
        k += 1
    hi24, lo24 = max(h[-25:-1]), min(l[-25:-1])
    f = {"t": d["t"][-1], "px": c[-1], "r1": r(1), "r4": r(4), "r6": r(6), "r24": r(24),
         "vol1": v[-1] / med_h if med_h > 0 else None, "vol24": sum(v[-24:]) / med_d if med_d > 0 else None,
         "streak": k, "sweep_hi": h[-1] > hi24 and c[-1] < hi24, "sweep_lo": l[-1] < lo24 and c[-1] > lo24}
    if k >= 6:
        f["streak_r"] = c[-1] / o[-k] - 1 if o[-k] > 0 else 0.0
        a, b = sum(v[-k:-k + 3]), sum(v[-3:])
        f["streak_fade"] = b / a if a > 0 else None
    return f

def news_feats(news, now):
    """Новости xnews → по монете: число и тон за 24 ч, внимание (24 ч к средним суткам памяти), окна для ПС1/ПС2."""
    if not news:
        return {}
    oldest = min(x["seen"] for x in news)
    span_days = min(7.0, (now - oldest) / 86400)
    out = {}
    for x in news:
        age = now - x["seen"]
        if age < 0 or age > 7 * 86400:
            continue
        d = (x.get("ai") or {}).get("dir", x.get("dir")) or 0
        s = float(x.get("strength") or 1)
        for c in x.get("coins") or []:
            z = out.setdefault(c, {"n24": 0, "old": 0, "tone24": 0.0, "pos13": [], "neg46": []})
            if age <= 86400:
                z["n24"] += 1; z["tone24"] += d * s
            else:
                z["old"] += 1
            if 3600 <= age <= 3 * 3600 and d > 0: z["pos13"].append((x["seen"], d * s))
            if 4 * 3600 <= age <= 6 * 3600 and d < 0: z["neg46"].append((x["seen"], d * s))
    for c, z in out.items():
        base = z["old"] / (span_days - 1) if span_days >= 2 else None
        z["attention"] = round(z["n24"] / max(base, 0.5), 2) if base is not None else None
        z["tone24"] = round(z["tone24"], 1)
    return out

def crowd_feats(rows, now_h):
    """contract_stats Gate (1 ч) → доля счетов в лонге к своей неделе, ОИ за 6 ч, тейкеры и ликвидации последнего часа."""
    # (14.12) строка contract_stats с time=T описывает час [T, T+1 ч) (по mark_price, все 119 монет на истории). Последний
    # ЗАКРЫТЫЙ час — T = now_h − 1 ч; строка T = now_h — текущий, почти пустой час (раньше брал её: ликвидации и тейкеры
    # «последнего часа» были за первые минуты нового часа).
    rows = [x for x in rows or [] if int(x.get("time", 0)) <= now_h - 3600]
    if len(rows) < 48:
        return None
    try:
        lsr = [float(x["lsr_account"]) for x in rows]
        oi = [float(x.get("open_interest_usd") or 0) for x in rows]
        last = rows[-1]
        tk = float(last.get("lsr_taker") or 0)
        ll, sl = float(last.get("long_liq_usd") or 0), float(last.get("short_liq_usd") or 0)
    except (KeyError, TypeError, ValueError):
        return None
    if lsr[-1] <= 0:
        return None
    pct = sum(1 for x in lsr[:-1] if x < lsr[-1]) / (len(lsr) - 1)
    lq = lambda k: [float(x.get(k) or 0) for x in rows[-169:-1]]
    mL_, mS_ = (sum(lq("long_liq_usd")) / max(1, len(lq("long_liq_usd")))), (sum(lq("short_liq_usd")) / max(1, len(lq("short_liq_usd"))))
    return {"lsr": round(lsr[-1], 3), "lsr_pct": round(pct, 3),
            "liqL_n": round(ll / max(mL_, 1.0), 2), "liqS_n": round(sl / max(mS_, 1.0), 2),
            "liqL_oi": round(ll / oi[-1], 5) if oi[-1] > 0 else None,
            "oi6": oi[-1] / oi[-7] - 1 if len(oi) > 7 and oi[-7] > 0 else None,
            "taker": tk if tk > 0 else None, "liq_long": ll, "liq_short": sl, "oi": oi[-1]}

def rank(vals):
    """{монета: значение} → {монета: ранг 0…1} (None пропускаются)."""
    xs = sorted((v, k) for k, v in vals.items() if v is not None)
    n = len(xs); out = {}; i = 0
    while i < n:                                    # равные значения — средний ранг (не по алфавиту)
        j = i
        while j + 1 < n and xs[j + 1][0] == xs[i][0]: j += 1
        r = ((i + j) / 2) / (n - 1) if n > 1 else 0.5
        for q in range(i, j + 1): out[xs[q][1]] = r
        i = j + 1
    return out

def indices(F):
    """F: {монета: {"candle","news","crowd","fund"}} → FOMO и ПАНИКА 0–100 (ранги этого часа, нужно ≥ 3 составляющих)."""
    g = lambda fn: {c: fn(x) for c, x in F.items()}
    comp_f = [rank(g(lambda x: x["candle"]["r24"])), rank(g(lambda x: x["candle"]["vol24"])),
              rank(g(lambda x: (x.get("news") or {}).get("attention"))), rank(g(lambda x: (x.get("news") or {}).get("tone24"))),
              rank(g(lambda x: (x.get("crowd") or {}).get("lsr_pct"))), rank(g(lambda x: x.get("fund")))]
    comp_p = [rank(g(lambda x: -x["candle"]["r24"])), rank(g(lambda x: x["candle"]["vol24"])),
              rank(g(lambda x: -x["fund"] if x.get("fund") is not None else None)),             # шорты платят — пессимизм толпы
              rank(g(lambda x: -(x["news"]["tone24"]) if x.get("news") else None)),
              rank(g(lambda x: (x["crowd"]["liq_long"] / x["crowd"]["oi"]) if x.get("crowd") and x["crowd"]["oi"] > 0 else None))]
    out = {}
    for c in F:
        a = [r[c] for r in comp_f if c in r]; b = [r[c] for r in comp_p if c in r]
        out[c] = {"fomo": round(100 * sum(a) / len(a)) if len(a) >= 3 else None,
                  "panic": round(100 * sum(b) / len(b)) if len(b) >= 3 else None,
                  "fomo_n": len(a), "panic_n": len(b)}
    return out

def detect(c, x, now):
    """Предрегистрированные формулы ПС (12.12). x — признаки монеты. → [(код, значения)]."""
    out = []
    k, nw, cr, fund = x["candle"], x.get("news") or {}, x.get("crowd"), x.get("fund")
    px = k["px"]
    def since(items):                             # ход от закрытия свечи ДО часа первой новости окна до последнего закрытия
        s0 = int(min(t for t, _ in items)) // 3600 * 3600
        back = (k["t"] - s0) // 3600 + 1          # k["t"] — начало последней закрытой свечи
        p0 = x["closes"][-1 - back] if 0 < back < len(x["closes"]) else None
        return (px / p0 - 1 if p0 else None), back
    if nw.get("pos13") and sum(s for _, s in nw["pos13"]) >= 2:
        r, hrs = since(nw["pos13"])
        if r is not None and r <= 0 and (k["vol1"] or 0) >= 1.5:
            out.append(("ПС1", {"тон": round(sum(s for _, s in nw["pos13"]), 1), "ход_после_%": round(r * 100, 2), "оборот_к_норме": round(k["vol1"], 2)}))
    if nw.get("neg46") and sum(s for _, s in nw["neg46"]) <= -2:
        r, hrs = since(nw["neg46"])
        if r is not None and r >= -0.01:
            out.append(("ПС2", {"тон": round(sum(s for _, s in nw["neg46"]), 1), "ход_после_%": round(r * 100, 2)}))
    if cr and cr.get("oi6") is not None and cr["oi6"] >= 0.05:
        if cr["lsr_pct"] >= 0.9 and k["r6"] <= 0.005:
            out.append(("ПС3", {"толпа_к_неделе": cr["lsr_pct"], "ОИ_6ч_%": round(cr["oi6"] * 100, 1), "ход_6ч_%": round(k["r6"] * 100, 2)}))
        if cr["lsr_pct"] <= 0.1 and k["r6"] >= -0.005:
            out.append(("ПС3з", {"толпа_к_неделе": cr["lsr_pct"], "ОИ_6ч_%": round(cr["oi6"] * 100, 1), "ход_6ч_%": round(k["r6"] * 100, 2)}))
    if k["r24"] >= 0.15 and (nw.get("attention") or 0) >= 3 and nw.get("n24", 0) >= 3 and (fund or 0) > 0.0001:
        out.append(("ПС4", {"ход_24ч_%": round(k["r24"] * 100, 1), "внимание": nw["attention"], "фандинг_%": round(fund * 100, 4)}))
    if cr and cr.get("taker") and (k["vol1"] or 0) >= 1.0:
        if cr["taker"] <= 1 / 1.5 and k["r1"] >= 0:
            out.append(("ПС6", {"покупки_к_продажам": round(cr["taker"], 2), "ход_1ч_%": round(k["r1"] * 100, 2)}))
        if cr["taker"] >= 1.5 and k["r1"] <= 0:
            out.append(("ПС6з", {"покупки_к_продажам": round(cr["taker"], 2), "ход_1ч_%": round(k["r1"] * 100, 2)}))
    if (k["vol1"] or 0) >= 1.5:                     # снятые стопы дают всплеск оборота
        if k["sweep_hi"]: out.append(("ПС8в", {"оборот_к_норме": round(k["vol1"], 2)}))
        if k["sweep_lo"]: out.append(("ПС8н", {"оборот_к_норме": round(k["vol1"], 2)}))
    if k["streak"] >= 6 and k.get("streak_r", 0) >= 0.04 and k.get("streak_fade") is not None and k["streak_fade"] < 0.7:
        out.append(("ПС10", {"часов": k["streak"], "ход_серии_%": round(k["streak_r"] * 100, 1), "оборот_конец_к_началу": round(k["streak_fade"], 2)}))
    return out

def world_index(w):
    """Композит «эмоция рынка» −100…+100 из доступных частей (каждая −100…+100). Описание, не сигнал."""
    parts = {}
    if w.get("fng") is not None: parts["страх_жадность"] = (w["fng"] - 50) * 2
    if w.get("доля_растущих") is not None: parts["ширина"] = (w["доля_растущих"] - 0.5) * 200
    if w.get("тон_новостей_24ч") is not None: parts["новости"] = max(-100, min(100, w["тон_новостей_24ч"] * 5))
    if w.get("толпа_медиана") is not None: parts["толпа"] = max(-100, min(100, (w["толпа_медиана"] - 1) * 200))
    if w.get("фандинг_доля_плюс") is not None: parts["фандинг"] = (w["фандинг_доля_плюс"] - 0.5) * 200
    if len(parts) < 3: return None, parts
    return round(sum(parts.values()) / len(parts)), {k: round(v) for k, v in parts.items()}

# ───────────── сбор ─────────────
def tickers():
    d = S.get(f"{GATE}/tickers", timeout=20).json()
    return {x["contract"][:-5]: (float(x.get("volume_24h_quote") or 0), float(x.get("funding_rate") or 0))
            for x in d if x.get("contract", "").endswith("_USDT")}

def cstats(coin):
    r = S.get(f"{GATE}/contract_stats", params={"contract": f"{coin}_USDT", "interval": "1h", "limit": 170}, timeout=20)
    return r.json() if r.status_code == 200 else None

def gather(now):
    now_h = int(now) // 3600 * 3600
    C = getattr(mod("xfree"), "CACHE", {}) or {}
    if not C: return None, "кеш xfree пуст — жду"
    try:
        tk = tickers()
    except Exception as e:
        tk = {}; L["err_tk"] = str(e)[:120]
    xn = mod("xnews")
    NF = news_feats(list((getattr(xn, "L", {}) or {}).get("news") or []), now) if xn else {}
    F = {}
    for c in list(C):
        try:
            k = candle_feats(C[c], now_h)
        except Exception:
            k = None
        if not k: continue
        F[c] = {"candle": k, "news": NF.get(c), "fund": (tk.get(c) or (0, None))[1], "closes": list(C[c]["c"][-60:])}
    want = sorted((c for c in F), key=lambda c: -(tk.get(c) or (0, 0))[0])[:TOP]
    want += [c for c in F if (F[c]["news"] or {}).get("n24") and c not in want][:20]
    ok_n = 0
    for c in want:
        try:
            F[c]["crowd"] = crowd_feats(cstats(c), now_h); ok_n += F[c]["crowd"] is not None
        except Exception:
            F[c]["crowd"] = None
        time.sleep(GAP)
    L["crowd_ok"] = f"{ok_n} из {len(want)}"
    return F, None

def world(F, now):
    xb, xr = mod("xbase"), mod("xregime")
    st = getattr(xb, "ST", {}) or {}
    w = {"t": int(now)}
    w["fng"] = (st.get("fng") or {}).get("v")
    w["dvol_btc"] = ((st.get("dv") or {}).get("BTC") or {}).get("dvol")
    w["стейблкоины_сутки_$млрд"] = (st.get("stable") or {}).get("за_сутки_$млрд")
    w["премия_coinbase_%"] = (st.get("cb") or {}).get("now")
    try:
        m = mod("xnews").mood(24) if mod("xnews") else None
        w["тон_новостей_24ч"] = m["оценка"] if m else None
    except Exception:
        w["тон_новостей_24ч"] = None
    try:
        cur = xr.current() if xr else {}
        w["режим"], w["ширина"] = cur.get("режим"), cur.get("ширина")
    except Exception:
        pass
    r24 = [x["candle"]["r24"] for x in F.values()]
    w["монет"] = len(r24)
    w["доля_растущих"] = round(sum(1 for r in r24 if r > 0) / len(r24), 3) if r24 else None
    w["средняя_монета_24ч_%"] = round(statistics.mean(r24) * 100, 2) if r24 else None
    fs = [x["fund"] for x in F.values() if x.get("fund") is not None]
    w["фандинг_доля_плюс"] = round(sum(1 for f in fs if f > 0) / len(fs), 3) if fs else None
    ls = [x["crowd"]["lsr"] for x in F.values() if x.get("crowd")]
    w["толпа_медиана"] = round(statistics.median(ls), 3) if ls else None
    w["эмоция_рынка"], w["эмоция_части"] = world_index(w)
    return w

def to_base(code, c, vals, now):
    xb = mod("xbase")
    if not (TO_BASE and xb and getattr(xb, "ST", {}).get("loaded")): return False
    name, side, _ = HYP[code]
    info = dict(vals, ожидание="лонг" if side > 0 else "шорт", версия=VERSION)
    with xb.LOCK:                                  # mark() xbase ходит по PEND под этой блокировкой
        return xb.add_event(f"psy:{code}:{c}:{int(now) // 3600}", now, "psy", f"{code} {name}", c, info, now=now)

def step():
    now = time.time()
    F, err = gather(now)
    if F is None:
        L["err"] = err; return
    IX = indices(F)
    w = world(F, now)
    flags = []
    for c, x in F.items():
        for code, vals in detect(c, x, now):
            key = f"{code}:{c}"
            if now - L["cool"].get(key, 0) < COOL: continue
            L["cool"][key] = int(now)
            ok = False
            try:
                ok = to_base(code, c, vals, now)
            except Exception as e:
                L["err_base"] = str(e)[:120]
            flags.append({"t": int(now), "c": c, "code": code, "dir": HYP[code][1], "v": vals, "px": x["candle"]["px"], "base": bool(ok)})
    view = {}
    for c, x in F.items():
        cr = x.get("crowd") or {}
        view[c] = {"fomo": IX[c]["fomo"], "panic": IX[c]["panic"], "r24_%": round(x["candle"]["r24"] * 100, 2),
                   "оборот_к_норме": round(x["candle"]["vol24"], 2) if x["candle"]["vol24"] else None,
                   "новостей_24ч": (x.get("news") or {}).get("n24", 0), "тон_24ч": (x.get("news") or {}).get("tone24"),
                   "внимание": (x.get("news") or {}).get("attention"),
                   "толпа_лонг_к_шорту": cr.get("lsr"), "толпа_к_неделе": cr.get("lsr_pct"),
                   "перегруз": ("лонги" if cr.get("lsr_pct", 0.5) >= 0.9 else "шорты" if cr.get("lsr_pct", 0.5) <= 0.1 else None) if cr else None,
                   "лик_лонг_к_неделе": cr.get("liqL_n"), "лик_шорт_к_неделе": cr.get("liqS_n"), "лик_лонг_к_ОИ": cr.get("liqL_oi"),
                   "r1_%": round(x["candle"]["r1"] * 100, 2) if x["candle"].get("r1") is not None else None, "оборот_часа_к_норме": round(x["candle"]["vol1"], 2) if x["candle"].get("vol1") else None,
                   "фандинг_8ч_%": round(x["fund"] * 100, 4) if x.get("fund") is not None else None}
    with LOCK:
        L["view"] = view; L["t_run"] = int(now)
        L["world"] = (L["world"] + [w])[-24 * 14:]
        L["flags"] = (L["flags"] + flags)[-1500:]
        L["cool"] = {k: v for k, v in L["cool"].items() if now - v < COOL}
        L["err"] = None
    save()

# ───────────── для других модулей ─────────────
def coin_view(c):
    """Индексы психологии монеты последнего часа (или None)."""
    v = (L.get("view") or {}).get(c)
    return dict(v) if v else None

def flags_for(c, now, hours=6):
    """Сработавшие гипотезы ПС по монете за N часов: [{code, name, dir, v}]."""
    return [{"code": f["code"], "name": HYP[f["code"]][0], "dir": f["dir"], "v": f["v"]}
            for f in L.get("flags") or [] if f["c"] == c and now - f["t"] <= hours * 3600]

# ───────────── хранение и цикл ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'psy_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("world", []), ("flags", []), ("cool", {}), ("view", {})):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        keep = dict(L)                       # (14.12) и разбор по монетам — иначе после каждого деплоя «монет 0» до нового расчёта
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('psy_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""",
                 (json.dumps(keep, ensure_ascii=False),))

def forward(days=60):
    """Проверка вперёд по событиям xbase kind=psy: ход в ОЖИДАЕМУЮ сторону сверх BTC, после издержек 0,4% (BTC/ETH 0,1%)."""
    rows = xpaper.q("SELECT sub, sym, p0, b0, m, info FROM base_ev WHERE kind = 'psy' AND p0 > 0 AND t > %s",
                    (int(time.time() - days * 86400),), fetch=True) or []
    g = {}
    for sub, sym, p0, b0, m, info in rows:
        m = json.loads(m or "{}"); info = json.loads(info or "{}")
        side = 1 if info.get("ожидание") == "лонг" else -1
        cost = 0.001 if sym in ("BTC", "ETH") else 0.004
        for hk in ("4h", "24h", "7d"):
            x = m.get(hk)
            if not x or not x[0]: continue
            r = x[0] / p0 - 1
            if sym != "BTC" and b0 and x[1]: r = (1 + r) / (x[1] / b0) - 1
            g.setdefault((sub, hk), []).append(side * r - cost)
    out = []
    for (sub, hk), rs in sorted(g.items()):
        n = len(rs); mu = sum(rs) / n
        sd = statistics.stdev(rs) if n > 1 else 0
        out.append({"гипотеза": sub, "горизонт": hk, "n": n, "в_ожидаемую_сторону_после_издержек_%": round(mu * 100, 2),
                    "t": round(mu / (sd / n ** 0.5), 2) if sd > 0 else None, "в_плюсе_%": round(sum(r > 0 for r in rs) / n * 100),
                    "вывод": "копим (n < 30)" if n < 30 else ("кандидат — нужна проверка по протоколу" if mu > 0 and sd > 0 and mu / (sd / n ** 0.5) >= 2.5 else "не видно")})
    return out

def loop():
    time.sleep(420)                                 # после загрузки xfree/xbase
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xpsy load"); time.sleep(60)
    while True:
        now = time.time()
        try:
            if now - L.get("t_run", 0) >= 3600 - 120 and time.gmtime(now).tm_min >= 8:
                step()
                L["sec"] = round(time.time() - now, 1)
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xpsy step")
        time.sleep(60)

# ───────────── страницы ─────────────
def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

def brief():
    w = (L.get("world") or [{}])[-1]
    v = L.get("view") or {}
    t = f"🧠 {VERSION}. " + (f"Расчёт {lt(L['t_run'])}, монет {len(v)}, толпа Gate: {L.get('crowd_ok')}." if L.get("t_run") else "ещё не считал.")
    if w.get("эмоция_рынка") is not None:
        t += (f"\nЭМОЦИЯ РЫНКА {w['эмоция_рынка']:+d} (−100 паника … +100 эйфория; описание, не сигнал): "
              + ", ".join(f"{k} {x:+d}" for k, x in w["эмоция_части"].items()))
    t += (f"\nСтрах/жадность {w.get('fng')}, DVOL BTC {w.get('dvol_btc')}, тон новостей 24 ч {w.get('тон_новостей_24ч')}, "
          f"растут {round((w.get('доля_растущих') or 0) * 100)}% монет, толпа (медиана лонг/шорт) {w.get('толпа_медиана')}, "
          f"режим {w.get('режим')}.")
    top = lambda key: ", ".join(f"{c} {x[key]}" for c, x in sorted(((c, x) for c, x in v.items() if x.get(key) is not None), key=lambda z: -z[1][key])[:6])
    if v:
        t += f"\nFOMO выше всех: {top('fomo')}\nПаника выше всех: {top('panic')}"
        ol = [c for c, x in v.items() if x.get("перегруз") == "лонги"]; os_ = [c for c, x in v.items() if x.get("перегруз") == "шорты"]
        t += f"\nПерегруз лонгов (толпа выше 90% своей недели): {', '.join(ol[:10]) or 'нет'}; шортов: {', '.join(os_[:10]) or 'нет'}"
    now = time.time(); fl = [f for f in L.get("flags") or [] if now - f["t"] < 86400]
    t += f"\nГипотезы за сутки: {len(fl)}" + (" — " + "; ".join(f"{f['c']} {f['code']} {HYP[f['code']][0]}" for f in fl[-8:]) if fl else "")
    t += "\nПроверка вперёд: /psy (по событиям xbase, в ожидаемую сторону, сверх BTC, после издержек)."
    if L.get("err"): t += f"\nОшибка: {L['err']}"
    return t

@mm.app.route("/psy")
def psy_page():
    if not ok(): return "forbidden", 403
    try:
        fw = forward()
    except Exception as e:
        fw = f"ошибка: {str(e)[:100]}"
    with LOCK:
        return jsonify({"версия": VERSION, "мир": (L.get("world") or [None])[-1], "гипотезы": {k: {"название": a, "сторона": "лонг" if s > 0 else "шорт", "механизм": m} for k, (a, s, m) in HYP.items()},
                        "проверка_вперёд": fw, "сработало_за_сутки": [f for f in L.get("flags") or [] if time.time() - f["t"] < 86400],
                        "расчёт": lt(L["t_run"]) if L.get("t_run") else None, "сек": L.get("sec"), "ошибка": L.get("err")})

@mm.app.route("/psy/brief")
def psy_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else ("ещё загружается" if ON else "выключен (XPS_ON=0)")
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/psy/coin")
def psy_coin():
    if not ok(): return "forbidden", 403
    c = (request.args.get("c") or "").upper()
    with LOCK:
        return jsonify({"монета": c, "психология": coin_view(c), "гипотезы_за_сутки": flags_for(c, time.time(), 24)})

if ON:
    threading.Thread(target=loop, daemon=True).start()
