# xreg.py — 🗺 КАРТА ПЕРЕВЕСА (16.12): реестр сигналов всех модулей, ночная охота за вынужденными участниками, размер
#   сделок по силе перевеса («было бы так», ничего не включает) и одна главная страница /map для владельца.
#   НИЧЕГО НЕ ТОРГУЕТ живыми деньгами. Тихая бумага — только для гипотез охоты, прошедших проверку (решение владельца 16.12).
#
#   Реестр: «если X → то Y», статус (доказан / кандидат / провален / описание), история (ожидание после комиссий, t, n),
#   живой счёт (сделки модуля: сколько, сколько в плюсе, средний итог) и сходится ли живое с историей.
#   Охота: каждую ночь GitHub (research/job_hunt.py по расписанию из main) пишет hunt/registry.json в ветку research-results;
#   здесь он читается раз в час. Гипотеза «✅ прошла» → свежие события (≤ 48 ч) → бумажная сделка по свечам xfree.
#   Размер «было бы так» (правила 16.12, включает только владелец): доказан и живое не хуже половины истории — риск 1% капитала
#   на сделку; доказан, живых < 20 — 0,5%; кандидат — 0,25%; бумага / провален — 0. После 20 живых со средним < 0 — вдвое
#   меньше; живой t ≤ −2 — обратно на бумагу. Дневной убыток ≤ 3% капитала. Шорты − лонги ≤ 150% капитала (при страхе < 15 — 100%).
#   v1.1 (16.12, решение владельца «постоянно»): СЛЕЖКА ЗА ОБЪЯВЛЕНИЯМИ OKX и Upbit каждые XRG_WATCH_S (180) с — те же правила
#   отбора, что в ночной охоте (classify/tickers ниже — копия job_hunt.py). Каждое событие копится вперёд; если его гипотеза
#   «✅ прошла» — бумажная сделка сразу, по тем же правилам, что на истории (вход — закрытие часа, начавшегося ≥ 1 ч после
#   объявления; выход через H). Ночью на GitHub — только тяжёлая проверка на истории.
#   v1.2 (17.12): история пампа и переплаты — по ТЕЙК-1 (14,5 мес, Upbit+Bithumb, с фандингом); слежка читает и Telegram-канал
#   объявлений Binance (F11 плечо/маржа, F12 снятие перпа); F09/F10 — гипотезы охоты на событиях F07 (ввод/вывод Upbit);
#   вопросы владельцу (OWNER_Q) — в «Мои решения» на /map и в сводке, пока он не ответит.
#   v1.6 (18.12, «да» владельца): (1) ОГРАНИЧЕНИЕ ПЕРЕКОСА — только правило 16.12 «при страхе/жадности ниже 15 новые шорты не
#   открываются, пока перекос (живые шорты − лонги) выше 100% капитала». short_block() вызывают xupbit (вход и добор), xshortlive,
#   xbdl, xrelay перед новым шортом. Открытые позиции не трогаются, размеры не меняются. Нет индекса или капитала — не блокирую
#   (как было). XRG_SKEW_ON=0 — выключить. (2) B-AIR — шорт токенов из раздач Binance (HODLer, Launchpool, Megadrop) 14 дн:
#   ПРОШЁЛ строгую проверку на истории (КАРТА-1 v2: поиск +27,4% сверх BTC, t 5,41, n 27; закрытые +27,3%, t 4,45, n 37; порог
#   t 4,01 на 815). Только тихая бумага по событиям слежки (Telegram Binance): вход — открытие часа ≥ 1 ч после поста, отметки
#   3 / 7 / 14 дн по свечам Gate, итог шорта после 0,4% и фандинга. Живое — только с «да» владельца. (3) КОРОТКИЙ СПИСОК вперёд
#   (до 10 сигналов, правила записаны 18.12 до данных; поправка только на список: t ≥ 2,81) — карточка на /map.
#   Страницы (?t=STATS_TOKEN или READ_TOKEN): /map (HTML, главная), /reg (JSON), /reg/brief (текст). XRG_ON=0 — выключить.
import os, sys, time, json, math, html, threading, logging, statistics, urllib.parse
import requests
from flask import request, jsonify, Response
import mm_scanner as mm
import xpaper

VERSION = "xreg v1.6 · 18.12"
ON = os.environ.get("XRG_ON", "1") == "1"
HUNT_URL = os.environ.get("XRG_HUNT_URL", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/hunt/registry.json")
DIR_URL = os.environ.get("XRG_DIR_URL", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/dir/registry.json")
MAP_URL = os.environ.get("XRG_MAP_URL", "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/m_sum/registry.json")
WATCH_S = int(os.environ.get("XRG_WATCH_S", "180"))
SKEW_ON = os.environ.get("XRG_SKEW_ON", "1") == "1"
SHORTLIST_FROM = 1797555600   # 18.12.2026 04:00 Мск — правила короткого списка записаны; вперёд считается только то, что после
SL_T = 2.81                   # Φ⁻¹(1 − 0,025/10): поправка только на 10 мест списка
SHORTLIST = [
    ("S1", "B-AIR: раздача Binance нового токена → шорт 14 дн", "доказан на истории; бумага — сверка живого с историей", "≥ 10 событий"),
    ("S2", "Портфель «моментум неделя»: лонг 10 лучших / шорт 10 худших за 7 дн, ребаланс пн", "подсмотр закрытой части (честно)", "≥ 12 недель"),
    ("S3", "Портфель «шорт лотерейных»: шорт 10 с макс. дневным ростом за 28 дн / лонг 10 спокойных", "подсмотр закрытой части (честно)", "≥ 12 недель"),
    ("S4", "Премия Coinbase ≥ +0,15% → лонг BTC/ETH/SOL 1 ч", "кандидат КАРТА-1 v2 (t 2,32)", "≥ 30 событий"),
    ("S5", "Базис квартального фьючерса Deribit (z ≥ 1 / ≤ −1) → BTC/ETH 7 дн", "кандидат КАРТА-1 v2 (t 2,06)", "≥ 30 недель-сигналов"),
    ("S6", "Паника ≥ 80 → шорт 24 ч (голос «паника» наоборот)", "живая копилка ядра t −4,9 (правило записано до проверки)", "≥ 30 случаев и 10 дней"),
    ("S7", "Фандинг ≥ 0,01%/8 ч → в сторону толпы 24 ч (голос «фандинг» наоборот)", "живая копилка ядра t −3,4", "≥ 30 случаев и 10 дней"),
    ("S8", "Компас (если на истории — кандидат; иначе место пустое)", "живой t 17,8 на ≤ 4 днях — не доказательство", "по итогу проверки на истории"),
    ("S9", "Совокупность слабых сигналов (если подтвердится на закрытых; иначе пусто)", "проверка 18.12", "по итогу"),
    ("S10", "Лучший режим (если подтвердится на закрытых; иначе пусто)", "проверка 18.12", "по итогу"),
]
HUNT_NAMES = {"F01": "OKX: делистинг спота", "F02": "OKX: делистинг фьючерса или свопа", "F03": "OKX: снижение плеча, маржи или залога",
              "F04": "OKX: раздача (Jumpstart, airdrop)", "F05": "Upbit: окончание торгов", "F06": "Upbit: метка предупреждения",
              "F07": "Upbit: приостановка ввода/вывода", "F08": "Upbit: новый листинг (контроль)",
              "F11": "Binance: снижение плеча / маржинальные уровни", "F12": "Binance: снятие перпа"}
ALIAS = {"F09": "F07", "F10": "F07"}                 # гипотезы охоты на событиях другой группы (обе стороны F07)
# Вопросы владельцу, на которые он ещё не ответил (убираю строку, когда ответ получен). Показываются первыми в «Мои решения».
IDLE_ASK_AFTER = 1798059600   # 24.12.2026 00:00 Мск: 17.12 владелец ответил «пока нет» на выключение модулей — неделю не спрашиваю
OWNER_Q = []   # 17.12 владелец ответил: шорты > 100% — нет; памп/переплата → доказано — да; стрелки без кандидатов — да; модули — пока нет
log = logging.getLogger("xreg")
L = {}
LOCK = threading.RLock()

def mod(n): return sys.modules.get(n)
def mL(n): return getattr(mod(n), "L", None) or {}
def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))

