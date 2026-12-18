"""КАРТА-1 №17 и №18 (17.12): фондовый рынок и доллар → BTC; календарь регулярных покупок.

№17 Почему: с ETF BTC связан с акциями США; если фьючерс Nasdaq двигается первым, BTC догоняет. Доллар (DXY) — ликвидность.
№18 Почему: боты регулярных покупок и зарплатные деньги покупают по расписанию (1-е число месяца, начало недели).
Отличие от журнала: M8/M9/M10 — расписание фандинга, экспирации, гэпы CME; D11–D14 — часы суток и выходные. Опережения
акций и календаря месяца не было.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  NQ: часовые свечи NQ=F (Yahoo, 730 дн). Событие — ход часа в 5% хвостах (пороги по поиску). Вход в BTC — открытие перпа Gate
  в начале следующего часа, выход через 1 / 4 ч. Сторона не задана (кто кого ведёт) → знак с поиска. 2 проверки.
  DXY: дневной ход DX-Y.NYB в 10% хвостах → BTC с 00:00 UTC следующего дня на 24 ч, знак с поиска. 1 проверка.
  Календарь: лонг BTC с 00:00 UTC 1-го числа на 3 дня; то же для корзины 10 альтов; понедельник 00:00 → вторник 00:00
  (знак с поиска). Мера — ход сверх обычного хода такой же длины за прошлые 365 дн (чтобы рост рынка не выдавался за эффект).
  Итог — после 0,12% (0,2% корзина) и фандинга. 3 проверки. Всего 6.
v2 (17.12, 21:50): NQ и DXY в первом прогоне упёрлись в часовую историю Gate (~1 год): NQ — 242 случая вместо ~900, DXY — 0.
  v2 (новые id MAC2_*, +3 проверки): BTC для NQ — часовые свечи Coinbase BTC-USD; для DXY — дневки Gate (вход 00:00 UTC). Календарь
  не менялся (дневки Gate, история полная) — его вердикты те же.
"""
import time, datetime as dt, collections
import numpy as np
import mapkit as K

