# xhelm.py — 💼 СЧЁТ (02.01.2027). Один бумажный счёт на условные 1000 $, каждую сделку ведут две руки: простое правило и «стрелка сделки». НИЧЕГО НЕ ТОРГУЕТ.
#   Входы чужие, свои не ищу: взлёт без покупателей («Быстрый», вариант Е), листинг в Корее (через час после старта), последние сутки перед снятием с Binance. Все три смотрят вниз.
#   СТРЕЛКА: каждую закрытую минуту спрашивает, что должно было случиться, если сделка верна, и не случилось. Пять признаков; ответы: держать, выйти, перевернуться. Правила и пороги — step2/PREREG_HELM.md (заморожены на взлётах до 27.10.2025).
#   Экзамен на истории стрелка НЕ сдала: 34 способа из 34 отняли деньги на обеих половинах. Поэтому она ведёт только свою половину счёта, рядом с простым правилом. Разбор — docs/HELM.md.
#   ПРЕДЕЛ: сумма ставок не больше трети счёта (6 сделок по 5%): в день, когда весь рынок летит вверх, все шорты теряют вместе по 25–30%.
#   Сервер молчал — дочитает минуты и решит так же: счёт идёт с 02.01.2027, 18:00 UTC+8, даже если сервер обновили позже. Сообщения старше 15 минут не шлёт.
#   Данные: Binance (минуты, позиции, премия; открытый адрес, без ключа), цены сделок — минутные свечи Gate. Нет монеты на Binance — признаки по Gate. Ликвидации Gate только записывает: на истории их не было.
#   Telegram: вход и итог листинга и снятия, смена стрелки у всех; о взлётах вход и итог говорит «Быстрый». Общий предел дня с «Решением». Страница: /account (и /account/log). Выключатель XHELM_ON=0, сообщения XHELM_TG=0.
import json, logging, math, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from flask import request, jsonify
import mm_scanner as mm
import xpaper, xsay, xdecide as D, xpupil as U

log = logging.getLogger("xhelm")
VERSION = "xhelm v1.0 · 02.01"
ON = os.environ.get("XHELM_ON", "1") == "1"; TG = os.environ.get("XHELM_TG", "1") == "1"
START, LOOK, BASE, STAKE, MAXN, COST, GOAL, KEY = 1798884000, 1801562400, 1000., .05, 6, .004, 500., "helm_v1"    # 02.01.2027 18:00; первый взгляд 02.02.2027 18:00 (UTC+8)
KIND = {"взлёт": dict(имя="Взлёт без покупателей", тейк=.12, стоп=.30, срок=86400, раз=57, ход=.0197), "листинг": dict(имя="Листинг в Корее", тейк=None, стоп=.28, срок=7 * 86400, раз=8, ход=.108), "снятие": dict(имя="Сутки до снятия с Binance", тейк=None, стоп=.25, срок=86400, раз=2, ход=.105)}  # раз — случаев в месяц, ход — остаток на сделку на истории
BE, SD = (-.52196, 19.36779, 15.0124, 38.30221, -.36775, -.15007), 1.55354                       # ожидаемый ход за час при такой силе: прямая по здоровым падениям (step2/out/helm_frozen/force.json)
BIG = "ETH BNB SOL XRP DOGE ADA LINK AVAX LTC DOT BCH TRX ETC FIL ATOM UNI NEAR AAVE XLM THETA ALGO VET SAND AXS CRV SUSHI ZEC DASH XTZ ICP".split()
WORD = {"держать": "🟢 держать", "выйти": "🟠 выйти", "перевернуться": "🔵 перевернуться"}
L, LOCK, C, MR = {"open": [], "done": [], "мимо": [], "счёт": {"простая": BASE, "стрелка": BASE}, "речь": []}, threading.RLock(), {}, {}
esc, num, my = D.esc, xsay.num, xsay.my
def pc(v, d=1): return "0%" if v is not None and not round(100 * v, d) else D.pc(v, d)

