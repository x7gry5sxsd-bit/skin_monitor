"""ЧАСТЬ 13. Универсальная точка входа: какие типы входа дают преимущество на ЛЮБОЙ монете (предрегистрация 12.12 до данных).

Данные: часовые свечи спота Binance (архив data.binance.vision) 2022-01 … 2026-11; монеты — 120 самых ликвидных USDT-пар
сейчас + все монеты из объявлений Binance о делистинге (их история до снятия — против ошибки выжившего). BTC — режим рынка.
Сигнал считается на ЗАКРЫТОЙ свече i, вход — по открытию свечи i+1. Один тип × сторона × монета — без перекрытия сделок.

Типы входа (лонг; шорт — зеркально):
  1 коррекция    SMA20 > SMA50, close > SMA50, минимум свечи коснулся SMA20, закрытие выше SMA20
  2 ретест       пробой максимума 48 ч закрытием; в следующие 12 ч минимум вернулся к уровню (±0,3%), закрытие выше
  3 ложный_пробой максимум выше минимума 48 ч не пробит… (лонг: минимум ниже минимума 48 ч, закрытие выше него)
  4 снятие_ликв  тень ниже минимума 24 ч ≥ 1,5 ATR, закрытие выше минимума 24 ч, оборот ≥ 2 медиан суток
  5 разворот     за 24 ч падение ≥ 3 ATR, закрытие выше максимумов 3 предыдущих свечей
  6 продолжение  закрытие выше максимума 20 ч, SMA50 растёт (за 10 ч)
  7 сжатие       ATR14/ATR100 в нижних 10% своих 30 суток, закрытие выше диапазона 24 ч
  8 истощение    ≥ 6 свечей вниз подряд, ход ≥ 3 ATR, последняя свеча меньше половины средней → лонг (против движения)
  9 расхождение  закрытие на минимуме 48 ч при обороте 12 ч ниже медианы 7 суток → лонг (слабое продолжение)
  10 поглощение  агрессивные продажи ≥ 60% оборота свечи, а свеча закрылась вверх → лонг
Выходы: тейк {1, 2, 3} ATR × стоп {1, 1,5, 2} ATR, горизонт 24 ч и 72 ч, первое касание (в одной свече — стоп), издержки 0,25%
на круг + фандинг 0,01%/8 ч. База: СЛУЧАЙНЫЙ вход той же стороны на тех же монетах в те же месяцы с теми же выходами.
Подбор: 2022–2024, проверка: 2025–2026 (выход выбирается только на подборе). Режим: BTC выше/ниже своей SMA 200 дней.
Ожидание ретеста: вместо входа сразу — лимит на 0,5 ATR лучше цены сигнала, ждём 6 ч: доля исполнения и итог.
Счётчик проверок: 10 типов × 2 стороны × 9 выходов × 2 горизонта = 360 → порог значимости |t| ≥ 3,9 (Бонферрони, 5%).
"""
import io, json, os, random, re, statistics as st, time, zipfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
ARC = "https://data.binance.vision/data/spot"
API = "https://data-api.binance.vision/api/v3"
START, END = (2022, 1), (2026, 11)
COST, FUND_H = 0.0025, 0.0001 / 8
TPS, SLS, HORS = (1.0, 2.0, 3.0), (1.0, 1.5, 2.0), (24, 72)
SPLIT = int(dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)

def months():
    y, m = START
    while (y, m) <= END:
        yield y, m
        m += 1
        if m == 13: y, m = y + 1, 1

def get_month(sym, y, m):
    try:
        r = S.get(f"{ARC}/monthly/klines/{sym}/1h/{sym}-1h-{y}-{m:02d}.zip", timeout=60)
        if r.status_code != 200: return []
        z = zipfile.ZipFile(io.BytesIO(r.content)); out = []
        for line in z.read(z.namelist()[0]).decode().splitlines():
            p = line.split(",")
            if not p[0].strip().isdigit(): continue
            t = int(p[0]); t = t // 1000 if t > 10 ** 14 else t
            out.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7]), float(p[10])))   # оборот в USDT, покупки тейкеров в USDT
        return out
    except Exception:
        return []

def load(sym):
    with ThreadPoolExecutor(6) as ex:
        parts = list(ex.map(lambda ym: get_month(sym, *ym), months()))
    rows = sorted({r[0]: r for p in parts for r in p}.values())
    if len(rows) < 24 * 120: return None
    x = np.array(rows)
    return {"t": x[:, 0].astype(np.int64), "o": x[:, 1], "h": x[:, 2], "l": x[:, 3], "c": x[:, 4], "q": x[:, 5], "tb": x[:, 6]}

