# xmind.py — 🧠 НОВЫЙ «МОЗГ» (30.12.2026, шаг 3). Отвечает на три РАЗНЫХ вопроса и не смешивает их:
#   1) НАСКОЛЬКО СИЛЬНО — ожидаемый размах монеты за 24/72/168 ч по её прошлой волатильности (граница «8 случаев из 10») и вероятность
#      коснуться ±10% за сутки из xfree. Размах НЕ говорит, куда: стрелка из него не строится никогда.
#   2) ПОЧЕМУ — причина, которая видна раньше движения и проверена на истории (таблица CAUSES). Нет причины — «сторона неизвестна».
#   3) КУДА — только если причина есть. Сила = обычный ход причины в долях размаха × размах этой монеты.
#   Плюс «уже оплачено?»: ожидаемый ход минус издержки и фандинг. Сторона может быть верной, а вход — уже оплаченным рынком.
# «Модель», «моментум», «компас», «режим», толпа и ПС-гипотезы сюда НЕ входят: на истории они угадывали сторону в 47–48% случаев (docs/STEP2_CAUSES.md).
# v1.1 (30.12, карта — docs/MAP.md): 1) переплата и памп в Корее — одна зависимость (общие монеты в 78–90% случаев), поэтому у монеты один корейский прогноз, а не два;
#   2) памп на растущем рынке преимущества не показал (t 0,7) — там он в тени; 3) в карточке — риск выноса и минута выплаты фандинга (xminute): причина, размах и «когда» вместе;
#   4) промахи не прячутся, а превращаются в загадки (/mind/puzzles): след того, что было видно в момент прогноза, и разрезы, где причина ошибается чаще.
# Старое ядро xcore работает как раньше, модуль его не меняет и не отключает. Ордеров нет, ключи не нужны.
# САМООБУЧЕНИЕ. Каждый прогноз записывается один раз, ДО исхода, и потом не переписывается; к нему только добавляется сверка с фактом.
#   Правила заданы 30.12.2026, до первого живого прогноза, и проверены прогоном по истории (test_xmind.py, docs/BRAIN.md):
#   • Сбылось = к сроку монета прошла хуже медианы рынка (для объявлений на 4 ч — просто вниз). Отменённый прогноз сверяется так же: отмена не прячет промах.
#   • Случаи одной недели (одного дня для объявлений) — один голос: они зависимы. Увиденное поздно в доверие не идёт.
#   • Доверие = история, прижатая к 50% (весит не больше 20 групп), плюс живые группы: каждая живая неделя сдвигает вероятность.
#   • Минимум для решения: 20 случаев и 8 групп (у редких объявлений 10 и 5). Живая доля ниже 50% → «под сомнением», сторону больше не даёт, но пишется в тени.
#     Возврат — когда доля снова ≥ 55%. Гипотеза пишется в тени и получает право на сторону при том же минимуме, доле ≥ 60% и t ≥ 3 (при t ≥ 2 монетка проходила в 11 прогонах из 100).
#   • Размах тоже учится: каждый день проверяется, сколько монет осталось внутри вчерашней границы; после 20 дней граница подтягивается к 80%.
#   • Пропущенные взрывы (ход вне границы без причины) собираются отдельно с тем, что было видно за час до них: отсюда берутся новые причины.
# Страницы: /mind (по-человечески), /mind/brief (текст, входит в /all), /mind/coin?c=BTC, /mind/life (листинги: жизнь против правила), /mind/log. Выключатель: XMD_ON=0.
import bisect, html, json, logging, math, os, statistics, sys, threading, time
import requests
from flask import request, jsonify
import mm_scanner as mm
import xage
import xpaper

log = logging.getLogger("xmind")
VERSION = "xmind v1.5 · 31.12"
ON = os.environ.get("XMD_ON", "1") == "1"
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
COST = 0.004                       # комиссия и проскальзывание туда-обратно, как во всех проверках проекта
EVERY = 300                        # причины живут от 4 ч — проверяю раз в 5 минут
PAID_FUND = -0.01                  # за прошлые сутки шорт заплатил больше 1% → на истории переплаты вход уже ничего не давал (🟡 t 1,8)
LOG_MAX = 3000
LIQ = 1e6
MIN = {False: (20, 8), True: (10, 5)}          # минимум (случаев, групп): обычная причина / редкие объявления
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
L = {}
LOCK = threading.RLock()

# ───────────── размах: подобран на первых 60% дней, проверен на последних 40% (step2/mind_cal.py, 30.12.2026) ─────────────
# log(σ за срок) = b0 + b1·log σ(24 ч) + b2·log σ(168 ч) + b3·log σ(720 ч); граница = K·σ
# На проверке внутри осталось 78,9 / 79,7 / 78,8% (12 003 монето-дня). За 7 дней у самых спокойных монет — только 72%: они взрываются чаще, чем помнит их прошлое.
RANGE = {24: ((-1.04979, 0.46649, 0.31257, 0.13763), 2.5977), 72: ((-0.55557, 0.37369, 0.34216, 0.17503), 2.5643), 168: ((-0.21897, 0.28795, 0.27505, 0.29225), 2.5559)}

# ───────────── причины ─────────────
# p — доля случаев, когда монета пошла хуже рынка; k — число РАЗНЫХ недель (объявлений): случаи одной недели зависимы;
# сила — медианный ход в долях размаха за срок (или ход, если истории размаха у монеты нет); стоп — ход против, при котором прогноз отменяется.
# куда: −1 вниз (слабее рынка), +1 вверх. Гипотезы (k = 0) идут в тени: записываются до исхода и сверяются, но стороны не дают, пока не докажут себя.
CAUSES = {}

def cause(code, имя, H, p, n, k, st, почему, отмена, сила=None, ход=None, стоп=None, корея=False, семья=None, мера="хуже рынка", редкая=False, вмес=None, куда=-1, осталось="неизвестно", сверх=None, заметка=""):
    CAUSES[code] = dict(code=code, имя=имя, H=H, p=p, n=n, k=k, st=st, почему=почему, отмена=отмена, сила=сила, ход=ход, стоп=стоп,
                        корея=корея, семья=семья or code, мера=мера, редкая=редкая, вмес=вмес, куда=куда, осталось=осталось, сверх=сверх, заметка=заметка)

_KR = "В Корее монету купить легче, чем привезти: местные переплачивают, а когда спрос кончается, цена отстаёт от рынка"
_KC = "цена вырастет ещё на 28% от записи"
cause("переплата_5", "Корея переплачивает 5% и больше", 72, .78, 289, 50, "проверено", _KR, _KC, сила=.53, стоп=.28, корея=True, семья="корея", вмес=24, осталось="+0,6…1,7% за 72 ч (t 0,3–0,7), если дождаться дешёвого фандинга — +3,0% (t 1,1); худший случай −45%. Не доказано", сверх=.57,
      заметка="сторона проверена, заработок — гипотеза: фандинг часто забирает почти весь ход")
cause("переплата_3", "Корея переплачивает 3–5%", 72, .78, 358, 49, "проверено", _KR, _KC, сила=.47, стоп=.28, корея=True, семья="корея", вмес=29, осталось="+2,3% за 72 ч (t 2,3) — гипотеза; вживую у всех переплат −1,7% на 13 сделках", сверх=.57, заметка="сторона проверена на 2026 годе. На закрытом времени 2023–2024 её не было: 935 событий, сырой шорт −2,1%, против рынка −0,2% (t −0,5). Причина молодая и может исчезнуть")
cause("переплата_2", "Корея переплачивает 2–3%", 72, .76, 513, 52, "проверено", _KR, _KC, сила=.44, стоп=.28, корея=True, семья="корея", вмес=42, осталось="−0,5% за 72 ч (t −0,1): фандинг забирает всё; вживую у всех переплат −1,7% на 13 сделках", сверх=.60, заметка="сторона проверена на 2026 годе. На закрытом времени 2023–2024 её не было: 935 событий, сырой шорт −2,1%, против рынка −0,2% (t −0,5). Причина молодая и может исчезнуть")
cause("памп_корея", "Памп в Корее", 72, .73, 395, 51, "проверено", "Корейская биржа за час выросла намного сильнее мировой цены: это местная толпа, а не новость для всех", "цена вырастет ещё на 20% от записи", сила=.45, стоп=.20, корея=True, семья="корея", вмес=32, осталось="от −1,5 до +1,2% за 72 ч (|t| ≤ 1), худший −37%; при строгих условиях живого модуля +5,1%, вживую +2,6% на 15 сделках. Не доказано", сверх=.56, заметка="сторона проверена, заработок — гипотеза")
cause("листинг_корея", "Листинг в Корее", 168, .78, 46, 21, "проверено", "На старте торгов корейская розница обязана купить сразу — потом покупателей не остаётся", "цена вырастет ещё на 28% от записи", ход=.143, стоп=.28, корея=True, вмес=9, осталось="+3,6% за 96 часов (346 листингов 2020–2026, t 3,4), за 168 часов +3,4% (t 2,8); с защитой рынком +3,0% (t 3,0). За последний год на Gate +10,8% (95 листингов, t 4,0), но часть этого дал падающий рынок; вживую около +7% на 17 сделках: почти все закрыты раньше срока; худший — стоп −28%",
      заметка="единственная причина Кореи, у которой доход монеты против среднего рынка одного знака во все годы с 2020-го: 2–5% за неделю. Рынок то отнимает его, то добавляет. Сутки 5–7 на семи годах ничего не добавили (−0,2%, t −0,3): хватает четырёх (docs/INCOME.md). Вероятность — по 46 случаям за июль–ноябрь 2026; размаха в долях нет, показан средний итог на истории. Сигнала «падение закончилось» на 95 листингах нет: выход по отскоку, по новой волне оборота в Корее и по дну старше 36 часов хуже, чем держать 7 дней (t −3,0…−4,5). Почти весь доход — первые четверо суток: к этому времени новичков остаётся столько же, сколько до листинга. На независимых листингах 2023–10.2025 (194, цены Binance) преимущество втрое меньше: +3,5% (t 2,0), в 2023–2024 около +0,5%")
