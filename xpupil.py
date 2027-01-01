# xpupil.py — 🎓 УЧЕНИК (01.01.2027). Второй бумажный счёт рядом с «Решением». Ловит взлёт без покупателей на любой четверти часа, ведёт каждый вид входа отдельно и учится на промахах. НИЧЕГО НЕ ТОРГУЕТ.
#   ОТКУДА (docs/PUPIL.md, условия step2/PREREG_PUPIL.md): из 421 индикатора и миллиона сочетаний после издержек выжила одна связь: линия цены кричит «вверх», а по рынку в эту минуту продают не меньше, чем покупают.
#   ПРАВИЛО: за 4 часа от 5 обычных ходов против рынка, последний час от +6%, рыночных покупок в нём не больше 50% → через 15 минут шорт на 24 часа. Стопа нет: в проверке он отнимал больше, чем спасал. Защита — ставка 5% счёта.
#   ВИДЫ: частый (+6…9%, только солисты), обычный (+9…20%), резкий (от +20%). У каждого свой счёт и доверие. Рядом случайная монета и обратная стрелка.
#   ПРОБА «толпа»: раз в сутки среди солистов верхние 20% и по лонгам к шортам, и по обороту дня к 20 дням → шорт на неделю. У хора и подпевающих та же связь даёт ноль. Найдена после перебора, поэтому доля 0, отдельный счёт, в экзамен и Telegram не входит.
#   УЧЁБА: раз в сутки сверка; из закрытых сделок рождаются связи («хуже ли, когда…»), у новой связи счёт с нуля. Правила экзамена задним числом не меняются: 01.05.2027 или 100 закрытых.
#   ИСТОЧНИК: открытый адрес Binance, без ключа; цены входа и выхода — Gate. Закрыт для страны — не обхожу, просто молчу. Раз в 15 минут один запрос цен всех монет, свечи только у тех, кто рванул.
#   Страница: раздел «Ученик» на /decide, подробно /decide/pupil (и /decide/pupil/log). Telegram: вместе с «Решением» не больше десяти в день, и только о монетах, о которых не говорит «Быстрый»; итоги — на странице. Выключатель XPUPIL_ON=0.
import json, logging, math, os, random, statistics, sys, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay, xdecide as D

log = logging.getLogger("xpupil")
VERSION = "xpupil v1.1 · 02.01"
ON = os.environ.get("XPUPIL_ON", "1") == "1"
FAPI, FDATA, GATE = "https://fapi.binance.com/fapi/v1", "https://fapi.binance.com/futures/data", "https://api.gateio.ws/api/v4/futures/usdt"
Q, HOLD, COST, STAKE, MAXN, LIQ, KEY = 900, 86400, .004, .05, 10, 3e6, "pupil_v1"; END, NEED, WARM = 1809129600, 100, 40     # 01.05.2027; сделок для решения; вес истории в доверии
STAB = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "USDE", "USD1", "BTCDOM", "XAUT", "PAXG", "EUR"}
# вид: от, до, остаток после издержек на истории 2022–2026 (на сделку), доля в плюсе, t, случаев, худшая сделка, случаев в месяц в 2026
KIND = {"резкий": dict(имя="Резкий взлёт, час от +20%", lo=.20, hi=9, h=(.0673, .73, 5.4, 336, -.99, 14)), "обычный": dict(имя="Обычный взлёт, час +9…20%", lo=.09, hi=.20, h=(.0324, .70, 4.5, 931, -2.05, 34)),
        "частый": dict(имя="Частый взлёт солиста, час +6…9%", lo=.06, hi=.09, h=(.0225, .66, 2.4, 483, -1.51, 23), мир=2),
        "толпа": dict(имя="Толпа купила солиста, неделя вниз", lo=9, hi=9, h=(.0168, .62, 1.9, 2087, -7.20, 39), мир=2, срок=7 * 86400, проба=True)}                       # у хора и у подпевающих частый взлёт дохода не оставил
WORLD = ("хор", "подпевает", "солист"); FEAT = {"rsi": "RSI на часе", "полоса": "место в полосах Боллинджера", "сутки": "рост за сутки", "позиции": "прирост позиций за 4 часа", "толпа": "лонгов на один шорт", "фандинг": "фандинг", "покупки": "доля покупок", "хор": "доля рынка в движении", "размах": "обычный дневной размах"}
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; L, LOCK = {"log": [], "ждут": [], "links": [], "ring": []}, threading.RLock()
class Closed(Exception): pass

def get(u, **p):
    r = S.get(u, params=p, timeout=15)
    if r.status_code in (403, 451): raise Closed(f"Binance не отдаёт данные отсюда (код {r.status_code})")       # закрыто для страны — не обхожу
    if r.status_code in (418, 429): raise Closed(f"Binance просит подождать (код {r.status_code})")
    r.raise_for_status(); return r.json()
