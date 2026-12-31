# xany.py — 🧭 ЛЮБАЯ МОНЕТА (31.12.2026): куда, на какой срок, насколько уверенно, почему, что отменит и как часто такие ответы сбывались. НИЧЕГО НЕ ТОРГУЕТ.
#   ОТКУДА ОТВЕТ (условия записаны до расчёта: step2/PREREG_ANY.md, итоги docs/ANY.md). Мерка на 14 рангах, которые бот видит сам. Обучена на 2025, проверена на 2026, 2023–2024 и один раз на 2022.
#   ЧТО ПРОВЕРЕНО: «вверх или вниз» на обычном графике не видно ни на одном сроке. Видно, кто отстанет от рынка, а кто обгонит. И только у самых выраженных монет.
#   ПРАВИЛО ЧЕСТНОСТИ: сторона называется, если в ХУДШЕМ из четырёх лет такие ответы сбывались хотя бы в 55 случаях из 100. «Вниз» — то же условие для цены в долларах. «Вверх» условие не прошло ни разу,
#     поэтому страница его не говорит. Всё остальное — «не знаю».
#   ЭТО НЕ ДЕНЬГИ: после фандинга и издержек среднее около нуля или ниже. Отстают чаще, но редкий взлёт забирает всё.
#   КРУГ: каждый ответ по запросу и раз в сутки все видимые стороны записываются до исхода → в срок сверка с медианой монет, записанных в ту же минуту → доверие по суткам. 20 живых суток не лучше монетки — ступень гаснет сама.
#   ВСЁ В ОДНОМ ОТВЕТЕ (v2.0, docs/INCOME.md): причина из xmind сильнее графика и ставится первой; рядом сила, опасность, приток людей, минута, новости. Новость сама стороны не даёт (проверено).
#   ВОЗРАСТ: доверие считает xage — живое важнее старого, без подтверждений вероятность сползает к монетке. Рядом с точностью всегда стоит, остаётся ли доход: ход минус фандинг и издержки, и то же с защитой рынком.
#   ЗАКОН ЧЕСТНОЙ ЛОТЕРЕИ: «кто отстанет» верно в 56–59 случаях из 100, но честная лотерея с теми же исходами даёт столько же. Поэтому такие ответы денег не оставляют.
#   ПРОМАХ больше двух обычных ходов уходит загадкой (/any/log и общий список /mind/puzzles).
#   Данные берёт у xstory (журнал входов, раз в час) и xfree (свечи). Страницы: /any, /any?c=BTC, /any/brief, /any/log. Выключатель XANY_ON=0.
import html, json, logging, math, os, statistics, sys, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm
import xage
import xpaper

log = logging.getLogger("xany")
VERSION = "xany v2.0 · 31.12"
ON = os.environ.get("XANY_ON", "1") == "1"
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
MINC, LOG_MAX, PASS, FRESH, COST = 60, 4000, 55.0, 600, .004                                  # монет для рангов; записей; порог худшего года; свежесть цен записи, с; издержки на круг
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
L, LOCK = {}, threading.RLock()

FEAT = ["размах", "новых_за_сутки", "ОИ_к_обороту", "заперты_лонги", "заперты_шорты", "боль_лонгов", "боль_шортов", "толпа", "ход24", "ход7д", "ход30д", "рост_ОИ", "место30д", "размах_сутки"]
# веса на рангах −0,5…+0,5; плюс — «обгонит рынок»; th — пороги средней и высокой уверенности (по 2025 году)
LIN = {
    24: dict(w=[-0.5136, -0.4569, -0.306, 0.0728, -0.1936, -0.1149, 0.176, 0.1634, -0.2339, -0.1187, -0.0143, 0.074, 0.0765, -0.058], b=0.0182, th=[0.0561, 0.0815]),
    72: dict(w=[-0.6622, -0.2294, -0.0897, 0.1429, -0.3028, -0.208, 0.3365, 0.1948, -0.1809, -0.0675, 0.0226, 0.0481, 0.0289, -0.1038], b=0.019, th=[0.0679, 0.0969]),
    168: dict(w=[-0.7608, -0.1661, -0.0322, 0.0989, -0.3637, -0.2304, 0.3723, 0.2609, -0.1381, 0.0435, 0.025, 0.0036, -0.0041, -0.1162], b=0.0259, th=[0.0798, 0.1134])}
