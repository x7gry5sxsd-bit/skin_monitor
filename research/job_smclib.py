"""SMC-LIB (19.12.2026): библиотека исторических случаев для «математика» в совете экспертов эксперта v2.

Не проверка гипотезы (в счёт журнала не идёт): та же разметка, что в SMC-1 (job_smc.py), на тех же монетах и периодах; для каждого
сетапа S1 (все снятия + слом, по одной сделке на монету одновременно) записываются признаки, известные В МОМЕНТ входа, и исход по
тем же правилам ведения (половина на цели 1, остаток — цель 2 или безубыток, издержки 0,2% + фандинг).
Эксперт v2 ищет по ним ~60 самых похожих случаев на текущую точку и берёт оттуда честную базовую вероятность и средний итог.

Признаки: пара, сторона, тренд старшего ТФ (в сторону сделки +1/0/−1), снятие в зоне (0/1), риск R в %, цель 1 и цель 2 в R,
волатильность (ст. откл. доходностей 48 свечей, %), ход за 24 свечи в сторону сделки (%), BTC за 24 ч в сторону сделки (%), час UTC.
Исход: цель 1 раньше стопа, цель 2, стоп, чистый итог в %. (19.12 вечер: + монета — для «памяти случаев».)
Файл: research/out/smclib/lib.json → {"cols": [...], "rows": [[...], ...], "t": ...}.
"""
import json, os, time, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import mapkit as K
import job_smc as M

COLS = ["пара", "сторона", "тренд", "зона", "R%", "ц1R", "ц2R", "вол%", "ход24%", "btc24%", "час", "ц1", "ц2", "стоп", "итог%", "t", "монета"]

def feats(T, cl, j, side, btc, st):
    a = cl[max(0, j - 49):j]
    vol = float(np.std(np.diff(np.log(a)))) * 100 if len(a) > 10 else float("nan")
    m24 = side * (cl[j - 1] / cl[max(0, j - 25)] - 1) * 100 if j >= 2 else 0.0
    t = T[j]; k = np.searchsorted(btc[0], t - 3600, "right") - 1; k0 = np.searchsorted(btc[0], t - 25 * 3600, "right") - 1
    b24 = side * (btc[1][k] / btc[1][k0] - 1) * 100 if (k >= 0 and k0 >= 0 and k > k0) else 0.0
    return vol, m24, b24, time.gmtime(int(t)).tm_hour

def run_coin(c, now, btc):
    out = []
    try:
        F = K.funding(c, now - 366 * 86400, now)
        need = {}
        for pp, (iv, st, civ, cst, days, hold) in M.PAIRS.items():
            for (i_, s_) in ((iv, st), (civ, cst)): need[i_] = (s_, max(days, need.get(i_, (0, 0))[1]))
        cache = {i_: K.fut_candles(c, i_, now - d_ * 86400, now, step=s_) for i_, (s_, d_) in need.items()}
        for pp, (iv, st, civ, cst, days, hold) in M.PAIRS.items():
            t0 = now - days * 86400
            dl = {t: v for t, v in cache[iv].items() if t >= t0}; dh = {t: v for t, v in cache[civ].items() if t >= t0 - 60 * cst}
            if len(dl) < 300 or len(dh) < 60: continue
            T, o, h, l, cl = M.arr(dl); TH, oh, hh, lh, ch = M.arr(dh)
            for side in (1, -1):
                if side > 0: O, H, L, C, OH, HH, LH, CH = o, h, l, cl, oh, hh, lh, ch
                else: O, H, L, C, OH, HH, LH, CH = -o, -l, -h, -cl, -oh, -lh, -hh, -ch
                ctx = M.htf_context(TH, OH, HH, LH, CH, cst)
                busy = -1
                for s in M.setups(T, O, H, L, C, st, ctx, hold):
                    if s["j"] <= busy: continue
                    r, tx, a1, a2, stp = M.simulate(s, T, O, H, L, C, hold)
                    net = r - M.COST - side * K.fund_sum(F, s["t"], tx)
                    busy = s["j"] + int((tx - s["t"]) / st)
                    E, R = abs(s["e"]), s["R"]
                    vol, m24, b24, hr = feats(T, cl, s["j"], side, btc, st)
                    out.append([pp, side, int(s["trend"]), int(bool(s["zone"])), round(100 * R / E, 3), round((s["t1"] - s["e"]) / R, 2),
                                round((s["t2"] - s["e"]) / R, 2), round(vol, 3), round(m24, 2), round(b24, 2), hr, int(a1), int(a2), int(stp),
                                round(100 * net, 3), int(s["t"]), c[:-5]])
    except Exception as ex:
        K.log("ошибка", c, str(ex)[:120])
    return out

def main(out):
    now = int(time.time()) // 3600 * 3600
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    vol = {x["contract"]: float(x.get("volume_24h_quote") or 0) for x in tk if isinstance(x, dict) and x.get("contract", "").endswith("_USDT")}
    coins = [c for c, v in sorted(vol.items(), key=lambda kv: -kv[1]) if v >= M.MIN_VOL][:M.MAX_COINS]
    b = K.fut_candles("BTC_USDT", "1h", now - 367 * 86400, now, step=3600); bt = sorted(b)
    btc = (np.array(bt, float), np.array([b[t][3] for t in bt], float))
    rows = []; t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda c: run_coin(c, now, btc), coins): rows += r
    os.makedirs(out, exist_ok=True)
    json.dump({"t": now, "монет": len(coins), "cols": COLS, "rows": rows}, open(os.path.join(out, "lib.json"), "w"), ensure_ascii=False)
    K.log(f"библиотека: {len(rows)} случаев, {len(coins)} монет, {time.time() - t0:.0f} с")