def symbols(now):
    if now - L.get("sym_t", 0) > 21600 or not L.get("sym"): L["sym"] = {x["symbol"]: x["baseAsset"] for x in get(f"{FAPI}/exchangeInfo")["symbols"] if x.get("quoteAsset") == "USDT" and x.get("contractType") == "PERPETUAL" and x.get("status") == "TRADING" and x.get("underlyingType", "COIN") == "COIN" and x["baseAsset"] not in STAB}; L["sym_t"] = now
    return L["sym"]
def prices(): return {x["symbol"]: float(x["price"]) for x in get(f"{FAPI}/ticker/price")}
def gate(): return {x["contract"][:-5]: (float(x.get("highest_bid") or x["last"]), float(x.get("lowest_ask") or x["last"]), float(x.get("volume_24h_quote") or 0)) for x in get(f"{GATE}/tickers") if x.get("contract", "").endswith("_USDT") and float(x.get("last") or 0) > 0}
def twin(b, G):
    for x in (b, *(b[len(k):] for k in ("1000000", "1000", "1M") if b.startswith(k))):
        if x in G: return x
def fund(c, a, b):
    try: return sum(float(x["r"]) for x in get(f"{GATE}/funding_rate", contract=f"{c}_USDT", limit=100, **{"from": int(a), "to": int(b)}) if a < int(x["t"]) <= b)
    except Exception: return None

# ───────────── признаки: ровно как в проверке (step2/rise2.py, two_lib.py) ─────────────
def share(a, b, e):
    """доля хора: ходы по 4 часа за 30 суток против «биткоин и эфир поровну», размах рынка 1%"""
    r = [[math.log(y / x) for x, y in zip(v[:-1], v[1:])] for v in (a, b, e)]; n = min(map(len, r))
    if n < 150: return None
    y = r[0][-n:]; m = [(p + q) / 2 for p, q in zip(r[1][-n:], r[2][-n:])]; my, mm_ = sum(y) / n, sum(m) / n; vx = sum((v - mm_) ** 2 for v in m) / n; cv = sum((p - my) * (q - mm_) for p, q in zip(y, m)) / n; be = cv / max(vx, 1e-12); se = max(sum((v - my) ** 2 for v in y) / n - be * cv, 1e-12); k = be * be * 1e-4; return k / (k + se)
def world(d): return None if d is None else 0 if d >= .5 else 2 if d < .25 else 1
def rsi(c, n=14):
    g = l = 0.
    for i, (a, b) in enumerate(zip(c[:-1], c[1:])): u, v = max(b - a, 0), max(a - b, 0); g, l = ((g * i + u) / (i + 1), (l * i + v) / (i + 1)) if i < n else ((g * (n - 1) + u) / n, (l * (n - 1) + v) / n)
    return 100. if l == 0 else 100 - 100 / (1 + g / l)
