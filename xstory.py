# xstory.py — 📖 ИСТОРИЯ МОНЕТЫ (30.12.2026): кто главный участник, что он чувствует, что будет вынужден сделать, когда и куда это толкнёт. НИЧЕГО НЕ ТОРГУЕТ.
#   ЖУРНАЛ ВХОДОВ. Каждый час по открытому интересу, обороту и рыночным сделкам Gate восстанавливаю, по каким ценам сидят люди. Открытый интерес вырос — вошли новые;
#   упал — вышли; 10% оборота меняет владельца по текущей цене. Отсюда: кто в убытке, кто заперт за неделю, какая доля вошла за последние сутки.
#   ГЛАВНЫЙ УЧАСТНИК (правила записаны до проверки: step2/PREREG_STORY.md, И16; подбор 2025, проверка 2026, 676 фьючерсов Binance вместе со снятыми):
#     новички  — много вошло за сутки в прыгучую монету (верхние 10% рынка). Через сутки хуже рынка в 57,0% (t 9,6), через трое — в 58,6%. На самой Gate 58,5% (t 6,0).
#     старожилы — почти никто новый не входил, монета тихая (нижние 10%). Лучше рынка в 56,7% (t 7,8). Первая сторона ВВЕРХ, но только против рынка: рынок падает — упадёт и она, слабее.
#     платящие шорты — самая низкая премия (фандинг) за сутки, нижние 5%: хуже рынка в 55,6% (t 5,6).
#   ПРОСТОЕ ПРАВИЛО ХУЖЕ: внутри одинакового размаха монеты с новичками отстают на 4,5 п.п. чаще (t 7,3). История добавляет к размаху.
#   ЭТО НЕ ДЕНЬГИ: средний шорт «новичков» после фандинга и издержек −0,5% в сутки. Обычная монета падает, а 6 из 100 взлетают на 25% и больше и забирают всё. Лотерея.
#   ЧТО НЕ ПРОШЛО и потому рассказывается БЕЗ стороны: запертые лонги (50,7%), запертые шорты (53,8%), усталые держатели (48,3%).
#   СИЛЬНЕЕ ИСТОРИИ — причина из xmind (Корея, снятие): если она есть, главный участник берётся из неё.
#   КРУГ: раз в сутки (первый расчёт после 03:00 Мск) прогнозы записываются до исхода → через 24 ч сверка с медианой рынка → доверие по суткам → крупный промах уходит загадкой команде.
#   ВСПЫШКА (v1.1, docs/SIX.md). У «новичков» видно, НАСКОЛЬКО опасна монета: взлёт за сутки 3 из 100 на обычной ступени и 12 из 100 на высокой (AUC 0,657 против 0,594 у размаха, t 5,2; на 2023–2024 +0,051, t 2,5).
#     Но обвалов на высокой ступени ещё больше (17 из 100), а средний доход держателя везде около нуля: рынок ставит билету честную цену. Поэтому опасность — про размер риска, а не про сторону.
#     Фазы каждый час: разгорается, горит, угасает. История сменилась — записываю, когда и почему; через сутки проверяю, был ли поворот прав.
#   Нет истории — так и пишу. Страницы: /story, /story/brief, /story/coin?c=BTC, /story/log. Выключатель XST_ON=0.
import html, json, logging, math, os, statistics, sys, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm
import xpaper

log = logging.getLogger("xstory")
VERSION = "xstory v1.1 · 31.12"
ON = os.environ.get("XST_ON", "1") == "1"
TOP = int(os.environ.get("XST_TOP", "160"))                                     # монет с наибольшим оборотом
GAP = 0.35                                                                       # пауза между запросами, с
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
K, WARM, MINC, LIQ, LOG_MAX = 720, 168, 60, 1e6, 6000                            # часов в журнале; прогрев; монет для рангов; оборот в сутки; прогнозов в памяти
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
L, RAW, LOCK = {}, {}, threading.RLock()

