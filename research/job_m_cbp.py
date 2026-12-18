"""КАРТА-1 №5 (17.12): премия Coinbase (американцы платят больше) → BTC, ETH, SOL и альты.

Сверка с ботом: xbase с 29.11 пишет события cb_prem (369 записей = BTC, ETH, SOL на каждое пересечение), прикидка XB1 в журнале:
«plus → лонг 1 ч +0,38% после издержек (n 57, t 3,1), но всего 6 дней и ~50 сравнений». Здесь — та же формула события на
двух годах истории, плюс сверка числа событий за дни работы бота.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  Премия = закрытие BTC-USD Coinbase / (закрытие BTC_USDT Gate × закрытие USDT-USD Coinbase) − 1, 5-минутные свечи.
  Событие — как в xbase: премия ≥ +0,15% («plus», взвод снова после < +0,05%) или ≤ −0,15% («minus», взвод после > −0,05%).
  Вход — открытие следующей 5-мин свечи перпа Gate (BTC, ETH, SOL); выход через 1 ч / 4 ч / 24 ч. plus → лонг, minus → шорт.
  Мера — ход в нашу сторону; итог — после 0,12% на круг и фактического фандинга. t по дням (три монеты одного события зависимы).
  Непрерывный вариант: средняя премия часа, z к прошлым 7 дням; z ≥ 2 → лонг 24 ч, z ≤ −2 → шорт 24 ч, не чаще раза в 24 ч;
  отдельно для BTC и для корзины 10 крупных альтов (сверх BTC). Итого 8 проверок.
v2 (17.12, 21:50): первый прогон (CB_*) упал по данным: 5-мин история Gate — ~35 дн, часовая — ~1 год, на часовых закрытиях премия
  почти не выходит за ±0,15% (6 событий за год, у бота — 123 за 18 дн по стакану раз в 15 с). v2 (новые id CB2_*, +8 проверок):
  «офшорная» цена — BTC-USDT OKX (5 мин, 2 года), ходы BTC/ETH/SOL — 5-мин свечи Coinbase (USD), фандинг — Gate. Остальное то же.
"""
import time, datetime as dt, collections
import numpy as np
import mapkit as K

