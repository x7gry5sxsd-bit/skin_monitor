# tm_bot.py — v1.1 DRY RUN: маркетмейкинг на rust.tm (чтение, расчёт, история). ЧАСТЬ 1 из 2
import os, time, threading, logging
import html as _html
from datetime import datetime, timezone, timedelta
from urllib.parse import quote
import requests
import psycopg2
from flask import jsonify, request
import mm_scanner as mm     # сканер работает в этом же процессе; берём у него app, db и tg
try:
    import xsys      # 🩺 диагностика перезапусков: причина прошлого конца процесса, память, упавшие потоки (/sys)
except Exception:
    logging.getLogger("tm").exception("xsys не загрузился")
try:
    import xarb       # сканер межбиржевых окон + радар
except Exception:
    logging.getLogger("tm").exception("xarb не загрузился")
# xscout выключен: его заменили бумага на всех биржах и прогноз
# xsize выключен: глубину уже знаем — $15–30 на сделку
try:
    import xhealth    # самопроверка системы
except Exception:
    logging.getLogger("tm").exception("xhealth не загрузился")
# xwander выключен: вживую не нужен
try:
    import xhedge     # фьючерсы: проверка ключей, шортов и хеджа
except Exception:
    logging.getLogger("tm").exception("xhedge не загрузился")
try:
    import xbal       # полный капитал системы: все биржи, монеты и фьючерсы
except Exception:
    logging.getLogger("tm").exception("xbal не загрузился")
try:
    import xhunt      # охотник: заход в начало всплеска сразу на HTX
except Exception:
    logging.getLogger("tm").exception("xhunt не загрузился")
try:
    import xshopp     # реальная бумага магазина: как живой бот, по всем монетам — для выбора монет
except Exception:
    logging.getLogger("tm").exception("xshopp не загрузился")
try:
    import xradar     # радар: ранние сигналы монет «как EPIC», ставит их под частую проверку бумаги
except Exception:
    logging.getLogger("tm").exception("xradar не загрузился")
try:
    import xshortp    # бумага: «шорт после окна» — проверка гипотезы, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xshortp не загрузился")
try:
    import xshortlive # автошорт по ✅-кандидатам (по умолчанию бумага: XSL_MODE=paper)
except Exception:
    logging.getLogger("tm").exception("xshortlive не загрузился")
try:
    import xitog   # итог системы: одна страница и раз в день в Telegram — ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xitog не загрузился")
try:
    import xkwallet  # бумага: ввод/вывод на Bithumb → цена на Gate (ничего не торгует)
except Exception:
    logging.getLogger("tm").exception("xkwallet не загрузился")
# 21.11 выключены и не загружаются (файлы остаются в репозитории; вернуть — добавить блок try/import, как у соседей):
#   xcrowd  — бумага «толпа против крупных»: с октября сигнал не работает ни в одну сторону, корзина −30…−36%
#   xprem   — бумага «премия перпа»: с 01.11 ни одной сделки, данных нет
#   xfscalp — живой скальп после фандинга: 5 сделок, −$1,91; переменная XFS_MODE=paper так и не применилась
#   xrcarry — бумага «обратный кэрри»: 30 сигналов, 0 входов — займ всегда на потолке ставки
#   xcarry  — бумага «спот + шорт ради фандинга»: ≈ +1,6% в месяц по истории, ставки падают; для цели $500/мес мало
try:
    import xupbit  # шорт на Gate после листинга на Upbit — ЖИВОЙ (XUP_MODE=paper — только бумага)
except Exception:
    logging.getLogger("tm").exception("xupbit не загрузился")
try:
    import xyoung  # бумага «шорт молодых листингов»: заходы на 7/14/21-й день, если монета ниже первых суток
except Exception:
    logging.getLogger("tm").exception("xyoung не загрузился")
try:
    import xpmpaper  # бумага Polymarket: все рынки ≤10 ч, ставка только при перевесе модели (форы/тоталы), ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xpmpaper не загрузился")
try:
    import xrelay  # бумага «эстафета Корея → США»: ход SK hynix+Samsung за сессию KRX → акции-полупроводники США на Gate, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xrelay не загрузился")
try:
    import xonchain  # служебная страница /onchain: чтение Etherscan с ключом из Render (для исследования листингов)
