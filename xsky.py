# xsky.py — 🌦 СИНОПТИК (02.01.2027). Не обещает, куда пойдёт цена, а даёт честную погоду до входа: четыре числа и почему. НИЧЕГО НЕ ТОРГУЕТ, чужих сделок не меняет.
#   СЛУЧАИ: вход «Быстрого» (вариант Е), костёр Кореи («загорелся» и «горит 4 часа»), общий обвал рынка от 8% за сутки. На всех монетах подряд не считает: там сторона — монетка.
#   ЧЕТЫРЕ ЧИСЛА (docs/SKY.md): тейк, стоп или срок за сутки (12/30); размах; новый максимум; сторона. История: первые три видно, сторона не видна, поэтому вместо неё «как обычно бывает».
#   ОТВЕТ: «вниз» у взлёта (правило «Быстрого») и у «одна Корея горит 4 часа» (гипотеза, живой счёт с нуля), у остальных «ждём». Нет второго пункта паспорта — молчит.
#   ПАСПОРТ: что знаем; почему рынок этого не учёл; причина (Корея, новость, разгон, неизвестно); похож ли случай на прошлые; сколько ставить; когда признаём ошибку. Условия: step2/PREREG_FIRE.md, раздел 3, записаны до первой живой записи.
#   СТАКАН: на живых входах всех причин записывает, по какой цене Gate вошли бы на 50, 230 и 1000 $.
#   ОБЩАЯ ПАМЯТЬ: закрытые бумажные сделки и сверки всех модулей в одном виде, адрес /sky/memory (без ключа: там только бумага, проценты и монеты). Ночью GitHub (research/sky_night.py) складывает её с записями служб, учится и меняет модель, если новая лучше на свежих случаях.
#   НОВОСТИ: только открытые API бирж, которые сами отдают объявления программам (OKX, KuCoin, Bitget, Bithumb). Telegram и сайты не читает.
#   Telegram: ответ «вниз» и ожидание из верхней трети. О взлёте — ответом на сообщение «Быстрого», о Корее — своё сообщение и итог. Раздел на /decide. Выключатели: XSKY_ON=0, XSKY_TG=0.
import calendar, json, logging, math, os, re, statistics, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from flask import Response
import mm_scanner as mm
import xpaper, xsay, xdecide as D, xpupil as U

log = logging.getLogger("xsky")
VERSION = "xsky v1.0 · 02.01"
ON = os.environ.get("XSKY_ON", "1") == "1"; TG = os.environ.get("XSKY_TG", "1") == "1"
KEY, BRANCH, Q, COST, TP, SL, LOOK, SIZES = "sky_v1", "claude/sky-state", 900, .004, .12, .30, 1803981600, (50, 230, 1000)      # взгляд 02.03.2027, 18:00 UTC+8
LV = {4: (.0245, .061), 16: (.049, .122), 96: (TP, SL)}; HOR = {4: "час", 16: "4 часа", 96: "сутки"}
KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}; NAME = {"upbit": "Upbit", "bithumb": "Bithumb"}
SIT = {"взлёт": "взлёт без покупателей", "костёр": "костёр Кореи", "горит4": "Корея горит 4 часа", "обвал": "общий обвал"}
MISS = {"взлёт": "толпа догоняет рост, который по рынку уже продают; шортить страшно, потому что каждый седьмой рвёт выше на 30%", "горит4": "в Корее нельзя шортить, поэтому цену там держат одни покупатели, а мир идёт за ней; когда вонные деньги кончаются, держать некому"}
GUESTS = {"мировые события": None, "следы до новостей": None}                       # место для будущих приборов: функция (монета, время) → число или None
L, LOCK, M, MODEL, RING, CACHE = {"случаи": [], "огонь": {}, "стаканы": []}, threading.RLock(), {}, {}, {}, {}
esc, num, my = D.esc, xsay.num, xsay.my

# ───────────── приборы: ровно как в расчёте (step2/sky_ev.py) ─────────────
def nn(v): return v is not None and math.isfinite(v)
def fill(a):
    o, p = [], None
    for v in a: p = v if nn(v) else p; o.append(p)
    return o
def feats(B, h, mk, kr, t):
    """B — 673 свечи по 15 минут (верх, низ, конец), последняя закрылась в t; h — часы монеты; mk — рынок; kr — Корея. → 54 числа или None"""
    C = fill([x[2] for x in B]); hc = h["C"]
    if len(B) < 673 or C[-1] is None or len(hc) < 170: return None
    hr = [math.log(y / x) if nn(x) and nn(y) else 0. for x, y in zip(hc[-169:-1], hc[-168:])]; s = math.sqrt(sum(x * x for x in hr) / 7)
    if not s > 2e-3: return None
    C = [math.log(v) if v else None for v in C]; r = [0.] + [b - a if a is not None and b is not None else 0. for a, b in zip(C[:-1], C[1:])]; p = B[-1][2]
    R = lambda k: (C[-1] - C[-1 - k]) / (s * math.sqrt(k / 96)) if C[-1 - k] is not None else None; rv = lambda k: math.sqrt(sum(x * x for x in r[-k:]) * 96 / k); hi = lambda k: max(x[0] for x in B[-k:] if nn(x[0])); lo = lambda k: min(x[1] for x in B[-k:] if nn(x[1])); rw = max(rv(672), 1e-6)
    lc = [math.log(v) if v else None for v in fill(hc)]; q, b = h["Q"], h["B"]; q7 = max(sum(q[-168:]) / 7, 1.); ls = lambda k: math.log(h["LS"][-k]) if len(h["LS"]) >= k and nn(h["LS"][-k]) and h["LS"][-k] > 0 else None; lg = lambda v: math.log(v) if nn(v) and v > 0 else None
    tb = lambda k: sum(b[-k:]) / sum(q[-k:]) if sum(q[-k:]) > 0 else None; oi = lambda k: math.log(h["OI"][-1] / h["OI"][-1 - k]) if len(h["OI"]) > k and nn(h["OI"][-1]) and nn(h["OI"][-1 - k]) and h["OI"][-1] > 0 and h["OI"][-1 - k] > 0 else None
    cnt, last = 0, -99
    for i, (x, y) in enumerate(zip(lc[:-4], lc[4:])):
        if x is not None and y is not None and y - x > .12: cnt += i - last > 24; last = i
    g = time.gmtime(t); a = 2 * math.pi * (g.tm_hour + g.tm_min / 60) / 24; l1, l25 = ls(1), ls(25)
    return [R(1), R(2), R(4), R(8), R(16), R(48), R(96), R(288), R(672), lc[-1] - lc[0] if len(lc) >= 720 and lc[0] is not None else None, math.log(s), math.log(max(rv(4), 1e-5) / rw), math.log(max(rv(16), 1e-5) / rw), math.log(max(rv(96), 1e-5) / rw), math.log(hi(96) / p) / s, math.log(p / lo(96)) / s, math.log(hi(672) / p) / s, (p - lo(96)) / max(hi(96) - lo(96), 1e-12), (p - lo(672)) / max(hi(672) - lo(672), 1e-12), max(abs(x) for x in r[-96:]) / s,
            math.log(max(q[-1], 1) * 24 / q7), math.log(max(sum(q[-24:]), 1) / q7), math.log(q7), tb(1), tb(4), tb(24), oi(1), oi(4), oi(24), oi(168), l1, l1 - l25 if l1 is not None and l25 is not None else None, lg(h["TP"]), math.asinh(h["PR"] / 10) if nn(h["PR"]) else None, math.asinh(h["F"] * 1000) if nn(h["F"]) else None, math.log(max(h["age"], 1)), float(cnt), *mk, math.sin(a), math.cos(a), float(g.tm_wday >= 5), *kr]
