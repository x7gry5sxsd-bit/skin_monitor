# xupbit.py — ШОРТ ПОСЛЕ ЛИСТИНГА НА UPBIT (фьючерсы Gate).
#   Идея (проверено на истории 14 мес., 86 случаев): перед стартом торгов монетой на корейской бирже Upbit её
#   разгоняют, после старта она падает. Шорт на Gate в момент старта, держим 3 дня: в плюсе 81% сделок, в среднем
#   +13%. С мая 2026 со всеми расходами (фандинг, комиссия 0,4%) и стопом 20% — около +7% на сделку.
#   Что делает: раз в XUP_EVERY_S (30 с) берёт список рынков Upbit. Появился новый рынок KRW-XXX → ждёт первой сделки
#   на Upbit → если на Gate есть фьючерс XXX_USDT — шорт на XUP_USD ($200) с плечом не выше XUP_LEV (3, изолированная
#   маржа) и сразу НА БИРЖЕ стоп +XUP_SL (20%) по справедливой цене. Через XUP_HOLD_H (72 ч) закрывает по рынку.
#   Тейка нет: прибыль в том, чтобы держать.
#   Страховка: раз в 30 с бот сам смотрит позицию; стоп на бирже пропал — ставит снова; цена выше стопа, а позиция
#   жива — закрывает сам; цена прошла 85% пути до ликвидации — закрывает сам.
#   Ограничения: позиций не больше XUP_MAX_POS (3); общий убыток модуля XUP_MAX_LOSS ($80) — пауза до /upbit/resume;
#   по монете на Gate уже есть позиция (например, автошорт) — пропуск; торги на Upbit начались больше XUP_LATE_H (6 ч)
#   назад (сервер был выключен) — только бумага.
#   Бумага: по КАЖДОМУ новому рынку (и пропущенному) пишет цену Gate на старте и через 1, 3 и 7 дней.
#   XUP_MODE: live (по умолчанию) — торгует; paper — только записывает; off — новых нет, открытые ведёт до конца.
#   Первый запуск: все рынки, что уже есть на Upbit, запоминает и не трогает — ждёт только новые.
#   Страницы (?t=STATS_TOKEN): /upbit — всё (JSON), /upbit/brief — коротко (&tg=1 — в Telegram),
#   /upbit/close?coin=XXX — закрыть сейчас, /upbit/pause, /upbit/resume.
#   v2 (03.11): + BITHUMB (вторая биржа Кореи, тот же эффект: на истории 78 листингов, стоп 20%, 72 ч, комиссия 0,4% —
#   +$13 на сделку, в плюсе 69%, обе половины периода в плюсе). Источники — XUP_SOURCES (upbit,bithumb). Одна монета
#   не шортится второй раз 5 дней (часто листинг на обеих биржах в одни дни). Первый запуск Bithumb — запоминает рынки.
#   v2.1 (04.11): БУМАГА «КОРЕЙСКАЯ ПЕРЕПЛАТА» — ничего не торгует. Раз в 5 мин: цена монеты на Upbit/Bithumb (KRW,
#   пересчёт по KRW-USDT той же биржи) против фьючерса Gate; переплата сверх обычной (медиана по всем монетам) ≥ XUP_PREM_MIN
#   (2%) → запись «шорт на Gate» и итог через 4 и 24 ч (комиссия 0,4% учтена; отдельно — со стопом 15%). На истории
#   14 мес.: +$4 на сделку без стопа, но при большей переплате хуже — поэтому сначала месяц бумаги. XUP_PREM=0 — выкл.
#   Страница /upbit/prem, итог — в /upbit/brief и раз в день в 9:00 (Иркутск) в Telegram.
#   v2.2 (04.11): КОРЕЙСКИЙ ПАМП — второй сигнал, торгует. Проверено на истории 14 мес. на ДВУХ биржах отдельно:
#   Upbit 289 сделок, +$7.8 на сделку $200, 12 из 13 мес. в плюсе; Bithumb 397 сделок, +$7.9, 13 из 14 (комиссия 0,4%,
#   стоп 20%, фандинг с мая учтён). Правило (по закрытому часу): на Upbit/Bithumb оборот часа ≥ XUP_PUMP_MULT (5) × средний
#   за 7 дней и ≥ $300 тыс., цена там за час ≥ +XUP_PUMP_UP (3%) и на XUP_PUMP_GAP (2%) больше, чем на Gate за тот же час
#   (гонят корейцы, а не весь мир); монета торгуется там и на Gate ≥ 14 дней; оборот фьючерса Gate ≥ $1 млн; цена там и
#   на Gate — одна монета (отношение 0,8–1,25). Вход — шорт на Gate через час после закрытия часа-сигнала (как в проверке),
#   держим 72 ч, стоп +20% на бирже (ведение — то же, что у листингов). Одна монета — раз в сутки.
#   Размер XUP_PUMP_USD ($100), позиций XUP_PUMP_POS (5, отдельно от листингов), общий убыток XUP_PUMP_LOSS ($60) → пауза
#   только памп (/upbit/resume?kind=pump). XUP_PUMP_MODE2 (по умолчанию live, с 30.11). XUP_PUMP=0 — выключить.
#   Бумага по КАЖДОМУ сигналу (и пропущенному): итог шорта через 24 и 72 ч (со стопом 20%) — /upbit/pump.
#   БУМАГА «ПРЕДУПРЕЖДЕНИЯ БИРЖ» (XUP_FLAGS=1): раз в 10 мин метки Upbit (предупреждение, скачки цены, взлёт оборота,
#   наплыв депозитов, разница с мировой ценой, много мелких счетов) и Bithumb (предупреждение). Новая метка → запись цены
#   Gate и итог шорта через 1, 24 и 72 ч. Ничего не торгует — копит историю, которой в открытых данных нет.
#   Итог всех бумаг — в /upbit/brief и раз в день в 9:00 (Иркутск) в Telegram.
#   v2.3 (09.11): ПАМП ВИДИТ «СПЯЩИЕ» МОНЕТЫ. Раньше список монет для слежения обновлялся раз в 6 ч и брал только
#   фьючерсы Gate с оборотом ≥ $1 млн — а памп случается как раз на тихих монетах (CYBER 06.11: за сутки до пампа
#   $0,04 млн на Gate) → сигнал пропускался. Теперь: каждый час слежу за ВСЕМИ монетами Upbit/Bithumb, у которых есть
#   фьючерс Gate; оборот ≥ $1 млн проверяется в момент сигнала (как было). Пропущенные свечи добираются сами.
#   Каждый кандидат и причина отсева — в /upbit/pump («отсев»), там же — сколько монет слежу и ошибок за час.
#   СВЯЗЬ С БИРЖАМИ: тревога «не вижу Upbit/Bithumb» — только после XUP_FAIL_N (5) неудачных опросов подряд (~2,5 мин),
#   а не от одного сбоя; когда связь вернулась — «✅ снова на связи». Последний удачный опрос — в /upbit/brief.
#   v2.4 (11.11): «КОРЕЙСКАЯ ПЕРЕПЛАТА» МОЖЕТ ТОРГОВАТЬ. XUP_PREM_MODE=live (по умолчанию paper — как раньше, только
#   бумага): на каждый сигнал переплаты — шорт на Gate $XUP_PREM_USD (60 = маржа $20 ×3), стоп +XUP_PREM_SL (15%) на
#   бирже, держу XUP_PREM_HOLD_H (24 ч), позиций ≤ XUP_PREM_POS (5), общий убыток XUP_PREM_LOSS ($30) → пауза только
#   переплаты (/upbit/resume?kind=prem). XUP_PREM_TP — тейк, доля (0 = без тейка; на бумаге 46 сделок: без тейка
#   +$4,3 на $200, с тейком 2% +$0,3 — тейк срезает редкие сильные падения, в которых вся прибыль). Тейк ведёт бот
#   (опрос раз в 30 с), стоп стоит на бирже. Бумага по всем сигналам пишется как раньше.
#   v2.6 (13.11): ЛИСТИНГ В ТРИ ХОДА. Проверка на истории 14 мес. (Upbit + Bithumb, 121 листинг, фьючерсы Gate, комиссия
#   0,4%, фандинг с мая учтён, стоп — по максимуму часа, сравнение со случайной монетой в те же часы):
#   • цена падает не 3 дня, а около 7: первые 3 дня +9,0% (случайная монета +0,4%), 3–7-й день ещё +5,6% (случайная
#     +1,1%), после 7-го дня — ноль;
#   • стоп 20% вредит: если за первые сутки цена выросла (шорт в минусе), дальше она падает сильнее всего — в среднем
#     на 13–20% за следующие 6 дней, в плюсе 89% таких случаев;
#   • поэтому: ХОД 1 — шорт XUP_USD ($200) на старте торгов (как было); ХОД 2 — через XUP_ADD_H (24 ч) после входа, если
#     цена не ниже входа, добор XUP_ADD_USD ($100): на истории 19 доборов, в плюсе 89%, +$14 на добор, худший −$3;
#     ХОД 3 — держим всё XUP_HOLD_H (168 ч) от входа; стоп XUP_SL (28%) от СРЕДНЕЙ цены входа (после добора стоп
#     переставляется на бирже; 28% — самый широкий стоп, при котором плечо остаётся 3).
#   Итог на событие: было +$11,9 → стало +$21,4 (случайная монета по тем же правилам: +$1,3 → +$4,5, то есть сверх
#   рынка +$10,6 → +$16,9); месяцев в плюсе: было 10 из 14 → 12 из 14; худшее событие −$62 (было −$51).
#   Позиций XUP_MAX_POS теперь 5 (при 7 днях их одновременно больше). Старые открытые позиции живут по своим
#   правилам (срок и стоп записаны в позиции, добора у них нет). XUP_ADD_USD=0 — без добора; XUP_HOLD_H=72 и
#   XUP_SL=0.20 — как было. У пампа свои стоп и срок: XUP_PUMP_SL (20%), XUP_PUMP_HOLD_H (72 ч) — как раньше.
#   v2.5 (11.11): «МЕТКИ UPBIT» МОГУТ ТОРГОВАТЬ. XUP_FLAG_MODE=live (по умолчанию paper): новая метка Upbit из списка
#   XUP_FLAG_SET (взлёт оборота, наплыв депозитов, разница с мировой ценой, скачки цены, много мелких счетов) у монеты
#   с фьючерсом Gate (оборот ≥ XUP_FLAG_VOL, $200 тыс.) → шорт $XUP_FLAG_USD (60 = маржа $20 ×3), стоп +XUP_FLAG_SL
#   (20%) на бирже, держу XUP_FLAG_HOLD_H (72 ч), позиций ≤ XUP_FLAG_POS (5), общий убыток XUP_FLAG_LOSS ($30) →
#   пауза только меток (/upbit/resume?kind=flag). Бумага 05–08.11: 38 шортов на 72 ч, +8,4% на сделку против −1,0% у
#   случайных монет в те же часы, в плюсе 76% — но это 4 дня, поэтому размер малый. Метка «предупреждение» не торгуется.
#   v2.7 (22.11): ПО ПРОВЕРКЕ ПРОТИВ РЫНКА (июль–ноябрь 2026, свечи Upbit/Bithumb/Gate, фандинг и комиссия 0,4% учтены):
#   • ЛИСТИНГ — самое сильное, что есть: 46 листингов, держим 7 дней, стоп 28%, с добором +14,3% на сделку (t=4,2),
#     в плюсе 78%, сверх «средней монеты» +9,6%, обе половины периода в плюсе. Размер XUP_USD $200 → $300, добор
#     XUP_ADD_USD $100 → $150 (маржа на листинг до $150 при ×3). На истории: ≈ +$320 в месяц, худшая просадка ≈ −$350.
#     Вернуть как было: XUP_USD=200, XUP_ADD_USD=100.
#   • ПАМП: цена сверх рынка +5,8% за 72 ч, но шорт после пампа платит фандинг ≈ −4% → итог ≈ +1,7% (t=1,2) — пока бумага.
#   • МЕТКИ: сверх рынка ≈ 0 — вживую по умолчанию выключены (XUP_FLAG_SET), бумага остаётся.
#   • Бумага пампа, меток и переплаты теперь считает и фандинг (раньше — только цену и комиссию).
#   v2.8 (23.11): ТЕХРАБОТЫ БИРЖИ. Bithumb на техработах отдаёт вместо списка рынков {"status": 999, "data": {...}} —
#   раньше это падало ошибкой «'str' object has no attribute 'get'» и шло в тревогу «не вижу Bithumb» каждые 3 ч.
#   Теперь: одно сообщение «Bithumb на техработах до ЧЧ:ММ по Корее (ЧЧ:ММ по Иркутску)», без повторов до конца
#   окна; любой другой ответ не-списком — понятная ошибка. Известные рынки во время сбоя не трогаются (как и раньше),
#   поэтому после возврата биржи «новыми» считаются только рынки, которых действительно не было.
#   Памп: 2 часа после возврата биржи (сбой ≥ 30 мин) сигналы этой биржи не ищем — первые часы торгов искажены
#   (нет предыдущей свечи, оборот догоняет). Строка «Метки вживую» честно пишет, если типы меток не выбраны.
#   v2.9 (28.11, аудит): ФОРМУЛА БУМАГИ. Доходность шорта считалась как «вход / цена − 1» — это завышало итоги
#   переплаты, пампа, меток и «шорт по бумаге 1д/3д/7д» в 1,4–1,7 раза. Теперь везде «1 − цена / вход»
#   (так же, как в живом учёте). Старые записанные итоги не пересчитываются — сравнивать только новые.
#   v3.0 (28.11): ПРОВЕРКА НА ИСТОРИИ 111 ЛИСТИНГОВ (25.10.2025–27.11.2026, ~8 в месяц). • ВХОД С ЗАДЕРЖКОЙ: в первый час
#   торгов в Корее монета на Gate ещё растёт (вход сразу: +7,2% на сделку, худший ход против +162%); вход через час:
#   +13–14%, худший ход +63%. XUP_DELAY_H (1) — сколько часов после начала торгов ждать. • ВТОРАЯ БИРЖА: та же монета
#   на второй корейской бирже в течение 5 дней (+9,8% на истории, 24 случая) — к открытому шорту добор XUP_ADD2_USD
#   ($150) без условия по цене; шорта нет — открываю новый (XUP_SECOND=0 — как раньше, пропуск). • COINONE И KORBIT —
#   по желанию в XUP_SOURCES (coinone, korbit), ТОЛЬКО БУМАГА: их историю проверить не удалось (API закрыт для
#   среды проверки), начало торгов = момент появления рынка в списке + задержка.
#   v3.2 (06.12): КТО ЗАКРЫЛ. Все живые шорты с 18.11 закрылись «на бирже» без стопа бота (памп — на +8…11%).
#   Теперь к записи добавляется метка Gate из истории закрытий (app/web/api…) и размер позиции на бирже, если он
#   не совпал с нашим (позиции модулей на одной монете в одиночном режиме складываются).
#   v3.3 (16.12, решение владельца): • КРУПНЫЕ МОНЕТЫ НЕ ШОРТИМ ПО ЛИСТИНГУ. Эффект листинга проверен на мелких новых монетах;
#   у крупных (BNB, QNT 15.12) перевес не проверялся, а риск на сделку больше. Монета в топ-XUP_BIG_RANK (50) по капитализации
#   CoinGecko (список раз в сутки) — новый листинговый шорт и добор на втором листинге не делаются, только бумага.
#   Открытые позиции ведутся как раньше. Списка нет (CoinGecko не ответил ни разу) — запасной список крупнейших монет.
#   • Позиция исчезла с биржи без тейка/стопа бота — «закрыта владельцем на Gate» (владелец подтвердил: это его закрытия).
import os, time, json, threading, logging, statistics
from datetime import datetime, timezone
from decimal import Decimal
from flask import jsonify, request
import mm_scanner as mm
import xpaper
import xexec_api as api
import requests

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xupbit v3.4 · 18.12"