except Exception:
    logging.getLogger("tm").exception("xonchain не загрузился")
try:
    import xdelist  # бумага «делистинг в Корее → шорт на Gate»: объявления Upbit, вход в день объявления, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xdelist не загрузился")
try:
    import xpm5  # бумага Polymarket «BTC вверх/вниз за 5 минут»: модель по средней цене против реального стакана, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xpm5 не загрузился")
try:
    import xbase  # база событий для поиска идей: события источников + цена через 5м…7д, кандидаты на /base/brief; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xbase не загрузился")
try:
    import xmacro  # бумага «макроданные США»: продолжение после CPI и лонг перед ФРС, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xmacro не загрузился")
try:
    import xedge  # оценщик исходов Polymarket: Pinnacle и Kalshi против цены рынка, счёт по каждому источнику; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xedge не загрузился")
try:
    import xokxl  # бумага «шорт после листинга новой монеты на споте OKX»: вход через час, 7 дней, фандинг учтён; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xokxl не загрузился")
try:
    import xkrlag  # разгон в Корее по минутам: алерт и бумажный лонг на Gate «на догонялку»; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xkrlag не загрузился")
try:
    import xk1  # K1 «первые минуты Кореи»: сделки Upbit/Bithumb по WebSocket, бумажный лонг Gate 30/60 мин; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xk1 не загрузился")
try:
    import xtrend  # 📈 ЛОНГ-ТРЕНД: дневной тренд по 8 крупным монетам, бумага $25 на монету; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xtrend не загрузился")
try:
    import xcompass  # 🧭 компас: направление только там, где есть проверенное преимущество, сверка 24/72 ч; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xcompass не загрузился")
try:
    import xpsy  # 🧠 психология рынка: мир и толпа по монетам, гипотезы ПС1–ПС10 → события xbase; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xpsy не загрузился")
try:
    import xwarn  # 🚨 раннее обнаружение: предупреждение → подтверждение → сигнал → отмена, сверка опережения; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xwarn не загрузился")
try:
    import xcore  # 🧠 ядро: прогноз по всем монетам из всех модулей (лонг и шорт), сценарии, бумага и обучение весов; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xcore не загрузился")
try:
    import xchart  # 📈 /chart: график монеты за 7 дней и одна стрелка ядра (вверх / вниз / преимущества нет); ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xchart не загрузился")
try:
    import xmind  # 🧠 /mind — новый «мозг» рядом со старым: причина → сторона, отдельно размах, запись до исхода и самообучение; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xmind не загрузился")
try:
    import xminute  # ⏱ /minute — минута выплаты фандинга: прогноз до выплаты, сверка через минуту, доверие по суткам; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xminute не загрузился")
try:
    import xstory  # 📖 /story — история монеты: кто главный участник, что чувствует, что будет вынужден; запись до исхода и сверка с рынком; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xstory не загрузился")
try:
    import xany  # 🧭 /any — любая монета: куда, на какой срок, насколько уверенно, почему, что отменит, как часто сбывалось; не знает — так и пишет; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xany не загрузился")
try:
    import xbest  # 🎯 /best — лучшие ситуации: раз в час весь рынок, запись до исхода, сообщение в Telegram, сверка и планка по живому доходу; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xbest не загрузился")
try:
    import xcurio  # 🔎 /curio — двигатель любопытства: сам замечает странное, спрашивает, проверяет и рождает следующий вопрос; без ИИ, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xcurio не загрузился")
try:
    import xlive  # ⏱ /live — живые минуты: прогнозы на 1–15 минут, запись на GitHub, здесь страница и сообщения; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xlive не загрузился")
try:
    import xfore  # 🌦 /fore — служба прогнозов: 1, 5, 15 минут без остановки, рядом час, 4 часа и сутки; запись и сверка на GitHub, здесь страница, сообщения и ответы с итогом; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xfore не загрузился")
try:
    import xcalm  # 🎣 /calm — тихий скальп на бумаге: лимитные заявки в тихую погоду, снимаются перед бурей; запись на GitHub, здесь только страница; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xcalm не загрузился")
