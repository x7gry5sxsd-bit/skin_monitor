"""КАРТА-1 (17.12): общие помощники для ночной проверки карты поиска (18 направлений, задания job_m_*.py).

Единый протокол (записан до данных):
  * Время делится 70/30 по календарю задания. Поиск — первые 70%. Закрытые 30% задание считает, но в итог они попадают
    ТОЛЬКО у проверок, прошедших поиск (это делает сводка job_m_sum.py); у остальных закрытая часть выбрасывается.
  * Порог t — Бонферрони на ВСЕ проверки журнала вместе с этой ночью: число проверок каждого задания объявлено в его
    PLAN до загрузки данных, сводка складывает их с журналом (dir/registry.json → «проверок_всего»).
  * Поиск проходит: n ≥ MIN_N, мера > 0 в нашу сторону, t ≥ порога, итог после издержек > 0, обе половины поиска > 0.
    Закрытые: мера > 0, t ≥ 2, итог > 0 → ✅. «Кандидат» — на поиске t ≥ 2 и итог > 0, но ниже порога: копить вперёд.
  * Где сторона не задана механизмом (двусторонняя проверка), знак берётся с поиска и записывается.
Результат задания: research/out/<имя>/result.json → {"job", "plan", "tests": [...], "данные", "журнал"}.
"""
import json, math, os, time, collections
import numpy as np
import requests

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (skin_monitor research)"
GATE = "https://api.gateio.ws/api/v4"
LOG = []
CUT = 0.7

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s[:400]); print(s, flush=True)

def get(url, params=None, tries=5, timeout=30, js=True, method="GET", body=None, headers=None):
    for i in range(tries):
        try:
            if method == "POST":
                r = S.post(url, json=body, timeout=timeout, headers=headers)
            else:
                r = S.get(url, params=params, timeout=timeout, headers=headers)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 * (i + 1)); continue
            if r.status_code != 200:
                return None if js else r
            return r.json() if js else r
        except Exception:
            time.sleep(2 * (i + 1))
    return None

# ───────── Gate: перпы ─────────
def contracts():
    d = get(f"{GATE}/futures/usdt/contracts") or []
    return [x for x in d if isinstance(x, dict) and x.get("name", "").endswith("_USDT")]

def fut_candles(c, interval, t0, t1, step=None):
    """→ {t: (o, h, l, c, quote_volume)}; Gate отдаёт ≤ 2000 точек за запрос."""
    step = step or {"1h": 3600, "4h": 14400, "1d": 86400, "5m": 300}[interval]
    out = {}; a = int(t0)
    while a < t1:
        b = min(int(t1), a + 1900 * step)
        for x in get(f"{GATE}/futures/usdt/candlesticks", {"contract": c, "interval": interval, "from": a, "to": b}) or []:
            if isinstance(x, dict) and float(x.get("c") or 0) > 0:
                out[int(x["t"])] = (float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0))
        a = b + step; time.sleep(0.05)
    return out

def spot_candles(pair, interval, t0, t1):
    step = {"1h": 3600, "4h": 14400, "1d": 86400, "5m": 300}[interval]
    out = {}; a = int(t0)
    while a < t1:
        b = min(int(t1), a + 900 * step)
        for x in get(f"{GATE}/spot/candlesticks", {"currency_pair": pair, "interval": interval, "from": a, "to": b}) or []:
            if isinstance(x, list) and len(x) >= 6 and float(x[2]) > 0:
                out[int(x[0])] = (float(x[5]), float(x[3]), float(x[4]), float(x[2]), float(x[1]))
        a = b + step; time.sleep(0.05)
    return out

def funding(c, t0, t1):
    """→ отсортированный [(t, ставка)] — ставка, начисленная в момент t (лонг платит при > 0)."""
    out = {}; a = int(t0)
    while a < t1:
        b = min(int(t1), a + 60 * 86400)
        for x in get(f"{GATE}/futures/usdt/funding_rate", {"contract": c, "limit": 1000, "from": a, "to": b}) or []:
            if isinstance(x, dict): out[int(x["t"])] = float(x["r"])
        a = b; time.sleep(0.05)
    return sorted(out.items())

def fund_sum(F, a, b):
    """Сумма ставок фандинга, начисленных в (a, b]."""
    if not F: return 0.0
    ts = [x[0] for x in F]
    import bisect
    i = bisect.bisect_right(ts, a); j = bisect.bisect_right(ts, b)
    return float(sum(x[1] for x in F[i:j]))

# ───────── (v2, 17.12) длинная история вне Gate: часовые свечи Gate хранятся ~1 год, 5-мин — ~35 дн ─────────
CB = "https://api.exchange.coinbase.com/products"

