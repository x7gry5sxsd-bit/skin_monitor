# xbest.py — 🎯 ЛУЧШИЕ СИТУАЦИИ (31.12.2026). Раз в час просматривает весь рынок и показывает только те минуты, где после издержек что-то остаётся. НИЧЕГО НЕ ТОРГУЕТ.
#   ОТКУДА (условия записаны до расчёта: step2/PREREG_BEST.md, итоги docs/BEST.md). 48 ситуаций, поиск на 2023–2025, проверка на 2026 и 2020–2022.
#   Сочетание двух записанных заранее правил собрано уже после вскрытия, поэтому последнее слово за живыми сверками.
#   ГЛАВНАЯ: «ВЗЛЁТ БЕЗ ПОКУПАТЕЛЕЙ». За 4 часа ≥ 5 своих обычных ходов против рынка, последний час ≥ +9%, рыночных покупок в нём не больше продаж → шорт на сутки.
#     v1.1 (docs/RISE.md): сначала находка давала +5,0% в долларах. Тот же час, начатый в :15, :30 и :45, даёт вдвое меньше, монеты с оборотом 1–5 млн $ — ноль, а худший случай −530%, а не −130%.
#     Поэтому числа здесь взяты по всем четырём сдвигам, пометка — «гипотеза», а решает живой экзамен (step2/PREREG_RISE.md, раздел 8). Правила экзамена задним числом не меняются.
#   РОСТ: зеркало («обвал без продавцов») не подтвердилось; самая сильная ступень идёт в тень с пометкой «гипотеза» и в Телеграм не шлётся.
#   ИСТОЧНИК: часовые свечи фьючерсов Binance — открытый адрес, без ключа, только чтение. Не отвечает или закрыт для страны — не обхожу: считаю по Gate и пишу, что сигнал слабее.
#   ПЛАНКА: показываю, если ожидаемый остаток не ниже планки. Ожидание = история, смешанная с живыми итогами. Планка = 1% + живой недобор против обещанного. Растёт сама, когда вживую хуже, и опускается, когда лучше.
#   КРУГ: запись до исхода → через сутки сверка (ход, фандинг, издержки, рынок, худшее по дороге) → планка → крупный промах уходит загадкой. Листинги Кореи не беру: у них своё место в /mind.
#   TELEGRAM (v1.2): только доказанное. Обе ступени взлёта и снятие с Binance — пока гипотезы, поэтому они на странице; заговорят, если экзамен их подтвердит. Формат общий (xsay), итог — ответом на то же сообщение.
#   Страницы: /best, /best/brief, /best/log. Выключатель XBEST_ON=0.
import html, json, logging, math, os, statistics, sys, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm
import xage
import xpaper
import xsay

log = logging.getLogger("xbest")
VERSION = "xbest v1.2 · 31.12"
ON = os.environ.get("XBEST_ON", "1") == "1"
FAPI, GATE = "https://fapi.binance.com/fapi/v1", "https://api.gateio.ws/api/v4/futures/usdt"
BARS, COST, BASE_BAR, LIQ, LIQ_G, MINC, LOG_MAX, HIST_W = 176, .004, .01, 5e6, 1e6, 40, 2000, 40    # часов свечей; издержки; планка; оборот Binance и Gate; монет для рынка; записей; вес истории в сделках
SEED_T = 1792022400                                                               # 15.10.2026: середина свежих месяцев (август–декабрь)
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
L, LOCK = {}, threading.RLock()

# вид: сторона, срок, история — доля верных, остаток в долларах, остаток с защитой рынком (двойные издержки), худший случай, хуже чего один из двадцати, как часто цена уходила против на 40%, случаев, t, худшее из времён;
# свежее — август–декабрь 2026 отдельно (случаев, верно, остаток): там слабее, поэтому эти месяцы входят в ожидание как живые сверки с датой 15.10.2026
NOTE = "на том, чего раньше не видели, осталось лишь +1,1% (1 114 случаев, t 1,4): не подтверждено и не опровергнуто"
KIND = {
    "взлёт15": dict(имя="Взлёт без покупателей, час от +15%", s=-1, h=24, p=.73, в_долларах=.035, с_защитой=.032, худший=-5.30, двадцатый=-.33, против40=.14, n=757, t=2.8, худшее_время=-.028, свежее=(150, .66, .020), статус="гипотеза", оговорка=NOTE, тг=True, экзамен=True),
    "взлёт9": dict(имя="Взлёт без покупателей, час +9…15%", s=-1, h=24, p=.71, в_долларах=.024, с_защитой=.020, худший=-2.06, двадцатый=-.28, против40=.10, n=1157, t=3.9, худшее_время=.011, свежее=(181, .71, .005), статус="гипотеза", оговорка=NOTE, тг=True, экзамен=True),
    "взлёт_gate": dict(имя="Взлёт без покупателей, по данным Gate", s=-1, h=24, p=.71, в_долларах=.075, с_защитой=.068, худший=-.71, двадцатый=None, n=51, t=1.8, худшее_время=None, оговорка="Binance сейчас недоступен. Цену монет ведёт Binance, Gate идёт следом, и доля покупок на Gate ничего не говорит", статус="гипотеза", тг=False),
    "делистинг": dict(имя="Последние сутки перед снятием с Binance", s=-1, h=24, p=.78, в_долларах=.105, с_защитой=None, худший=-.31, двадцатый=None, n=65, t=3.4, худшее_время=None, статус="гипотеза", тг=True),
    "обвал15": dict(имя="Обвал без продавцов, час от −15%", s=1, h=24, p=.52, в_долларах=.056, с_защитой=.054, худший=-.54, двадцатый=-.35, против40=.11, n=56, t=1.2, худшее_время=None, оговорка="зеркало для роста проверку не прошло: верно в половине случаев", статус="гипотеза", тг=False),
}
WHY = {-1: "За час цена улетела, а по рынку продали не меньше, чем купили. В таких часах крупные сделки обычно уже продают, а через сутки монета чаще ниже",
       1: "За час цена рухнула, а по рынку больше покупают, чем продают. Возможно, продавцы кончились"}

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))