def universe():
    d = S.get(f"{API}/ticker/24hr", timeout=30).json()
    liq = [x["symbol"] for x in sorted(d, key=lambda x: -float(x.get("quoteVolume") or 0))
           if x["symbol"].endswith("USDT") and not re.search(r"(UP|DOWN|BULL|BEAR)USDT$|^(USDC|FDUSD|TUSD|BUSD|DAI|EUR|USDP|AEUR)USDT$", x["symbol"])][:120]
    dl = set()
    try:
        import job_delist as J
        _, ev = J.announcements()
        dl = {f"{c}USDT" for e in ev for c in e["coins"]}
    except Exception:
        pass
    return liq, sorted(dl - set(liq))

# ───────────── индикаторы ─────────────
def sma(x, n):
    """Скользящее среднее; окно с пропуском (NaN) → NaN, остальные считаются (раньше NaN в начале портил весь ряд)."""
    bad = np.isnan(x); v = np.where(bad, 0.0, x)
    c = np.cumsum(np.insert(v, 0, 0.0)); k = np.cumsum(np.insert(bad.astype(int), 0, 0))
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = np.where(k[n:] - k[:-n] > 0, np.nan, (c[n:] - c[:-n]) / n)
    return out

def rmax(x, n):                                  # максимум предыдущих n свечей (без текущей)
    out = np.full(len(x), np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    if len(x) > n: out[n:] = sw(x[:-1], n).max(axis=1)[: len(x) - n]
    return out

def rmin(x, n):
    return -rmax(-x, n)

def rmed(x, n):
    out = np.full(len(x), np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    if len(x) > n: out[n:] = np.median(sw(x[:-1], n), axis=1)[: len(x) - n]
    return out

def atr(s, n=14):
    pc = np.r_[s["c"][0], s["c"][:-1]]
    tr = np.maximum(s["h"] - s["l"], np.maximum(abs(s["h"] - pc), abs(s["l"] - pc)))
    return sma(tr, n)

def signals(s):
    """{(тип, сторона): bool-массив сигналов на закрытии свечи i}."""
    o, h, l, c, q, tb = s["o"], s["h"], s["l"], s["c"], s["q"], s["tb"]
    n = len(c); A = atr(s); s20, s50 = sma(c, 20), sma(c, 50)
    hi48, lo48, hi24, lo24, hi20, lo20 = rmax(h, 48), rmin(l, 48), rmax(h, 24), rmin(l, 24), rmax(h, 20), rmin(l, 20)
    med24 = rmed(q, 24 * 7)
    sell = np.where(q > 0, 1 - tb / np.where(q > 0, q, 1), np.nan)
    out = {}
    with np.errstate(invalid="ignore"):
        out[("коррекция", 1)] = (s20 > s50) & (c > s50) & (l <= s20) & (c > s20)
        out[("коррекция", -1)] = (s20 < s50) & (c < s50) & (h >= s20) & (c < s20)
        brk_u = c > hi48; brk_d = c < lo48
        rt_u = np.zeros(n, bool); rt_d = np.zeros(n, bool)
        for b in np.nonzero(brk_u)[0]:
            lv = hi48[b]
            for j in range(b + 1, min(n, b + 13)):
                if l[j] <= lv * 1.003 and c[j] > lv: rt_u[j] = True; break
                if c[j] < lv * 0.99: break
        for b in np.nonzero(brk_d)[0]:
            lv = lo48[b]
            for j in range(b + 1, min(n, b + 13)):
                if h[j] >= lv * 0.997 and c[j] < lv: rt_d[j] = True; break
                if c[j] > lv * 1.01: break
        out[("ретест", 1)], out[("ретест", -1)] = rt_u, rt_d
        out[("ложный_пробой", 1)] = (l < lo48) & (c > lo48)
        out[("ложный_пробой", -1)] = (h > hi48) & (c < hi48)
        out[("снятие_ликв", 1)] = (lo24 - l >= 1.5 * A) & (c > lo24) & (q >= 2 * med24)
        out[("снятие_ликв", -1)] = (h - hi24 >= 1.5 * A) & (c < hi24) & (q >= 2 * med24)
        c24 = np.r_[np.full(24, np.nan), c[:-24]]
        h3, l3 = rmax(h, 3), rmin(l, 3)
        out[("разворот", 1)] = (c24 - c >= 3 * A) & (c > h3)
        out[("разворот", -1)] = (c - c24 >= 3 * A) & (c < l3)
        s50p = np.r_[np.full(10, np.nan), s50[:-10]]
        out[("продолжение", 1)] = (c > hi20) & (s50 > s50p)
        out[("продолжение", -1)] = (c < lo20) & (s50 < s50p)
        ratio = A / sma(A, 100)
        rq = np.full(n, np.nan)
        from numpy.lib.stride_tricks import sliding_window_view as sw
        W = 24 * 30
        if n > W: rq[W:] = np.nanpercentile(sw(ratio[:-1], W), 10, axis=1)[: n - W]
        sq = ratio <= rq
        out[("сжатие", 1)] = sq & (c > hi24); out[("сжатие", -1)] = sq & (c < lo24)
        dn = c < o; up = c > o; rng = h - l; avg6 = sma(rng, 6)
        run_d = np.zeros(n, int); run_u = np.zeros(n, int)
        for i in range(1, n):
            run_d[i] = run_d[i - 1] + 1 if dn[i] else 0; run_u[i] = run_u[i - 1] + 1 if up[i] else 0
        c6 = np.r_[np.full(6, np.nan), c[:-6]]
        out[("истощение", 1)] = (run_d >= 6) & (c6 - c >= 3 * A) & (rng < 0.5 * avg6)
        out[("истощение", -1)] = (run_u >= 6) & (c - c6 >= 3 * A) & (rng < 0.5 * avg6)
        q12 = sma(q, 12) * 12; med7 = rmed(q, 24 * 7) * 12
        out[("расхождение", 1)] = (c <= lo48) & (q12 < med7)
        out[("расхождение", -1)] = (c >= hi48) & (q12 < med7)
        out[("поглощение", 1)] = (sell >= 0.6) & (c > o)
        out[("поглощение", -1)] = (sell <= 0.4) & (c < o)
    for k in out: out[k] = np.nan_to_num(out[k].astype(float), nan=0).astype(bool) & ~np.isnan(A)
    return out, A

def trade(s, i, side, a, tp_k, sl_k, hor, p0=None):
    """Вход по открытию i (или по цене p0 внутри свечи i — лимит), тейк/стоп в ATR, горизонт в часах.
    → (доходность после издержек, тейк_первым, худший_ход, часов). Свеча с обоими касаниями — стоп."""
    n = len(s["c"])
    if i >= n - 1 or hor <= 0: return None
    p0 = s["o"][i] if p0 is None else p0; j1 = min(n, i + hor)
    hs, ls = s["h"][i:j1], s["l"][i:j1]
    tp, sl = tp_k * a / p0, sl_k * a / p0
    if side > 0:
        hit_t = hs >= p0 * (1 + tp); hit_s = ls <= p0 * (1 - sl); adv = 1 - ls / p0
    else:
        hit_t = ls <= p0 * (1 - tp); hit_s = hs >= p0 * (1 + sl); adv = hs / p0 - 1
    kt = int(np.argmax(hit_t)) if hit_t.any() else len(hs); ks = int(np.argmax(hit_s)) if hit_s.any() else len(hs)
    k = min(kt, ks)
    if k < len(hs):
        r = -sl if ks <= kt else tp; won = ks > kt
    else:
        k = len(hs) - 1; r = side * (s["c"][j1 - 1] / p0 - 1); won = False
    return r - COST - FUND_H * (k + 1), won, float(adv[:k + 1].max()), k + 1

ACC = {}
def add(typ, side, hor, tk, sk, t, reg, r, won, mae):
    k = (typ, side, hor, tk, sk, t // (30 * 86_400_000), reg)
    a = ACC.get(k)
    if a is None: a = ACC[k] = [0, 0.0, 0.0, 0, 0.0]
    a[0] += 1; a[1] += r; a[2] += r * r; a[3] += bool(won); a[4] += mae

RT = {}
def add_rt(typ, side, t, now_r, filled, lim_r):
    if t < SPLIT or now_r is None: return
    a = RT.setdefault((typ, side), [0, 0.0, 0, 0.0, 0.0, 0, 0.0])   # n, сразу, исполн., по лимиту, сразу у исполн., неисп., сразу у неисп.
    a[0] += 1; a[1] += now_r
    if filled and lim_r is not None: a[2] += 1; a[3] += lim_r; a[4] += now_r
    elif not filled: a[5] += 1; a[6] += now_r

def run_coin(s, btc_up, rnd):
    sig, A = signals(s)
    rows = []
    n = len(s["c"])
    for (typ, side), mask in sig.items():
        idx = np.nonzero(mask)[0]
        busy = -1
        for i in idx:
            if i + 1 <= busy or i + 1 >= n or np.isnan(A[i]): continue
            busy = i + 72
            t = int(s["t"][i + 1]); reg = btc_up(t)
            # ожидание ретеста: лимит на 0,5 ATR лучше закрытия сигнала, 6 ч
            lim = s["c"][i] - side * 0.5 * A[i]; fill = None
            for j in range(i + 1, min(n - 1, i + 7)):
                if (side > 0 and s["l"][j] <= lim) or (side < 0 and s["h"][j] >= lim): fill = j; break
            for hor in HORS:
                for tk in TPS:
                    for sk in SLS:
                        x = trade(s, i + 1, side, A[i], tk, sk, hor)
                        if not x: continue
                        add(typ, side, hor, tk, sk, t, reg, *x[:3])
            x = trade(s, i + 1, side, A[i], 2.0, 1.0, 24)
            y = trade(s, fill, side, A[i], 2.0, 1.0, 24 - (fill - i - 1), p0=lim) if fill is not None else None
            add_rt(typ, side, t, x[0] if x else None, fill is not None, y[0] if y else None)
    # база: случайные входы той же стороны, столько же, сколько сигналов в среднем на тип
    k = max(50, int(sum(m.sum() for m in sig.values()) / len(sig)))
    for side in (1, -1):
        for _ in range(k):
            i = rnd.randrange(200, n - 2)
            if np.isnan(A[i]): continue
            t = int(s["t"][i + 1]); reg = btc_up(t)
            for hor in HORS:
                for tk in TPS:
                    for sk in SLS:
                        x = trade(s, i + 1, side, A[i], tk, sk, hor)
                        if x: add("СЛУЧАЙНЫЙ", side, hor, tk, sk, t, reg, *x[:3])
    return rows

def stat(xs):
    if len(xs) < 2: return None
    m = st.mean(xs); sd = st.stdev(xs)
    return {"n": len(xs), "ср_%": round(m * 100, 3), "t": round(m / (sd / len(xs) ** 0.5), 2) if sd > 0 else None,
            "в_плюсе_%": round(sum(x > 0 for x in xs) / len(xs) * 100)}

def month_ci(rows, n_boot=1000, seed=2):
    by = {}
    for r in rows: by.setdefault(r[5] // (30 * 86_400_000), []).append(r[7])
    keys = list(by); rnd = random.Random(seed); ms = []
    if len(keys) < 6: return None
    for _ in range(n_boot):
        xs = [v for kk in (keys[rnd.randrange(len(keys))] for _ in keys) for v in by[kk]]
        ms.append(sum(xs) / len(xs))
    ms.sort(); return [round(ms[25] * 100, 3), round(ms[974] * 100, 3)]

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time()
    liq, dl = universe()
    btc = load("BTCUSDT")
    dc = btc["c"].reshape(-1)
    b200 = {}
    days = btc["t"] // 86_400_000
    dclose = {}
    for d_, c_ in zip(days, dc): dclose[int(d_)] = c_
    ks = sorted(dclose); vals = np.array([dclose[k] for k in ks]); ma = sma(vals, 200)
    up = {k: (not np.isnan(m) and v > m) for k, v, m in zip(ks, vals, ma)}
    btc_up = lambda t: "BTC выше SMA200" if up.get(t // 86_400_000 - 1) else "BTC ниже SMA200"
    rnd = random.Random(7); rows = []; done = []
    for sym in liq + dl:
        if time.time() - t0 > 4.6 * 3600: break
        s = load(sym)
        if s is None: continue
        try:
            rows += run_coin(s, btc_up, rnd); done.append(sym)
        except Exception as e:
            print(sym, e)
    json.dump({"монет": len(done), "ликвидных": len([x for x in done if x in liq]), "делистнутых": len([x for x in done if x in dl]),
               "сек": int(time.time() - t0)}, open(f"{out}/00_universe.json", "w"), ensure_ascii=False)
    # итоги из накопителей
    def pool(typ, side, hor, tk, sk, test, reg=None):
        n = sm = sq = w = ma = 0; months = {}
        for (a, b, c_, d_, e_, mo, rg), v in ACC.items():
            if (a, b, c_, d_, e_) != (typ, side, hor, tk, sk) or (mo * 30 * 86_400_000 >= SPLIT) != test: continue
            if reg and rg != reg: continue
            n += v[0]; sm += v[1]; sq += v[2]; w += v[3]; ma += v[4]
            m_ = months.setdefault(mo, [0, 0.0]); m_[0] += v[0]; m_[1] += v[1]
        return n, sm, sq, w, ma, months
    def stat2(p):
        n, sm, sq = p[0], p[1], p[2]
        if n < 2: return None
        m = sm / n; var = max(0.0, (sq - n * m * m) / (n - 1))
        return {"n": n, "ср_%": round(m * 100, 3), "t": round(m / (var / n) ** 0.5, 2) if var > 0 else None}
    def ci(months, n_boot=1000, seed=2):
        ks = list(months); rnd2 = random.Random(seed)
        if len(ks) < 6: return None
        ms = []
        for _ in range(n_boot):
            pick = [months[ks[rnd2.randrange(len(ks))]] for _ in ks]
            ms.append(sum(x[1] for x in pick) / max(1, sum(x[0] for x in pick)))
        ms.sort(); return [round(ms[25] * 100, 3), round(ms[974] * 100, 3)]
    types = sorted({k[0] for k in ACC if k[0] != "СЛУЧАЙНЫЙ"})
    res = {}
    for typ in types:
        for side in (1, -1):
            best = None
            for hor in HORS:
                for tk in TPS:
                    for sk in SLS:
                        f = pool(typ, side, hor, tk, sk, False); b = pool("СЛУЧАЙНЫЙ", side, hor, tk, sk, False)
                        if f[0] >= 30 and b[0]:
                            m = f[1] / f[0] - b[1] / b[0]
                            if best is None or m > best[0]: best = (m, hor, tk, sk)
            if not best: continue
            _, hor, tk, sk = best
            f, tst, bt = pool(typ, side, hor, tk, sk, False), pool(typ, side, hor, tk, sk, True), pool("СЛУЧАЙНЫЙ", side, hor, tk, sk, True)
            key = f"{typ} {'лонг' if side > 0 else 'шорт'}"
            res[key] = {"выход_выбран_на_подборе": {"горизонт_ч": hor, "тейк_ATR": tk, "стоп_ATR": sk},
                        "подбор_2022_24": stat2(f), "проверка_2025_26": stat2(tst), "проверка_ДИ95_по_месяцам_%": ci(tst[5]),
                        "случайный_вход_проверка": stat2(bt),
                        "сверх_случайного_проверка_%": round((tst[1] / tst[0] - bt[1] / bt[0]) * 100, 3) if tst[0] and bt[0] else None,
                        "тейк_первым_проверка_%": round(tst[3] / tst[0] * 100) if tst[0] else None,
                        "средний_худший_ход_проверка_%": round(tst[4] / tst[0] * 100, 2) if tst[0] else None,
                        "по_режиму_проверка": {g: stat2(pool(typ, side, hor, tk, sk, True, g)) for g in ("BTC выше SMA200", "BTC ниже SMA200")}}
    rt = {}
    for (typ, side), a in RT.items():
        if a[0] < 30: continue
        rt[f"{typ} {'лонг' if side > 0 else 'шорт'}"] = {"сигналов": a[0], "сразу_ср_%": round(a[1] / a[0] * 100, 3),
            "лимит_исполнился_%": round(a[2] / a[0] * 100), "по_лимиту_ср_%": round(a[3] / a[2] * 100, 3) if a[2] else None,
            "сразу_у_тех_же_ср_%": round(a[4] / a[2] * 100, 3) if a[2] else None,
            "сразу_у_неисполненных_ср_%": round(a[6] / a[5] * 100, 3) if a[5] else None}
    passed = {k: v for k, v in res.items() if v["проверка_2025_26"] and (v["проверка_2025_26"]["t"] or 0) >= 3.9
              and (v["сверх_случайного_проверка_%"] or 0) > 0 and (v["подбор_2022_24"] or {}).get("ср_%", 0) > 0}
    json.dump({"порог_значимости_t": 3.9, "прошли_все_условия": list(passed), "типы": res, "ретест_вместо_сразу_проверка": rt},
              open(f"{out}/01_summary.json", "w"), ensure_ascii=False, indent=1)
