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
"""
import time, datetime as dt, collections
import numpy as np
import mapkit as K

PLAN = {"№": [5], "проверок": 8, "что": "премия Coinbase: события ±0,15% (как xbase) → 1/4/24 ч; z-премии → BTC и альты 24 ч"}
SINCE = int(dt.datetime(2024, 12, 1, tzinfo=dt.timezone.utc).timestamp())
BOT_FROM = int(dt.datetime(2026, 11, 29, tzinfo=dt.timezone.utc).timestamp())
THR, REARM, COST = 0.0015, 0.0005, 0.0012
CB = "https://api.exchange.coinbase.com/products"
ALTS = ["XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "BCH", "DOT", "SUI", "TRX"]

def cb_candles(prod, gran, t0, t1):
    out = {}; a = t0; span = 300 * gran
    while a < t1:
        b = min(t1, a + span)
        d = K.get(f"{CB}/{prod}/candles", {"granularity": gran, "start": dt.datetime.utcfromtimestamp(a).isoformat() + "Z",
                                            "end": dt.datetime.utcfromtimestamp(b).isoformat() + "Z"})
        for x in d or []:
            if isinstance(x, list) and len(x) >= 5: out[int(x[0])] = float(x[4])
        a = b; time.sleep(0.12)
    return out

def main(out):
    t0 = time.time(); now = int(time.time()) // 3600 * 3600
    G = {c: K.fut_candles(f"{c}_USDT", "5m", SINCE, now + 86400 + 600) for c in ("BTC", "ETH", "SOL")}
    gran = 300
    if len(G["BTC"]) < 50000:                      # Gate не отдал 5-мин историю → часовые (оговорка в итоге)
        K.log("Gate 5 мин мало:", len(G["BTC"]), "→ перехожу на часовые свечи")
        gran = 3600; G = {c: K.fut_candles(f"{c}_USDT", "1h", SINCE, now + 86400 + 3600) for c in ("BTC", "ETH", "SOL")}
    K.log("Gate:", gran, "с", {c: len(v) for c, v in G.items()}, f"{time.time() - t0:.0f} с")
    cb = cb_candles("BTC-USD", gran, SINCE, now); ut = cb_candles("USDT-USD", gran, SINCE, now)
    K.log("Coinbase: BTC-USD", len(cb), "USDT-USD", len(ut), f"{time.time() - t0:.0f} с")
    FU = {c: K.funding(f"{c}_USDT", SINCE, now + 86400) for c in G}
    ts = sorted(t for t in cb if t in ut and t in G["BTC"])
    prem = {t: cb[t] / (G["BTC"][t][3] * ut[t]) - 1 for t in ts}
    K.log("точек премии:", len(prem), "медиана %:", round(100 * float(np.median(list(prem.values()))), 4) if prem else None)
    if len(prem) < (10000 if gran == 300 else 2000):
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
        tests.append(K.test(f"CB_{side}_{hs}", 5, f"Премия Coinbase {'≥ +0,15% → лонг' if side == 'plus' else '≤ −0,15% → шорт'} {hs}",
                            rows[(side, hs)], cut, side="лонг" if side == "plus" else "шорт"))
    # ── непрерывный вариант по часам ──
    hp = collections.defaultdict(list)
    for t in ts: hp[t // 3600 * 3600].append(prem[t])
    H_ = sorted(hp); hv = np.array([np.mean(hp[h]) for h in H_])
    z = np.full(len(hv), np.nan)
    for i in range(168, len(hv)):
        w = hv[i - 168:i]; sdv = w.std()
        if sdv > 0: z[i] = (hv[i] - w.mean()) / sdv
    bh = K.fut_candles("BTC_USDT", "1h", SINCE, now + 86400)
    AH = {a: K.fut_candles(f"{a}_USDT", "1h", SINCE, now + 86400) for a in ALTS}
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
    tests.append(K.test("CB_z_BTC", 5, "z-премии Coinbase ≥2 / ≤−2 → BTC 24 ч", rz_b, cut, side="по знаку премии"))
    tests.append(K.test("CB_z_ALT", 5, "z-премии Coinbase → корзина альтов 24 ч (сверх BTC)", rz_a, cut, side="по знаку премии"))
    K.save(out, "m_cbp", PLAN, tests, {
        "событий": len(ev), "свечи_с": gran, "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
        "сверка_с_ботом": {"событий_с_29.11": len(bot), "записей_x3": 3 * len(bot), "у_бота_записей": 369,
                           "plus_1ч_после_издержек_%": round(100 * float(np.mean(xb1)), 3) if xb1 else None, "n": len(xb1),
                           "XB1_в_журнале": "+0,38% (n 57, t 3,1)",
                           "оговорка": "бот меряет премию по стакану раз в 15 с, здесь — по закрытиям 5-мин свечей перпа Gate"},
        "секунд": round(time.time() - t0)})

if __name__ == "__main__":
    main("out/m_cbp")