def skew_block():
    """(18.12, «да» владельца) Ограничение перекоса из правил 16.12 (xreg.short_block): при страхе/жадности < 15 и перекосе
    живых шортов > 100% капитала новый шорт не открывается. Открытые позиции и размеры не меняются. Нет xreg — не мешает."""
    import sys as _sys
    R = _sys.modules.get("xreg")
    try: return R.short_block() if R and hasattr(R, "short_block") else None
    except Exception: return None

MODE = env("XUP_MODE", "live").lower()                 # live | paper | off
LIVE = MODE == "live"
USD = float(env("XUP_USD", "300"))                     # размер позиции, $ (маржа = USD / плечо); v2.7: было 200
LEV = int(float(env("XUP_LEV", "3")))                  # плечо не выше
SL = float(env("XUP_SL", "0.28"))                      # стоп листинга: цена выше средней цены входа на 28% (v2.6; было 20%)
HOLD_H = float(env("XUP_HOLD_H", "168"))               # листинг держим 7 дней (v2.6; было 3)
MAX_POS = int(env("XUP_MAX_POS", "5"))                 # (v2.6; было 3 — при 7 днях позиций одновременно больше)
ADD_USD = float(env("XUP_ADD_USD", "150"))             # (v2.6) добор к шорту листинга, $; 0 — без добора; v2.7: было 100
ADD_H = float(env("XUP_ADD_H", "24"))                  # через сколько часов после входа решаю про добор
ADD_MIN = float(env("XUP_ADD_MIN", "0"))               # добираю, если цена не ниже входа × (1 + это)
ADD_WIN_H = 3                                          # бот не работал дольше этого после срока — добор пропускаю
MAX_LOSS = float(env("XUP_MAX_LOSS", "80"))            # общий убыток модуля, $ → пауза
LATE_H = float(env("XUP_LATE_H", "6"))                 # торги на Upbit идут дольше — не входим (только бумага)
EVERY = float(env("XUP_EVERY_S", "30"))
FAIL_N = int(env("XUP_FAIL_N", "5"))                    # тревога «не вижу биржу» — после стольких неудачных опросов подряд
LIQ_GUARD = 0.85
BASE = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}   # у Bithumb v1 — тот же формат
EXTRA = {"coinone": "https://api.coinone.co.kr/public/v2/markets/KRW",                # (v3.0) только бумага
         "korbit": "https://api.korbit.co.kr/v2/currencyPairs"}
NAME = {"upbit": "Upbit", "bithumb": "Bithumb", "coinone": "Coinone", "korbit": "Korbit"}
SOURCES = [x.strip() for x in env("XUP_SOURCES", "upbit,bithumb").split(",") if x.strip() in BASE or x.strip() in EXTRA]
PAPER_SRC = {s for s in SOURCES if s in EXTRA}           # (v3.0) по этим биржам — только бумага
DELAY_H = float(env("XUP_DELAY_H", "1"))               # (v3.0) вход через столько часов после начала торгов в Корее
SECOND = env("XUP_SECOND", "1") == "1"                 # (v3.0) листинг той же монеты на второй бирже — добор/вход
ADD2_USD = float(env("XUP_ADD2_USD", "150"))           # (v3.0) добор к открытому шорту на втором листинге, $
BIG_RANK = int(env("XUP_BIG_RANK", "50"))              # (v3.3) топ-N по капитализации — листинг не шортим (0 — выкл.)
BIG_FALLBACK = {"BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "TRX", "TON", "LINK", "AVAX", "DOT", "LTC", "BCH",
                "SHIB", "XLM", "SUI", "HBAR", "UNI", "NEAR", "APT", "ICP", "ETC", "XMR", "HYPE", "POL", "ATOM"}
AGAIN_D = 5                                            # одну монету — не чаще раза в 5 дней (листинг на двух биржах)
PREM_ON = env("XUP_PREM", "1") == "1"                  # бумага «корейская переплата»
PREM_MIN = float(env("XUP_PREM_MIN", "0.02"))          # переплата сверх обычной, доля
PREM_EVERY = 300                                       # раз в 5 мин
PREM_VOL = 1e6                                         # оборот фьючерса Gate за сутки от $1 млн
PREM_COST = 0.4                                        # комиссия на круг, % (как в проверке на истории)
PUMP_ON = env("XUP_PUMP", "1") == "1"                  # корейский памп
PUMP_MODE = env("XUP_PUMP_MODE2", "live").lower()      # (30.11) ЖИВОЙ: бумага 22 сделки +9,9%, история 686 сделок. Новая переменная —
                                                       #   старая XUP_PUMP_MODE=paper в Render больше не действует; назад на бумагу: XUP_PUMP_MODE2=paper
PUMP_LIVE = PUMP_MODE == "live"
PUMP_USD = float(env("XUP_PUMP_USD", "100"))
PUMP_POS = int(env("XUP_PUMP_POS", "5"))
PUMP_LOSS = float(env("XUP_PUMP_LOSS", "60"))
PUMP_MULT = float(env("XUP_PUMP_MULT", "5"))           # оборот часа ≥ 5× среднего часа за 7 дней
PUMP_UP = float(env("XUP_PUMP_UP", "0.03"))            # цена на корейской бирже за час ≥ +3%
PUMP_GAP = float(env("XUP_PUMP_GAP", "0.02"))          # и на 2% больше хода Gate за тот же час
PUMP_MINV = 3e5                                        # оборот часа там ≥ $300 тыс.
PUMP_GVOL = 1e6                                        # фьючерс Gate: оборот за сутки ≥ $1 млн
PUMP_AGE_D = 14                                        # и там, и на Gate торгуется не меньше 14 дней
PUMP_COOL_H = 24                                       # одна монета — раз в сутки
PUMP_DELAY_S = 7200                                    # вход: конец следующего часа после часа-сигнала (как в проверке)
PUMP_COST = 0.4                                        # комиссия на круг для бумаги, %
PUMP_SL = float(env("XUP_PUMP_SL", "0.20"))            # (v2.6) у пампа свои стоп и срок — как в его проверке на истории
PUMP_HOLD_H = float(env("XUP_PUMP_HOLD_H", "72"))
PREM_MODE = env("XUP_PREM_MODE", "paper").lower()      # (v2.4) live | paper — торговать ли переплату
PREM_LIVE = PREM_MODE == "live"
PREM_USD = float(env("XUP_PREM_USD", "60"))            # размер позиции, $ (маржа $20 при ×3)
PREM_POS = int(env("XUP_PREM_POS", "5"))
PREM_LOSS = float(env("XUP_PREM_LOSS", "30"))
PREM_SL = float(env("XUP_PREM_SL", "0.15"))
PREM_HOLD_H = float(env("XUP_PREM_HOLD_H", "24"))
PREM_TP = float(env("XUP_PREM_TP", "0"))               # тейк, доля; 0 — без тейка (как в бумаге)
FLAG_MODE = env("XUP_FLAG_MODE", "paper").lower()      # (v2.5) live | paper — торговать ли метки Upbit
FLAG_LIVE = FLAG_MODE == "live"
FLAG_USD = float(env("XUP_FLAG_USD", "60"))
FLAG_POS = int(env("XUP_FLAG_POS", "5"))
FLAG_LOSS = float(env("XUP_FLAG_LOSS", "30"))
FLAG_SL = float(env("XUP_FLAG_SL", "0.20"))
FLAG_HOLD_H = float(env("XUP_FLAG_HOLD_H", "72"))
FLAG_VOL = float(env("XUP_FLAG_VOL", "200000"))        # оборот фьючерса Gate за сутки, $
# 21.11: вживую — только сильные типы. Бумага «предупреждения бирж», шорт $200 на 72 ч: скачки цены +$40,7 (34 случая),
#   разница с мировой ценой +$31,0 (36), наплыв депозитов +$15,1 (66); взлёт оборота +$13,4 (97) — самый частый и слабый,
#   он забивал 5 мест; много мелких счетов — 7 случаев, за 24 ч минус. Бумага по всем типам пишется как раньше.
# v2.7 (22.11): вживую метки по умолчанию НЕ торгуются. Проверка против рынка Gate (последние 100 меток, 15–21.11):
#   «наплыв депозитов» сверх рынка +0,1% за 24 ч, «взлёт оборота» −3,3%, «разница с мировой ценой» +0,8% (6 случаев),
#   «скачки цены» +4,2% (t=1,8, 17 случаев) — плюс на бумаге давало падение всего рынка, а не метка. Бумага — как раньше.
#   Вернуть: XUP_FLAG_SET=скачки цены (или список через запятую).
FLAG_SET = {x.strip() for x in env("XUP_FLAG_SET", "").split(",") if x.strip()}
KINDS = {
    "listing": dict(ru="листинг", by="по листингам", gen="листингов", live=LIVE, mode=MODE, usd=USD, pos=MAX_POS,
                    loss=MAX_LOSS, sl=SL, hold=HOLD_H, tp=0, tot="tot", paused="paused", q=""),
    "pump": dict(ru="памп", by="по пампу", gen="пампа", live=PUMP_LIVE, mode=PUMP_MODE, usd=PUMP_USD, pos=PUMP_POS,
                 loss=PUMP_LOSS, sl=PUMP_SL, hold=PUMP_HOLD_H, tp=0, tot="tot_pump", paused="paused_pump", q="?kind=pump"),
    "prem": dict(ru="переплата", by="по переплате", gen="переплаты", live=PREM_LIVE, mode=PREM_MODE, usd=PREM_USD,
                 pos=PREM_POS, loss=PREM_LOSS, sl=PREM_SL, hold=PREM_HOLD_H, tp=PREM_TP, tot="tot_prem",
                 paused="paused_prem", q="?kind=prem"),
    "flag": dict(ru="метка", by="по меткам", gen="меток", live=FLAG_LIVE, mode=FLAG_MODE, usd=FLAG_USD, pos=FLAG_POS,
                 loss=FLAG_LOSS, sl=FLAG_SL, hold=FLAG_HOLD_H, tp=0, tot="tot_flag", paused="paused_flag",
                 q="?kind=flag")}
FLAGS_ON = env("XUP_FLAGS", "1") == "1"                # бумага «предупреждения бирж»
FLAGS_EVERY = 600
CAUTION_RU = {"PRICE_FLUCTUATIONS": "скачки цены", "TRADING_VOLUME_SOARING": "взлёт оборота",
              "DEPOSIT_AMOUNT_SOARING": "наплыв депозитов", "GLOBAL_PRICE_DIFFERENCES": "разница с мировой ценой",
              "CONCENTRATION_OF_SMALL_ACCOUNTS": "много мелких счетов"}