def pc(v, d=1): return "нет данных" if v is None else f"{v * 100:+.{d}f}%".replace(".", ",").replace("-", "−")

# ───────────── признаки: ровно как в проверке (step2/best_atoms.py) ─────────────
def shape(cl, qv, tb):
    """Закрытия, оборот и рыночные покупки по часам, последний — только что закрытый. → ходы 4 часов, размах 4 часа назад, доля покупок, средний оборот часа или None."""
    if len(cl) < 174 or min(cl[-174:]) <= 0: return None
    r = [math.log(b / a) for a, b in zip(cl[-174:-1], cl[-173:])]; w = r[-172:-4]; q = sum(qv[-168:]) / 168                # 168 ходов, кончая четырьмя часами назад
    return {"r": r[-4:], "s7": math.sqrt(max(sum(x * x for x in w) / 168, 1e-9) * 24), "покупки": tb[-1] / qv[-1] - .5 if tb is not None and qv[-1] > 0 else None, "q": q, "оборот": qv[-1] / q if q > 0 else None}

def market4(F):
    """Средний ход рынка в каждый из 4 часов (ход монеты ограничен ±50%)."""
    return [sum(min(max(f["r"][k], -.5), .5) for f in F.values()) / len(F) for k in range(4)]

def judge(f, m):
    """→ (вид или None, рывок за 4 часа в обычных ходах)."""
    z = sum(a - b for a, b in zip(f["r"], m)) / (f["s7"] * math.sqrt(4 / 24)); h = f["r"][-1]; b = f["покупки"]
    if z >= 5 and h >= math.log(1.09): return ("взлёт15" if h >= math.log(1.15) else "взлёт9") if b is not None and b <= 0 else None, z
    if z <= -5 and h <= -math.log(1.15): return "обвал15" if b is not None and b >= 0 else None, z
    return None, z

# ───────────── данные ─────────────
class Closed(Exception): pass

def bget(path, **p):
    r = S.get(f"{FAPI}/{path}", params=p, timeout=15)
    if r.status_code in (403, 451): raise Closed(f"Binance не отдаёт данные отсюда (код {r.status_code})")       # закрыто для страны — не обхожу
    if r.status_code in (418, 429): raise Closed(f"Binance просит подождать (код {r.status_code})")
    r.raise_for_status(); return r.json()

def other(now):
    """Акции, металлы и индексы на Gate: в этот поиск не входят (у крипто-фьючерсов contract_type пуст)."""
    if now - L.get("other_t", 0) > 6 * 3600: L["other"] = {x["name"][:-5] for x in S.get(f"{GATE}/contracts", timeout=30).json() if x.get("contract_type")}; L["other_t"] = now
    return L["other"]

def tickers():
    no = other(time.time()); d = S.get(f"{GATE}/tickers", timeout=20).json(); return {x["contract"][:-5]: (float(x.get("last") or 0), float(x.get("volume_24h_quote") or 0)) for x in d if x.get("contract", "").endswith("_USDT") and x["contract"][:-5] not in no}

def twin(b, G):
    """Имя монеты на Gate: у Binance бывает множитель в названии."""
    for x in (b, *(b[len(k):] for k in ("1000000", "1000", "1M") if b.startswith(k))):
        if x in G: return x
    return None