# ───────────── каталог сигналов (история — из журнала и research/README; живое — из модулей) ─────────────
# st: доказан / кандидат / провален / описание. hist: (ожидание после комиссий %, t, n) или None. live: ключ живого счёта.
CAT = [
    dict(id="K-LIST", mods=["xupbit"], если="Upbit или Bithumb объявили листинг монеты", то="шорт перпа Gate, 7 дн, стоп 28%",
         st="доказан", hist=(14.3, 4.2, 46), live="xupbit:listing", forced="корейская розница обязана купить на старте — перекупленность"),
    dict(id="B-DL", mods=["xbdl"], если="Binance объявил делистинг спота", то="шорт перпа Gate сразу, 4 ч",
         st="доказан", hist=(7.4, 4.9, 52), live="xbdl:dl", forced="держатели обязаны продать до даты"),
    dict(id="B-E24", mods=["xbdl"], если="до делистинга Binance осталось 24 ч", то="шорт до момента делистинга, стоп 25%",
         st="доказан", hist=(15.9, 6.2, 114), live="xbdl:e24", forced="последние продавцы перед закрытием"),
    dict(id="B-MT", mods=["xbdl"], если="Binance повесил тег мониторинга", то="шорт 4 ч, вход за минуты",
         st="доказан", hist=(1.85, 3.3, 79), live="xbdl:mt", forced="фонды и правила листинга вынуждают сокращать", note="слабеет, решает скорость"),
    dict(id="B-AIR", mods=["xreg"], если="Binance объявил раздачу нового токена (HODLer Airdrops, Launchpool, Megadrop)",
         то="шорт перпа Gate 14 дн, вход через ≥ 1 ч, без стопа на истории", st="доказан", hist=(25.7, 5.41, 27), live="xreg:air",
         forced="получатели бесплатных монет продают; малое обращение и будущая эмиссия",
         note="КАРТА-1 v2 (18.12): поиск 07.2023–07.2025 +27,4% сверх BTC (t 5,41, n 27), закрытые 07.2025–06.2026 +27,3% (t 4,45, n 37), "
              "80% в плюсе, медиана +31%, худшая −96% — нужен стоп. Только бумага до «да» владельца"),
    dict(id="TR50", mods=["xtrend"], если="крупная монета выше средней 50 дн и выросла за 30 дн", то="лонг, пока условие держится",
         st="доказан", hist=None, live="xtrend", note="на истории лучше «держать» по просадке; торгуется только на бумаге"),
    dict(id="K-PUMP", mods=["xupbit"], если="корейский памп (оборот ×5, цена +3% за час)", то="шорт перпа Gate 72 ч, стоп 20%, без тейка",
         st="доказан", hist=(5.1, 5.4, 545), live="xupbit:pump",
         note="ТЕЙК-1 (17.12): 14,5 мес, Upbit+Bithumb, с фандингом; последние 40% — +6,0% (t 3,2); любой тейк хуже. Доказано («да» владельца 17.12)"),
    dict(id="K-PREM", mods=["xupbit"], если="в Корее монета дороже мира на ≥ 2% сверх медианы", то="шорт перпа Gate 24 ч, стоп 15%, без тейка",
         st="доказан", hist=(1.9, 5.9, 1562), live="xupbit:prem",
         note="ТЕЙК-1 (17.12): 14,5 мес; последние 40% — +1,6% (t 2,5), со входом через час +2,0% (t 3,4); любой тейк хуже. Доказано («да» владельца 17.12)"),
    dict(id="K-FLAG", mods=["xupbit", "xlab"], если="Upbit повесил метку предупреждения", то="шорт",
         st="кандидат", hist=None, live="xupbit:flag", note="лаборатория нашла сама (3 из 79 проверок), закрытая часть — ждёт отметок"),
    dict(id="K-ANN", mods=["xann"], если="анонс листинга Upbit (до старта торгов)", то="лонг перпа Gate до старта",
         st="кандидат", hist=(23.3, 3.3, 23), live="brief:xann", note="n мало, вход за 2 ч возможен не всегда"),
    dict(id="RELAY", mods=["xrelay"], если="корейская сессия закрылась", то="шорт в американскую сессию",
         st="кандидат", hist=(1.17, None, 64), live="brief:xrelay", note="на день, ДИ +0,10…+2,24%"),
    dict(id="YOUNG", mods=["xyoung"], если="молодой листинг на Gate", то="шорт", st="кандидат", hist=None, live="brief:xyoung"),
    dict(id="CG", mods=["xbase", "xcore"], если="монета вошла в топ-15 трендов CoinGecko", то="лонг 7 дн без стопа",
         st="кандидат", hist=(9.5, None, None), live="xcore:cg", note="старые данные; на новых — копим 30 сделок"),
    dict(id="CORE", mods=["xcore", "xchart", "xcompass", "xfree", "xpsy", "xwarn", "xnews", "xregime", "xmodel", "xscen"],
         если="сумма голосов всех модулей ≥ 0,5 и есть проверенная опора", то="лонг/шорт 24 ч по стрелке",
         st="кандидат", hist=None, live="xcore:core", note="главная проверка — сверх рынка"),
    dict(id="KDL", mods=["xdelist"], если="делистинг в Корее", то="шорт перпа Gate", st="кандидат", hist=None, live="brief:xdelist",
         forced="корейские держатели обязаны продать"),
    dict(id="OKX-DL", mods=["xbdl"], если="OKX объявил делистинг", то="шорт 24 ч", st="кандидат", hist=(4.3, None, 8), live="xbdl:okx",
         note="8 событий, выбрано после просмотра — копим вперёд; ночная охота проверит историю (F01)"),
    dict(id="KWAL", mods=["xkwallet", "xfer"], если="на Bithumb закрыли ввод/вывод монеты", то="переплата растёт (описание)",
         st="кандидат", hist=None, live="brief:xkwallet", note="7–9 событий по типам, не доказано"),
    dict(id="M1", mods=["xearly"], если="склонная к пампам монета + горячий рынок + разгон часа", то="лонг, тейк 10%, стоп 7%",
         st="кандидат", hist=(0.93, None, 174), live="brief:xearly"),
    dict(id="WHERE", mods=["xfree", "xwarn"], если="модель/раннее обнаружение дали сигнал", то="монета скоро сильно двинется (куда — неизвестно)",
         st="описание", hist=None, live="brief:xwarn", note="надёжно «где», не «куда»; торговать нельзя"),
    dict(id="MACRO", mods=["xmacro", "xnews"], если="ФРС / CPI / NFP", то="размах первого часа ×2–2,6 (направление случайно)",
         st="описание", hist=None, live="brief:xmacro"),
    dict(id="OKNO", mods=["xshortlive", "xshortp", "xitog"], если="автошорт «окно»", то="шорт, тейк 2% / стоп 7%",
         st="провален", hist=(0.88, None, 44), live="xshortlive:окно", note="доход — схема и падающий рынок; случайные монеты не хуже. С 16.12 только бумага"),
    dict(id="CROWD", mods=["xpsy", "xcrowd"], если="толпа перегружена / страх-жадность / ПС-флаги", то="разворот",
         st="провален", hist=None, live=None, note="после исправления заглядывания перевеса нет; один кандидат С1в t 2,5"),
    dict(id="COMPASS", mods=["xcompass"], если="компас: перекос вероятностей", то="направление 24 ч", st="провален", hist=None, live=None,
         note="навык +2,5% к простой догадке — почти монетка"),
    dict(id="FAIL-OLD", mods=["xcarry", "xrcarry", "xprem", "xfscalp", "xkrlag", "xk1", "xokxl", "xbook", "xflow"],
         если="фандинг-керри, премия перпа, скальп фандинга, догонялка Кореи, стакан, потоки", то="разное",
         st="провален", hist=None, live=None, note="H1–H7 и др. в журнале; модули копят бумагу или описание"),
]
INFRA = {"xpaper", "xexec_api", "xbal", "xhedge", "xhealth", "xsys", "xdaily", "xitog", "xlab", "xbase", "xreg", "xchart", "xdata",
         "xregime", "xscen", "xfer"}