def soft(w, b, z):
    v = [sum(x * y for x, y in zip(k, z)) + c for k, c in zip(w, b)]
    if len(v) == 1: p = 1 / (1 + math.exp(-max(-40, min(40, v[0])))); return [1 - p, p]
    m = max(v); e = [math.exp(x - m) for x in v]; return [x / sum(e) for x in e]
def predict(sit, x, model=None):
    """→ {срок: лонг, шорт (тейк, стоп, время), размах, верх, низ}; ожидание шорта 12/30; сколько приборов вне прошлого"""
    S = ((model or MODEL).get("сет") or {}).get(sit)
    if not S or not x: return None
    f = [v if nn(v) else m for v, m in zip(x, S["mu"])]; far = sum(nn(v) and not a <= v <= b for v, a, b in zip(x, S["lo"], S["hi"])); z = [(max(a, min(b, v)) - m) / (s or 1) for v, a, b, m, s in zip(f, S["lo"], S["hi"], S["m"], S["s"])]; o = {}
    for N in LV:
        T = S["задачи"][str(N)]; o[str(N)] = {k: soft(T[k]["w"], T[k]["b"], z) for k in ("лонг", "шорт")} | {k: soft(T[k]["w"], T[k]["b"], z)[1] for k in ("верх", "низ")} | {"размах": math.exp(sum(a * b for a, b in zip(T["размах"]["w"], z)) + T["размах"]["b"])}
    a, b, c = o["96"]["шорт"]; ev = a * (TP - COST) - b * (SL + COST) + c * S["срок_шорт"]; var = a * (TP - COST - ev) ** 2 + b * (SL + COST + ev) ** 2 + c * (S["срок_шорт"] - ev) ** 2 + c * S["срок_разброс"] ** 2
    return {"p": {k: {a: [round(y, 4) for y in b] if isinstance(b, list) else round(b, 4) for a, b in v.items()} for k, v in o.items()}, "ждём_денег": round(ev, 5), "келли": round(max(0., min(.05, ev / max(var, 1e-6) / 4)), 4), "далеко": far, "обычно": S["обычно"]["96"]}

