"""КАРТА-1 №7 и №15 (17.12): опционы и срочные фьючерсы Deribit → направление BTC и ETH на 7 и 28 дней.

Почему: опционщики платят за защиту или за рост заранее (перекос улыбки), их позиции крупнее и информированнее; срочная
структура (контанго/бэквордация) показывает, сколько платят за плечо вперёд. Работа SMU (2026, Deribit 2021–2025): перекос
риска (risk reversal) и «бабочка» предсказывают доходность BTC, сильнее на 30–180 днях. Отличие от журнала: M9 — расписание
экспираций, xbase — скачки DVOL; перекос улыбки и срочная структура не проверялись.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  Каждый день — сделки опционов Deribit с 06:00 UTC (до 3000 сделок, архив history.deribit.com). Для сделок со сроком 20–45 дн
  дельта по формуле Блэка (IV сделки, цена индекса). RR25 = медиана IV коллов с дельтой 0,18–0,32 − медиана IV путов −0,32…−0,18;
  ATM — медиана IV с |дельта| 0,4–0,6; BF25 = (колл25 + пут25)/2 − ATM. Нужно ≥ 5 сделок в каждой корзине.
  Базис (№15) — квартальный фьючерс со сроком 30–120 дн против перпа Deribit, годовых: (F/перп − 1)·365/срок (дневные закрытия).
  Сигнал — z к прошлым 90 дням. Событие: z ≥ 1 или ≤ −1; сторона не задана → знак с поиска («по сигналу» или «против»).
  Вход — открытие часа 13:00 UTC перпа Gate того же дня, выход через 7 / 28 дн; не чаще раза в срок; BTC и ETH вместе,
  t по неделям. Итог — после 0,12% и фандинга Gate. Проверки: RR, BF, базис × 7 и 28 дн = 6.
v2 (17.12, 21:50): первый прогон (OPT_*) дал 0 сделок — часовая история Gate ~1 год, а граница поиска 11.2024; улыбка нашлась лишь
  в 624 днях из 2542 (сделок с 06:00 мало). v2 (новые id OPT2_*, +6 проверок): вход — открытие дневной свечи Gate следующего дня
  (00:00 UTC), выход через 7/28 дн; сделки опционов — с 00:00 UTC, до 4000 за день; в корзине улыбки ≥ 3 сделки. Пишется покрытие
  по годам и разбор нескольких дней (сколько сделок, с IV, в окне срока, в корзинах).
v3 (18.12, 03:50): архив Deribit отдаёт сделки опционов только с ~11.2024 (до того 0 сделок), а граница 70/30 считалась от 2020 →
  все дни улыбки попали в закрытую часть, на поиске 0. v3 (новые id OPT3_RR_*, OPT3_BF_*, +4 проверки): граница 70/30 — по своему
  ряду улыбки (первый и последний день с улыбкой). Базис (OPT2_BASIS_*) — без изменений.
"""
import math, time, datetime as dt, collections, re
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import mapkit as K

PLAN = {"№": [7, 15], "проверок": 6, "v3": "RR/BF — граница 70/30 по своему ряду (OPT3_*)", "что": "v2: Deribit: перекос улыбки RR25, бабочка BF25, базис квартального фьючерса → BTC/ETH 7 и 28 дн (знак с поиска), дневки Gate"}
SINCE = int(dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc).timestamp())
HOSTS = ["https://history.deribit.com/api/v2/public", "https://www.deribit.com/api/v2/public"]
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
DIAG = {}

def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def expiry(name):
    m = re.match(r"[A-Z]+-(\d{1,2})([A-Z]{3})(\d{2})", name)
    if not m: return None
    return int(dt.datetime(2000 + int(m.group(3)), MON[m.group(2)], int(m.group(1)), 8, tzinfo=dt.timezone.utc).timestamp())

def drb(path, params):
    for h in HOSTS:
        d = K.get(f"{h}/{path}", params, tries=4)
        if d and "result" in d:
            DIAG.setdefault(path, h); return d["result"]
    DIAG.setdefault(path + "_fail", 0); DIAG[path + "_fail"] += 1
    return None

