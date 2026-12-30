"""ЛАБОРАТОРИЯ МОЗГА (19.12.2026, задачи владельца А и Б). Помощники для job_brain.py v2. Ничего не торгует.

Правила (записаны до работы):
  Метрики на час t (только данные ДО t; строка contract_stats Gate с time=T описывает час [T, T+1) — берём строки с time ≤ t−1 ч):
    график: оборот_3ч_к_суткам, сжатие_12ч_к_48ч, до_макс_7дн_%, до_мин_7дн_%, ход_6ч_%, ход_24ч_%; рынок: BTC_6ч_%;
    толпа: счета_лонг_шорт, крупные_лонг_шорт, тейкеры_покупка_продажа; деньги: ОИ_8ч_%, ликв_лонг_4ч_к_ОИ_%, ликв_шорт_4ч_к_ОИ_%,
    фандинг_% (последняя ставка Gate ≤ t); киты: HL_лучшие_нетто_млн, HL_худшие_нетто_млн (снимки бота xfwd, ближайший ≤ t).
    Нет на момент t (честно): новости и соцсети, стакан, сектор — в слепой проверке не используются.
  Итог часа t: ход за 24 ч (закрытие t+24 ч к закрытию t−1), макс. рост и макс. падение за 24 ч.
  Сильное движение — как в разборе: ≥ max(6%, 2,5 × обычный суточный ход монеты).

  А. Базовая частота и реестр признаков.
    Флаги для базовой частоты разбора: оборот>2, оборот<0,7, сжатие<0,4, до_макс<5%, до_мин<5%, BTC_6ч>+2%, BTC_6ч<−2%,
    ход_24ч>+5%, ход_24ч<−5%. Для каждого сильного движения — его набор флагов; база — все монеты-часы окна −48…−24 ч
    с тем же набором: сколько раз и в скольких пришло сильное движение в ту же сторону.
    Реестр: признак = 1–3 условия «метрика >|< порог» + сторона (вверх/вниз). Источник — предложения Opus из разбора и из
    «случай — контроль». Каждый день: окно −48…−24 ч, все монеты; срабатывание — первый час на монету в окне; доход — сторона ×
    ход за 24 ч − 0,2%; контроль — среднее по всем монетам-часам окна (та же сторона). Копится по дням.
    Предложить владельцу как новый тип точки: ≥ 30 дней со срабатываниями, разница «признак − контроль» > 0 в обеих половинах дней,
    средний доход после 0,2% > 0, t по дням ≥ Φ⁻¹(1 − 0,025/N), N — число признаков в реестре. Одиночные условия на метриках графика
    (оборот, сжатие, до_макс/мин, ход) не предлагаются — провалены в журнале (B2, G1, G2, B4, L2, ENTRY-1).
  Б. «Случай — контроль» вслепую.
    Для каждого сильного движения — 4 двойника: монеты в тот же час с ближайшими метриками графика (оборот, сжатие, до_макс,
    до_мин, ход_24ч), у которых за 24 ч НЕ было сильного движения в ту же сторону. Группа из 5 без отметки, порядок случайный.
    Шаг 1 (вслепую): Opus по всем метрикам на час начала выбирает, какая монета сделает сильное движение (сторона дана). Случайно — 20%.
    Шаг 2 (после ответа): Opus видит победителя и называет отличия — только в виде условий на метриках (идут в реестр) или
    «отличия не нашлось». Счёт угадываний копится.
  Раз в неделю (воскресенье после 09:00): 3 строки — какие признаки копятся и их счёт, как часто слепой Opus угадывает, что предлагаю.

  Дополнение 19.12 вечер (задача владельца «максимально широкий список», экспертная группа из 8 — docs/brain_features.md):
    Новые метрики из записи вперёд (job_brainfeed, снимок, сделанный до точки H, служит точке H): стакан, сделки, базис, Hyperliquid,
    DEX, новости и упоминания, тренды, рынок. Метрики сектора — по свечам (есть в истории): медиана хода монет того же сектора за
    6 и 24 ч (без самой монеты; сектор — самый узкий из её секторов CoinGecko, где ≥ 4 монеты эксперта) и монета минус сектор.
    Ранги: для метрик RANKED в окне считается ранг монеты среди всех монет того же часа (0…1) — метрика «имя~р».
    Пустышка: псевдослучайное число по монете и часу; признаки на ней — контроль метода. Если пустышка когда-нибудь «пройдёт» —
    метод сломан, сообщаю владельцу.
    Заранее записанные признаки группы (SEEDS) — в реестр с 19.12; пороги заданы до первых данных и не меняются.
    Поправка на число проверок: N = 1019 (журнал с ШИРОКО-1) + число признаков в реестре (растёт — порог только строже).
"""
import json, math, random, re, time, collections
from statistics import NormalDist
import numpy as np
import mapkit as K
import job_snap as SN
import zlib

METRICS = ["оборот_3ч_к_суткам", "сжатие_12ч_к_48ч", "до_макс_7дн_%", "до_мин_7дн_%", "ход_6ч_%", "ход_24ч_%", "BTC_6ч_%",
           "счета_лонг_шорт", "крупные_лонг_шорт", "тейкеры_покупка_продажа", "ОИ_8ч_%", "ликв_лонг_4ч_к_ОИ_%", "ликв_шорт_4ч_к_ОИ_%",
           "фандинг_%", "HL_лучшие_нетто_млн", "HL_худшие_нетто_млн"]
FEED = ["спред_бп", "глубина_1%_тыс", "глубина_1%_к_обороту_‰", "перекос_1%", "перекос_2%", "стена_покупки_доля", "стена_продажи_доля",
        "тейкер_перекос_1ч", "крупных_сделок_1ч", "крупные_перекос_1ч", "премия_марк_индекс_бп", "базис_перп_спот_бп", "доля_спота_в_обороте",
        "HL_фандинг_%", "HL_против_Gate_бп", "HL_оборот_к_Gate", "DEX_покупки_продажи_1ч", "DEX_оборот_1ч_к_суткам", "DEX_ликвидность_тыс",
        "упоминаний_1ч", "упоминаний_24ч", "тон_1ч", "киты_на_биржи_1ч", "киты_с_бирж_1ч", "событие_листинг", "событие_делистинг",
        "событие_взлом", "событие_разблокировка", "событие_партнёрство", "событие_ETF", "событие_раздача", "в_трендах_CoinGecko",
        "xnews_1ч", "xnews_напр_1ч", "сеть_на_биржи_4ч_тыс", "сеть_с_бирж_4ч_тыс"]