GTF = "https://api.gateio.ws/api/v4/futures/usdt"
TXT = "t-xup"
log = logging.getLogger("xupbit")
L = {}
LOCK = threading.RLock()

class Skip(Exception):
    pass

def lt(t=None, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime((time.time() if t is None else t) + 3600))

FUND_SKIP = float(env("XUP_FUND_SKIP", "2.0"))          # (04.12) фандинг хуже −2% в сутки (за прошлые сутки или по текущей ставке) — не шортим
PAUSE_UP = os.getenv("XUP_PAUSE_UP", "0").strip() == "1"   # (06.12) пауза памп-шорта в растущем рынке; по умолчанию только запись
FUND_EXIT = float(env("XUP_FUND_EXIT", "20.0"))         # (04.12) за последние сутки фандинг съел ≥ 20% позиции — аварийно закрываю (RITUAL: −54% за 40 ч)

def say(text, live=None, kind=None):
    """(04.12) Подпись по виду сделки, чтобы не путать: ПАМП-ШОРТ, ЛИСТИНГ-ШОРТ, ПЕРЕПЛАТА, МЕТКИ, ЛОНГ ДО СТАРТА."""
    live = LIVE if live is None else live
    low = text.lower()
    if kind is None:
        kind = ("pump" if "памп" in low else "prem" if "переплат" in low else "flag" if ("метк" in low or "предупрежд" in low) else
                "pre" if "до старта" in low else "listing" if "листинг" in low else "")
    lab = {"pump": "ПАМП-ШОРТ", "listing": "ЛИСТИНГ-ШОРТ", "prem": "ПЕРЕПЛАТА-ШОРТ", "flag": "МЕТКИ UPBIT", "pre": "ЛОНГ ДО СТАРТА"}.get(kind, "КОРЕЯ")
    mm.tg((f"💰🇰🇷 {lab} · ЖИВОЙ: " if live else f"🧪🇰🇷 {lab} · бумага: ") + text)

def fund_day(coin, q=None, d=None, now=None):
    """(04.12) Фандинг для шорта, % в сутки: (за прошлые 24 ч, по текущей ставке в пересчёте на сутки). Минус — шорт платит."""
    now = now or time.time()
    past = fund_short(coin, now - 86400, now)
    cur = None
    try:
        if q is not None and d is not None:
            iv = max(1.0, float(d.get("funding_interval") or 28800) / 3600)
            cur = round(float(q.get("fund") or 0) * (24 / iv) * 100, 3)
    except Exception:
        cur = None
    return past, cur

# ---------- состояние ----------
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'upbit_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("known", []), ("wait", {}), ("pos", {}), ("done", []), ("ev", []), ("paused", ""),
                 ("tot", {"n": 0, "sl": 0, "time": 0, "other": 0, "pnl": 0.0}), ("warned", {}), ("recent", {}),
                 ("tot_pump", {"n": 0, "sl": 0, "time": 0, "other": 0, "pnl": 0.0}), ("paused_pump", ""),
                 ("pump_sig", []), ("pump_cool", {}), ("flags", {}), ("fev", []), ("pump_skip", []),
                 ("upfail", {}), ("up_ok", {}), ("paused_prem", ""), ("paused_flag", ""),
                 ("tot_flag", {"n": 0, "sl": 0, "time": 0, "other": 0, "pnl": 0.0}),
                 ("tot_prem", {"n": 0, "sl": 0, "time": 0, "other": 0, "pnl": 0.0})):
        L.setdefault(k, v)
    if "known_by" not in L:                            # v1 → v2: известные рынки и ожидания были только Upbit
        L["known_by"] = {"upbit": L.get("known") or []}
        L["wait"] = {(k if "|" in k else "upbit|" + k): v for k, v in (L.get("wait") or {}).items()}
    L["loaded"] = 1

def save():
    if not L.get("loaded"):
        return
    try:
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('upbit_v1', %s)
                    ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))
    except Exception:
        log.exception("xupbit save")

# ---------- Upbit (публично) ----------
class Maint(Exception):
    """Биржа на техработах: вместо данных — объявление (Bithumb: {"status": 999, "data": {"maintenanceEndAt": ...}})."""
    def __init__(self, src, end=""):
        self.src, self.end = src, end
        super().__init__(f"{NAME.get(src, src)} на техработах" + (f" до {end} по Корее" if end else ""))