def day_trades(cur, d):
    a = d * 1000; tr = []
    for _ in range(4):
        r = drb("get_last_trades_by_currency_and_time", {"currency": cur, "kind": "option", "start_timestamp": a,
                                                          "end_timestamp": (d + 86400) * 1000, "count": 1000, "sorting": "asc",
                                                          "include_old": "true"})
        x = (r or {}).get("trades") or []
        tr += x
        if len(x) < 1000 or not (r or {}).get("has_more"): break
        a = x[-1]["timestamp"] + 1
    return tr

SAMPLE = {}

def smile(tr, key=None):
    c25, p25, atm = [], [], []
    st = {"сделок": len(tr), "с_IV": 0, "в_окне_срока": 0}
    for x in tr:
        if x.get("iv"): st["с_IV"] += 1
        n = x.get("instrument_name", ""); iv = x.get("iv"); S = x.get("index_price")
        E = expiry(n)
        if not (iv and S and E): continue
        T = (E - x["timestamp"] / 1000) / (365 * 86400)
        if not (20 / 365 <= T <= 45 / 365): continue
        st["в_окне_срока"] += 1
        parts = n.split("-")
        try: Kp = float(parts[2])
        except Exception: continue
        sig = iv / 100.0
        d1 = (math.log(S / Kp) + 0.5 * sig * sig * T) / (sig * math.sqrt(T))
        if parts[3] == "C":
            dl = ncdf(d1)
            if 0.18 <= dl <= 0.32: c25.append(iv)
            if 0.4 <= dl <= 0.6: atm.append(iv)
        else:
            dl = ncdf(d1) - 1
            if -0.32 <= dl <= -0.18: p25.append(iv)
            if -0.6 <= dl <= -0.4: atm.append(iv)
    st.update({"колл25": len(c25), "пут25": len(p25), "ATM": len(atm)})
    if key and (key[1] % (97 * 86400) < 86400): SAMPLE[f"{key[0]} {time.strftime('%d.%m.%Y', time.gmtime(key[1]))}"] = st
    if min(len(c25), len(p25), len(atm)) < 3: return None
    c, p, a = float(np.median(c25)), float(np.median(p25)), float(np.median(atm))
    return c - p, (c + p) / 2 - a