# ───────────── живой счёт ─────────────
def _kr(kind):
    d = [x for x in mL("xupbit").get("done") or [] if x.get("kind") == kind and x.get("exit") and x.get("px")]
    live = [x for x in d if x.get("mode") == "live"]
    xs = live or d
    if not xs: return None
    r = [(x["px"] - x["exit"]) / x["px"] - 0.004 for x in xs]
    return {"режим": "живой" if live else "бумага", "n": len(xs), "в_плюсе_%": round(100 * sum(v > 0 for v in r) / len(r)),
            "ср_%": round(100 * statistics.mean(r), 2), "$": round(sum(float(x.get("pnl") or 0) for x in live), 2) if live else None}

def _bdl(src):
    B = mL("xbdl")
    if src == "e24":
        xs = [x["итог"] for x in B.get("e24") or [] if x.get("итог") is not None]
    elif src == "okx":
        xs = [(x.get("m") or {}).get("24ч") for x in (B.get("done") or []) + (B.get("open") or []) if x.get("src") == "okx"]
        xs = [x for x in xs if x is not None]
    else:
        s = None if src == "dl" else src
        xs = [x["итог"] for x in (B.get("done") or []) + (B.get("open") or []) if x.get("src") == s and x.get("итог") is not None]
    live = any(x.get("live_n") for x in B.get("done") or [] if x.get("src") is None) if src == "dl" else False
    if not xs: return None
    return {"режим": "живой" if live else "бумага", "n": len(xs), "в_плюсе_%": round(100 * sum(v > 0 for v in xs) / len(xs)),
            "ср_%": round(100 * statistics.mean(xs), 2)}

def live_of(key):
    try:
        if not key: return None
        if key.startswith("xupbit:"): return _kr(key.split(":")[1])
        if key.startswith("xbdl:"): return _bdl(key.split(":")[1])
        if key.startswith("xshortlive:"):
            k = key.split(":")[1]; d = [x for x in mL("xshortlive").get("done") or [] if x.get("kind") == k and x.get("pnl") is not None]
            if not d: return None
            pn = [float(x["pnl"]) for x in d[-60:]]
            return {"режим": "последние", "n": len(pn), "в_плюсе_%": round(100 * sum(v > 0 for v in pn) / len(pn)), "$": round(sum(pn), 2)}
        if key == "xreg:air":
            d = [p for p in L.get("air") or [] if p.get("итог_14д") is not None]
            if not d: return None
            r = [p["итог_14д"] for p in d]
            return {"режим": "бумага", "n": len(r), "в_плюсе_%": round(100 * sum(v > 0 for v in r) / len(r)), "ср_%": round(100 * statistics.mean(r), 2)}
        if key == "xtrend":
            d = [x for x in mL("xtrend").get("done") or [] if x.get("exit") and x.get("px")]
            if not d: return None
            r = [x["exit"] / x["px"] - 1 - 0.004 for x in d]
            return {"режим": "бумага", "n": len(r), "в_плюсе_%": round(100 * sum(v > 0 for v in r) / len(r)), "ср_%": round(100 * statistics.mean(r), 2)}
        if key.startswith("xcore:"):
            X = mod("xcore")
            if not X: return None
            s = X.paper_stats("ядро", key="сверх") if key == "xcore:core" else X.paper_stats("cg_лонг")
            if not s: return None
            return {"режим": "бумага", "n": s["n"], "в_плюсе_%": s["в_плюсе_%"], "ср_%": s["ср_%"],
                    "мера": "сверх рынка" if key == "xcore:core" else "итог"}
        if key.startswith("brief:"):
            m = mod(key[6:])
            if not m or not hasattr(m, "brief"): return {"текст": "модуль не загружен"}
            t = m.brief(); return {"текст": (str(t).splitlines() or [""])[0][:160]}
    except Exception as e:
        return {"текст": f"нет данных ({str(e)[:60]})"}
    return None

def agree(sig, lv):
    """Сходится ли живое с историей: нужно ≥ 10 сделок и известное ожидание истории."""
    if not lv or "ср_%" not in lv or not sig.get("hist") or sig["hist"][0] is None: return "—"
    if lv["n"] < 10: return f"рано ({lv['n']} из 10 сделок)"
    h = sig["hist"][0]
    if lv["ср_%"] >= h / 2: return "✅ сходится"
    if lv["ср_%"] > 0: return "🟡 в плюсе, но слабее истории"
    return "🔴 живое в минусе при плюсе на истории"

# ───────────── охота (результат ночной проверки GitHub) ─────────────
def hunt_fetch(now):
    if now - L.get("hunt_try", 0) < 3600: return
    L["hunt_try"] = int(now)
    try:
        r = requests.get(HUNT_URL, timeout=20)
        if r.status_code == 404:
            L["hunt_err"] = "первая ночная охота ещё не прошла"; return
        d = r.json()
        if d.get("t") != (L.get("hunt") or {}).get("t"):
            L["hunt"] = {k: v for k, v in d.items() if k != "журнал"}
            for h in L["hunt"].get("гипотезы") or []: h.pop("события", None)
        L["hunt_err"] = None
    except Exception as e:
        L["hunt_err"] = f"не прочитал итог охоты: {str(e)[:80]}"

def dir_fetch(now):
    """(v1.4) Итог ночного поиска направления (research/job_dir.py): КУДА-1, гипотезы D01–D30, перебор пар."""
    if now - L.get("dir_try", 0) < 3600: return
    L["dir_try"] = int(now)
    try:
        r = requests.get(DIR_URL, timeout=20)
        if r.status_code == 404:
            L["dir_err"] = "первый ночной поиск направления ещё не прошёл"; return
        d = r.json()
        L["dir"] = {k: v for k, v in d.items() if k != "журнал"}; L["dir_err"] = None
    except Exception as e:
        L["dir_err"] = f"не прочитал итог поиска направления: {str(e)[:80]}"

def map_fetch(now):
    """(v1.5) Итог проверки карты поиска (18 направлений, research/job_m_sum.py) — раз в час."""
    if now - L.get("map_try", 0) < 3600: return
    L["map_try"] = int(now)
    try:
        r = requests.get(MAP_URL, timeout=20)
        if r.status_code == 404:
            L["map_err"] = "проверка карты поиска ещё не опубликована"; return
        d = r.json()
        L["mapr"] = {"t": d.get("t"), "порог_t": d.get("порог_t"), "проверок_всего": d.get("проверок_всего"), "направления": d.get("направления"),
                     "проверки": [{k: x.get(k) for k in ("id", "№", "название", "сторона", "вердикт", "поиск", "закрытые", "флаг")} for x in d.get("проверки") or []]}
        L["map_err"] = None
    except Exception as e:
        L["map_err"] = f"не прочитал итог карты: {str(e)[:80]}"

def map_text(now=None):
    """Строки «карта поиска: что прошло, кандидаты, провалы, копит данные»."""
    d = L.get("mapr") or {}
    if not d: return [L.get("map_err") or "проверка карты поиска ещё не запускалась"]
    by = d.get("направления") or {}
    grp = {}
    for n, b in sorted(by.items(), key=lambda kv: int(kv[0])): grp.setdefault(b.get("итог"), []).append(f"№{n} {b.get('название')}")
    out = [f"Карта поиска (18 направлений), проверка {lt(d['t'])}: порог t {d.get('порог_t')} на {d.get('проверок_всего')} проверок."]
    for k in ("прошло", "ждёт закрытых", "кандидат", "провалено", "копит данные", "уже было", "не проверено", "ошибка"):
        if grp.get(k): out.append(f"{k.capitalize()}: " + "; ".join(grp[k]))
    fl = [x["id"] for x in d.get("проверки") or [] if x.get("флаг")]
    if fl: out.append("⚠️ Перепроверить вручную (слишком хорошо/плохо): " + ", ".join(fl))
    return out

