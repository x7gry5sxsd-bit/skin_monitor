# xminute.py — ⏱ МИНУТА ВЫПЛАТЫ ФАНДИНГА (30.12.2026). Третий ответ «мозга»: КОГДА.
#   Цена фьючерса падает на размер выплаты в первую секунду после неё — как акция после дивиденда: кто держал лонг ради выплаты, сразу продаёт. История 06–10.2026, 135 монет:
#   прогноз за 5 с до выплаты «через минуту после неё ниже» верен в 89% при ставке ≤ −1% (261 случай), 80% при −1…−0,5% (556), 72% при −0,5…−0,3% (655); в обычный час — 47–49%.
#   ВАЖНО ДЛЯ ДЕНЕГ: рынок за это знание уже взял плату. Шорт, открытый до выплаты, платит ровно столько, сколько потом падает цена (−0,00%). Вошедший через 5 с после — в минусе после издержек.
#   Единственный остаток — ставка ≤ −1% и вход в первые 1–5 секунд (+0,3…0,55%, t 1,5–2,4): гипотеза, пишется на бумаге. Сделок модуль не открывает, ключей не требует.
#   КРУГ: прогноз печатается и сохраняется ДО выплаты → через минуту сверка → доверие к ставке меняется (правила те же, что в xmind: неделя заменена на сутки).
#   Страницы: /minute, /minute/brief (входит в /all), /minute/log. Выключатель XMN_ON=0.
import html, json, logging, os, random, threading, time
from concurrent.futures import ThreadPoolExecutor
import requests
from flask import request, jsonify
import mm_scanner as mm
import xpaper

log = logging.getLogger("xminute")
VERSION = "xminute v1.0 · 30.12"
ON = os.environ.get("XMN_ON", "1") == "1"
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16))
L, LOCK = {}, threading.RLock()
COST, SHOW, MAXN, CTL, LOG_MAX = 0.001, 0.003, 16, 6, 4000                      # 0,05% × 2; от какой ставки говорю сторону; монет за раз; контрольных монет
OFFS = (-6, 1, 5, 60, 300)                                                       # секунды снимков вокруг выплаты
# ступень: (имя, от, до, сторона, доля верных на истории, случаев, суток, статус)
STEPS = [("≤ −1%", -9, -.01, -1, .89, 261, 90, "проверено"), ("−1…−0,5%", -.01, -.005, -1, .80, 556, 140, "проверено"), ("−0,5…−0,3%", -.005, -.003, -1, .72, 655, 145, "проверено"),
         ("−0,3…−0,2%", -.003, -.002, -1, .64, 737, 145, "гипотеза"), ("≥ +0,2%", .002, 9, 1, .64, 58, 35, "гипотеза")]

def step_of(r):
    for x in STEPS:
        if (x[1] < r <= x[2]) if x[3] < 0 else r >= x[1]: return x
    return None

def groups(nm):
    """Живые сверки по суткам: случаи одних суток зависимы, поэтому сутки — один голос. Последние 30 суток."""
    d = {}
    for f in L.get("log") or []:
        if f["ступень"] == nm and f.get("верно") is not None: d.setdefault(f["T"] // 86400, []).append(f["верно"])
    return [sum(v) / len(v) for _, v in sorted(d.items())][-30:], sum(len(v) for v in d.values())

def prob(nm):
    x = next(q for q in STEPS if q[0] == nm); g, _ = groups(nm); p0 = (x[6] * x[4] + 5) / (x[6] + 10); w = 20
    return (p0 * w + sum(g)) / (w + len(g))

def trust(nm):
    """→ (даю ли сторону, словами). Минимум 20 случаев и 8 суток; ниже 55% вживую — под сомнением; гипотеза получает голос при ≥ 65%."""
    x = next(q for q in STEPS if q[0] == nm); g, n = groups(nm); m = sum(g) / len(g) if g else None; enough = n >= 20 and len(g) >= 8
    tail = f", вживую верно {m:.0%} из {n}" if n else ", живых сверок ещё нет"
    if x[7] == "гипотеза": return (enough and m >= .65), ("гипотеза подтвердилась" if enough and m >= .65 else "гипотеза, пишется в тени") + tail
    return (False, "под сомнением" + tail) if enough and m < .55 else (True, "проверено на истории" + tail)

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3 * 3600))

def contracts():
    r = S.get(f"{GATE}/contracts", timeout=25); return r.json() if r.status_code == 200 else None

def book(c):
    try:
        d = S.get(f"{GATE}/order_book", params={"contract": c + "_USDT", "limit": 1}, timeout=4).json(); return float(d["bids"][0]["p"]), float(d["asks"][0]["p"])
    except Exception:
        return None

