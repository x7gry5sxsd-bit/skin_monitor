"""КАРТА-1 №8 (17.12): внимание в соцсетях (Santiment, бесплатно, с задержкой 30 дн) → ход монеты на 3 и 7 дней.

Почему: новые люди приходят волнами — сначала растёт разговор, потом покупки; на пике разговора покупать уже некому.
Отличие от журнала: LP2 — всплески упоминаний в 23 Telegram-каналах по часам → лонг 1–4 ч (❌: упоминания шли вместе с ценой).
Здесь другой источник (вся соцсеть Santiment) и другой масштаб — дни; плюс обратная сторона (пик внимания после роста → шорт).
Честно: идея близкая к LP2, поэтому ожидания низкие; если пройдёт — в жизни нужны свежие данные (платный ключ, ≤ $50).

ПРЕДРЕГИСТРАЦИЯ (до данных):
  social_volume_total по дням; ВН = среднее за 7 дн / среднее за 30 дн до них. Монеты — 80 самых торгуемых перпов Gate,
  у которых есть проект Santiment (по тикеру, крупнейший). С1: ВН ≥ 2 и |ход 7 дн| < 5% → лонг; С2: ВН ≥ 3 и ход 7 дн ≥ +20%
  → шорт. Вход — открытие часа 03:00 UTC следующего дня (данные дня готовы), выход через 3 / 7 дн; монета — не чаще раза в срок.
  Мера — ход в нашу сторону сверх BTC; итог — после 0,4% и фандинга. t по дням. 4 проверки.
"""
import time, datetime as dt, collections
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import mapkit as K

PLAN = {"№": [8], "проверок": 4, "что": "Santiment: рост внимания при плоской цене → лонг 3/7 дн; пик внимания после +20% → шорт 3/7 дн"}
API = "https://api.santiment.net/graphql"
DIAG = {}

def gql(q):
    for i in range(4):
        d = K.get(API, method="POST", body={"query": q}, tries=2)
        if d is None: time.sleep(8 * (i + 1)); continue
        if d.get("errors"):
            DIAG.setdefault("ошибки", []).append(str(d["errors"])[:200])
            if "rate" in str(d["errors"]).lower() or "limit" in str(d["errors"]).lower(): time.sleep(30 * (i + 1)); continue
        return d.get("data")
    return None