def shortlist_text(now=None):
    """Короткий список вперёд (18.12): правила зафиксированы до данных; поправка только на 10 мест (t ≥ 2,81)."""
    out = [f"Короткий список вперёд (записан {lt(SHORTLIST_FROM)}; поправка только на список — t ≥ {SL_T}; считается только то, что после записи):"]
    X = mod("xcore")
    for sid, what, why, need in SHORTLIST:
        st = ""
        if sid == "S1": st = air_text(now)
        elif sid in ("S6", "S7") and X:
            v = X.vote_stat("паника_обр" if sid == "S6" else "фандинг_обр", 24)
            st = (f"вперёд: n {v['n']}, дней {v['дней']}, сверх рынка {v['сверх_рынка_%']:+.2f}%, t по дням {v['t_по_дням']}" if v else "вперёд: созревших случаев ещё нет")
        elif sid in ("S2", "S3", "S4", "S5"): st = "считается по истории после 18.12 (первая оценка ≈ 15.01)"
        out.append(f"{sid}. {what} — {why}; нужно {need}. {st}")
    return out

def dir_text(now=None):
    """Строки «что нового о направлении» для сводки и /map."""
    now = now or time.time(); d = L.get("dir") or {}
    if not d: return [L.get("dir_err") or "поиск направления ещё не запускался"]
    rp = d.get("отчёт") or {}
    out = [f"Ночной поиск направления {lt(d['t'])}: проверено гипотез {len(d.get('проверено_этой_ночью') or [])} "
           f"(осталось в каталоге {d.get('осталось_в_каталоге')}), пар перебора {((d.get('перебор') or {}).get('пар'))}, "
           f"сильных ходов в КУДА-1 {((d.get('куда') or {}).get('эпизодов'))}; порог t {d.get('порог_t')} на {d.get('проверок_всего')} проверок"
           + ("" if now - d.get("t", 0) <= 30 * 3600 else " — ⚠️ старше суток")]
    passed = rp.get("прошли") or []; kp = rp.get("куда_прошли") or []
    out.append("✅ Прошли проверку: " + "; ".join(passed + [f"КУДА-1: {x}" for x in kp]) if (passed or kp) else "Новых доказанных предсказателей направления нет.")
    if rp.get("кандидаты"): out.append("Кандидаты (сильнее случайности, но ниже порога — копим вперёд): " + ", ".join(rp["кандидаты"][:8]))
    kd = [x for x in (d.get("куда") or {}).get("признаки") or []][:3]
    if kd: out.append("КУДА-1, сильнее всего отличают «вверх» от «вниз» на поиске: " + "; ".join(
        f"{x['признак']} (z {x['поиск_z']}, закрытые {x['закрытые_z']})" for x in kd))
    return out

def path(c, t0, H):
    X = mod("xcore")
    return X.path(c, t0, H) if X else None

def hunt_paper(now):
    """События гипотез, прошедших проверку (слежка каждые 3 мин + свежие из ночного итога) → бумажная сделка по правилам
    истории: вход — закрытие часа, начавшегося ≥ 1 ч после объявления (= открытие следующего часа), выход через H часов."""
    P = L.setdefault("paper", []); PS = passed()
    evs = [{"h": e["h"], "c": e["c"], "t": e["t"], "title": e.get("title", "")} for e in L.get("events") or []]
    for h in (L.get("hunt") or {}).get("гипотезы") or []:
        evs += [{"h": h["id"], "c": e["c"], "t": int(e["t"]), "title": e.get("title", "")} for e in h.get("свежие") or []]
    for e0_ in sorted(evs, key=lambda x: x["t"]):
      for hid in [e0_["h"]] + [a for a, b in ALIAS.items() if b == e0_["h"]]:
        e = dict(e0_, h=hid)
        if e["h"] not in PS: continue
        hs, side, _ = PS[e["h"]]
        for H in hs:
            pid = f"{e['h']}/{H}"
            if any(p["id"] == pid and p["c"] == e["c"] and abs(p["ev_t"] - e["t"]) < 7 * 86400 for p in P): continue
            e0 = (int(e["t"]) + 3600) // 3600 * 3600
            P.append({"id": pid, "c": e["c"], "ev_t": int(e["t"]), "t0": e0 + 3600, "H": int(H), "side": side,
                      "title": e.get("title", "")[:80], "открыта": int(now)})
    for p in P:
        if "итог" in p or now < p["t0"] + p["H"] * 3600 + 600: continue
        pp = path(p["c"], p["t0"], p["H"])
        if pp and pp[0][0] > 0: p["итог"] = round(p["side"] * (pp[-1][3] / pp[0][0] - 1) - 0.004, 4)
        elif now - p["t0"] > p["H"] * 3600 + 4 * 86400: p["итог"] = None; p["why"] = "нет свечей в кеше"
    L["paper"] = P[-500:]

# ───────────── слежка за объявлениями (каждые 3 мин) ─────────────
import re
STOP = {"OKX", "USDT", "USD", "USDC", "SPOT", "API", "UTC", "KRW", "NFT", "DEX", "CEX", "AND", "THE", "FOR", "ETF", "VIP", "P2P",
        "WEB", "APP", "EU", "US", "UK", "OTC", "TRY", "EUR", "BRL", "AED", "SGD", "AUD"}

def classify(src, at, title):
    """Копия job_hunt.classify (16.12) — правила отбора не менять без новой предрегистрации."""
    T = title.lower()
    if src == "okx":
        if "delist" in at or "delist" in T:
            return "F02" if re.search(r"perpetual|futures|swap|expiry", T) else ("F01" if not re.search(r"margin|convert|earn|loan", T) else None)
        if ("trading-update" in at or "adjust" in T) and re.search(r"leverage|tier|margin|collateral|position limit", T) \
                and re.search(r"adjust|reduc|lower|decreas|updat|change", T):
            return "F03"
        if "jumpstart" in at or re.search(r"airdrop|jumpstart|distribut", T):
            return "F04"
        return None
    if src == "binance":
        if re.search(r"leverage", T) and re.search(r"tier|margin", T) and re.search(r"updat|adjust|reduc|lower|decreas", T):
            return "F11"
        if "delist" in T and "perpetual" in T: return "F12"
        return None
    if "거래지원 종료" in title: return "F05"
    if "유의 종목" in title and "해제" not in title and "지정" in title: return "F06"
    if "입출금" in title and "중단" in title: return "F07"
    if "신규 거래지원" in title and "KRW" in title: return "F08"
    return None

def tickers(src, title, gc):
    if src == "upbit": c = re.findall(r"\(([A-Z0-9]{2,12})\)", title)
    elif src == "binance": c = [x[:-4] for x in re.findall(r"(?<![A-Za-z0-9])([A-Z0-9]{2,15}USDT)(?![A-Za-z0-9])", title)]
    else: c = re.findall(r"(?<![A-Za-z0-9])([A-Z][A-Z0-9]{1,11})(?![A-Za-z0-9])", title)
    out = []
    for x in c:
        x = x.replace("USDT", "") if x.endswith("USDT") and len(x) > 5 else x
        if x in STOP or x not in gc or x in out: continue
        out.append(x)
    return out

def gate_contracts(now):
    if now - L.get("gc_t", 0) > 6 * 3600 or not L.get("gc"):
        try:
            d = requests.get("https://api.gateio.ws/api/v4/futures/usdt/contracts", timeout=20).json()
            gc = sorted({x["name"][:-5] for x in d if x.get("name", "").endswith("_USDT")})
            if len(gc) > 100: L["gc"], L["gc_t"] = gc, int(now)
        except Exception as e:
            L["watch_err"] = f"список перпов Gate: {str(e)[:60]}"
    return set(L.get("gc") or [])

def ann_okx():
    out = []
    types = L.get("okx_types")
    if not types:
        d = requests.get("https://www.okx.com/api/v5/support/announcement-types", timeout=15).json()
        types = [x["annType"] for x in d.get("data") or [] if re.search(r"delist|trading-update|jumpstart|airdrop", x.get("annType", ""))]
        L["okx_types"] = types
    for at in types:
        d = requests.get("https://www.okx.com/api/v5/support/announcements", params={"annType": at, "page": 1}, timeout=15).json()
        for x in ((d.get("data") or [{}])[0].get("details") or []):
            out.append(("okx", int(x.get("pTime") or 0) / 1000, at, x.get("title") or ""))
        time.sleep(0.3)
    return out