def cb_candles(prod, gran, t0, t1):
    """Coinbase: → {t: (o, h, l, c)}; по 300 свечей за запрос."""
    import datetime as _dt
    out = {}; a = int(t0); span = 300 * gran
    while a < t1:
        b = min(int(t1), a + span)
        d = get(f"{CB}/{prod}/candles", {"granularity": gran,
                                         "start": _dt.datetime.fromtimestamp(a, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                         "end": _dt.datetime.fromtimestamp(b, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        for x in d or []:
            if isinstance(x, list) and len(x) >= 5 and float(x[4]) > 0:
                out[int(x[0])] = (float(x[3]), float(x[2]), float(x[1]), float(x[4]))
        a = b; time.sleep(0.3)
    return out

def okx_candles(inst, bar, t0, t1):
    """OKX history-candles (назад по 100): → {t: (o, h, l, c)}."""
    out = {}; after = int(t1) * 1000
    while True:
        d = get("https://www.okx.com/api/v5/market/history-candles", {"instId": inst, "bar": bar, "after": after, "limit": 100})
        rows = (d or {}).get("data") or []
        if not rows: break
        for x in rows:
            t = int(x[0]) // 1000
            if t >= t0: out[t] = (float(x[1]), float(x[2]), float(x[3]), float(x[4]))
        mn = min(int(x[0]) for x in rows)
        if mn // 1000 <= t0 or mn >= after: break
        after = mn; time.sleep(0.11)
    return out

# ───────── статистика ─────────
def tclust(xs, ts, period=86400):
    """t среднего с кластерами по периоду (сделки одного дня/недели зависимы)."""
    n = len(xs)
    if n < 5: return 0.0
    m = float(np.mean(xs)); g = collections.defaultdict(float)
    for x, t in zip(xs, ts): g[int(t // period)] += x - m
    se = math.sqrt(sum(v * v for v in g.values())) / n
    return round(m / se, 2) if se > 0 else 0.0

def t_nw(x, lag=None):
    """t среднего ряда с поправкой Ньюи–Уэста (перекрывающиеся окна)."""
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    if n < 10: return 0.0
    lag = lag if lag is not None else int(4 * (n / 100) ** (2 / 9))
    e = x - x.mean(); v = float(e @ e) / n
    for k in range(1, lag + 1):
        v += 2 * (1 - k / (lag + 1)) * float(e[k:] @ e[:-k]) / n
    return round(float(x.mean() / math.sqrt(max(v, 1e-30) / n)), 2)

def summ(rows, period=86400):
    """rows = [(t, мера, итог)] → сводка. Мера — то, что проверяется (сверх рынка/BTC или чистый ход портфеля)."""
    if not rows: return None
    rows = sorted(rows); ts = [r[0] for r in rows]; ex = [r[1] for r in rows]; tr = [r[2] for r in rows]; h = len(rows) // 2
    return {"n": len(rows), "мера_%": round(100 * float(np.mean(ex)), 3), "t": tclust(ex, ts, period),
            "итог_%": round(100 * float(np.mean(tr)), 3), "в_плюсе_%": round(100 * float(np.mean([x > 0 for x in tr]))),
            "половины_%": [round(100 * float(np.mean(ex[:h])), 3) if h else None, round(100 * float(np.mean(ex[h:])), 3)],
            "с": time.strftime("%d.%m.%Y", time.gmtime(ts[0])), "по": time.strftime("%d.%m.%Y", time.gmtime(ts[-1]))}

def split(rows, cut):
    return [r for r in rows if r[0] < cut], [r for r in rows if r[0] >= cut]

def test(tid, num, name, rows, cut, period=86400, side="задана", note=None, extra=None, two_sided=False):
    """Одна проверка. two_sided: знак выбирается на поиске (мера и итог переворачиваются для обратной стороны —
    итог тогда пересчитывается вызывающим через side_rows)."""
    se, cl = split(rows, cut)
    s = summ(se, period); c = summ(cl, period)
    d = {"id": tid, "№": num, "название": name, "сторона": side, "поиск": s, "закрытые": c, "заметка": note}
    if extra: d.update(extra)
    return d

def two_sided(tid, num, name, rows_by_side, cut, period=86400, note=None, extra=None):
    """rows_by_side = {+1: rows_long, -1: rows_short}; выбирается сторона с большей мерой на поиске."""
    best = None
    for sd, rows in rows_by_side.items():
        se, _ = split(rows, cut); s = summ(se, period)
        m = s["мера_%"] if s else -1e9
        if best is None or m > best[0]: best = (m, sd)
    sd = best[1]
    return test(tid, num, name, rows_by_side[sd], cut, period, side=f"{'лонг' if sd > 0 else 'шорт'} (знак выбран на поиске)",
                note=note, extra=extra)

N_JOURNAL = 1019            # (19.12) проверок в журнале: 989 + 10 ТОЛПА-2 (job_crowd2) + 3 стопа B-AIR (job_airsl) + 17 ШИРОКО-1 (job_wide1)

def thr_default():
    from statistics import NormalDist
    return round(NormalDist().inv_cdf(1 - 0.025 / N_JOURNAL), 2)

def passes(s, thr):
    return bool(s and s.get("n", 0) >= 20 and (s.get("мера_%") or 0) > 0 and (s.get("t") or 0) >= thr and (s.get("итог_%") or 0) > 0
                and all((x or 0) > 0 for x in (s.get("половины_%") or [0])))

def seal(tests, thr):
    """(аудит 19.12, «да» владельца) Закрытая часть видна только у проверок, прошедших поиск по порогу; остальное запечатано,
    чтобы никто (и я) не подглядывал в закрытые 30% у непрошедших."""
    for t in tests:
        if isinstance(t, dict) and t.get("закрытые") and not passes(t.get("поиск"), thr):
            t["закрытые"] = {"запечатано": f"поиск не прошёл порог t {thr} — закрытая часть не показывается"}
    return tests

def save(out, job, plan, tests, data=None):
    os.makedirs(out, exist_ok=True)
    seal(tests, plan.get("порог_t") or thr_default())
    assert len(tests) <= plan["проверок"], f"{job}: проверок больше, чем объявлено в плане"
    res = {"job": job, "t": int(time.time()), "plan": plan, "tests": tests, "данные": data or {}, "журнал": LOG[-400:]}
    json.dump(res, open(os.path.join(out, "result.json"), "w"), ensure_ascii=False, indent=1, default=float)
    log("сохранено", job, len(tests), "проверок")