def chart(name, a, b):
    r = drb("get_tradingview_chart_data", {"instrument_name": name, "start_timestamp": a * 1000, "end_timestamp": b * 1000, "resolution": "1D"})
    if not r or r.get("status") == "no_data": return {}
    return {int(t / 1000) // 86400 * 86400: float(c) for t, c in zip(r.get("ticks") or [], r.get("close") or []) if c}

def quarterlies(y0, y1):
    out = []
    for y in range(y0, y1 + 1):
        for m in (3, 6, 9, 12):
            d = dt.date(y, m, 28)
            while True:                                  # последняя пятница месяца
                nd = d + dt.timedelta(days=1)
                if nd.month != m: break
                d = nd
            while d.weekday() != 4: d -= dt.timedelta(days=1)
            out.append(d)
    return out

def main(out):
    t0 = time.time(); today = int(time.time()) // 86400 * 86400
    days = list(range(SINCE, today, 86400))
    SER = {}
    for cur in ("BTC", "ETH"):
        with ThreadPoolExecutor(6) as ex:
            sm = dict(zip(days, ex.map(lambda d: smile(day_trades(cur, d), (cur, d)), days)))
        rr = {d: v[0] for d, v in sm.items() if v}; bf = {d: v[1] for d, v in sm.items() if v}
        K.log(cur, "дней с улыбкой:", len(rr), "из", len(days), f"{time.time() - t0:.0f} с", DIAG)
        byy = {}
        for d_ in rr: y = time.gmtime(d_).tm_year; byy[y] = byy.get(y, 0) + 1
        K.log(cur, "покрытие по годам:", dict(sorted(byy.items())))
        perp = chart(f"{cur}-PERPETUAL", SINCE, today)
        basis = {}; qs = quarterlies(2020, 2027)
        for E in qs:
            Et = int(dt.datetime(E.year, E.month, E.day, 8, tzinfo=dt.timezone.utc).timestamp())
            if Et - 125 * 86400 > today: continue
            name = f"{cur}-{E.day}{list(MON)[E.month - 1]}{E.year % 100:02d}"
            ch = chart(name, max(SINCE, Et - 125 * 86400), min(today, Et))
            for d, f in ch.items():
                T = (Et - d) / 86400
                if 30 <= T <= 120 and d in perp and perp[d] > 0 and (d not in basis or abs(T - 90) < basis[d][1]):
                    basis[d] = ((f / perp[d] - 1) * 365 / T, abs(T - 90))
        basis = {d: v[0] for d, v in basis.items()}
        K.log(cur, "перп дней:", len(perp), "базис дней:", len(basis), f"{time.time() - t0:.0f} с")
        SER[cur] = {"RR": rr, "BF": bf, "BASIS": basis}
    if sum(len(SER[c]["RR"]) for c in SER) < 500:
        K.save(out, "m_opt", PLAN, [], {"ошибка": "архив Deribit не отдал сделки", "диагностика": DIAG}); return
    G = {c: K.fut_candles(f"{c}_USDT", "1d", SINCE, today + 30 * 86400) for c in SER}     # (v2) дневки: часовая история Gate ~1 год
    K.log("дневки Gate:", {c: len(v) for c, v in G.items()}, "разбор дней:", SAMPLE)
    FU = {c: K.funding(f"{c}_USDT", SINCE, today + 30 * 86400) for c in SER}
    cut = SINCE + K.CUT * (today - SINCE)
    def z90(s):
        ks = sorted(s); out_ = {}
        for i, d in enumerate(ks):
            w = [s[k] for k in ks[max(0, i - 120):i] if d - 90 * 86400 <= k < d]
            if len(w) >= 45:
                sd = float(np.std(w))
                if sd > 0: out_[d] = (s[d] - float(np.mean(w))) / sd
        return out_
    tests = []
    for sig, num, nm in (("RR", 7, "Перекос улыбки RR25"), ("BF", 7, "Бабочка BF25"), ("BASIS", 15, "Базис квартального фьючерса")):
        for hd in (7, 28):
            R = {1: [], -1: []}
            for cur in SER:
                z = z90(SER[cur][sig]); last = -10 ** 12; g = G[cur]
                for d in sorted(z):
                    if abs(z[d]) < 1 or d - last < hd * 86400: continue
                    e = d + 86400; x = e + hd * 86400
                    if e not in g or x not in g: continue
                    last = d; dirn = 1 if z[d] > 0 else -1
                    r = g[x][0] / g[e][0] - 1; fu = K.fund_sum(FU[cur], e, x)
                    for s in (1, -1):
                        sd = s * dirn; R[s].append((e, sd * r, sd * r - 0.0012 - sd * fu))
            if sig in ("RR", "BF"):                                   # (v3) граница по своему ряду улыбки
                dd_ = sorted(d for c_ in SER for d in SER[c_][sig])
                cut_s = dd_[0] + K.CUT * (dd_[-1] - dd_[0])
                t_ = K.two_sided(f"OPT3_{sig}_{hd}d", num, f"{nm} → BTC/ETH {hd} дн (граница по ряду)", R, cut_s, period=7 * 86400)
            else:
                t_ = K.two_sided(f"OPT2_{sig}_{hd}d", num, f"{nm} → BTC/ETH {hd} дн", R, cut, period=7 * 86400)
            t_["сторона"] = t_["сторона"].replace("лонг", "по сигналу").replace("шорт", "против сигнала")
            tests.append(t_)
    now_ = {c: {k: (round(v[max(v)], 2) if v else None) for k, v in SER[c].items()} for c in SER}
    K.save(out, "m_opt", PLAN, tests, {"дней": {c: {k: len(v) for k, v in SER[c].items()} for c in SER}, "последние": now_,
                                        "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)), "диагностика": DIAG, "разбор_дней": SAMPLE,
                                        "секунд": round(time.time() - t0)})

if __name__ == "__main__":
    main("out/m_opt")