ZERO = {"упоминаний_1ч", "тон_1ч", "киты_на_биржи_1ч", "киты_с_бирж_1ч", "в_трендах_CoinGecko", "xnews_1ч", "xnews_напр_1ч"} | {k for k in FEED if k.startswith("событие_")}
HIST = ["xnews_24ч", "xnews_напр_24ч", "разлок_3дн_%капы"]          # из уже собранного сервером: лента xnews, выгрузка Tokenomist
MARKET = ["страх_жадность", "доля_BTC_%", "рынок_за_сутки_%", "стейблкоины_7д_%"]
SECTOR = ["сектор_6ч_%", "сектор_24ч_%", "монета_к_сектору_6ч_%", "монета_к_сектору_24ч_%"]
METRICS = METRICS + FEED + MARKET + SECTOR + HIST + ["пустышка"]
RANKED = ["перекос_2%", "глубина_1%_к_обороту_‰", "тейкер_перекос_1ч", "крупных_сделок_1ч", "стена_покупки_доля", "стена_продажи_доля",
          "базис_перп_спот_бп", "доля_спота_в_обороте", "HL_против_Gate_бп", "HL_оборот_к_Gate", "DEX_покупки_продажи_1ч", "упоминаний_24ч",
          "сектор_6ч_%", "монета_к_сектору_24ч_%"]
# Заранее записанные признаки экспертной группы (19.12, до первых данных). Формат: (условия, сторона, кто, почему).
# Адвокат дьявола убрал из реестра (остаются только сведениями для слепой проверки): события новостей — листинг (E6, E7, PN1 ❌),
# делистинг (H11 ✅ уже в xbdl), взлом/разлок (блок T/U и xmodel, не доказано), тон новостей (xnews проверяет ценой сам),
# киты Whale Alert (xflow уже пишет переводы на биржи), тренды CoinGecko (XB1 — шум).
SEEDS = [
    ([("перекос_2%~р", ">", 0.9)], 1, "стакан", "покупателей в стакане ±2% намного больше, чем продавцов"),
    ([("перекос_2%~р", "<", 0.1)], -1, "стакан", "продавцов в стакане ±2% намного больше"),
    ([("глубина_1%_к_обороту_‰~р", "<", 0.2), ("тейкер_перекос_1ч~р", ">", 0.8)], 1, "стакан", "тонкий стакан и агрессивные покупки"),
    ([("глубина_1%_к_обороту_‰~р", "<", 0.2), ("тейкер_перекос_1ч~р", "<", 0.2)], -1, "стакан", "тонкий стакан и агрессивные продажи"),
    ([("крупных_сделок_1ч~р", ">", 0.9), ("крупные_перекос_1ч", ">", 0.3)], 1, "стакан", "много крупных сделок, и это покупки"),
    ([("крупных_сделок_1ч~р", ">", 0.9), ("крупные_перекос_1ч", "<", -0.3)], -1, "стакан", "много крупных сделок, и это продажи"),
    ([("стена_покупки_доля~р", ">", 0.9), ("перекос_2%", ">", 0)], 1, "стакан", "одна большая заявка на покупку держит цену"),
    ([("стена_продажи_доля~р", ">", 0.9), ("перекос_2%", "<", 0)], -1, "стакан", "одна большая заявка на продажу давит цену"),
    ([("базис_перп_спот_бп~р", "<", 0.1)], 1, "квант", "спот дороже фьючерса — спрос на настоящие монеты"),
    ([("базис_перп_спот_бп~р", ">", 0.9)], -1, "квант", "фьючерс перегрет относительно спота"),
    ([("доля_спота_в_обороте~р", ">", 0.9), ("ход_6ч_%", ">", 0)], 1, "трейдер", "рост идёт на споте, а не на плечах"),
    ([("HL_против_Gate_бп~р", ">", 0.9)], 1, "стакан", "на Hyperliquid платят дороже — там покупают первыми"),
    ([("HL_против_Gate_бп~р", "<", 0.1)], -1, "стакан", "на Hyperliquid дешевле — там продают первыми"),
    ([("HL_оборот_к_Gate~р", ">", 0.9), ("тейкер_перекос_1ч", ">", 0.1)], 1, "блокчейн", "оборот уходит на Hyperliquid при покупках"),
    ([("DEX_покупки_продажи_1ч~р", ">", 0.9)], 1, "блокчейн", "на DEX покупок намного больше, чем продаж"),
    ([("DEX_покупки_продажи_1ч~р", "<", 0.1)], -1, "блокчейн", "на DEX продаж намного больше"),
    ([("DEX_оборот_1ч_к_суткам", ">", 2), ("DEX_покупки_продажи_1ч", ">", 1.2)], 1, "блокчейн", "всплеск оборота на DEX с перевесом покупок"),
    ([("упоминаний_24ч~р", ">", 0.9), ("ход_24ч_%", "<", 5)], 1, "психолог", "о монете много говорят, а цена ещё не ушла"),
    ([("сектор_24ч_%", ">", 5), ("монета_к_сектору_24ч_%", "<", -3)], 1, "макро", "сектор вырос, монета отстала — догонит"),
    ([("сектор_24ч_%", "<", -5), ("монета_к_сектору_24ч_%", ">", 3)], -1, "макро", "сектор упал, монета держится — догонит вниз"),
    ([("монета_к_сектору_24ч_%~р", ">", 0.9), ("сектор_24ч_%", "<", 0)], 1, "трейдер", "сектор падает, а монета сильнее всех — лидер"),
    ([("сектор_6ч_%~р", ">", 0.9), ("монета_к_сектору_6ч_%", "<", 0)], 1, "макро", "в сектор пришли деньги последних 6 ч, монета ещё не выросла"),
    ([("пустышка", ">", 0.9)], 1, "адвокат дьявола", "ПУСТЫШКА — проверка метода, не должна пройти"),
    ([("пустышка", ">", 0.9)], -1, "адвокат дьявола", "ПУСТЫШКА — проверка метода, не должна пройти"),
]
N_JOURNAL = 1019        # журнал вместе с ШИРОКО-1 (job_wide1)
CHART = {"оборот_3ч_к_суткам", "сжатие_12ч_к_48ч", "до_макс_7дн_%", "до_мин_7дн_%", "ход_6ч_%", "ход_24ч_%"}
FLAGS = {"оборот>2": ("оборот_3ч_к_суткам", ">", 2), "оборот<0,7": ("оборот_3ч_к_суткам", "<", 0.7), "сжатие<0,4": ("сжатие_12ч_к_48ч", "<", 0.4),
         "до_макс<5%": ("до_макс_7дн_%", "<", 5), "до_мин<5%": ("до_мин_7дн_%", "<", 5), "BTC_6ч>+2%": ("BTC_6ч_%", ">", 2),
         "BTC_6ч<−2%": ("BTC_6ч_%", "<", -2), "ход_24ч>+5%": ("ход_24ч_%", ">", 5), "ход_24ч<−5%": ("ход_24ч_%", "<", -5)}