# ───────────── данные ─────────────
def kl(path, **p): return U.get(f"{U.FAPI}/{path}", **p)
def coin(sy, t):
    """Свечи и люди монеты к закрытию четверти t. Открытые адреса Binance, без ключа"""
    e = t * 1000 - 1; a = kl("klines", symbol=sy, interval="15m", limit=673, endTime=e); hh = t // 3600 * 3600; k = kl("klines", symbol=sy, interval="1h", limit=720, endTime=hh * 1000 - 1)
    if not a or int(a[-1][0]) // 1000 + Q != t or len(a) < 673: return None
    def ask(f, d=None):
        try: return f()
        except U.Closed: raise
        except Exception: return d
    oi = ask(lambda: [float(x["sumOpenInterest"]) for x in U.get(f"{U.FDATA}/openInterestHist", symbol=sy, period="1h", limit=170, endTime=hh * 1000)], []); ls = ask(lambda: [float(x["longShortRatio"]) for x in U.get(f"{U.FDATA}/globalLongShortAccountRatio", symbol=sy, period="1h", limit=26, endTime=hh * 1000)], [])
    tp = ask(lambda: float(U.get(f"{U.FDATA}/topLongShortPositionRatio", symbol=sy, period="1h", limit=1, endTime=hh * 1000)[-1]["longShortRatio"])); pr = ask(lambda: 1e4 * statistics.mean(float(x[4]) for x in kl("premiumIndexKlines", symbol=sy, interval="1h", limit=24, endTime=hh * 1000 - 1))); fu = ask(lambda: sum(float(x["fundingRate"]) for x in kl("fundingRate", symbol=sy, startTime=(hh - 86400) * 1000 + 60000, endTime=hh * 1000 + 60000)))
    born = ask(lambda: int(kl("klines", symbol=sy, interval="1d", limit=1, startTime=1639526400000)[0][0]) // 1000, hh - len(k) * 3600)
    return [(float(x[2]), float(x[3]), float(x[4])) for x in a], {"C": [float(x[4]) for x in k], "Q": [float(x[7]) for x in k], "B": [float(x[10]) for x in k], "OI": oi, "LS": ls, "TP": tp, "PR": pr, "F": fu, "age": (hh - born) / 3600}
def market(now, post=None):
    """Раз в час: средний ход всех живых монет по часам за неделю, ширина, биткоин → девять чисел на последний закрытый час"""
    h = int(now) // 3600 * 3600
    if M.get("h") == h or now - h < 20 or now - CACHE.get("рын_t", 0) < 120: return M.get("v")
    CACHE["рын_t"] = now
    sy = U.symbols(now); V = {x["symbol"]: float(x["quoteVolume"]) for x in kl("ticker/24hr")}; S = [s for s in sy if V.get(s, 0) >= U.LIQ]
    def one(s):
        try: return s, [float(x[4]) for x in kl("klines", symbol=s, interval="1h", limit=170, endTime=h * 1000 - 1)]
        except U.Closed: raise
        except Exception: return s, []
    with ThreadPoolExecutor(5) as p: K = dict(p.map(one, S))
    K = {s: v for s, v in K.items() if len(v) == 170}; b = K.get("BTCUSDT")
    if len(K) < 40 or not b: return M.get("v")
    m = [statistics.mean(max(-.3, min(.3, math.log(v[i] / v[i - 1]))) for v in K.values()) for i in range(1, 170)]; c = lambda k: sum(m[-k:]); d = lambda k: math.log(b[-1] / b[-1 - k]); M.update(h=h, n=len(K), v=[c(1), c(4), c(24), c(168), d(1), d(24), d(168), sum(v[-1] > v[-25] for v in K.values()) / len(K), statistics.pstdev(m[-168:]) * math.sqrt(24)]); return M["v"]
def ticks(src):
    """Все монеты биржи одним-двумя запросами: {монета: (цена, оборот с начала дня)}"""
    g = lambda **p: U.S.get(f"{KR[src]}/ticker" + ("/all" if "quote_currencies" in p else ""), params=p, timeout=15).json()
    if src == "upbit": d = g(quote_currencies="KRW")
    else:
        if time.time() - CACHE.get("rb", 0) > 21600: CACHE.update(rb=time.time(), рынки=[x["market"] for x in U.S.get(f"{KR[src]}/market/all", timeout=15).json() if x["market"].startswith("KRW-")])
        d = [x for i in range(0, len(CACHE["рынки"]), 100) for x in g(markets=",".join(CACHE["рынки"][i:i + 100]))]
    return {x["market"][4:]: (float(x["trade_price"]), float(x["acc_trade_price"])) for x in d if x.get("trade_price")}
def kcandles(src, c, unit, n, to):
    """Свечи Кореи {начало: (цена, оборот в вонах)}"""
    p = {"market": f"KRW-{c}", "count": n, "to": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(to)) if src == "upbit" else time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(to + 32400))}; time.sleep(.13); r = U.S.get(f"{KR[src]}/candles/minutes/{unit}", params=p, timeout=15); d = r.json() if r.status_code == 200 else []
    return {calendar.timegm(time.strptime(x["candle_date_time_utc"][:19], "%Y-%m-%dT%H:%M:%S")): (float(x["trade_price"]), float(x["candle_acc_trade_price"])) for x in d} if isinstance(d, list) else {}
def usual(src, c, t):
    """Обычный час: средний оборот 168 часов, которые кончились за час до t"""
    k = kcandles(src, c, 60, 180, t); z = [v[1] for h, v in k.items() if t - 3600 - 168 * 3600 <= h <= t - 7200]; return sum(z) / 168 if z else 0.