try:
    import xdeal  # 🩺 /deal — живая сделка на бумаге: вошли по причине, каждую секунду следим за ней, рядом та же сделка без живого выхода; запись на GitHub, здесь страница и сообщения; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xdeal не загрузился")
try:
    import xdecide  # 🧭 /decide — решение на бумаге: одно в день, один счёт, видно, какой прибор что изменил; считает GitHub, здесь страница и сообщения; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xdecide не загрузился")
try:
    import xpupil  # 🎓 /decide/pupil — Ученик: второй бумажный счёт, взлёты без покупателей каждые 15 минут, у каждого вида входа свой счёт и доверие; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xpupil не загрузился")
try:
    import xfast  # ⚡ /fast — Быстрый: взлёты «Ученика», бумажный шорт с маленьким тейком и стопом, три варианта, цена раз в минуту; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xfast не загрузился")
try:
    import xwhere  # 🧭 /where — Куда: живой мозг на потоках Gate, ситуация и кто вынужден, стрелка или «не знаю»; пока не доказан, только наблюдает; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xwhere не загрузился")
try:
    import xmovie  # 🎬 /where/arrow — Стрелка: направление бури минута за минутой, внутри раздела «Куда»; пока не доказана, одна строка в день; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xmovie не загрузился")
try:
    import xhelm  # 💼 /account — Счёт: один бумажный счёт на условные 1000 $, каждую сделку ведут простое правило и «стрелка сделки»; входы берёт у «Быстрого», Кореи и снятий; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xhelm не загрузился")
try:
    import xsky  # 🌦 раздел «Синоптик» на /decide: четыре вероятности до входа у взлёта и костра Кореи, паспорт, стакан, общая память (/sky/memory для ночной учёбы); ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xsky не загрузился")
try:
    import xmoment  # ⚡ /decide/now — Сейчас в моменте: бури, что меняется, какой закон включился, стрелка или «ждём»; пока не доказан, только наблюдает; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xmoment не загрузился")
try:
    import xreg  # 🗺 /map — карта перевеса: реестр сигналов, ночная охота за вынужденными участниками, размер «было бы так»
except Exception:
    logging.getLogger("tm").exception("xreg не загрузился")
try:
    import xfwd  # 📥 сбор вперёд для карты поиска: опционы Deribit (гамма, улыбка, базис, поток), позиции лучших кошельков Hyperliquid, очередь ETH; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xfwd не загрузился")
try:
    import xbrainw  # 🐕 сторож эксперта на GitHub: молчит > 30 мин — тревога в Telegram; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xbrainw не загрузился")
try:
    import xdaily  # 📋 ежедневная сводка всей системы в 09:00 Мск (Telegram) и /daily; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xdaily не загрузился")
try:
    import xlab  # 🔬 лаборатория: перебор событий xbase без гипотез (граница 70/30 заморожена) + сбор вперёд новых источников
except Exception:
    logging.getLogger("tm").exception("xlab не загрузился")
try:
    import xann  # бумага «вход на анонсе листинга»: лонг Gate по анонсам Upbit/Bithumb/Binance/OKX/Bitget, сетка тейков; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xann не загрузился")
try:
    import xbook  # запись стакана Gate перед пампами и в контрольные моменты — поиск «предпампа»; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xbook не загрузился")
try:
    import xbdl  # шорт на делистинге Binance: перп Gate, 4 ч (история 52 сделки, +7,4%, t=4,9); по умолчанию бумага + алерт
except Exception:
    logging.getLogger("tm").exception("xbdl не загрузился")
try:
    import xearly  # бумага «ранний разгон»: группа риска пампов + горячий рынок + первый час разгона; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xearly не загрузился")
try:
    import xregime  # режим рынка раз в час (рост/боковик/падение) для других модулей; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xregime не загрузился")
try:
    import xnews  # аналитика новостей: лента, календарь, проверка ценой, бумага листинга OKX; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xnews не загрузился")
try:
    import xmodel  # моделист-прогнозист: прогнозы по событиям, журнал, сверка с ценой; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xmodel не загрузился")
try:
    import xfree  # моделист «свободное плавание»: вероятность большого хода ±10% за 24 ч по всем ликвидным перпам Gate
except Exception:
    logging.getLogger("tm").exception("xfree не загрузился")
