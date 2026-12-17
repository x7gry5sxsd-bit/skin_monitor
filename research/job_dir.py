"""НАПРАВЛЕНИЕ (17.12, задача владельца): каждую ночь ищу предсказатели НАПРАВЛЕНИЯ цены. Три части:
  КУДА-1  — среди сильных ходов (≥ 10% за 24 ч) что ДО хода отличало «вверх» от «вниз» (поведение людей: позиции, толпа,
            крупные, тейкеры, ликвидации, фандинг, тени свечей, место в диапазоне, ритм суток).
  ГИПОТЕЗЫ — каталог D01–D30 (ниже), каждую ночь проверяются следующие 10 ещё не проверенных.
  ПЕРЕБОР — без гипотез: пары событий «сначала A (за 24 ч), потом B (сейчас)» из 20 крайних состояний → ход 24 ч.

ПРЕДРЕГИСТРАЦИЯ (до данных; правила гипотез менять нельзя — только добавлять новые с новым id):
  Данные: Gate, 120 самых торгуемых перпов, 180 дн, часовые свечи + статистика контрактов (ОИ, ликвидации, доля счетов в лонге,
  крупные счета, тейкеры), фандинг; время статистики выровнено (align_offset ТОЛПА-1 v2). Вход — открытие следующего часа.
  Мера сделки — ход сверх средней монеты того же часа; итог сделки — после 0,4% и фандинга по ставке входа. Монета — не чаще
  раза в 24 ч на гипотезу. Время делится 70/30; закрытые 30% смотрятся ОДИН раз и только у прошедших поиск.
  Поиск проходит: ≥ 30 сделок, сверх рынка > 0 с t по дням ≥ порога Бонферрони на ВСЕ проверки журнала, включая весь каталог
  и перебор (их число считается заранее), итог сделки > 0, обе половины > 0. Закрытые: сверх рынка > 0, t ≥ 2, итог > 0.
  КУДА-1: эпизод = сутки (сетка 00 UTC, вход с открытия 00 UTC), за которые ход ≥ 10% в одну сторону; признак проходит, если на поиске
  |z| (Манн–Уитни) ≥ порога, а на закрытых та же сторона с z ≥ 2. Оговорка: размер хода тут известен заранее — в жизни его даёт
  модель «где» (касание ±10%: 93% против 20% у случайных монет); направление — из прошедших признаков.
  Отличия от проваленного (ТОЛПА-1, блок G, FD): там — уровни толпы и потока в любой момент; здесь — ПОСЛЕДОВАТЕЛЬНОСТИ и
  СОЧЕТАНИЯ (что было до, во время), изменения вместо уровней, ритмы суток и отбор моментов сильного хода.

Каталог D01–D30 (сторона, срок):
  Эпидемия внимания: D01 вторая волна (оборот ×3, +3% за 24 ч, ОИ растёт 2 ч подряд ПОСЛЕ пика оборота) → лонг 24 ч;
    D02 угасание (после +10% за 72 ч оборот 3 ч подряд < половины пика, цена у максимума) → шорт 24 ч;
    D03 отставший от BTC (BTC +2% за 4 ч, монета < +0,5%) → лонг 4 ч.
  Хищник и жертва: D04 крупные набирают, толпа продаёт, цена плоская → лонг 72 ч; D05 наоборот → шорт 72 ч;
    D06 ОИ +10% за 24 ч при плоской цене → по знаку тейкеров за 24 ч, 72 ч.
  Лавины и ловушки: D07 ловушка быков (новый максимум 7 дн за 3 ч, закрытие ниже, ОИ падает) → шорт 72 ч; D08 зеркально → лонг 72 ч;
    D09 конец лавины ликвидаций лонгов (прошлый час ×5 недели, сейчас < ×1, отскок > 1% от минимума часа) → лонг 24 ч;
    D10 каскад без топлива (−5% за 4 ч, ОИ упал < 2%) → шорт 24 ч.
  Ритмы людей: D11 азиатское утро (00–03 UTC, за США-сессию −3%) → лонг 8 ч; D12 разворот США (13–15 UTC, ход за Азию+Европу > 4%)
    → против хода 8 ч; D13 тонкая суббота (ход > 5% за 24 ч, оборот ниже обычного) → против хода 48 ч;
    D14 пробой диапазона выходных в первые 4 ч понедельника → по пробою 24 ч.
  Накопление: D15 сжатая пружина с покупателями (диапазон 24 ч < 40% среднего, ОИ +5%, тейкеры > 1,1) → лонг 72 ч;
    D16 то же с продавцами (< 0,9) → шорт 72 ч; D17 люди уходят (цена плоская 72 ч, ОИ −10%) → лонг 72 ч.
  Сочетания: D18 рост +5% при отрицательном фандинге → лонг 24 ч; D19 падение −5% при фандинге > 0,03% → шорт 24 ч;
    D20 крупные выходят у максимума 30 дн (крупные ↓, оборот выше нормы) → шорт 72 ч; D21 минимум месяца на малом обороте → лонг 72 ч;
    D22 длинные нижние тени (3 из 4 ч) после падения → лонг 24 ч; D23 верхние тени после роста → шорт 24 ч;
    D24 ОИ растёт, цена падает, ликвидаций нет (новые шорты) → шорт 24 ч; D25 начало шорт-сквиза (ликв. шортов ×3, ОИ ↓, +3% за 4 ч)
    → лонг 24 ч; D26 затишье после бури (ход > 15% за 72 ч, оборот в норме, узкие 24 ч) → по ходу 72 ч;
    D27 повтор пампа (был +20% за сутки в 30 дн, снова +5% за 4 ч с оборотом ×3) → лонг 24 ч; D28 перегрев (фандинг > 0,05%, ОИ на
    максимуме 30 дн) → шорт 72 ч; D29 пробой с ретестом (пробил максимум 7 дн, вернулся к нему ±1% за 6–24 ч, удержал) → лонг 72 ч;
    D30 толпа не верит росту (новый максимум 7 дн, доля толпы в лонге падает) → лонг 72 ч.
"""
import json, math, os, time, collections, warnings
warnings.filterwarnings("ignore")
from statistics import NormalDist
import numpy as np
import requests
import job_crowd as JC