# ───────────── данные ─────────────
def kl(sy, a, b, path="klines"):
    """{минута: конец, оборот, покупки, низ, начало}"""
    return {int(x[0]) // 1000: (float(x[4]), float(x[7]), float(x[10]), float(x[3]), float(x[1])) for x in U.get(f"{U.FAPI}/{path}", symbol=sy, interval="1m", startTime=int(a) * 1000, endTime=int(b) * 1000 - 1, limit=max(5, min(1500, int(b - a) // 60 + 2)))}
def gk(c, a, b): return {int(x["t"]): (float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0)) for x in U.get(f"{U.GATE}/candlesticks", contract=f"{c}_USDT", interval="1m", **{"from": int(a), "to": int(b) - 1})}
def gs(c, a): return {int(x["time"]): x for x in U.get(f"{U.GATE}/contract_stats", contract=f"{c}_USDT", interval="5m", limit=1000, **{"from": int(a) // 300 * 300})}
def market(a, b, get=None):
    """Средний ход крупных монет по пятиминуткам, {начало: ход}. Чего нет — дочитываю"""
    a, b = int(a) // 300 * 300, int(b) // 300 * 300
    for _ in range(6):
        miss = [t for t in range(a, b, 300) if t not in MR]
        if not miss: return
        piece(miss[0], min(b, miss[0] + 490 * 300), get); a = min(b, miss[0] + 490 * 300)
def piece(a, b, get=None):
    def one(c):
        try: return {int(x[0]) // 1000: math.log(float(x[4]) / float(x[1])) for x in (get or U.get)(f"{U.FAPI}/klines", symbol=c + "USDT", interval="5m", startTime=a * 1000, endTime=b * 1000 - 1, limit=(b - a) // 300 + 2)}
        except U.Closed: raise
        except Exception: return {}
    with ThreadPoolExecutor(6) as p: R = list(p.map(one, BIG))
    for t in range(a, b, 300):
        v = [max(-.05, min(.05, r[t])) for r in R if t in r]
        if len(v) > 9: MR[t] = sum(v) / len(v)
    for t in sorted(MR)[:-2400]: MR.pop(t)
def mk(a, b): return sum(MR.get(t, 0.) for t in range(int(a) // 300 * 300, int(b) // 300 * 300, 300))
def symbol(c, now, G):
    for s, b in U.symbols(now).items():
        if U.twin(b, G) == c: return s
def birth(g, now, G):
    """Мерки сделки, снятые в миг входа: обычный размах, обычный оборот, позиции"""
    g["sy"] = symbol(g["c"], now, G); t = g["t"] // 60 * 60
    if g["sy"]: h = [float(x[4]) for x in U.get(f"{U.FAPI}/klines", symbol=g["sy"], interval="1h", endTime=t * 1000, limit=169)]; k = kl(g["sy"], t - 4500, t); q = sum(x[1] for x in k.values())
    else: h = [float(x["c"]) for x in U.get(f"{U.GATE}/candlesticks", contract=f"{g['c']}_USDT", interval="1h", **{"from": t - 169 * 3600, "to": t})]; q = sum(x[4] for x in gk(g["c"], t - 4500, t).values())
    r = [math.log(y / x) for x, y in zip(h[:-1], h[1:]) if x > 0 and y > 0]; g["s7"] = math.sqrt(sum(x * x for x in r) / max(len(r), 1) * 24) if len(r) > 20 else .1; g["vr"] = max(q, 1.) / 75 * 60; o = oi(g, t - 900, t + 1); g["поз0"] = o[max(o)] if o else None
def oi(g, a, b):
    if g["sy"]: return {int(x["timestamp"]) // 1000: float(x["sumOpenInterest"]) for x in U.get(f"{U.FDATA}/openInterestHist", symbol=g["sy"], period="5m", startTime=int(a) * 1000, endTime=int(b) * 1000, limit=500)}
    return {t: float(x["open_interest"]) for t, x in gs(g["c"], a).items() if a <= t <= b and float(x.get("open_interest") or 0) > 0}
def slow(g, a, b, now):
    """Раз в пять минут: позиции, премия, ликвидации, рынок"""
    x = C.setdefault(g["id"], {"oi": {}, "pr": {}, "t": 0, "b": 0})
    if now - x["t"] < 290 and x["b"] >= b - 300: return x
    for k, f in (("oi", lambda: oi(g, a - 4200, b)), ("pr", lambda: {t: 100 * v[0] for t, v in kl(g["sy"], a - 3700, b, "premiumIndexKlines").items()} if g["sy"] else {})):
        try: x[k] = f()
        except U.Closed: raise
        except Exception as e: log.info("xhelm: %s %s: %s", g["c"], k, type(e).__name__)
    try: z = [v for t, v in gs(g["c"], b - 3600).items() if t < b]; g["ликв"] = [round(sum(float(v.get(k) or 0) for v in z)) for k in ("long_liq_usd", "short_liq_usd")]
    except Exception: pass
    market(min(a, g["t"]) - 3900, b); x.update(t=now, b=b); return x

# ───────────── стрелка: что должно было случиться и не случилось ─────────────
def last(M, t):
    """последнее известное к моменту t"""
    return next((M[k] for k in range(t, t - 2400, -60) if k in M), None)
def signs(g, K, x, t):
    """Закрытие минуты, что началась в t → пять признаков [имя, горит, слова], главный, ход за час: ждали и вышло"""
    e = t + 60; W = [K[k] for k in range(e - 3600, e, 60) if k in K]; p, p0 = last({k: v[0] for k, v in K.items()}, t), last({k: v[0] for k, v in K.items()}, t - 3600)
    if p is None or p0 is None or not W: return None
    q, b = sum(w[1] for w in W), sum(w[2] for w in W); r = math.log(p / p0); sh = b / q if q > 0 else .5; f = e // 300 * 300; o1, o0 = last(x["oi"], f), last(x["oi"], f - 3600); d = math.log(o1 / o0) if o1 and o0 else 0.; a1, a0 = last(x["pr"], t), last(x["pr"], t - 3600); hs = max(g["s7"] / math.sqrt(24), 1e-4); cl = lambda v: max(-5., min(5., v)); F = ((2 * b - q) / g["vr"], d, mk(e - 3600, e), a1 - a0 if a1 is not None and a0 is not None else 0., math.log((q + .01 * g["vr"]) / g["vr"])); w = BE[0] + sum(k * cl(v) for k, v in zip(BE[1:], F)); res = (max(-8., min(8., r / hs)) - w) / SD
    lc = math.log(g["bx"] / p) if g.get("bx") else 0.; po = math.log(o1 / g["поз0"]) if o1 and g.get("поз0") else None; nd = (e - g.get("дно_t", g["t"])) / 3600; m = mk(g["t"] + 299, e); P = [["Сила без результата", res >= 1.5, f"ждали {pc(math.expm1(w * hs))} за час, вышло {pc(math.expm1(r))}"], ["Набились шорты", po is not None and po >= .15 and r >= 0, "нет данных" if po is None else f"позиций {pc(math.expm1(po), 0)} с входа"], ["Нет нового дна", nd >= 2 and lc < .03, f"{nd:.1f} ч без нового дна".replace(".", ",")], ["Покупатели вернулись", sh >= .535 and r > 0, f"покупок {100 * sh:.0f} из 100 $ за час"], ["Рынок тянет вверх", m >= .02, f"рынок {pc(m)} с входа"]]; return P, sh >= .55 and r > 0, w * hs, r
def verdict(P, main):
    n = sum(p[1] for p in P); hot = [f"{p[0].lower()}: {p[2]}" for p in P if p[1]]; s = "держать" if not main else "перевернуться" if n >= 3 else "выйти"
    return s, ("Падение здоровое: " + P[0][2] if not hot else "; ".join(hot[:3])[0].upper() + "; ".join(hot[:3])[1:]) + "."

# ───────────── одна сделка: минута за минутой ─────────────
def close(g, k, px, t, why, pay):
    """Рука k закрыла сделку"""
    u = next((v for v in (pay(g["c"], g["t"], t) for _ in range(3)) if v is not None), None); r = round(1 - px / g["px"] - COST + (u or 0), 5); g[k] = {"t": int(t), "px": px, "почему": why, "итог": r, "фандинг": u, "$": round(g["ставка"][k] * r, 2)}; L["счёт"][k] = round(L["счёт"][k] + g[k]["$"], 2); g[k]["счёт"] = L["счёт"][k]
def tell(g, k, t): L["речь"].append({"id": g["id"], "что": k, "t": int(t)})
def advance(g, now, pay=None, src=None):
    """Дочитать закрытые минуты. Сначала простая рука, потом стрелка; стрелка выходит по открытию следующей минуты"""
    pay = pay or U.fund; a, end = g["до"], int(now) // 60 * 60; b = min(end, a + 1380 * 60)
    if a >= b: return False
    Q = (src or gk)(g["c"], a, b); K = x = None
    try:
        if "s7" not in g: birth(g, now, L.get("G") or {})
        if "стрелка" not in g:
            K = kl(g["sy"], a - 3660, b) if g["sy"] else {}
            if not g["sy"]: Z, T = gk(g["c"], a - 3660, b), gs(g["c"], a - 4200); K = {t: (v[3], v[4], v[4] * (lambda k: k / (1 + k) if k > 0 else .5)(float((T.get(t // 300 * 300) or {}).get("lsr_taker") or 1)), v[2], v[0]) for t, v in Z.items()}
            x = slow(g, a, b, now)
    except U.Closed as e:
        L["err"] = str(e)
        if now - a < 1800: return False
    except Exception as e:
        L["err"] = f"признаки {g['c']}: {type(e).__name__}"; log.warning("xhelm: %s: %s", g["c"], repr(e)[:200])
        if now - a < 1800: return False                                                          # полчаса жду признаков, потом веду простой рукой без них
    for t in range(a, b, 60):
        q = Q.get(t)
        if q:
            o, h, l, c = q[:4]; first = t <= g["t"]; g["сейчас"] = c
            if g.get("выйти_на") and "стрелка" not in g: close(g, "стрелка", o, t, "стрелка погасла", pay)
            r = (max(g["стоп"], g["стоп"] if first else o), "стоп") if h >= g["стоп"] else (g["тейк"], "тейк") if g.get("тейк") and l < g["тейк"] and not first else (c, "срок") if t + 60 >= g["T"] else None
            if r:
                for k in ("простая", "стрелка"):
                    if k not in g: close(g, k, r[0], t + 60, r[1], pay)
                if g.get("смена") and g["стрелка"]["почему"] == "стрелка погасла": g["переворот"] = round(r[0] / g["стрелка"]["px"] - 1 - COST - ((g["простая"]["фандинг"] or 0) - (g["стрелка"]["фандинг"] or 0)), 5)
                tell(g, "итог", t + 60); g["до"] = t + 60; return True
        if K and t in K:
            g.setdefault("bx", K[t][4]); g.setdefault("дно", g["bx"])
            if K[t][3] < g["дно"] * (1 - 1e-9): g["дно"], g["дно_t"] = K[t][3], t + 60
            s = signs(g, K, x or {"oi": {}, "pr": {}}, t) if "стрелка" not in g and not g.get("выйти_на") else None
            if s:
                P, main, w, r = s; g["знаки"] = P; g["минут"] = (t + 60 - g["t"]) // 60; v, why = verdict(P, main and g["минут"] > 60); g["ответ"], g["отчего"] = v, why
                if v != "держать": g["выйти_на"] = t + 60; g["смена"] = [t + 60, v, why, g["минут"], g.get("сейчас") or g["px"], sum(z[1] for z in P)]; tell(g, "смена", t + 60)
    g["до"] = b; return True

# ───────────── входы и круг ─────────────
def fresh(now):
    """Новые сделки трёх причин из соседних модулей, по времени"""
    o = []; M = sys.modules.get; F, K, B = M("xfast"), M("xupbit"), M("xbdl"); have = {g["id"] for g in L["open"] + L["done"]} | {m["id"] for m in L["мимо"]}
    for g in list(F.L["log"]) if F else []:
        if g["в"] == "Е" and g["t"] >= START: o.append(dict(id=f"взлёт-{g['c']}-{g['t']}", вид="взлёт", c=g["c"], t=g["t"], px=g["px"], почему=f"за час взлетела на {100 * g['час']:.0f}%, а покупок {100 * g['покупки']:.0f} из 100 $", связь=g["id"]))
    for e in list(K.L.get("ev") or []) if K else []:
        if e.get("px") and e["t_seen"] >= START and e.get("late_h", 9) <= 6: o.append(dict(id=f"листинг-{e['coin']}-{e['t_seen']}", вид="листинг", c=e["coin"], t=e["t_seen"], px=float(e["px"]), почему=f"час назад начались торги на {'Upbit' if e['src'] == 'upbit' else 'Bithumb'}"))
    for e in list(B.L.get("e24") or []) if B else []:
        if e.get("px") and e.get("t_in", 0) >= START: o.append(dict(id=f"снятие-{e['c']}-{e['t_in']}", вид="снятие", c=e["c"], t=e["t_in"], px=float(e["px"]), T=e["D"], почему="Binance снимает монету через сутки"))
    return sorted((g for g in o if g["id"] not in have and g["t"] <= now), key=lambda g: g["t"])
def enter(g):
    k = KIND[g["вид"]]; same = next((x for x in L["open"] if x["c"] == g["c"]), None); near = g["вид"] == "листинг" and any(x["c"] == g["c"] and x["вид"] == "листинг" and g["t"] - x["t"] < 5 * 86400 for x in L["open"] + L["done"])
    why = "эта монета уже открыта" if same else "второй листинг той же монеты за пять дней" if near else f"занято {MAXN} из {MAXN}" if len(L["open"]) >= MAXN else None
    if why: L["мимо"].append({"id": g["id"], "c": g["c"], "вид": g["вид"], "t": g["t"], "почему": why}); return None
    g.update(T=int(g.get("T") or g["t"] + k["срок"]), стоп=g["px"] * (1 + k["стоп"]), тейк=g["px"] * (1 - k["тейк"]) if k["тейк"] else None, до=g["t"] // 60 * 60, ставка={h: round(STAKE * v, 2) for h, v in L["счёт"].items()}, ответ="держать", отчего="Сделка только открыта, сужу с шестидесятой минуты."); L["open"].append(g); tell(g, "вход", g["t"]); return g
def roll(now, pay=None, src=None):
    ch = False
    for g in sorted(L["open"], key=lambda g: g["до"]):
        while g in L["open"] and g["до"] < int(now) // 60 * 60:
            try: k = advance(g, now, pay, src)
            except U.Closed: raise
            except Exception as e: L["err"] = f"свечи {g['c']}: {type(e).__name__}"; log.warning("xhelm: %s: %s", g["c"], repr(e)[:200]); k = False
            if "простая" in g: L["open"].remove(g); L["done"].append(g); C.pop(g["id"], None); [g.pop(z, None) for z in ("bx", "дно", "дно_t", "выйти_на", "до")]; ch = True
            if not k: break
            ch = True
    return ch
def step(now=None, G=None, post=None, pay=None, src=None):
    """Раз в минуту: новые сделки, закрытые минуты открытых, слова"""
    now = now or time.time(); m = int(now) // 60
    if L.get("m") == m or now % 60 < 4: return False
    with LOCK:
        L["m"] = m; L["t"] = int(now); L.pop("err", None); ch = False; N = fresh(now)
        if N or any("s7" not in g for g in L["open"]): L["G"] = G or U.gate()
        for g in N: roll(g["t"], pay, src); enter(g); ch = True                                  # чтобы предел считался на час входа, а не на сейчас
        ch |= roll(now, pay, src); L["done"] = L["done"][-3000:]; L["мимо"] = L["мимо"][-500:]
        return bool(speak(now, post) if TG or post else L["речь"].clear()) | ch

# ───────────── Telegram ─────────────
def side(g): return f"{pc(1 - (g.get('сейчас') or g['px']) / g['px'])}"
def hello(g): k = KIND[g["вид"]]; return "\n".join([f"🔻 {g['c']} ВНИЗ", "Бумага, счёт", f"Почему: {g['почему']}", f"Вход: {num(g['px'])}", f"Стоп: {num(g['стоп'])} (+{100 * k['стоп']:.0f}%)", f"Не позже: {my(g['T'], '%d.%m, %H:%M')} (UTC+8)", f"Доля: {100 * STAKE:.0f}% счёта"])
def turn(g): t, v, why, m, px, n = g["смена"]; return "\n".join([f"{WORD[v].split()[0]} {g['c']}: стрелка «{v}»", f"Бумага. Шорт от {num(g['px'])} в {my(g['t'])}, сейчас {num(px)} ({pc(1 - px / g['px'])})", f"Почему: {why}", "Простое правило держит дальше.", "На истории такие сигналы чаще ошибались, это запись, а не совет.", f"{my(t)} (UTC+8)"])
def bye(g): a, b = g["простая"], g["стрелка"]; return "\n".join([f"{'✅' if a['итог'] > 0 else '❌'} {g['c']}: {'взяли' if a['итог'] > 0 else 'потеряли'} {pc(abs(a['итог'])).lstrip('+')}", f"Бумага, после издержек. Вышли: {a['почему']}, {num(a['px'])}", f"Стрелка: {pc(b['итог'])}" + (", вышла раньше" if b["почему"] == "стрелка погасла" else ", держала до конца"), f"Счёт: {D.usd(a['счёт'])} у правила, {D.usd(b['счёт'])} у стрелки"])
def speak(now, post=None):
    ch = False; A = {g["id"]: g for g in L["open"] + L["done"][-50:]}
    for s in list(L["речь"]):
        g = A.get(s["id"]); L["речь"].remove(s); ch = True
        if not g or now - s["t"] > 900 or (g["вид"] == "взлёт" and s["что"] != "смена"): continue     # о взлётах вход и итог говорит «Быстрый»
        F = sys.modules.get("xfast"); r = g.get("tg") or next((x.get("tg") for x in (F.L["log"] if F else []) if x["id"] == g.get("связь")), None); i = D.say({"вход": hello, "смена": turn, "итог": bye}[s["что"]](g), r, now, post)
        if i and not g.get("tg"): g["tg"] = r or i
    return ch

# ───────────── хранение ─────────────
def load(): r = xpaper.q("SELECT js FROM paper_xarb WHERE id = %s", (KEY,), fetch=True); L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1
def save():
    if L.get("loaded"):
        with LOCK: js = json.dumps({k: L[k] for k in ("open", "done", "мимо", "счёт", "речь")}, ensure_ascii=False)
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (KEY, js))
def loop():
    time.sleep(230)
    while not L.get("loaded"):
        try: load()
        except Exception: log.exception("xhelm load"); time.sleep(60)
    while True:
        try:
            if step(): save(); D.save()
        except U.Closed as e: L["err"] = str(e); time.sleep(60)
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xhelm")
        time.sleep(7)

# ───────────── страница ─────────────
HANDS = (("Простое правило", "простая"), ("Стрелка", "стрелка"))
def month(k, m): return [g for g in L["done"] + L["open"] if k in g and my(g[k]["t"], "%Y-%m") == m]
def th(v): return f"{v:,.0f} $".replace(",", " ")
def plus(v, d=0): return f"{v:+.{d}f} $".replace(".", ",").replace("-", "−") if round(v, d) else "0 $"
def status(now):
    if not L.get("t"): return "Первый взгляд ещё не прошёл." + (" Счёт начнётся 02.01 в 18:00." if now < START else "")
    return f"{my(L['t'], '%d.%m %H:%M')} UTC+8." + (f" ⚠️ Молчит {(now - L['t']) / 60:.0f} минут." if now - L["t"] > 400 else "") + (f" Сбой: {L['err']}." if L.get("err") else "")
def hands(now):
    m = my(now, "%Y-%m"); R = []
    for n, k in HANDS: z = [g[k]["итог"] for g in L["done"]]; R.append((n, D.usd(L["счёт"][k]), plus(sum(g[k]["$"] for g in month(k, m)), 2), f"{sum(x > 0 for x in z)} из {len(z)}", pc(min(z)) if z else "—"))
    return D.tab(("Кто ведёт", "Счёт из 1000 $", "За месяц", "В плюсе", "Худшая"), R, "n")
def card(g):
    out = "стрелка" in g; h = f"<div class=c><div class=big>{esc(g['c'])}: {WORD[g['ответ']]}</div><div>{esc(g['отчего'])}</div><div class=m>{KIND[g['вид']]['имя']}, шорт с {my(g['t'], '%d.%m %H:%M')}. {esc(g['почему'][0].upper() + g['почему'][1:])}.</div><div class=g>" + "".join(f"<div class=m>{k}<b>{esc(v)}</b></div>" for k, v in (("Вход", num(g["px"])), ("Сейчас", f"{num(g.get('сейчас'))} ({side(g)})"), ("Стоп", num(g["стоп"])), ("Тейк", num(g["тейк"])) if g.get("тейк") else ("Не позже", my(g["T"], "%d.%m %H:%M")))) + "</div>"
    if out: h += f"<div class=m>Стрелка вышла в {my(g['стрелка']['t'])} по {num(g['стрелка']['px'])}: {pc(g['стрелка']['итог'])}. Простое правило держит.</div>"
    if g.get("знаки"): h += D.tab(("Что не случилось", "Сейчас", ""), [(a, c, "горит" if b else "") for a, b, c in g["знаки"]])
    if g.get("ликв") and sum(g["ликв"]): h += f"<div class=m>Ликвидации на Gate за час: лонгов {th(g['ликв'][0])}, шортов {th(g['ликв'][1])}. Только записываю.</div>"
    return h + "</div>"
def goal(now):
    """Сколько за месяц, какой размер нужен при таком ходе, где теряется больше всего"""
    m = my(now, "%Y-%m"); Z = [g for g in L["done"] if now - g["простая"]["t"] < 30 * 86400]; days = max(1., min(30., (now - START) / 86400)); got = sum(g["простая"]["$"] for g in month("простая", m)); live = len(Z) >= 20; per = sum(g["простая"]["итог"] for g in Z) * 30 / days if live else sum(k["раз"] * k["ход"] for k in KIND.values()); b = f"<h2>Путь к цели</h2><div class=big>{plus(got)} из {GOAL:.0f} $ за этот месяц</div>"; w = "по живым сделкам за 30 дней" if live else "по истории, пока живых сделок меньше двадцати"
    if per > 0:
        need = GOAL / per; f = th; b += D.tab(("Чтобы выходило 500 $ в месяц", "Ход как сейчас", "Ход вдвое меньше"), [("Размер одной сделки", f(need), f(2 * need)), (f"Счёт, если сделка — {100 * STAKE:.0f}% счёта", f(need / STAKE), f(2 * need / STAKE)), (f"Этот счёт в 1000 $ даёт в месяц", f(per * STAKE * BASE), f(per * STAKE * BASE / 2))], "n") + f"<div class=m>Ход взят {w}. Это оценка, а не обещание.</div>"
    else: b += f"<div>{w[0].upper() + w[1:]} счёт в минусе: размер не поможет, пока ход меньше нуля.</div>"
    A = [g["простая"] for g in L["done"]]; S = lambda w: sum(x["$"] for x in A if x["почему"] == w and x["$"] < 0); d = [(g["простая"]["$"] - g["стрелка"]["$"]) for g in L["done"] if g["стрелка"]["почему"] == "стрелка погасла"]; R = sorted([("Стопы", S("стоп")), ("Вышел срок, а цена выше", S("срок")), ("Издержки 0,4% на сделку", -COST * sum(g["ставка"]["простая"] for g in L["done"])), ("Фандинг", min(0., sum((g["простая"]["фандинг"] or 0) * g["ставка"]["простая"] for g in L["done"]))), ("Ложные тревоги стрелки (только её рука)", -sum(x for x in d if x > 0))], key=lambda a: a[1]); return b + "<h2>Где теряется больше всего</h2>" + (D.tab(("Что", "Отняло"), [(n, plus(v, 2)) for n, v in R if v < 0], "n") if any(v < 0 for _, v in R) else "<div>Потерь ещё не было.</div>") + "<div class=m>На истории взлётов стопы вернули рынку 70 из каждых 100 $, взятых тейками. Издержки уже внутри.</div>"
def line(now):
    o = L["open"]; return f"Занято {len(o)} из {MAXN} мест, в деле {D.usd(sum(g['ставка']['простая'] for g in o))} из {D.usd(L['счёт']['простая'] / 3)} возможных."
def section(now=None):
    now = now or time.time(); return f"<h2>💼 Счёт</h2><div class=m>{esc(status(now))} Бумага: настоящих сделок нет.</div>" + hands(now) + D.tab(("Открыто", "Итог сейчас", "Стрелка"), [(g["c"], side(g), WORD[g["ответ"]]) for g in L["open"]], "n") * bool(L["open"]) + f"<p><a href='/account?t={esc(request.args.get('t', ''))}'>Почему так, путь к 500 $ в месяц, закрытые</a></p>"
@mm.app.route("/account")
def account_page():
    if not D.ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Счёт</title>" + D.CSS + f"<h1>💼 Счёт</h1><div class=m>{esc(status(now))} Бумага: настоящих сделок нет.</div>" + hands(now) + f"<div class=m>Сделки одни и те же, выходы разные. Первый взгляд {my(LOOK, '%d.%m.%Y')}. Стрелка лучше, если её прибавка больше нуля при t от 2,5 и она погасла хотя бы в 40 сделках. На истории она не помогла.</div><h2>Открытые</h2><div>{line(now)}</div>" + "".join(card(g) for g in L["open"]) + goal(now)
        b += "<h2>Сколько сделок держать сразу</h2><div>Не больше шести по 5% счёта. В дни, когда весь рынок летел вверх на 16–40%, шорты теряли все вместе по 16–30%, и число сделок не спасало. Спасает сумма: не больше трети счёта, тогда худший день отнимает около десятой части.</div>"
        if L["done"]: b += "<h2>Закрытые</h2>" + D.tab(("Монета", "Причина", "Правило", "Стрелка", "Стрелка погасла", "Почему вышли"), [(g["c"], g["вид"], pc(g["простая"]["итог"]), pc(g["стрелка"]["итог"]), f"на минуте {g['смена'][3]}" if g["стрелка"]["почему"] == "стрелка погасла" else "—", g["простая"]["почему"]) for g in L["done"][::-1][:40]], "n"); z = [g["переворот"] for g in L["done"] if "переворот" in g]; b += f"<div class=m>Если бы на сигнале переворачивались: сделок {len(z)}, в среднем {pc(sum(z) / len(z))}.</div>" if z else ""
        if L["мимо"]: b += "<h2>Не взяли</h2>" + D.tab(("Монета", "Причина", "Когда", "Почему"), [(x["c"], x["вид"], my(x["t"], "%d.%m %H:%M"), x["почему"]) for x in L["мимо"][::-1][:15]])
        return b
@mm.app.route("/account/log")
def account_log():
    if not D.ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, **{k: L.get(k) for k in ("t", "err", "счёт", "open", "done", "мимо")}})

if ON: threading.Thread(target=loop, daemon=True, name="xhelm").start()