FAILED_TXT = ("Провалено в журнале (не предлагать): сжатие волатильности (G1), накопление — оборот ×3 при плоской цене (G2), «начало "
              "разгона» и 11 признаков на входе — оборот, сила часа, пробой 30-дн. максимума, рост 24/72 ч, BTC за 4 ч (B1, B2: AUC 0,47–0,51), "
              "пробой 30-дн. максимума (B4), пробой 7-дн. максимума в росте (L2), 10 форм входа включая сжатие и ложный пробой (ENTRY-1), "
              "толпа: вся толпа в лонге/шорте, толпа против крупных, фандинг-крайности, капитуляция по ликвидациям (ТОЛПА-1, ТОЛПА-2), "
              "у дна/у вершины недели, моментум и разворот по дням (D-серия), компас, утечка перед анонсами Binance (E7), лонг после анонса "
              "листинга (E6, PN1), перекос стакана на минутах (SC6) и исчезновение продаж из стакана перед пампом (xbook), DEX раньше биржи "
              "(DEX1), киты Hyperliquid в наших монетах (M2), опционы (v3), механический SMC (SMC-1). Уже проверяют другие модули: делистинг "
              "(xbdl), разлоки (xmodel, блок T/U — не доказано), направление новостей по категориям (xnews), переводы на биржи (xflow).")
COST = 0.002
FAILED_M = {"счета_лонг_шорт", "крупные_лонг_шорт", "тейкеры_покупка_продажа", "ОИ_8ч_%", "ликв_лонг_4ч_к_ОИ_%", "ликв_шорт_4ч_к_ОИ_%",
            "фандинг_%", "фандинг_прогноз_%", "HL_фандинг_%", "премия_марк_индекс_бп"}

def f(x):
    try: return float(x)
    except Exception: return float("nan")

# ───────────── метрики по монете ─────────────
def coin_series(c, now, btc, hl):
    cs = [x for x in SN.candles(c, "1h", 260) if x[0] + 3600 <= now]
    if len(cs) < 200: return None
    T = np.array([x[0] for x in cs]); O = np.array([x[1] for x in cs], float); H = np.array([x[2] for x in cs], float)
    L = np.array([x[3] for x in cs], float); C = np.array([x[4] for x in cs], float); V = np.array([x[5] for x in cs], float)
    st = sorted([x for x in SN.stats(c, "1h", 100) if isinstance(x, dict)], key=lambda x: int(x.get("time") or 0))
    stt = [int(x.get("time") or 0) for x in st]
    fu = K.get(f"{K.GATE}/futures/usdt/funding_rate", {"contract": c, "limit": 30}) or []
    fu = sorted([(int(x["t"]), f(x["r"])) for x in fu if isinstance(x, dict) and "t" in x])
    lr = np.diff(np.log(C)); sd24 = float(np.std(lr[-200:])) * math.sqrt(24) * 100
    return {"c": c, "T": T, "O": O, "H": H, "L": L, "C": C, "V": V, "st": st, "stt": stt, "fu": fu, "sd24": sd24, "btc": btc, "hl": hl}