# доля сбывшихся ответов по годам (средняя по случаям), %: против рынка и в долларах. Здесь только ступени, прошедшие правило честности
TAB = {
    (168, -1, "высокая"): dict(рынок={2022: 57.3, 2023: 57.1, 2024: 55.6, 2026: 58.0}, доллары={2022: 57.9, 2023: 54.6, 2024: 54.6, 2026: 60.6}),
    (24, 1, "высокая"): dict(рынок={2022: 57.9, 2023: 55.2, 2024: 56.6, 2026: 61.1}, доллары={2022: 47.0, 2023: 51.4, 2024: 49.0, 2026: 47.2}),
    (24, -1, "высокая"): dict(рынок={2022: 57.2, 2023: 57.3, 2024: 56.1, 2026: 55.9}, доллары={2022: 55.5, 2023: 56.0, 2024: 55.8, 2026: 57.2}),
    (72, 1, "высокая"): dict(рынок={2022: 57.9, 2023: 55.5, 2024: 57.7, 2026: 61.9}, доллары={2022: 46.6, 2023: 52.3, 2024: 47.3, 2026: 45.3}),
    (72, -1, "высокая"): dict(рынок={2022: 57.6, 2023: 58.2, 2024: 56.3, 2026: 59.3}, доллары={2022: 57.6, 2023: 56.4, 2024: 54.6, 2026: 61.5}),
    (72, -1, "средняя"): dict(рынок={2022: 56.1, 2023: 55.2, 2024: 55.4, 2026: 55.7}, доллары={2022: 55.9, 2023: 52.1, 2024: 52.6, 2026: 58.8})}
# что оставалось после фандинга и издержек на истории, % на сделку: худший и лучший год (docs/ANY.md, docs/INCOME.md)
LEFT = {(24, -1, "высокая"): (-.73, -.10), (24, 1, "высокая"): (-.76, -.03), (72, -1, "высокая"): (-1.12, .08), (72, -1, "средняя"): (-1.12, .08), (72, 1, "высокая"): (-.82, .13), (168, -1, "высокая"): (-5.24, 2.11)}
SAY = {24: "сутки", 72: "трое суток", 168: "неделя"}; ON_ = {24: "на сутки", 72: "на трое суток", 168: "на неделю"}

def xs(): return sys.modules.get("xstory")

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))

# ───────────── признаки и мерка ─────────────
def feats(f, cd, raw, h):
    """Поля xstory + свечи + строка Gate → 14 признаков или None. Свечи — закрытые часы подряд."""
    M = xs(); cl, v = cd["c"], cd["v"]; n = len(cl)
    if n < 721 or min(cl[-721], cl[-25]) <= 0: return None
    x = raw.get(h - 3600) or raw.get(h - 7200); v24, v7 = sum(v[-24:]), sum(v[-168:]) / 7; hi, lo = max(cd.get("h", cl)[-720:]), min(q for q in cd.get("l", cl)[-720:] if q > 0)
    r = [math.log(b / a) for a, b in zip(cl[-25:-1], cl[-24:]) if a > 0 and b > 0]; s1 = math.sqrt(sum(q * q for q in r) / max(len(r), 1) * 24)
    o = {k: f.get(k) for k in FEAT}; o.update(ОИ_к_обороту=x[0] / v24 if x and x[0] and v24 else None, ход30д=cl[-1] / cl[-721] - 1, место30д=math.log(cl[-1] / lo) / math.log(hi / lo) if hi > lo else None, размах_сутки=s1 / f["размах"] if f.get("размах") else None)
    o["обычный"] = abs(math.log(cl[-1] / cl[-25])) <= 2 * f["размах"] and v24 <= 3 * v7; o["px"] = f.get("px"); return o

def rank1(v, V):
    """Ранг значения среди монет часа, −0,5…+0,5. Нет данных — середина."""
    V = [x for x in V if x is not None]
    if v is None or len(V) < 30: return 0.0
    return (sum(x < v for x in V) + (sum(x == v for x in V) + 1) / 2) / len(V) - .5

def lean(o, A):
    """→ ({срок: вероятность обогнать рынок}, ранги)."""
    R = [rank1(o.get(k), [a.get(k) for a in A]) for k in FEAT]; return {h: 1 / (1 + math.exp(-(m["b"] + sum(a * b for a, b in zip(m["w"], R))))) for h, m in LIN.items()}, R

def level(h, p): u = abs(p - .5); return "высокая" if u >= LIN[h]["th"][1] else "средняя" if u >= LIN[h]["th"][0] else "низкая"