DAYS, WARM, NCOIN = 180, 35, 120
COST, CUT = 0.004, 0.7
PER_NIGHT = 30                          # (17.12) владелец: не ждать — все непроверенные гипотезы каталога за один запуск
BASE_TESTS = 296                        # журнал до 17.12: охота v1+v2, «Базар», скальп
PREV_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/dir/registry.json"
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s[:300]); print(s, flush=True)

def sh(a, k):
    if k == 0: return np.array(a, float)
    b = np.full(len(a), np.nan)
    if k > 0: b[k:] = a[:-k]
    else: b[:k] = a[-k:]
    return b

def rmean(a, w):
    s = np.convolve(np.nan_to_num(a), np.ones(w), "full")[:len(a)]; n = np.convolve(np.isfinite(a).astype(float), np.ones(w), "full")[:len(a)]
    with np.errstate(invalid="ignore", divide="ignore"): return s / n

def zroll(a, w=168):
    """Изменение к своей неделе: (a − среднее прошлых w) / ст. откл. прошлых w."""
    m = sh(rmean(a, w), 1); q = sh(rmean(a * a, w), 1)
    with np.errstate(invalid="ignore"): sd = np.sqrt(np.maximum(q - m * m, 1e-18))
    return (a - m) / sd

def features(A, F):
    c, o, h, l, v = A["c"], A["o"], A["h"], A["l"], A["v"]; N = len(c)
    X = {}
    with np.errstate(invalid="ignore", divide="ignore"):
        X["r1"], X["r4"], X["r24"], X["r72"] = c / sh(c, 1) - 1, c / sh(c, 4) - 1, F["r24"], c / sh(c, 72) - 1
        X["voln"] = F["voln"]; X["oi1"] = A["oi"] / sh(A["oi"], 1) - 1; X["oi24"] = F["oi24"]; X["oi4"] = A["oi"] / sh(A["oi"], 4) - 1
        X["lsr_d24"] = A["lsr"] / sh(A["lsr"], 24) - 1; X["top_d24"] = A["top"] / sh(A["top"], 24) - 1
        X["lsr_z"], X["top_z"] = zroll(X["lsr_d24"]), zroll(X["top_d24"])
        X["tk1"] = np.log(A["tk"]); X["tk24"] = np.log(np.exp(rmean(np.log(A["tk"]), 24)))
        X["liqLn"], X["liqSn"], X["fund"] = F["liqLn"], F["liqSn"], F["fund"]
        rng = h - l; body = np.abs(c - o)
        X["lowsh"] = (np.minimum(o, c) - l) / np.maximum(body, 1e-12 * c); X["upsh"] = (h - np.maximum(o, c)) / np.maximum(body, 1e-12 * c)
        r24 = np.array([np.nanmax(h[max(0, i - 23):i + 1]) - np.nanmin(l[max(0, i - 23):i + 1]) if i >= 23 else np.nan for i in range(N)])
        X["comp"] = r24 / sh(rmean(r24, 168), 1)
        X["pos7"] = (c - F["lo7"]) / (F["hi7"] - F["lo7"]); X["dd30"] = c / F["hi30"] - 1
        X["lo30"] = c / sh(np.array([np.nanmin(l[max(0, i - 719):i + 1]) for i in range(N)]), 1) - 1
        X["oimax30"] = A["oi"] / sh(np.array([np.nanmax(A["oi"][max(0, i - 719):i + 1]) for i in range(N)]), 1)
        X["volpk24"] = v / np.array([np.nanmax(v[max(0, i - 23):i + 1]) for i in range(N)])
        X["hour"] = ((A["t"] // 3600) % 24).astype(float); X["wd"] = ((A["t"] // 86400 + 3) % 7).astype(float)   # 0 — понедельник
    return X

# ───────── каталог: (условие, сторона: число или массив, срок ч) ─────────
def catalog(A, F, X, BTC4):
    c, h, l = A["c"], A["h"], A["l"]; g = X
    flat = lambda k: np.abs(g["r24"]) < k
    up2 = (sh(g["oi1"], 0) > 0) & (sh(g["oi1"], 1) > 0)
    pk = (sh(g["volpk24"], 2) >= 0.999) & (sh(g["voln"], 2) >= 3)
    newhi = (np.maximum.reduce([sh(h, k) for k in range(0, 3)]) > sh(F["hi7"], 3))
    newlo = (np.minimum.reduce([sh(l, k) for k in range(0, 3)]) < sh(F["lo7"], 3))
    us_sess = c / sh(c, 8) - 1          # для D11: к 00–03 UTC — последние ~8 ч (США)
    asia_eu = c / sh(c, 13) - 1         # для D12: к 13–15 UTC — с полуночи
    hr, wd = g["hour"], g["wd"]
    wk_hi = np.array([np.nanmax(h[max(0, i - 48):i - 3]) if i > 52 else np.nan for i in range(len(c))])
    wk_lo = np.array([np.nanmin(l[max(0, i - 48):i - 3]) if i > 52 else np.nan for i in range(len(c))])
    big20 = np.array([np.nanmax(g["r24"][max(0, i - 720):max(1, i - 24)]) if i > 48 else np.nan for i in range(len(c))])
    hi7_prev = sh(F["hi7"], 24)
    retest = (np.array([np.nanmax(c[max(0, i - 24):max(1, i - 6)]) if i > 30 else np.nan for i in range(len(c))]) > hi7_prev) & \
             (np.abs(c / hi7_prev - 1) <= 0.01) & (c >= hi7_prev)
    lowsh3 = sum((sh(g["lowsh"], k) >= 2).astype(int) for k in range(4)) >= 3
    upsh3 = sum((sh(g["upsh"], k) >= 2).astype(int) for k in range(4)) >= 3
    sd = np.sign(g["r24"]); s72 = np.sign(g["r72"]); s4 = np.sign(g["r4"])
    with np.errstate(invalid="ignore"):
        C = {
            "D01": (pk & up2 & (g["r24"] >= 0.03), 1, 24),
            "D02": ((g["r72"] >= 0.10) & (sh(g["volpk24"], 0) < 0.5) & (sh(g["volpk24"], 1) < 0.5) & (sh(g["volpk24"], 2) < 0.5) & (g["pos7"] >= 0.9), -1, 24),
            "D03": ((BTC4 >= 0.02) & (g["r4"] < 0.005), 1, 4),
            "D04": ((g["top_z"] >= 1) & (g["lsr_z"] <= -1) & flat(0.03), 1, 72),
            "D05": ((g["top_z"] <= -1) & (g["lsr_z"] >= 1) & flat(0.03), -1, 72),
            "D06": ((g["oi24"] >= 0.10) & flat(0.02) & np.isfinite(g["tk24"]) & (g["tk24"] != 0), np.sign(g["tk24"]), 72),
            "D07": (newhi & (c < sh(F["hi7"], 3)) & (g["oi4"] < 0), -1, 72),
            "D08": (newlo & (c > sh(F["lo7"], 3)) & (g["oi4"] < 0), 1, 72),
            "D09": ((sh(g["liqLn"], 1) >= 5) & (g["liqLn"] < 1) & (c / l - 1 > 0.01), 1, 24),
            "D10": ((g["r4"] <= -0.05) & (g["oi4"] > -0.02), -1, 24),
            "D11": ((hr >= 0) & (hr <= 3) & (us_sess <= -0.03), 1, 8),
            "D12": ((hr >= 13) & (hr <= 15) & (np.abs(asia_eu) > 0.04), -np.sign(asia_eu), 8),
            "D13": ((wd == 5) & (np.abs(g["r24"]) > 0.05) & (g["voln"] < 1), -sd, 48),
            "D14": ((wd == 0) & (hr <= 3) & ((c > wk_hi) | (c < wk_lo)), np.where(c > wk_hi, 1, -1), 24),
            "D15": ((g["comp"] < 0.4) & (g["oi24"] >= 0.05) & (g["tk24"] > math.log(1.1)), 1, 72),
            "D16": ((g["comp"] < 0.4) & (g["oi24"] >= 0.05) & (g["tk24"] < math.log(0.9)), -1, 72),
            "D17": ((np.abs(g["r72"]) < 0.03) & (A["oi"] / sh(A["oi"], 72) - 1 <= -0.10), 1, 72),
            "D18": ((g["r24"] >= 0.05) & (g["fund"] < 0), 1, 24),
            "D19": ((g["r24"] <= -0.05) & (g["fund"] > 0.0003), -1, 24),
            "D20": ((g["dd30"] >= -0.02) & (g["top_z"] <= -1) & (g["voln"] > 1.5), -1, 72),
            "D21": ((g["lo30"] <= 0.0) & (g["voln"] < 0.7), 1, 72),
            "D22": (lowsh3 & (g["r24"] <= -0.03), 1, 24),
            "D23": (upsh3 & (g["r24"] >= 0.03), -1, 24),
            "D24": ((g["oi24"] >= 0.05) & (g["r24"] <= -0.03) & (g["liqLn"] < 1) & (g["liqSn"] < 1), -1, 24),
            "D25": ((g["liqSn"] >= 3) & (g["oi4"] < 0) & (g["r4"] >= 0.03), 1, 24),
            "D26": ((np.abs(g["r72"]) > 0.15) & (g["voln"] < 1.2) & (g["comp"] < 0.6), s72, 72),
            "D27": ((big20 >= 0.20) & (g["r4"] >= 0.05) & (g["voln"] >= 3), 1, 24),
            "D28": ((g["fund"] > 0.0005) & (g["oimax30"] >= 1.0), -1, 72),
            "D29": (retest, 1, 72),
            "D30": ((c > sh(F["hi7"], 1)) & (g["lsr_d24"] < 0), 1, 72),
        }
    return C

EVENTS = {   # для перебора: 20 крайних состояний (верхние/нижние 10% своей монеты, по поиску)
    "рост_4ч": ("r4", 1), "падение_4ч": ("r4", -1), "оборот_высокий": ("voln", 1), "оборот_низкий": ("voln", -1),
    "ОИ_растёт": ("oi24", 1), "ОИ_падает": ("oi24", -1), "толпа_в_лонг": ("lsr_z", 1), "толпа_в_шорт": ("lsr_z", -1),
    "крупные_в_лонг": ("top_z", 1), "крупные_в_шорт": ("top_z", -1), "тейкеры_покупают": ("tk24", 1), "тейкеры_продают": ("tk24", -1),
    "ликв_лонгов": ("liqLn", 1), "ликв_шортов": ("liqSn", 1), "фандинг_высокий": ("fund", 1), "фандинг_отриц": ("fund", -1),
    "сжатие": ("comp", -1), "у_верха_недели": ("pos7", 1), "у_дна_недели": ("pos7", -1), "тени_снизу": ("lowsh", 1),
}
N_PAIRS = len(EVENTS) * len(EVENTS)
KUDA_F = ["r4", "r24", "r72", "voln", "oi4", "oi24", "lsr_d24", "top_d24", "lsr_z", "top_z", "tk1", "tk24", "liqLn", "liqSn", "fund",
          "lowsh", "upsh", "comp", "pos7", "dd30", "volpk24", "hour"]
N_TESTS = BASE_TESTS + 30 + N_PAIRS + len(KUDA_F)
THR = round(NormalDist().inv_cdf(1 - 0.025 / N_TESTS), 2)

def tday(xs, ts):
    n = len(xs)
    if n < 5: return 0.0
    m = float(np.mean(xs)); g = collections.defaultdict(float)
    for x, t in zip(xs, ts): g[int(t // 86400)] += x - m
    se = math.sqrt(sum(v * v for v in g.values())) / n
    return round(m / se, 2) if se > 0 else 0.0

def summ(rows):
    if not rows: return None
    ts = [r[0] for r in rows]; ex = [r[1] for r in rows]; tr = [r[2] for r in rows]; h = len(rows) // 2
    return {"n": len(rows), "сверх_рынка_%": round(100 * float(np.mean(ex)), 2), "t": tday(ex, ts),
            "сделка_%": round(100 * float(np.mean(tr)), 2), "в_плюсе_%": round(100 * float(np.mean([x > 0 for x in tr]))),
            "половины_%": [round(100 * float(np.mean(ex[:h])), 2) if h else None, round(100 * float(np.mean(ex[h:])), 2)]}

def mw_z(a, b):
    """Манн–Уитни: z > 0 — значения выше в «вверх» (a), чем в «вниз» (b)."""
    a, b = np.asarray(a), np.asarray(b); a = a[np.isfinite(a)]; b = b[np.isfinite(b)]
    n1, n2 = len(a), len(b)
    if n1 < 10 or n2 < 10: return 0.0, None
    allv = np.concatenate([a, b])
    uq, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)        # средние ранги при равенстве
    start = np.cumsum(cnt) - cnt; rk = (start + (cnt + 1) / 2.0)[inv]
    u = rk[:n1].sum() - n1 * (n1 + 1) / 2; mu = n1 * n2 / 2; sd = math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
    return round((u - mu) / sd, 2), round(u / (n1 * n2), 3)

def free_social_probe():
    """(17.12) Бесплатные соцданные: Santiment без ключа (объём упоминаний), Wikimedia — для будущих гипотез «эпидемии внимания»."""
    res = {}
    q = '{getMetric(metric:"social_volume_total"){timeseriesData(slug:"solana" from:"utc_now-60d" to:"utc_now-35d" interval:"1d"){datetime value}}}'
    try:
        r = requests.post("https://api.santiment.net/graphql", json={"query": q}, timeout=30)
        res["santiment_без_ключа"] = f"HTTP {r.status_code}: {r.text[:200]}"
    except Exception as e:
        res["santiment_без_ключа"] = f"ошибка {str(e)[:80]}"
    try:
        r = requests.get("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/Solana_(blockchain_platform)/daily/20260101/20260110",
                         timeout=30, headers={"User-Agent": "skin_monitor research"})
        res["wikimedia"] = f"HTTP {r.status_code}, точек {len((r.json() or {}).get('items') or [])}"
    except Exception as e:
        res["wikimedia"] = f"ошибка {str(e)[:80]}"
    return res

def main(out):
    os.makedirs(out, exist_ok=True); t_start = time.time()
    soc = free_social_probe(); log("бесплатные соцданные:", soc)
    try: prev = requests.get(PREV_URL, timeout=30).json()
    except Exception: prev = {}
    if not isinstance(prev, dict): prev = {}
    P = {h["id"]: h for h in prev.get("гипотезы") or []}
    now = int(time.time()) // 3600 * 3600; t_first = now - DAYS * 86400; t0 = t_first - WARM * 86400
    tk = JC.get("tickers")
    coins = ["BTC_USDT"] + [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
                            if x["contract"].endswith("_USDT") and x["contract"] != "BTC_USDT"][:NCOIN]
    D = {}
    for c in coins:
        if time.time() - t_start > 2.5 * 3600: break
        try:
            cd = JC.fetch_candles(c, t0, now); stt = JC.fetch_stats(c, t0, now); fu = JC.fetch_funding(c, t0, now)
            if len(cd) < 24 * 60 or len(stt) < 24 * 30: continue
            al = JC.align_offset(cd, stt)
            if not al or al[1] > 0.003: continue
            A, F = JC.build(cd, stt, fu, t0, now, al[0])
            D[c] = (A, F, features(A, F))
        except Exception as e:
            log("пропуск", c, str(e)[:80])
    log("монет:", len(D), f"{time.time() - t_start:.0f} с")
    if "BTC_USDT" not in D or len(D) < 30:
        json.dump({"ошибка": "мало данных", "журнал": LOG}, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False); return
    T = D["BTC_USDT"][0]["t"]; BTC4 = D["BTC_USDT"][2]["r4"]
    cut = t_first + int(DAYS * CUT) * 86400
    # рынок: средний ход монет от открытия следующего часа на H
    def fwd(A, H):
        o = A["o"]; return sh(o, -(H + 1)) / sh(o, -1) - 1
    HS = (4, 8, 24, 48, 72)
    MK = {}
    for H in HS:
        M = np.vstack([fwd(A, H) for (A, F, X) in D.values()])
        with np.errstate(invalid="ignore"): MK[H] = np.nanmean(M, axis=0)
    def trades(cond, side, H, c):
        A, F, X = D[c]; r = fwd(A, H); out_ = []; last = -10 ** 9
        sd = side if isinstance(side, np.ndarray) else np.full(len(r), side, float)
        for i in np.flatnonzero(np.nan_to_num(cond).astype(bool)):
            if A["t"][i] < t_first or not np.isfinite(r[i]) or not np.isfinite(sd[i]) or sd[i] == 0 or i - last < 24: continue
            last = i; s = sd[i]; f = F["fund"][i] if np.isfinite(F["fund"][i]) else 0.0
            out_.append((int(A["t"][i]), s * (r[i] - MK[H][i]), s * r[i] - COST - s * f * H / 8))
        return out_
    # ── ГИПОТЕЗЫ: следующие 10 непроверенных ──
    done_ids = {k for k, h in P.items() if h.get("вердикт", "").startswith(("✅", "❌"))}
    order = [f"D{i:02d}" for i in range(1, 31)]
    todo = [k for k in order if k not in done_ids][:PER_NIGHT]
    rows = {k: [] for k in todo}
    for c in D:
        if c == "BTC_USDT": continue
        A, F, X = D[c]; C = catalog(A, F, X, BTC4)
        for k in todo:
            cond, side, H = C[k]; rows[k] += trades(cond, side, H, c)
    hyps = dict(P)
    _A, _F, _X = D[next(c for c in D if c != "BTC_USDT")]
    HMAP = {k: v[2] for k, v in catalog(_A, _F, _X, BTC4).items()}
    for k in todo:
        R = sorted(rows[k]); se = [r for r in R if r[0] < cut]; cl = [r for r in R if r[0] >= cut]
        s = summ(se); H = HMAP[k]
        ok = bool(s and s["n"] >= 30 and s["сверх_рынка_%"] > 0 and s["t"] >= THR and s["сделка_%"] > 0 and all((x or 0) > 0 for x in s["половины_%"]))
        cs = summ(cl) if ok else None
        okc = bool(cs and cs["сверх_рынка_%"] > 0 and cs["t"] >= 2 and cs["сделка_%"] > 0)
        v = ("✅ прошла: закрытые " + f"{cs['сделка_%']:+.2f}% на сделку, сверх рынка {cs['сверх_рынка_%']:+.2f}%, t {cs['t']}" if okc else
             "❌ не подтвердилась на закрытых 30%" if ok else
             (f"❌ мало сделок ({s['n'] if s else 0})" if not s or s["n"] < 30 else
              f"❌ провалена на поиске (сверх рынка {s['сверх_рынка_%']:+.2f}%, t {s['t']}, порог {THR})"))
        st_ = ("кандидат" if (s and s["t"] >= 2 and s["сверх_рынка_%"] > 0 and not okc) else None)
        hyps[k] = {"id": k, "срок_ч": H, "поиск": s, "закрытые": cs, "вердикт": v, "ночь": time.strftime("%d.%m", time.gmtime()),
                   "заметка": "сильнее t 2 на поиске, но ниже порога — кандидат вперёд" if st_ else None}
    log("гипотезы:", {k: hyps[k]["вердикт"][:60] for k in todo})
    # ── ПЕРЕБОР: пары «A за 24 ч → B сейчас» ──
    q = {}
    for ev, (f, sgn) in EVENTS.items():
        vals = np.concatenate([X[f][(A["t"] < cut) & (A["t"] >= t_first)] for c, (A, F, X) in D.items() if c != "BTC_USDT"])
        vals = vals[np.isfinite(vals)]
        q[ev] = float(np.percentile(vals, 90 if sgn > 0 else 10)) if len(vals) else np.nan
    pairs = collections.defaultdict(list)
    for c, (A, F, X) in D.items():
        if c == "BTC_USDT": continue
        E = {}
        for ev, (f, sgn) in EVENTS.items():
            with np.errstate(invalid="ignore"): E[ev] = (X[f] >= q[ev]) if sgn > 0 else (X[f] <= q[ev])
        W = {ev: np.convolve(E[ev].astype(int), np.ones(24, int), "full")[:len(E[ev])] > 0 for ev in E}   # было за 24 ч
        r = fwd(A, 24)
        for a in EVENTS:
            Wa = sh(W[a].astype(float), 1) > 0
            for b in EVENTS:
                idx = np.flatnonzero(Wa & E[b])
                last = -10 ** 9
                for i in idx:
                    if A["t"][i] < t_first or not np.isfinite(r[i]) or i - last < 24: continue
                    last = i; pairs[(a, b)].append((int(A["t"][i]), r[i] - MK[24][i]))
    found = []
    for (a, b), R in pairs.items():
        R.sort(); se = [x for x in R if x[0] < cut]
        if len(se) < 50: continue
        m = float(np.mean([x[1] for x in se])); sd = 1 if m > 0 else -1
        t_ = tday([sd * x[1] for x in se], [x[0] for x in se])
        if t_ < THR: continue
        cl = [x for x in R if x[0] >= cut]
        tc = tday([sd * x[1] for x in cl], [x[0] for x in cl]); mc = float(np.mean([sd * x[1] for x in cl])) if cl else 0
        found.append({"сначала": a, "потом": b, "сторона": "лонг" if sd > 0 else "шорт", "поиск_n": len(se), "поиск_сверх_%": round(100 * sd * m, 2),
                      "поиск_t": t_, "закрытые_n": len(cl), "закрытые_сверх_%": round(100 * mc, 2), "закрытые_t": tc,
                      "вердикт": "✅ прошла" if (mc > COST and tc >= 2) else "❌ не подтвердилась на закрытых 30%"})
    log("перебор: пар", len(pairs), "прошли поиск", len(found))
    # ── КУДА-1: что отличало «вверх» от «вниз» у сильных ходов ──
    up, dn = collections.defaultdict(list), collections.defaultdict(list); upc, dnc = collections.defaultdict(list), collections.defaultdict(list)
    n_ep = 0
    for c, (A, F, X) in D.items():
        if c == "BTC_USDT": continue
        h, l, o = A["h"], A["l"], A["o"]
        for i in range(len(o) - 26):
            # фиксированная сетка — раз в сутки в 00 UTC: «первый час перед ходом» даёт ложную связь с прошлым ходом цены
            if A["t"][i] < t_first or (int(A["t"][i]) + 3600) % 86400 != 0 or not np.isfinite(o[i + 1]) or o[i + 1] <= 0: continue
            hi = np.nanmax(h[i + 1:i + 25]) / o[i + 1] - 1; lo = 1 - np.nanmin(l[i + 1:i + 25]) / o[i + 1]
            if max(hi, lo) < 0.10 or (hi >= 0.10 and lo >= 0.10): continue
            n_ep += 1
            tgt = (up, dn) if A["t"][i] < cut else (upc, dnc)
            for f in KUDA_F: (tgt[0] if hi >= 0.10 else tgt[1])[f].append(X[f][i])
    kuda = []
    for f in KUDA_F:
        z, auc = mw_z(up[f], dn[f]); zc, aucc = mw_z(upc[f], dnc[f])
        ok = abs(z) >= THR and zc * np.sign(z) >= 2
        kuda.append({"признак": f, "поиск_z": z, "поиск_AUC": auc, "закрытые_z": zc, "закрытые_AUC": aucc,
                     "вердикт": "✅ отличает вверх от вниз" if ok else ("кандидат" if abs(z) >= 2.5 and zc * np.sign(z) > 0 else "❌")})
    kuda.sort(key=lambda x: -abs(x["поиск_z"]))
    log("КУДА-1 эпизодов:", n_ep, "лучшие:", [(x["признак"], x["поиск_z"], x["закрытые_z"]) for x in kuda[:5]])
    # ── итог ──
    rep_new = [f"{k}: {hyps[k]['вердикт']}" for k in todo]
    passed = [h for h in hyps.values() if h["вердикт"].startswith("✅")]
    reg = {"t": int(time.time()), "порог_t": THR, "проверок_всего": N_TESTS, "монет": len(D), "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
           "гипотезы": sorted(hyps.values(), key=lambda x: x["id"]), "проверено_этой_ночью": todo,
           "осталось_в_каталоге": len([k for k in order if k not in hyps]),
           "перебор": {"пар": len(pairs), "прошли": found}, "куда": {"эпизодов": n_ep, "признаки": kuda},
           "отчёт": {"новые": rep_new, "прошли": [f"{h['id']}" for h in passed] + [f"{x['сначала']}→{x['потом']}" for x in found if x["вердикт"].startswith("✅")],
                     "кандидаты": [h["id"] for h in hyps.values() if h.get("заметка")] + [x["признак"] for x in kuda if x["вердикт"] == "кандидат"],
                     "куда_прошли": [x["признак"] for x in kuda if x["вердикт"].startswith("✅")]},
           "бесплатные_соцданные": soc, "секунд": round(time.time() - t_start), "журнал": LOG}
    json.dump(reg, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False, indent=1)
    log("готово", reg["отчёт"])