def metrics_at(S, i):
    """Метрики на начало часа i (данные до него)."""
    T, H, L, C, V = S["T"], S["H"], S["L"], S["C"], S["V"]
    if i < 170: return None
    t = int(T[i]); m = {}
    m["оборот_3ч_к_суткам"] = float(V[i - 3:i].mean() / max(1e-9, V[i - 24:i].mean()))
    m["сжатие_12ч_к_48ч"] = float((H[i - 12:i].max() - L[i - 12:i].min()) / max(1e-12, H[i - 48:i].max() - L[i - 48:i].min()))
    m["до_макс_7дн_%"] = float((H[i - 168:i].max() / C[i - 1] - 1) * 100); m["до_мин_7дн_%"] = float((1 - L[i - 168:i].min() / C[i - 1]) * 100)
    m["ход_6ч_%"] = float((C[i - 1] / C[i - 7] - 1) * 100); m["ход_24ч_%"] = float((C[i - 1] / C[i - 25] - 1) * 100)
    b = S["btc"]; m["BTC_6ч_%"] = float((b[t - 3600] / b[t - 7 * 3600] - 1) * 100) if (t - 3600 in b and t - 7 * 3600 in b) else float("nan")
    k = int(np.searchsorted(S["stt"], t - 3600, "right")) - 1
    if k >= 8:
        a, a8 = S["st"][k], S["st"][k - 8]; oi = f(a.get("open_interest_usd"))
        m["счета_лонг_шорт"] = f(a.get("lsr_account")); m["крупные_лонг_шорт"] = f(a.get("top_lsr_size")); m["тейкеры_покупка_продажа"] = f(a.get("lsr_taker"))
        m["ОИ_8ч_%"] = (oi / f(a8.get("open_interest_usd")) - 1) * 100 if f(a8.get("open_interest_usd")) > 0 else float("nan")
        ll = sum(f(x.get("long_liq_usd")) for x in S["st"][k - 3:k + 1]); sl = sum(f(x.get("short_liq_usd")) for x in S["st"][k - 3:k + 1])
        m["ликв_лонг_4ч_к_ОИ_%"] = 100 * ll / oi if oi > 0 else float("nan"); m["ликв_шорт_4ч_к_ОИ_%"] = 100 * sl / oi if oi > 0 else float("nan")
    fu = [r for tt, r in S["fu"] if tt <= t]
    m["фандинг_%"] = fu[-1] * 100 if fu else float("nan")
    snap = None
    for tt, d in S["hl"]:
        if tt <= t: snap = d
    coin = S["c"][:-5].upper()
    if snap:
        g = ((snap.get("good") or {}).get("монеты") or {}).get(coin) or {}; bd = ((snap.get("bad") or {}).get("монеты") or {}).get(coin) or {}
        m["HL_лучшие_нетто_млн"] = f(g.get("нетто_$", 0)) / 1e6; m["HL_худшие_нетто_млн"] = f(bd.get("нетто_$", 0)) / 1e6
    fd = (S.get("feed") or {}).get(t)                                      # снимок сделан до t (см. job_brainfeed)
    if fd:
        row = fd.get("row") or {}
        for k in FEED:
            v = row.get(k, 0.0 if k in ZERO else None)
            if v is not None: m[k] = f(v)
        if fd.get("упом24") is not None: m["упоминаний_24ч"] = float(fd["упом24"])
        for k in MARKET:
            if (fd.get("рынок") or {}).get(k) is not None: m[k] = f(fd["рынок"][k])
    sc = (S.get("sec") or {}).get(t)
    if sc:
        m["сектор_6ч_%"], m["сектор_24ч_%"] = sc
        if "ход_6ч_%" in m: m["монета_к_сектору_6ч_%"] = m["ход_6ч_%"] - sc[0]
        if "ход_24ч_%" in m: m["монета_к_сектору_24ч_%"] = m["ход_24ч_%"] - sc[1]
    nw = S.get("xnews")
    if nw and nw["с"] <= t - 86400:
        xs = [x for x in nw["items"] if t - 86400 <= x[0] < t]
        m["xnews_24ч"] = float(len(xs)); m["xnews_напр_24ч"] = float(sum(d * s_ for tt, d, s_ in xs))
    if S.get("разлоки") is not None:
        m["разлок_3дн_%капы"] = 100.0 * sum(fr for tt, fr in S["разлоки"] if t < tt <= t + 3 * 86400)
    m["пустышка"] = (zlib.crc32(f"{S['c']}|{t}".encode()) % 10000) / 10000.0
    return {k: round(v, 3) for k, v in m.items() if isinstance(v, float) and math.isfinite(v)}

def feed_rows(c, feed):
    """{H: {"row": метрики монеты, "рынок": …, "упом24": сумма упоминаний за 24 снимка или None, "новости": заголовки}}."""
    out, hs = {}, sorted(feed)
    for H in hs:
        d = feed[H]; row = (d.get("монеты") or {}).get(c)
        if row is None: continue
        prev = [((feed.get(H - q * 3600) or {}).get("монеты") or {}).get(c) for q in range(24)]
        prev = [p for p in prev if p is not None]
        out[H] = {"row": row, "рынок": d.get("_рынок") or {}, "упом24": sum(f(p.get("упоминаний_1ч", 0)) for p in prev) if len(prev) >= 20 else None,
                  "новости": (d.get("_новости") or {}).get(c) or [], "сектор": row.get("сектор") or []}
    return out

def xnews_index(items):
    """Лента xnews сервера → {тикер: {"с": начало покрытия, "items": [(t, направление, сила)]}}."""
    if not items: return {}
    t0 = min(int(x.get("seen") or 1e12) for x in items); out = collections.defaultdict(lambda: {"с": t0, "items": []})
    for x in items:
        d = (x.get("ai") or {}).get("dir", x.get("dir")) or 0
        for c in x.get("coins") or []:
            out[str(c).upper()]["items"].append((int(x.get("seen") or 0), int(d), f(x.get("strength") or 0)))
            out[str(c).upper()].setdefault("titles", []).append((int(x.get("seen") or 0), int(d), f(x.get("strength") or 0), str(x.get("title", ""))[:160]))
    return dict(out)

UNL_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/main/data/tokenomist/events.json.gz"
def load_unlocks():
    """Разовые разлоки (cliff) из выгрузки Tokenomist 06.12 (−1…+1 год): {тикер: [(время, доля капитализации)]}; даты с точностью
    «месяц/квартал/год» не берём. График мог пересматриваться задним числом (план без Point in Time) — сведения, не проверка."""
    import gzip
    from datetime import datetime
    try:
        r = K.get(UNL_URL, js=False)
        d = json.loads(gzip.decompress(r if isinstance(r, (bytes, bytearray)) else r.content).decode())
    except Exception as e:
        K.log("разлоки:", str(e)[:80]); return None
    out = collections.defaultdict(list)
    for k, v in d.items():
        for e in v.get("data") or []:
            cu = e.get("cliffUnlocks") or {}; br = cu.get("allocationBreakdown") or []
            if {b.get("unlockPrecision") for b in br} & {"month", "quarter", "year"}: continue
            try: t = int(datetime.fromisoformat(e["unlockDate"].replace("Z", "+00:00")).timestamp())
            except Exception: continue
            fr = f(cu.get("valueToMarketCap"))
            if math.isfinite(fr) and fr > 0: out[(k.split(":", 1)[1] if ":" in k else str(e.get("tokenSymbol", ""))).upper()].append((t, fr))
    return dict(out)