def heat(src, c, a, t, base):
    """Оборот каждого часа костра в обычных часах, по четвертям от a до t"""
    k = kcandles(src, c, 15, min(200, (t - a) // Q + 5), t); return [sum(k.get(q - Q * j, (0, 0.))[1] for j in range(1, 5)) / max(base, 1.) for q in range(a, t + 1, Q)]
def korea(c, t, hq):
    """Пять чисел Кореи для монеты: торгуется, оборот к обычному, доля против Binance, переплата, часов с последнего костра"""
    o = [0., 0., None, None, 200.]; best = 0.; c = c[4:] if c.startswith("1000") else c; r = RING.get(t) or next((RING[q] for q in sorted(RING, reverse=True) if q <= t), {})
    for src in KR:
        x = (r.get(src) or {}).get(c)
        if not x: continue
        b = usual(src, c, t); v = heat(src, c, t, t, b)[-1]; fx = r.get("fx_" + src); o[0] = 1.; best = max(best, v)
        if fx: o[2] = (o[2] or 0) + min(v * b / fx / max(hq, 1.), 20)
        w = (r.get("мир") or {}).get(c + "USDT"); e = x[0] / fx / w - 1 - r.get("мед_" + src, 0) if fx and w else None; o[3] = e if nn(e) and abs(e) <= .6 else o[3]
        f = [q for k, z in L.get("костры", {}).items() if k == f"{src}|{c}" for q in z if q <= t]; o[4] = min(o[4], (t - max(f)) / 3600) if f else o[4]
    o[1] = math.log1p(min(best, 500)); return o

# ───────────── костёр: загорелся, горит 4 часа ─────────────
def shot(q):
    """Снимок Кореи и мира на границе четверти"""
    r = {"мир": U.prices()}
    for s in KR:
        try: r[s] = ticks(s)
        except Exception as e: log.info("xsky: %s: %s", s, type(e).__name__); continue
        b, w = r[s].get("BTC"), r["мир"].get("BTCUSDT")
        if b and w: fx = b[0] / w; z = [x[0] / fx / r["мир"][c + "USDT"] - 1 for c, x in r[s].items() if r["мир"].get(c + "USDT")]; z = [v for v in z if abs(v) < .6]; r["fx_" + s] = fx; r["мед_" + s] = statistics.median(z) if z else 0.
    RING[q] = r; [RING.pop(k) for k in sorted(RING)[:-6]]
def light(q, G):
    """Загорелся: оборот часа ≥ 5 обычных и ≥ 300 тыс. $, цена в вонах за час ≥ +3%, у монеты есть Gate и Binance"""
    R = [RING.get(q - Q * j) for j in range(5)]; o = []
    if not all(R): return o
    for s in KR:
        if not all(s in r and "fx_" + s in r for r in R): continue
        fx, md = R[0]["fx_" + s], R[0]["мед_" + s]
        for c, (px, acc) in R[0][s].items():
            A = [r[s].get(c) for r in R]; w = [r["мир"].get(c + "USDT") for r in (R[0], R[4])]
            if not all(A) or not all(w) or c not in G or px / A[4][0] - 1 < .03: continue
            v = sum(a[1] - b[1] if a[1] >= b[1] else a[1] for a, b in zip(A[:4], A[1:]))
            if v / fx < 3e5 or abs(px / fx / w[0] - 1 - md) > .35 or any(q - z < 86400 for z in L.setdefault("костры", {}).get(f"{s}|{c}", [])): continue
            b = usual(s, c, q)
            if b <= 0 or v < 5 * b or not kcandles(s, c, 60, 1, q - 14 * 86400): continue
            z = L["костры"].setdefault(f"{s}|{c}", []); z.append(q); del z[:-5]; f = {"c": c, "б": s, "t": q, "база": b, "корея": px / A[4][0] - 1, "мир": w[0] / w[1] - 1, "раз": v / b}; f["одна"] = f["корея"] - f["мир"] >= .02; L["огонь"][f"{s}|{c}"] = f; o.append(f)
    return o
def burn(q):
    """Кто горит четыре часа подряд; кто погас, из списка уходит"""
    o = []
    for k, f in list(L["огонь"].items()):
        n = (q - f["t"]) // Q
        try: v = heat(f["б"], f["c"], f["t"], q, f["база"])
        except Exception: continue
        if any(x < 5 for x in v[1:]) or n > 16: L["огонь"].pop(k)
        elif n == 16: L["огонь"].pop(k); o.append(f | {"раз": v[-1]})
    return o

# ───────────── паспорт ─────────────
def feeds(now):
    """Объявления бирж через их открытые API: [(время, откуда, заголовок)]"""
    if now - CACHE.get("нов_t", 0) < 600: return CACHE["нов"]
    j = lambda u, **p: U.S.get(u, params=p, timeout=12).json(); o = []
    for n, f in (("OKX", lambda: [(int(x["pTime"]) / 1000, x["title"]) for d in j("https://www.okx.com/api/v5/support/announcements", page=1)["data"] for x in d["details"]]), ("KuCoin", lambda: [(x["cTime"] / 1000, x["annTitle"]) for x in j("https://api.kucoin.com/api/v3/announcements", pageSize=50, currentPage=1, lang="en_US")["data"]["items"]]),
                 ("Bitget", lambda: [(int(x["cTime"]) / 1000, x["annTitle"]) for x in j("https://api.bitget.com/api/v2/public/annoucements", language="en_US")["data"]]), ("Bithumb", lambda: [(calendar.timegm(time.strptime(x["published_at"][:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")) - 32400, x["title"]) for x in j("https://api.bithumb.com/v1/notices", count=20)])):
        try: o += [(t, n, str(x)[:160]) for t, x in f()]
        except Exception as e: log.info("xsky: объявления %s: %s", n, type(e).__name__)
    CACHE.update(нов=o, нов_t=now); return o
def news(c, t):
    c = c[4:] if c.startswith("1000") else c; return next(((a, n, x) for a, n, x in sorted(feeds(time.time()), reverse=True) if t - 43200 <= a <= t + 60 and re.search(rf"(?<![A-Za-z0-9]){re.escape(c)}(USDT)?(?![A-Za-z0-9])", x)), None)
def cause(x, n):
    """Корея, новость, разгон или неизвестно"""
    k, sh, oi = x[50], x[51], x[27]; heat_ = math.expm1(k or 0)
    if heat_ >= 5 and (sh or 0) >= 1: return "Корея", f"оборот в Корее в {heat_:.0f} раз выше обычного и больше, чем на Binance"
    if n: return "новость", f"{n[1]}: «{n[2][:90]}»"
    if (oi or 0) >= math.log(1.15): return "разгон", f"за 4 часа позиций больше на {100 * math.expm1(oi):.0f}%, объявлений нет"
    return "неизвестно", "ни Кореи, ни объявления, ни разгона позиций не видно"
def passport(g, x, far, n):
    w, why = cause(x, n); miss = MISS.get(g["сит"]) if g["сит"] == "взлёт" or g.get("одна") else None; k = g["келли"]
    return {"знаем": g["знаем"], "не_учёл": miss, "причина": w, "видно": why, "похож": "похож на прошлые" if far <= 3 else f"непохож: {far} приборов из 54 за краем прошлого", "ставить": k if miss else 0., "ошибка": f"цена {num(g['px'] * (1 + SL))} или срок {my(g['t'] + 86400, '%d.%m %H:%M')}; причину закрою, если 30 таких сделок дадут минус", "гости": {k: (f(g["c"], g["t"]) if f else None) for k, f in GUESTS.items()}}
def book(c):
    """По какой цене Gate вошли бы в шорт на 50, 230 и 1000 $: средняя цена по заявкам покупателей против середины"""
    k = U.get(f"{U.GATE}/contracts/{c}_USDT"); m = float(k.get("quanto_multiplier") or 1) or 1.; b = U.get(f"{U.GATE}/order_book", contract=f"{c}_USDT", limit=100); B = [(float(x["p"]), float(x["s"]) * m) for x in b["bids"]]; mid = (B[0][0] + float(b["asks"][0]["p"])) / 2; o = {"середина": mid, "спред": float(b["asks"][0]["p"]) / B[0][0] - 1}
    for s in SIZES:
        left, got = float(s), 0.
        for p, v in B:
            z = min(left, p * v); got += z / p; left -= z
            if left <= 1e-9: break
        o[str(s)] = round(1 - s / got / mid, 6) if left <= 1e-9 else None
    return o

# ───────────── случай: запись и сверка ─────────────
def add(sit, c, sy, t, px, G=None, **more):
    """Новый случай. Нет данных или модели — пишу, чего не хватило, и молчу"""
    i = f"{sit}-{c}-{t}"
    if any(g["id"] == i for g in L["случаи"]): return None
    d = coin(sy, t); mk = market(time.time())
    if not d or not mk: raise ValueError("нет свечей" if not d else "нет рынка")
    B, h = d
    if sit != "взлёт" and sum(h["Q"][-168:]) / 7 < U.LIQ: raise ValueError("мало оборота")
    x = feats(B, h, mk, korea(sy[:-4], t, h["Q"][-1]), t); p = predict(sit, x)
    if not p: raise ValueError("мало истории" if not x else "нет модели")
    g = dict(id=i, сит=sit, c=c, sy=sy, t=t, px=px, x=[round(v, 5) if nn(v) else None for v in x], **p, **more); q = B[-1][2]; g["верх"], g["низ"] = max(v[0] for v in B[-96:]) / q, min(v[1] for v in B[-16:]) / q
    g["паспорт"] = passport(g, x, g["далеко"], news(sy[:-4], t)); g["ответ"] = "вниз" if g["паспорт"]["не_учёл"] else "ждём"; lim = ((MODEL.get("сет") or {}).get(sit) or {}).get("порог"); g["громко"] = int(g["ответ"] == "вниз" and lim is not None and g["ждём_денег"] >= max(lim, 0)); g["модель"] = MODEL.get("номер"); L["случаи"].append(g); return g
def outcome(g, N, K):
    """Исход за N четвертей по свечам Gate [(начало, верх, низ, конец)]: обе границы в одной свече — стоп"""
    K = [k for k in K if g["t"] <= k[0] < g["t"] + N * Q]; p = g["px"]; tp, sl = LV[N]
    if len(K) < .9 * N: return None
    def race(s):
        for k in K:
            u, d = (k[1] >= p * (1 + tp), k[2] <= p * (1 - sl)) if s > 0 else (k[2] <= p * (1 - tp), k[1] >= p * (1 + sl))
            if d: return -1, k[0] + Q
            if u: return 1, k[0] + Q
        return 0, K[-1][0] + Q
    c = [p] + [k[3] for k in K]; (a, _), (b, e) = race(1), race(-1); m = c[-1] / p - 1
    return dict(ход=round(m, 5), лонг=a, шорт=b, шорт_ход=round(tp if b > 0 else -sl if b < 0 else -m, 5), конец=e, размах=round(math.sqrt(sum(math.log(y / x) ** 2 for x, y in zip(c[:-1], c[1:]))), 5), верх=int(max(k[1] for k in K) >= p * g["верх"] * 1.0001), низ=int(min(k[2] for k in K) <= p * g["низ"] * .9999))
def gate15(c, a, b): return sorted((int(x["t"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in U.get(f"{U.GATE}/candlesticks", contract=f"{c}_USDT", interval="15m", **{"from": int(a), "to": int(b) - 1}))
def settle(now, src=None, pay=None):
    ch = False
    for g in L["случаи"]:
        F = g.setdefault("факт", {})
        for N in LV:
            if str(N) in F or now < g["t"] + N * Q + 75: continue
            try: z = outcome(g, N, (src or gate15)(g["c"], g["t"], g["t"] + N * Q))
            except U.Closed: raise
            except Exception as e: log.info("xsky: сверка %s: %s", g["c"], type(e).__name__); z = None
            if z is None and now < g["t"] + N * Q + 21600: continue
            if z and N == 96: f = (pay or U.fund)(g["c"], g["t"], z["конец"]); z["фандинг"] = f; z["итог"] = round(z["шорт_ход"] - COST + (f or 0), 5)
            F[str(N)] = z or {"нет": 1}; ch = True
    return ch

# ───────────── общая память ─────────────
def memory(since=0):
    """Закрытые бумажные сделки и сверки модулей сервера в одном виде. Настоящих сделок, сумм и ключей здесь нет"""
    m = sys.modules.get; o = []; put = lambda **k: o.append({a: b for a, b in k.items() if b is not None}); Z = lambda n: m(n).L if m(n) else {}
    for g in Z("xfast").get("log", []):
        f = g.get("факт") or {}
        if "итог" in f: put(id="быстрый-" + g["id"], м="Быстрый", г=g["в"], c=g["c"], t=g["t"], T=f["t"], s=-1, итог=f["итог"], чем=f.get("почему"))
    for g in Z("xpupil").get("log", []):
        f = g.get("факт") or {}
        if "итог" in f: put(id=f"ученик-{g['c']}-{g['вид']}-{g.get('t0')}", м="Ученик", г=g["вид"], c=g["c"], t=g.get("t") or g.get("t0"), T=g.get("T"), s=-1, итог=f["итог"])
    for g in Z("xhelm").get("done", []):
        for k in ("простая", "стрелка"):
            if g.get(k): put(id=f"счёт-{g['id']}-{k}", м="Счёт", г=f"{g['вид']}, {k}", c=g["c"], t=g["t"], T=g[k]["t"], s=-1, итог=g[k]["итог"], чем=g[k].get("почему"))
    for g in Z("xbest").get("log", []) or []:
        f = g.get("факт") or {}
        if f.get("итог") is not None: put(id=f"лучшие-{g['вид']}-{g['c']}-{g['t']}", м="Лучшие ситуации", г=g["вид"], c=g["c"], t=g["t"], T=g["T"], s=-1, p=g.get("p"), итог=f["итог"], верно=int(f["итог"] > 0))
    for g in Z("xmind").get("log", []) or []:
        f = g.get("факт") or {}
        if f.get("сбылось") is not None: put(id=f"мозг-{g['id']}", м="Мозг", г=g.get("code"), c=g["c"], t=g["t"], T=g["T"], s=g.get("s"), p=g.get("p"), итог=f.get("итог"), верно=int(bool(f["сбылось"])))
    for g in Z("xminute").get("log", []) or []:
        if g.get("верно") is not None: put(id=f"выплата-{g.get('c')}-{g.get('T')}", м="Минута выплаты", г=g.get("ступень"), c=g.get("c"), t=g.get("t") or g.get("T"), T=g.get("T"), s=g.get("s"), p=g.get("p"), верно=int(bool(g["верно"])), итог=g.get("бумага_5с"))
    for k, g in (Z("xcurio").get("закрыто") or {}).items(): put(id=f"загадка-{k}", м="Любопытство", г="загадка", t=g.get("t"), вопрос=str(g.get("вопрос"))[:160], ответ=g.get("ответ"), почему=str(g.get("почему"))[:160])
    for i, g in enumerate(Z("xlab").get("finds") or []): put(id=f"лаборатория-{i}", м="Лаборатория", г="находка", t=Z("xlab").get("t") or 1765600000, ответ={k: v for k, v in g.items() if isinstance(v, (int, float, str))}, верно=(1 if str(g.get("вердикт", "")).startswith("✅") else None))
    K = Z("xupbit")
    for g in K.get("fev", []) or []:
        for h in ("1ч", "24ч", "72ч"):
            if h in (g.get("r") or {}): put(id=f"метка-{g['src']}-{g['coin']}-{g['flag']}-{g['t']}-{h}", м="Метки Кореи", г=f"{g['src']}, {g['flag']}, {h}", c=g["coin"], t=g["t"], T=g["t"] + 3600 * int(h[:-1]), s=-1, итог=round(g["r"][h] / 100, 5))
    for n, l in (("pump_sig", "Корейский памп"), ("prem", "Корейская переплата")):
        for g in K.get(n, []) or []:
            for h in ("24ч", "72ч"):
                if isinstance(g.get("r"), dict) and h in g["r"]: put(id=f"{n}-{g.get('src')}-{g.get('coin')}-{g.get('t')}-{h}", м=l, г=h, c=g.get("coin"), t=g.get("t"), s=-1, итог=round(g["r"][h] / 100, 5))
    for g in L["случаи"]:
        F = g.get("факт") or {}
        if "96" in F and "нет" not in F["96"]: put(id="синоптик-" + g["id"], м="Синоптик", г=g["сит"], c=g["c"], t=g["t"], T=g["t"] + 86400, s=-1 if g["ответ"] == "вниз" else 0, p=g["p"]["96"]["шорт"][0], итог=F["96"]["итог"], верно=int(F["96"]["шорт"] > 0), x=g["x"], факт=F, pp=g["p"], модель=g.get("модель"), одна=g.get("одна"))
    return [r for r in o if (r.get("T") or r.get("t") or 0) >= since]
def marks(now):
    """Метки Upbit по своим записям с 29.11 (база событий xbase): лонг на час и на 4 часа после 0,4%"""
    if now - CACHE.get("метки_t", 0) < 21600: return
    CACHE["метки_t"] = now; B = {}
    try: R = xpaper.q("SELECT sub, p0, m, t FROM base_ev WHERE kind = 'kr_flag' AND sub LIKE 'upbit:%%' AND p0 > 0", (), fetch=True) or []
    except Exception as e: log.info("xsky: метки: %s", type(e).__name__); return
    for sub, p0, m, t in R:
        try: m = json.loads(m or "{}")
        except ValueError: continue
        for h in ("1h", "4h", "24h"):
            if m.get(h) and m[h][0]: B.setdefault(sub[6:], {}).setdefault(h, []).append(m[h][0] / p0 - 1 - COST)
    L["метки"] = {k: {h: [len(v), round(statistics.mean(v), 5), round(statistics.mean(v) / (statistics.stdev(v) / math.sqrt(len(v))), 2) if len(v) > 9 and statistics.stdev(v) > 0 else None] for h, v in z.items()} for k, z in B.items()}

# ───────────── Telegram ─────────────
def hundred(v): return f"{100 * v:.0f}"
def four(g):
    p = g["p"]["96"]; a, b, c = p["шорт"]; return [f"Тейк −12% раньше стопа +30%: {hundred(a)} из 100, стоп {hundred(b)}, выйдет срок {hundred(c)}", f"Размах за сутки: около {hundred(p['размах'])}%", f"Новый максимум за сутки: {hundred(p['верх'])} из 100"]
def note(g): return "\n".join([f"🌦 {g['c']}: погода на сутки", "Бумага, синоптик.", *four(g), f"Причина: {g['паспорт']['причина']}."])
def hello(g): return "\n".join([f"🌦 {g['c']} ВНИЗ", "Бумага, гипотеза.", f"Почему: {g['знаем']}.", f"Вход: {num(g['px'])}", f"Тейк: {num(g['px'] * (1 - TP))} (−12%)", f"Стоп: {num(g['px'] * (1 + SL))} (+30%)", f"Не позже: {my(g['t'] + 86400, '%d.%m, %H:%M')} (UTC+8)", *four(g)])
def bye(g):
    z = g["факт"]["96"]; r = z["итог"]; a = g["p"]["96"]["шорт"]; return "\n".join([f"{'✅' if r > 0 else '❌'} {g['c']}: {'взяли' if r > 0 else 'потеряли'} {D.pc(abs(r)).lstrip('+')}", f"Бумага, синоптик. Вышли: {'тейк' if z['шорт'] > 0 else 'стоп' if z['шорт'] < 0 else 'срок'}, {my(z['конец'])} (UTC+8).", f"Говорил: тейк {hundred(a[0])}, стоп {hundred(a[1])}, срок {hundred(a[2])} из 100. Размах ждал {hundred(g['p']['96']['размах'])}%, вышел {hundred(z['размах'])}%."])
def speak(now, post=None):
    post = post or (lambda t, r=None: xsay.post(t, "xfast", r)); ch = False                 # тем же голосом, что «Быстрый»: он у владельца уже разрешён
    for g in L["случаи"]:
        if not g.get("громко"): continue
        if "tg" not in g and now - g["t"] < 1500:
            F = sys.modules.get("xfast"); r = next((x.get("tg") for x in F.L["log"] if x["id"] == g.get("связь")), None) if g["сит"] == "взлёт" and F else None
            if g["сит"] == "взлёт" and not r: continue
            i = post(note(g) if r else hello(g), r)
            if i: g["tg"] = i; ch = True
        elif g.get("tg") and g["сит"] != "взлёт" and not g.get("сказал") and "итог" in (g.get("факт") or {}).get("96", {}) and now - g["t"] < 86400 + 21600:
            if post(bye(g), g["tg"]): g["сказал"] = 1; ch = True
    return ch

# ───────────── круг ─────────────
def surges(now):
    F = sys.modules.get("xfast"); ids = {g.get("связь") for g in L["случаи"]}; return [g for g in (F.L["log"] if F else []) if g["в"] == "Е" and now - g["t"] < 1200 and g["id"] not in ids and g["id"] not in L.setdefault("пропуск", {})]
def books(now):
    """Стакан на входах всех причин, не позже двух минут"""
    H = sys.modules.get("xhelm"); F = sys.modules.get("xfast"); have = {b["id"] for b in L["стаканы"]}; W = [(f"взлёт-{g['id']}", g["c"], "взлёт", g["t"]) for g in (F.L["log"] if F else []) if g["в"] == "Е"] + [(g["id"], g["c"], g["вид"], g["t"]) for g in (H.L["open"] if H else []) if g["вид"] != "взлёт"] + [(g["id"], g["c"], "Корея", g["t"]) for g in L["случаи"] if g["сит"] == "горит4" and g["ответ"] == "вниз"]; ch = False
    for i, c, k, t in W:
        if i in have or not 0 <= now - t < (240 if k == "Корея" else 120): continue
        try: L["стаканы"].append(dict(id=i, c=c, вид=k, t=int(now), **book(c))); ch = True
        except U.Closed: raise
        except Exception as e: log.info("xsky: стакан %s: %s", c, type(e).__name__)
    L["стаканы"] = L["стаканы"][-1000:]; return ch
def crash(now):
    """Общий обвал: средняя монета за сутки −8% и ниже, не чаще раза в двое суток. Модель внутри обвала хуже «как обычно», поэтому только запись"""
    v = M.get("v")
    if not v or math.expm1(v[2]) > -.08 or now - L.get("обвал_t", 0) < 172800: return False
    L["обвал_t"] = int(now); L.setdefault("обвалы", []).append({"t": M["h"], "ход": round(math.expm1(v[2]), 4)}); return True
def after(now):
    """Что стало со средней монетой через сутки после обвала"""
    ch = False
    for o in L.get("обвалы", []):
        if "дальше" not in o and M.get("h") and o["t"] + 86400 <= M["h"] <= o["t"] + 90000: o["дальше"] = round(math.expm1(M["v"][2]), 4); ch = True
    return ch
def refresh(now, d=None):
    if now - CACHE.get("мод_t", 0) < 600 and not d: return False
    CACHE["мод_t"] = now; CACHE["sha"], n = (None, d) if d else xsay.fresh(BRANCH, "sky.json", CACHE.get("sha"))
    if n and n.get("сет"): MODEL.clear(); MODEL.update(n); return True
    return False
def step(now=None, G=None, post=None):
    """Каждые 10 секунд: новые входы и стакан; каждую четверть часа: костры и сверка"""
    now = now or time.time(); q = int(now) // Q * Q; ch = refresh(now); L.setdefault("start", int(now)); L["t"] = int(now); L.pop("err", None); ch = False
    ch |= books(now); market(now); ch |= crash(now) | after(now); J = [("взлёт", g["c"], int(g["t"]) // Q * Q, g["px"], dict(связь=g["id"], знаем=f"за час взлетела на {100 * g['час']:.0f}%, а по рынку покупают {100 * g['покупки']:.0f} из 100 $")) for g in surges(now)]
    if L.get("q") != q and now - q >= 6:
        L["q"] = q; shot(q); G = G or U.gate(); hot = light(q, G)
        for s, F in (("костёр", hot), ("горит4", burn(q))):
            for f in F:
                old = [g["t"] for g in L["случаи"] if g["c"] == f["c"] and g["сит"] == s]
                if f["c"] in G and not any(q - z < 43200 for z in old): J.append((s, f["c"], q, G[f["c"]][0], dict(коротко=f"{NAME[f['б']]} ×{f['раз']:.0f}", б=f["б"], одна=bool(f["одна"]), знаем=(f"{NAME[f['б']]} горит 4 часа подряд, оборот часа в {f['раз']:.0f} раз выше обычного, Корея обогнала мир" if s == "горит4" and f["одна"] else f"на {NAME[f['б']]} оборот часа в {f['раз']:.0f} раз выше обычного, цена там {D.pc(f['корея'], 0)} за час, в мире {D.pc(f['мир'], 0)}"))))
        ch = True
    for s, c, t, px, more in J:
        try: add(s, c, next((x for x, b in U.symbols(now).items() if U.twin(b, {c: 1}) == c), c + "USDT"), t, px, **more); ch = True
        except U.Closed: raise
        except Exception as e:
            log.info("xsky: %s %s: %s", s, c, repr(e)[:120])
            if more.get("связь") and (now - t > 900 or str(e) in ("мало истории", "нет модели")): L.setdefault("пропуск", {})[more["связь"]] = str(e)[:60]
    ch |= books(now); ch |= settle(now); marks(now); L["случаи"] = L["случаи"][-3000:]; L["пропуск"] = dict(list(L.get("пропуск", {}).items())[-200:])
    return bool((speak(now, post) if TG or post else False) | ch)
KEEP = ("случаи", "огонь", "костры", "стаканы", "start", "обвал_t", "обвалы", "метки", "пропуск")
def load(): r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1
def save():
    if L.get("loaded"):
        with LOCK: js = json.dumps({k: L[k] for k in KEEP if k in L}, ensure_ascii=False)
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, js))
def loop():
    time.sleep(260)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xsky load"); time.sleep(60)
    while True:
        try:
            with LOCK: ch = step()
            if ch: save()
        except U.Closed as e: L["err"] = str(e); time.sleep(60)
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xsky"); time.sleep(20)
        time.sleep(10)

# ───────────── раздел на /decide ─────────────
def closed(): return [g for g in L["случаи"] if "итог" in (g.get("факт") or {}).get("96", {})]
def status(now):
    if not L.get("t"): return "Первый взгляд ещё не прошёл."
    return f"{my(L['t'], '%d.%m %H:%M')} UTC+8." + (f" ⚠️ Молчит {(now - L['t']) / 60:.0f} минут." if now - L["t"] > 1500 else "") + (f" Сбой: {L['err']}." if L.get("err") else "") + ("" if MODEL.get("сет") else " Модель ещё не прочитана.")
def card(g):
    p = g["p"]["96"]; a, b, c = p["шорт"]; o = g["обычно"]; s = g["паспорт"]; V = (("Тейк, стоп, срок", f"{hundred(a)}, {hundred(b)}, {hundred(c)}"), ("Размах за сутки", f"{hundred(p['размах'])}%"), ("Новый максимум", f"{hundred(p['верх'])} из 100"), ("Обычно ниже", f"{hundred(o[0])} из 100"))
    P = [("Когда", f"{my(g['t'], '%d.%m %H:%M')}, вход {num(g['px'])}"), ("Причина", f"{s['причина']}: {s['видно']}"), ("Рынок не учёл", s["не_учёл"]), ("Случай", s["похож"]), ("Ставить", f"{D.pc(s['ставить'], 1).lstrip('+')} счёта, на бумаге"), ("Ошибка", s["ошибка"]), ("Будущие приборы", "; ".join(f"{k}: {'нет прибора' if v is None else v}" for k, v in s["гости"].items()))]
    return f"<div class=c><b>{esc(g['c'])} 🔻 вниз.</b> {esc(g['знаем'][0].upper() + g['знаем'][1:])}.<div class=g>" + "".join(f"<div class=m>{k}<b>{esc(v)}</b></div>" for k, v in V) + "</div><details><summary class=m>Паспорт</summary>" + "".join(f"<div class=m><b>{k}.</b> {esc(v[0].upper() + v[1:])}.</div>" for k, v in P if v) + "</details></div>"
def honest():
    """Сказал — сбылось на живых случаях"""
    Z = closed(); o = []
    for n, f, h in (("Тейк раньше стопа", lambda g: g["p"]["96"]["шорт"][0], lambda z: z["шорт"] > 0), ("Стоп", lambda g: g["p"]["96"]["шорт"][1], lambda z: z["шорт"] < 0), ("Новый максимум", lambda g: g["p"]["96"]["верх"], lambda z: z["верх"]), ("Размах, середина", None, None)):
        if f: o.append((n, f"{hundred(statistics.mean(map(f, Z)))} из 100", f"{hundred(statistics.mean(float(h(g['факт']['96'])) for g in Z))} из 100"))
        else: o.append((n, f"{hundred(statistics.median(g['p']['96']['размах'] for g in Z))}%", f"{hundred(statistics.median(g['факт']['96']['размах'] for g in Z))}%"))
    return D.tab((f"Случаев {len(Z)}", "Сказал", "Сбылось"), o, "n")
def depth():
    o = []
    for k in ("взлёт", "Корея", "листинг", "снятие"):
        B = [b for b in L["стаканы"] if b["вид"] == k]
        if B: o.append((k, str(len(B)), *(D.pc(statistics.mean(v), 2).lstrip("+") if (v := [b[str(s)] for b in B if b.get(str(s)) is not None]) else "не хватило" for s in SIZES)))
    return "<h3>Сколько теряем на входе</h3>" + D.tab(("Причина", "Входов", *(f"{s} $" for s in SIZES)), o, "n") if o else ""
def section(now=None):
    now = now or time.time(); A = [g for g in L["случаи"] if now < g["t"] + 86400]; d = sorted((g for g in A if g["ответ"] == "вниз"), key=lambda g: -g["t"]); w = sorted((g for g in A if g["ответ"] != "вниз"), key=lambda g: -g["t"]); Z = closed(); K = [g["факт"]["96"]["итог"] for g in Z if g["сит"] == "горит4" and g["ответ"] == "вниз"]
    b = f"<h2>🌦 Синоптик</h2><div class=m>{esc(status(now))} Бумага: настоящих сделок нет, чужих сделок не меняю.</div>" + ("<div class=m>Из 100 таких случаев за сутки: сколько дойдёт до тейка −12%, сколько до стопа +30%, сколько останется до срока.</div>" if A else "") + "".join(card(g) for g in d[:4])
    if w: b += "<h3>⏳ Ждём: почему рынок ошибся, не знаю</h3>" + D.tab(("Монета", "Тейк, стоп, срок", "Размах", "Макси\u00adмум", "Корея, оборот"), [(g["c"], ", ".join(hundred(v) for v in g["p"]["96"]["шорт"]), f"{hundred(g['p']['96']['размах'])}%", hundred(g["p"]["96"]["верх"]), g.get("коротко") or g["знаем"]) for g in w[:6]])
    if not A: b += "<div>Сейчас ни взлёта без покупателей, ни костра Кореи: молчу.</div>"
    if len(Z) >= 5: b += "<h3>Сказал и сбылось</h3>" + honest()
    b += f"<div class=m>«Одна Корея горит 4 часа»: закрыто {len(K)} из 60" + (f", в среднем {D.pc(statistics.mean(K))} на сделку" if K else "") + ". Гипотеза, счёт с нуля.</div>" + depth(); V = MODEL.get("голоса") or []; n = MODEL.get("память") or {}
    if V: b += "<details><summary>Кому верить: общая память</summary>" + D.tab(("Голос", "Сверок", "Говорил", "Сбылось"), [(v["имя"], str(v["n"]), f"{hundred(v['говорил'])} из 100", f"{hundred(v['сбылось'])} из 100") for v in V[:20]], "n") + f"<div class=m>Записей в памяти: {n.get('записей', 0)}. Ночью модель учится на них. Сейчас работает номер {MODEL.get('номер', '—')}, {esc(MODEL.get('суд_словами', 'новая ещё не доказала, что лучше'))}.</div></details>"
    if L.get("метки"): b += "<details><summary>Метки Upbit по своим записям: лонг после 0,4%</summary>" + D.tab(("Метка", "Случаев", "Час", "4 часа"), [(k, str(max(v[0] for v in z.values())), *(D.pc(z[h][1], 2) if h in z else "—" for h in ("1h", "4h"))) for k, z in sorted(L["метки"].items())], "n") + "</details>"
    return b
@mm.app.route("/sky/memory")
def sky_memory():
    """Для ночной учёбы на GitHub. Только бумага: ни сумм, ни настоящих сделок, ни ключей. Отдаю из запаса, считаю не чаще раза в 10 минут"""
    if time.time() - CACHE.get("пам_t", 0) > 600:
        try: CACHE["пам"] = json.dumps({"t": int(time.time()), "версия": VERSION, "записи": memory()}, ensure_ascii=False); CACHE["пам_t"] = time.time()
        except RuntimeError: log.info("xsky: память менялась, отдаю прежнюю")
    return Response(CACHE.get("пам", "{}"), mimetype="application/json")

if ON: threading.Thread(target=loop, daemon=True, name="xsky").start()