def symbols(now):
    if now - L.get("sym_t", 0) > 6 * 3600 or not L.get("sym"):
        d = bget("exchangeInfo"); L["sym"] = {x["symbol"]: (x["baseAsset"], int(x.get("onboardDate") or 0) // 1000) for x in d["symbols"] if x.get("quoteAsset") == "USDT" and x.get("contractType") == "PERPETUAL" and x.get("status") == "TRADING" and x.get("underlyingType", "COIN") == "COIN"}; L["sym_t"] = now
    return L["sym"]

def from_binance(now, G, gap=.05):
    """{монета: признаки} по фьючерсам Binance с историей ≥ 30 дней и оборотом ≥ 5 млн $ в сутки."""
    h = int(now) // 3600 * 3600; F = {}; bad = 0
    for sy, (b, t0) in symbols(now).items():
        if t0 > now - 30 * 86400 or b in ("USDC", "BTCDOM"): continue
        try: k = [x for x in bget("klines", symbol=sy, interval="1h", limit=BARS) if int(x[0]) // 1000 < h]
        except Closed: raise
        except Exception as e:
            bad += 1
            if bad > 20: raise Closed(f"Binance не отвечает ({type(e).__name__})")
            continue
        if gap: time.sleep(gap)
        if not k or int(k[-1][0]) // 1000 != h - 3600: continue
        f = shape([float(x[4]) for x in k], [float(x[7]) for x in k], [float(x[10]) for x in k])
        if f and f["q"] * 24 >= LIQ: F[sy] = dict(f, c=twin(b, G))
    L["bad"] = bad; return F

def from_gate(now, G, gap=.08):
    """Запасной путь: свечи Gate у монет с оборотом от 1 млн $; доля рыночных покупок — только у тех, кто рванул."""
    h = int(now) // 3600 * 3600; F = {}
    for c in sorted((c for c, v in G.items() if v[1] >= LIQ_G), key=lambda c: -G[c][1])[:260]:
        try: r = S.get(f"{GATE}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "limit": BARS}, timeout=15).json(); k = sorted((x for x in r if int(x["t"]) < h), key=lambda x: int(x["t"]))
        except Exception: continue
        if gap: time.sleep(gap)
        if not k or int(k[-1]["t"]) != h - 3600: continue
        f = shape([float(x["c"]) for x in k], [float(x.get("sum") or 0) for x in k], None)
        if f: F[c] = dict(f, c=c)
    for c, f in F.items():
        if abs(f["r"][-1]) < .08: continue
        try: d = S.get(f"{GATE}/contract_stats", params={"contract": f"{c}_USDT", "interval": "1h", "limit": 3, "from": h - 3600}, timeout=15).json(); k = next(float(x["lsr_taker"]) for x in d if int(x["time"]) == h - 3600); f["покупки"] = k / (1 + k) - .5
        except Exception: f["покупки"] = None
    return F

# ───────────── планка ─────────────
def lives(k, key="итог"): return [(g["t"], g["факт"][key]) for g in L.get("log") or [] if g["вид"] == k and (g.get("факт") or {}).get(key) is not None]

def recent(k, i):
    n, *v = KIND[k].get("свежее") or (0, 0, 0); return [(SEED_T, v[i])] * n

def expect(k, now):
    """Ожидаемый остаток: история весит 40 сделок и тает (xage), свежие месяцы и живые итоги — по свежести."""
    x = KIND[k]; V = recent(k, 1) + lives(k); a = HIST_W * xage.fresh(now, xage.BORN, xage.FADE); w = [xage.fresh(now, t, 60) for t, _ in V]; return (a * x["в_долларах"] + sum(p * v for p, (_, v) in zip(w, V))) / (HIST_W + sum(w))

def chance(k, now): x = KIND[k]; return xage.prob(x["p"], HIST_W, recent(k, 0) + [(t, float(v > -COST)) for t, v in lives(k)], now, 60)

def bar(now):
    """Планка = 1% + живой недобор против обещанного по всем видам, что шлются в Телеграм; при малом числе сверок недобор весит мало."""
    V = [(t, v - KIND[k]["в_долларах"]) for k in KIND if KIND[k]["тг"] for t, v in lives(k)]; m, _ = xage.mean(V, now, 60)
    return BASE_BAR + (max(0.0, -m) * len(V) / (len(V) + 20) if V else 0.0)

EX_D, EX_S, EX_B, EX_MIN, EX_MAX = .04, .22, 2.9, 40, 300                              # живой экзамен, записан 31.12.2026 до первой сверки

def exam():
    """Один счёт на обе ступени: каждая сверка в долларах сдвигает его к «есть доход» или «дохода нет». Катастрофы входят целиком."""
    V = sorted((t, v) for k, x in KIND.items() if x.get("экзамен") for t, v in lives(k)); n = 0; S_ = 0.0; w = "идёт"
    for t, v in V[:EX_MAX]:
        n += 1; S_ += EX_D / EX_S ** 2 * (v - EX_D / 2)
        if n >= EX_MIN and abs(S_) >= EX_B: w = "подтверждена" if S_ > 0 else "закрыта"; break
    if w == "идёт" and n >= EX_MAX: w = "не доказана"
    bad = sum(v <= -.6 for _, v in V[:40]) >= 3 or len(V) >= 40 and sum(v for _, v in V[-40:]) <= -1
    return {"итог": "в тени досрочно" if w == "идёт" and bad else w, "сверено": n, "счёт": round(S_, 2), "катастроф": sum(v <= -.4 for _, v in V)}

def exam_words():
    e = exam(); z = f"счёт {num(e['счёт'])} (подтвердит {num(EX_B)}, закроет −{num(EX_B)}), сверено {e['сверено']}, решаю не раньше {EX_MIN}"
    return {"идёт": "Живой экзамен идёт: ", "подтверждена": "Экзамен сдан, находка подтверждена вживую: ", "закрыта": "Экзамен провален, находка закрыта: ", "не доказана": "300 сверок не дали ответа, находка не доказана: ", "в тени досрочно": "Находка ушла в тень досрочно, слишком большие потери: "}[e["итог"]] + z

def passes(k, now): return expect(k, now) >= bar(now) and (not KIND[k].get("экзамен") or exam()["итог"] in ("идёт", "подтверждена"))

# ───────────── что вокруг: причины, приток, опасность, минута, новости ─────────────
def around(c, now, s=-1):
    """Коротко, что о монете говорит остальной «мозг» в момент записи. Стороны не меняет: до входа катастрофу эти следы не отличили (docs/RISE.md)."""
    o = {}; X, Y, N = (sys.modules.get(k) for k in ("xmind", "xstory", "xnews"))
    try:
        A = (X.active(now) if X else {}).get(c) or []; o["причина"] = "; ".join(X.CAUSES[f["code"]]["имя"] for f in A) or None
        if A and X.CAUSES[A[0]["code"]]["куда"] != s: o["спор"] = f"«{X.CAUSES[A[0]['code']]['имя']}» говорит в другую сторону"
        w = X.answer(c, now) if X else {}; o["минута"] = w.get("минута"); o["настораживает"] = w.get("настораживает")
    except Exception: pass
    f = (getattr(Y, "L", {}).get("now") or {}).get(c) or {}
    if f.get("новых_за_сутки") is not None: o["приток"] = f"новых позиций за сутки {f['новых_за_сутки'] * 100:.0f}%"
    if f.get("опасность"): o["опасность"] = f["опасность"]
    try: o["новости"] = "; ".join(str(x.get("title") or x.get("t") or "")[:90] for x in (N.coin_news(c, 24) if N else [])[:2]) or None
    except Exception: pass
    return {k: str(v)[:260] for k, v in o.items() if v}

def lesson(g):
    """Чем кончилось и чему учит — только из чисел сверки."""
    q = g.get("факт") or {}; r, w = q.get("итог"), q.get("худшее")
    if r is None: return None
    if r <= -.4: return "Катастрофа. Заранее такие случаи мы не отличаем, поэтому спасает только маленькая ставка"
    if r <= -.1: return "Промах. Цена пошла дальше: записан загадкой"
    if r > 0 and w is not None and w <= -.25: return f"Сбылось, но сначала цена ушла против на {-w * 100:.0f}%. Стоп отнял бы выигрыш"
    return "Сбылось спокойно" if r > 0 else "Почти ноль: движения не хватило на издержки"

def for_coin(c, now=None):
    """Для «мозга»: действует ли по монете лучшая ситуация."""
    now = now or time.time(); g = next((g for g in current(now) if g["c"] == c), None)
    return None if not g else f"{KIND[g['вид']]['имя']}: {'вниз' if KIND[g['вид']]['s'] < 0 else 'вверх'} до {lt(g['T'])} Мск, {g['обещаю'] * 100:.0f} из 100, {KIND[g['вид']]['статус']}{'' if g['показал'] else ', в тени'}"

# ───────────── круг ─────────────
def causes(now):
    X = sys.modules.get("xmind")
    try: return X.active(now) if X else {}
    except Exception: return {}

def scan(now=None, G=None):
    """Просмотр рынка за последний закрытый час → новые ситуации (ещё не записанные)."""
    now = now or time.time(); G = G or tickers(); src = "Binance"
    try: F = from_binance(now, G); L.pop("src_err", None)
    except Closed as e: L["src_err"] = str(e); F, src = from_gate(now, G), "Gate"
    except Exception as e: L["src_err"] = f"Binance не ответил ({type(e).__name__})"; F, src = from_gate(now, G), "Gate"
    if len(F) < MINC: L["err"] = f"монет с данными {len(F)}, нужно {MINC}"; return []
    m = market4(F); A = causes(now); o = []; near = []
    for f in F.values():
        k, z = judge(f, m); c = f["c"]; near.append((abs(z), c, round(z, 1), round(math.exp(f["r"][-1]) - 1, 3), None if f["покупки"] is None else round(f["покупки"], 3)))
        if not k or not c or any(g["code"].startswith("листинг") for g in A.get(c) or []): continue
        if src == "Gate": k = "взлёт_gate" if KIND[k]["s"] < 0 else None
        if k: o.append({"c": c, "вид": k, "z": round(z, 1), "час": round(math.exp(f["r"][-1]) - 1, 4), "покупки": round(f["покупки"] + .5, 4), "оборот": round(f["оборот"] or 0, 1), "размах": round(f["s7"], 4), "ист": src})
    for c, v in A.items():
        if v and v[0]["code"] == "делистинг_24ч" and c in G: o.append({"c": c, "вид": "делистинг", "z": None, "час": None, "покупки": None, "оборот": None, "размах": None, "ист": "объявление Binance", "T": int(v[0]["T"])})
    with LOCK: L.update(t=int(now), n=len(F), src=src, рынок4=round(sum(m), 4), near=[x[1:] for x in sorted((x for x in near if x[1]), key=lambda x: -x[0])[:5]]); L.pop("err", None)
    return o

def add(o, now, G):
    """Запись до исхода. Монета в одном виде — не чаще раза в сутки."""
    J = L.setdefault("log", []); px = {c: v[0] for c, v in G.items() if v[0] > 0 and v[1] >= LIQ_G}; new = []
    for x in o:
        if x["c"] not in G or G[x["c"]][0] <= 0 or any(g["c"] == x["c"] and KIND[g["вид"]]["s"] == KIND[x["вид"]]["s"] and now - g["t"] < 86400 for g in J): continue
        k = x["вид"]; g = dict(x, t=int(now), T=x.get("T") or int(now) + KIND[k]["h"] * 3600, px=G[x["c"]][0], обещаю=round(chance(k, now), 3), жду=round(expect(k, now), 4), планка=round(bar(now), 4), показал=passes(k, now) and KIND[k]["тг"], вокруг=around(x["c"], now, KIND[k]["s"])); J.append(g); new.append(g)
    if new: L.setdefault("base", []).append({"t": int(now), "px": px})
    L["log"] = J[-LOG_MAX:]; return new

def path(c, a, b):
    """Худшая и лучшая цена по часовым свечам Gate за время прогноза."""
    try: r = S.get(f"{GATE}/candlesticks", params={"contract": f"{c}_USDT", "interval": "5m", "from": int(a), "to": int(b)}, timeout=20).json(); return max(float(x["h"]) for x in r), min(float(x["l"]) for x in r)
    except Exception: return None

def settle(now, G, fund=None, way=path):
    """Сверка в срок: ход, фандинг, издержки, рынок, худшее по дороге. Опоздал больше чем на 2 часа — честно «не сверил»."""
    M = sys.modules.get("xstory"); fund = fund or getattr(M, "fund_sum", None); B = {b["t"]: b["px"] for b in L.get("base") or []}; ch = False
    for g in L.get("log") or []:
        if g.get("факт") or now < g["T"]: continue
        p = (G.get(g["c"]) or (0,))[0]; b = B.get(g["t"]) or {}; v = [G[c][0] / q - 1 for c, q in b.items() if G.get(c, (0,))[0] > 0]
        if now - g["T"] > 7200 or not p: ch = True; g["факт"] = {"почему": "не сверил вовремя или нет цены"}; continue
        s = KIND[g["вид"]]["s"]; r = p / g["px"] - 1; u = fund(g["c"], g["t"], g["T"]) if fund else None
        if u is None and now - g["T"] < 1800: continue                                   # фандинг не ответил: полчаса пробую снова, иначе сверка без денег
        ch = True; w = way(g["c"], g["t"], g["T"]); f = {"ход": round(r, 4), "верно": int(s * r > 0)}
        if w: f["худшее"] = round(-max(w[0] / g["px"] - 1, 0) if s < 0 else min(w[1] / g["px"] - 1, 0), 4)
        if u is not None:
            f.update(фандинг=round(u, 5), итог=round(s * (r - u) - COST, 4))
            if len(v) >= MINC: f.update(рынок=round(sum(v) / len(v), 4), с_защитой=round(s * (r - u - sum(v) / len(v)) - 2 * COST, 4))
        g["факт"] = f
    live = {g["t"] for g in L.get("log") or [] if not g.get("факт")}; L["base"] = [b for b in L.get("base") or [] if b["t"] in live]; return ch

def puzzles(n=20):
    o = []
    for g in reversed(L.get("log") or []):
        q = g.get("факт") or {}
        if q.get("итог") is None or q["итог"] > -.1: continue
        o.append({"вид": "промах лучшей ситуации", "монета": g["c"], "причина": KIND[g["вид"]]["имя"], "когда": lt(g["t"]), "ход_%": round(q["ход"] * 100, 1), "рынок_%": round((q.get("рынок") or 0) * 100, 1), "след": {k: g.get(k) for k in ("z", "час", "покупки", "оборот", "размах", "ист", "вокруг")},
                  "вопрос": "Покупателей по рынку не было, а монета полетела дальше. Кто её двигал и было ли это видно?" if KIND[g["вид"]]["s"] < 0 else "Продавцов по рынку не было, а монета упала ещё. Кто продавал и где?"})
        if len(o) >= n: break
    return o

def step(now=None, G=None, tell=None):
    """Раз в час, через минуту после закрытия свечи."""
    now = now or time.time(); h = int(now) // 3600; new = L.get("h") != h and now % 3600 >= 40
    if not new and not any(not g.get("факт") and now >= g["T"] for g in L.get("log") or []): return False
    G = G or tickers(); ch = settle(now, G)
    if not new: return ch
    o = scan(now, G)
    with LOCK: new = add(o, now, G); L["h"] = h
    log.info("xbest: просмотр, источник %s, монет %s, ситуаций %s%s", L.get("src"), L.get("n"), len(new), f", {L['src_err']}" if L.get("src_err") else "")      # видно в журнале Render, отвечает ли Binance
    for g in new:
        if g["показал"] and proven(g["вид"]): g["tg"] = (tell or send)(words(g))
    return True

SAY = xsay.post
def send(t, reply=None): return SAY(t, "xbest", reply, quiet=bool(reply))

def answer(tell=None):
    """Срок вышел — итог ответом на то же сообщение."""
    ch = False
    for g in L.get("log") or []:
        q = g.get("факт")
        if not g.get("tg") or not q: continue
        m, g["tg"] = g["tg"], None; ch = True; (tell or send)(xsay.result(q.get("верно") if "ход" in q else None, g["c"], g["px"], g["px"] * (1 + q.get("ход", 0)), q.get("ход", 0), 1440, f"После издержек {pc(q.get('итог'))}."), m)
    return ch

# ───────────── слова ─────────────
def num(v): return f"{v:.1f}".replace(".", ",").replace("-", "−")

def why(g):
    if g["вид"] == "делистинг": return "Держатели обязаны выйти до известного часа, а покупателей почти нет"
    return f"{WHY[KIND[g['вид']]['s']]}. Последний час {pc(g['час'])}, рыночных покупок {num(g['покупки'] * 100)}%, оборот часа: {num(g['оборот'])} обычных"

def cancel(g): return "Binance отменит снятие" if g["вид"] == "делистинг" else "монета рванёт ещё раз, но уже с покупателями: такой взлёт в проверке дохода не оставлял" if KIND[g["вид"]]["s"] < 0 else "монета упадёт ещё раз, и продаж станет больше покупок"

def ctx(g):
    v = g.get("вокруг") or {}; return "" if not v else "\nЧто ещё видно: " + "; ".join(f"{k}: {x}" for k, x in v.items()) + "."

def proven(k):
    """Пускать ли в Telegram: доказано на закрытом времени или подтверждено живым экзаменом."""
    x = KIND[k]; return bool(x["тг"]) and (x["статус"].startswith("проверено") or bool(x.get("экзамен")) and exam()["итог"] == "подтверждена")

def words(g):
    """Единый формат (xsay), ниже — то, что важно на сутки: издержки и худший случай."""
    x = KIND[g["вид"]]; V = lives(g["вид"]); w = sum(v > -COST for _, v in V); s = x["s"]; a = abs(g["жду"]) + COST; r = sorted((g["px"] * (1 + s * a * .5), g["px"] * (1 + s * a * 2)))
    return (xsay.card(g["c"], s, max(1, round((g["T"] - g["t"]) / 60)), g["t"], g["px"], g["обещаю"], f"{xsay.num(r[0])}–{xsay.num(r[1])}", (len(V), w), f"{why(g)}.{ctx(g)}", cancel(g), xsay.OK if proven(g["вид"]) else xsay.HYP)
            + f"\nПосле издержек в среднем {pc(g['жду'])}, худший случай {pc(x['худший'], 0)}" + (f", один из двадцати хуже {pc(x['двадцатый'], 0)}" if x["двадцатый"] is not None else "") + "." + (f" Цена уходила против на 40% и больше в {x['против40'] * 100:.0f} случаях из 100." if x.get("против40") else "") + (f"\nОговорка: {x['оговорка']}." if x.get("оговорка") else "") + f"\nИстория: {x['n']} случаев, t {str(x['t']).replace('.', ',')}.")

# ───────────── хранение ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'best_v1'", fetch=True); L.update(json.loads(r[0][0]) if r else {}); L.setdefault("log", []); L["loaded"] = 1

def save():
    if not L.get("loaded"): return
    with LOCK: js = json.dumps({k: L[k] for k in ("log", "base", "h") if k in L}, ensure_ascii=False)
    xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('best_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def loop():
    time.sleep(150); mm.TG_ALLOW.add("xbest")                                       # владелец просил сообщения об этих ситуациях (31.12)
    while not L.get("loaded"):
        try: load()
        except Exception as e: L["err"] = f"загрузка: {type(e).__name__}"; log.exception("xbest load"); time.sleep(60)
    while True:
        try:
            if step() | answer(): save()
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xbest step")
        time.sleep(30)

# ───────────── страницы ─────────────
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def esc(x): return html.escape(str(x), quote=True)

def score(now):
    o = []
    for k, x in KIND.items():
        V, Z = lives(k), lives(k, "с_защитой"); n = len(V); o.append({"вид": x["имя"], "статус": x["статус"], "история": f"{x['n']} случаев, верно {x['p'] * 100:.0f}%, остаётся {pc(x['в_долларах'])}", "сверено": n, "верно": f"{sum(v > -COST for _, v in V) / n:.0%}" if n else None, "остаётся": pc(sum(v for _, v in V) / n) if n else None, "с_защитой": pc(sum(v for _, v in Z) / len(Z)) if Z else None,
                                                             "возраст": xage.state(x["p"], [(t, float(v > -COST)) for t, v in V], now), "жду": pc(expect(k, now)), "показываю": passes(k, now)})
    return o

def current(now): return sorted((g for g in L.get("log") or [] if now < g["T"]), key=lambda g: (not g["показал"], KIND[g["вид"]]["статус"] == "гипотеза", -g["жду"]))

def status(now):
    if not L.get("t"): return "Первый просмотр рынка ещё не прошёл: он бывает раз в час, через минуту после закрытия часа." + (f" {L['err']}" if L.get("err") else "")
    return f"Просмотр {lt(L['t'])} Мск: монет {L['n']}, источник {L['src']}. Планка {pc(bar(now))} после издержек." + (f" {L['src_err']}: считаю по Gate, сигнал там слабее." if L.get("src_err") else "") + (f" Сбой: {L['err']}." if L.get("err") else "")

def brief():
    if not ON: return "выключен (XBEST_ON=0)"
    now = time.time(); z = [g for g in current(now) if g["показал"]]; return f"🎯 ЛУЧШИЕ СИТУАЦИИ · {VERSION}\n{status(now)}\n{exam_words()}.\n\n" + ("\n\n".join(words(g) for g in z) if z else "Сейчас лучших ситуаций нет. Это нормально: в 2026 году их не было примерно в половине дней.")

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:30px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:14px 16px;margin:12px 0}.w{font-size:26px;font-weight:700;line-height:1.2}.m{opacity:.75;font-size:15px}.h{border-style:dashed}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;vertical-align:top}</style>"

MONEY = ("<div class=c><b>Что было бы со 100 $ за год, если остаётся по +2% на случай</b><div class=s><table><tr><th>Ставка на случай<th>Обычно<th>Худший год из 20<th>Счёт обнулён</tr><tr><td>2%<td>112 $<td>91 $<td>0%</tr><tr><td>5%<td>127 $<td>75 $<td>0%</tr><tr><td>10%<td>144 $<td>47 $<td>меньше 1%</tr><tr><td>20%<td>102 $<td>0 $<td>18%</tr></table></div>"
         "<p class=m>Расчёт, а не обещание: 10 000 вымышленных лет из недель 2025–2026. Один случай как AIA 06.11.2025 (−530%) при ставке 20% обнуляет счёт. Если доход окажется нулевым, при ставке 5% обычный год кончится на 95 $.</p></div>")

def tale(g):
    """Живой случай как история: что видели, чем кончилось, чему учит."""
    q = g["факт"]; h = f"<div class=c><b>{esc(g['c'])}: {'вниз' if KIND[g['вид']]['s'] < 0 else 'вверх'}{'' if g['показал'] else ', тень'}</b> <span class=m>{lt(g['t'])} Мск, {esc(KIND[g['вид']]['имя'])}</span>"
    if "ход" not in q: return h + "<br>Не сверил вовремя, в счёт не идёт.</div>"
    return h + f"<br><b>Видели:</b> {esc(why(g))}.{esc(ctx(g))}<br><b>Кончилось:</b> обещал {pc(g['жду'])}, вышло {pc(q.get('итог'))} ({'верно' if q['верно'] else 'промах'})" + (f", по дороге против {pc(q['худшее'], 0)}" if q.get("худшее") is not None else "") + f".<br><b>Учит:</b> {esc(lesson(g) or 'фандинг неизвестен, итог в деньгах не посчитан')}.</div>"

def card(g, now):
    x = KIND[g["вид"]]; hyp = x["статус"] == "гипотеза"
    return (f"<div class='c{' h' if hyp else ''}'><div class=w>{esc(g['c'])}: {'вниз' if x['s'] < 0 else 'вверх'}</div><div class=m>{'🟡 Гипотеза' if hyp else '✅ Проверено на истории'} · {esc(x['имя'])} · записано {lt(g['t'])} Мск по {g['px']:g}{'' if g['показал'] else ' · в тени'}</div>"
            f"<p><b>На какой срок:</b> до {lt(g['T'])} Мск, в долларах.<br><b>Вероятность:</b> {g['обещаю'] * 100:.0f} из 100.<br><b>Остаётся после издержек:</b> в среднем {pc(g['жду'])}{'' if x['с_защитой'] is None else ', а с защитой рынком на всей истории было ' + pc(x['с_защитой'])}.<br><b>Худший случай:</b> {pc(x['худший'], 0)} от суммы позиции без плеча{'' if x['двадцатый'] is None else ', один из двадцати хуже ' + pc(x['двадцатый'], 0)}.{'' if not x.get('против40') else f" Цена уходила против на 40% и больше в {x['против40'] * 100:.0f} случаях из 100: плечо здесь опасно."}{'' if not x.get('оговорка') else '<br><b>Оговорка:</b> ' + esc(x['оговорка']) + '.'}</p>"
            f"<p><b>Почему сейчас:</b> {esc(why(g))}.{esc(ctx(g)).replace(chr(10) + 'Что ещё видно:', '<br><b>Что ещё видно:</b>')}<br><b>Что отменит:</b> {esc(cancel(g))}.</p><p class=m>История: {x['n']} случаев, t {str(x['t']).replace('.', ',')}{'' if x['худшее_время'] is None else '; в худшее из времён оставалось ' + pc(x['худшее_время'])}. {'' if not x.get('свежее') else f"Август–декабрь 2026: {x['свежее'][0]} случаев, остаётся {pc(x['свежее'][2])}. "}Источник: {esc(g['ист'])}.</p></div>")

@mm.app.route("/best")
def best_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        z = current(now); a = [g for g in z if g["показал"] and KIND[g["вид"]]["тг"]]; h = [g for g in z if g not in a]
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Лучшие ситуации</title>" + CSS + f"<h1>Лучшие ситуации</h1><div class=m>{esc(status(now))} Сделок страница не открывает.</div>"
        b += "".join(card(g, now) for g in a) or "<div class=c><b>Сейчас лучших ситуаций нет.</b><br>Это нормально: в 2026 году их не было примерно в половине дней.</div>"
        if h: b += "<h2>В тени</h2><p class=m>Гипотезы и то, что не прошло планку. Записываю, чтобы проверить, в Телеграм не шлю.</p>" + "".join(card(g, now) for g in h)
        if L.get("near"): b += "<h2>Кто сейчас рванул сильнее всех</h2><div class=s><table><tr><th>Монета<th>Рывок 4 ч, обычных ходов<th>Последний час<th>Рыночных покупок</tr>" + "".join(f"<tr><td><b>{esc(c)}</b><td>{str(zz).replace('.', ',')}<td>{pc(r)}<td>{'—' if q is None else f'{(q + .5) * 100:.1f}%'.replace('.', ',')}</tr>" for c, zz, r, q in L["near"]) + "</table></div>"
        d = [g for g in reversed(L.get("log") or []) if g.get("факт")][:40]; b += "<h2>Что вышло</h2>"
        b += "".join(tale(g) for g in d) if d else "<p>Сверок пока нет: первая будет через сутки после первой ситуации.</p>"
        b += f"<h2>Можно ли верить</h2><div class=c><b>{esc(exam_words())}.</b><br>Правила записаны 31.12.2026 и не меняются. Экзамен считает обе ступени взлёта вместе, в долларах, с фандингом, издержками и всеми катастрофами.</div>" + MONEY + "".join(f"<div class=c><b>{esc(x['вид'])}</b> ({esc(x['статус'])})<br>История: {esc(x['история'])}.<br>Вживую: " + (f"сверено {x['сверено']}, верно {x['верно']}, остаётся {x['остаётся']}" + (f", с защитой {x['с_защитой']}" if x["с_защитой"] else "") if x["сверено"] else "сверок ещё нет") + f". Возраст: {esc(x['возраст'])}.<br>Сейчас жду {x['жду']}: {'выше планки' if x['показываю'] else 'ниже планки, не показываю'}.</div>" for x in score(now))
        q = puzzles(5)
        if q: b += "<h2>Загадки из промахов</h2>" + "".join(f"<p><b>{esc(x['монета'])}</b>, {esc(x['когда'])}: {pc(x['ход_%'] / 100)}. {esc(x['вопрос'])}</p>" for x in q)
    return b

@mm.app.route("/best/brief")
def best_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/best/log")
def best_log():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK: return jsonify({"версия": VERSION, "экзамен": exam(), "состояние": status(now), "виды": score(now), "планка": bar(now), "загадки": puzzles(), "прогнозы": (L.get("log") or [])[-400:]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xbest").start()
