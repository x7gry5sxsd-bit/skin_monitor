"""СНИМОК ДЛЯ ЭКСПЕРТА (18.12, задача владельца «мозг»): что сейчас происходит на графиках Gate — без Кореи.

Это не проверка гипотезы, а снимок «прямо сейчас» для показа трёх карточек ИИ-эксперта до постройки модуля xbrain.
Шаг 1 — отбор (как будет в xbrain): 150 самых торгуемых перпов USDT Gate; по часам за 7 дн и статистике толпы за 48 ч:
  объём последних 4 ч к обычным 4 ч, сжатие хода (ATR 12 ч к ATR 7 дн), изменение открытого интереса за 4 ч, ликвидации
  за 4 ч к обычным, сдвиг толпы (доля лонгов по счетам) за 12 ч, фандинг. Оценка «что-то происходит» — сумма модулей z.
Шаг 2 — для 8 лучших: свечи 5м (24 ч), 15м (2 дн), 1ч (7 дн), 4ч (30 дн), 1д (120 дн), стакан (20 уровней), толпа по 5 мин
  за 4 ч и по часам за 48 ч, фандинг. Результат — research-results/snap/snap.json.
"""
import json, os, time, math
import numpy as np
import mapkit as K

N_LIQ, N_PICK = 150, 8

def stats(c, interval, limit):
    d = K.get(f"{K.GATE}/futures/usdt/contract_stats", {"contract": c, "interval": interval, "limit": limit}) or []
    return [x for x in d if isinstance(x, dict)]

def candles(c, interval, limit):
    d = K.get(f"{K.GATE}/futures/usdt/candlesticks", {"contract": c, "interval": interval, "limit": limit}) or []
    return [[int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), round(float(x.get("sum") or 0))]
            for x in d if isinstance(x, dict) and float(x.get("c") or 0) > 0]

def z(v, arr):
    a = np.array([x for x in arr if np.isfinite(x)])
    if len(a) < 5 or a.std() == 0 or not np.isfinite(v): return 0.0
    return float((v - a.mean()) / a.std())

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time()
    tk = [x for x in (K.get(f"{K.GATE}/futures/usdt/tickers") or []) if x.get("contract", "").endswith("_USDT")]
    tk = sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))[:N_LIQ]
    rows = []
    for x in tk:
        c = x["contract"]
        try:
            h = candles(c, "1h", 168)
            st = stats(c, "1h", 48)
            if len(h) < 100 or len(st) < 24: continue
            v = np.array([r[5] for r in h], float); cl = np.array([r[4] for r in h]); hi = np.array([r[2] for r in h]); lo = np.array([r[3] for r in h])
            tr = (hi - lo) / cl
            v4 = v[-4:].sum(); base = np.array([v[i:i + 4].sum() for i in range(0, len(v) - 8, 4)])
            vr = v4 / base.mean() if base.mean() > 0 else np.nan
            comp = tr[-12:].mean() / tr.mean() if tr.mean() > 0 else np.nan
            oi = [float(s.get("open_interest_usd") or 0) for s in st]
            oi4 = oi[-1] / oi[-5] - 1 if oi[-5] > 0 else np.nan
            liq = [float(s.get("long_liq_usd") or 0) + float(s.get("short_liq_usd") or 0) for s in st]
            lq4 = sum(liq[-4:]) / (np.mean(liq) * 4) if np.mean(liq) > 0 else np.nan
            lsr = [float(s.get("lsr_account") or 0) for s in st]
            dl = lsr[-1] - lsr[-13] if len(lsr) > 13 else np.nan
            rows.append({"c": c, "vr": vr, "comp": comp, "oi4": oi4, "lq4": lq4, "dlsr": dl, "fund": float(x.get("funding_rate") or 0),
                         "ch24": float(x.get("change_percentage") or 0), "vol24": float(x.get("volume_24h_quote") or 0)})
        except Exception as e:
            K.log("пропуск", c, str(e)[:60])
    K.log("монет с данными:", len(rows), f"{time.time() - t0:.0f} с")
    for r in rows:
        r["оценка"] = round(abs(z(r["vr"], [q["vr"] for q in rows])) + abs(z(r["oi4"], [q["oi4"] for q in rows]))
                            + max(0, z(r["lq4"], [q["lq4"] for q in rows])) + abs(z(r["dlsr"], [q["dlsr"] for q in rows]))
                            + max(0, -z(r["comp"], [q["comp"] for q in rows])) + abs(z(r["fund"], [q["fund"] for q in rows])), 2)
    rows.sort(key=lambda r: -r["оценка"])
    picks = []
    for r in rows[:N_PICK]:
        c = r["c"]
        ob = K.get(f"{K.GATE}/futures/usdt/order_book", {"contract": c, "limit": 20}) or {}
        fu = K.get(f"{K.GATE}/futures/usdt/funding_rate", {"contract": c, "limit": 21}) or []
        ct = K.get(f"{K.GATE}/futures/usdt/contracts/{c}") or {}
        picks.append({"монета": c, "отбор": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()},
                      "свечи_5м": candles(c, "5m", 288), "свечи_15м": candles(c, "15m", 192), "свечи_1ч": candles(c, "1h", 168),
                      "свечи_4ч": candles(c, "4h", 180), "свечи_1д": candles(c, "1d", 120),
                      "толпа_5м": [{k: s.get(k) for k in ("time", "lsr_taker", "lsr_account", "long_liq_usd", "short_liq_usd", "open_interest_usd", "mark_price", "top_lsr_size")}
                                  for s in stats(c, "5m", 48)],
                      "толпа_1ч": [{k: s.get(k) for k in ("time", "lsr_taker", "lsr_account", "long_liq_usd", "short_liq_usd", "open_interest_usd", "mark_price", "top_lsr_size")}
                                  for s in stats(c, "1h", 48)],
                      "стакан": {"bids": [[x.get("p"), x.get("s")] for x in (ob.get("bids") or [])[:20]],
                                 "asks": [[x.get("p"), x.get("s")] for x in (ob.get("asks") or [])[:20]]},
                      "множитель_контракта": ct.get("quanto_multiplier"),
                      "фандинг": [[x.get("t"), x.get("r")] for x in fu if isinstance(x, dict)]})
        time.sleep(0.2)
    json.dump({"t": int(time.time()), "время_мск": time.strftime("%d.%m %H:%M", time.gmtime(time.time() + 3 * 3600)),
               "отобрано_из": len(rows), "топ20": [{k: r[k] for k in ("c", "оценка", "vr", "comp", "oi4", "lq4", "dlsr", "fund", "ch24")} for r in rows[:20]],
               "монеты": picks, "журнал": K.LOG[-50:]}, open(os.path.join(out, "snap.json"), "w"), ensure_ascii=False, default=float)
    K.log("готово", [p["монета"] for p in picks], f"{time.time() - t0:.0f} с")