PLAN = {"№": [17, 18], "проверок": 6, "v2": "NQ и DXY — новые id MAC2_* (+3 в поправку)", "что": "NQ час → BTC 1/4 ч, DXY день → BTC 24 ч, начало месяца → BTC и альты 3 дн, понедельник → BTC"}
ALTS = ["ETH", "XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "BCH", "DOT", "TRX"]
SINCE = int(dt.datetime(2020, 6, 1, tzinfo=dt.timezone.utc).timestamp())

def yahoo(sym, itv, rng):
    d = K.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", {"interval": itv, "range": rng})
    if not d:
        d = K.get(f"https://query2.finance.yahoo.com/v8/finance/chart/{sym}", {"interval": itv, "range": rng})
    try:
        r = d["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        return {int(t): (o, c) for t, o, c in zip(r["timestamp"], q["open"], q["close"]) if o and c}
    except Exception:
        return {}

def main(out):
    t0 = time.time(); now = int(time.time()) // 3600 * 3600
    btc = K.cb_candles("BTC-USD", 3600, now - 740 * 86400, now + 86400)          # (v2) часовая история Gate ~1 год
    bd = K.fut_candles("BTC_USDT", "1d", SINCE, now + 86400)
    FB = K.funding("BTC_USDT", SINCE, now + 86400)
    K.log("BTC Coinbase 1 ч:", len(btc), "Gate 1 д:", len(bd))
    tests = []; info = {}
    # ── NQ → BTC ──
    nq = yahoo("NQ=F", "1h", "730d"); info["NQ_часов"] = len(nq)
    K.log("NQ=F часов:", len(nq), f"{time.time() - t0:.0f} с")
    if len(nq) > 2000:
        ts = sorted(nq); rets = {t: nq[t][1] / nq[t][0] - 1 for t in ts}
        cut = ts[0] + K.CUT * (ts[-1] - ts[0])
        se = np.array([rets[t] for t in ts if t < cut]); lo, hi = np.percentile(se, 5), np.percentile(se, 95)
        for H in (1, 4):
            R = {1: [], -1: []}; last = -10 ** 12
            for t in ts:
                v = rets[t]
                if lo < v < hi: continue
                e = -(-(t + 3600) // 3600) * 3600; x = e + H * 3600        # не раньше закрытия часа NQ
                if e - last < H * 3600 or e not in btc or x not in btc: continue
                last = e; dirn = 1 if v > 0 else -1; r = btc[x][0] / btc[e][0] - 1
                for s in (1, -1):
                    sd = s * dirn; R[s].append((e, sd * r, sd * r - 0.0012 - sd * K.fund_sum(FB, e, x)))
            t_ = K.two_sided(f"MAC2_NQ_{H}h", 17, f"Ход фьючерса Nasdaq за час → BTC {H} ч", R, cut)
            t_["сторона"] = t_["сторона"].replace("лонг", "за Nasdaq").replace("шорт", "против Nasdaq")
            tests.append(t_)
    # ── DXY → BTC ──
    dx = yahoo("DX-Y.NYB", "1d", "5y"); info["DXY_дней"] = len(dx)
    if len(dx) > 300:
        ts = sorted(dx); rr = {ts[i]: dx[ts[i]][1] / dx[ts[i - 1]][1] - 1 for i in range(1, len(ts))}
        k = sorted(rr); cut = k[0] + K.CUT * (k[-1] - k[0])
        se = np.array([rr[t] for t in k if t < cut]); lo, hi = np.percentile(se, 10), np.percentile(se, 90)
        R = {1: [], -1: []}
        for t in k:
            if lo < rr[t] < hi: continue
            e = (t // 86400 + 1) * 86400; x = e + 86400
            if e not in bd or x not in bd: continue
            dirn = 1 if rr[t] > 0 else -1; r = bd[x][0] / bd[e][0] - 1
            for s in (1, -1):
                sd = s * dirn; R[s].append((e, sd * r, sd * r - 0.0012 - sd * K.fund_sum(FB, e, x)))
        t_ = K.two_sided("MAC2_DXY", 17, "Ход доллара (DXY) за день → BTC 24 ч", R, cut)
        t_["сторона"] = t_["сторона"].replace("лонг", "за долларом").replace("шорт", "против доллара")
        tests.append(t_)
    # ── календарь ──
    AH = {a: K.fut_candles(f"{a}_USDT", "1d", SINCE, now + 86400) for a in ALTS}
    days = sorted(bd); cutc = days[0] + K.CUT * (days[-1] - days[0])
    def excess(series, d, D):
        """ход за D дн с d минус средний ход D дн за прошлые 365 дн."""
        if d + D * 86400 not in series: return None
        r = series[d + D * 86400][0] / series[d][0] - 1
        past = [series[x + D * 86400][0] / series[x][0] - 1 for x in range(d - 365 * 86400, d - D * 86400, 86400)
                if x in series and x + D * 86400 in series]
        if len(past) < 200: return None
        return r, r - float(np.mean(past))
    tom_b, tom_a, mon = [], [], {1: [], -1: []}
    for d in days:
        g = time.gmtime(d)
        if g.tm_mday == 1:
            v = excess(bd, d, 3)
            if v: tom_b.append((d, v[1], v[0] - 0.0012 - K.fund_sum(FB, d, d + 3 * 86400)))
            xs = [excess(AH[a], d, 3) for a in ALTS if d in AH[a]]; xs = [x for x in xs if x]
            if len(xs) >= 5: tom_a.append((d, float(np.mean([x[1] for x in xs])), float(np.mean([x[0] for x in xs])) - 0.002))
        if g.tm_wday == 0:
            v = excess(bd, d, 1)
            if v:
                fu = K.fund_sum(FB, d, d + 86400)
                mon[1].append((d, v[1], v[0] - 0.0012 - fu)); mon[-1].append((d, -v[1], -v[0] - 0.0012 + fu))
    tests.append(K.test("CAL_TOM_BTC", 18, "Начало месяца → лонг BTC 3 дн", tom_b, cutc, period=30 * 86400, side="лонг"))
    tests.append(K.test("CAL_TOM_ALT", 18, "Начало месяца → лонг альтов 3 дн", tom_a, cutc, period=30 * 86400, side="лонг"))
    t_ = K.two_sided("CAL_MON", 18, "Понедельник → BTC 24 ч", mon, cutc, period=7 * 86400)
    tests.append(t_)
    K.save(out, "m_mac", PLAN, tests, dict(info, секунд=round(time.time() - t0)))

if __name__ == "__main__":
    main("out/m_mac")