# ───────────── доверие ─────────────
def groups(k, kind):
    d = {}
    for g in L.get("log") or []:
        v = (g.get("факт") or {}).get(kind)
        if v is not None and g["s"] and (g["h"], g["s"], g["ступень"]) == k: d.setdefault(g["t"] // 86400, []).append(v)
    return [sum(v) / len(v) for _, v in sorted(d.items())][-60:], sum(len(v) for v in d.values())

def dated(k, kind):
    """То же с датами: [(полдень суток, доля сбывшихся)] — для возраста."""
    d = {}
    for g in L.get("log") or []:
        v = (g.get("факт") or {}).get(kind)
        if v is not None and g["s"] and (g["h"], g["s"], g["ступень"]) == k: d.setdefault(g["t"] // 86400, []).append(v)
    return [(q * 86400 + 43200, sum(v) / len(v)) for q, v in sorted(d.items())][-120:]

def trust(k, kind, now=None):
    """(вероятность, верю ли, сколько сверено). Худший год весит 30 суток и тает, живые сутки весят по свежести (xage)."""
    now = now or time.time(); w = min(TAB[k][kind].values()) / 100; G = dated(k, kind); return xage.prob(w, 30, G, now), xage.state(w, G, now) != "погасла", groups(k, kind)[1]

def left(k=None, code=None):
    """Живые чистые итоги ответа: [(время, итог)]; для причины — из журнала xmind. Второй список — с защитой рынком."""
    F = [g for g in L.get("log") or [] if g["s"] and (g["h"], g["s"], g["ступень"]) == k] if k else [g for g in mlog() if g["code"] == code and not g.get("поздно")]
    return [[(g["t"], g["факт"][z]) for g in F if (g.get("факт") or {}).get(z) is not None] for z in ("итог", "с_защитой")]

def mlog(): return getattr(sys.modules.get("xmind"), "L", {}).get("log") or []

def choose(P):
    """Из трёх сроков — тот, где сторона прошла правило честности. «Вниз» в долларах важнее стороны против рынка; дальше решает доля сбывшихся."""
    best = None
    for h, p in P.items():
        k = (h, 1 if p > .5 else -1, level(h, p))
        if k not in TAB: continue
        kind = "доллары" if k[1] < 0 and min(TAB[k]["доллары"].values()) >= PASS else "рынок"
        if kind == "доллары" and not trust(k, kind)[1]: kind = "рынок"
        q, ok_, n = trust(k, kind)
        if ok_ and (best is None or (kind == "доллары", q) > (best[1] == "доллары", best[2])): best = (k, kind, q, n)
    return best

# ───────────── слова ─────────────
def pc(v, d=0): return f"{v * 100:+.{d}f}%".replace(".", ",").replace("-", "−")
WHY = {"размах": lambda f, r: f"монета {'прыгучая' if r > 0 else 'спокойная'}: обычный ход за сутки {f['размах'] * 100:.1f}%".replace(".", ","),
       "новых_за_сутки": lambda f, r: f"{'много новичков' if r > 0 else 'новых людей почти нет'}: за сутки открыто {f['новых_за_сутки'] * 100:.0f}% позиций",
       "заперты_шорты": lambda f, r: f"{'много' if r > 0 else 'мало'} недавних шортов в убытке: {f['заперты_шорты'] * 100:.0f}% всех позиций", "боль_лонгов": lambda f, r: f"{'много' if r > 0 else 'мало'} лонгов в убытке: {f['боль_лонгов'] * 100:.0f}%",
       "толпа": lambda f, r: f"толпа {'в лонге' if (f['толпа'] or 1) > 1 else 'в шорте'}: {f['толпа'] or 0:.1f} лонга на один шорт".replace(".", ","), "ход24": lambda f, r: f"за сутки цена прошла {pc(f['ход24'], 1)}", "ход7д": lambda f, r: f"за неделю цена прошла {pc(f['ход7д'] or 0)}"}

def reasons(f, R, h, s):
    z = sorted(((w * r * s, k, r) for w, r, k in zip(LIN[h]["w"], R, FEAT) if k in WHY and f.get(k) is not None), reverse=True); return [WHY[k](f, r) for v, k, r in z[:3] if v > .02]

def layers(c, f, g, now):
    """Шесть слоёв знания об одной монете: причина, сила, опасность, приток, минута, новости. Каждый говорит только то, что доказал."""
    M = xs(); F = ((getattr(M, "L", None) or {}).get("now") or {}).get(c) or {}; X = sys.modules.get("xmind"); z = ((getattr(X, "L", None) or {}).get("size") or {}).get(c); o = {}
    o["Причина"] = f"{g[1]['имя']}: {g[1]['почему'][0].lower()}{g[1]['почему'][1:]}" if g else "никто не обязан торговать к сроку"
    o["Сила"] = f"обычный ход за сутки {pc(f['размах'], 1)[1:]}" + (f", в 8 случаях из 10 останется в {X.show(z['r'][24])}" if z and (z.get("r") or {}).get(24) else "")
    k = (getattr(M, "TIER", None) or {}).get(F.get("опасность")); o["Опасность"] = f"{F['опасность']}: взлёт на 25% за сутки у {k['взлёт'] * 100:.0f} из 100, обвал на 20% у {k['обвал'] * 100:.0f} из 100" if k else "особой не видно: толпы новичков в монете нет"
    o["Приток"] = f"за сутки открыто {f['новых_за_сутки'] * 100:.0f}% позиций" + (f", вспышка {F['фаза']} ({F['возраст_вспышки']} ч)" if F.get("фаза") else ", вспышки нет")
    try: m = sys.modules["xminute"].for_coin(c) if "xminute" in sys.modules else None
    except Exception: m = None
    o["Минута"] = m["словами"] if m else "ближайшая выплата фандинга стороны не даёт"
    N = [x for x in (getattr(sys.modules.get("xnews"), "L", None) or {}).get("news") or [] if c in (x.get("coins") or []) and now - (x.get("seen") or 0) < 86400]
    o["Новости"] = (f"за сутки {len(N)}, последняя: «{str(N[-1].get('title') or N[-1].get('text') or '')[:90]}». " if N else "за сутки не видел. ") + "Сама новость стороны не даёт (проверено)"; return o

def tell(c, now=None):
    """Ответ по монете: словарь для страницы. Причина сильнее графика. Не знает — так и пишет."""
    now = now or time.time(); f = (L.get("now") or {}).get(c); o = {"монета": c, "версия": VERSION, "когда": lt(L.get("t") or now), "s": 0, "h": 24, "ступень": None}
    if not f: o.update(куда="Не знаю", почему=["нет данных: оборот меньше 1 млн $ в сутки, монета моложе 30 дней или расчёт ещё не готов"], пусто=True); return o
    P, R = lean(f, list(L["now"].values())); q = choose(P); o["сроки"] = [{"срок": SAY[h], "обгонит_рынок": round(p, 3), "уверенность": level(h, p)} for h, p in P.items()]; o["размах"] = f["размах"]; o["обычный_день"] = f["обычный"]
    try: g = xs().cause_of(c, now)
    except Exception: g = None
    o["слои"] = layers(c, f, g, now)
    if g:
        a, x = g; s = x["куда"]; V, Z = left(code=a["code"]); H = max(1, round((a["T"] - now) / 3600)); G = [(q_["t"], q_["факт"]["сбылось"]) for q_ in mlog() if q_["code"] == a["code"] and not q_.get("поздно") and (q_.get("факт") or {}).get("сбылось") is not None]
        o.update(куда="Вниз" if x["мера"] == "вниз" else "Отстанет от рынка" if s < 0 else "Обгонит рынок", s=s, h=H, T=int(a["T"]), ступень="причина:" + a["code"], причина=x["имя"], мера="доллары" if x["мера"] == "вниз" else "рынок", срок="до конца причины", до=lt(a["T"]), вероятность=round(a["p"], 3), сверено=len(G),
                 почему=[x["почему"]], возраст=xage.state(x["p"], G, now), доход=f"на истории {x['осталось']}; {xage.income(V, now)}" + (f"; с защитой рынком {xage.income(Z, now)}" if Z else ""), оговорка="Это про цену в долларах" if x["мера"] == "вниз" else "Это сторона против рынка: если вырастет весь рынок, может вырасти и она", отмена=x["отмена"][0].upper() + x["отмена"][1:])
        return o
    if not f["обычный"]: o.update(куда="Не знаю", почему=["день необычный: цена или оборот вышли далеко за привычное. На таких днях мерка не проверялась"]); return o
    if not q: o.update(куда="Не знаю", почему=["монета не выделяется среди остальных настолько, чтобы отличить ответ от монетки. В худший год такие ответы сбывались реже 55 раз из 100"]); return o
    k, kind, p, n = q; h, s, lv = k; down = kind == "доллары"; V, Z = left(k); a, b = (v / 100 for v in LEFT[k])
    o.update(куда="Вниз" if down else "Скорее отстанет от рынка" if s < 0 else "Скорее обгонит рынок", s=s, h=h, ступень=lv, мера=kind, срок=ON_[h], до=lt(now + h * 3600), вероятность=round(p, 3), сверено=n, почему=reasons(f, R, h, s), годы=TAB[k][kind], возраст=xage.state(min(TAB[k][kind].values()) / 100, dated(k, kind), now),
             доход=f"на истории не остаётся: от {xage.pct(a)} до {xage.pct(b)} на сделку в разные годы. Столько же раз угадала бы честная лотерея; {xage.income(V, now)}",
             оговорка="Это про цену в долларах. Ошибка в 44 случаях из 100 — норма" if down else "Вверх или вниз в долларах — не знаю: " + ("если рынок вырастет, вырастет и она, только слабее" if s < 0 else "если рынок упадёт, упадёт и она, только слабее"),
             отмена=("Монета успокоилась или новые люди перестали приходить" if s < 0 else "Пришли новые люди или монета стала прыгучей") + ". Пересчитываю каждый час: ушла уверенность со своей ступени — ответ отменён")
    return o

def words(o):
    if not o["s"]: return f"{o['монета']}: не знаю. {o['почему'][0][0].upper()}{o['почему'][0][1:]}."
    return f"{o['монета']}: {o['куда'].lower()} {o['срок']} (до {o['до']} Мск), {o['вероятность'] * 100:.0f} из 100, {o['возраст']}. Почему: {'; '.join(o['почему'])}. {o['оговорка']}. Остаётся ли доход: {o['доход']}. Отменит: {o['отмена'][0].lower()}{o['отмена'][1:]}."

# ───────────── запись и сверка ─────────────
def tickers(): return {x["contract"][:-5]: float(x.get("last") or 0) for x in S.get(f"{GATE}/tickers", timeout=20).json() if x.get("contract", "").endswith("_USDT")}

def base(now, px=None):
    """Цены всех монет в минуту записи: от них считается и ход, и рынок."""
    B = L.setdefault("base", [])
    if B and 0 <= now - B[-1]["t"] <= FRESH: return B[-1]
    px = px or tickers(); b = {"t": int(now), "px": {c: px[c] for c in L.get("now") or {} if px.get(c, 0) > 0}}
    if len(b["px"]) < MINC: return None
    B.append(b); return b

def trace(o):
    """Что было видно в минуту записи: по этому следу разбирают промах."""
    y = o.get("слои") or {}; return {"размах": o.get("размах"), "вспышка": "вспышка" in y.get("Приток", "") and "нет" not in y["Приток"], "опасность": y.get("Опасность", "").split(":")[0][:9] if ":" in y.get("Опасность", "") else None, "новость": y.get("Новости", "").startswith("за сутки ") and "не видел" not in y["Новости"], "причина": o.get("причина")}

def write(o, who, now, px=None):
    """Одна живая запись на монету и ответ. Сменился ответ — новая запись, старая остаётся как была."""
    G = L.setdefault("log", [])
    if o.get("пусто") or any(g["c"] == o["монета"] and g["s"] == o["s"] and g["ступень"] == o["ступень"] and (g["h"] == o["h"] or o.get("T")) and not g.get("факт") and now - g["t"] < 86400 for g in G): return False
    b = base(now, px)
    if not b or o["монета"] not in b["px"]: return False
    G.append({"c": o["монета"], "t": b["t"], "T": o.get("T") or b["t"] + o["h"] * 3600, "h": o["h"], "s": o["s"], "ступень": o["ступень"], "мера": o.get("мера"), "p": o.get("вероятность"), "кто": who, "след": trace(o)}); L["log"] = G[-LOG_MAX:]; return True

def paid(now):
    """Фандинг созревших ответов — до замка: страница не должна ждать сеть. Не узнал — итога денег не будет, сторона сверится."""
    f = getattr(xs(), "fund_sum", None); o = {}
    for g in [g for g in L.get("log") or [] if g["s"] and not g.get("факт") and g["T"] <= now <= g["T"] + 7200]:
        try: o[g["c"], g["t"], g["T"]] = f(g["c"], g["t"], g["T"]) if f else None
        except Exception: pass
    return o

def settle(now, px, fu=None):
    """Сверка в срок. Опоздал больше чем на 2 часа — честно «не сверил». «Не знаю» тоже сверяется: записываю ход, но правым или неправым не считаю."""
    Q = [g for g in L.get("log") or [] if not g.get("факт") and now >= g["T"]]; B = {b["t"]: b["px"] for b in L.get("base") or []}
    for g in Q:
        b = B.get(g["t"]) or {}; v = [px[c] / p - 1 for c, p in b.items() if px.get(c, 0) > 0]
        if now - g["T"] > 7200 or len(v) < MINC or not px.get(g["c"]) or not b.get(g["c"]): g["факт"] = {"почему": "не сверил вовремя или нет цены"}; continue
        r, m = px[g["c"]] / b[g["c"]] - 1, statistics.median(v); g["факт"] = {"ход": round(r, 4), "рынок_ход": round(m, 4)}
        if g["s"]:
            g["факт"].update(рынок=int(g["s"] * (r - m) > 0), доллары=int(g["s"] * r > 0)); u = (fu or {}).get((g["c"], g["t"], g["T"]))
            if u is not None: a = sum(v) / len(v); g["факт"].update(фандинг=round(u, 5), итог=round(g["s"] * (r - u) - COST, 4), с_защитой=round(g["s"] * (r - u - a) - 2 * COST, 4))      # защита: столько же средней монеты в другую сторону
    live = {g["t"] for g in L.get("log") or [] if not g.get("факт")}; L["base"] = [b for b in L.get("base") or [] if b["t"] in live or now - b["t"] < FRESH]; return bool(Q)

def puzzles(n=20):
    """Промах больше двух обычных ходов против рынка — загадка со следом того, что было видно."""
    o = []
    for g in reversed(L.get("log") or []):
        q, z = g.get("факт") or {}, g.get("след") or {}
        if not g["s"] or q.get(g["мера"]) != 0 or abs(q["ход"] - q["рынок_ход"]) < 2 * (z.get("размах") or 9) * math.sqrt(g["h"] / 24): continue
        o.append({"вид": "промах страницы", "монета": g["c"], "причина": z.get("причина") or g["ступень"], "когда": lt(g["t"]), "ход_%": round(q["ход"] * 100, 1), "рынок_%": round(q["рынок_ход"] * 100, 1), "след": z,
                  "вопрос": "Ждали слабости, а монету вынесло. Кто пришёл покупать и было ли это видно в минуту записи?" if g["s"] < 0 else "Ждали спокойствия, а монета обвалилась. Кто вышел и почему раньше рынка?"})
        if len(o) >= n: break
    return o

def refresh(now=None):
    """Новый час у xstory → признаки всех монет. → изменилось ли."""
    M = xs()
    if not M or not M.L.get("now"): L["err"] = "жду журнал входов (xstory)"; return False
    h = M.L.get("h")
    if L.get("h") == h: return False
    C = M.candles(h); o = {}
    for c, f in list(M.L["now"].items()):
        try: z = feats(f, C[c], M.RAW.get(c) or {}, h) if c in C else None
        except Exception: z = None
        if z: o[c] = z
    if len(o) < MINC: L["err"] = f"признаки собраны у {len(o)} монет, нужно {MINC}"; return False
    with LOCK: L["now"], L["h"], L["t"] = o, h, int(now or time.time()); L.pop("err", None)
    return True

def one(c, now):
    """Монеты нет среди 160 самых торгуемых — собираю её отдельно."""
    M = xs(); h = L.get("h")
    if not M or not h or c in (L.get("now") or {}): return
    px = tickers().get(c)
    if not px: return
    r = S.get(f"{GATE}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "limit": 730}, timeout=20).json(); r = sorted((x for x in r if int(x["t"]) < h), key=lambda x: int(x["t"])) if isinstance(r, list) else []
    if len(r) < 721: return
    cd = {"t": [int(x["t"]) for x in r], "v": [float(x.get("sum") or 0) for x in r], **{k: [float(x[k]) for x in r] for k in "ohlc"}}; f = M.scene({c: cd}, {c: (px, 0.0)}, h, gap=0).get(c)
    z = feats(f, cd, M.RAW.get(c) or {}, h) if f else None
    if z:
        with LOCK: L["now"][c] = z

def step(now=None, px=None):
    now = now or time.time(); ch = refresh(now); G = [g for g in L.get("log") or [] if not g.get("факт") and now >= g["T"]]; d = int(now // 86400)
    if not L.get("now") or not (G or L.get("day") != d): return ch
    px = px or tickers(); fu = paid(now)
    with LOCK:
        settle(now, px, fu)
        if L.get("day") != d:
            for c in list(L["now"]):
                o = tell(c, now)
                if o["s"]: write(o, "круг", now, px)
            L["day"] = d
    return True

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'any_v1'", fetch=True); L.update(json.loads(r[0][0]) if r else {}); L.setdefault("log", []); L["loaded"] = 1

def save():
    if not L.get("loaded"): return
    with LOCK: js = json.dumps({k: L[k] for k in ("log", "base", "day") if k in L}, ensure_ascii=False)
    xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('any_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def loop():
    time.sleep(480)
    while not L.get("loaded"):
        try: load()
        except Exception as e: L["err"] = f"загрузка: {type(e).__name__}"; log.exception("xany load"); time.sleep(60)
    while True:
        try:
            if step(): save()
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xany step")
        time.sleep(240)

# ───────────── страницы ─────────────
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def esc(x): return html.escape(str(x), quote=True)

def score():
    o = []
    for k, v in TAB.items():
        kind = "доллары" if k[1] < 0 and min(v["доллары"].values()) >= PASS else "рынок"; p, good, n = trust(k, kind); g, _ = groups(k, kind)
        o.append({"ответ": ("вниз" if kind == "доллары" else "отстанет от рынка" if k[1] < 0 else "обгонит рынок") + " " + ON_[k[0]] + f", уверенность {k[2]}", "обещаю": round(p, 3), "сверено": n, "сбылось": round(sum(g) / len(g), 3) if g else None, "работает": good, "возраст": xage.state(min(v[kind].values()) / 100, dated(k, kind), time.time()), "доход_на_истории": f"от {xage.pct(LEFT[k][0] / 100)} до {xage.pct(LEFT[k][1] / 100)}", "доход_вживую": xage.income(left(k)[0], time.time())})
    X = sys.modules.get("xmind")
    for code, x in (getattr(X, "CAUSES", None) or {}).items():
        if x["st"] != "проверено": continue
        G = [(q["t"], q["факт"]["сбылось"]) for q in mlog() if q["code"] == code and not q.get("поздно") and (q.get("факт") or {}).get("сбылось") is not None]; V, Z = left(code=code)
        o.append({"ответ": x["имя"], "обещаю": round(X.prob(code), 3), "сверено": len(G), "сбылось": round(sum(v for _, v in G) / len(G), 3) if G else None, "работает": X.trust(code)[0], "возраст": xage.state(x["p"], G, time.time()), "доход_на_истории": x["осталось"], "доход_вживую": xage.income(V, time.time()), "с_защитой_вживую": xage.income(Z, time.time())})
    return o

def seen():
    """Монеты, у которых сторона видна сейчас: сначала «вниз», потом по вероятности."""
    o = [tell(c) for c in L.get("now") or {}]; return sorted((x for x in o if x["s"]), key=lambda x: (x["мера"] != "доллары", -x["вероятность"]))

def brief():
    if not ON: return "выключен (XANY_ON=0)"
    if not L.get("now"): return f"{VERSION}: расчёт ещё не готов, подождите около 10 минут после запуска" + (f" · {L['err']}" if L.get("err") else "")
    z = seen(); return f"🧭 ЛЮБАЯ МОНЕТА · {VERSION}. Расчёт {lt(L['t'])} Мск. Монет {len(L['now'])}, сторона видна у {len(z)}, про остальные честно «не знаю». Это знание, а не заработок.\n" + "\n".join(words(x) for x in z[:15])

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:720px;margin:0 auto;padding:16px}h1{font-size:24px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}form{display:flex;gap:8px;margin:14px 0}input{flex:1;min-width:0}input,button{font:inherit;padding:10px 12px;border-radius:8px;border:1px solid #8888}.c{border:1px solid #8886;border-radius:12px;padding:14px 16px;margin:12px 0}.w{font-size:30px;font-weight:700;line-height:1.15;margin:2px 0 8px}.m{opacity:.75;font-size:15px}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 8px 6px 0;border-bottom:1px solid #8884;font-size:15px;vertical-align:top}</style>"

def card(o):
    d = [f"<div class=m>{esc(o['монета'])}, расчёт {esc(o['когда'])} Мск</div><div class=w>{esc(o['куда'])}</div>"]
    if o["s"]:
        d.append(f"<p><b>На какой срок:</b> {esc(o['срок'])}, до {esc(o['до'])} Мск.<br><b>Насколько уверенно:</b> {o['вероятность'] * 100:.0f} из 100. Возраст закономерности: {esc(o['возраст'])}.<br><b>Остаётся ли доход:</b> {esc(o['доход'])}.</p><p>{esc(o['оговорка'])}.</p><p><b>Почему:</b> {esc('; '.join(o['почему']))}.<br><b>Что отменит:</b> {esc(o['отмена'])}.</p>")
        d.append("<p>" + ("<b>Как часто такие ответы сбывались:</b> " + ", ".join(f"{y} год — {v:.0f}%" for y, v in o["годы"].items()) + ". " if o.get("годы") else "") + f"Вживую сверено: {o['сверено']}.</p>")
    else: d.append(f"<p>{esc(o['почему'][0][0].upper() + o['почему'][0][1:])}.</p>")
    if o.get("слои"): d.append("<table>" + "".join(f"<tr><th>{esc(k)}<td>{esc(v)}</tr>" for k, v in o["слои"].items()) + "</table>")
    if o.get("сроки"): d.append("<p class=m>Что говорит один график: " + "; ".join(f"{esc(x['срок'])} — {'обгонит' if x['обгонит_рынок'] > .5 else 'отстанет'}, уверенность {esc(x['уверенность'])}" for x in o["сроки"]) + ".</p>")
    return "<div class=c>" + "".join(d) + "</div>"

def clean(c):
    c = "".join(x for x in (c or "").upper() if x.isalnum())[:24]; return c[:-4] if c.endswith("USDT") and len(c) > 4 else c

@mm.app.route("/any")
def any_page():
    if not ok(): return "forbidden", 403
    from urllib.parse import parse_qs
    tok = (parse_qs(request.environ.get("QUERY_STRING", "")).get("t") or [""])[0]; c = clean(request.args.get("c")); now = time.time(); wrote = False
    if c and L.get("now"):
        try:
            one(c, now); px = None if L.get("base") and now - L["base"][-1]["t"] <= FRESH else tickers()
            with LOCK: wrote = write(tell(c, now), "владелец", now, px)
            if wrote: save()
        except Exception: log.exception("xany ask")
    with LOCK:
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Куда пойдёт монета</title>" + CSS + "<h1>Куда пойдёт монета</h1><div class=m>Причина, сила, опасность, приток, минута и новости в одном ответе. Не знаю — так и пишу. Точность ещё не заработок, поэтому рядом всегда стоит, остаётся ли доход. Сделок страница не открывает.</div>"
        b += f"<form><input type=hidden name=t value='{esc(tok)}'><input name=c aria-label='Монета' placeholder='Монета, например BTC' value='{esc(c)}'><button>Спросить</button></form>"
        if not L.get("now"): b += "<p>Расчёт ещё не готов, подождите около 10 минут после запуска.</p>"
        elif c: b += card(tell(c, now)) + ("<p class=m>Ответ записан, в срок сверю его с рынком.</p>" if wrote else "")
        z = seen() if L.get("now") else []; b += "<h2>Где сторона видна сейчас</h2>" + ("<table><tr><th>Монета<th>Куда<th>Срок<th>Из 100</tr>" + "".join(f"<tr><td><b>{esc(x['монета'])}</b><td>{esc(x['куда'])}<td>{esc(x['срок'])}<td>{x['вероятность'] * 100:.0f}</tr>" for x in z[:30]) + "</table>" if z else "<p>Сейчас ни у одной монеты.</p>")
        G = [g for g in reversed(L.get("log") or []) if g["кто"] == "владелец"][:20]
        if G: b += "<h2>Ваши вопросы</h2><table><tr><th>Когда<th>Монета<th>Ответ<th>Что вышло</tr>" + "".join(f"<tr><td>{lt(g['t'])}<td>{esc(g['c'])}<td>{'не знаю' if not g['s'] else 'вниз' if g['мера'] == 'доллары' else 'отстанет' if g['s'] < 0 else 'обгонит'}<td>" + ((f"монета {pc(g['факт']['ход'], 1)}, рынок {pc(g['факт']['рынок_ход'], 1)}" + ("" if not g["s"] else ", верно" if g["факт"].get(g["мера"]) else ", ошибка") if "ход" in g["факт"] else "не сверил") if g.get("факт") else "жду " + lt(g["T"])) + "</tr>" for g in G) + "</table>"
        b += "<h2>Чему можно верить и остаётся ли доход</h2>" + "".join(f"<div class=c><b>{esc(x['ответ'])}</b>: обещаю {x['обещаю'] * 100:.0f} из 100, {esc(x['возраст'])}{'' if x['работает'] else ', выключена'}. Сверено {x['сверено']}" + (f", сбылось {x['сбылось'] * 100:.0f}%" if x["сбылось"] is not None else "") + f".<br><b>Доход.</b> На истории: {esc(x['доход_на_истории'])}; {esc(x['доход_вживую'])}." + (f" С защитой рынком: {esc(x['с_защитой_вживую'])}." if x.get("с_защитой_вживую") else "") + "</div>" for x in score())
        if L.get("err"): b += f"<p class=m>Ошибка: {esc(L['err'])}</p>"
    return b

@mm.app.route("/any/brief")
def any_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/any/log")
def any_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "ступени": score(), "загадки": puzzles(), "ошибка": L.get("err"), "прогнозы": (L.get("log") or [])[-400:]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xany").start()