try:
    import xflow  # переводы на биржи (Blockscout, без ключа) и поток Gate: сбор вперёд, правила, бумага; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xflow не загрузился")
try:
    import xtok  # разовая выгрузка Tokenomist (разлоки, распределение, выпуск) в таблицу tok_raw; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xtok не загрузился")
try:
    import xtga  # архив публичных Telegram-каналов (t.me/s) для проверки новостей; ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xtga не загрузился")
try:
    import xdata  # служебные страницы /data/*: чтение The Odds API, FRED, Helius с ключами из Render, ничего не торгует
except Exception:
    logging.getLogger("tm").exception("xdata не загрузился")
try:
    import xpoly  # бумага + алерты: Polymarket «коснётся ли цена K сегодня» — покупка «НЕТ», когда толпа переплачивает за «ДА»
except Exception:
    logging.getLogger("tm").exception("xpoly не загрузился")
try:
    import xevent  # бумага + алерты: Polymarket, все события кроме крипто с расчётом в ближайшие 10 ч (пирамида слоёв)
except Exception:
    logging.getLogger("tm").exception("xevent не загрузился")
try:
    import xopen  # /open — открытая замена каналам Telegram для шести модулей; ВЫКЛЮЧЕНА, пока владелец не поставит XOPEN=1. Загружать последней: подменяет чтение у уже загруженных
except Exception:
    logging.getLogger("tm").exception("xopen не загрузился")

def env(k, d=""):
    return os.getenv(k, d).strip()

TM = "https://rust.tm"
TM_KEY = env("TM_API_KEY")
DRY_RUN = env("DRY_RUN", "1") != "0"
SELL_FEE = float(env("TM_SELL_FEE", "0.05"))       # комиссия с продажи
MIN_MARGIN = float(env("TM_MIN_MARGIN", "0.08"))   # мин. чистая маржа на сделку
TICK = 0.01
PLAN_MIN = float(env("TM_PLAN_MIN", "10"))
HEALTH_MIN = float(env("TM_HEALTH_MIN", "30"))
REPORT_H = float(env("TM_REPORT_H", "6"))
TZ = timezone(timedelta(hours=float(env("TZ_OFFSET", "8"))))     # Иркутск = UTC+8
ITEMS = {"High Quality Crate": 3, "Weapon Barrel": 1, "High Quality Bag": 1,
         "Whiteout Roadsign Gloves": 1, "Blackout Jacket": 1}

log = logging.getLogger("tm")
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 uspex-tm"})
LOCK, LAST = threading.Lock(), {"t": 0.0}
ST = {"plan": [], "health": {}, "plan_ts": 0, "health_ts": 0, "last_report": 0, "flags": {}}

# ---------------- API rust.tm ----------------
def tm(method, **params):
    """Приватный API rust.tm, не чаще 2 запросов/сек (при >5/сек ключ удаляют)."""
    with LOCK:
        wait = 0.5 - (time.time() - LAST["t"])
        if wait > 0:
            time.sleep(wait)
        LAST["t"] = time.time()
    try:
        r = S.get(f"{TM}/api/v2/{method}", params={**params, "key": TM_KEY},
                  headers={"X-API-KEY": TM_KEY}, timeout=30)
    except requests.RequestException as e:
        return {"success": False, "error": type(e).__name__}
    try:
        return r.json()
    except ValueError:
        return {"success": False, "error": f"HTTP {r.status_code}"}

def public(path):
    try:
        d = S.get(f"{TM}/api/v2/prices/{path}", timeout=60).json()
    except Exception as e:
        log.warning("public %s: %s", path, e)
        return {}
    items = d.get("items") if isinstance(d, dict) else None
    if isinstance(items, dict):
        items = list(items.values())
    out = {}
    for it in items or []:
        try:
            p = float(it.get("price") or 0)
        except (TypeError, ValueError):
            continue
        if it.get("market_hash_name") in ITEMS and p > 0:
            out[it["market_hash_name"]] = p
    return out