def pick(C, T):
    """Монеты, у которых выплата ровно в T: крупные ставки и контроль с почти нулевой."""
    q = [(x["name"][:-5], float(x.get("funding_rate_indicative") or x.get("funding_rate") or 0)) for x in C if x.get("name", "").endswith("_USDT") and not x.get("in_delisting") and abs(float(x.get("funding_next_apply") or 0) - T) < 5]
    big = sorted((x for x in q if step_of(x[1])), key=lambda x: -abs(x[1]))[:MAXN]; ctl = [x for x in q if abs(x[1]) <= .0003]; random.shuffle(ctl)
    return big, ctl[:CTL] if big else []

def upcoming(C, now):
    """{монета: {T, ставка}} — ближайшая выплата, если ставка заметная. Показывает карточка «мозга»."""
    o = {}
    for x in C or []:
        r, T = float(x.get("funding_rate_indicative") or x.get("funding_rate") or 0), int(float(x.get("funding_next_apply") or 0))
        if x.get("name", "").endswith("_USDT") and T > now and step_of(r): o[x["name"][:-5]] = {"T": T, "ставка": r}
    return o

def forecast(T, big, ctl, B):
    """Прогнозы ДО выплаты. B — снимок стакана за 6 с. Спред шире ставки — стакан мёртвый (первая живая ошибка, ACCELINK 30.12): пишу, но сторону не называю."""
    o = []
    for (c, r), k in [(x, 1) for x in big] + [(x, 0) for x in ctl]:
        if not B.get(c): continue
        x = step_of(r); o.append({"T": T, "c": c, "ставка": round(r, 6), "ступень": x[0] if k else "контроль", "куда": (x[3] if k else -1), "p": round(prob(x[0]), 3) if k else .5, "голос": bool(k and trust(x[0])[0] and B[c][1] / B[c][0] - 1 <= abs(r)), "px": sum(B[c]) / 2, "спред": round(B[c][1] / B[c][0] - 1, 6), "записан": int(time.time())})
    return o

def settle(F, snap):
    for f in F:
        b = {o: snap.get(o, {}).get(f["c"]) for o in OFFS}
        if not b[60]: f["верно"] = None; f["почему"] = "нет цены через минуту"; continue
        y = sum(b[60]) / 2 / f["px"] - 1; f["ход"] = round(y, 6); f["верно"] = int(y * f["куда"] > 0)
        for o in (1, 5):                                                          # бумага: вход рынком ПОСЛЕ выплаты, выход через 5 минут рынком
            if b[o] and b[300]: f[f"бумага_{o}с"] = round((b[o][0] / b[300][1] - 1 if f["куда"] < 0 else b[300][0] / b[o][1] - 1) - COST, 6)