cause("делистинг_24ч", "24 часа до снятия с Binance", 24, .78, 64, 30, "проверено", "Держатели обязаны выйти до известного часа, а покупателей почти нет", "Binance отменит снятие или цена вырастет на 25% от записи", ход=.10, стоп=.25, редкая=True, вмес=1.3, осталось="+11,3% (t 4,5); на полном официальном списке 2024–2026 +10,5% (65 монет, t 3,4), худший −31%; на бумаге +30,9% на 2 случаях",
      заметка="сила показана обычным ходом 10%: привязка к размаху монеты на второй половине истории не подтвердилась")
cause("делистинг_сразу", "Binance объявил снятие", 4, .76, 63, 30, "проверено", "Первые часы после объявления держатели спешат к выходу", "цена вырастет на 25% от записи", сила=1.02, стоп=.25, редкая=True, вмес=1.4, мера="вниз", осталось="+6,6% (t 4,9), худший −14%; вживую −6,0% на 3 случаях", заметка="решают минуты: позже часа после объявления ход уже меньше")
cause("тег_binance", "Тег мониторинга Binance", 4, .77, 150, 26, "проверено", "Тег предупреждает о возможном снятии, часть держателей выходит сразу", "цена вырастет на 25% от записи", ход=.0185, стоп=.25, редкая=True, вмес=4, мера="вниз", осталось="+1,9% (t 3,3), вживую +0,7% на 7 сделках", заметка="эффект слабеет: +4,6% до июля 2025, +1,9% после")
cause("раздача_binance", "Раздача токена на Binance", 336, .80, 64, 19, "проверено", "Получатели достали монеты бесплатно и продают их две недели", "Binance отменит раздачу", ход=.27, редкая=True, вмес=1.7, осталось="+27% (t 4,5), но худший случай −96%: стопа не было", заметка="с июля 2026 новых случаев не было; стопа на истории не было — встречный ход может быть большим")
# Та же корейская причина у СПОКОЙНОЙ монеты (размах прошлой недели ниже медианы рынка) стороны не даёт: переплата 2–3% сбывалась в 50% случаев, остальные за последние
# полгода — в 27–40% (против 73–78% у тряских монет). Поэтому она идёт отдельной гипотезой в тени и может заслужить голос сама. Это и есть «причина и большой размах вместе».
QUIET = "_спокойная"
for _c in ("переплата_5", "переплата_3", "переплата_2", "памп_корея"):
    _x = CAUSES[_c]; cause(_c + QUIET, _x["имя"] + ", но монета спокойная", _x["H"], .5, 0, 0, "гипотеза", _x["почему"], _x["отмена"], стоп=_x["стоп"], корея=True, семья=_x["семья"])
GROW = "_рост"
_x = CAUSES["памп_корея"]; cause("памп_корея" + GROW, "Памп в Корее, но рынок растёт", 72, .5, 0, 0, "гипотеза", _x["почему"], _x["отмена"], стоп=_x["стоп"], корея=True, семья="корея", заметка="на истории в росте хуже рынка в 70% случаев, но средний ход +2,2% неотличим от нуля (t 0,7)")
# гипотезы: пишутся в тени
cause("барьер_ввод", "Bithumb закрыл только ввод", 72, .5, 0, 0, "гипотеза", "Новых монет не привезти, запертые внутри покупатели двигают цену вверх", "ввод откроют", стоп=.28, корея=True, куда=1)
cause("барьер_вывод", "Bithumb закрыл только вывод", 72, .5, 0, 0, "гипотеза", "Монеты можно привезти, но нельзя забрать: внутри копится продажа", "вывод откроют", стоп=.28, корея=True)
cause("барьер_открыли", "Bithumb открыл ввод при переплате", 72, .5, 0, 0, "гипотеза", "Дверь открылась: монеты везут туда, где дороже, и продают", "ввод снова закроют", стоп=.28, корея=True)
cause("метка_цена", "Upbit отметил разницу с мировой ценой", 168, .5, 0, 0, "гипотеза", "Биржа сама признала, что её покупатели переплачивают", "Upbit снимет метку", стоп=.28, корея=True, заметка="лаборатория xlab подтвердила на закрытой части: −16% за 7 дней (49 случаев, t −3,8), но все случаи за две недели")
cause("метка_скачки", "Upbit отметил скачки цены", 168, .5, 0, 0, "гипотеза", "Метка появляется на пике ажиотажа", "Upbit снимет метку", стоп=.28, корея=True, заметка="лаборатория xlab: −26% за 7 дней (21 случай, t −3,1), случаи близко по времени")
cause("делистинг_upbit", "Upbit объявил снятие", 168, .5, 0, 0, "гипотеза", "Держатели в Корее обязаны выйти до даты", "Upbit отменит снятие", стоп=.60, редкая=True, вмес=.7,
      заметка="на истории 10 из 12 за неделю прошли хуже рынка, но по дороге были выносы +45% и +54%: сторона была верной, обычный стоп — нет")

RISK_X, RISK = 0.4, ("такие монеты выносило вверх на 28% и больше в 14 случаях из 100", "монета уже разогналась больше чем на 40% за 3 дня: такие выносило в 27 случаях из 100, вдвое чаще обычного (гипотеза)")