def ann_upbit():
    """(16.12) API объявлений Upbit закрыт для сервера защитой (не JSON) — беру тот же путь, что xdelist: API, а если закрыт —
    официальный Telegram-канал Upbit (t.me/s/upbit_news). Время — время поста."""
    D = mod("xdelist")
    if D is None or not hasattr(D, "fetch"): raise RuntimeError("xdelist не загружен — читать Upbit нечем")
    items, st = D.fetch()
    if items is None: raise RuntimeError(f"Upbit: {st}")
    L["upbit_via"] = st
    out = []
    for x in items:
        t = D.ts_of(x)
        if t: out.append(("upbit", t, "upbit", x.get("title") or ""))
    return out

def ann_binance():
    """Telegram-канал объявлений Binance (первая страница) — F11 плечо/маржа фьючерса, F12 снятие перпа."""
    r = requests.get("https://t.me/s/binance_announcements", timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    if r.status_code != 200: raise RuntimeError(f"Telegram {r.status_code}")
    out = []
    for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
        txt = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
        tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
        if not (txt and tm): continue
        import datetime as _dt
        t = _dt.datetime.fromisoformat(tm.group(1).replace("Z", "+00:00")).timestamp()
        body = re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", txt.group(1))).replace("&amp;", "&")
        out.append(("binance", t, "binance", body[:1500]))
    return out

# ───────────── B-AIR: раздачи Binance (бумага) ─────────────
GATE = "https://api.gateio.ws/api/v4"

def air_kind(body):
    """Тот же отбор, что в research/job_m_air.py (КАРТА-1)."""
    T = body[:400].lower()
    if not re.search(r"introduc|will list|will launch|launches|is live", T): return None
    if re.search(r"result|complet|conclud|ended|distribution of|reminder", T): return None
    if "hodler airdrop" in T: return "HODLer"
    if "launchpool" in T: return "Launchpool"
    if "megadrop" in T: return "Megadrop"
    return None

def air_ticker(body, gc):
    for x in re.findall(r"\(([A-Z0-9]{2,12})\)", body[:600]):
        if x in gc and x not in STOP: return x
    return None

def gate_open_at(c, t):
    """Открытие часовой свечи перпа Gate, начавшейся в t (или None)."""
    r = requests.get(f"{GATE}/futures/usdt/candlesticks", params={"contract": f"{c}_USDT", "interval": "1h", "from": t, "to": t}, timeout=15)
    d = r.json() if r.status_code == 200 else []
    return float(d[0]["o"]) if d and isinstance(d[0], dict) and int(d[0]["t"]) == t and float(d[0]["o"]) > 0 else None

def gate_funding(c, a, b):
    r = requests.get(f"{GATE}/futures/usdt/funding_rate", params={"contract": f"{c}_USDT", "limit": 1000, "from": a, "to": b}, timeout=15)
    d = r.json() if r.status_code == 200 else []
    return sum(float(x["r"]) for x in d if isinstance(x, dict) and a < int(x["t"]) <= b)

def air_add(src, t, body, gc, now):
    if src != "binance": return
    k = air_kind(body)
    if not k: return
    c = air_ticker(body, gc)
    A = L.setdefault("air", [])
    if not c or any(p["c"] == c for p in A): return
    t0 = -(-(int(t) + 3600) // 3600) * 3600
    A.append({"c": c, "тип": k, "ev_t": int(t), "t0": t0, "заметка": body[:100].replace("\n", " "), "seen": int(now)})
    L["air"] = A[-300:]

def air_step(now):
    """Бумага B-AIR: цена входа — открытие часа t0; отметки 3/7/14 дн; итог шорта после 0,4% и фандинга (шорт получает плюсовой)."""
    for p in L.get("air") or []:
        if "px0" not in p:
            if now < p["t0"] + 600: continue
            try: p["px0"] = gate_open_at(p["c"], p["t0"])
            except Exception: p["px0"] = None
            if p["px0"] is None and now - p["t0"] > 3 * 86400: p["px0"] = 0      # перпа нет — событие не торгуется
            continue
        if not p["px0"]: continue
        for D in (3, 7, 14):
            key = f"итог_{D}д"
            if key in p or now < p["t0"] + D * 86400 + 600: continue
            try:
                x = gate_open_at(p["c"], p["t0"] + D * 86400)
                if x is None: continue
                fu = gate_funding(p["c"], p["t0"], p["t0"] + D * 86400)
                p[key] = round(-(x / p["px0"] - 1) - 0.004 + fu, 4)
            except Exception:
                pass

def air_text(now=None):
    now = now or time.time(); A = L.get("air") or []
    if not A: return "B-AIR (раздачи Binance → шорт 14 дн, доказан на истории): новых раздач после запуска слежки ещё не было — бумага ждёт."
    done = [p["итог_14д"] for p in A if p.get("итог_14д") is not None]
    op = [p for p in A if p.get("px0") and p.get("итог_14д") is None]
    s = f"B-AIR бумага: событий {len(A)}, открыто {len(op)}" + (f" ({', '.join(p['c'] for p in op[:6])})" if op else "")
    if done: s += f", закрыто {len(done)}: в плюсе {sum(v > 0 for v in done)}, ср {100 * statistics.mean(done):+.1f}% (история +25,7%)"
    return s + ". Живое — только с вашего «да»."

def watch(now):
    """Раз в WATCH_S: новые объявления → события гипотез охоты (копятся вперёд) → бумага, если гипотеза прошла проверку."""
    if now - L.get("watch_t", 0) < WATCH_S: return
    L["watch_t"] = int(now)
    gc = gate_contracts(now)
    if not gc: return
    got, errs = [], []
    for name, fn in (("okx", ann_okx), ("upbit", ann_upbit), ("binance", ann_binance)):
        try: got += fn(); L.setdefault("watch_ok", {})[name] = int(now)
        except Exception as e: errs.append(f"{name}: {str(e)[:60]}")
    L["watch_err"] = "; ".join(errs) or None
    E = L.setdefault("events", []); last = {(e["h"], e["c"]): e["t"] for e in E}
    first = not L.get("watch_init")
    for src, t, at, title in sorted(got, key=lambda x: x[1]):
        if now - t <= 3 * 86400:
            try: air_add(src, t, title, gc, now)            # (v1.6) B-AIR: раздачи Binance → бумага
            except Exception as e: L["air_err"] = str(e)[:100]
        h = classify(src, at, title)
        if not h or now - t > 7 * 86400: continue
        for c in tickers(src, title, gc):
            if t - last.get((h, c), -1e18) < 7 * 86400: continue
            last[(h, c)] = t
            E.append({"h": h, "c": c, "t": int(t), "seen": int(now), "src": src, "title": title[:120], "до_нас_мин": round((now - t) / 60, 1),
                      "первый_опрос": first})
    L["watch_init"] = 1
    L["events"] = E[-500:]

def passed():
    """{id гипотезы: [горизонты в часах с вердиктом ✅]} — из последнего итога ночной проверки."""
    out = {}
    for h in (L.get("hunt") or {}).get("гипотезы") or []:
        hs = [int(k) for k, v in (h.get("вердикты") or {}).items() if str(v).startswith("✅")]
        if hs: out[h["id"]] = (hs, h.get("сторона", -1), h.get("если"))
    return out

# ───────────── размер «было бы так» ─────────────
def risk_pct(sig, lv):
    """Риск на сделку, % капитала, по правилам 16.12 («было бы так»)."""
    st = sig["st"]; live = bool(lv and lv.get("режим") == "живой")
    if st == "кандидат": return 0.25 if live else 0.0
    if st != "доказан": return 0.0
    n, m = (lv.get("n", 0), lv.get("ср_%")) if live else (0, None)
    if n < 20: return 0.5
    h = (sig.get("hist") or (None,))[0]
    base = 1.0 if (m is not None and h is not None and m >= h / 2) else 0.5
    return base / 2 if (m is not None and m < 0) else base

def capital():
    try: return float(mL("xdaily").get("cap") or 0) or None
    except Exception: return None

def exposure():
    sh = lo = 0.0
    for n in ("xupbit", "xshortlive"):
        for p in (mL(n).get("pos") or {}).values():
            if p.get("mode") == "live":
                sh += float(p.get("n") or 0) * float(p.get("cs") or 0) * float(p.get("px") or 0)
    for p in mL("xbdl").get("open") or []:                    # (v1.6) живые шорты делистингов Binance
        if p.get("live_n") and "итог" not in p:
            sh += float(p["live_n"]) * float(p.get("cs") or 0) * float(p.get("px") or 0)
    for x in mL("xrelay").get("live") or []:                  # (v1.6) эстафета KRX: лонги и шорты
        v = float(x.get("n") or 0) * float(x.get("cs") or 0) * float(x.get("px") or 0)
        if (x.get("side") or 0) < 0: sh += v
        else: lo += v
    return sh, lo

def fng_now():
    try:
        v = ((getattr(mod("xbase"), "ST", {}) or {}).get("fng") or {}).get("v")
        if v is not None: return int(v)
    except Exception: pass
    try: return ((mL("xpsy").get("world") or [{}])[-1]).get("fng")
    except Exception: return None

def short_block(now=None):
    """(v1.6, «да» владельца 18.12) Правило 16.12: при страхе/жадности < 15 новые шорты не открываются, пока перекос
    (живые шорты − лонги) > 100% капитала. → текст причины или None. Нет индекса или капитала — None (не блокирую, как было)."""
    if not SKEW_ON: return None
    try:
        fng = fng_now(); cap = capital(); sh, lo = exposure()
    except Exception as e:
        L["skew_err"] = str(e)[:100]; return None
    L["skew_last"] = {"t": int(now or time.time()), "fng": fng, "cap": cap, "sh": round(sh), "lo": round(lo)}
    if fng is None or not cap: return None
    if fng < 15 and sh - lo > cap:
        L["skew_blocks"] = (L.get("skew_blocks") or [])[-49:] + [int(now or time.time())]
        return (f"ограничение перекоса: шорты − лонги ${sh - lo:.0f} = {100 * (sh - lo) / cap:.0f}% капитала > 100% при страхе/жадности {fng} < 15 "
                "— новые шорты не открываю (правило 16.12, «да» владельца 18.12); открытые не трогаю")
    return None

def skew_text(now=None):
    now = now or time.time(); s = L.get("skew_last") or {}
    if not SKEW_ON: return "Ограничение перекоса: выключено (XRG_SKEW_ON=0)."
    fng = fng_now(); cap = capital(); sh, lo = exposure()
    pct = f"{100 * (sh - lo) / cap:.0f}%" if cap else "—"
    blk = [t for t in L.get("skew_blocks") or [] if now - t <= 86400]
    on = fng is not None and cap and fng < 15 and sh - lo > cap
    return (f"Ограничение перекоса (вкл. 18.12): страх/жадность {fng if fng is not None else '—'}, перекос {pct} капитала — "
            + ("новые шорты СЕЙЧАС НЕ ОТКРЫВАЮТСЯ" if on else "новые шорты разрешены") + f"; отказов за сутки: {len(blk)}. Открытые не трогаются.")

def today_live(now):
    day0 = (int(now + 3 * 3600) // 86400) * 86400 - 3 * 3600
    rows = []
    for n in ("xupbit", "xshortlive"):
        for d in mL(n).get("done") or []:
            if d.get("mode") == "live" and (d.get("t_close") or 0) >= day0:
                rows.append((d.get("coin"), d.get("kind"), float(d.get("pnl") or 0)))
    return rows

def sizing(now):
    cap = capital(); sh, lo = exposure()
    fng = None
    try: fng = ((mL("xpsy").get("world") or [{}])[-1]).get("fng")
    except Exception: pass
    lim = 1.0 if (fng is not None and fng < 15) else 1.5
    rows = today_live(now); pnl = sum(r[2] for r in rows)
    return {"капитал": cap, "шорты_$": round(sh), "лонги_$": round(lo), "перекос_предел_%": int(lim * 100),
            "перекос_сейчас_%": round(100 * (sh - lo) / cap) if cap else None,
            "перекос_ок": (sh - lo) <= lim * cap if cap else None,
            "день_$": round(pnl, 2), "день_предел_$": round(-0.03 * cap, 2) if cap else None,
            "день_ок": pnl > -0.03 * cap if cap else None, "сделки_дня": rows[-10:], "страх_жадность": fng}

# ───────────── сводка реестра ─────────────
def table():
    out = []
    for s in CAT:
        lv = live_of(s.get("live"))
        rp = risk_pct(s, lv); cap = capital()
        out.append({"id": s["id"], "если": s["если"], "то": s["то"], "статус": s["st"], "модули": s["mods"],
                    "история": (None if not s.get("hist") else {"ожидание_%": s["hist"][0], "t": s["hist"][1], "n": s["hist"][2]}),
                    "живое": lv, "сходится": agree(s, lv), "вынужденный": s.get("forced"), "заметка": s.get("note"),
                    "риск_было_бы_%": rp, "риск_было_бы_$": round(rp / 100 * cap, 2) if cap else None})
    for h in (L.get("hunt") or {}).get("гипотезы") or []:
        pp = [p["итог"] for p in L.get("paper") or [] if p["id"].startswith(h["id"] + "/") and p.get("итог") is not None]
        out.append({"id": h["id"], "если": h.get("если", ""), "то": h.get("то", ""), "статус": h.get("статус", "кандидат"), "модули": ["охота"],
                    "история": h.get("поиск"), "вердикты": h.get("вердикты"),
                    "живое": ({"режим": "бумага", "n": len(pp), "в_плюсе_%": round(100 * sum(x > 0 for x in pp) / len(pp)),
                               "ср_%": round(100 * statistics.mean(pp), 2)} if pp else None),
                    "сходится": "—", "вынужденный": "да (каталог охоты)", "заметка": None, "риск_было_бы_%": 0.0, "риск_было_бы_$": 0})
    return out

HERE = os.path.dirname(os.path.abspath(__file__))

def idle_modules():
    """Загруженные модули проекта (x*.py рядом с этим файлом), которых нет ни в одном сигнале реестра и не служебные."""
    used = {m for s in CAT for m in s["mods"]} | INFRA
    out = []
    for n, m in list(sys.modules.items()):
        f = getattr(m, "__file__", None) or ""
        if n.startswith("x") and "." not in n and f and os.path.dirname(os.path.abspath(f)) == HERE and n not in used:
            out.append(n)
    return sorted(out)

def decisions(T, now):
    out = list(OWNER_Q)
    for r in T:
        if r["статус"] in ("доказан", "кандидат") and str(r["сходится"]).startswith("🔴"):
            out.append(f"{r['id']} ({r['если']}): живое в минусе при плюсе на истории — перевести на бумагу?")
    for h in (L.get("hunt") or {}).get("гипотезы") or []:
        if any(str(v).startswith("✅") for v in (h.get("вердикты") or {}).values()):
            pp = [p for p in L.get("paper") or [] if p["id"].startswith(h["id"] + "/") and p.get("итог") is not None]
            if len(pp) >= 10: out.append(f"{h['id']} ({h['если']}): прошла ночную проверку и {len(pp)} бумажных сделок — поднять на алерты?")
    idle = idle_modules()
    if idle and now >= IDLE_ASK_AFTER and not any("модули без сигнала" in x.lower() for x in OWNER_Q):
        out.append(f"Модули без сигнала в реестре ({', '.join(idle)}) — выключить?")
    out.append("Правила размера по силе перевеса (сейчас «было бы так») — включить для живых сигналов?")
    seen, res = set(), []
    for x in out:
        k = x[:40]
        if k not in seen: seen.add(k); res.append(x)
    return res[:6]

def brief():
    if not ON: return "выключено (XRG_ON=0)"
    T = table(); hd = L.get("hunt") or {}
    by = {k: [r["id"] for r in T if r["статус"] == k] for k in ("доказан", "кандидат", "провален")}
    t = (f"🗺 {VERSION}. Доказано: {', '.join(by['доказан']) or 'нет'} · кандидаты: {len(by['кандидат'])} · провалено: {len(by['провален'])}."
         f"\nОхота: " + (f"последняя {lt(hd['t'])}, источники {hd.get('источники')}, порог t {hd.get('порог_t')}" if hd else (L.get("hunt_err") or "ещё не было")))
    for r in T:
        if r["статус"] in ("доказан", "кандидат") and r.get("живое") and "n" in r["живое"]:
            t += f"\n  {r['id']}: {r['сходится']} · живое n {r['живое']['n']}" + (f", ср {r['живое']['ср_%']:+.2f}%" if "ср_%" in r["живое"] else "")
    return t

def discovery_text(now=None):
    """«Отчёт открытий за сутки» для сводки 09:00."""
    now = now or time.time(); hd = L.get("hunt") or {}
    if not hd:
        return ["Ночная охота: " + (L.get("hunt_err") or "итога ещё нет") + "."]
    rp = hd.get("отчёт") or {}
    fresh = now - hd.get("t", 0) <= 30 * 3600
    out = [f"Ночная охота {lt(hd['t'])}{'' if fresh else ' (⚠️ старше суток — ночной запуск не прошёл)'}: гипотез {len(hd.get('гипотезы') or [])}, "
           f"проверок в журнале всего {hd.get('проверок_всего')}, порог t {hd.get('порог_t')}; источники: "
           + ", ".join(f"{k} — {v}" for k, v in (hd.get("источники") or {}).items())]
    if rp.get("на_бумагу"): out.append("Прошли и легли на бумагу: " + "; ".join(rp["на_бумагу"]))
    nv = [v for v in rp.get("новые_вердикты") or [] if not v.split(": ", 1)[-1].startswith("✅")]
    if nv: out.append("Провалены этой ночью: " + "; ".join(nv[:6]))
    if not rp.get("на_бумагу"): out.append("Новых перевесов нет.")
    if rp.get("в_копилке"): out.append("Копим данные: " + "; ".join(rp["в_копилке"][:4]))
    return out

def daily_sections(now=None):
    """Срез для сводки: реестр, живое против истории, решения."""
    now = now or time.time(); T = table()
    reg = []
    for k in ("доказан", "кандидат", "провален"):
        xs = [r for r in T if r["статус"] == k]
        reg.append(f"{k.upper()} ({len(xs)}): " + "; ".join(f"{r['id']} — {r['если']} → {r['то']}" for r in xs[:8]))
    live = []
    for r in T:
        lv = r.get("живое") or {}
        if lv.get("режим") == "живой":
            h = r.get("история") or {}
            live.append(f"{r['id']}: живое {lv['n']} сд., в плюсе {lv.get('в_плюсе_%')}%, ср {lv.get('ср_%', 0):+.2f}%"
                        + (f" против истории {h.get('ожидание_%'):+.1f}%" if h.get("ожидание_%") is not None else "") + f" → {r['сходится']}")
    try: reg += [skew_text(now)] + shortlist_text(now)
    except Exception as e: reg.append(f"короткий список: {str(e)[:80]}")
    return {"реестр": reg, "живое": live or ["живых сигналов с закрытыми сделками нет"], "решения": decisions(T, now)}

# ───────────── цикл ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'reg_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1

def save():
    if L.get("loaded"):
        with LOCK: js = json.dumps(L, ensure_ascii=False)
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('reg_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (js,))

def loop():
    time.sleep(200)
    try: load()
    except Exception as e: L["err"] = f"загрузка: {e}"; log.exception("xreg load")
    while True:
        try:
            now = time.time()
            with LOCK:
                hunt_fetch(now); dir_fetch(now); map_fetch(now)
            watch(now)
            with LOCK:
                hunt_paper(now)
            air_step(now)
            if now - L.get("save_t", 0) >= 600:
                save(); L["save_t"] = int(now)
            L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xreg")
        time.sleep(30)

# ───────────── страницы ─────────────
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def orig_token():
    return (urllib.parse.parse_qs(request.environ.get("QUERY_STRING", "")).get("t") or [""])[0]

CSS = """body{font:15px/1.45 -apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#fafaf8;color:#1d1d1f}
main{max-width:1000px;margin:0 auto;padding:16px}h1{font-size:21px;margin:4px 0 14px}h2{font-size:17px;margin:20px 0 8px}
.card{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:12px 16px;margin-bottom:12px}
.row{display:flex;gap:12px;flex-wrap:wrap}.kpi{flex:1;min-width:180px}.kpi b{display:block;font-size:22px}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid #eee;padding:6px 6px;text-align:left;vertical-align:top}
th{color:#666;font-weight:500}.cu{color:#0a7d38}.cd{color:#b3261e}.cn{color:#666}.muted{color:#777;font-size:13px}
.tag{display:inline-block;padding:1px 7px;border-radius:6px;font-size:12px;background:#eee}.t-d{background:#dff3e5}.t-k{background:#fff3d6}
.t-p{background:#f6dcdc}.t-o{background:#e8eaf3}a{color:#2c4f9e}ol{padding-left:20px}li{margin:5px 0}.wip{color:#9a6700}"""

def map_html():
    now = time.time(); esc = html.escape; tok = urllib.parse.quote(orig_token())
    with LOCK:
        T = table(); sz = sizing(now); dec = decisions(T, now); hd = L.get("hunt") or {}
    X = mod("xcore"); C = mod("xchart"); arrows = []; n_arrow = nF = 0
    if X and C and X.L.get("view"):
        with X.LOCK:
            F = X.L.get("view") or {}; nF = len(F)
            arrows = C.ranked(X, 12)
            n_arrow = sum(1 for fc in F.values() if C.arrow(X, fc)["dir"])
            arrows = [(fc, a, C.history(X, a["dir"], a["S"])) for fc, a in arrows]
    o = [f"<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Карта перевеса</title><style>{CSS}</style><main><h1>🗺 Карта перевеса · {lt(now)} (Мск)</h1>"]
    cap = sz["капитал"]
    o.append("<div class='row'>"
             f"<div class='card kpi'>Деньги за день (живые закрытые)<b class={'cu' if sz['день_$'] >= 0 else 'cd'}>{sz['день_$']:+.2f}$</b>"
             f"<span class=muted>капитал на утро {('$%.0f' % cap) if cap else 'нет данных'}; предел дня «было бы» {sz['день_предел_$'] if cap else '—'}$</span></div>"
             f"<div class='card kpi'>Перекос шорт − лонг<b>{sz['перекос_сейчас_%'] if sz['перекос_сейчас_%'] is not None else '—'}%</b>"
             f"<span class=muted>шорты ${sz['шорты_$']}, лонги ${sz['лонги_$']}; предел «было бы» {sz['перекос_предел_%']}%"
             f"{' — ⚠️ превышен' if sz['перекос_ок'] is False else ''}</span></div>"
             f"<div class='card kpi'>Стрелки ядра<b>{n_arrow} из {nF}</b><span class=muted>по остальным монетам преимущества нет</span></div></div>")
    o.append("<h2>Ваши решения</h2><div class=card><ol>" + "".join(f"<li>{esc(d)} <span class=muted>(да / нет)</span></li>" for d in dec) + "</ol>"
             "<div class=muted>Ничего из этого не включается без вашего «да».</div></div>")
    o.append(f"<h2>Стрелки по монетам</h2><div class=card>")
    if arrows:
        o.append("<table><tr><th>Монета</th><th>Стрелка</th><th>Вероятность / сбывалось</th><th>Опора</th></tr>")
        for fc, a, h in arrows:
            p = (fc.get("сценарии") or {}).get("А", {}).get("P_направления_24ч")
            hs = (f"раньше сбывались {h['в_плюсе_%']}% (n {h['n']})" if h and h["n"] >= C.MIN_HIST else f"истории мало (n {h['n'] if h else 0})")
            o.append(f"<tr><td><a href='/chart?c={urllib.parse.quote(fc['coin'])}&t={tok}'>{esc(fc['coin'])}</a></td>"
                     f"<td class={'cu' if a['dir'] > 0 else 'cd'}><b>{'⬆ ВВЕРХ' if a['dir'] > 0 else '⬇ ВНИЗ'}</b> {a['S']:+.1f}, 24 ч</td>"
                     f"<td>{('фон ' + format(p, '.0%') + '; ') if p is not None else ''}{hs}</td>"
                     f"<td>{esc(', '.join(sorted({v['code'] for v in a['support']})))}</td></tr>")
        o.append("</table>")
    else:
        o.append("<p>Сейчас ни по одной монете ядро не знает направления — преимущества нет." if X else "<p class=wip>Ядро не загружено.")
    o.append(f"<div class=muted>Любая монета: <a href='/chart?t={tok}'>/chart</a>. Ядро пока на бумаге — стрелки не доказаны.</div></div>")
    o.append("<h2>Реестр сигналов</h2>")
    tagc = {"доказан": "t-d", "кандидат": "t-k", "провален": "t-p", "описание": "t-o"}
    for k, title in (("доказан", "Доказано"), ("кандидат", "Кандидаты (не доказано)"), ("описание", "Описание без направления"), ("провален", "Провалено")):
        xs = [r for r in T if r["статус"] == k]
        if not xs: continue
        o.append(f"<div class=card><b>{title}</b><table><tr><th>Если → то</th><th>История (после комиссий)</th><th>Живой счёт</th><th>Сходится</th><th>Размер «было бы»</th></tr>")
        for r in xs:
            h = r.get("история") or {}
            if isinstance(h, dict) and "ожидание_%" in h:
                hs = f"{h['ожидание_%']:+.1f}%" + (f", t {h['t']}" if h.get("t") is not None else "") + (f", n {h['n']}" if h.get("n") else "")
            elif r.get("вердикты"):
                hs = "<br>".join(f"{int(kk) // 24} дн: {esc(str(v))}" for kk, v in sorted(r["вердикты"].items(), key=lambda x: int(x[0])))
            else: hs = "—"
            lv = r.get("живое") or {}
            ls = (esc(lv["текст"]) if "текст" in lv else
                  f"{lv.get('режим')}: {lv.get('n')} сд., в плюсе {lv.get('в_плюсе_%')}%" + (f", ср {lv['ср_%']:+.2f}%" if "ср_%" in lv else "")
                  + (f", {lv['$']:+.2f}$" if lv.get("$") is not None else "")) if lv else "—"
            o.append(f"<tr><td><span class='tag {tagc.get(k)}'>{esc(r['id'])}</span> {esc(r['если'])} → <b>{esc(r['то'])}</b>"
                     + (f"<div class=muted>{esc(r['заметка'])}</div>" if r.get("заметка") else "") + f"</td><td>{hs}</td><td>{ls}</td>"
                     f"<td>{esc(str(r['сходится']))}</td><td>{r['риск_было_бы_%']:g}%" + (f" (${r['риск_было_бы_$']:.0f})" if r.get("риск_было_бы_$") else "") + "</td></tr>")
        o.append("</table></div>")
    o.append("<h2>Охота за вынужденными участниками</h2><div class=card>")
    if hd:
        rp = hd.get("отчёт") or {}
        o.append(f"<p>Последняя ночная проверка {lt(hd['t'])}: гипотез {len(hd.get('гипотезы') or [])}, порог t {hd.get('порог_t')} "
                 f"(поправка на {hd.get('проверок_всего')} проверок). Источники: {esc(json.dumps(hd.get('источники'), ensure_ascii=False))}.</p>"
                 + (f"<p>На тихой бумаге: {esc('; '.join(rp.get('на_бумагу') or []))}</p>" if rp.get("на_бумагу") else "<p>Новых перевесов нет.</p>"))
    else:
        o.append(f"<p class=wip>В работе: {esc(L.get('hunt_err') or 'первая ночная проверка ещё не прошла')}.</p>")
    ev = L.get("events") or []; day = [e for e in ev if now - e["t"] <= 86400]
    wok = L.get("watch_ok") or {}
    o.append(f"<p>Слежка за объявлениями (каждые {WATCH_S // 60} мин): "
             + ", ".join(f"{k} — опрос {lt(v, '%H:%M')}" + (f" ({esc(str(L.get('upbit_via'))[:40])})" if k == "upbit" and L.get("upbit_via") else "") for k, v in wok.items()) + (f"; ⚠️ {esc(L['watch_err'])}" if L.get("watch_err") else "")
             + f". Событий за сутки: {len(day)}.</p>")
    if ev:
        o.append("<table><tr><th>Когда</th><th>Ситуация</th><th>Монета</th><th>Объявление</th></tr>" + "".join(
            f"<tr><td>{lt(e['t'])}</td><td>{esc(e['h'])} {esc(HUNT_NAMES.get(e['h'], ''))}</td><td>{esc(e['c'])}</td><td class=muted>{esc(e['title'][:90])}</td></tr>"
            for e in ev[-8:][::-1]) + "</table>")
    o.append("</div>")
    o.append("<h2>Поиск направления (каждую ночь)</h2><div class=card>" + "".join(f"<p>{esc(x)}</p>" for x in dir_text(now)) + "</div>")
    o.append("<h2>Карта поиска: 18 направлений</h2><div class=card>" + "".join(f"<p>{esc(x)}</p>" for x in map_text(now)) + "</div>")
    try:
        o.append("<h2>Короткий список вперёд</h2><div class=card>" + "".join(f"<p>{esc(x)}</p>" for x in shortlist_text(now))
                 + f"<p>{esc(skew_text(now))}</p></div>")
    except Exception as e:
        o.append(f"<p class=wip>Короткий список: {esc(str(e)[:80])}</p>")
    F = mod("xfwd")
    if F:
        try: o.append("<h2>Сбор вперёд</h2><div class=card>" + "".join(f"<p>{esc(x)}</p>" for x in F.fwd_text(now)) + "</div>")
        except Exception as e: o.append(f"<p class=wip>Сбор вперёд: {esc(str(e)[:80])}</p>")
    idle = idle_modules()
    o.append("<h2>Модули без сигнала в реестре</h2><div class=card>" + (esc(", ".join(idle)) + " — кандидаты на выключение (только список)." if idle else "нет") + "</div>")
    o.append(f"<h2>Размер по силе перевеса — «было бы так»</h2><div class='card muted'>Доказан и живое не хуже половины истории — риск 1% капитала на сделку; "
             "доказан, живых меньше 20 — 0,5%; кандидат — 0,25%; бумага и провален — 0. После 20 живых со средним ниже нуля — вдвое меньше; "
             "живой t ≤ −2 — обратно на бумагу. Убыток дня — не больше 3% капитала. Шорты минус лонги — не больше 150% капитала "
             "(при страхе ниже 15 — 100%). <b>Не включено</b> — только показывается.</div>")
    o.append(f"<p class=muted>{VERSION}. Остальные страницы — рабочие, для разбора.</p></main>")
    return "".join(o)

@mm.app.route("/map")
def map_page():
    if not ok(): return "forbidden", 403
    if not ON: return "выключено (XRG_ON=0)"
    return Response(map_html(), mimetype="text/html")

@mm.app.route("/reg")
def reg_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        now = time.time()
        return jsonify({"версия": VERSION, "реестр": table(), "охота": L.get("hunt"), "охота_ошибка": L.get("hunt_err"),
                        "бумага_охоты": (L.get("paper") or [])[-100:], "события": (L.get("events") or [])[-100:],
                        "слежка": {"опрос": L.get("watch_ok"), "ошибка": L.get("watch_err")}, "размер": sizing(now), "без_сигнала": idle_modules(),
                        "решения": decisions(table(), now), "ошибка": L.get("err")})

@mm.app.route("/reg/brief")
def reg_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return Response(brief(), mimetype="text/plain")

if ON:
    threading.Thread(target=loop, daemon=True, name="xreg").start()