def shape(k, now):
    """Свечи по 15 минут → признаки или None. Только закрытые свечи; последняя обязана кончиться на этой четверти."""
    q = int(now) // Q * Q; k = [x for x in k if int(x[0]) // 1000 + Q <= q]
    if len(k) < 689 or int(k[-1][0]) // 1000 + Q != q or min(float(x[4]) for x in k) <= 0: return None
    c = [float(x[4]) for x in k]; v = [float(x[7]) for x in k]; b = [float(x[10]) for x in k]; H = [(int(x[0]) // 1000 + Q, float(x[4])) for x in k if (int(x[0]) // 1000 + Q) % 3600 == 0][-169:]; h = [p for _, p in H]; w = h[-20:]; mu = sum(w) / 20; sd = statistics.pstdev(w) or 1e-12
    if len(h) < 169: return None
    return {"час": math.log(c[-1] / c[-5]), "ч4": math.log(c[-1] / c[-17]), "s7": math.sqrt(sum(math.log(y / x) ** 2 for x, y in zip(h[:-1], h[1:])) / 7), "покупки": sum(b[-4:]) / max(sum(v[-4:]), 1e-9), "оборот7": sum(v[-672:]) / 7, "сутки": c[-1] / c[-97] - 1, "rsi": rsi(h[-60:] + [c[-1]]), "полоса": (c[-1] - mu) / (2 * sd), "px": c[-1]}
def judge(f, m4):
    """→ (вид или None, рывок в обычных ходах)"""
    z = (f["ч4"] - m4) / (f["s7"] * math.sqrt(4 / 24)); g = math.exp(f["час"]) - 1
    return next((k for k, x in KIND.items() if x["lo"] <= g < x["hi"]), None) if z >= 5 and f["покупки"] <= .5 and f["оборот7"] >= LIQ else None, z
def people(sy):
    """Что делают люди в эту минуту: позиции, толпа, фандинг. Не ответили — пусто, на вход не влияет."""
    o = {}
    try: r = get(f"{FDATA}/openInterestHist", symbol=sy, period="1h", limit=5); o["позиции"] = float(r[-1]["sumOpenInterest"]) / float(r[0]["sumOpenInterest"]) - 1
    except Exception: pass
    try: o["толпа"] = float(get(f"{FDATA}/globalLongShortAccountRatio", symbol=sy, period="1h", limit=1)[-1]["longShortRatio"])
    except Exception: pass
    try: o["фандинг"] = float(get(f"{FAPI}/premiumIndex", symbol=sy)["lastFundingRate"])
    except Exception: pass
    return o

# ───────────── круг ─────────────
def market(now, P):
    """Ход рынка за 4 часа: медиана по всем монетам. Память короче 4 часов — спрашиваю тридцать крупных."""
    old = next((p for t, p in L["ring"] if t == int(now) // Q * Q - 16 * Q), None)
    if old: v = [math.log(P[s] / old[s]) for s in old if P.get(s, 0) > 0 and old[s] > 0]; return statistics.median(v) if len(v) > 40 else None, sum(x > .005 for x in v) / max(len(v), 1)
    v = []
    for s in [s for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "AVAXUSDT", "LTCUSDT", "DOTUSDT", "SUIUSDT", "AAVEUSDT", "UNIUSDT", "NEARUSDT", "ARBUSDT", "OPUSDT", "APTUSDT", "FILUSDT", "ATOMUSDT", "INJUSDT") if s in P]:
        try: k = get(f"{FAPI}/klines", symbol=s, interval="15m", limit=17); v.append(math.log(float(k[-1][4]) / float(k[0][4])))
        except Closed: raise
        except Exception: pass
    return (statistics.median(v), sum(x > .005 for x in v) / len(v)) if len(v) > 9 else (None, None)
def busy(c, k, now): return any(g["c"] == c and g["вид"] == k and now - g["t0"] < KIND[k].get("срок", HOLD) for g in L["log"] + L["ждут"])
def scan(now, P, G):
    """Раз в четверть часа: кто за час вырос от 5,5% → свечи → правило. Найденное ждёт входа 15 минут."""
    sy = symbols(now); q = int(now) // Q * Q; hour = next((p for t, p in L["ring"] if t == q - 4 * Q), None); L["t"] = int(now); L["n"] = sum(s in sy for s in P)
    if not hour: return []
    R = sorted((s for s in sy if P.get(s, 0) > 0 and hour.get(s, 0) > 0 and P[s] / hour[s] >= 1.055), key=lambda s: -P[s] / hour[s])[:12]; L["рванули"] = len(R)
    if not R: return []
    m4, br = market(now, P); new = []
    if m4 is None: return []
    for s in R:
        f = shape(get(f"{FAPI}/klines", symbol=s, interval="15m", limit=700), now)
        if not f: continue
        k, z = judge(f, m4); c = twin(sy[s], G) or sy[s]; L["ближе"] = [c, round(math.exp(f["час"]) - 1, 3), round(f["покупки"], 3), round(z, 1)]
        if not k or busy(c, k, now): continue
        d = share(*([float(x[4]) for x in get(f"{FAPI}/klines", symbol=x, interval="4h", limit=181)] for x in (s, "BTCUSDT", "ETHUSDT")))
        if d is None or KIND[k].get("мир", world(d)) != world(d): continue                   # моложе 25 суток в проверке не было; частый — только солисты
        f.update(people(s), хор=br); g = {"id": f"{c}-{k}-{q}", "c": c, "sy": s, "вид": k, "мир": world(d), "t0": q, "gate": c in G, "след": {a: round(f[a], 5) for a in FEAT if f.get(a) is not None and a != "размах"} | {"размах": round(f["s7"], 4)}, "час": round(math.exp(f["час"]) - 1, 4), "z": round(z, 1)}; L["ждут"].append(g); new.append(g)
    return new
def rank(v): o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.] * len(v); [r.__setitem__(i, (a + .5) / len(v)) for a, i in enumerate(o)]; return r
def crowd(now, G, gap=.06):
    """Раз в сутки, 00:30 UTC: солисты, у которых и толпа в лонге, и оборот дня к 20 дням в верхней пятой части."""
    sy = symbols(now); V = {x["symbol"]: float(x["quoteVolume"]) for x in get(f"{FAPI}/ticker/24hr")}; K4 = lambda s: [x for x in get(f"{FAPI}/klines", symbol=s, interval="4h", limit=182) if int(x[6]) / 1000 < now]; b, e = ([float(x[4]) for x in K4(s)] for s in ("BTCUSDT", "ETHUSDT")); o = []; q = int(now) // Q * Q
    for s in sorted(s for s in sy if V.get(s, 0) >= 1e6):
        try:
            k = K4(s); time.sleep(gap); v = [float(x[7]) for x in k]
            if len(k) < 151 or sum(v[-42:]) / 7 < LIQ or world(share([float(x[4]) for x in k], b, e)) != 2: continue
            o.append([s, float(get(f"{FDATA}/globalLongShortAccountRatio", symbol=s, period="1h", limit=1)[-1]["longShortRatio"]), sum(v[-6:]) / (sum(v[-120:]) / 20 + 1), float(k[-1][4]) / float(k[-7][4]) - 1])
        except Closed: raise
        except Exception: continue
    L["солистов"] = len(o); new = []
    if len(o) < 20: return new
    for x, a, c_ in zip(o, rank([x[1] for x in o]), rank([x[2] for x in o])):
        c = twin(sy[x[0]], G) or sy[x[0]]
        if a > .8 and c_ > .8 and not busy(c, "толпа", now): g = {"id": f"{c}-толпа-{q}", "c": c, "sy": x[0], "вид": "толпа", "мир": 2, "t0": q, "gate": c in G, "след": {"толпа": round(x[1], 3), "оборот": round(x[2], 2), "сутки": round(x[3], 4)}, "час": None, "z": None}; L["ждут"].append(g); new.append(g)
    return new
def enter(now, P, G, rnd=random):
    """Вход на следующей четверти: продаём по цене покупателя на Gate; нет на Gate — только в тень по цене Binance."""
    o = []
    for g in [g for g in L["ждут"] if now - g["t0"] >= Q]:
        L["ждут"].remove(g)
        if now - g["t0"] > 2 * Q + 300: continue                                       # проспали вход: такой сделки не было
        px = G[g["c"]][0] if g["gate"] and g["c"] in G else P.get(g["sy"])
        if not px: continue
        pool = [c for c, v in G.items() if v[2] >= LIQ and c != g["c"]]; r = rnd.choice(pool) if pool else None; n = sum(not x.get("факт") and x.get("доля", 0) > 0 for x in L["log"])
        g.update(t=int(now), T=int(now) + KIND[g["вид"]].get("срок", HOLD), px=px, доля=STAKE if g["gate"] and n < MAXN and trust(g["вид"])[0] > 0 and not KIND[g["вид"]].get("проба") else 0, случ=[r, G[r][0]] if r else None); L["log"].append(g); o.append(g)
    return o
def settle(now, P, G, pay=fund):
    """Через сутки: выкупаем по цене продавца, минус 0,4% и фандинг. Опоздал больше двух часов — честно «не сверил»."""
    o = []
    for g in L["log"]:
        if g.get("факт") or now < g["T"]: continue
        px = G[g["c"]][1] if g["gate"] and g["c"] in G else P.get(g["sy"]); u = pay(g["c"], g["t"], g["T"]) if g["gate"] else 0.
        if now - g["T"] > 7200 or not px and now - g["T"] > 1800: g["факт"] = {"почему": "не сверил вовремя или нет цены"}; continue
        if not px or u is None and now - g["T"] < 1800: continue
        r = -(px / g["px"] - 1 - (u or 0)) - COST; q = g.get("случ"); f = {"выход": px, "итог": round(r, 5), "обратная": round(-r - 2 * COST, 5)}
        if q and q[0] in G: f["случайная"] = round(-(G[q[0]][1] / q[1] - 1) - COST, 5)
        if u is not None: f["фандинг"] = round(u, 6)
        g["факт"] = f; o.append(g)
    return o
def done(k=None, a=0): return [g for g in L["log"] if "итог" in (g.get("факт") or {}) and (not KIND[g["вид"]].get("проба") if k is None else g["вид"] == k) and g["t"] >= a and g["gate"]]
def trust(k):
    """Ожидаемый остаток: история весит 40 сделок, дальше говорит жизнь. Ноль и ниже — вид уходит в тень."""
    V = [g["факт"]["итог"] for g in done(k)]; h = KIND[k]["h"][0]; e = (WARM * h + sum(V)) / (WARM + len(V)); return e, min(1., max(0., e / h)), len(V)
def purse(key="итог", k=None):
    """Один счёт со 100 $: ставка 5% от счёта в момент выхода."""
    v = pk = 100.; dd = 0.
    for g in sorted((g for g in done(k) if g["доля"] > 0), key=lambda g: g["T"]): v *= 1 + g["доля"] * g["факт"].get(key, 0); pk = max(pk, v); dd = min(dd, v / pk - 1)
    return v, dd
def learn(now):
    """Раз в сутки: делю закрытые сделки по каждому следу пополам. Разница заметна — рождается связь, её счёт начинается с этого дня."""
    Z = done(); o = []; L["попыток"] = L.get("попыток", 0)
    for a in FEAT:
        V = [(g["след"][a], g["факт"]["итог"]) for g in Z if a in g["след"]]
        if len(V) < 30: continue
        m = statistics.median(x for x, _ in V); u, w = [r for x, r in V if x > m], [r for x, r in V if x <= m]
        if min(len(u), len(w)) < 12: continue
        L["попыток"] += 1; d = statistics.mean(u) - statistics.mean(w); t = d / math.sqrt(statistics.variance(u) / len(u) + statistics.variance(w) / len(w) or 1e-12)
        if abs(t) >= 2.5 and not any(x["a"] == a for x in L["links"]): x = {"a": a, "верх": d > 0, "m": m, "t": int(now), "было": round(d, 4), "сила": round(t, 1), "из": L["попыток"]}; L["links"].append(x); o.append(x)
    return o
def link(x):
    """Счёт связи с её рождения: там, где она советует, против там, где нет."""
    Z = [g for g in done(a=x["t"]) if x["a"] in g["след"]]; y = [g["факт"]["итог"] for g in Z if (g["след"][x["a"]] > x["m"]) == x["верх"]]; n = [g["факт"]["итог"] for g in Z if (g["след"][x["a"]] > x["m"]) != x["верх"]]; return y, n
def exam(now):
    V = done(); n = len(V)
    if n < NEED and now < END: return f"Экзамен идёт: закрыто {n} из {NEED}, решаем не позже 01.05.2027."
    if n < 12: return "Экзамен не состоялся: случаев слишком мало."
    dd = {}; [dd.setdefault(g["t"] // 86400, []).append(g["факт"]["итог"]) for g in V]; r = [g["факт"]["итог"] for g in V]; m = sum(r) / n; se = math.sqrt(sum(sum(x - m for x in v) ** 2 for v in dd.values())) / n; z = [g["факт"]["случайная"] for g in V if "случайная" in g["факт"]]
    return ("Экзамен сдан" if m > 0 and m / max(se, 1e-9) >= 2 and m > (sum(z) / len(z) if z else 0) else "Экзамен не сдан") + f": {n} сделок, в среднем {D.pc(m)}, t {f'{m / max(se, 1e-9):.1f}'.replace('.', ',')}."

# ───────────── слова ─────────────
def human(g):
    f = g["след"]; o = []
    if "rsi" in f: o.append(f"RSI {f['rsi']:.0f}, линия {'перегрета' if f['rsi'] > 70 else 'спокойна'}")
    if "полоса" in f: o.append("цена выше верхней полосы Боллинджера" if f["полоса"] > 1 else "цена внутри полос Боллинджера")
    o.append(f"за сутки {D.pc(f.get('сутки'), 0)}"); p = [f"по рынку покупают {100 * f['покупки']:.0f} из 100 $"] if "покупки" in f else [f"оборот дня {f['оборот']:.1f} обычного".replace(".", ",")]
    if "позиции" in f: p.append(f"позиции за 4 часа {D.pc(f['позиции'], 0)}")
    if "толпа" in f: p.append(f"на один шорт {f['толпа']:.1f} лонга".replace(".", ","))
    if "фандинг" in f: p.append(f"фандинг {D.pc(f['фандинг'], 3)}")
    return "; ".join(o), "; ".join(p)
def live(k): V = [g["факт"]["итог"] for g in done(k)]; return len(V), sum(v > 0 for v in V), sum(V) / len(V) if V else None
def hello(g):
    a, b = human(g); n, p, _ = live(g["вид"]); h = KIND[g["вид"]]["h"]
    return "\n".join([f"🎓 Ученик: 🔻 {g['c']} вниз", f"{KIND[g['вид']]['имя']}, {WORLD[g['мир']]}", f"Вход: {xsay.num(g['px'])}", f"Выход: {xsay.my(g['T'], '%d.%m, %H:%M')} (UTC+8), через сутки. Итог будет на странице", f"Отмена: стопа нет, он отнимал больше, чем спасал. " + (f"Защита: доля {100 * STAKE:.0f}% счёта" if g["доля"] else "Доля 0, только слежу"), f"Индикаторы: {a}.", f"Люди: {b}.", f"На истории: {h[3]} раз, в плюсе {100 * h[1]:.0f} из 100, остаток {D.pc(h[0])}, худший {D.pc(h[4], 0)}. Вживую: {n}, в плюсе {p}.", D.END_])
def more(T):
    """Вход одним сообщением: первый полностью, остальные входы того же взлёта строкой"""
    a = hello(T[0]).split("\n"); return "\n".join(a[:-1] + [f"Ещё вход: {xsay.num(g['px'])}, {KIND[g['вид']]['имя'].lower()}, выход {xsay.my(g['T'], '%d.%m, %H:%M')} (UTC+8)" + ("" if g["доля"] else ", доля 0, только слежу") for g in T[1:]] + a[-1:])
def speak(now, post=None):
    """Общий с «Решением» предел дня. Только вход и только там, где «Быстрый» молчит: о своих монетах он пишет сам. Итоги — на странице. Входы в одну монету на одном взлёте — одно сообщение: следующие дописываю в него."""
    ch = False; F = sys.modules.get("xfast")
    for g in L["log"]:
        if KIND[g["вид"]].get("проба") or "tg" in g or g.get("факт") or now - g["t"] >= 1200: continue
        if F and F.covers(g["c"], now): g["tg"] = None; ch = True; continue
        old = [x for x in L["log"] if x.get("вх") and x["c"] == g["c"] and 0 <= g["t0"] - x["t0"] <= 4 * 3600]
        if old:
            i = old[-1]["вх"]; T = [x for x in L["log"] if x.get("вх") == i]
            if xsay.edit(i, more(T + [g]), "xdecide"): g["tg"] = g["вх"] = i; ch = True; continue
        if D.left(now) > 1:
            i = D.say(hello(g), None, now, post)
            if i: g["tg"] = g["вх"] = i; ch = True
    if ch: D.save()
    return ch

# ───────────── лучший и худший момент сделки ─────────────
def peak(g, t, h, l, c, r=None):
    """Одна закрытая свеча: насколько цена была за шорт и против него. Минута входа — только её конец, минута выхода — до цены выхода. r: (цена выхода, причина)"""
    if t <= g["t"]: h = l = c
    if r: h, l = (r[0], None) if r[1] == "стоп" else (h, r[0])
    for k, p, s in (("верх", l, 1), ("низ", h, -1)):
        o = g.setdefault(k, [0., int(g["t"])]); x = 0. if p is None else 1 - p / g["px"]
        if s * x > s * o[0]: g[k] = [round(x, 5), int(t)]
def when(g, k, f="%d.%m %H:%M"): x = g.get(k); return "—" if not x else f"{D.pc(x[0])} в {xsay.my(x[1], f)}" if x[0] else "не было"
def bars(g, a, b, iv):
    if g["gate"]: return [(int(x["t"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in get(f"{GATE}/candlesticks", contract=f"{g['c']}_USDT", interval=iv, **{"from": int(a), "to": int(b)})]
    return [(int(x[0]) // 1000, float(x[2]), float(x[3]), float(x[4])) for x in get(f"{FAPI}/klines", symbol=g["sy"], interval=iv, startTime=int(a) * 1000, endTime=int(b) * 1000, limit=1500)]
def moments(now=None, K=None, most=30):
    """Раз в 5 минут: лучший и худший момент каждой сделки по минутным свечам (у недельной пробы — по 15 минут). Чего не видел — восстанавливаю от входа. На сделки не влияет"""
    now = now or time.time()
    if now - L.get("мт", 0) < 300: return False
    L["мт"] = now; n = 0
    for g in list(L["log"]):
        st, iv = (900, "15m") if g["T"] - g["t"] > 86400 else (60, "1m"); a = g.get("мдо") or g["t"] // st * st; end = min(int(now), g["T"]) // st * st
        if a >= end or n >= most or g.get("мсбой", 0) >= 6: continue
        n += 1
        try: X = sorted(x for x in (K or bars)(g, a, min(end, a + 1400 * st), iv) if a <= x[0] and x[0] + st <= end)
        except Closed: raise
        except Exception: X = []
        with LOCK:
            if not X: g["мсбой"] = g.get("мсбой", 0) + 1; continue
            for x in X: peak(g, *x)
            g["мдо"] = X[-1][0] + st; g.pop("мсбой", None)
    return n > 0

# ───────────── хранение и круг ─────────────
def load(): r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1
def save():
    if L.get("loaded"):
        with LOCK: js = json.dumps({k: L[k] for k in ("log", "ждут", "links", "попыток", "день", "толпа_д", "b0") if k in L}, ensure_ascii=False)
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, js))
def step(now=None, P=None, G=None, post=None, pay=fund):
    now = now or time.time(); q = int(now) // Q * Q
    if L.get("q") == q or now - q < 8: return False
    L["q"] = q; P = P or prices(); G = G or gate()
    with LOCK:
        L["ring"] = [x for x in L["ring"] if q - x[0] <= 17 * Q] + [(q, {s: p for s, p in P.items() if s.endswith("USDT")})]; b = P.get("BTCUSDT"); L["btc"] = b; L.setdefault("b0", b); a = settle(now, P, G, pay); n = enter(now, P, G); w = scan(now, P, G); day = q // 86400
        if q % 86400 >= 1800 and L.get("толпа_д") != day: L["толпа_д"] = day; w = (w + crowd(now, G) if q % 86400 < 21600 else w) or [1]
        L.pop("err", None); L["log"] = L["log"][-1500:]
        if L.get("день") != D.lt(now, "%Y-%m-%d"): L["день"] = D.lt(now, "%Y-%m-%d"); learn(now); w = w or [1]
        for g in L["log"]:
            if not g.get("факт"): g["сейчас"] = G[g["c"]][1] if g["gate"] and g["c"] in G else P.get(g["sy"])
    log.info("xpupil: монет %s, рванули %s, ждут %s, открыто %s, закрыто %s", L.get("n"), L.get("рванули", 0), len(L["ждут"]), sum(not g.get("факт") for g in L["log"]), len(done()))
    return bool(speak(now, post) | bool(a or n or w))
def loop():
    time.sleep(170)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xpupil load"); time.sleep(60)
    while True:
        try:
            if step(): save()
            if moments(): save()
        except Closed as e: L["err"] = str(e); time.sleep(300)
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xpupil")
        time.sleep(10)

# ───────────── страница ─────────────
def now_words():
    o = [g for g in L["log"] if not g.get("факт")]; w = L["ждут"]
    o = [g for g in o if not KIND[g["вид"]].get("проба")]; w = [g for g in w if not KIND[g["вид"]].get("проба")]
    if o: return f"{o[-1]['c']} вниз" + (f" и ещё {len(o) - 1}" if len(o) > 1 else ""), "На бумаге, шорт на сутки."
    if w: return f"{w[-1]['c']}: готовлюсь войти вниз", "Вход на следующей четверти часа."
    return "Сегодня пропускаем", "Нет взлёта, в котором по рынку продают не меньше, чем покупают. Это нормально: случаи приходят кучками."
def row(g):
    f = g.get("факт") or {}; r = f.get("итог") if f else -(g["сейчас"] / g["px"] - 1) - COST if g.get("сейчас") else None; return (g["c"], D.pc(r) if r is not None else f.get("почему", "—"), when(g, "верх"), when(g, "низ"), g["вид"], xsay.my(g["t"], "%d.%m %H:%M"), xsay.num(g["px"]), xsay.num(f.get("выход") if f else g.get("сейчас")), WORLD[g["мир"]], D.pc(f.get("случайная")))
def table(): return D.tab(("Вид", "Остаток на истории", "Случаев, t", "Вживую", "Средний итог", "Доверие"), [(x["имя"], D.pc(x["h"][0]), f"{x['h'][3]}, {x['h'][2]:.1f}".replace(".", ","), f"{live(k)[0]}, в плюсе {live(k)[1]}", D.pc(live(k)[2]), "ушёл в тень" if trust(k)[0] <= 0 else "проба, доля 0" if x.get("проба") else f"{100 * trust(k)[1]:.0f} из 100") for k, x in KIND.items()], "n")
def status(now):
    if L.get("err"): return f"Сбой: {L['err']}."
    if not L.get("t"): return "Первый просмотр ещё не прошёл: он бывает каждые 15 минут, первый час только слушаю."
    return f"Просмотр {xsay.my(L['t'], '%d.%m %H:%M')}, UTC+8: монет {L.get('n', 0)}, за час рванули {L.get('рванули', 0)}."
def section(now=None):
    """Раздел для /decide"""
    now = now or time.time(); h, t = now_words(); v, dd = purse(); a, _ = purse("случайная"); b = f"{100 * L['btc'] / L['b0']:.2f} $".replace(".", ",") if L.get("btc") and L.get("b0") else "—"
    return f"<h2>🎓 Ученик, второй счёт</h2><div class=m>{D.esc(status(now))} Бумага, гипотеза.</div><div class=big>{D.esc(h)}</div><div>{D.esc(t)}</div><div class=g>" + "".join(f"<div class=m>{k}<b>{D.esc(x)}</b></div>" for k, x in (("Счёт ученика", D.usd(v)), ("Просадка", f"{100 * dd:.0f}%".replace("-", "−")), ("Случайная монета", D.usd(a)), ("Биткоин", b))) + f"</div><p><a href='/decide/pupil?t={D.esc(request.args.get('t', ''))}'>Сделки, виды входов и чему научился</a></p>"
def card(g):
    a, b = human(g); h = KIND[g["вид"]]["h"]; return f"<div class=c><div class=big>{D.esc(g['c'])} 🔻</div><div class=m>{D.esc(KIND[g['вид']]['имя'])} · {WORLD[g['мир']]}{'' if g['gate'] else ' · нет на Gate, только слежу'}</div><div class=g>" + "".join(f"<div class=m>{k}<b>{D.esc(x)}</b></div>" for k, x in (("Вход", xsay.num(g["px"])), ("Сейчас", xsay.num(g.get("сейчас"))), ("Итог сейчас", row(g)[1]), ("Лучший момент", when(g, "верх")), ("Худший момент", when(g, "низ")), ("Выход", xsay.my(g["T"], "%d.%m %H:%M") + ", UTC+8"), ("Отмена", "стопа нет"), ("Доля счёта", f"{100 * g['доля']:.0f}%"))) + f"</div><div>Индикаторы: {D.esc(a)}.</div><div>Люди: {D.esc(b)}.</div><div class=m>Так было {h[3]} раз: в плюсе {100 * h[1]:.0f} из 100, остаток {D.pc(h[0])}, худший {D.pc(h[4], 0)}.</div></div>"
@mm.app.route("/decide/pupil")
def pupil_page():
    if not D.ok(): return "forbidden", 403
    now = time.time(); o = [g for g in L["log"] if not g.get("факт")]; z = [g for g in reversed(L["log"]) if g.get("факт")][:40]; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Ученик</title>" + D.CSS + section(now).split("<p><a")[0].replace("<h2>🎓 Ученик, второй счёт</h2>", "<h1>🎓 Ученик</h1>") + "".join(map(card, [g for g in reversed(o) if not KIND[g["вид"]].get("проба")])) + (lambda u: "<h2>Проба: толпа купила солиста</h2>" + D.tab(("Монета", "Итог сейчас", "Лучший момент", "Худший момент", "Вид", "Вошли", "Вход", "Сейчас", "Мир", "Случайная"), map(row, u), "n") if u else "")([g for g in reversed(o) if KIND[g["вид"]].get("проба")])
    b += "<h2>Виды входов</h2>" + table() + f"<div class=m>Остаток на истории: после издержек 0,4% и фандинга, 2022–2026. Доверие падает, если вживую хуже обещанного. {D.esc(exam(now))}</div>"
    if o or z: b += "<div class=m>Лучший и худший момент: насколько цена была за нас и против нас, без издержек. Время UTC+8.</div>"
    if z: b += "<h2>Закрытые</h2>" + D.tab(("Монета", "Итог", "Лучший момент", "Худший момент", "Вид", "Вошли", "Вход", "Выход", "Мир", "Случайная"), map(row, z), "n")
    K = [(f"Лучше, когда {FEAT[x['a']]} {'выше' if x['верх'] else 'ниже'} обычного", xsay.my(x["t"], "%d.%m"), f"{x['сила']}, попытка {x['из']}".replace(".", ","), *(f"{len(v)}: {D.pc(sum(v) / len(v)) if v else '—'}" for v in link(x))) for x in L["links"]]; b += "<h2>Чему научился</h2>" + (D.tab(("Связь", "Родилась", "Сила", "С ней", "Без неё"), K) + "<div class=m>Считаю связь только с дня рождения. До этого она подогнана под прошлое.</div>" if K else f"<div>Новых связей нет. Первые вопросы задам после 30 закрытых сделок, сейчас {len(done())}.</div>")
    return b + "<h2>Правило</h2><div>Монета за 4 часа ушла вверх от рынка на 5 обычных ходов, за последний час выросла от 6%, а по рынку в этот час продали не меньше, чем купили. Через 15 минут бумажный шорт, через сутки выход.</div><div class=m>Проба: солист, в котором лонгов к шортам и оборот дня выше, чем у четырёх пятых остальных солистов. Шорт на неделю, доля 0: вид найден после перебора и должен доказать себя сам.</div><div class=m>В 2020–2021 годах то же правило теряло: −4,3% на случай, одна сделка DOGE стоила −451%. Поэтому ставка маленькая, а пометка «гипотеза».</div>"
@mm.app.route("/decide/pupil/log")
def pupil_log():
    if not D.ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, **{k: L.get(k) for k in ("t", "n", "рванули", "ближе", "err", "ждут", "links", "попыток", "log")}})

if ON: threading.Thread(target=loop, daemon=True, name="xpupil").start()
