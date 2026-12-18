"""КАРТА-1 №6 (17.12): корейская премия на сам USDT (KRW-USDT Upbit против курса доллара) → BTC и альты.

Почему: премия на USDT — цена, которую корейцы платят за вход в крипту; её рост — деньги заходят (или выходят) раньше,
чем это видно в цене. Отличие от доказанного K-PREM: там премия отдельной монеты, здесь — общий поток денег Кореи.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  Премия часа = закрытие KRW-USDT Upbit / курс USD/KRW − 1 (курс — Yahoo по часам; запасной — дневной ЕЦБ через frankfurter).
  Сигналы: ΔП — изменение премии за 24 ч; zП — премия к своим 30 дням (z). Событие — сигнал за пределами 10% / 90% хвостов
  (пороги — только по поиску). Сторона не задана (рост премии — приток или перегрев?) → знак с поиска: «по сигналу» или «против».
  Вход — открытие следующего часа перпа Gate. Проверки: ΔП → BTC 24 ч и 72 ч; zП → BTC 24 ч и 72 ч; ΔП → корзина 10 альтов
  сверх BTC 24 ч и 72 ч. Не чаще раза в срок. Итог — после 0,12% (BTC) / 0,2% (корзина) и фандинга BTC. 6 проверок.
v2 (17.12, 21:50): первый прогон (U_*) упёрся в часовую историю Gate (~1 год) — на поиске 18–44 случая из 2,5 лет премии.
  v2 (новые id U2_*, +6 проверок): ходы BTC и альтов — часовые свечи Coinbase (USD), фандинг — Gate. Остальное то же.
"""
import time, datetime as dt, collections
import numpy as np
import mapkit as K

PLAN = {"№": [6], "проверок": 6, "что": "v2: премия USDT в Корее: ΔП и zП → BTC 24/72 ч, ΔП → альты сверх BTC 24/72 ч (знак с поиска); цены Coinbase"}
SINCE = int(dt.datetime(2023, 1, 1, tzinfo=dt.timezone.utc).timestamp())
ALTS = ["XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "BCH", "DOT", "SUI", "TRX"]

def upbit_hours(market):
    out = {}; to = None
    for _ in range(400):
        p = {"market": market, "count": 200}
        if to: p["to"] = to
        d = K.get("https://api.upbit.com/v1/candles/minutes/60", p)
        if not d: break
        for x in d:
            t = int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())
            out[t] = float(x["trade_price"])
        tmin = min(int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp()) for x in d)
        if tmin < SINCE or len(d) < 200: break
        to = dt.datetime.utcfromtimestamp(tmin).strftime("%Y-%m-%dT%H:%M:%SZ"); time.sleep(0.12)
    return out