def groups(code, key="сбылось", keep=26):
    """Живые сверенные прогнозы по независимым группам (неделя или день объявления): [среднее группы], последние keep групп."""
    x = CAUSES[code]; d = {}
    for f in L.get("log") or []:
        q = f.get("факт")
        if f["code"] == code and q and not f["поздно"] and q.get(key) is not None:
            d.setdefault(f["t_ev"] // (86400 if x["редкая"] else 604800), []).append(float(q[key]))
    return [sum(v) / len(v) for _, v in sorted(d.items())][-keep:], sum(len(v) for v in d.values())

def dated(code):
    """Живые группы с датами — для возраста закономерности (xage)."""
    x = CAUSES[code]; d = {}; k = 86400 if x["редкая"] else 604800
    for f in L.get("log") or []:
        q = f.get("факт")
        if f["code"] == code and q and not f["поздно"] and q.get("сбылось") is not None: d.setdefault(f["t_ev"] // k, []).append(float(q["сбылось"]))
    return [(g * k + k // 2, sum(v) / len(v)) for g, v in sorted(d.items())][-26:]

def prob(code, now=None):
    """Вероятность: доля на истории, прижатая к 50% (как будто добавили 10 случаев монетки), плюс живые группы. Группы, а не монеты: случаи одной недели зависимы.
    v1.5: история тает (половина за 180 суток), живая неделя весит по свежести (половина за 90 суток): без подтверждений вероятность сползает к монетке."""
    x = CAUSES[code]; p0 = (x["k"] * x["p"] + 5) / (x["k"] + 10); return xage.prob(p0, min(x["k"] + 10, 20), dated(code), now or time.time(), 90)   # история весит не больше 20 групп

def tval(g):
    if len(g) < 3: return 0.0
    m = sum(g) / len(g); s = math.sqrt(sum((v - m) ** 2 for v in g) / (len(g) - 1) / len(g))
    return m / s if s > 0 else 0.0

def trust(code):
    """→ (даёт ли сторону, состояние словами). Правила — в шапке файла; менять их задним числом нельзя."""
    x = CAUSES[code]; g, n = groups(code); mn, mk = MIN[x["редкая"]]; share = sum(g) / len(g) if g else None
    W = L.setdefault("weak", {}); enough = n >= mn and len(g) >= mk
    if x["st"] == "гипотеза":
        up = enough and share >= 0.60 and tval([v - 0.5 for v in g]) >= 3
        return up, "гипотеза подтвердилась вживую" if up else f"гипотеза, пишется в тени: {n} из {mn} случаев"
    if enough and share < 0.50: W[code] = 1
    elif code in W and share is not None and share >= 0.55: W.pop(code)
    if code in W: return False, f"под сомнением: вживую сбылось {share:.0%} из {n}"
    return True, "проверено на истории" + (f", вживую сбылось {share:.0%} из {n}" if n else ", живых сверок ещё нет")

def money(code):
    """Путь к деньгам, правила заданы заранее. → (решение, цифры). «Кандидат» — только повод показать владельцу, решает он."""
    x = CAUSES[code]; mn, mk = MIN[x["редкая"]]
    F = [f for f in L.get("log") or [] if f["code"] == code and f.get("факт") and not f["поздно"]]
    v = [f["факт"]["итог"] for f in F if f["факт"].get("итог") is not None]
    if not v: return "копим", {"случаев": 0, "нужно": f"{mn} случаев в {mk} группах"}
    d = {}
    for f in F:
        if f["факт"].get("итог") is not None: d.setdefault(f["t_ev"] // (86400 if x["редкая"] else 604800), []).append(f["факт"]["итог"])
    g = [sum(q) / len(q) for q in d.values()]; m = sum(v) / len(v); h = len(v) // 2; t = tval(g); w = sorted(v)
    o = {"случаев": len(v), "групп": len(g), "средний_итог_%": round(m * 100, 2), "медиана_%": round(w[len(w) // 2] * 100, 2), "t": round(t, 2), "худший_%": round(w[0] * 100, 1), "нужно": f"{mn} случаев в {mk} группах"}
    if len(v) < mn or len(g) < mk: return "копим", o
    if m <= 0: return "закрыть", o
    good = m > 0.01 and t >= 2 and w[len(w) // 2] > 0 and w[0] >= -0.40 and sum(v[:h]) > 0 and sum(v[h:]) > 0
    if good: return "кандидат", o
    return ("закрыть" if len(v) >= 3 * mn else "копим"), o                       # втрое больше минимума, а доказательства нет — дальше ждать нечего

# ───────────── данные ─────────────
def mL(n):
    m = sys.modules.get(n)
    return getattr(m, "L", None) or {}

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3 * 3600))                       # Мск, как в других модулях

def tickers():
    """{монета: последняя цена} по всем торгуемым фьючерсам Gate; None — нет связи (тогда ничего не решаю)."""
    try:
        d = S.get(f"{GATE}/tickers", timeout=20).json()
        return {x["contract"][:-5]: float(x["last"]) for x in d if x.get("contract", "").endswith("_USDT") and float(x.get("last") or 0) > 0} or None
    except Exception as e:
        L["err"] = f"цены Gate: {type(e).__name__}"
        return None

def fund24(c, now):
    """Фандинг для шорта за прошлые сутки, доля (минус — шорт платил); None — не узнал (это не ноль)."""
    try:
        r = S.get(f"{GATE}/funding_rate", params={"contract": f"{c}_USDT", "limit": 100}, timeout=15)
        d = r.json() if r.status_code == 200 else None
        x = [float(q["r"]) for q in d if now - 86400 < int(q["t"]) <= now] if isinstance(d, list) else []
        return round(sum(x), 5) if x else None
    except Exception:
        return None

def sigmas(cl):
    """Суточный размах по прошлым 24/168/720 ч; None — истории меньше 30 дней."""
    if len(cl) < 721: return None
    r = [math.log(cl[i] / cl[i - 1]) for i in range(len(cl) - 720, len(cl))]
    def sd(n):
        w = r[-n:]; m = sum(w) / n
        return max(math.sqrt(max(sum(x * x for x in w) / n - m * m, 0) * 24), 1e-5)
    return sd(24), sd(168), sd(720)

def show(b):
    """Граница словами. Считается в логарифмах: у тряских монет вверх видно дальше, чем вниз."""
    return f"±{b * 100:.1f}%" if b < 0.1 else f"от −{(1 - math.exp(-b)) * 100:.0f}% до +{(math.exp(b) - 1) * 100:.0f}%"

def week_size(cl):
    """Суточный размах прошлой недели (для сравнения с медианой рынка и для силы причины); None — меньше недели истории."""
    if len(cl) < 169: return None
    r = [math.log(cl[i] / cl[i - 1]) for i in range(len(cl) - 168, len(cl))]; m = sum(r) / 168
    return max(math.sqrt(max(sum(x * x for x in r) / 168 - m * m, 0) * 24), 1e-5)

def spread(cl):
    """Ожидаемый размах: {24: лог-граница, 72: …, 168: …} — на проверке цена через этот срок была внутри примерно в 8 случаях из 10."""
    s = sigmas(cl)
    if not s: return None
    o = {}
    for h, (b, k) in RANGE.items():
        o[h] = (L.get("adj") or 1.0) * k * math.exp(b[0] + sum(q * math.log(x) for q, x in zip(b[1:], s)))
    return o

def barrier(now, PX):
    """Кто закрыл дверь на Bithumb и с какой стороны. Открытый адрес, без ключа. Upbit ввод и вывод закрывает только вместе (сотни объявлений, односторонних нет), поэтому смотрю Bithumb."""
    try:
        d = S.get("https://api.bithumb.com/public/assetsstatus/ALL", timeout=20).json()
        if str(d.get("status")) != "0000": raise ValueError(d.get("status"))
        st = {c: [int(v["deposit_status"]), int(v["withdrawal_status"])] for c, v in d["data"].items()}
    except Exception as e:
        L["bh_err"] = type(e).__name__; return False
    old, gap = L.get("bh") or {}, now - L.get("bh_t", 0); L.pop("bh_err", None); L["bh"], L["bh_t"] = st, int(now)
    ch = [c for c, v in st.items() if c in old and old[c] != v]
    if not old or gap > 1800 or not ch or len(ch) > 25: return not old or bool(ch)      # перерыв или общая смена на бирже — времени события я не знаю
    try:
        k = {c: float(v["closing_price"]) for c, v in S.get("https://api.bithumb.com/public/ticker/ALL_KRW", timeout=20).json()["data"].items() if isinstance(v, dict)}
    except Exception:
        k = {}
    for c in ch:
        if c not in PX or not k.get(c) or not k.get("USDT"): continue
        pr = k[c] / k["USDT"] / PX[c] - 1; a, b = old[c], st[c]
        if abs(pr) > 0.4: continue                                             # цены не сходятся — под одним тикером разные монеты
        code = "барьер_ввод" if b == [0, 1] and a[0] else "барьер_вывод" if b == [1, 0] and a[1] else "барьер_открыли" if b[0] and not a[0] and pr >= 0.02 else None
        if code: L["bev"] = ((L.get("bev") or []) + [{"code": code, "c": c, "t": int(now), "px": PX[c], "перепл": round(pr * 100, 1)}])[-300:]
    return True

# ───────────── события → причины ─────────────
def events(now):
    """Список (код причины, монета, время события, время окончания, цена события или None, пояснение). Читает только то, что модули уже записали."""
    E = []; xu, xb, xr = mL("xupbit"), mL("xbdl"), mL("xreg")
    def add(code, c, t, T, px=None, note=""):
        if c and t <= now < T: E.append((code, str(c).upper(), int(t), int(T), px, note))
    for e in list(xu.get("ev") or []):
        t = e.get("t_start") or 0; add("листинг_корея", e.get("coin"), t, t + 168 * 3600, None, f"торги на {e.get('src')} открылись {lt(t)}")
    for s in list(xu.get("pump_sig") or []):
        t = s.get("enter_at") or s.get("t") or 0; add("памп_корея", s.get("coin"), t, t + 72 * 3600, None, s.get("why") or "")
    for s in list(xu.get("prem") or []):
        x, t = s.get("ex") or 0, s.get("t") or 0
        code = "переплата_5" if x >= 5 else "переплата_3" if x >= 3 else "переплата_2" if x >= 2 else None
        if code: add(code, s.get("coin"), t, t + 72 * 3600, s.get("px"), f"на {s.get('src')} дороже обычного на {x:.1f}%")
    for x in list(xb.get("e24") or []):
        if x.get("why") != "нет перпа на Gate": add("делистинг_24ч", x.get("c"), x.get("t_plan") or 0, x.get("D") or 0, x.get("px"), f"Binance снимает монету {x.get('dday')}")
    for x in list(xb.get("open") or []) + list(xb.get("done") or [])[-60:]:
        t = x.get("t") or 0
        if "пропуск" in x or x.get("src") not in (None, "mt"): continue
        if x.get("src") == "mt": add("тег_binance", x.get("c"), t, t + 4 * 3600, x.get("px"), "тег мониторинга Binance")
        else: add("делистинг_сразу", x.get("c"), t, t + 4 * 3600, x.get("px"), f"Binance объявил снятие {x.get('dday') or ''}")
    for x in list(xr.get("air") or []):
        if x.get("px0") != 0: add("раздача_binance", x.get("c"), x.get("t0") or 0, (x.get("t0") or 0) + 336 * 3600, x.get("px0"), f"{x.get('тип')}: {x.get('заметка') or ''}"[:90])
    for x in list(mL("xdelist").get("events") or []):
        if x.get("kind") == "делистинг": t = x.get("t_seen") or 0; add("делистинг_upbit", x.get("coin"), t, t + 168 * 3600, x.get("gate"), (x.get("title") or "")[:90])
    for x in list(xu.get("fev") or []):
        code = {"разница с мировой ценой": "метка_цена", "скачки цены": "метка_скачки"}.get(x.get("flag"))
        if code and x.get("src") == "upbit": t = x.get("t") or 0; add(code, x.get("coin"), t, t + 168 * 3600, x.get("px"), f"метка Upbit: {x.get('flag')}")
    for x in L.get("bev") or []: add(x["code"], x["c"], x["t"], x["t"] + 72 * 3600, x["px"], f"переплата к мировой цене {x['перепл']:+.1f}%")
    return E

def ahead(now):
    """То, что известно ЗАРАНЕЕ: снятия с Binance, у которых последние сутки ещё не начались."""
    o = [{"c": x["c"], "t": int(x["t_plan"]), "T": int(x["D"]), "code": "делистинг_24ч"} for x in list(mL("xbdl").get("e24") or [])
         if x.get("state") == "ждёт" and (x.get("t_plan") or 0) > now]
    return sorted(o, key=lambda x: x["t"])

# ───────────── прогноз со стороной ─────────────
def judge(code, s7, f24):
    """Ожидаемый ход, что съест фандинг, вывод «оплачено?». Всё в долях; ход — в сторону причины."""
    x = CAUSES[code]; H = x["H"]
    move = x["сила"] * s7 * math.sqrt(H / 24) if x["сила"] is not None and s7 else x["ход"]
    if move is None: return None, None, "неизвестно", "гипотеза, обычного хода ещё нет" if x["st"] == "гипотеза" else "у монеты меньше недели истории — силу не считаю"
    if f24 is None: return move, None, "неизвестно", "не узнал фандинг"
    net = move - COST - x["куда"] * f24 * H / 24                               # шорт получает плюсовой фандинг, лонг платит
    if x["корея"] and x["куда"] < 0 and f24 < PAID_FUND: return move, net, "оплачено", f"за сутки шорт уже заплатил {-f24 * 100:.1f}%; на истории такие входы давали около нуля (гипотеза, проверяется вживую)"
    if net <= 0: return move, net, "оплачено", "издержки и фандинг съедают весь ожидаемый ход"
    return move, net, "не оплачено", ""

def make(ev, now, px, cl):
    code, c, t, T, px0, note = ev; x = CAUSES[code]; s7 = week_size(cl) if cl else None; f24 = fund24(c, now)
    move, net, paid, why = judge(code, s7, f24); r = spread(cl) if cl else None; H = x["H"]
    return {"id": f"{code}|{c}|{t}", "c": c, "code": code, "куда": "вниз" if x["куда"] < 0 else "вверх", "t_ev": t, "t": int(now), "T": T, "px": px, "px_ev": px0,
            "p": round(prob(code), 3), "ход": round(move, 4) if move is not None else None, "чистыми": round(net, 4) if net is not None else None,
            "фандинг_24ч": f24, "оплачено": paid, "оплачено_почему": why, "размах_24ч": round(r[24], 4) if r else None,
            "поздно": now - t > 0.1 * H * 3600, "что": note[:140], "v": 1}

def candles():
    """Свежие часовые ряды xfree: {монета: {"t","c","v"}} — копии, чтобы чужой поток не менял их во время расчёта."""
    m = sys.modules.get("xfree"); K = getattr(m, "CACHE", None) or {}; h = int(time.time()) // 3600 * 3600; o = {}
    for c in list(K):
        try:
            d = K[c]; n = min(len(d["t"]), len(d["c"]), len(d["v"]))
            if n and d["t"][n - 1] >= h - 3 * 3600: o[c] = {k: d[k][:n] for k in "tcv"}
        except Exception:
            pass
    return o

def at(d, t):
    """Закрытие последней свечи, закончившейся не позже t (свеча с меткой x закрывается в x+3600). Старше 2 ч — нет цены."""
    i = bisect.bisect_right(d["t"], t - 3600) - 1
    return d["c"][i] if i >= 0 and t - 3600 - d["t"][i] <= 7200 and d["c"][i] > 0 else None

def market(C, t0, t1, how=statistics.median):
    """Ход всех монет за (t0, t1] — медиана или среднее; None — меньше 20 монет с ценой на обоих концах."""
    r = [b / a - 1 for a, b in ((at(d, t0), at(d, t1)) for d in C.values()) if a and b]
    return how(r) if len(r) >= 20 else None

def fund_between(c, a, b):
    try:
        r = S.get(f"{GATE}/funding_rate", params={"contract": f"{c}_USDT", "limit": 1000, "from": int(a), "to": int(b)}, timeout=15)
        return sum(float(q["r"]) for q in r.json() if a < int(q["t"]) <= b) if r.status_code == 200 else None
    except Exception:
        return None

def settle(f, now, PX, C):
    """Сверка с фактом. Исходные поля прогноза не меняются, добавляется только «факт». Нет цены сутки — «не сверить», в доверие не идёт."""
    x = CAUSES[f["code"]]; T = f["T"]
    p = PX.get(f["c"]) if now - T <= 1800 else at(C[f["c"]], T) if f["c"] in C else None
    mk = market(C, f["t"], T)
    if p is None or (mk is None and x["мера"] != "вниз"):
        if now - T > 86400: f["факт"] = {"t": int(now), "сбылось": None, "почему": "нет цены к сроку"}; return True
        return False
    r = p / f["px"] - 1; fu = fund_between(f["c"], f["t"], T); q = f.get("отмена") or {}; hit = q.get("px") and x["стоп"]
    s = x["куда"]; res = -(x["стоп"] + 0.01) if hit else s * r                 # стоп исполняется хуже границы — как в расчётах, 1%
    f["факт"] = {"t": int(now), "px": p, "ход": round(r, 4), "рынок": round(mk, 4) if mk is not None else None, "сбылось": int(s * (r - (0 if x["мера"] == "вниз" else mk)) > 0),
                 "фандинг": round(fu, 5) if fu is not None else None, "итог": round(res - COST - s * fu, 4) if fu is not None else None}
    av = market(C, f["t"], T, statistics.mean)                                  # защита рынком (docs/INCOME.md): столько же средней монеты в другую сторону, ещё одни издержки
    if fu is not None and av is not None and not hit: f["факт"]["с_защитой"] = round(res - 2 * COST - s * (fu + av), 4)
    elif fu is not None and hit and q.get("рынок_ср") is not None: f["факт"]["с_защитой"] = round(res - 2 * COST - s * (fu + q["рынок_ср"]), 4)
    return True

def daily(now, PX, C):
    """Раз в сутки: проверяю вчерашние границы размаха, собираю пропущенные взрывы, ставлю новые границы."""
    d = int(now // 86400)
    if L.get("day") == d or len(C) < 20: return False
    B = L.get("bound") or {}; A = {f["c"] for f in L.get("log") or [] if f["t"] <= now and f["T"] > now - 86400}
    if B.get("t") and 20 * 3600 <= now - B["t"] <= 28 * 3600:
        q = sorted(abs(math.log(PX[c] / px)) / r for c, (px, r) in B["c"].items() if c in PX and r > 0)
        if len(q) >= 50:
            H = L.setdefault("cover", []); H.append({"д": d, "n": len(q), "внутри": round(sum(v <= 1 for v in q) / len(q), 3), "q80": round(q[int(0.8 * (len(q) - 1))], 3)}); L["cover"] = H[-60:]
            if len(H) >= 20 and not L.get("adj_d", 0) > d - 20:                # не чаще раза в 20 дней: иначе граница гонялась бы за собственным хвостом
                m = statistics.median(v["q80"] for v in H[-20:]); L["adj"] = round(max(0.7, min(1.5, (L.get("adj") or 1.0) * m)), 3); L["adj_d"] = d
        med = statistics.median(r for _, r in B["c"].values()); M = L.setdefault("miss", [])
        for c, (px, r) in B["c"].items():
            if c in A or c not in PX or c not in C: continue
            mv = PX[c] / px - 1
            if abs(mv) < 0.15 or abs(math.log(1 + mv)) < 1.5 * r: continue
            k = C[c]; n = len(k["c"]); i = next((j for j in range(max(1, n - 24), n) if (k["c"][j] / k["c"][j - 1] - 1) / mv >= 0.2), n - 1)   # первый час рывка: ≥ 1/5 всего хода
            w = k["v"][max(0, i - 169):max(0, i - 1)]
            vr = k["v"][i - 1] / (sum(w) / len(w)) if len(w) > 100 and sum(w) > 0 else None
            pr = [e.get("ex") for e in mL("xupbit").get("prem") or [] if e.get("coin") == c and k["t"][i] - 86400 <= (e.get("t") or 0) <= k["t"][i]]
            M.append({"д": d, "c": c, "ход": round(mv, 3), "граница": round(r, 3), "спокойная": r < med, "час": int(k["t"][i]), "оборот_за_час_до": round(vr, 1) if vr is not None else None, "переплата_до": pr[-1] if pr else None})
        L["miss"] = M[-400:]; e = L.setdefault("miss0", [0, 0])                  # для сравнения: как часто оборот втрое выше обычного в случайный час случайной монеты
        for c, k in C.items():
            n = len(k["v"]); j = n - 1 - (d + len(c) + sum(map(ord, c))) % 24; w = k["v"][max(0, j - 168):j]
            if len(w) > 100 and sum(w) > 0: e[1] += 1; e[0] += k["v"][j] >= 3 * sum(w) / len(w)
    L["bound"] = {"t": int(now), "c": {c: (PX[c], v["r"][24]) for c, v in (L.get("size") or {}).items() if c in PX}}; L["day"] = d
    return True

def alarm(now, C, W7, med):
    """Тихий оборот: спокойная монета, цена почти стоит, а оборот часа ≥ 3 обычных. За год (4100 случаев) рывок ≥ 6% за час случался в следующие сутки в 3,0% таких случаев
    против 1,2% обычно (t 5,2); при обороте ≥ 10 обычных — в 9,5%. Сторона неизвестна (46% вверх). Это повод смотреть, а не прогноз; счёт ведётся и вживую."""
    A = L.setdefault("alarm", {}); T = L.setdefault("alarm_s", [0, 0]); ch = False
    for c, a in list(A.items()):
        if now - a["t"] < 25 * 3600: continue
        d = C.get(c); ch = True; A.pop(c)
        if d:
            q = [d["c"][i] / d["c"][i - 1] - 1 for i in range(1, len(d["c"])) if a["h"] < d["t"][i] <= a["h"] + 86400]
            if len(q) >= 20: T[0] += 1; T[1] += max(q) >= 0.06
    if med is None: return ch
    for c, s7 in W7.items():
        d = C[c]; n = len(d["c"])
        if s7 > med or c in A or n < 170 or sum(d["v"][n - 24:n]) < LIQ: continue
        w = sum(d["v"][n - 169:n - 1]) / 168; vr = d["v"][n - 1] / w if w > 0 else 0
        if vr >= 3 and abs(math.log(d["c"][n - 1] / d["c"][n - 7])) <= s7 / 2: A[c] = {"t": int(now), "h": int(d["t"][n - 1]), "vr": round(vr, 1)}; ch = True
    return ch

def step(now=None, PX=None, C=None, barrier_on=True):
    now = now or time.time(); PX = PX if PX is not None else tickers()
    if not PX: return False                                                   # нет цен — ничего не записываю, не отменяю и не сверяю
    C = candles() if C is None else C; new = False; xf = {r["coin"]: r for r in mL("xfree").get("last") or []}; Z = {}
    for c, d in C.items():
        s_ = spread(d["c"]) if c in PX else None
        if s_: Z[c] = {"r": {h: round(v, 4) for h, v in s_.items()}, "up10": (xf.get(c) or {}).get("up"), "dn10": (xf.get(c) or {}).get("dn")}
    W7 = {c: q for c, q in ((c, week_size(d["c"])) for c, d in C.items() if c in PX) if q}; LQ = [q for c, q in W7.items() if sum(C[c]["v"][-24:]) >= LIQ]
    med = statistics.median(LQ) if len(LQ) >= 20 else None                    # медиана — по монетам с оборотом от $1 млн в сутки, как в расчёте
    if barrier_on: new = barrier(now, PX) or new
    R30 = [d["c"][-1] / d["c"][-721] - 1 for c, d in C.items() if len(d["c"]) >= 721 and sum(d["v"][-24:]) >= LIQ]; grow = statistics.median(R30) > 0 if len(R30) >= 20 else None   # рынок растёт: медианная монета за 30 дней в плюсе
    G = L.setdefault("log", []); ids = {f["id"] for f in G}; old = mL("xcore").get("view") or {}; smin = getattr(sys.modules.get("xcore"), "SMIN", 0.5)
    live = {}                                                                 # одна причина — один прогноз до его срока; событие внутри старого прогноза новым не становится
    for f in G:
        if f["code"] in CAUSES: q = (CAUSES[f["code"]]["семья"], f["c"]); live[q] = max(live.get(q, 0), f["T"])
    for ev in events(now):
        code, c = ev[0], ev[1]
        if f"{code}|{c}|{ev[2]}" in ids or f"{code}{QUIET}|{c}|{ev[2]}" in ids or f"{code}{GROW}|{c}|{ev[2]}" in ids or live.get((CAUSES[code]["семья"], c), 0) > ev[2] or c not in PX: continue
        big = None if med is None or c not in W7 else W7[c] > med
        if code + QUIET in CAUSES and not big: ev = (code + QUIET,) + tuple(ev[1:])      # размах не доказан — тоже в тень
        elif code + GROW in CAUSES and grow is not False: ev = (code + GROW,) + tuple(ev[1:])   # режим неизвестен — осторожно, в тень
        f = make(ev, now, PX[c], C[c]["c"] if c in C else None); q = (old.get(c) or {}).get("оценка")
        k = C[c]["c"] if c in C else []; f["след"] = {"рост": None if grow is None else int(grow), "ход72": round(k[-1] / k[-73] - 1, 3) if len(k) >= 73 else None, "ход24": round(k[-1] / k[-25] - 1, 3) if len(k) >= 25 else None,
                     "размах_к_рынку": round(W7[c] / med, 2) if c in W7 and med else None, "фандинг_24ч": f["фандинг_24ч"], "час": int(now // 3600 % 24), "оборот_час": round(C[c]["v"][-1] * 24 / max(sum(C[c]["v"][-25:-1]), 1), 2) if len(k) >= 25 else None}
        f["главный"] = big                                                    # причина + размах выше медианы монет
        f["старый_мозг"] = None if q is None else 0 if abs(q) < smin else 1 if q > 0 else -1
        with LOCK: G.append(f)
        ids.add(f["id"]); live[(CAUSES[code]["семья"], c)] = f["T"]; new = True
    for f in G:
        if f["code"] not in CAUSES or f.get("факт"): continue
        if now >= f["T"]: new = settle(f, now, PX, C) or new; continue
        if f.get("отмена"): continue
        st = CAUSES[f["code"]]["стоп"]; p = PX.get(f["c"])
        gone = p is None and len(PX) > 100                                     # неполный ответ биржи — не повод отменять
        a = -CAUSES[f["code"]]["куда"] * (p / f["px"] - 1) if p else 0          # ход против прогноза
        why = "фьючерса больше нет на Gate" if gone else f"цена ушла против на {a * 100:.0f}% (граница {st * 100:.0f}%)" if st and a >= st else None
        if why: f["отмена"] = {"t": int(now), "px": p, "почему": why, "рынок_ср": market(C, f["t"], now, statistics.mean) if C else None}; new = True
    with LOCK:
        L["log"] = G[-LOG_MAX:]; L["t"] = int(now); L["px"] = PX
        if Z or not L.get("size"): L["size"] = Z
        new = daily(now, PX, C) or new; new = alarm(now, C, W7, med) or new; L.pop("err", None)
    return new

def lessons():
    """Где «мозг» ошибается: доля сбывшихся в разрезах, которые он записал заранее. Меньше 8 групп — не показываю вывод, только счёт."""
    F = [f for f in L.get("log") or [] if (f.get("факт") or {}).get("сбылось") is not None and not f["поздно"]]; o = {}
    for nm, k in (("причина + большой размах", lambda f: f.get("главный") is True), ("причина + малый размах", lambda f: f.get("главный") is False), ("вход оплачен рынком", lambda f: f["оплачено"] == "оплачено"),
                  ("рынок рос", lambda f: (f.get("след") or {}).get("рост") == 1), ("рынок падал", lambda f: (f.get("след") or {}).get("рост") == 0), ("вход не оплачен", lambda f: f["оплачено"] == "не оплачено"), ("старый мозг говорил вверх", lambda f: f.get("старый_мозг") == 1), ("старый мозг говорил вниз", lambda f: f.get("старый_мозг") == -1)):
        X = [f for f in F if k(f)]; w = {f["t_ev"] // 604800 for f in X}
        if X:
            v = [f["факт"]["итог"] for f in X if f["факт"].get("итог") is not None]
            o[nm] = {"случаев": len(X), "недель": len(w), "сбылось": f"{sum(f['факт']['сбылось'] for f in X) / len(X):.0%}", "обещал": f"{sum(f['p'] for f in X) / len(X):.0%}",
                     "итог_%": round(100 * sum(v) / len(v), 2) if v else None, "вывод": "рано" if len(w) < 8 else "обещаю больше, чем сбывается" if sum(f["факт"]["сбылось"] for f in X) / len(X) < sum(f["p"] for f in X) / len(X) - 0.1 else "держится"}
    return o

def suspects():
    """Где причина ошибается: каждый след делю пополам и сравниваю доли по неделям. Показываю только при ≥ 30 случаях с каждой стороны, ≥ 8 неделях и |t| ≥ 3 — иначе это красивая случайность."""
    F = [f for f in L.get("log") or [] if (f.get("факт") or {}).get("сбылось") is not None and not f["поздно"] and f.get("след") and CAUSES.get(f["code"], {}).get("st") == "проверено"]; o = []
    for k in ("ход72", "ход24", "размах_к_рынку", "фандинг_24ч", "оборот_час", "час", "рост"):
        v = [(f["след"][k], f["факт"]["сбылось"], f["t_ev"] // 604800) for f in F if f["след"].get(k) is not None]
        if len(v) < 60: continue
        m = statistics.median(x for x, *_ in v) if k != "рост" else 0; a, b = [q for q in v if q[0] > m], [q for q in v if q[0] <= m]
        if min(len(a), len(b)) < 30: continue
        W = lambda z: {w: [q[1] for q in z if q[2] == w] for w in {q[2] for q in z}}; wa, wb = W(a), W(b); d = [sum(wa[w]) / len(wa[w]) - sum(wb[w]) / len(wb[w]) for w in wa if w in wb]
        if len(d) >= 8 and abs(tval(d)) >= 3: o.append({"след": k, "граница": round(m, 3), "выше": f"{sum(q[1] for q in a) / len(a):.0%} из {len(a)}", "ниже": f"{sum(q[1] for q in b) / len(b):.0%} из {len(b)}", "t": round(tval(d), 1)})
    return o

def puzzles(n=60):
    """Промахи как загадки для команды. Здесь только вопросы и след; ответ — это спор, условия до расчёта и проверка (круг описан в docs/MAP.md)."""
    try: Y = sys.modules["xstory"].puzzles(n // 4) if "xstory" in sys.modules else []
    except Exception: Y = []
    try: Y = Y + sys.modules["xany"].puzzles(n // 4) if "xany" in sys.modules else Y
    except Exception: pass
    try: Y = Y + sys.modules["xbest"].puzzles(n // 4) if "xbest" in sys.modules else Y
    except Exception: pass
    o = [{"вид": "закономерность в промахах", "вопрос": f"Почему причина ошибается по-разному, когда «{x['след']}» выше и ниже {x['граница']}?", **x} for x in suspects()]
    for f in reversed(L.get("log") or []):
        q = f.get("факт") or {}; x = CAUSES.get(f["code"])
        if q.get("сбылось") != 0 or not x or x["st"] != "проверено": continue
        w = "Монету вынесло против прогноза. Что было видно до рывка?" if f.get("отмена") else "Рынок вырос, а монета ещё сильнее. Кто был вынужден покупать?" if (q.get("рынок") or 0) > 0.03 else "Причина была, а отставания нет. Кто выкупил продажи?"
        o.append({"вид": "промах причины", "монета": f["c"], "причина": x["имя"], "когда": lt(f["t"]), "ход_%": round(q["ход"] * 100, 1), "рынок_%": round((q.get("рынок") or 0) * 100, 1), "след": f.get("след"), "вопрос": w})
        if len(o) >= n // 2: break
    for m in reversed(L.get("miss") or []):
        o.append({"вид": "пропущенный взрыв", "монета": m["c"], "когда": lt(m["час"]), "ход_%": round(m["ход"] * 100, 1), "след": {"спокойная": m["спокойная"], "оборот_за_час_до": m.get("оборот_за_час_до"), "переплата_до": m.get("переплата_до")}, "вопрос": "Кто разбудил оборот?" if (m.get("оборот_за_час_до") or 0) >= 3 else "Оборот спал, а цена рванула. Откуда пришёл толчок?"})
        if len(o) >= n: break
    return o + Y

# ───────────── листинг Кореи: жизнь против правила ─────────────
RULE_H, RULE_SL = 168, 0.28            # правило из проверки на истории: держать 7 дней, стоп +28%
def path_rule(d, t, px, fu=None):
    """Чем кончился бы шорт по правилу. d — [(час, высокая, закрытие)] по порядку, t — вход, px — цена входа. → (доля, исход) или None, если данных до срока нет."""
    end = t + RULE_H * 3600; d = [x for x in d if t - 3600 < x[0] <= end - 3600]
    for h, hi, c in d:
        if h >= t and hi >= px * (1 + RULE_SL): return -(RULE_SL + 0.01), "стоп"
    return (1 - d[-1][2] / px, "срок") if d and d[-1][0] >= end - 3 * 3600 else None

def hourly(c, a, b):
    r = S.get(f"{GATE}/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "from": int(a), "to": int(b)}, timeout=20)
    return sorted((int(x["t"]), float(x["h"]), float(x["c"])) for x in r.json()) if r.status_code == 200 else []

def life_step(now, most=3):
    """Закрытые живые шорты по листингам: чем кончились и чем кончилось бы правило. Только чтение: позиций и ордеров не касается. Считаю, когда прошли все 7 дней."""
    o = L.setdefault("life", {}); new = 0
    for r in mL("xupbit").get("done") or []:
        k = f"{r.get('coin')}:{r.get('t')}"
        if r.get("kind", "listing") != "listing" or r.get("mode") != "live" or not r.get("t") or not r.get("px") or not r.get("exit") or k in o or now < r["t"] + RULE_H * 3600 + 3600: continue
        if new >= most: break
        t, e, z = r["t"], r["t"] + RULE_H * 3600, r.get("t_close") or r["t"]; q = path_rule(hourly(r["coin"], t - 3600, e), t, r["px"]); f1, f2 = fund_between(r["coin"], t, z), fund_between(r["coin"], t, e)
        if q is None and now < e + 3 * 86400: continue                              # данные ещё могут прийти
        rec = {"монета": r["coin"], "вход_t": t, "часов": round((z - t) / 3600, 1), "исход": r.get("outcome"), "итог_$": r.get("pnl"), "жизнь_%": round(100 * (1 - r["exit"] / r["px"]), 1), "фандинг_жизнь_%": None if f1 is None else round(100 * f1, 2),
                "правило_%": round(100 * q[0], 1) if q else None, "правило_исход": q[1] if q else "нет цен", "фандинг_правило_%": None if f2 is None else round(100 * f2, 2)}
        with LOCK: o[k] = rec
        new += 1
    return new

def life():
    """→ (строки, свод). Разница — по цене: сколько процентов хода отдано ранним выходом (минус) или сохранено (плюс)."""
    v = sorted((L.get("life") or {}).values(), key=lambda x: x["вход_t"]); q = [x for x in v if x["правило_%"] is not None]
    if not q: return v, None
    d = [x["жизнь_%"] - x["правило_%"] for x in q]; early = [a for a, x in zip(d, q) if x["исход"] != "время" and not str(x["исход"]).startswith("стоп")]
    return v, {"сделок": len(q), "жизнь_%": round(sum(x["жизнь_%"] for x in q) / len(q), 1), "правило_%": round(sum(x["правило_%"] for x in q) / len(q), 1), "закрыто_раньше": len(early), "ранний_выход_дал_пп": round(sum(early) / len(early), 1) if early else None}

def life_words(z):
    return (f"сделок {z['сделок']}: вживую {z['жизнь_%']:+.1f}%, по правилу «7 дней, стоп 28%» было бы {z['правило_%']:+.1f}% (движение цены, без добора). Закрыто раньше срока: {z['закрыто_раньше']}"
            + (f", это {'сохранило' if z['ранний_выход_дал_пп'] > 0 else 'отдало'} в среднем {abs(z['ранний_выход_дал_пп']):.1f} п.п. на сделку" if z["ранний_выход_дал_пп"] is not None else ""))

def missed():
    M = L.get("miss") or []; q = [m for m in M if m["спокойная"]]; v = [m for m in M if m.get("оборот_за_час_до") is not None]
    return {"всего": len(M), "спокойных": len(q), "оборот_вырос_втрое_за_час_до": sum(m["оборот_за_час_до"] >= 3 for m in v), "из_них_измерено": len(v), "обычно_такой_оборот": f"{L['miss0'][0] / L['miss0'][1]:.0%} часов" if (L.get("miss0") or [0, 0])[1] else None, "была_переплата": sum(m.get("переплата_до") is not None for m in M), "последние": M[-15:]}

def active(now=None):
    """Действующие прогнозы: {монета: [главный, остальные причины…]}. Вероятности НЕ складываю: причины одной монеты связаны."""
    now = now or time.time(); o = {}; ok_ = {k: trust(k)[0] for k in CAUSES}
    for f in L.get("log") or []:
        if ok_.get(f["code"]) and now < f["T"] and not f.get("отмена"): o.setdefault(f["c"], []).append(f)
    for v in o.values(): v.sort(key=lambda f: -f["p"])
    return o

def fund_words(f, x):
    if f["фандинг_24ч"] is None: return "не узнал"
    v = x["куда"] * f["фандинг_24ч"] * x["H"] / 24 * 100                        # плюс — платит тот, кто поставил бы на прогноз
    return f"около {v:.1f}% за весь срок" if v > 0.05 else f"наоборот, доплатит около {-v:.1f}%" if v < -0.05 else "почти ничего"

def risk(f):
    """Как часто такую монету выносило против прогноза на 28% за 72 ч (671 событие Кореи за год). Размах — проверено (AUC 0,62, t 4,6), разгон — гипотеза (t 3,3)."""
    if not CAUSES[f["code"]]["корея"] or not f.get("след"): return None
    q = f["след"].get("ход72"); return RISK[0] if q is None or q <= RISK_X else RISK[1]

def side(x):
    return "вверх — сильнее рынка" if x["куда"] > 0 else "вниз" if x["мера"] == "вниз" else "вниз — слабее рынка"

def answer(c, now=None, A=None):
    """Полный ответ по монете: сила, почему, куда, когда, вероятность, оплачено ли, что отменит."""
    now = now or time.time(); c = c.upper(); z = (L.get("size") or {}).get(c); A = (active(now) if A is None else A).get(c); px = (L.get("px") or {}).get(c)
    o = {"монета": c, "цена": px, "размах": None if not z else {f"{int(h)} ч": show(v) for h, v in z["r"].items()},
         "размах_что_значит": "на проверке цена через этот срок была внутри границы примерно в 8 случаях из 10 (за 7 дней у самых спокойных монет — в 7 из 10)",
         "коснётся_за_24ч": None if not z or z["up10"] is None else {"+10%": f"{z['up10']:.0%}", "−10%": f"{z['dn10']:.0%}", "важно": "это про силу, а не про сторону"}}
    tr = (mL("xtrend").get("state") or {}).get(c) or {}
    if tr.get("выше_средней") and (tr.get("доходность_30д_%") or 0) > 0: o["фон"] = "дневной тренд вверх — слабый фон: на истории рост был лишь в 52% случаев, стороны не даёт"
    X = sys.modules.get("xminute")
    try: mn = X.for_coin(c) if X else None
    except Exception: mn = None
    if mn: o["минута"] = mn["словами"]
    B = sys.modules.get("xbest")                                               # лучшая ситуация (взлёт без покупателей и другие): отдельная гипотеза со своим экзаменом
    try: bs = B.for_coin(c, now) if B else None
    except Exception: bs = None
    if bs: o["лучшая_ситуация"] = bs
    w = (L.get("alarm") or {}).get(c)
    if w: o["настораживает"] = f"цена стоит, а оборот часа в {w['vr']} раза выше обычного: резкий рывок в ближайшие сутки вероятнее обычного (на истории {'9,5' if w['vr'] >= 10 else '3'}% против 1,2%), сторона неизвестна"
    Y = sys.modules.get("xstory")                                              # история монеты: кто главный участник; своя сторона (против рынка) и свой счёт — в /story
    try: st = Y.tell(c, now) if Y else None
    except Exception: st = None
    if st and st.get("история") and not A: o["история"] = f"{st['кто']}. Чувство: {st['чувство']}. {st['вынужден']}. Куда: {st['куда']}" + (f", {st['вероятность']:.0%}" if st["вероятность"] else "")
    if not A:
        o["куда"] = "сторона неизвестна"; o["почему"] = "проверенной причины сейчас нет"
        sh = [f for f in L.get("log") or [] if f["c"] == c and now < f["T"] and not f.get("отмена") and f["code"] in CAUSES]
        if sh: o["почему"] += "; в тени пишется: " + ", ".join(CAUSES[f["code"]]["имя"] for f in sh)
        past = [f for f in L.get("log") or [] if f["c"] == c and f.get("отмена") and now < f["T"]]
        if past: o["отменено"] = f"{CAUSES[past[-1]['code']]['имя']}: {past[-1]['отмена']['почему']}"
        return o
    f = A[0]; x = CAUSES[f["code"]]
    o.update(куда=side(x), когда=f"до {lt(f['T'])} Мск", вероятность=f"{f['p']:.0%}", причина=x["имя"], почему=x["почему"], событие=f["что"],
             главный=f.get("главный"), статус=trust(f["code"])[1], случаев=f"{x['n']} ({x['k']} разных недель или объявлений)", обычный_ход=None if f["ход"] is None else f"{'−' if x['куда'] < 0 else '+'}{f['ход'] * 100:.1f}%", фандинг_заберёт=fund_words(f, x),
             прогноз_записан=f"{lt(f['t'])} Мск по цене {f['px']:g}" + (" — увидел поздно" if f["поздно"] else ""),
             с_тех_пор=None if not px else f"{(px / f['px'] - 1) * 100:+.1f}%", оплачено=f["оплачено"] + (f": {f['оплачено_почему']}" if f["оплачено_почему"] else ""),
             сверх_фандинга=None if x["сверх"] is None else f"{x['сверх']:.0%} — столько раз монета отстала от рынка больше, чем заплатил шорт. Знание почти всё уже в цене", осталось_на_истории=x["осталось"],
             риск=risk(f), отменит=x["отмена"], ещё_причины=[CAUSES[q["code"]]["имя"] for q in A[1:]], заметка=x["заметка"])
    return o

# ───────────── хранение и цикл ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'mind_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {}); L.setdefault("log", []); L["loaded"] = 1   # ключи размаха в памяти — числа, в базу size не пишу

def save():
    if not L.get("loaded"): return
    with LOCK: js = json.dumps({k: L[k] for k in ("log", "weak", "adj", "adj_d", "cover", "miss", "miss0", "alarm", "alarm_s", "bound", "day", "bh", "bh_t", "bev", "life") if k in L}, ensure_ascii=False)
    xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('mind_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def loop():
    time.sleep(200)
    while not L.get("loaded"):                                                # без прошлых записей не начинаю: иначе один прогноз запишется дважды
        try: load()
        except Exception as e: L["err"] = f"загрузка: {type(e).__name__}"; log.exception("xmind load"); time.sleep(60)
    while True:
        try:
            if step(): save()
            if time.time() - L.get("life_t", 0) >= 3600:
                L["life_t"] = time.time()                                       # раз в час; ошибка здесь прогнозов не касается
                if life_step(time.time()): save()
        except Exception as e:
            L["err"] = f"шаг: {type(e).__name__}"; log.exception("xmind step")
        time.sleep(EVERY)

# ───────────── страницы ─────────────
def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def line(f, PX):
    x = CAUSES[f["code"]]; p = PX.get(f["c"])
    return (f"{f['c']}: {side(x)}, до {lt(f['T'])}, вероятность {f['p']:.0%}" + (f", обычный ход {f['ход'] * 100:.1f}%" if f["ход"] is not None else "")
            + f". Причина: {x['имя']}" + (" + большой размах — главный сигнал" if f.get("главный") else "") + (f". Сверх фандинга — только {x['сверх']:.0%}" if x["сверх"] else "") + (f". Вход уже оплачен рынком" if f["оплачено"] == "оплачено" else "")
            + (f". С записи {(p / f['px'] - 1) * 100:+.1f}%" if p else "") + (" · увидел поздно" if f["поздно"] else ""))

def brief():
    if not ON: return "выключен (XMD_ON=0)"
    if not L.get("t"): return f"{VERSION}: первый расчёт через ~4 мин после запуска" + (f" · {L['err']}" if L.get("err") else "")
    now = time.time(); A = active(now); PX = L.get("px") or {}; Z = L.get("size") or {}
    F = sorted((v[0] for v in A.values()), key=lambda f: (f["оплачено"] == "оплачено", not f.get("главный"), -f["p"]))
    t = (f"🧠 НОВЫЙ МОЗГ · {VERSION}. Расчёт {lt(L['t'])} Мск. Монет: {len(Z)}. Сторона известна у {len(F)}, у остальных — «сторона неизвестна».\n"
         "Проверенных причин для РОСТА пока нет — все проверенные говорят «слабее рынка».\n")
    t += "\nКУДА (есть причина):\n" + ("\n".join("  " + line(f, PX) for f in F[:20]) or "  сейчас ни у одной монеты") + "\n"
    W = ahead(now)
    if W: t += "\nИЗВЕСТНО ЗАРАНЕЕ:\n" + "\n".join(f"  {w['c']}: с {lt(w['t'])} до {lt(w['T'])} Мск — последние сутки перед снятием с Binance" for w in W[:10]) + "\n"
    big = sorted((c for c in Z if c not in A), key=lambda c: -Z[c]["r"][24])[:8]
    t += "\nНАСКОЛЬКО СИЛЬНО (сторона неизвестна, самый большой размах за 24 ч): " + ", ".join(f"{c} {show(Z[c]['r'][24])}" for c in big) + "\n"
    al = sorted((L.get("alarm") or {}).items(), key=lambda x: -x[1]["vr"])[:10]
    if al: t += "\nНАСТОРАЖИВАЕТ (цена стоит, оборот вырос; сторона неизвестна, рывок на истории в 3 случаях из 100, при ×10 — почти в 10): " + ", ".join(f"{c} ×{a['vr']:.0f}" for c, a in al) + "\n"
    G = L.get("log") or []; q = [f for f in G if (f.get("факт") or {}).get("сбылось") is not None]
    t += f"\nСАМООБУЧЕНИЕ: записано до исхода {len(G)}, сверено {len(q)}" + (f", сбылось {sum(f['факт']['сбылось'] for f in q) / len(q):.0%} (обещал {sum(f['p'] for f in q) / len(q):.0%})" if q else "") + ".\n"
    for k in CAUSES: t += f"  {CAUSES[k]['имя']}: доверие {prob(k):.0%}, {trust(k)[1]}; деньги — {money(k)[0]}\n"
    cv = L.get("cover") or []
    if cv: t += f"  размах: внутри границы {sum(v['внутри'] for v in cv) / len(cv):.0%} за {len(cv)} дн (цель 80%), поправка ×{L.get('adj') or 1}\n"
    ms = missed()
    if ms["всего"]: t += f"  пропущенных взрывов {ms['всего']}, из них спокойных монет {ms['спокойных']}; оборот вырос втрое за час до — у {ms['оборот_вырос_втрое_за_час_до']} из {ms['из_них_измерено']} (обычно — {ms['обычно_такой_оборот']})\n"
    try:
        s_ = sys.modules["xcore"].paper_stats("ядро", key="сверх")
        if s_: t += f"  старый мозг рядом: {s_['n']} сделок, сверх рынка {s_['ср_%']:+.2f}%\n"
    except Exception:
        pass
    z_ = life()[1]
    if z_: t += "\nЛИСТИНГИ КОРЕИ, ЖИЗНЬ ПРОТИВ ПРАВИЛА: " + life_words(z_) + ". По каждой сделке — /mind/life\n"
    pz = puzzles(8)
    if pz: t += "\nЗАГАДКИ ДЛЯ КОМАНДЫ (все — /mind/puzzles):\n" + "\n".join(f"  {p.get('монета') or p['вид']}: {p['вопрос']}" for p in pz[:5]) + "\n"
    return t + (f"\nОшибка: {L['err']}" if L.get("err") else "")

CSS = """<style>:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:860px;margin:0 auto;padding:16px}h1{font-size:22px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 8px}
.c{border:1px solid #8885;border-radius:10px;padding:12px 14px;margin:10px 0}.c b{font-size:18px}.m{opacity:.75;font-size:14px}.p{float:right;font-size:20px;font-weight:700}table{border-collapse:collapse;width:100%}td,th{padding:6px 8px;border-bottom:1px solid #8883;text-align:left}
input{font:inherit;padding:8px;border-radius:8px;border:1px solid #8887;width:140px}button{font:inherit;padding:8px 14px;border-radius:8px;border:1px solid #8887}</style>"""

def esc(x):
    return html.escape(str(x), quote=True)

def card(o):
    d = [f"<b>{esc(o['монета'])}</b> — {esc(o['куда'])}"]
    if o.get("вероятность"):
        d[0] = f"<span class=p>{esc(o['вероятность'])}</span>" + d[0] + f", {esc(o['когда'])}" + (" · <b style='font-size:14px'>главный сигнал</b>" if o["главный"] else "")
        d += [f"<b class=m style='font-size:15px'>Почему:</b> {esc(o['причина'])}. {esc(o['почему'])}", f"<span class=m>{esc(o['событие'])}</span>" if o["событие"] else None,
              f"Обычный ход такой причины у монеты с таким размахом: {esc(o['обычный_ход'] or 'неизвестен')} к рынку. С момента записи: {esc(o['с_тех_пор'] or '—')}",
              f"Фандинг заберёт: {esc(o['фандинг_заберёт'])}",
              f"Оплачено ли уже рынком: {esc(o['оплачено'])}", f"После издержек и фандинга на истории: {esc(o['осталось_на_истории'])}", f"Сверх фандинга на истории: {esc(o['сверх_фандинга'])}" if o.get("сверх_фандинга") else None, f"Риск выноса: {esc(o['риск'])}" if o.get("риск") else None, f"Что отменит: {esc(o['отменит'])}",
              f"<span class=m>{esc(o['статус'])} · случаев {esc(o['случаев'])} · записан {esc(o['прогноз_записан'])}" + (f" · ещё причины: {esc(', '.join(o['ещё_причины']))}" if o["ещё_причины"] else "") + "</span>",
              f"<span class=m>{esc(o['заметка'])}</span>" if o["заметка"] else None]
    else:
        d += [esc(o["почему"]) + (f". Отменено: {esc(o['отменено'])}" if o.get("отменено") else "")]
    if o.get("история"): d.append(f"<b class=m style='font-size:15px'>История:</b> {esc(o['история'])}")
    if o.get("минута"): d.append(f"Когда: {esc(o['минута'])}")
    if o.get("настораживает"): d.append(f"Настораживает: {esc(o['настораживает'])}")
    if o.get("фон"): d.append(f"<span class=m>Фон: {esc(o['фон'])}</span>")
    if o["размах"]: d += ["Ожидаемый размах: " + ", ".join(f"{esc(v)} за {esc(k)}" for k, v in o["размах"].items())]
    return "<div class=c>" + "<br>".join(x for x in d if x) + "</div>"

@mm.app.route("/mind")
def mind_page():
    if not ok(): return "forbidden", 403
    from urllib.parse import parse_qs
    tok = (parse_qs(request.environ.get("QUERY_STRING", "")).get("t") or [""])[0]         # ключ так, как набран: основной в ссылки не подставляю
    c = (request.args.get("c") or "").upper().replace("_USDT", "")[:20]; now = time.time()
    with LOCK:
        A, Z = active(now), L.get("size") or {}
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Мозг</title>" + CSS + "<h1>Мозг: куда, почему, когда</h1>"
        b += f"<div class=m>Расчёт {lt(L['t'])} Мск · монет {len(Z)} · сторона известна у {len(A)}</div>" if L.get("t") else "<div class=m>Первый расчёт — через несколько минут после запуска</div>"
        b += f"<form style='margin:14px 0'><input type=hidden name=t value='{esc(tok)}'><input name=c placeholder='Монета, BTC' value='{esc(c)}'> <button>Показать</button></form>"
        if c: b += card(answer(c, now, A)) if c in Z or c in A else f"<div class=c>{esc(c)}: нет в расчёте (нет фьючерса на Gate, мало оборота или меньше 30 дней истории)</div>"
        F = sorted((v[0] for v in A.values()), key=lambda f: (f["оплачено"] == "оплачено", not f.get("главный"), -f["p"]))
        b += "<h2>Есть причина — видно, куда</h2>" + ("".join(card(answer(f["c"], now, A)) for f in F[:30]) or "<p>Сейчас ни у одной монеты. Это нормально: причины бывают не каждый день.</p>")
        W = ahead(now)
        if W: b += "<h2>Известно заранее</h2><table><tr><th>Монета<th>Начнётся (Мск)<th>Конец<th>Что</tr>" + "".join(f"<tr><td>{esc(w['c'])}<td>{lt(w['t'])}<td>{lt(w['T'])}<td>последние сутки перед снятием с Binance</tr>" for w in W[:20]) + "</table>"
        big = sorted((x for x in Z if x not in A), key=lambda x: -Z[x]["r"][24])[:15]
        b += "<h2>Сторона неизвестна — видно только силу</h2><p class=m>Граница, внутри которой цена на проверке оставалась примерно в 8 случаях из 10. Это не подсказка, куда.</p><table><tr><th>Монета<th>24 часа<th>3 дня<th>7 дней</tr>"
        b += "".join(f"<tr><td>{esc(x)}" + "".join(f"<td>{show(Z[x]['r'][h])}" for h in (24, 72, 168)) + "</tr>" for x in big) + "</table>"
        al = sorted((L.get("alarm") or {}).items(), key=lambda x: -x[1]["vr"])[:15]
        if al: b += "<h2>Настораживает</h2><p class=m>Цена стоит, а оборот часа вырос втрое и больше. На истории рывок ≥ 6% за час случался в следующие сутки в 3 случаях из 100 (обычно в 1), при обороте ×10 — почти в 10. Сторона неизвестна.</p><p>" + ", ".join(f"{esc(c)} ×{a['vr']:.0f}" for c, a in al) + "</p>"
        b += "<h2>Чему научился</h2><table><tr><th>Причина<th>Доверие<th>Состояние<th>В месяц<th>После издержек на истории<th>Путь к деньгам</tr>" + "".join(f"<tr><td>{esc(CAUSES[k]['имя'])}<td>{prob(k):.0%}<td>{esc(trust(k)[1])}<td>{esc(CAUSES[k]['вмес'] or '?')}<td>{esc(CAUSES[k]['осталось'])}<td>{esc(money(k)[0])}</tr>" for k in CAUSES) + "</table>"
        ls, ms = lessons(), missed()
        if ls: b += "<h2>Где ошибаюсь</h2><table><tr><th>Случаи<th>Сбылось<th>Обещал<th>Вывод</tr>" + "".join(f"<tr><td>{esc(k)} ({v['случаев']})<td>{v['сбылось']}<td>{v['обещал']}<td>{v['вывод']}</tr>" for k, v in ls.items()) + "</table>"
        if ms["всего"]: b += f"<p>Пропущенных взрывов: {ms['всего']}, из них спокойных монет {ms['спокойных']}. Оборот вырос втрое за час до рывка у {ms['оборот_вырос_втрое_за_час_до']} из {ms['из_них_измерено']}; обычно так бывает в {ms['обычно_такой_оборот']}.</p>"
        lv, lz = life()
        if lz: b += "<h2>Листинги Кореи: жизнь против правила</h2><p>" + esc(life_words(lz)) + "</p><table><tr><th>Монета<th>Вход<th>Держали, ч<th>Итог, $<th>Вживую<th>По правилу</tr>" + "".join(f"<tr><td>{esc(x['монета'])}<td>{lt(x['вход_t'])}<td>{x['часов']}<td>{esc(x['итог_$'])}<td>{x['жизнь_%']:+.1f}%<td>" + (f"{x['правило_%']:+.1f}%" if x['правило_%'] is not None else "нет цен") + "</tr>" for x in lv[-30:]) + "</table>"
        b += "<p class=m>Причин для роста, прошедших проверку, пока нет. Это исследование, а не совет торговать: вероятность 70% — это 3 промаха из 10.</p>"
        if L.get("err"): b += f"<p class=m>Ошибка: {esc(L['err'])}</p>"
    return b

@mm.app.route("/mind/brief")
def mind_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/mind/coin")
def mind_coin():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify(answer((request.args.get("c") or "BTC")[:20]))

@mm.app.route("/mind/puzzles")
def mind_puzzles():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"что_это": "промахи «мозга» как загадки для команды: спор → условия до расчёта → проверка → новая причина или журнал провалов", "загадки": puzzles()})

@mm.app.route("/mind/life")
def mind_life():
    if not ok(): return "forbidden", 403
    with LOCK: v, z = life(); return jsonify({"что_это": "живые шорты по листингам Кореи: чем кончились и чем кончилось бы правило «7 дней, стоп 28%». Проценты — движение цены от входа, фандинг отдельно (плюс — получили)", "свод": z, "сделки": v})

@mm.app.route("/mind/log")
def mind_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "причины": {k: dict(x, вероятность=round(prob(k), 3), состояние=trust(k)[1], деньги=money(k)) for k, x in CAUSES.items()}, "где_ошибаюсь": lessons(), "пропущенные_взрывы": missed(), "тихий_оборот": {"сейчас": L.get("alarm") or {}, "вживую_случаев_и_рывков": L.get("alarm_s") or [0, 0]},
                                   "размах_по_дням": (L.get("cover") or [])[-60:], "поправка_размаха": L.get("adj") or 1, "прогнозы": (L.get("log") or [])[-300:]})

if ON:
    threading.Thread(target=loop, daemon=True, name="xmind").start()