def maint_end_ts(end):
    """Конец техработ «2026-11-23 07:30» (время Кореи, UTC+9) → время UTC (с) или None."""
    try:
        return int(datetime.strptime(end[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp()) - 9 * 3600
    except Exception:
        return None

def up_get(path, src="upbit", **p):
    r = api.S.get(BASE[src] + path, params=p, timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    d = r.json()
    if isinstance(d, dict) and ("status" in d or "error" in d):     # у v1 обычный ответ — список, это объявление
        x = d.get("data") if isinstance(d.get("data"), dict) else {}
        if str(d.get("status")) == "999" or x.get("maintenanceStartAt") or x.get("maintenanceEndAt"):
            raise Maint(src, str(x.get("maintenanceEndAt") or ""))
        raise RuntimeError(f"{NAME.get(src, src)}: необычный ответ {str(d)[:80]}")
    return d

def krw_markets(src):
    if src in EXTRA:                                   # (v3.0) Coinone, Korbit — свой формат ответа
        r = api.S.get(EXTRA[src], timeout=15)
        r.raise_for_status()
        d = r.json()
        if isinstance(d, dict):
            rows = d.get("markets") or d.get("data") or []
        else:
            rows = d if isinstance(d, list) else []
        out = set()
        for x in rows if isinstance(rows, list) else []:
            if not isinstance(x, dict):
                continue
            if src == "coinone":
                c = x.get("target_currency")
                if c and str(x.get("quote_currency", "KRW")).upper() == "KRW":
                    out.add("KRW-" + str(c).upper())
            else:
                sym = str(x.get("symbol") or "")
                if sym.lower().endswith("_krw") and str(x.get("status", "launched")).lower() in ("launched", "trading", "open", ""):
                    out.add("KRW-" + sym.split("_")[0].upper())
        if not out:
            raise RuntimeError(f"{NAME[src]}: не разобрал список рынков ({str(d)[:80]})")
        return out
    d = up_get("/market/all", src) or []
    if not isinstance(d, list):
        raise RuntimeError(f"{NAME.get(src, src)}: вместо списка рынков пришло {str(d)[:80]}")
    return {x["market"] for x in d if isinstance(x, dict) and str(x.get("market", "")).startswith("KRW-")}

def up_started(market, src="upbit"):
    """Когда на бирже была первая сделка: время (с) или None — торги ещё не начались."""
    if src in EXTRA:                                   # (v3.0) у Coinone/Korbit — момент появления рынка в списке
        return (L.get("wait") or {}).get(f"{src}|{market}") or int(time.time())
    t = up_get("/ticker", src, markets=market)
    if not t or not float(t[0].get("acc_trade_price_24h") or 0) > 0:
        return None
    c = up_get("/candles/minutes/60", src, market=market, count=200) or []
    if len(c) >= 200:                                  # 200 часовых свечей и больше — торгуется давно
        return int(time.time()) - 200 * 3600
    if not c:
        return int(time.time())
    first = min(x["candle_date_time_utc"] for x in c)  # самая старая часовая свеча — час начала торгов
    return int(datetime.strptime(first[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())

# ---------- Gate ----------
def rnd(x, tick):
    try:
        t = Decimal(str(tick))
    except Exception:
        t = Decimal(0)
    if t <= 0:
        return float(f"{x:.8g}")
    return float((Decimal(str(x)) / t).quantize(Decimal(1)) * t)

def ps(x):
    return format(Decimal(str(x)).normalize(), "f")

def gt_ticker(coin):
    r = api.S.get(f"{GTF}/tickers", params={"contract": f"{coin}_USDT"}, timeout=15)
    d = r.json() if r.status_code == 200 else None
    if not d or not isinstance(d, list) or not float(d[0].get("last") or 0) > 0:
        return None
    x = d[0]
    return {"last": float(x["last"]), "fair": float(x.get("mark_price") or 0) or float(x["last"]),
            "fund": float(x.get("funding_rate") or 0), "chg": float(x.get("change_percentage") or 0) / 100}

def fund_short(coin, t0, t1):
    """(v2.7) Фандинг, который шорт получил (+) или заплатил (−) за (t0, t1], в % от суммы. Нет данных — 0."""
    try:
        r = api.S.get(f"{GTF}/funding_rate", params={"contract": f"{coin}_USDT", "limit": 1000, "from": int(t0),
                                                     "to": int(t1)}, timeout=15)
        d = r.json() if r.status_code == 200 else []
        return round(sum(float(x.get("r") or 0) for x in d or [] if t0 < int(x.get("t") or 0) <= t1) * 100, 3)
    except Exception:
        return 0.0

def gt_contract(coin):
    r = api.S.get(f"{GTF}/contracts/{coin}_USDT", timeout=15)
    d = r.json() if r.status_code == 200 else None
    if not isinstance(d, dict) or not d.get("quanto_multiplier"):
        raise Skip("на Gate нет фьючерса")
    if d.get("in_delisting"):
        raise Skip("фьючерс Gate снимается с торгов")
    return d

def gt_positions():
    out = {}
    for x in api.gt("GET", "/futures/usdt/positions") or []:
        if float(x.get("size") or 0) != 0:
            out[x.get("contract", "")[:-5]] = x
    return out

def stop_find(coin):
    return [x.get("id") for x in api.gt("GET", "/futures/usdt/price_orders",
                                        {"status": "open", "contract": f"{coin}_USDT"}) or []]

def stop_place(p):
    """Стоп на бирже: справедливая цена ≥ стопа → закрыть всю позицию по рынку. Вернёт True, если он виден."""
    try:
        api.gt("DELETE", "/futures/usdt/price_orders", {"contract": f"{p['coin']}_USDT"})
    except Exception:
        pass
    api.gt("POST", "/futures/usdt/price_orders", body={
        "initial": {"contract": f"{p['coin']}_USDT", "size": 0, "price": "0", "close": True, "tif": "ioc",
                    "reduce_only": True, "text": TXT},
        "trigger": {"strategy_type": 0, "price_type": 1, "price": ps(rnd(p["sl"], p["tick"])), "rule": 1,
                    "expiration": 5 * 86400},
        "order_type": "close-short-position"})
    time.sleep(1)
    return bool(stop_find(p["coin"]))

def closed_info(coin, t0):
    for x in api.gt("GET", "/futures/usdt/position_close", {"contract": f"{coin}_USDT", "limit": 10}) or []:
        if x.get("side") == "short" and float(x.get("time") or 0) >= t0 - 5:
            return (float(x.get("long_price") or 0) or None,
                    float(x["pnl"]) if x.get("pnl") is not None else None, str(x.get("text") or ""),
                    x.get("max_size"))                 # (v2.9) кто закрыл и какой была позиция на бирже
    return None

# ---------- события и вход ----------
def new_event(market, src, t_start, now):
    coin = market[4:]
    e = {"coin": coin, "src": src, "t_seen": int(now), "t_start": int(t_start), "late_h": round((now - t_start) / 3600, 1)}
    try:
        q = gt_ticker(coin)
    except Exception:
        q = None
    if q:
        e.update({"px": q["last"], "fund": q["fund"], "chg24": q["chg"], "hi": q["last"], "after": {}})
    L["ev"] = (L["ev"] + [e])[-200:]
    return e, q

def big_caps(now=None):
    """(v3.3) Символы топ-BIG_RANK по капитализации CoinGecko; обновляю раз в сутки, при сбое — прошлый или запасной список."""
    now = now or time.time()
    if L.get("big") and now - L.get("big_t", 0) < 86400:
        return set(L["big"])
    try:
        d = requests.get("https://api.coingecko.com/api/v3/coins/markets", timeout=20, headers={"User-Agent": "Mozilla/5.0"},
                         params={"vs_currency": "usd", "order": "market_cap_desc", "per_page": max(1, BIG_RANK), "page": 1}).json()
        syms = [(x.get("symbol") or "").upper() for x in d if isinstance(x, dict)]
        if len(syms) >= BIG_RANK * 0.8:
            L["big"], L["big_t"], L["big_err"] = syms, int(now), None
            return set(syms)
        L["big_err"] = f"CoinGecko: {str(d)[:80]}"
    except Exception as x:
        L["big_err"] = f"CoinGecko: {str(x)[:80]}"
    L["big_t"] = int(now) - 86400 + 3600                  # повтор через час
    return set(L.get("big") or BIG_FALLBACK)

def kind_of(p):
    return p.get("kind", "listing")

def try_open(e, q, now, kind="listing"):
    coin, K = e["coin"], KINDS[kind]
    live, usd, mode, slp = K["live"], K["usd"], K["mode"], K["sl"]
    if kind == "listing" and e.get("src") in PAPER_SRC:  # (v3.0) Coinone/Korbit — только бумага
        live = False
    if not q:
        raise Skip("на Gate нет фьючерса")
    if mode == "off":
        raise Skip("модуль выключен (XUP_MODE=off)" if kind == "listing" else f"{K['ru']}: выключено")
    paused = L.get(K["paused"])
    if paused:
        raise Skip(f"пауза: {paused}")
    if kind == "listing" and e["late_h"] > LATE_H:
        raise Skip(f"торги на {NAME[e['src']]} начались {e['late_h']:.0f} ч назад — поздно, только бумага")
    if kind == "listing" and BIG_RANK > 0 and coin in big_caps(now):   # (v3.3) крупные — только бумага, и без добора
        raise Skip(f"крупная монета (топ-{BIG_RANK} по капитализации): эффект листинга проверен на мелких — только бумага")
    if coin in L["pos"]:
        p0 = L["pos"][coin]
        if (kind == "listing" and SECOND and kind_of(p0) == "listing" and p0.get("src") != e.get("src")
                and "add" not in p0 and ADD2_USD > 0 and (p0["mode"] == "live") == live):
            p0["add_at"], p0["add2"] = int(now), e.get("src")           # (v3.0) второй листинг — добор сейчас
            raise Skip(f"шорт уже открыт (листинг на {NAME.get(p0.get('src'), '?')}) — добираю ${ADD2_USD:.0f} на втором листинге")
        raise Skip("по монете уже открыт шорт этого модуля")
    if kind == "listing" and not SECOND and now - (L.get("recent") or {}).get(coin, 0) < AGAIN_D * 86400:
        raise Skip(f"уже шортили меньше {AGAIN_D} дней назад (листинг на другой бирже)")
    lim = K["pos"]
    mine = sum(1 for x in L["pos"].values() if kind_of(x) == kind)
    if mine >= lim:
        raise Skip(f"уже {mine} позиции ({K['ru']}) — лимит {lim}")
    rg = None
    try:                                                  # (06.12) режим рынка: корейский памп-шорт в «росте» на истории −0,8%/−1,5% (обе половины)
        import xregime
        rg = xregime.current().get("режим")
    except Exception:
        pass
    e["regime"] = rg
    if kind == "pump" and rg == "рост" and PAUSE_UP:
        raise Skip("пауза: растущий рынок (XUP_PAUSE_UP=1; на истории памп-шорт в росте −0,8%/−1,5%, в остальное время +8%)")
    d = gt_contract(coin)
    cs, mmr = float(d["quanto_multiplier"]), max(0.0, float(d.get("maintenance_rate") or 0.005))
    fpast, fcur = fund_day(coin, q, d, now)               # (04.12) защита от дорогого фандинга
    if fpast <= -FUND_SKIP or (fcur is not None and fcur <= -FUND_SKIP):
        raise Skip(f"фандинг дорогой для шорта: за сутки {fpast:+.2f}%, по текущей ставке {fcur if fcur is not None else 0:+.2f}% в сутки "
                   f"(порог −{FUND_SKIP:g}%; на истории пропуск таких входов поднял результат пампа с +1,9% до +2,8% на сделку)")
    px = q["last"]
    lev = max(1, min(LEV, int(float(d.get("leverage_max") or LEV)), int(1 / (slp + 0.03 + mmr + 0.002))))
    n = int(usd / (px * cs))
    minv = max(1, int(float(d.get("order_size_min") or 1)))
    if n < minv:
        raise Skip(f"1 контракт ≈${px * cs * minv:.0f} — больше позиции ${usd:.0f}")
    if d.get("order_size_max"):
        n = min(n, int(float(d["order_size_max"])))
    tick = d.get("order_price_round")
    p = {"coin": coin, "src": e["src"], "t": int(now), "t_start": e["t_start"], "px": px, "n": n, "cs": cs, "lev": lev, "tick": tick,
         "sl": rnd(px * (1 + slp), tick), "hi": px, "mode": "live" if live else "paper", "fund0": q["fund"],
         "chg24": q["chg"], "seen": 0, "kind": kind, "slp": slp, "hold_h": K["hold"]}
    p["regime"] = e.get("regime")
    try:                                               # (06.12) только запись: вероятность касания +10% за 24 ч по модели xfree на входе
        import xfree
        r_ = next((r for r in xfree.L.get("last") or [] if r["coin"] == coin), None)
        if r_ and time.time() - xfree.L.get("t", 0) < 2 * 3600: p["xfr_up"] = r_["up"]
    except Exception:
        pass
    try:                                               # (05.12) только запись: соотношение лонг/шорт по счетам толпы на Gate на входе
        cs_ = api.S.get(f"{GTF}/contract_stats", params={"contract": f"{coin}_USDT", "interval": "1h", "limit": 2}, timeout=10).json()
        if isinstance(cs_, list) and cs_:
            p["crowd_ls"] = round(float(cs_[-1].get("lsr_account") or 0), 3)
    except Exception:
        pass
    if K["tp"] > 0:
        p["tpp"], p["tp"] = K["tp"], rnd(px * (1 - K["tp"]), tick)
    if e.get("why"):
        p["why"] = e.get("why", "")
    if kind == "listing" and ADD_USD > 0:               # (v2.6) второй ход: через ADD_H решаю про добор
        p["add_at"] = int(now + ADD_H * 3600)
    if not live:
        L["pos"][coin] = p
        if kind in ("listing", "pump"):
            L["recent"][coin] = int(now)
        say(open_text(p), live=False)
        return
    why = skew_block()                                  # (v3.4) ограничение перекоса — до любых действий на бирже
    if why:
        raise Skip(why)
    a = api.gt("GET", "/futures/usdt/accounts") or {}
    if a.get("in_dual_mode") or a.get("position_mode", "single") != "single":
        raise Skip("на Gate двусторонний режим позиций — нужен одиночный (One-way)")
    if coin in gt_positions():
        raise Skip("на Gate по монете уже есть позиция (автошорт?) — не смешиваю")
    need = n * cs * px / lev * 1.05
    if float(a.get("available") or 0) < need:
        raise Skip(f"на фьючерсах Gate свободно ${float(a.get('available') or 0):.0f}, нужно ~${need:.0f}")
    L["pos"][coin] = p                                 # запись до ордера: при сбое связи бот сам найдёт позицию
    if kind in ("listing", "pump"):
        L["recent"][coin] = int(now)
    save()
    try:
        api.gt("POST", f"/futures/usdt/positions/{coin}_USDT/leverage", {"leverage": str(lev)})
        api.gt("POST", "/futures/usdt/orders", body={"contract": f"{coin}_USDT", "size": -int(n), "price": "0",
                                                      "tif": "ioc", "text": TXT})
    except Exception as x:
        p["open_err"] = str(x)[:150]
    for _ in range(6):
        time.sleep(1.5)
        try:
            x = gt_positions().get(coin)
        except Exception:
            continue
        if x and float(x.get("size") or 0) < 0:
            adopt(p, x)
            return
    say(f"{coin}: {p.get('open_err') or 'ордер отправлен'} — позиции пока не вижу, проверяю ещё 2 мин")

def adopt(p, x):
    p["seen"] = 1
    p["px"] = float(x.get("entry_price") or p["px"])
    p["n"] = abs(int(float(x.get("size") or -p["n"])))
    slp = p.get("slp", SL)
    p["sl"] = rnd(p["px"] * (1 + slp), p["tick"])
    if p.get("tpp"):
        p["tp"] = rnd(p["px"] * (1 - p["tpp"]), p["tick"])
    p["liq"] = float(x.get("liq_price") or 0) or None
    if p["liq"] and p["liq"] < p["px"] * (1 + slp + 0.01):
        say(f"⚠️ {p['coin']}: ликвидация {p['liq']:.6g} ближе стопа — закрываю сразу")
        close_now(p, "закрыта сразу: ликвидация ближе стопа", time.time())
        return
    try:
        p["stop_ok"] = stop_place(p)
    except Exception as e:
        p["stop_ok"], p["stop_err"] = False, str(e)[:150]
    p["stop_t"] = time.time()
    say(open_text(p), live=p["mode"] == "live")
    save()

def open_text(p):
    hold, slp = p.get("hold_h", HOLD_H), p.get("slp", SL)
    end = p["t"] + hold * 3600
    why = (f"Корейский памп: {p.get('why', '')}" if kind_of(p) == "pump" else
           f"Корейская переплата ({NAME.get(p.get('src', 'upbit'))}): {p.get('why', '')}" if kind_of(p) == "prem" else
           f"Метка {NAME.get(p.get('src', 'upbit'))}: {p.get('why', '')}" if kind_of(p) == "flag" else
           f"Торги на {NAME.get(p.get('src', 'upbit'))} с {lt(p['t_start'])}")
    return (f"шорт {p['coin']} на Gate: вход {p['px']:.6g}, ${p['n'] * p['cs'] * p['px']:.0f} ×{p['lev']} "
            f"(маржа ${p['n'] * p['cs'] * p['px'] / p['lev']:.0f}), стоп {p['sl']:.6g} (+{slp * 100:g}%)"
            + (f", тейк {p['tp']:.6g} (−{p['tpp'] * 100:g}%, ведёт бот)" if p.get("tp") else "")
            + ("" if p["mode"] != "live" else " — на бирже ✅" if p.get("stop_ok") else
               f" — ⚠️ стоп на бирже не встал ({p.get('stop_err', 'нет в списке')}), веду сам")
            + f". Закрою {lt(end)} (через {hold:g} ч)."
            + (f" Через {ADD_H:g} ч, если цена не ниже входа, доберу ${ADD_USD:.0f}." if p.get("add_at") and not p.get("add") else "")
            + f" {why}; "
              f"на Gate за сутки {p['chg24'] * 100:+.0f}%, фандинг {p['fund0'] * 100:+.3f}%")

# ---------- бумага «корейская переплата» ----------
def krw_prices(src):
    """{МОНЕТА: цена в KRW} по всем рынкам KRW биржи (Upbit — одним запросом, Bithumb — пачками по 100)."""
    if src == "upbit":
        d = up_get("/ticker/all", src, quote_currencies="KRW") or []
    else:
        ms = sorted((L.get("known_by") or {}).get(src) or [])
        d = []
        for k in range(0, len(ms), 100):
            d += up_get("/ticker", src, markets=",".join(ms[k:k + 100])) or []
    return {x["market"][4:]: float(x["trade_price"]) for x in d
            if str(x.get("market", "")).startswith("KRW-") and float(x.get("trade_price") or 0) > 0}

def gate_all():
    """Все фьючерсы Gate: {МОНЕТА: (последняя цена, оборот за сутки $)} — один запрос."""
    out = {}
    for x in api.S.get(f"{GTF}/tickers", timeout=20).json() or []:
        c = x.get("contract", "")
        if c.endswith("_USDT") and float(x.get("last") or 0) > 0:
            out[c[:-5]] = (float(x["last"]), float(x.get("volume_24h_quote") or 0))
    return out

def prem_step(now):
    if not PREM_ON or now - L.get("prem_t", 0) < PREM_EVERY:
        return
    L["prem_t"] = now
    try:
        gt = gate_all()
    except Exception:
        return
    P, cool = L.setdefault("prem", []), L.setdefault("prem_cool", {})
    for src in SOURCES:
        try:
            kp = krw_prices(src)
        except Exception:
            continue
        usd = kp.get("USDT")
        if not usd:
            continue
        pr = {c: kp[c] / (g[0] * usd) - 1 for c, g in gt.items() if c in kp and c != "USDT" and g[1] >= PREM_VOL}
        if len(pr) < 20:
            continue
        med = statistics.median(pr.values())
        for c, v in pr.items():
            ex, key = v - med, f"{src}|{c}"
            if PREM_MIN <= ex < 0.5 and now - cool.get(key, 0) >= 24 * 3600:
                cool[key] = now
                P.append({"coin": c, "src": src, "t": int(now), "ex": round(ex * 100, 2), "prem": round(v * 100, 2),
                          "med": round(med * 100, 2), "px": gt[c][0], "hi": gt[c][0], "r": {}})
                if PREM_LIVE:                          # (v2.4) живой шорт по сигналу
                    try:
                        try_open({"coin": c, "src": src, "t_start": int(now), "late_h": 0,
                                  "why": f"на {ex * 100:.1f}% дороже обычного"}, gt_ticker(c), now, kind="prem")
                        P[-1]["live"] = "шорт"
                    except Skip as x:
                        P[-1]["live"] = f"пропуск: {x}"
                    except Exception as x:
                        log.exception("prem open %s", c)
                        P[-1]["live"] = f"ошибка: {str(x)[:100]}"
                    save()
    for e in P:                                        # итоги: через 4 и 24 ч; максимум против шорта — для стопа 15%
        if "24ч" in e["r"] or e["coin"] not in gt:
            continue
        px, age = gt[e["coin"]][0], now - e["t"]
        e["hi"] = max(e["hi"], px)
        r = round((1 - px / e["px"]) * 100 - PREM_COST, 2)   # (28.11) шорт: 1 − цена/вход
        if age >= 4 * 3600 and "4ч" not in e["r"]:
            e["r"]["4ч"] = round(r + fund_short(e["coin"], e["t"], now), 2)     # v2.7: с фандингом
        if age >= 24 * 3600:
            r = round(r + fund_short(e["coin"], e["t"], now), 2)
            e["r"]["24ч"] = r
            e["r"]["24ч_стоп15"] = round(-15 - PREM_COST, 2) if e["hi"] >= e["px"] * 1.15 else r
    L["prem"] = P[-600:]
    L["prem_cool"] = {k: t for k, t in cool.items() if now - t < 2 * 86400}

def daily(now):
    """Раз в день в 9:00 (Иркутск): итоги бумаг — переплата, памп (все сигналы), предупреждения бирж."""
    d = lt(now, "%Y-%m-%d")
    if int(lt(now, "%H")) < 9 or L.get("prem_day") == d:
        return
    L["prem_day"] = d
    parts = []
    if PREM_ON and any("24ч" in e["r"] for e in L.get("prem") or []):
        parts.append(prem_summary())
    if PUMP_ON and any("72ч" in e.get("r", {}) for e in L.get("pump_sig") or []):
        parts.append(pump_summary())
    if FLAGS_ON and any("24ч" in e.get("r", {}) for e in L.get("fev") or []):
        parts.append(flags_summary())
    if parts:
        say("Итоги бумаги за всё время:\n" + "\n".join(parts))

def prem_summary(days=None):
    P = [e for e in (L.get("prem") or []) if days is None or time.time() - e["t"] <= days * 86400]
    done = [e for e in P if "24ч" in e["r"]]
    head = f"Бумага «корейская переплата» (≥{PREM_MIN * 100:g}% сверх обычной, шорт на Gate на 24 ч): сигналов {len(P)}"
    if not done:
        return head + ", итогов за сутки пока нет"
    r = [e["r"]["24ч"] for e in done]
    rs = [e["r"]["24ч_стоп15"] for e in done]
    r4 = [e["r"]["4ч"] for e in P if "4ч" in e["r"]]
    m = statistics.mean
    return (head + f", закрыто {len(done)} | без стопа {m(r):+.2f}% = {m(r) * 2:+.2f}$ на сделку $200, "
            f"в плюсе {sum(1 for x in r if x > 0) * 100 // len(r)}% | со стопом 15%: {m(rs) * 2:+.2f}$"
            + (f" | через 4 ч: {m(r4) * 2:+.2f}$" if r4 else "") + " (комиссия 0,4% учтена)")

# ---------- корейский памп ----------
HIST = {"upbit": {}, "bithumb": {}}                    # {биржа: {монета: {час: (закрытие KRW, оборот KRW)}}} — в памяти
TRACK = {"t": 0, "coins": {}}                          # какие монеты слежу (все, у кого есть фьючерс Gate; v2.3)

def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def candles(src, coin, count, to=None):
    """Часовые свечи биржи: {начало часа (с, UTC): (закрытие, оборот KRW)}. to — время UTC (с)."""
    p = {"market": f"KRW-{coin}", "count": count}
    if to:                                             # у Bithumb «to» — время Кореи без зоны
        p["to"] = iso(to) if src == "upbit" else time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(to + 9 * 3600))
    time.sleep(0.12 if src == "upbit" else 0.08)
    d = up_get("/candles/minutes/60", src, **p) or []
    out = {}
    for x in d if isinstance(d, list) else []:
        t = int(datetime.strptime(x["candle_date_time_utc"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
        out[t] = (float(x["trade_price"]), float(x.get("candle_acc_trade_price") or 0))
    return out

def gate_hour(coin, h):
    """Закрытие часа h и часа до него на фьючерсе Gate (свечи 1 ч)."""
    r = api.S.get(f"{GTF}/candlesticks", params={"contract": f"{coin}_USDT", "interval": "1h", "limit": 4}, timeout=15)
    d = r.json() if r.status_code == 200 else []
    c = {int(x["t"]): float(x["c"]) for x in d if isinstance(x, dict) and x.get("c")}
    return c.get(h), c.get(h - 3600)

def pump_lists(now, gt):
    """Каждый час: все монеты Upbit/Bithumb, у которых есть фьючерс Gate (оборот проверяется в момент сигнала)."""
    TRACK["gate"] = gt
    TRACK["coins"] = {src: sorted({m[4:] for m in (L.get("known_by") or {}).get(src) or [] if m[4:] in gt} | {"USDT"})
                      for src in SOURCES}
    TRACK["t"] = now


def pump_skip(src, coin, h, why, reason):
    with LOCK:
        L["pump_skip"] = (L.get("pump_skip", []) + [{"t": int(h), "src": src, "coin": coin, "why": why,
                                                       "отсев": reason}])[-100:]

def pump_hour(h, now):
    """Час h (начало, UTC) закрыт: обновить свечи и найти «корейский памп»."""
    gt = gate_all()
    pump_lists(now, gt)
    found = []
    stat = {"час": lt(h + 3600), "монет": {}, "ошибок": {}, "кандидатов": 0}
    t_run = time.time()
    for src in SOURCES:
        hist = HIST.setdefault(src, {})
        stat["монет"][src] = len(TRACK["coins"].get(src, []))
        errs = 0
        for coin in TRACK["coins"].get(src, []):
            old = hist.get(coin)
            need = 200 if not old else min(200, max(3, int((h - max(old)) // 3600) + 3))   # добрать пропущенные часы
            c = None
            for k in range(2):
                try:
                    c = candles(src, coin, need)
                    break
                except Exception:
                    time.sleep(1.5)
            if c is None:
                errs += 1
                continue
            hh = hist.setdefault(coin, {})
            hh.update(c)
            for t in [t for t in hh if t < h - 200 * 3600]:
                hh.pop(t, None)
        reo = (L.get("reopen") or {}).get(src, 0)
        if reo and h < reo + 7200:                     # (v2.8) часы вокруг возврата биржи после сбоя — искажены
            stat["ошибок"][src] = errs
            stat.setdefault("пропуск", {})[src] = f"после сбоя биржи (вернулась {lt(reo)})"
            continue
        uh = hist.get("USDT") or {}
        usd = uh[h][0] if h in uh else (uh[max(uh)][0] if uh else 0)    # курс KRW за 1 USDT на этой бирже
        if not usd:
            continue
        for coin in TRACK["coins"].get(src, []):
            hh = hist.get(coin) or {}
            if coin == "USDT" or h not in hh or h - 3600 not in hh or min(hh) > h - 160 * 3600:
                continue
            (c1, v1), (c0, _) = hh[h], hh[h - 3600]
            avg = sum(v for t, (_, v) in hh.items() if h - 168 * 3600 <= t < h) / 168
            ur1 = c1 / c0 - 1 if c0 > 0 else 0
            if not (v1 / usd >= PUMP_MINV and avg > 0 and v1 >= PUMP_MULT * avg and ur1 >= PUMP_UP):
                continue
            found.append((src, coin, c1, c0, v1, avg, ur1, usd))
        stat["ошибок"][src] = errs
    stat["кандидатов"] = len(found)
    stat["сек"] = round(time.time() - t_run)
    TRACK["stat"] = stat
    for src, coin, c1, c0, v1, avg, ur1, usd in found:
        why = f"{NAME[src]} +{ur1 * 100:.1f}% за час, оборот ×{v1 / avg:.0f} (${v1 / usd / 1e3:.0f} тыс.)"
        sig = {"coin": coin, "src": src, "t": int(h), "ur1": round(ur1 * 100, 2), "mult": round(v1 / avg, 1),
               "usd_h": round(v1 / usd), "why": why, "enter_at": int(h + PUMP_DELAY_S + 30), "r": {}}
        try:
            g1, g0 = gate_hour(coin, h)
            if not g1 or not g0:
                raise Skip("нет часовых свечей Gate")
            gr1 = g1 / g0 - 1
            sig["gr1"] = round(gr1 * 100, 2)
            sig["why"] = why = why + f", Gate за тот же час {gr1 * 100:+.1f}%"
            if ur1 - gr1 < PUMP_GAP:
                raise Skip(f"Gate вырос почти так же ({gr1 * 100:+.1f}%) — это не корейский памп")
            ratio = (c1 / usd) / g1
            if not 0.8 <= ratio <= 1.25:
                raise Skip(f"цена там и на Gate не сходится (×{ratio:.2f}) — похоже, разные монеты")
            if not candles(src, coin, 1, to=now - PUMP_AGE_D * 86400):
                raise Skip(f"на {NAME[src]} торгуется меньше {PUMP_AGE_D} дней")
            d = gt_contract(coin)
            ct = float(d.get("create_time") or d.get("launch_time") or 0)
            if ct and now - ct < PUMP_AGE_D * 86400:
                raise Skip(f"фьючерс Gate моложе {PUMP_AGE_D} дней")
            if gt.get(coin, (0, 0))[1] < PUMP_GVOL:
                raise Skip("на Gate оборот меньше $1 млн за сутки")
            with LOCK:
                if now - L["pump_cool"].get(coin, 0) < PUMP_COOL_H * 3600:
                    raise Skip("по монете уже был сигнал за сутки")
                L["pump_cool"][coin] = int(now)
                sig["state"] = "жду входа"
                L["pump_sig"] = (L["pump_sig"] + [sig])[-300:]
                save()
            say(f"сигнал «корейский памп» {coin}: {why}. Шорт на Gate — в {lt(sig['enter_at'])}", live=PUMP_LIVE)
        except Skip as x:
            log.info("pump %s %s: %s", src, coin, x)
            pump_skip(src, coin, h, why, str(x))
        except Exception as x:
            log.exception("pump check %s", coin)
            pump_skip(src, coin, h, why, f"ошибка проверки: {str(x)[:80]}")

def pump_enter(now):
    """Вход через час после сигнала + бумага по каждому сигналу (итог шорта через 24 и 72 ч, стоп 20%)."""
    gt = None
    for s in L["pump_sig"]:
        if s.get("state") == "жду входа" and now >= s["enter_at"]:
            try:
                q = gt_ticker(s["coin"])
            except Exception:
                q = None
            s["px"] = q["last"] if q else None
            s["hi"] = s["px"]
            if now - s["enter_at"] > 1800:
                s["state"] = "пропуск: сервер был выключен — поздно"
                continue
            e = {"coin": s["coin"], "src": s["src"], "t_start": s["t"], "late_h": 0, "why": s["why"]}
            try:
                try_open(e, q, now, kind="pump")
                pp = L["pos"].get(s["coin"]) or {}
                s["state"] = "шорт" if pp.get("seen") or pp.get("mode") == "paper" else "ордер отправлен"
            except Skip as x:
                s["state"] = f"пропуск: {x}"
                say(f"памп {s['coin']}: не захожу — {x} (пишу на бумагу)", live=PUMP_LIVE)
            except Exception as x:
                log.exception("pump open %s", s["coin"])
                s["state"] = f"ошибка: {str(x)[:120]}"
            save()
        elif s.get("px") and "72ч" not in s["r"] and now - L.get("pump_trk_t", 0) >= 300:
            age = now - s["enter_at"]
            if gt is None:
                try:
                    gt = gate_all()
                except Exception:
                    return
            px = (gt.get(s["coin"]) or (0, 0))[0]
            if not px:
                continue
            if age <= 72 * 3600:
                s["hi"] = max(s.get("hi") or px, px)
            stopped = (s.get("hi") or 0) >= s["px"] * (1 + PUMP_SL)
            r = round(-PUMP_SL * 100 - PUMP_COST if stopped else (1 - px / s["px"]) * 100 - PUMP_COST, 2)
            if (age >= 24 * 3600 and "24ч" not in s["r"]) or age >= 72 * 3600:
                r = round(r + fund_short(s["coin"], s["enter_at"], now), 2)    # v2.7: с фандингом
            if age >= 24 * 3600 and "24ч" not in s["r"]:
                s["r"]["24ч"] = r
            if age >= 72 * 3600:
                s["r"]["72ч"] = r
    if gt is not None:
        L["pump_trk_t"] = now

def pump_summary():
    S = L.get("pump_sig") or []
    done = [s["r"]["72ч"] for s in S if "72ч" in s.get("r", {})]
    t = L.get("tot_pump") or {}
    head = (f"Корейский памп ({'ЖИВОЙ' if PUMP_LIVE else PUMP_MODE}, ${PUMP_USD:.0f} ×{LEV}, позиций ≤{PUMP_POS}): "
            f"сделок {t.get('n', 0)}, {t.get('pnl', 0):+.2f}$ · сигналов {len(S)}")
    if L.get("paused_pump"):
        head += f" · ⛔ {L['paused_pump']}"
    if not done:
        return head + ", итогов по бумаге пока нет"
    return (head + f" | бумага по всем сигналам: закрыто {len(done)}, в среднем {statistics.mean(done):+.2f}% = "
            f"{statistics.mean(done) * 2:+.2f}$ на $200, в плюсе {sum(1 for x in done if x > 0) * 100 // len(done)}% "
            f"(72 ч, стоп 20%, комиссия 0,4%, фандинг с 22.11 учтён)")

def pump_loop():
    time.sleep(150)
    while not L.get("loaded"):
        time.sleep(30)
    while True:
        try:
            now = time.time()
            h = int(now // 3600) * 3600 - 3600                 # последний закрытый час
            if PUMP_ON and PUMP_MODE != "off" and L.get("pump_h", 0) < h and now - (h + 3600) >= 90:
                pump_hour(h, now)
                L["pump_h"] = h
            if PUMP_ON:
                with LOCK:
                    pump_enter(time.time())
        except Exception:
            log.exception("xupbit pump")
        time.sleep(20)

# ---------- бумага «предупреждения бирж» ----------
def flags_now(src):
    d = up_get("/market/all", src, isDetails="true") or []
    out = {}
    for x in d:
        m = str(x.get("market", ""))
        if not m.startswith("KRW-"):
            continue
        f = set()
        ev = x.get("market_event") or {}
        if ev.get("warning") or str(x.get("market_warning") or "NONE").upper() not in ("NONE", ""):
            f.add("предупреждение")
        for k, v in (ev.get("caution") or {}).items():
            if v:
                f.add(CAUTION_RU.get(k, k))
        out[m[4:]] = sorted(f)
    return out

def flags_step(now):
    if not FLAGS_ON or now - L.get("flags_t", 0) < FLAGS_EVERY:
        return
    L["flags_t"] = now
    try:
        gt = gate_all()
    except Exception:
        return
    for src in SOURCES:
        try:
            cur = flags_now(src)
        except Exception:
            continue
        prev = L["flags"].get(src)
        L["flags"][src] = cur
        if prev is None:                               # первый запуск: запоминаю, событий нет
            continue
        for coin, fl in cur.items():
            for f in set(fl) - set(prev.get(coin, [])):
                if coin in gt:
                    L["fev"].append({"coin": coin, "src": src, "flag": f, "t": int(now), "px": gt[coin][0],
                                     "hi": gt[coin][0], "r": {}})
                    if FLAG_LIVE and f in FLAG_SET:    # (v2.5) живой шорт по метке
                        ev = L["fev"][-1]
                        try:
                            if gt[coin][1] < FLAG_VOL:
                                raise Skip(f"оборот фьючерса Gate ${gt[coin][1] / 1e3:.0f} тыс. за сутки — меньше ${FLAG_VOL / 1e3:.0f} тыс.")
                            try_open({"coin": coin, "src": src, "t_start": int(now), "late_h": 0, "why": f},
                                     gt_ticker(coin), now, kind="flag")
                            ev["live"] = "шорт"
                        except Skip as x:
                            ev["live"] = f"пропуск: {x}"
                        except Exception as x:
                            log.exception("flag open %s", coin)
                            ev["live"] = f"ошибка: {str(x)[:100]}"
                        save()
    L["fev"] = L["fev"][-400:]
    for e in L["fev"]:
        if "72ч" in e["r"] or e["coin"] not in gt:
            continue
        px, age = gt[e["coin"]][0], now - e["t"]
        e["hi"] = max(e["hi"], px)
        r = round((1 - px / e["px"]) * 100 - PUMP_COST, 2)
        for k, hh in (("1ч", 1), ("24ч", 24), ("72ч", 72)):
            if age >= hh * 3600 and k not in e["r"]:
                e["r"][k] = round(r + fund_short(e["coin"], e["t"], now), 2)     # v2.7: с фандингом

def flags_summary():
    by = {}
    for e in L.get("fev") or []:
        if "24ч" in e["r"]:
            by.setdefault(f"{NAME[e['src']]}: {e['flag']}", []).append(e)
    if not by:
        return f"Бумага «предупреждения бирж»: событий {len(L.get('fev') or [])}, итогов за сутки пока нет"
    rows = []
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        r24 = [e["r"]["24ч"] for e in v]; r72 = [e["r"]["72ч"] for e in v if "72ч" in e["r"]]
        rows.append(f"{k} — {len(v)}: шорт 24 ч {statistics.mean(r24) * 2:+.2f}$"
                    + (f", 72 ч {statistics.mean(r72) * 2:+.2f}$" if r72 else ""))
    return "Бумага «предупреждения бирж» (шорт на Gate, $200, комиссия 0,4%, фандинг с 22.11): " + "; ".join(rows[:6])

# ---------- ведение ----------
def finish(p, outcome, ex, pnl, now, note=""):
    L["pos"].pop(p["coin"], None)
    nt = p["n"] * p["cs"] * p["px"]
    if pnl is None:
        pnl = nt * (p["px"] - ex) / p["px"] - nt * 0.001
    rec = {"coin": p["coin"], "mode": p["mode"], "t": p["t"], "t_close": int(now), "px": p["px"], "exit": ex,
           "pnl": round(pnl, 2), "outcome": outcome, "worst_pct": round((p["hi"] / p["px"] - 1) * 100, 1), "note": note,
           "crowd_ls": p.get("crowd_ls"), "regime": p.get("regime"), "xfr_up": p.get("xfr_up")}
    K = KINDS[kind_of(p)]
    rec["kind"] = kind_of(p)
    L["done"] = (L["done"] + [rec])[-200:]
    tkey, pkey, lim = K["tot"], K["paused"], K["loss"]
    if p["mode"] == ("live" if K["live"] else "paper"):
        t = L[tkey]
        t["n"] += 1
        k = "sl" if outcome.startswith("стоп") or outcome == "ликвидация" else "time" if outcome == "время" else "other"
        t[k] = t.get(k, 0) + 1
        t["pnl"] = round(t["pnl"] + pnl, 2)
        if t["pnl"] <= -lim and not L.get(pkey):
            L[pkey] = f"общий убыток {K['gen']} {t['pnl']:+.2f}$ — больше лимита ${lim:.0f}"
            say(f"⛔ {L[pkey]}. Новых шортов {K['by']} нет. Включить снова: "
                f"/upbit/resume{K['q']}", live=p["mode"] == "live")
    t = L[tkey]
    say(f"{'✅' if pnl > 0 else '❌'} {p['coin']} ({K['ru']}): {outcome} через {(now - p['t']) / 3600:.1f} ч, "
        f"выход {ex:.6g}, итог {pnl:+.2f}$ (хуже всего по пути +{rec['worst_pct']:.1f}%){note}\n"
        f"Всего {K['by']}: сделок {t['n']}, {t['pnl']:+.2f}$", live=p["mode"] == "live")
    save()

def close_now(p, outcome, now, note=""):
    coin = p["coin"]
    if p["mode"] != "live":
        try:
            q = gt_ticker(coin)
        except Exception:
            q = None
        finish(p, outcome, q["last"] if q else p["px"], None, now, note)
        return True
    try:
        api.gt("POST", "/futures/usdt/orders", body={"contract": f"{coin}_USDT", "size": 0, "price": "0",
                                                      "close": True, "tif": "ioc", "text": TXT})
    except Exception as x:
        if now - L["warned"].get("cl" + coin, 0) > 600:
            L["warned"]["cl" + coin] = now
            say(f"❗ {coin}: не смог закрыть шорт ({str(x)[:120]}) — пробую снова. Не выйдет — закрой вручную на Gate")
        return False
    time.sleep(2)
    try:
        api.gt("DELETE", "/futures/usdt/price_orders", {"contract": f"{coin}_USDT"})
    except Exception:
        pass
    info = None
    for _ in range(3):
        try:
            info = closed_info(coin, p["t"])
        except Exception:
            info = None
        if info:
            break
        time.sleep(2)
    q = None
    if not info:
        try:
            q = gt_ticker(coin)
        except Exception:
            q = None
    ex = (info[0] if info else None) or (q["last"] if q else p["px"])
    finish(p, outcome, ex, info[1] if info else None, now, note)
    return True

def add_due(p, now):
    return bool(p.get("add_at")) and "add" not in p and now >= p["add_at"]

def add_text(p):
    a, slp = p["add"], p.get("slp", SL)
    head = (f"второй листинг — {NAME.get(p['add2'], p['add2'])}" if p.get("add2") else
            f"второй ход — через {ADD_H:g} ч цена не ниже входа")
    return (f"➕ {p['coin']} (листинг): {head}, добрал {a['n']} контр. "
            f"(~${a['n'] * p['cs'] * a.get('px', p['px']):.0f}). Позиция теперь ${p['n'] * p['cs'] * p['px']:.0f}, средняя цена входа "
            f"{p['px']:.6g}, стоп {p['sl']:.6g} (+{slp * 100:g}%)"
            + ("" if p["mode"] != "live" else " — на бирже ✅" if p.get("stop_ok") else
               f" — ⚠️ стоп на бирже не встал ({p.get('stop_err', 'нет в списке')}), веду сам"))

def add_sync(p, x, now):
    """Добор исполнен: средняя цена и размер — с биржи, стоп переставляю от новой средней."""
    a, slp = p["add"], p.get("slp", SL)
    p["px"] = float(x.get("entry_price") or p["px"])
    p["n"] = abs(int(float(x.get("size") or -p["n"])))
    p["sl"] = rnd(p["px"] * (1 + slp), p["tick"])
    if float(x.get("liq_price") or 0) > 0:
        p["liq"] = float(x["liq_price"])
    a.update(state="done", n=p["n"] - a["n0"])
    try:
        p["stop_ok"] = stop_place(p)
    except Exception as e:
        p["stop_ok"], p["stop_err"] = False, str(e)[:150]
    p["stop_t"] = now
    p["bk"] = 0
    say(add_text(p), live=True)
    save()

def add_step(p, q, now):
    """(v2.6) Второй ход шорта после листинга: через ADD_H после входа цена не ниже входа → добор ADD_USD."""
    coin, live = p["coin"], p["mode"] == "live"
    if now > p["add_at"] + ADD_WIN_H * 3600:
        p["add"] = "пропущен: срок прошёл, пока бот не работал"
        save()
        return
    px = q["last"]
    if px < p["px"] * (1 + ADD_MIN) and not p.get("add2"):
        p["add"] = "не нужен: цена ниже входа"
        say(f"{coin} (листинг): прошло {ADD_H:g} ч, цена {px:.6g} ниже входа {p['px']:.6g} — добор не нужен, держу дальше", live=live)
        save()
        return
    n2 = int((ADD2_USD if p.get("add2") else ADD_USD) / (px * p["cs"]))
    if n2 < 1:
        p["add"] = "не взят: 1 контракт дороже добора"
        save()
        return
    if not live:
        n0, px0 = p["n"], p["px"]
        p["n"], p["px"] = n0 + n2, (n0 * px0 + n2 * px) / (n0 + n2)
        p["sl"] = rnd(p["px"] * (1 + p.get("slp", SL)), p["tick"])
        p["add"] = {"t": int(now), "n": n2, "px": px, "state": "done", "n0": n0, "px0": px0}
        say(add_text(p), live=False)
        save()
        return
    why = skew_block()                                  # (v3.4) добор — тоже новый шорт: при перекосе не беру
    if why:
        p["add"] = "не взят: " + why
        say(f"{coin} (листинг): добор не взят — {why}. Держу дальше", live=True)
        save()
        return
    try:
        a = api.gt("GET", "/futures/usdt/accounts") or {}
    except Exception:
        return                                          # связь — попробую на следующем шаге (пока не вышел срок)
    need = n2 * p["cs"] * px / max(1, p["lev"]) * 1.05
    if float(a.get("available") or 0) < need:
        p["add"] = "не взят: мало свободных денег"
        say(f"{coin} (листинг): добор не взят — на фьючерсах Gate свободно ${float(a.get('available') or 0):.0f}, нужно ~${need:.0f}. Держу дальше")
        save()
        return
    p["add"] = {"t": int(now), "n": n2, "px": px, "state": "pending", "n0": p["n"], "px0": p["px"]}
    save()                                             # запись до ордера: при сбое связи бот сам увидит выросшую позицию
    try:
        api.gt("POST", "/futures/usdt/orders", body={"contract": f"{coin}_USDT", "size": -int(n2), "price": "0",
                                                      "tif": "ioc", "text": TXT})
    except Exception as e:
        p["add"]["err"] = str(e)[:150]
    for _ in range(6):
        time.sleep(1.5)
        try:
            x2 = gt_positions().get(coin)
        except Exception:
            continue
        if x2 and abs(int(float(x2.get("size") or 0))) > p["add"]["n0"]:
            add_sync(p, x2, now)
            return
    say(f"{coin} (листинг): добор — {p['add'].get('err') or 'ордер отправлен'}; позиция пока прежняя, проверяю ещё 2 мин")

def manage(p, q, x, now):
    """Одна позиция: x — позиция на Gate (или None), q — цена."""
    coin = p["coin"]
    if q:
        p["hi"] = max(p["hi"], q["last"], q["fair"])
    if p["mode"] != "live":
        if q and q["fair"] >= p["sl"]:
            finish(p, "стоп", max(p["sl"], q["last"]), None, now)
        elif q and p.get("tp") and q["last"] <= p["tp"]:
            finish(p, "тейк", q["last"], None, now)
        elif now - p["t"] >= p.get("hold_h", HOLD_H) * 3600:
            close_now(p, "время", now)
        elif q and add_due(p, now):
            add_step(p, q, now)
        return
    short = x is not None and float(x.get("size") or 0) < 0
    if not p.get("seen"):
        if short:
            adopt(p, x)
        elif now - p["t"] > 150:
            L["pos"].pop(coin, None)
            say(f"{coin}: шорт так и не появился на Gate — запись снята. {p.get('open_err', '')}")
            save()
        return
    if not short:                                      # закрыта на бирже: стоп, вручную или ликвидация
        p.setdefault("gone_t", now)
        try:
            info = closed_info(coin, p["t"])
        except Exception:
            info = None
        if not info and now - p["gone_t"] < 90:
            return
        try:
            api.gt("DELETE", "/futures/usdt/price_orders", {"contract": f"{coin}_USDT"})
        except Exception:
            pass
        ex = (info[0] if info else None) or (q["last"] if q else p["px"])
        pnl = info[1] if info else None
        nt = p["n"] * p["cs"] * p["px"]
        out = ("ликвидация" if (info and "liq" in info[2].lower()) or (pnl is not None and pnl <= -0.8 * nt / p["lev"])
               else "стоп" if ex >= p["sl"] * 0.99 else "закрыта владельцем на Gate")
        note = ""
        if info:                                       # (v2.9) метка Gate (app/web/api/…) и размер — видно, кто закрыл
            ms = abs(int(float(info[3] or 0))) if len(info) > 3 else 0
            note = f" — Gate: «{info[2] or '?'}»" + (f", позиция на бирже {ms} контр. при нашей {p['n']}"
                                                     if ms and ms != int(p["n"]) else "")
        finish(p, out, ex, pnl, now, note)
        return
    p.pop("gone_t", None)
    if float(x.get("liq_price") or 0) > 0:
        p["liq"] = float(x["liq_price"])
    a = p.get("add")
    if isinstance(a, dict) and a.get("state") == "pending":      # добор отправлен, но ответа не было — смотрю по размеру
        if abs(int(float(x.get("size") or 0))) > a["n0"]:
            add_sync(p, x, now)
        elif now - a["t"] > 120:
            a["state"] = "не исполнен"
            say(f"{coin} (листинг): добор не исполнился ({a.get('err') or 'позиция не выросла'}) — держу прежнюю позицию")
            save()
    if now - p["t"] >= p.get("hold_h", HOLD_H) * 3600:
        close_now(p, "время", now)
        return
    if now - p.get("f_chk", 0) >= 1800:                # (04.12) раз в 30 мин — сколько съел фандинг за сутки
        p["f_chk"] = now
        p["f24"] = fund_short(coin, max(p["t"], now - 86400), now)
        p["f_all"] = fund_short(coin, p["t"], now)
        if p["f24"] <= -FUND_EXIT:
            say(f"{coin}: фандинг за сутки {p['f24']:+.1f}% позиции (всего с входа {p['f_all']:+.1f}%) — аварийно закрываю, "
                f"иначе он съест маржу", kind=kind_of(p))
            close_now(p, "фандинг", now)
            return
    if not q:
        return
    if p.get("tp") and q["last"] <= p["tp"]:           # (v2.4) тейк ведёт бот
        close_now(p, "тейк", now)
        return
    lq = p.get("liq")
    if lq and lq > p["px"] and max(q["fair"], q["last"]) >= p["px"] + (lq - p["px"]) * LIQ_GUARD:
        close_now(p, "стоп (до ликвидации)", now, note=f" — цена прошла {LIQ_GUARD * 100:.0f}% пути до ликвидации")
        return
    p["bk"] = p.get("bk", 0) + 1 if q["fair"] >= p["sl"] * 1.01 else 0
    if p["bk"] >= 2:                                   # стоп на бирже не сработал, а цена выше — закрываю сам
        close_now(p, "стоп (закрыл сам)", now, note=" — биржевой стоп не сработал")
        return
    if now - p.get("stop_t", 0) > 600:                 # раз в 10 мин: стоп на бирже на месте?
        p["stop_t"] = now
        try:
            if not stop_find(coin):
                p["stop_ok"] = stop_place(p)
                if not p["stop_ok"] and now - L["warned"].get("st" + coin, 0) > 3600:
                    L["warned"]["st" + coin] = now
                    say(f"⚠️ {coin}: стоп на Gate не встаёт — веду сам (закрою при +{p.get('slp', SL) * 100:g}%)")
        except Exception:
            log.exception("xupbit stop check")
    if add_due(p, now):
        add_step(p, q, now)

def track(now):
    """Бумага по каждому событию: цена Gate через 1, 3 и 7 дней и максимум против шорта."""
    for e in L["ev"]:
        if "px" not in e or len(e.get("after", {})) >= 3 or now - e["t_seen"] > 8 * 86400:
            continue
        due = [k for k, h in (("1д", 24), ("3д", 72), ("7д", 168)) if now - e["t_seen"] >= h * 3600 and k not in e["after"]]
        if not due and now - e.get("hi_t", 0) < 600:
            continue
        try:
            q = gt_ticker(e["coin"])
        except Exception:
            q = None
        if not q:
            continue
        e["hi_t"] = now
        if now - e["t_seen"] <= 72 * 3600:
            e["hi"] = max(e.get("hi", e["px"]), q["last"])
        for k in due:
            e["after"][k] = round((1 - q["last"] / e["px"]) * 100, 1)     # итог шорта, % (без расходов; 28.11 — верная формула)

def step(now):
    for src in SOURCES:
        f = L.setdefault("upfail", {})
        try:
            cur = krw_markets(src)
        except Exception as x:
            cur = None
            s_ = f.setdefault(src, {"n": 0, "t0": int(now)})
            s_["n"] += 1
            s_["err"] = str(x)[:100]
            if isinstance(x, Maint):                   # (v2.8) техработы: одно сообщение на окно, без тревог
                end = maint_end_ts(x.end)
                if s_.get("maint") != x.end:
                    s_["maint"], s_["warn_t"] = x.end, int(now)
                    say(f"🔧 {NAME[src]} на техработах" + (f" до {x.end[11:16]} по Корее ({lt(end, '%H:%M')} по Франкфурту)"
                                                           if end else "") +
                        " — новые листинги там не ловлю; рынки, добавленные за это время, поймаю после возврата")
                if end and now < end + 1800:           # окно ещё не прошло (+30 мин запаса) — не тревожим
                    continue
            if s_["n"] >= FAIL_N and now - s_.get("warn_t", 0) > 3 * 3600:
                s_["warn_t"] = int(now)
                say(f"⚠️ не вижу {NAME[src]} уже {round((now - s_['t0']) / 60)} мин ({s_['n']} опросов подряд): "
                    f"{s_['err']} — новые листинги там пока не ловлю")
        if cur:
            s_ = f.pop(src, None)
            if s_ and s_.get("warn_t"):
                say(f"✅ {NAME[src]} снова на связи (не отвечал {round((now - s_['t0']) / 60)} мин) — листинги снова ловлю")
            if s_ and now - s_["t0"] >= 1800:          # (v2.8) после долгого сбоя первые часы пампа искажены
                L.setdefault("reopen", {})[src] = int(now)
            L.setdefault("up_ok", {})[src] = int(now)
        if not cur:
            continue
        kb = L["known_by"].setdefault(src, [])
        if not kb:
            L["known_by"][src] = sorted(cur)
            say(f"{NAME[src]}: запущен — {'ЖИВОЙ' if LIVE else MODE}: знаю {len(cur)} рынков KRW, жду новые. "
                f"${USD:.0f} ×{LEV}, стоп +{SL * 100:g}%, держу {HOLD_H:g} ч, позиций ≤{MAX_POS}")
            save()
            continue
        known = set(kb)
        for m in sorted(cur - known):
            L["wait"][f"{src}|{m}"] = int(now)
            say(f"{NAME[src]} добавил {m} — жду начала торгов")
            pre_open(src, m, now)
        if cur - known:
            L["known_by"][src] = sorted(known | cur)
            save()
    for key, t0 in list(L["wait"].items()):
        src, m = key.split("|", 1)
        if now - t0 > 3 * 86400 or src not in NAME:
            L["wait"].pop(key, None)
            continue
        try:
            ts = up_started(m, src)
        except Exception:
            continue
        if ts is None:
            continue
        pre_mark(key, ts, now)
        if now < ts + DELAY_H * 3600:                  # (v3.0) первый час памп на Gate ещё идёт — жду
            if not (L.setdefault("delay_note", {})).get(key):
                L["delay_note"][key] = int(now)
                say(f"{NAME[src]} {m}: торги начались {lt(ts)} — вхожу через {DELAY_H:g} ч после старта (первый час памп)")
            continue
        L.get("delay_note", {}).pop(key, None)
        L["wait"].pop(key, None)
        e, q = new_event(m, src, ts, now)
        try:
            try_open(e, q, now)
            pp = L["pos"].get(e["coin"]) or {}
            e["action"] = "шорт" if pp.get("seen") or pp.get("mode") == "paper" else \
                ("ордер отправлен, позиции не видно" + (f" — ответ Gate: {pp['open_err']}" if pp.get("open_err") else ""))
        except Skip as x:
            e["action"] = f"пропуск: {x}"
            say(f"{NAME[src]} {m}: торги начались, но не захожу — {x}" + (f" (на Gate {q['last']:.6g}, пишу на бумагу)" if q else ""))
        except Exception as x:
            log.exception("xupbit open %s", m)
            e["action"] = f"ошибка: {str(x)[:150]}"
            say(f"❗ {NAME[src]} {m}: ошибка при входе — {str(x)[:150]}")
        save()
    if L["pos"]:
        sh = None
        if any(p["mode"] == "live" for p in L["pos"].values()):
            try:
                sh = gt_positions()
            except Exception:
                sh = None
        for coin, p in list(L["pos"].items()):
            try:
                q = gt_ticker(coin)
            except Exception:
                q = None
            if p["mode"] == "live" and sh is None:
                continue
            manage(p, q, (sh or {}).get(coin), now)
    track(now)
    try:
        prem_step(now)
    except Exception:
        log.exception("xupbit prem")
    try:
        flags_step(now)
    except Exception:
        log.exception("xupbit flags")
    try:
        daily(now)
    except Exception:
        log.exception("xupbit daily")
    for c, t in list((L.get("recent") or {}).items()):
        if now - t > 10 * 86400:
            L["recent"].pop(c, None)

def loop():
    time.sleep(120)
    while not L.get("loaded"):
        try:
            load()
        except Exception:
            log.exception("xupbit load")
            time.sleep(60)
    n = 0
    while True:
        try:
            with LOCK:
                step(time.time())
        except Exception:
            log.exception("xupbit")
        n += 1
        if n % 10 == 0:
            with LOCK:
                save()
        time.sleep(EVERY)

# ---------- страницы ----------
def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

# ---------- (v3.1, 29.11) бумага «лонг до старта торгов» ----------
# На истории (111 листингов) Gate растёт ДО старта корейских торгов: −6…−3 ч +5,6%, −3…−1 ч +6,9% (рост в 72%), −1…0 ч +2,8%,
# пик цены — за 2–4 ч до старта (момент объявления), после старта сползает. Проверяю на бумаге: как только биржа добавила рынок
# (бот видит его раньше старта торгов) — лонг на Gate по текущей цене; итог на старте торгов (А) и через 1 ч после старта (Б).
# Главное, что меряю, — сколько минут от «увидел рынок» до старта: если 0, ловить нечего.
PRE_COST = 2 * (0.00075 + 0.002)

def pre_open(src, m, now, how="рынок"):
    if f"{src}|{m}" in (L.get("pre") or {}):               # уже открыт раньше (по кошельку) — не перезаписываю
        return
    try:
        q = gt_ticker(m.split("-", 1)[1])
    except Exception:
        q = None
    L.setdefault("pre", {})[f"{src}|{m}"] = {"coin": m.split("-", 1)[1], "src": src, "t": int(now), "px": q["last"] if q else None, "how": how}
    if q:
        say(f"🧪 бумага «лонг до старта»: {NAME[src]} — {'открыл кошелёк' if how == 'кошелёк' else 'добавил рынок'} {m} — "
            f"лонг на Gate по {q['last']:.6g}, итог на старте торгов и через 1 ч", live=False)

PRE_WALLET_S = max(10.0, float(env("XUP_PRE_WALLET_S", "20")))
def pre_wallet_loop():
    """Bithumb открывает кошелёк (депозиты) новой монеты при объявлении — за часы до торгов. Публичный API, ключ не нужен.
    Новая монета в assetsstatus без рынка KRW → бумажный лонг на Gate (рано, до пика)."""
    time.sleep(150)
    known = None
    while True:
        try:
            a = set((api.S.get("https://api.bithumb.com/public/assetsstatus/ALL", timeout=15).json() or {}).get("data") or {})
            if a:
                if known is None:
                    known = a
                else:
                    new = a - known; known |= a
                    if new:
                        mk = {x["market"] for x in api.S.get("https://api.bithumb.com/v1/market/all", timeout=15).json() or []}
                        for c in sorted(new):
                            if f"KRW-{c}" not in mk:
                                now = time.time()
                                with LOCK:
                                    L.setdefault("pre_wallet", []).append({"coin": c, "t": int(now)})
                                    L["pre_wallet"] = L["pre_wallet"][-100:]
                                    say(f"Bithumb открыл кошелёк {c} — рынка KRW ещё нет (похоже на скорый листинг)", live=False)
                                    pre_open("bithumb", f"KRW-{c}", now, how="кошелёк")
                                    save()
        except Exception:
            log.exception("xupbit pre_wallet")
        time.sleep(PRE_WALLET_S)

def pre_mark(key, ts, now):
    p = (L.get("pre") or {}).get(key)
    if not p or not p.get("px"):
        return
    try:
        q = gt_ticker(p["coin"])
    except Exception:
        return
    if not q:
        return
    if "px_a" not in p:
        p.update(px_a=q["last"], t_start=int(ts), lead_min=round((ts - p["t"]) / 60))
    if now >= ts + 3600 and "px_b" not in p:
        p["px_b"] = q["last"]
        a, b = p["px_a"] / p["px"] - 1 - PRE_COST, p["px_b"] / p["px"] - 1 - PRE_COST
        L.setdefault("pre_done", []).append(dict(p, ret_a=round(a, 4), ret_b=round(b, 4)))
        L["pre_done"] = L["pre_done"][-200:]
        L["pre"].pop(key, None)
        say(f"🧪 «лонг до старта» {p['coin']} ({NAME[p['src']]}): увидел за {p['lead_min']} мин до старта; "
            f"до старта {a * 100:+.1f}%, до +1 ч {b * 100:+.1f}% (после издержек)", live=False)

def pre_summary():
    d = L.get("pre_done") or []
    if not d:
        return f"Бумага «лонг до старта»: жду первых листингов (сейчас слежу: {len(L.get('pre') or {})})"
    a = [x["ret_a"] for x in d]; b = [x["ret_b"] for x in d]; lead = sorted(x["lead_min"] for x in d)
    return (f"Бумага «лонг до старта»: листингов {len(d)} (из них по кошельку Bithumb {sum(x.get('how') == 'кошелёк' for x in d)}), "
            f"видел за {lead[len(lead) // 2]} мин до старта (медиана); "
            f"лонг до старта {sum(a) / len(a) * 100:+.1f}% (в плюсе {sum(x > 0 for x in a)}), до +1 ч {sum(b) / len(b) * 100:+.1f}%")

def brief():
    t = L.get("tot") or {}
    kb = L.get("known_by") or {}
    out = [f"🇰🇷 {VERSION} — {'ЖИВОЙ (Gate)' if LIVE else MODE}, {lt(None)}",
           f"${USD:.0f} ×{LEV} · стоп +{SL * 100:g}% · держу {HOLD_H:g} ч · позиций ≤{MAX_POS}"
           + (f" · добор ${ADD_USD:.0f} через {ADD_H:g} ч, если цена не ниже входа" if ADD_USD > 0 else "") + " · знаю рынков: "
           + ", ".join(f"{NAME[s_]} {len(kb.get(s_) or [])}" for s_ in SOURCES) + (f" · ⛔ {L['paused']}" if L.get("paused") else ""),
           f"Всего: сделок {t.get('n', 0)}, по времени {t.get('time', 0)}, стопов {t.get('sl', 0)}, {t.get('pnl', 0):+.2f}$",
           "Связь: " + " · ".join(
               f"{NAME[s_]} " + (f"⚠️ не отвечает {round((time.time() - (L.get('upfail') or {})[s_]['t0']) / 60)} мин"
                                 if (L.get("upfail") or {}).get(s_, {}).get("n", 0) >= FAIL_N
                                 else f"ок {lt((L.get('up_ok') or {}).get(s_), '%H:%M:%S')}" if (L.get("up_ok") or {}).get(s_)
                                 else "ещё не опрашивал") for s_ in SOURCES)]
    for p in (L.get("pos") or {}).values():
        out.append(f"Открыт ({KINDS[kind_of(p)]['ru']}{'' if p['mode'] == 'live' else ', бумага'}): "
                   f"{p['coin']} с {lt(p['t'])} по {p['px']:.6g}, стоп {p['sl']:.6g}, закрою "
                   f"{lt(p['t'] + p.get('hold_h', HOLD_H) * 3600)}" + (" · стоп на бирже ✅" if p.get("stop_ok") else "")
                   + (f" · добор: {'сделан' if p['add'].get('state') == 'done' else p['add'].get('state')}" if isinstance(p.get("add"), dict)
                      else f" · добор {str(p['add']).split(':')[0]}" if p.get("add")
                      else f" · добор решу {lt(p['add_at'])}" if p.get("add_at") else "")
                   + (f" · фандинг с входа {p['f_all']:+.2f}% (за сутки {p.get('f24', 0):+.2f}%)" if "f_all" in p else ""))
    for k in (L.get("wait") or {}):
        out.append(f"Жду начала торгов: {k.replace('|', ' ')}")
    for e in (L.get("ev") or [])[-8:]:
        out.append(f"{e['coin']} ({NAME.get(e.get('src', 'upbit'))}) {lt(e['t_start'])}: {e.get('action', '—')}" +
                   (f" | шорт по бумаге: {', '.join(f'{k} {v:+.1f}%' for k, v in e['after'].items())}" if e.get("after") else ""))
    rd = [d for d in (L.get("done") or []) if d.get("regime") and d.get("kind") == "pump"]
    if rd:                                             # (06.12) проверка паузы в растущем рынке на живых сделках
        a_ = [d["pnl"] for d in rd if d["regime"] == "рост"]; b_ = [d["pnl"] for d in rd if d["regime"] != "рост"]
        out.append(f"Режим рынка на входе памп-шорта: рост — сделок {len(a_)}, {sum(a_):+.2f}$; остальное — {len(b_)}, {sum(b_):+.2f}$"
                   f" (пауза в росте {'ВКЛ' if PAUSE_UP else 'выкл, только запись'})")
    cd = [d for d in (L.get("done") or []) if d.get("crowd_ls")]
    if cd:                                             # (05.12) проверка фильтра: шорт, когда толпа уже в шортах, на истории хуже
        a_ = [d["pnl"] for d in cd if d["crowd_ls"] >= 1.0]; b_ = [d["pnl"] for d in cd if d["crowd_ls"] < 1.0]
        out.append(f"Толпа на входе (лонг/шорт по счетам Gate): ≥1 — сделок {len(a_)}, {sum(a_):+.2f}$; <1 — сделок {len(b_)}, {sum(b_):+.2f}$")
    xd = [d for d in (L.get("done") or []) if d.get("xfr_up") is not None and d.get("kind") == "pump"]
    if xd:                                             # (06.12) кандидат-фильтр: история — шорт лучше при P(+10%) ≥ 0,3 (⚠️ мало данных)
        a_ = [d["pnl"] for d in xd if d["xfr_up"] >= 0.3]; b_ = [d["pnl"] for d in xd if d["xfr_up"] < 0.3]
        out.append(f"Модель xfree на входе памп-шорта: P(+10%) ≥ 0,3 — сделок {len(a_)}, {sum(a_):+.2f}$; < 0,3 — {len(b_)}, {sum(b_):+.2f}$ (только запись)")
    for d in (L.get("done") or [])[-5:]:
        out.append(f"Закрыт {d['coin']} ({KINDS.get(d.get('kind'), KINDS['listing'])['ru']}): {d['outcome']}, {d['pnl']:+.2f}$")
    if PUMP_ON:
        out.append(pump_summary())
        st = TRACK.get("stat")
        if st:
            out.append(f"  памп слежу: " + ", ".join(f"{NAME[s_]} {n} монет" + (f" (ошибок {st['ошибок'].get(s_)})"
                                                                               if st["ошибок"].get(s_) else "")
                                                     for s_, n in st["монет"].items())
                       + f" · час до {st['час']}: кандидатов {st['кандидатов']}, проверка {st.get('сек', '?')} с")
        for x in (L.get("pump_skip") or [])[-3:]:
            out.append(f"  отсев {x['coin']} ({NAME.get(x['src'])}) {lt(x['t'] + 3600)}: {x['отсев']}")
        for s in (L.get("pump_sig") or [])[-5:]:
            out.append(f"  памп {s['coin']} {lt(s['t'] + 3600)}: {s['why']} → {s.get('state', '—')}"
                       + (f" | бумага: {', '.join(f'{k} {v:+.1f}%' for k, v in s['r'].items())}" if s.get("r") else ""))
    if PREM_ON:
        tp_ = L.get("tot_prem") or {}
        out.append(f"Переплата вживую ({'ЖИВОЙ' if PREM_LIVE else PREM_MODE}, ${PREM_USD:.0f} ×{LEV}, стоп +{PREM_SL * 100:g}%, "
                   + (f"тейк {PREM_TP * 100:g}%" if PREM_TP > 0 else "без тейка") + f", держу {PREM_HOLD_H:g} ч, позиций ≤{PREM_POS}): "
                   f"сделок {tp_.get('n', 0)}, стопов {tp_.get('sl', 0)}, {tp_.get('pnl', 0):+.2f}$"
                   + (f" · ⛔ {L['paused_prem']}" if L.get("paused_prem") else ""))
        out.append(prem_summary())
    if FLAGS_ON:
        tf_ = L.get("tot_flag") or {}
        fl_mode = ("ЖИВОЙ" if FLAG_SET else "живые выкл.: XUP_FLAG_SET пуст") if FLAG_LIVE else FLAG_MODE
        out.append(f"Метки Upbit вживую ({fl_mode}, ${FLAG_USD:.0f} ×{LEV}, стоп +{FLAG_SL * 100:g}%, "
                   f"держу {FLAG_HOLD_H:g} ч, позиций ≤{FLAG_POS}): сделок {tf_.get('n', 0)}, стопов {tf_.get('sl', 0)}, "
                   f"{tf_.get('pnl', 0):+.2f}$" + (f" · ⛔ {L['paused_flag']}" if L.get("paused_flag") else ""))
        for e in [x for x in (L.get("fev") or []) if x.get("live")][-4:]:
            out.append(f"  метка {e['coin']} {lt(e['t'])} «{e['flag']}» → {e['live']}")
        out.append(flags_summary())
    out.append(pre_summary())
    return "\n".join(out)

@mm.app.route("/upbit")
def upbit_page():
    if not ok():
        return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "режим": MODE, "пауза": L.get("paused"),
                        "настройки": {"позиция_$": USD, "плечо": LEV, "стоп_%": SL * 100, "держим_ч": HOLD_H,
                                      "позиций": MAX_POS, "общий_убыток_$": MAX_LOSS, "поздно_ч": LATE_H,
                                      "биржи": SOURCES},
                        "всего": L.get("tot"), "открыто": list((L.get("pos") or {}).values()),
                        "жду_торгов": L.get("wait"), "события": (L.get("ev") or [])[-50:],
                        "сделки": (L.get("done") or [])[-50:],
                        "рынков_known": {s_: len(v) for s_, v in (L.get("known_by") or {}).items()},
                        "памп": {"режим": PUMP_MODE if PUMP_ON else "off", "позиция_$": PUMP_USD, "позиций": PUMP_POS,
                                 "общий_убыток_$": PUMP_LOSS, "оборот_×": PUMP_MULT, "рост_%": PUMP_UP * 100,
                                 "больше_Gate_на_%": PUMP_GAP * 100, "всего": L.get("tot_pump"),
                                 "пауза": L.get("paused_pump"), "слежу_монет": {s_: len(v) for s_, v in (TRACK.get("coins") or {}).items()}}})

@mm.app.route("/upbit/pump")
def upbit_pump():
    """Корейский памп: все сигналы (и пропущенные) с итогом бумаги через 24 и 72 ч."""
    if not ok():
        return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "итог": pump_summary(), "предупреждения_бирж": flags_summary(),
                        "сигналы": [dict(s, час=lt(s["t"]), вход=lt(s["enter_at"])) for s in (L.get("pump_sig") or [])[-200:]],
                        "отсев": [dict(x, час=lt(x["t"] + 3600)) for x in (L.get("pump_skip") or [])[-100:]],
                        "слежение": TRACK.get("stat"),
                        "метки_бирж_события": (L.get("fev") or [])[-100:]})

@mm.app.route("/upbit/prem")
def upbit_prem():
    """Бумага «корейская переплата»: последние сигналы и итоги. &days=7 — итог за 7 дней."""
    if not ok():
        return "forbidden", 403
    with LOCK:
        try:
            days = float(request.args.get("days")) if request.args.get("days") else None
        except ValueError:
            days = None
        return jsonify({"версия": VERSION, "итог": prem_summary(days), "порог_%": PREM_MIN * 100,
                        "сигналы": [dict(e, когда=lt(e["t"])) for e in (L.get("prem") or [])[-200:]]})

@mm.app.route("/upbit/brief")
def upbit_brief():
    if not ok():
        return "forbidden", 403
    with LOCK:
        txt = brief()
    if request.args.get("tg") == "1":
        mm.tg(txt)
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/upbit/pause")
def upbit_pause():
    if not ok():
        return "forbidden", 403
    K = KINDS.get(request.args.get("kind"), KINDS["listing"])
    with LOCK:
        L[K["paused"]] = "вручную"
        save()
    return (f"пауза {K['gen']}: новых шортов нет, открытые бот ведёт дальше. "
            f"Снять: /upbit/resume{K['q']}")

@mm.app.route("/upbit/resume")
def upbit_resume():
    if not ok():
        return "forbidden", 403
    K = KINDS.get(request.args.get("kind"), KINDS["listing"])
    with LOCK:
        L[K["paused"]] = ""
        if request.args.get("reset") == "1":           # обнулить счёт убытка (после разбора)
            L[K["tot"]] = {"n": 0, "sl": 0, "time": 0, "other": 0, "pnl": 0.0}
        save()
    return f"{K['ru']}: работает" + (" — счёт обнулён" if request.args.get("reset") == "1" else "")

@mm.app.route("/upbit/close")
def upbit_close():
    if not ok():
        return "forbidden", 403
    coin = request.args.get("coin", "").upper()
    with LOCK:
        p = (L.get("pos") or {}).get(coin)
        if not p:
            return f"по {coin} открытого Upbit-шорта нет"
        done = close_now(p, "закрыта вручную", time.time())
    return f"{coin}: " + ("закрыт — итог в Telegram" if done else "закрыть не вышло — причина в Telegram")

threading.Thread(target=loop, daemon=True).start()   # и при off: новых нет, но открытые ведём до конца
threading.Thread(target=pump_loop, daemon=True).start()
threading.Thread(target=pre_wallet_loop, daemon=True).start()   # (v3.1) ранний сигнал листинга Bithumb