def sector_of(c, meta, members):
    secs = [x for x in ((meta.get("сектор") or {}).get(c[:-5].upper()) or []) if len(members.get(x, ())) >= 4]
    return min(secs, key=lambda x: (len(members[x]), x)) if secs else None

def add_sectors(ALL, meta):
    """Медиана хода за 6 и 24 ч монет того же сектора (без самой монеты), по закрытым свечам до t."""
    if not meta: return
    members = collections.defaultdict(set)
    for c in ALL:
        for x in (meta.get("сектор") or {}).get(c[:-5].upper()) or []: members[x].add(c)
    ix = {c: {int(t): q for q, t in enumerate(S["T"])} for c, S in ALL.items()}
    for c, S in ALL.items():
        sec = sector_of(c, meta, members); S["сектор"] = sec; S["sec"] = {}
        if not sec: continue
        others = [o for o in members[sec] if o != c]
        for i in range(170, len(S["T"]) + 1):
            t = int(S["T"][i]) if i < len(S["T"]) else int(S["T"][-1]) + 3600
            r6, r24 = [], []
            for o in others:
                Q = ALL[o]; j = ix[o].get(t)
                if j is None and t == int(Q["T"][-1]) + 3600: j = len(Q["T"])
                if j is None or j < 25: continue
                r6.append((Q["C"][j - 1] / Q["C"][j - 7] - 1) * 100); r24.append((Q["C"][j - 1] / Q["C"][j - 25] - 1) * 100)
            if len(r6) >= 3: S["sec"][t] = (round(float(np.median(r6)), 3), round(float(np.median(r24)), 3))

def outcome(S, i):
    """Итог 24 ч после начала часа i: ход, макс. рост, макс. падение (%), было ли сильное движение вверх/вниз."""
    T, H, L, C = S["T"], S["H"], S["L"], S["C"]
    j = i + 24
    if j > len(C): return None
    base = C[i - 1]; up = (H[i:j].max() / base - 1) * 100; dn = (1 - L[i:j].min() / base) * 100; thr = max(6.0, 2.5 * S["sd24"])
    return {"ход_%": float((C[j - 1] / base - 1) * 100), "вверх": bool(up >= thr), "вниз": bool(dn >= thr)}

def load_all(coins, now, bot, feed=None, meta=None, news=None, unl=None):
    bb = SN.candles("BTC_USDT", "1h", 260); btc = {x[0]: x[4] for x in bb}
    hl = []
    try:
        d = bot("/fwd/export", kind="hl", since=now - 3 * 86400, limit=100) or {}
        hl = sorted((int(r["t"]), r["d"]) for r in d.get("rows") or [])
    except Exception:
        pass
    out = {}; NX = xnews_index(news)
    for c in coins:
        try:
            S = coin_series(c, now, btc, hl)
            if S:
                sym = c[:-5].upper(); S["feed"] = feed_rows(c, feed or {}); S["имя"] = ((meta or {}).get("имя") or {}).get(sym, "")
                S["xnews"] = NX.get(sym) if NX else None
                if NX and S["xnews"] is None: S["xnews"] = {"с": min(v["с"] for v in NX.values()), "items": []}
                S["разлоки"] = (unl or {}).get(sym, []) if unl is not None else None
                out[c] = S
        except Exception as e:
            K.log("лаборатория мозга", c, str(e)[:60])
    try: add_sectors(out, meta or {})
    except Exception as e: K.log("сектора:", str(e)[:80])
    return out

# ───────────── А. базовая частота и реестр ─────────────
def holds(m, cond):
    k, op, thr = cond; v = m.get(k)
    return v is not None and (v > thr if op == ">" else v < thr)

def flagset(m): return tuple(sorted(n for n, cnd in FLAGS.items() if holds(m, cnd)))

def window(ALL, now, a_h=48, b_h=24):
    """Монеты-часы окна [now−a, now−b): (монета, i, метрики, итог)."""
    out = []
    for c, S in ALL.items():
        T = S["T"]
        for i in range(int(np.searchsorted(T, now - a_h * 3600)), int(np.searchsorted(T, now - b_h * 3600))):
            m = metrics_at(S, i); o = outcome(S, i)
            if m and o: out.append((c, i, m, o))
    by = collections.defaultdict(list)
    for c, i, m, o in out: by[int(ALL[c]["T"][i])].append(m)
    for ms in by.values():
        for k in RANKED:
            vals = sorted(m[k] for m in ms if k in m)
            if len(vals) < 10: continue
            for m in ms:
                if k in m: m[k + "~р"] = round((np.searchsorted(vals, m[k], "left") + np.searchsorted(vals, m[k], "right")) / 2 / len(vals), 3)
    return out

def base_rate(W, fs, side):
    hits = [o for c, i, m, o in W if all(n in flagset(m) for n in fs)] if fs else []
    if not hits: return {"раз": 0}
    k = sum(o["вверх" if side > 0 else "вниз"] for o in hits)
    allk = sum(o["вверх" if side > 0 else "вниз"] for c, i, m, o in W)
    return {"раз": len(hits), "движение_пришло": k, "доля_%": round(100 * k / len(hits), 1), "у_всех_монет_%": round(100 * allk / max(1, len(W)), 1)}

def norm_feature(x):
    """Предложение Opus → признак реестра или None (если не по метрикам или провалено в журнале)."""
    try:
        conds = []
        for cnd in (x.get("условия") or [])[:3]:
            k, op, thr = str(cnd.get("метрика")), str(cnd.get("условие")), float(cnd.get("порог"))
            if (k not in METRICS and not (k.endswith("~р") and k[:-2] in RANKED)) or op not in (">", "<"): return None
            conds.append((k, op, round(thr, 2)))
        side = 1 if str(x.get("сторона", "")).startswith("вверх") else -1 if str(x.get("сторона", "")).startswith("вниз") else 0
        if not conds or not side: return None
        if len(conds) == 1 and conds[0][0] in CHART: return None                # провалено (B2/G1/G2/B4/L2/ENTRY-1)
        if all(k in FAILED_M for k, op, thr in conds): return None              # только толпа/фандинг/ОИ/ликвидации — провалено (ТОЛПА-1/2)
        key = ("+" if side > 0 else "−") + " & ".join(f"{k}{op}{thr}" for k, op, thr in sorted(conds))
        return {"ключ": key, "условия": conds, "сторона": side, "почему": str(x.get("почему", ""))[:200]}
    except Exception:
        return None