# тип: имя, сторона против рынка, доля сбывшихся за 24 ч и за 72 ч, суток в проверке, t, чувство, вынужденность, когда, что отменит
WHO = {
    "новички": dict(куда=-1, p=.570, p72=.586, t=9.6, кто="Новички: вошли за последние сутки, в монету, которая уже прыгает", чувство="азарт и страх упустить",
                    вынужден="Каждому из них нужен следующий покупатель. Когда новые кончаются, первые начинают выходить, и цена отстаёт от рынка", когда="в ближайшие сутки, сильнее за трое",
                    риск="6 таких монет из 100 за сутки взлетают на 25% и больше. Поэтому шорт в среднем не зарабатывал: −0,5% в сутки после издержек", отмена="новые покупатели продолжают приходить: цена растёт вместе с открытым интересом"),
    "старожилы": dict(куда=1, p=.567, p72=.577, t=7.8, кто="Старожилы: давно сидят, новых почти нет, монета тихая", чувство="спокойствие и скука",
                      вынужден="Их никто не торопит. Продавать некому, поэтому монета держится лучше остальных", когда="в ближайшие сутки, сильнее за трое",
                      риск="Лучше рынка — не значит вверх: если рынок падает, упадёт и она, только слабее. После издержек денег не дало", отмена="оборот и открытый интерес резко выросли: пришли новые люди"),
    "платящие шорты": dict(куда=-1, p=.556, p72=.549, t=5.6, кто="Шорты, которые платят за своё место", чувство="уверенность в падении, за которую приходится платить каждые несколько часов",
                           вынужден="Платить, пока не выйдут. Цена чаще отстаёт от рынка, но фандинг забирает выигрыш", когда="в ближайшие сутки",
                           риск="Шорт платит за эту правоту: в среднем −0,7% в сутки после фандинга и издержек", отмена="фандинг вернулся к нулю"),
    "запертые лонги": dict(куда=0, p=None, кто="Запертые лонги: купили на этой неделе и сидят в убытке", чувство="надежда на возврат к своей цене", вынужден="Выйти, если убыток станет невыносимым",
                           когда="срока нет: никто не обязывает решать сегодня", риск="На 17 тысячах случаев сторона не видна: хуже рынка в 50,7%", отмена=""),
    "запертые шорты": dict(куда=0, p=None, кто="Запертые шорты: продали на этой неделе, а цена ушла вверх", чувство="упрямство и страх ликвидации", вынужден="Выкупить, если цена пойдёт дальше вверх",
                           когда="срока нет", риск="Выноса вверх история не показала: хуже рынка в 53,8%, до условия 54% не дотянуло", отмена=""),
    "усталые держатели": dict(куда=0, p=None, кто="Усталые держатели: почти все в убытке, новых покупателей нет", чувство="усталость, ждут своей цены", вынужден="Их никто не торопит: терпеть можно бесконечно",
                              когда="срока нет", риск="Сторона не видна: 48,3%", отмена=""),
}
# Мерка опасности (step2/PREREG_SIX.md, Ш9): линейная, обучена на 2025, проверена на 2026 и на 2023–2024. Порядок признаков: приток ускоряется, возраст вспышки, лонги в убытке, счета лонг/шорт,
# премия (бот её не видит — ставлю обычную), шорты в убытке, ход суток, ход недели, рыночные покупки, рост ОИ, размах, вошли за сутки.
GAUGE = {"lo": [-1.9832, 0.0, 0.0, -0.9197, -173.2648, 0.0, -0.3557, -0.6547, -0.045, -0.4045, -2.7462, 0.298],
         "hi": [2.1626, 4.8828, 0.8895, 1.2084, 19.8912, 0.8684, 0.7144, 2.1753, 0.0201, 1.0684, -0.8513, 0.9992],
         "md": [-0.5094, 0.0, 0.2461, 0.3214, -3.1821, 0.0903, 0.0065, 0.0984, -0.0078, 0.0048, -2.1461, 0.6289],
         "mu": [-0.4448, 1.3061, 0.2958, 0.2805, -9.1587, 0.1914, 0.0285, 0.1655, -0.0087, 0.0463, -2.0938, 0.6501],
         "sd": [0.7411, 1.6956, 0.267, 0.4393, 26.4866, 0.2307, 0.1632, 0.4565, 0.0129, 0.2287, 0.3918, 0.1925],
         "w": [-3.0436, 0.1629, 0.0271, 0.2277, -0.1343, -0.0299, 0.2996, -0.0019, 0.1276, -0.012, 0.1702, 0.538, 0.2839], "q": [0.0407, 0.1327]}
# ступень: взлётов ≥ 25% и обвалов ≤ −20% за сутки на проверке 2026 (7517 случаев), средний доход держателя
TIER = {"обычная": dict(взлёт=.030, обвал=.013), "заметная": dict(взлёт=.054, обвал=.055), "высокая": dict(взлёт=.118, обвал=.169)}
CAUSE_WHO = {"листинг": ("Корейские покупатели первых часов", "азарт первого дня"), "делистинг": ("Держатели, которым скоро закроют дверь", "отрицание, потом спешка"), "тег": ("Держатели предупреждённой монеты", "тревога"),
             "переплата": ("Корейская розница, которая платит дороже мира", "жадность"), "памп": ("Корейская толпа, пришедшая за час", "азарт")}

def mL(n): return getattr(sys.modules.get(n), "L", None) or {}

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))