def money():
    """Кандидат в деньги: только ставка ≤ −1%, вход через 5 с. Правила заданы заранее."""
    v = [(f["T"] // 86400, f["бумага_5с"]) for f in L.get("log") or [] if f["ступень"] == "≤ −1%" and f.get("бумага_5с") is not None]
    if not v: return "копим", {"случаев": 0, "нужно": "60 случаев за 20 суток"}
    d = {}
    for t, x in v: d.setdefault(t, []).append(x)
    g = [sum(q) / len(q) for q in d.values()]; m = sum(x for _, x in v) / len(v); k = len(g); mu = sum(g) / k; sd = (sum((x - mu) ** 2 for x in g) / (k - 1)) ** .5 if k > 1 else 0; t = mu / (sd / k ** .5) if sd > 0 else 0; h = len(v) // 2; w = [x for _, x in v]
    o = {"случаев": len(v), "суток": k, "средний_итог_%": round(m * 100, 3), "t": round(t, 2), "худший_%": round(min(w) * 100, 1), "нужно": "60 случаев за 20 суток"}
    if len(v) < 60 or k < 20: return "копим", o
    if m <= 0: return "закрыть", o
    return ("кандидат" if m > .002 and t >= 2 and sum(w[:h]) > 0 and sum(w[h:]) > 0 else "копим"), o

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'minute_v1'", fetch=True); L.update(json.loads(r[0][0]) if r else {}); L.setdefault("log", []); L["loaded"] = 1

def save():
    if not L.get("loaded"): return
    with LOCK: js = json.dumps({"log": L["log"]}, ensure_ascii=False)
    xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('minute_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def hour(T, ex, sleep=time.sleep, clock=time.time):
    sleep(max(0, T - 45 - clock())); C = contracts()
    if not C: L["err"] = "нет списка фьючерсов"; return
    big, ctl = pick(C, T); L["next"] = upcoming(C, T - 60)
    if not big: L["last"] = {"T": T, "крупных": 0}; L.pop("err", None); return
    cs = [c for c, _ in big + ctl]; snap, F = {}, []
    for o in OFFS:
        sleep(max(0, T + o - clock())); snap[o] = dict(zip(cs, ex.map(book, cs)))
        if o == -6:
            F = forecast(T, big, ctl, snap[o])
            with LOCK: L["log"] = (L["log"] + F)[-LOG_MAX:]
            save()                                                                # запись в базу — до выплаты
    with LOCK: settle(F, snap); L["last"] = {"T": T, "крупных": len(big)}; L.pop("err", None)
    save(); C = contracts()
    if C: L["next"] = upcoming(C, clock())

def loop():
    time.sleep(150)
    while not L.get("loaded"):
        try: load()
        except Exception as e: L["err"] = f"загрузка: {type(e).__name__}"; log.exception("xminute load"); time.sleep(60)
    try: L["next"] = upcoming(contracts(), time.time())
    except Exception: pass
    with ThreadPoolExecutor(12) as ex:
        while True:
            T = (int(time.time()) // 3600 + 1) * 3600; T += 3600 if T - time.time() < 60 else 0
            try: hour(T, ex)
            except Exception as e: L["err"] = f"час: {type(e).__name__}"; log.exception("xminute hour"); time.sleep(60)

def for_coin(c):
    """Строка для карточки «мозга» или None."""
    n = (L.get("next") or {}).get(c)
    if not n or n["T"] < time.time(): return None
    x = step_of(n["ставка"])
    if not trust(x[0])[0]: return None
    return {"T": n["T"], "словами": f"{lt(n['T'], '%H:%M')} Мск — выплата фандинга, ставка {n['ставка'] * 100:+.2f}%: через минуту после неё цена {'ниже' if x[3] < 0 else 'выше'} с вероятностью {prob(x[0]):.0%}. "
            + ("Шорт, открытый до выплаты, заплатит примерно столько же, сколько упадёт цена, — заработка в этом нет." if x[3] < 0 else "")}

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def rows():
    o = []
    for x in STEPS:
        g, n = groups(x[0]); o.append({"ставка": x[0], "куда": "ниже" if x[3] < 0 else "выше", "вероятность": f"{prob(x[0]):.0%}", "история": f"{x[4]:.0%} из {x[5]}", "состояние": trust(x[0])[1]})
    return o

def brief():
    if not ON: return "выключен (XMN_ON=0)"
    G = L.get("log") or []; q = [f for f in G if f.get("верно") is not None]; c = [f for f in q if f["ступень"] == "контроль"]; v = [f for f in q if f.get("голос")]
    t = f"⏱ МИНУТА ВЫПЛАТЫ · {VERSION}. Записано до выплаты {len(G)}, сверено {len(q)}. С голосом: {len(v)}" + (f", верно {sum(f['верно'] for f in v) / len(v):.0%}" if v else "") + (f"; контроль {sum(f['верно'] for f in c) / len(c):.0%} из {len(c)}" if c else "") + ".\n"
    t += "\n".join(f"  ставка {r['ставка']}: цена {r['куда']}, {r['вероятность']} ({r['состояние']})" for r in rows()); m, o = money(); t += f"\n  деньги (вход через 5 с после выплаты, ставка ≤ −1%): {m} {o}"
    n = sorted((L.get("next") or {}).items(), key=lambda x: (x[1]["T"], -abs(x[1]["ставка"])))[:10]; t += "\n  впереди: " + ("; ".join(f"{c} {lt(x['T'], '%H:%M')} {x['ставка'] * 100:+.2f}%" for c, x in n) or "крупных выплат нет")
    return t + (f"\nОшибка: {L['err']}" if L.get("err") else "")

@mm.app.route("/minute")
def minute_page():
    if not ok(): return "forbidden", 403
    e = lambda x: html.escape(str(x), quote=True)
    with LOCK:
        G = [f for f in L.get("log") or [] if f.get("верно") is not None and f["ступень"] != "контроль"][-30:][::-1]
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Минута</title><style>:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}table{border-collapse:collapse;width:100%}td,th{padding:6px 8px;border-bottom:1px solid #8883;text-align:left}</style><h1>Минута выплаты фандинга</h1><p>Сразу после выплаты цена падает на её размер. Это верный прогноз, но не заработок: шорт, открытый до выплаты, платит столько же.</p><table><tr><th>Ставка<th>Куда<th>Вероятность<th>На истории<th>Состояние</tr>"
        b += "".join(f"<tr><td>{e(r['ставка'])}<td>{r['куда']}<td>{r['вероятность']}<td>{e(r['история'])}<td>{e(r['состояние'])}</tr>" for r in rows()) + "</table><h2>Последние сверки</h2><table><tr><th>Когда (Мск)<th>Монета<th>Ставка<th>Прогноз<th>Ход за минуту<th>Итог</tr>"
        b += "".join(f"<tr><td>{lt(f['T'])}<td>{e(f['c'])}<td>{f['ставка'] * 100:+.2f}%<td>{'ниже' if f['куда'] < 0 else 'выше'}, {f['p']:.0%}<td>{f['ход'] * 100:+.2f}%<td>{'верно' if f['верно'] else 'ошибка'}</tr>" for f in G) + "</table>"
    return b

@mm.app.route("/minute/brief")
def minute_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/minute/log")
def minute_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "ступени": rows(), "деньги": money(), "прогнозы": (L.get("log") or [])[-400:]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xminute").start()