# ---------------- План заявок ----------------
def make_plan():
    asks, bids = public("RUB.json"), public("orders/RUB.json")
    rows = []
    for name, cnt in ITEMS.items():
        ask, top = asks.get(name), bids.get(name, 0.0)
        if not ask:
            rows.append({"name": name, "status": "нет цены продажи"})
            continue
        if top >= ask:                                  # фантомная заявка без денег
            top = 0.0
        med = q("""SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY ask) FROM tm_plan
                   WHERE name = %s AND ts > %s""", (name, int(time.time()) - 7 * 86400))
        sell = round(min(ask, med[0][0]) - TICK, 2) if med and med[0][0] else round(ask - TICK, 2)
        ceiling = round(sell * (1 - SELL_FEE) / (1 + MIN_MARGIN), 2)
        target = round(min(top + TICK, ceiling), 2)
        profit = round(sell * (1 - SELL_FEE) - target, 2)
        rows.append({"name": name, "count": cnt, "ask": ask, "top_bid": top,
                     "my_bid": target, "ceiling": ceiling, "sell_at": sell, "profit": profit,
                     "margin": round(profit / target, 3) if target else 0,
                     "status": "первые в очереди" if top + TICK <= ceiling
                               else "конкурент выше потолка"})
    now = int(time.time())
    ST["plan"], ST["plan_ts"] = rows, now
    data = [(now, r["name"], r["ask"], r["top_bid"], r["my_bid"], r["sell_at"],
             r["profit"], r["margin"]) for r in rows if "ask" in r]
    if data:
        try:
            mm.db("INSERT INTO tm_plan VALUES %s", data)
        except Exception:
            log.exception("tm_plan insert")
    return rows

# ---------------- Состояние аккаунта ----------------
def health():
    if not TM_KEY:
        h = {"test": {"error": "TM_API_KEY не задан"}}
        ST["health"], ST["health_ts"] = h, int(time.time())
        return h
    t = tm("test")
    m, o, it = tm("get-money"), tm("get-orders"), tm("items")
    inv = tm("my-inventory/", lang="en")
    by_status = {}
    for x in it.get("items") or []:
        s = str(x.get("status"))
        by_status[s] = by_status.get(s, 0) + 1
    ours = [x for x in inv.get("items") or [] if x.get("market_hash_name") in ITEMS]
    flags = t.get("status") if isinstance(t.get("status"), dict) else {}
    h = {"test": flags or {"error": t.get("error") or t.get("message") or "нет ответа"},
         "money": m.get("money"), "currency": m.get("currency"),
         "orders": len(o.get("orders") or []), "items_by_status": by_status,
         "inv_our_items": len(ours), "inv_tradable": sum(1 for x in ours if x.get("tradable"))}
    ST["health"], ST["health_ts"] = h, int(time.time())
    for k, v in flags.items():                          # сообщаем, когда условие изменилось
        old = ST["flags"].get(k)
        if old is not None and old != v:
            mm.tg(f"{'✅' if v else '⚠️'} rust.tm: {k} → {v}")
    ST["flags"] = dict(flags)
    return h

# ---------------- Отчёты и цикл ----------------
def fmt_plan(rows):
    out = []
    for r in rows:
        if "ask" not in r:
            out.append(f"• {r['name']}: {r['status']}")
            continue
        out.append(f"• {r['name']} ×{r['count']}: заявка {r['my_bid']:.2f}₽ "
                   f"(верх {r['top_bid']:.2f}) → продажа {r['sell_at']:.2f}₽ | "
                   f"+{r['profit']:.2f}₽ ({r['margin']*100:.0f}%) | {r['status']}")
    return "\n".join(out)

def fmt_health(h):
    t = h.get("test", {})
    if "error" in t:
        marks = f"⚠️ rust.tm: {t['error']}"
    else:
        marks = " ".join(f"{k}:{'✅' if v is True else '❌'}" for k, v in t.items())
    if h.get("money") is None:
        return marks
    return (f"Баланс: {h.get('money')} {h.get('currency')} | ордеров: {h.get('orders')} | "
            f"наших предметов: {h.get('inv_our_items')} (можно продать: "
            f"{h.get('inv_tradable')})\n{marks}")