def main(out):
    t0 = time.time(); today = int(time.time()) // 86400 * 86400
    pr = gql("{allProjects{slug ticker marketcapUsd}}") or {}
    best = {}
    for p in pr.get("allProjects") or []:
        tk = (p.get("ticker") or "").upper(); mc = p.get("marketcapUsd") or 0
        if tk and (tk not in best or mc > best[tk][1]): best[tk] = (p["slug"], mc)
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    top = [x["contract"][:-5] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0)) if x["contract"].endswith("_USDT")]
    coins = [c for c in top if c in best and c != "BTC"][:80]
    K.log("проектов Santiment:", len(best), "монет с проектом:", len(coins))
    SV = {}
    for i in range(0, len(coins), 10):
        ch = coins[i:i + 10]; slugs = ", ".join(f'"{best[c][0]}"' for c in ch)
        q = ('{getMetric(metric:"social_volume_total"){timeseriesDataPerSlug(selector:{slugs:[%s]} from:"2019-01-01T00:00:00Z" '
             'to:"utc_now-30d" interval:"1d"){datetime data{slug value}}}}' % slugs)
        d = gql(q)
        rows = (((d or {}).get("getMetric") or {}).get("timeseriesDataPerSlug")) or []
        if not rows:                                           # запасной путь — по одной монете
            for c in ch:
                q1 = ('{getMetric(metric:"social_volume_total"){timeseriesData(slug:"%s" from:"2019-01-01T00:00:00Z" to:"utc_now-30d" '
                      'interval:"1d"){datetime value}}}' % best[c][0])
                d1 = gql(q1); time.sleep(7)
                for x in (((d1 or {}).get("getMetric") or {}).get("timeseriesData")) or []:
                    SV.setdefault(c, {})[int(dt.datetime.fromisoformat(x["datetime"].replace("Z", "+00:00")).timestamp())] = float(x["value"] or 0)
            continue
        sl2c = {best[c][0]: c for c in ch}
        for r in rows:
            t = int(dt.datetime.fromisoformat(r["datetime"].replace("Z", "+00:00")).timestamp())
            for x in r.get("data") or []:
                c = sl2c.get(x.get("slug"))
                if c: SV.setdefault(c, {})[t] = float(x.get("value") or 0)
        time.sleep(7)
    ok = {c: s for c, s in SV.items() if len(s) >= 120}
    span = [min(min(s) for s in ok.values()), max(max(s) for s in ok.values())] if ok else None
    K.log("монет с историей:", len(ok), "даты:", [time.strftime("%d.%m.%Y", time.gmtime(x)) for x in span] if span else None, DIAG)
    if len(ok) < 15:
        K.save(out, "m_soc", PLAN, [], {"ошибка": "Santiment без ключа не отдал историю", "диагностика": DIAG, "монет": len(ok)}); return
    a, b = span[0], span[1] + 9 * 86400
    with ThreadPoolExecutor(4) as ex:
        H = dict(zip(list(ok), ex.map(lambda c: K.fut_candles(f"{c}_USDT", "1h", a, b), list(ok))))
        FU = dict(zip(list(ok), ex.map(lambda c: K.funding(f"{c}_USDT", a, b), list(ok))))
    btc = K.fut_candles("BTC_USDT", "1h", a, b)
    cut = a + K.CUT * (span[1] - a)
    R = collections.defaultdict(list)
    for c, s in ok.items():
        ds = sorted(s); h = H[c]; last = {}
        for d in ds:
            w7 = [s.get(d - k * 86400) for k in range(7)]; w30 = [s.get(d - k * 86400) for k in range(7, 37)]
            if None in w7 or sum(x is not None for x in w30) < 25: continue
            base = np.mean([x for x in w30 if x is not None])
            if base <= 0: continue
            ar = float(np.mean(w7)) / base
            e = d + 86400 + 3 * 3600; e7 = d - 6 * 86400 + 3 * 3600
            if e not in h or e7 not in h: continue
            r7 = h[e][0] / h[e7][0] - 1
            for hid, side, cond in (("S1", 1, ar >= 2 and abs(r7) < 0.05), ("S2", -1, ar >= 3 and r7 >= 0.20)):
                if not cond: continue
                for D in (3, 7):
                    key = f"{hid}_{D}d"
                    if e - last.get(key, -10 ** 12) < D * 86400: continue
                    x = e + D * 86400
                    if x not in h or e not in btc or x not in btc: continue
                    last[key] = e
                    r = h[x][0] / h[e][0] - 1; rb = btc[x][0] / btc[e][0] - 1
                    R[key].append((e, side * (r - rb), side * r - 0.004 - side * K.fund_sum(FU[c], e, x)))
    tests = [K.test("SOC_S1_3d", 8, "Внимание ×2 при плоской цене → лонг 3 дн", R["S1_3d"], cut, side="лонг"),
             K.test("SOC_S1_7d", 8, "Внимание ×2 при плоской цене → лонг 7 дн", R["S1_7d"], cut, side="лонг"),
             K.test("SOC_S2_3d", 8, "Пик внимания ×3 после +20% → шорт 3 дн", R["S2_3d"], cut, side="шорт"),
             K.test("SOC_S2_7d", 8, "Пик внимания ×3 после +20% → шорт 7 дн", R["S2_7d"], cut, side="шорт")]
    K.save(out, "m_soc", PLAN, tests, {"монет": len(ok), "даты": [time.strftime("%d.%m.%Y", time.gmtime(x)) for x in span],
                                        "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)), "диагностика": DIAG,
                                        "оговорка": "Santiment без ключа — с задержкой 30 дн: для жизни нужен свежий источник",
                                        "секунд": round(time.time() - t0)})

if __name__ == "__main__":
    main("out/m_soc")