def fx():
    """USD/KRW: {час: курс}, источник."""
    out = {}
    for rng, itv in (("730d", "1h"), ("5y", "1d")):
        d = K.get("https://query1.finance.yahoo.com/v8/finance/chart/KRW=X", {"interval": itv, "range": rng})
        try:
            r = d["chart"]["result"][0]; ts = r["timestamp"]; cl = r["indicators"]["quote"][0]["close"]
            for t, c in zip(ts, cl):
                if c and c > 500: out.setdefault(int(t) // 3600 * 3600 if itv == "1h" else int(t) // 86400 * 86400, float(c))
        except Exception:
            pass
    if out: return out, "Yahoo KRW=X"
    a = time.strftime("%Y-%m-%d", time.gmtime(SINCE))
    d = K.get(f"https://api.frankfurter.app/{a}..", {"from": "USD", "to": "KRW"})
    for k, v in ((d or {}).get("rates") or {}).items():
        out[int(dt.datetime.fromisoformat(k).replace(tzinfo=dt.timezone.utc).timestamp())] = float(v["KRW"])
    return out, "ЕЦБ (frankfurter), дневной"

def main(out):
    t0 = time.time(); now = int(time.time()) // 3600 * 3600
    up = upbit_hours("KRW-USDT"); F, src = fx()
    K.log("Upbit KRW-USDT часов:", len(up), "курс:", src, len(F))
    if len(up) < 2000 or len(F) < 200:
        K.save(out, "m_usdt", PLAN, [], {"ошибка": "нет данных", "upbit": len(up), "курс": len(F), "источник": src}); return
    fts = sorted(F); import bisect
    def rate(t):
        i = bisect.bisect_right(fts, t) - 1
        return F[fts[i]] if i >= 0 and t - fts[i] < 5 * 86400 else None
    H = sorted(t for t in up if rate(t))
    P = np.array([up[t] / rate(t) - 1 for t in H]); idx = {t: i for i, t in enumerate(H)}
    K.log("часов премии:", len(H), "медиана %:", round(100 * float(np.median(P)), 3), "с", time.strftime("%d.%m.%Y", time.gmtime(H[0])))
    d24 = np.full(len(P), np.nan); z30 = np.full(len(P), np.nan)
    for i, t in enumerate(H):
        j = idx.get(t - 86400)
        if j is not None: d24[i] = P[i] - P[j]
        if i >= 720:
            w = P[i - 720:i]; s = w.std()
            if s > 0: z30[i] = (P[i] - w.mean()) / s
    cut = H[0] + K.CUT * (H[-1] - H[0])
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        P_ = dict(zip(["BTC"] + ALTS, ex.map(lambda a: K.cb_candles(f"{a}-USD", 3600, H[0], now + 4 * 86400), ["BTC"] + ALTS)))
    btc = P_["BTC"]; AH = {a: P_[a] for a in ALTS}
    K.log("Coinbase 1 ч:", {a: len(v) for a, v in P_.items()})
    FB = K.funding("BTC_USDT", H[0], now + 4 * 86400)
    def events(sig, hours, target):
        se = sig[[i for i, t in enumerate(H) if t < cut]]; se = se[np.isfinite(se)]
        lo, hi = np.percentile(se, 10), np.percentile(se, 90)
        R = {1: [], -1: []}; last = -10 ** 12
        for i, t in enumerate(H):
            v = sig[i]
            if not np.isfinite(v) or (lo < v < hi) or t - last < hours * 3600: continue
            e = t + 3600; x = e + hours * 3600
            if e not in btc or x not in btc: continue
            last = t; dirn = 1 if v >= hi else -1
            rb = btc[x][0] / btc[e][0] - 1
            if target == "btc":
                fu = K.fund_sum(FB, e, x)
                for s in (1, -1):
                    sd = s * dirn; R[s].append((e, sd * rb, sd * rb - 0.0012 - sd * fu))
            else:
                ra = [AH[a][x][0] / AH[a][e][0] - 1 for a in ALTS if e in AH[a] and x in AH[a]]
                if len(ra) < 5: continue
                m = float(np.mean(ra))
                for s in (1, -1):
                    sd = s * dirn; R[s].append((e, sd * (m - rb), sd * m - 0.002))
        return R
    tests = []
    for tid, sig, hrs, tgt, name in (("U2_d24_BTC24", d24, 24, "btc", "Δ премии USDT за 24 ч → BTC 24 ч"),
                                     ("U2_d24_BTC72", d24, 72, "btc", "Δ премии USDT за 24 ч → BTC 72 ч"),
                                     ("U2_z30_BTC24", z30, 24, "btc", "Премия USDT к 30 дням (z) → BTC 24 ч"),
                                     ("U2_z30_BTC72", z30, 72, "btc", "Премия USDT к 30 дням (z) → BTC 72 ч"),
                                     ("U2_d24_ALT24", d24, 24, "alt", "Δ премии USDT → альты сверх BTC 24 ч"),
                                     ("U2_d24_ALT72", d24, 72, "alt", "Δ премии USDT → альты сверх BTC 72 ч")):
        R = events(sig, hrs, tgt)
        t_ = K.two_sided(tid, 6, name, R, cut)
        t_["сторона"] = t_["сторона"].replace("лонг", "по сигналу").replace("шорт", "против сигнала")
        tests.append(t_)
    K.save(out, "m_usdt", PLAN, tests, {"часов": len(H), "курс": src, "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
                                         "премия_сейчас_%": round(100 * float(P[-1]), 3), "секунд": round(time.time() - t0)})

if __name__ == "__main__":
    main("out/m_usdt")