# ───────────── журнал входов ─────────────
def ledger(rows, keep=K):
    """rows — [(цена часа, закрытие, оборот $, доля рыночных покупок, открытый интерес $)] подряд по часам. → состояние или None.
    Те же правила, что в проверке (step2/slib.py): доли поровну из всех цен, 10% оборота меняет владельца, но не больше половины позиций за час."""
    E, A, B, R = [], [], [], []; ga = gb = 1.0; last = None; n = 0                      # цена входа, лонги, шорты; общие множители вместо пересчёта каждой строки
    for p, c, q, x, oi in rows:
        if not (p and c and oi and p > 0 and c > 0 and oi > 0): E.append(0.0); A.append(0.0); B.append(0.0); R.append(0.0); continue
        o = oi / c; x = min(max(x if x is not None else .5, 0.0), 1.0); i = len(E) - keep
        if i >= 0: A[i] = B[i] = 0.0                                             # старше 30 дней — вне журнала
        ta, tb = sum(A[-keep:]) * ga, sum(B[-keep:]) * gb; E.append(p)
        if last is None or ta + tb <= 0: ga = gb = 1.0; A = [0.0] * len(A) + [o * x]; B = [0.0] * len(B) + [o * (1 - x)]; last = o; n = 0; R.append(0.0); continue
        f = min(.5, .1 * (q or 0) / p / o); T = ta + tb; ga *= 1 - f; gb *= 1 - f; ta *= 1 - f; tb *= 1 - f; na, nb = f * T * x, f * T * (1 - x); d = o - (ta + tb + na + nb); R.append((f * T + max(d, 0.0)) / o)
        if d >= 0: na += d * x; nb += d * (1 - x)
        else:
            sa, sb = ta + na, tb + nb; a, b = -d * (1 - x), -d * x
            if a > .95 * sa: b += a - .95 * sa; a = .95 * sa
            b = min(b, .95 * sb); ka, kb = 1 - a / sa if sa > 0 else 1.0, 1 - b / sb if sb > 0 else 1.0; ga *= ka; gb *= kb; na *= ka; nb *= kb
        if ga < 1e-9: A = [v * ga for v in A]; ga = 1.0
        if gb < 1e-9: B = [v * gb for v in B]; gb = 1.0
        A.append(na / ga); B.append(nb / gb); last = o; n += 1
    if n < WARM or not rows or not rows[-1][1]: return None
    c = rows[-1][1]; m = len(E); z = [(m - 1 - i, E[i], A[i] * ga, B[i] * gb) for i in range(max(0, m - keep), m) if A[i] + B[i] > 0]; ta, tb = sum(v[2] for v in z), sum(v[3] for v in z); T = ta + tb
    if ta <= 0 or tb <= 0: return None
    return {"боль_лонгов": sum(v[2] for v in z if v[1] * .95 > c) / ta, "боль_шортов": sum(v[3] for v in z if v[1] * 1.05 < c) / tb,
            "заперты_лонги": sum(v[2] for v in z if v[1] * .95 > c and v[0] <= 168) / T, "заперты_шорты": sum(v[3] for v in z if v[1] * 1.05 < c and v[0] <= 168) / T,
            "вход_лонгов": sum(v[1] * v[2] for v in z) / ta / c - 1, "вход_шортов": sum(v[1] * v[3] for v in z) / tb / c - 1, "новых_за_сутки": sum(v[2] + v[3] for v in z if v[0] < 24) / T, "приток": R}

def flare(R):
    """Приток по часам → (ускорение, возраст вспышки в часах, фаза). Вспышка: за сутки входит вдвое больше обычного (среднее за 30 дней, кончая тремя сутками назад)."""
    n = len(R); C = [0.0]
    for v in R: C.append(C[-1] + v)
    m = lambda a, b: (C[b] - C[a]) / max(b - a, 1); acc = math.log((m(n - 6, n) + 1e-5) / (m(n - 24, n - 6) + 1e-5)); age = 0
    for i in range(n, max(n - 240, 96), -1):
        a = max(0, i - 72 - 720)
        if i - 72 - a < 96 or m(i - 24, i) <= 2 * m(a, i - 72): break
        age += 1
    six = m(n - 6, n); peak = max(m(i - 6, i) for i in range(max(6, n - 48), n + 1)); return acc, age, None if not age else "угасает" if six < .5 * peak else "разгорается" if acc > 0 else "горит"

def danger(f):
    """→ (вероятность сильного хода, ступень). Только для «новичков»: на других монетах мерка не проверялась."""
    v = [f.get("ускорение"), math.log1p(f.get("возраст_вспышки") or 0), f.get("боль_лонгов"), math.log(f["толпа"]) if f.get("толпа") else None, None, f.get("боль_шортов"), f.get("ход24"), f.get("ход7д"), f.get("покупки"), f.get("рост_ОИ"), math.log(f["размах"]) if f.get("размах") else None, f.get("новых_за_сутки")]
    g = GAUGE; x = g["w"][0] + sum(w * (min(max(a if a is not None and a == a else md, lo), hi) - mu) / sd for w, a, md, lo, hi, mu, sd in zip(g["w"][1:], v, g["md"], g["lo"], g["hi"], g["mu"], g["sd"]))
    p = 1 / (1 + math.exp(-x)); return p, "обычная" if p < g["q"][0] else "заметная" if p < g["q"][1] else "высокая"

def ranks(v):
    """Ранг 0…1, одинаковым — средний."""
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]: j += 1
        for k in range(i, j + 1): r[s[k]] = ((i + j) / 2 + 1) / len(v)
        i = j + 1
    return r

def cast(F):
    """F: {монета: признаки} → {монета: главный участник или None}. Границы — ранг среди монет этого часа. Меньше 60 монет — не сужу никого."""
    cs = [c for c in F if F[c].get("новых_за_сутки") is not None and F[c].get("размах")]
    if len(cs) < MINC: return {}
    rk = lambda k: dict(zip(cs, ranks([F[c].get(k) if F[c].get(k) is not None else 0.0 for c in cs]))); nw, sg = rk("новых_за_сутки"), rk("размах"); sc = dict(zip(cs, ranks([nw[c] + sg[c] for c in cs])))
    tl, ts_, pr = rk("заперты_лонги"), rk("заперты_шорты"), rk("фандинг_сутки"); o = {}
    for c in cs:
        f = F[c]; f["счёт"] = round(sc[c], 3)
        o[c] = ("новички" if sc[c] > .9 else "платящие шорты" if f.get("фандинг_сутки") is not None and f["фандинг_сутки"] < 0 and pr[c] <= .05 else "старожилы" if sc[c] <= .1
                else "запертые лонги" if tl[c] > .9 and f["заперты_лонги"] >= .1 else "запертые шорты" if ts_[c] > .9 and f["заперты_шорты"] >= .1 else "усталые держатели" if f["боль_лонгов"] >= .7 and nw[c] < 1 / 3 else None)
    return o