def loop():
    h, p = health(), make_plan()
    mode = "DRY RUN — ничего не покупает" if DRY_RUN else "БОЕВОЙ"
    mm.tg(f"🤖 TM бот v1.1 запущен ({mode})\n{fmt_health(h)}\n\nПлан заявок:\n{fmt_plan(p)}")
    ST["last_report"] = time.time()
    while True:
        time.sleep(60)
        try:
            now = time.time()
            if now - ST["plan_ts"] >= PLAN_MIN * 60:
                make_plan()
            if now - ST["health_ts"] >= HEALTH_MIN * 60:
                health()
            if now - ST["last_report"] >= REPORT_H * 3600:
                mm.tg(f"🤖 TM план ({'DRY RUN' if DRY_RUN else 'LIVE'}):\n"
                      f"{fmt_health(ST['health'])}\n\n{fmt_plan(ST['plan'])}")
                ST["last_report"] = now
        except Exception:
            log.exception("tm loop")
# ---------------- ЧАСТЬ 2 из 2: база истории и веб-страницы ----------------
def q(sql, params=()):
    conn = psycopg2.connect(mm.DB_URL, connect_timeout=20)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall() if cur.description else None
    finally:
        conn.close()

q("""CREATE TABLE IF NOT EXISTS tm_plan(ts BIGINT, name TEXT, ask REAL, top_bid REAL,
     my_bid REAL, sell_at REAL, profit REAL, margin REAL)""")
q("CREATE INDEX IF NOT EXISTS tm_plan_name_ts ON tm_plan(name, ts)")

def fmt_t(ts):
    return datetime.fromtimestamp(int(ts), TZ).strftime("%d.%m %H:%M")

def page(title, sections, note=""):
    body = ""
    for sub, head, rows in sections:
        th = "".join(f"<th>{h}</th>" for h in head)
        trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
        body += f"<h4>{sub}</h4><div class='w'><table><tr>{th}</tr>{trs}</table></div>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<style>body{{font-family:-apple-system,sans-serif;margin:8px;background:#111;color:#eee}}
