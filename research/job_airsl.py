"""B-AIR-SL (19.12.2026, одобрено владельцем 18.12 «да, на оба варианта»; поставлено в работу после аудита 19.12):
доказанный B-AIR (шорт токенов из раздач Binance 14 дн, air2_14d: поиск t 5,41, закрытые t 4,45) — со СТОПОМ 20 / 30 / 50%.

ПРЕДРЕГИСТРАЦИЯ (до расчёта; события, вход, срок, издержки, граница поиска/закрытых — ровно как в job_m_air.py v2):
  События — посты Binance о HODLer Airdrops / Launchpool / Megadrop с 01.01.2023, тикер с перпом Gate, монета один раз.
  Вход — открытие первой 4-ч свечи перпа Gate не раньше чем через 1 ч после поста. Срок — 14 дней (открытие 4-ч свечи через 14 дн).
  Стоп: если максимум любой 4-ч свечи до выхода ≥ цена входа × (1 + стоп) — выход по цене стопа + 0,5% проскальзывания
  (у мелких монет стоп исполняется с выносом), в момент закрытия этой свечи. Варианты стопа: 20%, 30%, 50% — 3 проверки.
  Мера — ход в нашу сторону сверх BTC до момента выхода. Итог — шорт после 0,4% издержек и фактического фандинга Gate.
  t по неделям. Граница поиска/закрытых — та же, что у job_m_air v2 (по всем событиям 3/7/14 дн), чтобы закрытые не пересекались.
  Порог — Бонферрони на все проверки журнала: 1002 (989 + 10 ТОЛПА-2 + 3 эти) → t ≥ 4,06. Закрытые видны только у прошедших.
  Размер позиции (не проверка, только справка по поиску): худшая сделка, худшая серия, просадка при доле капитала 2/5/10% на сделку,
  оценка доли по Келли (ср/дисперсия) — чтобы предложить размер, если владелец решит включать вживую.
"""
import re, time, datetime as dt
import numpy as np
import mapkit as K
import job_hunt as JH
import job_m_air as A

SLS = {"airsl_20": 0.20, "airsl_30": 0.30, "airsl_50": 0.50}
SLIP = 0.005
PLAN = {"проверок": 3, "порог_t": K.thr_default(), "что": "B-AIR 14 дн со стопом 20/30/50% (4-ч свечи Gate), сверх BTC, после издержек"}

def main(out):
    t0_ = time.time()
    JH.HIST_FROM = A.SINCE
    posts = JH.upbit_tg("binance_announcements", "binance") or []
    gc = {x["name"][:-5] for x in K.contracts()}
    ev, seen = [], set()
    for t, _, body in sorted(posts):
        k = A.kind(body)
        if not k: continue
        tick = None
        for x in re.findall(r"\(([A-Z0-9]{2,12})\)", body[:600]):
            if x in gc and x not in JH.STOP: tick = x; break
        if not tick or tick in seen: continue
        seen.add(tick); ev.append((t, tick, k))
    now = time.time()
    btc = K.fut_candles("BTC_USDT", "4h", A.SINCE - 86400, now)
    base_t = []                                                    # для границы — как в m_air v2
    rows = {h: [] for h in SLS}; det = []
    for t, tick, k in ev:
        e = -(-(int(t) + 3600) // 14400) * 14400
        c = K.fut_candles(f"{tick}_USDT", "4h", e - 14400, e + 15 * 86400 + 14400)
        first = min((x for x in c if x >= e), default=None)
        if first is None or first - e > 72 * 3600: continue
        p0 = c[first][0]; b0 = (btc.get(first) or (None,))[0]
        for D in (3, 7, 14):
            x = first + D * 86400
            if not (x + 14400 > now or x not in c or not b0 or x not in btc): base_t.append(first)
        x = first + 14 * 86400
        if x + 14400 > now or x not in c or not b0 or x not in btc: continue
        F = K.funding(f"{tick}_USDT", first, first + 15 * 86400)
        path = sorted(k_ for k_ in c if first <= k_ < x)
        d = {"монета": tick, "тип": k, "вход": time.strftime("%d.%m.%Y", time.gmtime(first)),
             "макс_рост_%": round(100 * (max(c[k_][1] for k_ in path) / p0 - 1), 1)}
        for hid, sl in SLS.items():
            hit = next((k_ for k_ in path if c[k_][1] >= p0 * (1 + sl)), None)
            if hit is not None:
                tx = hit + 14400; px = p0 * (1 + sl) * (1 + SLIP)
                bx = btc.get(hit, (None, None, None, None))[3]
            else:
                tx = x; px = c[x][0]; bx = btc[x][0]
            if not bx: continue
            r = px / p0 - 1; rb = bx / b0 - 1
            rows[hid].append((first, -(r - rb), -r - A.COST + K.fund_sum(F, first, tx)))
            d[hid] = "стоп" if hit is not None else round(-100 * r, 1)
        det.append(d)
    allt = sorted(base_t)
    if not allt:
        K.save(out, "airsl", PLAN, [], {"ошибка": "нет событий"}); return
    cut = allt[0] + K.CUT * (allt[-1] - allt[0])
    tests, size = [], {}
    for hid, sl in SLS.items():
        tests.append(K.test(hid, 1, f"B-AIR 14 дн со стопом {int(sl * 100)}%", rows[hid], cut, period=7 * 86400, side="шорт"))
        R = np.array([r[2] for r in sorted(rows[hid]) if r[0] < cut])            # только поиск
        if len(R):
            sz = {"худшая_%": round(100 * R.min(), 1), "стопов": int(sum(1 for q in det if q.get(hid) == "стоп" and
                                                                          time.mktime(time.strptime(q["вход"], "%d.%m.%Y")) < cut)),
                  "келли_доля": round(float(R.mean() / max(1e-9, R.var())), 2)}
            for fr in (0.02, 0.05, 0.10):
                eq = np.cumprod(1 + fr * R); sz[f"просадка_при_{int(fr * 100)}%"] = round(100 * float((eq / np.maximum.accumulate(eq) - 1).min()), 1)
            run = mx = 0
            for v in R:
                run = run + 1 if v < 0 else 0; mx = max(mx, run)
            sz["худшая_серия_минусов"] = mx
            size[hid] = sz
    K.save(out, "airsl", PLAN, tests, {"событий": len(det), "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
                                       "размер_по_поиску": size, "события": det[-200:], "секунд": round(time.time() - t0_)})