PLAN = {"№": [5], "проверок": 8, "что": "v2: премия Coinbase к OKX (5 мин, 2 года): события ±0,15% → 1/4/24 ч; z-премии → BTC и альты 24 ч"}
SINCE = int(dt.datetime(2024, 12, 1, tzinfo=dt.timezone.utc).timestamp())
BOT_FROM = int(dt.datetime(2026, 11, 29, tzinfo=dt.timezone.utc).timestamp())
THR, REARM, COST = 0.0015, 0.0005, 0.0012
ALTS = ["XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "BCH", "DOT", "SUI", "TRX"]

def main(out):
    t0 = time.time(); now = int(time.time()) // 3600 * 3600; gran = 300
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(5) as ex:
        fs = {k: ex.submit(K.cb_candles, p, 300, SINCE, now + 86400 + 600) for k, p in
              (("cb", "BTC-USD"), ("ut", "USDT-USD"), ("ETH", "ETH-USD"), ("SOL", "SOL-USD"))}
        fo = ex.submit(K.okx_candles, "BTC-USDT", "5m", SINCE, now)
        R = {k: f.result() for k, f in fs.items()}; okx = fo.result()
    cb, ut = R["cb"], R["ut"]
    K.log("5 мин: Coinbase BTC-USD", len(cb), "USDT-USD", len(ut), "ETH", len(R["ETH"]), "SOL", len(R["SOL"]), "OKX BTC-USDT", len(okx),
          f"{time.time() - t0:.0f} с")
    # G — цены для ходов (5 мин, USD Coinbase); премия — к OKX
    G = {"BTC": cb, "ETH": R["ETH"], "SOL": R["SOL"]}
    FU = {c: K.funding(f"{c}_USDT", SINCE, now + 86400) for c in G}
    ts = sorted(t for t in cb if t in ut and t in okx)
    prem = {t: cb[t][3] / (okx[t][3] * ut[t][3]) - 1 for t in ts}
    K.log("точек премии:", len(prem), "медиана %:", round(100 * float(np.median(list(prem.values()))), 4) if prem else None)
    if len(prem) < 20000:
        K.save(out, "m_cbp", PLAN, [], {"ошибка": "мало данных Coinbase/Gate", "точек": len(prem)}); return
    # ── события как в xbase ──
    armed = {"plus": True, "minus": True}; ev = []
    for t in ts:
        p = prem[t]
        for side, hit, re_ in (("plus", p >= THR, p < REARM), ("minus", p <= -THR, p > -REARM)):
            if hit and armed[side]: armed[side] = False; ev.append((t, side, p))
            elif re_: armed[side] = True
    bot = [e for e in ev if e[0] >= BOT_FROM]
    K.log("событий всего:", len(ev), "за дни бота (с 29.11):", len(bot), "→ записей ×3 монеты:", 3 * len(bot), "(у бота 369)")
    rows = collections.defaultdict(list); xb1 = []
    for t, side, p in ev:
        sd = 1 if side == "plus" else -1; e = t + gran
        for c, g in G.items():
            if e not in g: continue
            p0 = g[e][0]
            for H, hs in ((3600, "1ч"), (14400, "4ч"), (86400, "24ч")):
                x = e + H
                if x not in g: continue
                r = sd * (g[x][0] / p0 - 1); fu = -sd * K.fund_sum(FU[c], e, x)
                rows[(side, hs)].append((e, r, r - COST + fu))
                if t >= BOT_FROM and side == "plus" and hs == "1ч": xb1.append(r - COST + fu)
    allt = ts; cut = allt[0] + K.CUT * (allt[-1] - allt[0])
    tests = []
    for (side, hs) in [("plus", "1ч"), ("plus", "4ч"), ("plus", "24ч"), ("minus", "1ч"), ("minus", "4ч"), ("minus", "24ч")]:
        tests.append(K.test(f"CB2_{side}_{hs}", 5, f"Премия Coinbase {'≥ +0,15% → лонг' if side == 'plus' else '≤ −0,15% → шорт'} {hs}",
                            rows[(side, hs)], cut, side="лонг" if side == "plus" else "шорт"))
    # ── непрерывный вариант по часам ──
    hp = collections.defaultdict(list)
    for t in ts: hp[t // 3600 * 3600].append(prem[t])
    H_ = sorted(hp); hv = np.array([np.mean(hp[h]) for h in H_])
    z = np.full(len(hv), np.nan)
    for i in range(168, len(hv)):
        w = hv[i - 168:i]; sdv = w.std()
        if sdv > 0: z[i] = (hv[i] - w.mean()) / sdv
    bh = K.cb_candles("BTC-USD", 3600, SINCE, now + 86400)
    with ThreadPoolExecutor(5) as ex:
        AH = dict(zip(ALTS, ex.map(lambda a: K.cb_candles(f"{a}-USD", 3600, SINCE, now + 86400), ALTS)))
    K.log("альты Coinbase 1 ч:", {a: len(v) for a, v in AH.items()})
    rz_b, rz_a = [], []; last = -10 ** 12
    for i, h in enumerate(H_):
        if not np.isfinite(z[i]) or abs(z[i]) < 2 or h - last < 86400: continue
        e = h + 3600; x = e + 86400
        if e not in bh or x not in bh: continue
        last = h; sd = 1 if z[i] > 0 else -1
        rb = bh[x][0] / bh[e][0] - 1
        rz_b.append((e, sd * rb, sd * rb - COST - sd * K.fund_sum(FU["BTC"], e, x)))
        ra = [AH[a][x][0] / AH[a][e][0] - 1 for a in ALTS if e in AH[a] and x in AH[a]]
        if len(ra) >= 5:
            m = float(np.mean(ra)); rz_a.append((e, sd * (m - rb), sd * m - 0.002))
    tests.append(K.test("CB2_z_BTC", 5, "z-премии Coinbase ≥2 / ≤−2 → BTC 24 ч", rz_b, cut, side="по знаку премии"))
    tests.append(K.test("CB2_z_ALT", 5, "z-премии Coinbase → корзина альтов 24 ч (сверх BTC)", rz_a, cut, side="по знаку премии"))
    K.save(out, "m_cbp", PLAN, tests, {
        "событий": len(ev), "свечи_с": gran, "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
        "сверка_с_ботом": {"событий_с_29.11": len(bot), "записей_x3": 3 * len(bot), "у_бота_записей": 369,
                           "plus_1ч_после_издержек_%": round(100 * float(np.mean(xb1)), 3) if xb1 else None, "n": len(xb1),
                           "XB1_в_журнале": "+0,38% (n 57, t 3,1)",
                           "оговорка": "бот меряет премию по стакану Gate раз в 15 с, здесь — закрытия 5-мин свечей Coinbase к OKX"},
        "секунд": round(time.time() - t0)})

if __name__ == "__main__":
    main("out/m_cbp")