h3,h4{{margin:8px 0 4px}} p{{color:#aaa;font-size:13px}} .w{{overflow-x:auto}}
table{{border-collapse:collapse;font-size:12px;white-space:nowrap}}
th,td{{border-bottom:1px solid #333;padding:4px 6px;text-align:right}}
th{{background:#222}} td:first-child,th:first-child{{text-align:left}} a{{color:#6cf}}
</style></head><body><h3>{title}</h3><p>{note}</p>{body}</body></html>"""

def authed():
    return bool(mm.STATS_TOKEN) and request.args.get("t") == mm.STATS_TOKEN

def days_arg():
    try:
        return max(1, min(60, int(request.args.get("days", "7"))))
    except ValueError:
        return 7

@mm.app.route("/tm")
def tm_stats():
    if not authed():
        return "forbidden", 403
    return jsonify({"dry_run": DRY_RUN, "health": ST["health"], "plan": ST["plan"]})

@mm.app.route("/history")
def history():
    if not authed():
        return "forbidden", 403
    days, game, tok = days_arg(), request.args.get("game", ""), request.args.get("t", "")
    since = int(time.time()) - days * 86400
    flt = " AND game = %s" if game in mm.GAMES else ""
    rows = q(f"""SELECT game, name, COUNT(*), MIN(ts), MAX(ts), AVG(edge), MIN(edge), MAX(edge),
        (ARRAY_AGG(bid ORDER BY ts))[1], (ARRAY_AGG(bid ORDER BY ts DESC))[1],
        (ARRAY_AGG(ask ORDER BY ts))[1], (ARRAY_AGG(ask ORDER BY ts DESC))[1], MAX(sales7)
        FROM mm2 WHERE ts > %s{flt} GROUP BY game, name
        ORDER BY COUNT(*) DESC LIMIT 150""", (since, game) if flt else (since,)) or []
    scans = days * 24 * 60 / mm.SCAN_MIN
    out = []
    for g, n, c, t0, t1, ea, emin, emax, b0, b1, a0, a1, s7 in rows:
        link = (f'<a href="/item?t={quote(tok)}&days={days}&name={quote(n)}">'
                f'{_html.escape(n)}</a>')
        out.append([link, g, f"{min(100, c / scans * 100):.0f}%", fmt_t(t0), fmt_t(t1),
                    f"{ea*100:.1f}%", f"{emin*100:.0f}…{emax*100:.0f}%",
                    f"{b0:.2f}→{b1:.2f}", f"{a0:.2f}→{a1:.2f}", s7])
    return page(f"Кандидаты за {days} дн. ({len(out)})",
                [("", ["Позиция", "Игра", "В списке", "Первый", "Последний", "Выгода ср.",
                       "Мин…макс", "Заявка $", "Продажа $", "Продаж/нед"], out)],
                "«В списке» — доля сканов, где позиция проходила все фильтры. "
                "Нажмите на название — полная история позиции.")

@mm.app.route("/item")
def item():
    if not authed():
        return "forbidden", 403
    name, days = request.args.get("name", ""), days_arg()
    since = int(time.time()) - days * 86400
    r1 = q("""SELECT ts, game, bid, ask, edge, sales7, range7 FROM mm2
        WHERE name = %s AND ts > %s ORDER BY ts DESC LIMIT 400""", (name, since)) or []
    r2 = q("""SELECT ts, top_bid, my_bid, ask, profit, margin FROM tm_plan
        WHERE name = %s AND ts > %s ORDER BY ts DESC LIMIT 400""", (name, since)) or []
    s1 = [[fmt_t(t), g, f"{b:.2f}", f"{a:.2f}", f"{e*100:.1f}%", s, f"{r*100:.0f}%"]
          for t, g, b, a, e, s, r in r1]
    s2 = [[fmt_t(t), f"{tb:.2f}", f"{mb:.2f}", f"{a:.2f}", f"{p:.2f}", f"{m*100:.0f}%"]
          for t, tb, mb, a, p, m in r2]
    return page(_html.escape(name) + f" — {days} дн.",
                [("Сканер (MC, $)", ["Время", "Игра", "Заявка", "Продажа", "Выгода",
                                     "Продаж/нед", "Разброс"], s1),
                 ("План бота (rust.tm, ₽)", ["Время", "Верх. заявка", "Моя заявка",
                                             "Продажа", "Прибыль", "Маржа"], s2)],
                "Пропуски в истории сканера значат, что позиция в это время не проходила фильтры.")
@mm.app.route("/report")
def report_txt():
    """Весь анализ одним текстом. ?tg=1 — прислать в Telegram (удобно копировать)."""
    import sys
    if not authed():
        return "forbidden", 403
    L = [f"ОТЧЁТ {datetime.now(TZ).strftime('%d.%m %H:%M')}", "", "[СКИНЫ — сканер]",
         f"воронка: {mm.STATE.get('funnel')}", f"Glove Case: {mm.STATE.get('probe')}"]
    try:
        for g, n, h, e, s7, r, b, a, sc in mm.top_rows(12):
            L.append(f"{g} | {n} | +{e*100:.1f}% | {s7}/нед | ±{r*100:.0f}% | "
                     f"${b:.2f}→${a:.2f} | {h * mm.SCAN_MIN / 60:.0f}ч")
    except Exception as e:
        L.append(f"ошибка сканера: {type(e).__name__}")
    L += ["", "[СКИНЫ — бот rust.tm]", fmt_health(ST["health"]), fmt_plan(ST["plan"])]
    p = sys.modules.get("pools")
    if p:
        L += ["", f"[ПУЛЫ] планка Aave {p.ST.get('bench')}% | ошибка: {p.ST.get('error') or 'нет'}"]
        for title, key in (("крупные суммы", "eth"), ("малые суммы (L2)", "l2"), ("всплески", "spikes")):
            L.append(f"— {title}:")
            for r in (p.ST.get(key) or [])[:5]:
                L.append(f"  {r['project']} {r['chain']} {r['symbol']}: сейчас {r['base']}% | "
                         f"7д {r.get('avg7')}% | оценка {r.get('score')}% | TVL ${r['tvl']}M")
    lp = sys.modules.get("loops")
    if lp:
        L += ["", f"[ПЕТЛИ] займ: {lp.ST.get('borrow')} | ошибка: {lp.ST.get('error') or 'нет'}"]
        for r in (lp.ST.get("rows") or [])[:5]:
            lev = " ".join(f"{k}:{v}%" for k, v in r.items() if k.startswith("x"))
            L.append(f"  {r['sym']} {r['proj']} {r['chain']}: залог {r['y']}% займ {r['borrow']}% "
                     f"спред {r['spread']} | {lev}")
    ro = sys.modules.get("router")
    if ro and ro.STATE:
        st = ro.STATE
        L += ["", f"[РОУТЕР] {st.get('regime')} | капитал {ro.equity(st):.2f}$ | "
                  f"безопасный {st.get('safe')} | доля арбитража {st.get('max_share')}",
              f"  funding: {st.get('fund')} | позиции: {list(st.get('pos', {})) or 'нет'}"]
    text = "\n".join(L)
    if request.args.get("tg") == "1":
        for i in range(0, len(text), 3800):              # лимит Telegram ~4096 символов
            mm.tg(text[i:i + 3800])
        return "отправлено в Telegram", 200, {"Content-Type": "text/plain; charset=utf-8"}
    return text, 200, {"Content-Type": "text/plain; charset=utf-8"}
@mm.app.route("/myip")
def myip():
    """Внешний IP сервера — для привязки ключей бирж."""
    if not authed():
        return "forbidden", 403
    try:
        ip = requests.get("https://api.ipify.org", timeout=10).text
    except Exception as e:
        ip = f"ошибка {type(e).__name__}"
    return ip, 200, {"Content-Type": "text/plain; charset=utf-8"}

_ALL_SKIP_LAST = {"close", "pause", "resume", "test", "ask", "keys", "dump", "myip", "config", "all", "report",
                  "onchain"}                                   # /onchain без параметров честно отвечает 400 — не ошибка
_ALL_TEXT = ["/itog", "/health", "/xarb", "/balance", "/hunt", "/radar", "/onchain", "/shopp",
             "/tga/status", "/tok/status", "/model/free", "/stats", "/sys"]   # модули без /brief (/sys — перезапуски, 14.12)

@mm.app.route("/all")
def all_report():
    """Все модули одной страницей + проверка всех ссылок (код ответа, время). Ничего не меняет.
    ?links=0 — без проверки ссылок (быстрее)."""
    if not authed():
        return "forbidden", 403
    tok = request.args.get("t")
    cl = mm.app.test_client()
    rules = sorted({r.rule for r in mm.app.url_map.iter_rules()
                    if "GET" in r.methods and "<" not in r.rule and r.rule.startswith("/") and r.rule != "/"
                    and r.rule.rsplit("/", 1)[-1] not in _ALL_SKIP_LAST
                    and not r.rule.startswith(("/data", "/hedge"))})
    want = [r for r in rules if r.endswith("/brief")] + [r for r in _ALL_TEXT if r in rules]
    check = rules if request.args.get("links") != "0" else want
    got, bad = {}, []
    for r in check:
        t0 = time.time()
        try:
            resp = cl.get(r, query_string={"t": tok})
            code, body = resp.status_code, resp.get_data(as_text=True)
        except Exception as e:
            code, body = 500, f"{type(e).__name__}: {e}"
        ms = int((time.time() - t0) * 1000)
        got[r] = (code, ms, body)
        if code != 200 or ms > 10000:
            bad.append(r)
    L = [f"ВСЕ МОДУЛИ {datetime.now(TZ).strftime('%d.%m %H:%M')} · страниц проверено {len(check)}, "
         f"с ошибкой или >10 с: {len(bad)}"]
    for r in bad:
        c, ms, b = got[r]
        L.append(f"  ⚠️ {r} → {c}, {ms} мс: {b[:200].strip()}")
    for r in want:
        c, ms, b = got[r]
        b = b.strip()
        if len(b) > 3000:
            b = b[:3000] + " …(обрезано)"
        L += ["", f"===== {r}  [{c}, {ms} мс]", b]
    L += ["", "===== ПРОВЕРКА ССЫЛОК (маршрут → код, мс, размер)"]
    L += [f"{r} → {got[r][0]}, {got[r][1]}, {len(got[r][2])}" for r in check]
    return "\n".join(L), 200, {"Content-Type": "text/plain; charset=utf-8"}

if env("TM_ON", "0") == "1":                       # скины выключены (05.11); TM_ON=1 — включить бот rust.tm
    threading.Thread(target=loop, daemon=True).start()

if __name__ == "__main__":
    mm.app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