def registry_add(reg, props, src, now):
    n = 0
    for x in props or []:
        F = norm_feature(x)
        if F and F["ключ"] not in reg:
            reg[F["ключ"]] = {**F, "источник": src, "с": now, "дни": {}}; n += 1
    return n

def registry_seed(reg, now):
    n = 0
    for conds, side, who, why in SEEDS:
        key = ("+" if side > 0 else "−") + " & ".join(f"{k}{op}{thr}" for k, op, thr in sorted(conds))
        if key not in reg:
            reg[key] = {"ключ": key, "условия": [list(x) for x in conds], "сторона": side, "почему": why, "источник": "группа: " + who,
                        "с": now, "дни": {}, "пустышка": "пустышка" in key}; n += 1
    return n

def registry_day(reg, W, day):
    if not W: return
    for side in (1, -1):
        ctrl = float(np.mean([side * o["ход_%"] / 100 for c, i, m, o in W])) - COST
        for key, F in reg.items():
            if F["сторона"] != side or day in F["дни"]: continue
            seen, R = set(), []
            for c, i, m, o in W:
                if c in seen or not all(holds(m, cd) for cd in F["условия"]): continue
                seen.add(c); R.append(side * o["ход_%"] / 100 - COST)
            F["дни"][day] = {"n": len(R), "доход": round(float(np.mean(R)), 5) if R else None, "контроль": round(ctrl, 5)}

def registry_score(reg):
    N = N_JOURNAL + len(reg); thr = NormalDist().inv_cdf(1 - 0.025 / N); out = []
    for key, F in reg.items():
        d = [v for k, v in sorted(F["дни"].items()) if v.get("n")]
        if not d: out.append({"ключ": key, "дней": 0}); continue
        diff = np.array([v["доход"] - v["контроль"] for v in d]); ret = np.array([v["доход"] for v in d]); h = len(d) // 2
        t = float(diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff)))) if len(diff) > 2 and diff.std() > 0 else 0.0
        ok = len(d) >= 30 and diff[:h].mean() > 0 and diff[h:].mean() > 0 and ret.mean() > 0 and t >= thr
        out.append({"ключ": key, "дней": len(d), "срабатываний": int(sum(v["n"] for v in d)), "сверх_контроля_%": round(100 * float(diff.mean()), 3),
                    "доход_%": round(100 * float(ret.mean()), 3), "t": round(t, 2), "порог_t": round(thr, 2),
                    "предложить": bool(ok) and not F.get("пустышка"), "пустышка": bool(F.get("пустышка")), "пустышка_прошла": bool(ok) and bool(F.get("пустышка"))})
    return sorted(out, key=lambda r: -(r.get("t") or 0))

# ───────────── Б. «случай — контроль» вслепую ─────────────
TW = ["оборот_3ч_к_суткам", "сжатие_12ч_к_48ч", "до_макс_7дн_%", "до_мин_7дн_%", "ход_24ч_%"]

def twins(ALL, mv, k=4):
    S = ALL.get(mv["c"])
    if not S: return None
    i = int(np.searchsorted(S["T"], mv["начало"]))
    m0 = metrics_at(S, i)
    if not m0: return None
    cand = []
    for c, Q in ALL.items():
        if c == mv["c"]: continue
        j = int(np.searchsorted(Q["T"], mv["начало"]))
        if j >= len(Q["T"]) or Q["T"][j] != mv["начало"]: continue
        m = metrics_at(Q, j); o = outcome(Q, j) or {}
        if not m or o.get("вверх" if mv["side"] > 0 else "вниз"): continue
        cand.append((c, m))
    if len(cand) < k: return None
    X = np.array([[m.get(q, 0) for q in TW] for c, m in cand], float); x0 = np.array([m0.get(q, 0) for q in TW], float)
    sd = np.nanstd(np.vstack([X, x0]), 0) + 1e-9; D = np.sqrt(np.nansum(((X - x0) / sd) ** 2, 1))
    return [(mv["c"], m0)] + [cand[q] for q in np.argsort(D)[:k]]

def mask(txt, c, name):
    sym = c[:-5]
    txt = re.sub(rf"(?<![A-Za-z0-9])[$#]?{re.escape(sym)}(?![A-Za-z0-9])", "МОНЕТА", txt, flags=re.I)
    if name and len(name) >= 3: txt = re.sub(re.escape(name), "МОНЕТА", txt, flags=re.I)
    return txt

def heads(S, t, hours=6):
    """Заголовки, известные до t: снимки записи вперёд за прошлые 6 ч + лента xnews за 24 ч (до 4 штук)."""
    out = []
    for H in sorted((S.get("feed") or {}), reverse=True):
        if t - hours * 3600 <= H <= t:
            out += [x.get("title", "") for x in (S["feed"][H].get("новости") or [])]
    for tt, d, s_, ti in ((S.get("xnews") or {}).get("titles") or [])[::-1]:
        if t - 86400 <= tt < t: out.append(ti)
    seen, res = set(), []
    for h in out:
        k = h[:60].lower()
        if h and k not in seen: seen.add(k); res.append(h[:160])
    return res[:4]