# ───────────── доверие ─────────────
def groups(w):
    d = {}
    for f in L.get("log") or []:
        if f["кто"] == w and (f.get("факт") or {}).get("сбылось") is not None: d.setdefault(f["t"] // 86400, []).append(f["факт"]["сбылось"])
    return [sum(v) / len(v) for _, v in sorted(d.items())][-60:], sum(len(v) for v in d.values())

def prob(w):
    """История проверена на сотнях суток, но живое важнее: 30 суток истории против каждых живых суток."""
    if WHO[w]["p"] is None: return None
    g, _ = groups(w); return (WHO[w]["p"] * 30 + sum(g)) / (30 + len(g))

def trust(w):
    """→ (даю ли сторону, словами). Гаснет само после 20 живых суток, если сбывается не чаще монетки."""
    if not WHO[w]["куда"]: return False, "проверено: стороны не даёт"
    g, n = groups(w); m = sum(g) / len(g) if g else None; tail = f", вживую {m:.0%} из {n}" if n else ", живых сверок ещё нет"
    return (False, "под сомнением" + tail) if len(g) >= 20 and m <= .5 else (True, "проверено на истории" + tail)

# ───────────── история словами ─────────────
def heard(c, now):
    """Что ещё слышно вокруг монеты из других модулей. Это фон: ни одна из этих строк стороны не доказала."""
    o = []; N = [x for x in mL("xnews").get("news") or [] if c in (x.get("coins") or []) and now - (x.get("seen") or 0) < 86400]
    if N: o.append(f"новостей о монете за сутки: {len(N)}, последняя: «{str(N[-1].get('title') or N[-1].get('text') or '')[:90]}»")
    P = [e for e in mL("xupbit").get("prem") or [] if e.get("coin") == c and now - (e.get("t") or 0) < 86400 and e.get("ex") is not None]
    if P: o.append(f"Корея переплачивает {P[-1]['ex']:+.1f}%")
    f = ((L.get("now") or {}).get(c) or {}).get("фандинг_сутки")
    if f: o.append(f"шорты заплатили за сутки {-f * 100:.2f}%")
    w = mL("xpsy").get("world") or [{}]; w = (w[-1] if isinstance(w, list) else w) or {}
    if w.get("эмоция_рынка") is not None: o.append(f"настроение рынка {w['эмоция_рынка']}")
    try:
        q = sys.modules["xminute"].for_coin(c) if "xminute" in sys.modules else None
        if q: o.append(q["словами"][:220])
    except Exception:
        pass
    return o

def cause_of(c, now):
    """Проверенная причина из xmind сильнее типа участника."""
    m = sys.modules.get("xmind")
    try: v = m.active(now).get(c) if m else None
    except Exception: return None
    return (v[0], m.CAUSES[v[0]["code"]]) if v else None

def tell(c, now=None):
    """История монеты здесь и сейчас. Нет главного участника — честно молчу."""
    now = now or time.time(); f = (L.get("now") or {}).get(c)
    if not f: return {"монета": c, "история": None, "почему": "нет данных: мало оборота, меньше 30 дней истории или журнал ещё собирается"}
    r = (mL("xmind").get("size") or {}).get(c); z = f["размах"]; o = {"монета": c, "когда_рассказано": lt(L.get("t") or now), "версия": VERSION}; q = cause_of(c, now); w = f.get("кто"); pct = lambda v: f"{v * 100:.0f}%"
    o["журнал"] = (f"вошли за сутки {pct(f['новых_за_сутки'])} позиций; лонги сидят в среднем на {f['вход_лонгов'] * 100:+.0f}% от цены; в убытке больше 5%: лонгов {pct(f['боль_лонгов'])}, шортов {pct(f['боль_шортов'])}"
                   + (f"; лонгов на один шорт (по счетам) {f['толпа']:.1f}" if f.get("толпа") else ""))
    o["размах"] = f"обычный суточный ход {z * 100:.1f}%" + (f", в 8 случаях из 10 останется в ±{(math.exp(r['r'][24]) - 1) * 100:.0f}%" if r and (r.get("r") or {}).get(24) else ""); o["слышно"] = heard(c, now)
    if q:
        g, x = q; a = next((v for k, v in CAUSE_WHO.items() if g["code"].startswith(k)), ("Участник, у которого есть срок", "спешка"))
        o.update(история=True, кто=a[0], чувство=a[1], вынужден=x["почему"], когда=f"до {lt(g['T'])}", куда="вверх" if x["куда"] > 0 else "вниз", мера=x["мера"], вероятность=round(g["p"], 3), отмена=x["отмена"], риск=x["осталось"], источник="причина: " + x["имя"], состояние="проверено"); return o
    if not w: o.update(история=None, почему="ни один участник не выделяется: монета живёт вместе с рынком, стороны не вижу"); return o
    x = WHO[w]; go, st = trust(w); p = prob(w)
    o.update(история=True, тип=w, кто=x["кто"], чувство=x["чувство"], вынужден=x["вынужден"], когда=x["когда"], куда=("слабее рынка" if x["куда"] < 0 else "сильнее рынка") if go else "сторону не вижу", мера="против медианы рынка за 24 ч",
             вероятность=round(p, 3) if go else None, отмена=x["отмена"], риск=x["риск"], источник="журнал входов", состояние=st)
    if f.get("фаза"): o["вспышка"] = f"{f['фаза']}, началась {f['возраст_вспышки']} ч назад" + ("" if f["возраст_вспышки"] < 240 else " или раньше")
    if f.get("опасность"): k = TIER[f["опасность"]]; o["опасность"] = f"{f['опасность']}: на истории за сутки взлёт на 25% и больше у {k['взлёт'] * 100:.0f} из 100, обвал на 20% и больше у {k['обвал'] * 100:.0f} из 100. Сторону это не говорит"
    g = next((v for v in reversed(L.get("log") or []) if v["c"] == c and now < v["T"]), None)
    if g: o["записано"] = f"{lt(g['t'])}: «{g['кто']}», {'слабее' if g['куда'] < 0 else 'сильнее'} рынка до {lt(g['T'])}" + ("" if g["кто"] == w else ". С тех пор история сменилась, запись не меняю") + (f". Передумал {lt(g['поворот']['t'])}: {g['поворот']['почему']}" if g.get("поворот") else "")
    return o

def words(o):
    if not o.get("история"): return f"{o['монета']}: истории нет. {o['почему'][0].upper()}{o['почему'][1:]}."
    return (f"{o['монета']}. {o['кто']}. Чувство: {o['чувство']}. {o['вынужден']}. Когда: {o['когда']}. Куда: {o['куда']}" + (f", {o['вероятность']:.0%}" if o["вероятность"] else "") + f". {o['журнал'][0].upper()}{o['журнал'][1:]}."
            + (f" Вспышка: {o['вспышка']}." if o.get("вспышка") else "") + (f" Опасность {o['опасность']}." if o.get("опасность") else "") + (f" Отменит: {o['отмена']}." if o["отмена"] else ""))

# ───────────── данные и круг ─────────────
def stats(c, frm=None):
    r = S.get(f"{GATE}/contract_stats", params={"contract": f"{c}_USDT", "interval": "1h", "limit": 720, **({"from": int(frm)} if frm else {})}, timeout=25)
    return r.json() if r.status_code == 200 else []

def pull(c, h):
    """Строки Gate за 30 дней, дальше — только новые часы. Строка T описывает час [T, T+1 ч); текущий неполный час не беру."""
    d = RAW.setdefault(c, {}); frm = max(d) - 2 * 3600 if d and max(d) >= h - 48 * 3600 else h - K * 3600
    for x in stats(c, frm) or []:
        t = int(x["time"]); k = float(x.get("lsr_taker") or 0)
        if t <= h - 3600: d[t] = (float(x.get("open_interest_usd") or 0), k / (1 + k) if k > 0 else None, float(x.get("lsr_account") or 0))
    for t in [t for t in d if t < h - (K + 2) * 3600]: del d[t]
    return d

def rows_of(cd, d, h):
    """Свечи xfree и строки Gate → часы подряд для журнала."""
    t0 = h - K * 3600; o = []; j = {cd["t"][i]: i for i in range(max(0, len(cd["t"]) - K - 3), len(cd["t"]))}
    for t in range(t0, h, 3600):
        i, x = j.get(t), d.get(t)
        if i is None or not x: o.append((None, None, 0, None, None)); continue
        g = lambda k: cd[k][i] if k in cd else cd["c"][i]
        o.append(((g("o") + g("h") + g("l") + g("c")) / 4, cd["c"][i], cd["v"][i], x[1], x[0]))
    return o

def funds():
    """{монета: (цена, текущая ставка)}."""
    d = S.get(f"{GATE}/tickers", timeout=20).json(); return {x["contract"][:-5]: (float(x.get("last") or 0), float(x.get("funding_rate") or 0)) for x in d if x.get("contract", "").endswith("_USDT")}

def candles(h):
    m = sys.modules.get("xfree"); Z = getattr(m, "CACHE", None) or {}; o = {}
    for c in list(Z):
        try:
            d = Z[c]; n = min(len(d[k]) for k in "tcv")
            if n >= K and h - 7200 <= d["t"][n - 1]: o[c] = {k: list(d[k][n - K - 3 if n > K + 3 else 0:n]) for k in "tohlcv" if k in d}
        except Exception:
            continue
    return o

def day_range(cl):
    r = [math.log(b / a) for a, b in zip(cl[-169:-1], cl[-168:]) if a > 0 and b > 0]; return math.sqrt(sum(x * x for x in r) / len(r) * 24) if len(r) > 100 else None

def paid24(c, h):
    """Сумма выплат за сутки. Проверка шла по премии Binance; выплата — та же премия, усреднённая биржей. Спрашиваю только там, где ставка сейчас ниже нуля."""
    r = S.get(f"{GATE}/funding_rate", params={"contract": f"{c}_USDT", "limit": 30}, timeout=15); return sum(float(x["r"]) for x in r.json() if h - 86400 < int(x["t"]) <= h + 60) if r.status_code == 200 else None

def scene(C, TK, h, get=pull, gap=GAP, paid=paid24):
    """Все монеты часа h: журнал, размах, премия → признаки и главный участник."""
    vol = {c: sum(d["v"][-24:]) for c, d in C.items()}; F = {}
    for c in sorted((c for c in C if vol[c] >= LIQ and c in TK), key=lambda c: -vol[c])[:TOP]:
        try: d = get(c, h)
        except Exception: L["err_n"] = L.get("err_n", 0) + 1; continue
        if gap: time.sleep(gap)
        rw = rows_of(C[c], d, h); z = ledger(rw); s_ = day_range(C[c]["c"])
        if not z or not s_: continue
        acc, age, ph = flare(z.pop("приток")); a, b = rw[-1], rw[-25]; q = [(r[2] or 0, r[3]) for r in rw[-24:] if r[3] is not None]; sq = sum(u for u, _ in q)
        x = d.get(h - 3600) or d.get(h - 7200); cl = C[c]["c"]
        F[c] = dict({k: round(v, 4) for k, v in z.items()}, размах=round(s_, 4), фандинг_сутки=0.0, толпа=round(x[2], 2) if x and x[2] else None, ход24=round(cl[-1] / cl[-25] - 1, 4), px=TK[c][0],
                    ход7д=round(cl[-1] / cl[-169] - 1, 4) if len(cl) > 169 else None, ускорение=round(acc, 3), возраст_вспышки=age, фаза=ph, покупки=round(sum(u * v for u, v in q) / sq - .5, 4) if sq else None,
                    рост_ОИ=round(math.log(a[4] / a[1] / (b[4] / b[1])), 4) if a[1] and b[1] and a[4] and b[4] else None)
        if TK[c][1] < 0:
            try: v = paid(c, h); F[c]["фандинг_сутки"] = round(v, 5) if v is not None else 0.0
            except Exception: pass
            if gap: time.sleep(gap)
    W = cast(F)
    for c in F:
        F[c]["кто"] = W.get(c)
        if F[c]["кто"] == "новички": p, F[c]["опасность"] = danger(F[c]); F[c]["опасность_p"] = round(p, 3)
    return F

def bases():
    """Цены рынка в момент записи. Храню трое суток: в 1.0 новая запись стирала прежнюю базу до сверки, и прогнозы терялись."""
    b = L.get("base") or []; return [b] if isinstance(b, dict) else b

def market(TK, t):
    B = next((b for b in bases() if b["t"] == t), None); r = [TK[c][0] / p - 1 for c, p in B["px"].items() if c in TK and TK[c][0] > 0] if B else []
    return statistics.median(r) if len(r) >= MINC * .8 else None

def turns(F, TK, now):
    """История сменилась, пока прогноз жив. Прогноз не переписываю: отмечаю поворот с ценой и временем, правоту поворота покажет сверка. Два часа подряд — чтобы не дёргаться на границе ранга."""
    new = False
    for g in L.get("log") or []:
        if g.get("факт") or g.get("поворот") or now >= g["T"] - 4 * 3600: continue
        f = F.get(g["c"])
        if not f: continue
        why = f"теперь главный — {f['кто'] or 'никто'}" if f["кто"] != g["кто"] else None
        if not why: g.pop("сомнение", None); continue
        if not g.get("сомнение"): g["сомнение"] = int(now); new = True; continue
        if now - g["сомнение"] < 3600: continue
        mk, p = market(TK, g["t"]), TK.get(g["c"], (0,))[0]
        if mk is None or not p: continue
        g["поворот"] = {"t": int(now), "px": p, "рынок": round(mk, 4), "почему": why + f"; новых {f['новых_за_сутки'] * 100:.0f}% вместо {(g['след'].get('новых_за_сутки') or 0) * 100:.0f}%"}; new = True
    return new

def turned():
    """Сводка поворотов: прав, если после него монета перестала идти по прежнему прогнозу. Сутки — один голос."""
    d = {}
    for g in L.get("log") or []:
        q = (g.get("поворот") or {}).get("прав")
        if q is not None: d.setdefault(g["t"] // 86400, []).append(q)
    return {"поворотов": sum(len(v) for v in d.values()), "суток": len(d), "прав": f"{sum(sum(v) / len(v) for v in d.values()) / len(d):.0%}" if d else None}

def ladder():
    """Сбывается ли опасность: доля взлётов и обвалов по ступеням вживую против обещанной."""
    o = {}
    for k, x in TIER.items():
        v = [g["факт"]["ход"] for g in L.get("log") or [] if g.get("опасность") == k and (g.get("факт") or {}).get("ход") is not None]
        o[k] = {"обещаю_взлёт": f"{x['взлёт']:.0%}", "обещаю_обвал": f"{x['обвал']:.0%}", "сверено": len(v), "взлётов": sum(a >= .25 for a in v), "обвалов": sum(a <= -.2 for a in v)}
    return o

def record(F, now):
    """Раз в сутки — все стороны разом, до исхода. Одна монета — одна запись."""
    G = L.setdefault("log", []); d = int(now // 86400)
    if L.get("day") == d or len(F) < MINC: return False
    for c, f in F.items():
        w = f.get("кто")
        if not w or not trust(w)[0] and not WHO[w]["куда"]: continue
        G.append({"c": c, "кто": w, "куда": WHO[w]["куда"], "p": round(prob(w), 3), "t": int(now), "T": int(now) + 86400, "px": f["px"], "след": {k: f.get(k) for k in ("новых_за_сутки", "размах", "ход24", "толпа", "фандинг_сутки", "заперты_шорты", "ускорение", "возраст_вспышки", "фаза", "боль_лонгов", "боль_шортов", "покупки", "рост_ОИ", "ход7д")}, "опасность": f.get("опасность"), "v": 2})
    L["base"] = [b for b in bases() if b["t"] > now - 3 * 86400] + [{"t": int(now), "px": {c: f["px"] for c, f in F.items() if f["px"] > 0}}]; L["day"] = d; L["log"] = G[-LOG_MAX:]; return True

def fund_sum(c, a, b):
    try: r = S.get(f"{GATE}/funding_rate", params={"contract": f"{c}_USDT", "limit": 100, "from": int(a), "to": int(b)}, timeout=15); return sum(float(x["r"]) for x in r.json() if a < int(x["t"]) <= b) if r.status_code == 200 else None
    except Exception: return None

def settle(TK, now, fund=fund_sum):
    """Сверка: полный доход держателя (ход минус выплаты, как в проверке) против медианы монет, записанных в тот же час. Не раньше срока; опоздал больше чем на 2 часа — не сверяю."""
    Q = [f for f in L.get("log") or [] if not f.get("факт") and now >= f["T"]]
    if not Q: return False
    MK = {t: market(TK, t) for t in {f["t"] for f in Q}}
    for f in Q:
        p = (TK.get(f["c"]) or (0,))[0]; mk = MK[f["t"]]
        if now - f["T"] > 7200 or mk is None or not p: f["факт"] = {"t": int(now), "сбылось": None, "почему": "не сверил вовремя или нет цены"}; continue
        u = fund(f["c"], f["t"], f["T"])
        if u is None: f["факт"] = {"t": int(now), "сбылось": None, "почему": "не узнал фандинг"}; continue
        v = p / f["px"] - 1 - u; f["факт"] = {"t": int(now), "ход": round(v, 4), "фандинг": round(u, 5), "рынок": round(mk, 4), "сбылось": int(f["куда"] * (v - mk) > 0)}; g = f.get("поворот")
        if g: g["прав"] = int(f["куда"] * ((p / g["px"] - 1) - ((1 + mk) / (1 + g["рынок"]) - 1)) <= 0)
    return True

def puzzles(n=20):
    """Крупные промахи: монета ушла против истории больше чем на два своих обычных суточных хода."""
    o = []
    for f in reversed(L.get("log") or []):
        q = f.get("факт") or {}
        if q.get("сбылось") != 0 or abs(q["ход"] - q["рынок"]) < 2 * (f["след"].get("размах") or 9): continue
        o.append({"вид": "промах истории", "монета": f["c"], "причина": f["кто"], "когда": lt(f["t"]), "ход_%": round(q["ход"] * 100, 1), "рынок_%": round(q["рынок"] * 100, 1), "след": f["след"],
                  "вопрос": "Новички не разбежались, а позвали следующих. Что было видно до взлёта?" if f["кто"] == "новички" else "Тихую монету вынесло. Кто пришёл и что он знал?" if f["кто"] == "старожилы" else "Платящие шорты проиграли. Кто их вынес?"})
        if len(o) >= n: break
    return o

def step(now=None, C=None, TK=None, get=pull, gap=GAP, paid=paid24, fund=fund_sum):
    now = now or time.time(); h = int(now) // 3600 * 3600; TK = TK if TK is not None else funds()
    if not TK: return False
    new = settle(TK, now, fund)
    if L.get("h") == h and L.get("now"): return new
    C = candles(h) if C is None else C
    if len(C) < MINC: L["err"] = f"свечей мало: {len(C)} монет"; return new
    F = scene(C, TK, h, get, gap, paid)
    if len(F) < MINC: L["err"] = f"журнал собран у {len(F)} монет, нужно {MINC}"; return new
    with LOCK: L["now"], L["t"], L["h"] = F, int(now), h; L.pop("err", None); new = turns(F, TK, now) or new; new = record(F, now) or new
    return new

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'story_v1'", fetch=True); L.update(json.loads(r[0][0]) if r else {}); L.setdefault("log", []); L["loaded"] = 1

def save():
    if not L.get("loaded"): return
    with LOCK: js = json.dumps({k: L[k] for k in ("log", "base", "day") if k in L}, ensure_ascii=False)
    xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('story_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def loop():
    time.sleep(420)
    while not L.get("loaded"):
        try: load()
        except Exception as e: L["err"] = f"загрузка: {type(e).__name__}"; log.exception("xstory load"); time.sleep(60)
    while True:
        try:
            if step(): save()
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xstory step")
        time.sleep(300)

# ───────────── страницы ─────────────
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def esc(x): return html.escape(str(x), quote=True)

def summary():
    o = {}
    for w in WHO:
        if WHO[w]["куда"]: g, n = groups(w); o[w] = {"обещаю": f"{prob(w):.0%}", "сверено": n, "суток": len(g), "сбылось": f"{sum(g) / len(g):.0%}" if g else None, "состояние": trust(w)[1]}
    return o

def ordered():
    F = L.get("now") or {}; r = {"новички": 0, "платящие шорты": 1, "старожилы": 2}
    return sorted((c for c in F if F[c].get("кто")), key=lambda c: (r.get(F[c]["кто"], 3), -abs(F[c]["счёт"] - .5)))

def brief():
    if not ON: return "выключен (XST_ON=0)"
    if not L.get("t"): return f"{VERSION}: журнал входов собирается, первая история через ~10 минут после запуска" + (f" · {L['err']}" if L.get("err") else "")
    F = L["now"]; n = {}
    for f in F.values(): n[f.get("кто") or "истории нет"] = n.get(f.get("кто") or "истории нет", 0) + 1
    t = f"📖 ИСТОРИИ МОНЕТ · {VERSION}. Расчёт {lt(L['t'])} Мск, монет {len(F)}: " + ", ".join(f"{k} {v}" for k, v in sorted(n.items(), key=lambda q: -q[1])) + ".\nСторона — против рынка, не «вверх или вниз». Это знание, а не доход: в среднем издержки его съедают.\n"
    for w in ("новички", "платящие шорты", "старожилы"):
        v = [c for c in ordered() if F[c]["кто"] == w][:8]
        if v: t += f"\n{WHO[w]['кто']} → {'слабее' if WHO[w]['куда'] < 0 else 'сильнее'} рынка, {prob(w):.0%} ({trust(w)[1]}):\n  " + ", ".join(f"{c} (новых {F[c]['новых_за_сутки'] * 100:.0f}%, размах {F[c]['размах'] * 100:.0f}%" + (f", опасность {F[c]['опасность']}" if F[c].get("опасность") else "") + ")" for c in v)
    pz = puzzles(3)
    if pz: t += "\n\nЗагадки: " + "; ".join(f"{p['монета']} {p['ход_%']:+.0f}% — {p['вопрос']}" for p in pz)
    return t + (f"\nОшибка: {L['err']}" if L.get("err") else "")

CSS = "<style>:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:22px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 8px}.c{border:1px solid #8885;border-radius:10px;padding:12px 14px;margin:10px 0}.m{opacity:.75;font-size:14px}.p{float:right;font-size:20px;font-weight:700}input,button{font:inherit;padding:8px;border-radius:8px;border:1px solid #8887}</style>"

def card(o):
    if not o.get("история"): return f"<div class=c><b>{esc(o['монета'])}</b> — истории нет. {esc(o['почему'])}</div>"
    d = [f"<span class=p>{o['вероятность']:.0%}</span>" if o["вероятность"] else "", f"<b>{esc(o['монета'])}</b> — {esc(o['куда'])}<br>", f"<b>Кто:</b> {esc(o['кто'])}<br><b>Что чувствует:</b> {esc(o['чувство'])}<br><b>Что будет вынужден:</b> {esc(o['вынужден'])}<br><b>Когда:</b> {esc(o['когда'])}<br>",
         f"<b>Отменит:</b> {esc(o['отмена'])}<br>" if o["отмена"] else "", f"<b>Вспышка:</b> {esc(o['вспышка'])}<br>" if o.get("вспышка") else "", f"<b>Опасность:</b> {esc(o['опасность'])}<br>" if o.get("опасность") else "", f"<b>Риск:</b> {esc(o['риск'])}<br>", f"<span class=m>{esc(o['журнал'])}<br>{esc(o['размах'])}", "<br>Фон: " + esc("; ".join(o["слышно"])) if o["слышно"] else "", f"<br>{esc(o['источник'])}, {esc(o['состояние'])}", f"<br>Записано {esc(o['записано'])}" if o.get("записано") else "", "</span>"]
    return "<div class=c>" + "".join(d) + "</div>"

@mm.app.route("/story")
def story_page():
    if not ok(): return "forbidden", 403
    from urllib.parse import parse_qs
    tok = (parse_qs(request.environ.get("QUERY_STRING", "")).get("t") or [""])[0]; c = (request.args.get("c") or "").upper().replace("_USDT", "")[:20]
    with LOCK:
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Истории монет</title>" + CSS + "<h1>Истории монет</h1><div class=m>" + (f"Расчёт {lt(L['t'])} Мск. Сторона — против рынка. Это знание, а не доход." if L.get("t") else "Журнал входов собирается, подождите около 10 минут после запуска.") + "</div>"
        b += f"<form style='margin:14px 0'><input type=hidden name=t value='{esc(tok)}'><input name=c placeholder='Монета, BTC' value='{esc(c)}'> <button>Рассказать</button></form>"
        if c: b += card(tell(c))
        b += "<h2>Самые выраженные истории</h2>" + ("".join(card(tell(x)) for x in ordered()[:24]) or "<p>Пока нет.</p>")
        s_ = summary(); b += "<h2>Сбываются ли</h2>" + "".join(f"<p><b>{esc(k)}</b>: обещаю {v['обещаю']}, сверено {v['сверено']}" + (f", сбылось {v['сбылось']}" if v["сбылось"] else "") + f". {esc(v['состояние'])}</p>" for k, v in s_.items())
        q = turned(); b += "<h2>Опасность и повороты</h2>" + "".join(f"<p><b>{esc(k)}</b>: обещаю взлёт {v['обещаю_взлёт']}, обвал {v['обещаю_обвал']}; сверено {v['сверено']}, взлётов {v['взлётов']}, обвалов {v['обвалов']}</p>" for k, v in ladder().items()) + f"<p>Поворотов сверено {q['поворотов']}" + (f", прав в {q['прав']}" if q["прав"] else "") + "</p>"
        if L.get("err"): b += f"<p class=m>Ошибка: {esc(L['err'])}</p>"
    return b

@mm.app.route("/story/brief")
def story_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/story/coin")
def story_coin():
    if not ok(): return "forbidden", 403
    with LOCK: o = tell((request.args.get("c") or "BTC").upper().replace("_USDT", "")[:20]); return jsonify(dict(o, словами=words(o)))

@mm.app.route("/story/log")
def story_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "типы": WHO, "сбываются": summary(), "опасность": ladder(), "повороты": turned(), "загадки": puzzles(), "прогнозы": (L.get("log") or [])[-400:]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xstory").start()