def case_control(ALL, moves, ask, jparse, now):
    groups = []
    for mv in moves:
        g = twins(ALL, mv)
        if not g: continue
        order = g[:]; random.Random(f"{mv['c']}{mv['начало']}").shuffle(order)
        labels = "ABCDE"[:len(order)]
        groups.append({"движение": mv, "состав": [(labels[q], c, m) for q, (c, m) in enumerate(order)],
                       "ответ": labels[[c for c, m in order].index(mv["c"])]})
    if not groups: return {"t": now, "групп": 0}
    def tab(G, reveal=False):
        mv = G["движение"]; side = "ВВЕРХ" if mv["side"] > 0 else "ВНИЗ"
        s = f"Группа {groups.index(G) + 1}: время {time.strftime('%d.%m %H:00', time.gmtime(mv['начало'] + 3 * 3600))} Мск, одна из монет сделает сильное движение {side} за 24 ч.\n"
        mk = {k: v for k, v in (G["состав"][0][2] or {}).items() if k in MARKET or k == "BTC_6ч_%"}
        if mk: s += f"  рынок в этот час: {json.dumps(mk, ensure_ascii=False)}\n"
        for lab, c, m in G["состав"]:
            m = {k: v for k, v in m.items() if k not in mk and k != "пустышка" and not (k in ZERO and not v)}
            S_ = ALL.get(c) or {}; extra = ""
            if S_.get("сектор"): extra += f" сектор: {S_['сектор']};"
            hs = heads(S_, mv["начало"])
            if hs: extra += " новости до начала: " + " | ".join(mask(h, c, S_.get("имя", "")) if not reveal else h for h in hs)
            s += f"  {lab}{' (' + c[:-5] + ')' if reveal else ''}: {json.dumps(m, ensure_ascii=False)}{extra}\n"
        if reveal: s += f"  ПОШЛА: {G['ответ']} ({mv['c'][:-5]}, {mv['размер_%']}%)\n"
        return s
    sys1 = ("Ты — эксперт по рынку. В каждой группе монеты похожи по графику; одна из них в ближайшие 24 ч сделает сильное движение в "
            "указанную сторону. По метрикам на час начала (толпа, деньги, фандинг, киты, график — описание метрик ниже) выбери, какая "
            "именно, и одной строкой — чем выделяется. Названия монет скрыты. Ответ — ТОЛЬКО JSON без двойных кавычек внутри текста.")
    legend = ("Метрики: " + ", ".join(METRICS) + ". Строка толпы Gate — за прошлый закрытый час; HL_лучшие/худшие — нетто-позиции кошельков "
              "Hyperliquid, млн $. Стакан, сделки, базис, DEX, упоминания, тренды — снимок записи вперёд, сделанный до начала часа (если есть). "
              "Сектор — медиана хода монет того же сектора. xnews — лента новостей сервера за 24 ч (направление −1/0/+1 × сила). "
              "разлок_3дн_%капы — разовые разлоки в ближайшие 3 дня, % капитализации. Нулевые счётчики (упоминания, события, киты) не показаны. Новости — заголовки до начала, монета скрыта словом МОНЕТА. "
              "В признаках можно использовать ранг среди монет того же часа: имя~р (0…1) для " + ", ".join(RANKED) + ".")
    u1 = legend + "\n\n" + "\n".join(tab(G) for G in groups) + "\nОтвет JSON: {\"выбор\": [{\"группа\": 1, \"монета\": \"A\", \"чем\": \"…\", \"уверенность\": 0–100}, …]}"
    a1, m1 = ask(["opus", "sonnet"], sys1, u1); j1 = jparse(a1) if a1 else None
    picks = {int(x.get("группа", 0)): str(x.get("монета", "")).strip()[:1].upper() for x in (j1 or {}).get("выбор") or [] if isinstance(x, dict)}
    for q, G in enumerate(groups):                                # (30.12) нет ответа или буквы нет в группе — это НЕ промах: None, в счёт не идёт
        v = picks.get(q + 1); G["выбор"] = v if v and v in [l for l, c, m in G["состав"]] else None
        G["угадал"] = None if G["выбор"] is None else G["выбор"] == G["ответ"]
    sys2 = ("Теперь ответ известен. Для каждой группы назови отличия победителя от двойников, которые могли быть видны ДО начала, "
            "ТОЛЬКО как условия на метриках (метрика, > или <, порог) и сторону; если отличия нет — так и скажи. Затем — какие отличия "
            "повторяются в нескольких группах. " + FAILED_TXT + " Ответ — ТОЛЬКО JSON без двойных кавычек внутри текста.")
    u2 = legend + "\n\n" + "\n".join(tab(G, True) for G in groups) + (
        "\nОтвет JSON: {\"группы\": [{\"группа\": 1, \"отличие\": \"строка или отличия не нашлось\"}], \"признаки\": [{\"условия\": "
        "[{\"метрика\": \"…\", \"условие\": \">\", \"порог\": число}], \"сторона\": \"вверх|вниз\", \"почему\": \"…\"}]}")
    a2, m2 = ask(["opus", "sonnet"], sys2, u2); j2 = jparse(a2) if a2 else None
    for x in (j2 or {}).get("группы") or []:
        try: groups[int(x.get("группа")) - 1]["отличие"] = str(x.get("отличие", ""))[:200]
        except Exception: pass
    return {"t": now, "групп": len(groups), "ответов": sum(G["выбор"] is not None for G in groups), "угадал": sum(G["угадал"] is True for G in groups), "случайно_%": 20,
            "модель": m1 if a1 else None, "без_ИИ": players(groups),
            "группы": [{"монета": G["движение"]["c"], "сторона": G["движение"]["side"], "ответ": G["ответ"], "выбор": G.get("выбор"),
                        "угадал": G["угадал"], "отличие": G.get("отличие", ""), "двойники": [c for l, c, m in G["состав"] if c != G["движение"]["c"]]}
                       for G in groups], "признаки": (j2 or {}).get("признаки") or []}

# Игроки без ИИ: простые правила, заданные 30.12.2026 ДО первых данных. Играют в ту же слепую игру каждый день, даже когда ИИ молчит:
# это честная планка (ИИ должен обыграть не только монетку, но и их) и сама по себе проверка метрик. Близнецы подобраны по обороту, сжатию,
# близости к краю и ходу за сутки, поэтому эти пять метрик игрокам запрещены.
PLAYERS = {"рост ОИ": ("ОИ_8ч_%", 1), "толпа против хода": ("счета_лонг_шорт", None), "фандинг против хода": ("фандинг_%", None), "тонкий стакан": ("глубина_1%_к_обороту_‰", -1),
           "крупные сделки": ("крупных_сделок_1ч", 1), "сделки по ходу": ("тейкер_перекос_1ч", 2)}

def players(groups):
    """Для каждого правила: сколько групп смог сыграть и сколько угадал. Метрика нужна у всех монет группы, иначе не играет — это не промах."""
    out = {}
    for nm, (k, d) in PLAYERS.items():
        n = g_ = 0
        for G in groups:
            side = 1 if G["движение"]["side"] > 0 else -1; s = -side if d is None else side if d == 2 else d
            v = [(m.get(k), l) for l, c, m in G["состав"]]
            if any(not isinstance(x, (int, float)) or x != x for x, l in v) or len({x for x, l in v}) < len(v): continue
            n += 1; g_ += max(v, key=lambda q: s * q[0])[1] == G["ответ"]
        out[nm] = [n, g_]
    return out

def blind_fix(hist):
    """Пересчёт прошлых дней по записанным выборам: пустой ответ — не промах. Можно вызывать каждый круг: повтор ничего не меняет."""
    for h in hist:
        gs = h.get("группы") or []
        for g in gs:
            if g.get("выбор") not in list("ABCDE"): g["выбор"] = None; g["угадал"] = None
            else: g["угадал"] = g["выбор"] == g.get("ответ")
        if gs: h["ответов"] = sum(g["выбор"] is not None for g in gs); h["угадал"] = sum(g["угадал"] is True for g in gs)
        else: h.setdefault("ответов", 0); h.setdefault("угадал", 0)
    return hist

def tail_p(k, n, p=0.2):
    """Вероятность угадать k и больше из n наугад."""
    from math import comb
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)) if n else 1.0

def blind_stats(hist):
    """групп — только те, где был ответ. Молчание считается отдельно. Меньше 30 ответов — вывода нет."""
    hist = blind_fix(hist); allg = sum(h.get("групп", 0) for h in hist); n = sum(h["ответов"] for h in hist); k = sum(h["угадал"] for h in hist); pl = {}
    for h in hist:
        for nm, (a, b) in (h.get("без_ИИ") or {}).items(): q = pl.setdefault(nm, [0, 0]); q[0] += a; q[1] += b
    return {"групп": n, "угадал": k, "без_ответа": allg - n, "доля_%": round(100 * k / n, 1) if n else None, "случайно_%": 20, "наугад_не_хуже": round(tail_p(k, n), 3) if n else None,
            "вывод": "рано" if n < 30 else "лучше случайного" if tail_p(k, n) < 0.01 else "не лучше случайного",
            "без_ИИ": {nm: {"групп": a, "угадал": b, "доля_%": round(100 * b / a, 1) if a else None, "вывод": "рано" if a < 30 else "лучше случайного" if tail_p(b, a) < 0.01 / len(PLAYERS) else "не лучше случайного"} for nm, (a, b) in pl.items()}}

SILENT_H, REMIND_D = 26, 7                                        # разбор раз в сутки: 26 часов без ответа — уже молчание; напоминание раз в неделю, чтобы не шуметь
def ai_watch(w, now, ok, on):
    """Сторож ИИ-части. w — память между кругами (меняется здесь), ok — когда ИИ ответил последний раз, on — есть ли доступ. → текст тревоги или None."""
    if ok and ok > w.get("ответ", 0): w["ответ"] = int(ok)
    w["доступ"] = bool(on); quiet = now - w.get("ответ", 0) > SILENT_H * 3600
    if not quiet:
        if w.pop("молчит", None): w.pop("тревога", None); return "✅ ИИ-часть лаборатории снова отвечает."
        return None
    w["молчит"] = 1
    if now - w.get("тревога", 0) < REMIND_D * 86400: return None
    w["тревога"] = int(now); s = time.strftime("%d.%m.%Y", time.gmtime(w["ответ"] + 3 * 3600)) if w.get("ответ") else "ни разу"
    return (f"🔕 ИИ-часть лаборатории молчит. Последний ответ: {s}. " + ("Доступ есть, но ответов нет." if on else "Доступа к ИИ нет.")
            + " Не работают: разбор пропущенных движений, слепая проверка силами ИИ, совет экспертов. Запись, реестр признаков и игроки без ИИ идут как обычно. Молчание промахом не считается. Напомню через неделю.")

def weekly_lines(reg, hist):
    sc = registry_score(reg); bs = blind_stats(hist)
    top = [r for r in sc if r.get("дней")][:3]
    l1 = "Признаки копятся: " + (f"{len(reg)} в реестре; лучшие — " + "; ".join(f"{r['ключ']} ({r['дней']} дн., {r['срабатываний']} раз, сверх контроля {r['сверх_контроля_%']:+}%, t {r['t']})" for r in top) if top else f"{len(reg)} в реестре, счёта ещё нет")
    l2 = f"Слепой Opus угадал победителя {bs['угадал']} из {bs['групп']} ({bs['доля_%']}%; случайно — 20%), вывод: {bs['вывод']}" if bs["групп"] else "Слепая проверка: ответов ИИ нет"
    if bs["без_ответа"]: l2 += f"; без ответа {bs['без_ответа']} групп — промахами не считаю"
    pl_ = sorted(((v["доля_%"], nm, v) for nm, v in bs["без_ИИ"].items() if v["групп"]), reverse=True)
    if pl_: l2 += "; без ИИ лучше всех «%s»: %d из %d, %s" % (pl_[0][1], pl_[0][2]["угадал"], pl_[0][2]["групп"], pl_[0][2]["вывод"])
    pr = [r["ключ"] for r in sc if r.get("предложить")]
    pl = [r for r in sc if r.get("пустышка")]
    l3 = "Предлагаю добавить эксперту: " + (", ".join(pr) if pr else "пока ничего (нужно ≥ 30 дней, обе половины и порог t)")
    if pl: l3 += "; пустышки (проверка метода): " + ", ".join(f"t {r.get('t', 0)}" + (" — ПРОШЛА, метод сломан!" if r.get("пустышка_прошла") else "") for r in pl)
    return [l1, l2, l3]
