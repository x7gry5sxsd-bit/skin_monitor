"""ЧАСТЬ 2. Делистинги Binance: где лучшая точка входа в шорт (гипотезы A–G), предрегистрация 12.12 до данных.

Выборка: ВСЕ объявления «Binance Will Delist …» (каталог 161, спот), включая монеты, которые потом выросли или не упали.
Цены: 5-мин свечи спота Binance из архива data.binance.vision (там есть и делистнутые монеты — без ошибки выжившего),
BTC — для поправки на рынок; перп Gate (1 ч) — если был: проверка на второй бирже, ход после делистинга, фактический фандинг.
P_T — открытие 5-мин свечи, в которой вышло объявление (известно в момент объявления). Всё — без заглядывания вперёд:
вход только по открытию свечи ПОСЛЕ того, как условие выполнилось на закрытых свечах.

Гипотезы входа (шорт):
  A    сразу: открытие первой 5-мин свечи не раньше T+1 мин (как живой xbdl); A60 — через час (контроль скорости).
  B    после пампа и отката: максимум после T ≥ P_T·1,05, затем закрытие ≤ максимум·0,95 → вход (окно 72 ч).
  C    возврат к цене объявления: сначала ≥ P_T·1,03, затем закрытие ≤ P_T → вход (окно 7 сут).
  D    пробой минимума первых суток и неудачный ретест: закрытие < min24·0,99, затем свеча с максимумом ≥ min24·0,995
       и закрытием < min24 → вход (до делистинга).
  E    за 72 / 24 / 6 ч до делистинга, держим до делистинга.
  F    слабость покупателей: доля агрессивных покупок за 3 ч ≤ 45% и цена ниже P_T (с T+1 ч до делистинга).
  G    комбинация: памп ≥ +3% за 48 ч → три часа подряд ниже предыдущего часового максимума → часовое закрытие < P_T.
Выходы: главный (заранее): удержание 4 ч, стоп +25% (как H11) и «до делистинга», стоп +25%. Сетка (удержание 4/24/72 ч/до
делистинга × стоп 10/15/25%/нет × тейк 10/20/30%/нет) — лучший вариант выбирается ТОЛЬКО на подборе (первые 60% объявлений
по времени) и показывается на проверке. Свеча, где задеты и стоп, и тейк, — стоп. Издержки 0,25% на круг; фандинг перпа Gate
фактический, где есть, иначе оценка: шорт платит 0,05% за 8 ч. ДИ — бутстреп по объявлениям (монеты одного объявления связаны).
Контроль: та же монета за 30 дней до объявления, то же время суток, 4 ч. Режим рынка: BTC за 7 дней до объявления.
v2 (12.12, после первого прогона — изменения ТОЛЬКО в контроле и разрезах, правила входа/выхода не менялись):
  · контроль для долгих удержаний: шорт 5 случайных ликвидных альткоинов БЕЗ делистинга в те же часы и на тот же срок
    (вход A, выход как у сделки) — отделяет эффект делистинга от падения всего рынка альткоинов;
  · незавершённые события (делистинг ещё не наступил) помечаются и в итогах «до делистинга» исключаются;
  · по годам — и для удержания до делистинга, и для E24.
"""
import io, json, math, os, random, re, statistics as st, time, zipfile, datetime as dt
import requests
import numpy as np

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query"
DET = "https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query"
ARC = "https://data.binance.vision/data/spot"
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
PAT = re.compile(r"Binance Will Delist (.+?)(?: on (\d{4}-\d{2}-\d{2}))?\s*$", re.I)
BAD = re.compile(r"Futures|Margin|Perpetual|Alpha|Trading Pairs|Earn|Options|Convert|Loan", re.I)
COST = 0.0025; FUND_EST = 0.0005 / 8           # оценка платы шорта за час, если фактического фандинга нет
BAR = 300_000                                   # 5 мин в мс
H = 12                                          # баров в часе

# ───────────── объявления ─────────────
def coins_of(title):
    m = PAT.search(title.strip())
    if not m or BAD.search(title): return [], None
    out = []
    for c in re.split(r",\s*|\s+and\s+|\s*&\s*", m.group(1)):
        c = re.sub(r"\(.*?\)", "", c); c = re.sub(r"[^A-Z0-9]", "", c.strip().upper())
        if 2 <= len(c) <= 12: out.append(c)
    return out, m.group(2)

DT_BODY = re.compile(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s*\(UTC\)")

def delist_time(code, day):
    """Время делистинга из текста объявления (первое «YYYY-MM-DD HH:MM (UTC)» не раньше даты из заголовка)."""
    try:
        d = S.get(DET, params={"articleCode": code}, timeout=20).json()
        body = json.dumps((d.get("data") or {}).get("body") or "", ensure_ascii=False)
        ts = [dt.datetime.strptime(f"{a} {b}", "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc) for a, b in DT_BODY.findall(body)]
        if day:
            ts = [x for x in ts if x.strftime("%Y-%m-%d") == day] or ts
        if ts: return int(max(ts).timestamp() * 1000) if not day else int(ts[0].timestamp() * 1000)
    except Exception:
        pass
    if day:
        return int(dt.datetime.strptime(day + " 03:00", "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    return None

def announcements(max_pages=60):
    arts = []
    for p in range(1, max_pages + 1):
        try:
            d = S.get(CMS, params={"type": 1, "catalogId": 161, "pageNo": p, "pageSize": 50}, timeout=25).json()
        except Exception:
            time.sleep(3); continue
        c = (d.get("data") or {}).get("catalogs") or []
        a = c[0]["articles"] if c else []
        if not a: break
        arts += a; time.sleep(0.3)
    ev = []
    for a in arts:
        cs, day = coins_of(a.get("title") or "")
        if not cs: continue
        T = int(a.get("releaseDate") or 0)
        D = delist_time(a.get("code"), day); time.sleep(0.2)
        if not D or D <= T: continue
        ev.append({"id": str(a.get("id")), "title": a["title"], "T": T, "D": D, "coins": cs})
    return arts, sorted(ev, key=lambda e: e["T"])

# ───────────── свечи ─────────────
_CACHE = {}

def _csv(raw):
    rows = []
    for line in raw.decode().splitlines():
        p = line.split(",")
        if not p or not p[0].strip().isdigit(): continue          # заголовок
        t = int(p[0]); t = t // 1000 if t > 10 ** 14 else t        # с 2025 спот в микросекундах
        rows.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[9])))
    return rows

def _zip(url):
    r = S.get(url, timeout=60)
    if r.status_code != 200: return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    return _csv(z.read(z.namelist()[0]))

def month_rows(sym, y, m, iv="5m"):
    k = (sym, y, m, iv)
    if k in _CACHE: return _CACHE[k]
    if len(_CACHE) > 40 and sym != "BTCUSDT":                       # память: монеты не копим, BTC — держим
        for kk in [kk for kk in _CACHE if kk[0] != "BTCUSDT"]: _CACHE.pop(kk, None)
    rows = _zip(f"{ARC}/monthly/klines/{sym}/{iv}/{sym}-{iv}-{y}-{m:02d}.zip")
    if rows is None:                                               # свежий месяц — по дням
        rows = []; d0 = dt.date(y, m, 1)
        for i in range(31):
            d = d0 + dt.timedelta(days=i)
            if d.month != m or d > dt.date.today(): break
            x = _zip(f"{ARC}/daily/klines/{sym}/{iv}/{sym}-{iv}-{d.isoformat()}.zip")
            if x: rows += x
        rows = rows or None
    _CACHE[k] = rows
    return rows

def series(sym, t0, t1):
    """5-мин свечи [t0, t1) как numpy-массивы или None."""
    a = dt.datetime.utcfromtimestamp(t0 / 1000).date().replace(day=1); b = dt.datetime.utcfromtimestamp(t1 / 1000).date()
    rows = []
    while a <= b:
        r = month_rows(sym, a.year, a.month)
        if r: rows += r
        a = (a + dt.timedelta(days=32)).replace(day=1)
    rows = sorted({r[0]: r for r in rows if t0 <= r[0] < t1}.values())
    if len(rows) < 50: return None
    x = np.array(rows, dtype=float)
    return {"t": x[:, 0].astype(np.int64), "o": x[:, 1], "h": x[:, 2], "l": x[:, 3], "c": x[:, 4], "v": x[:, 5], "tb": x[:, 6]}

def gate_hourly(coin, t0, t1):
    out = []
    a = t0 // 1000
    while a < t1 // 1000:
        b = min(t1 // 1000, a + 1900 * 3600)
        try:
            r = S.get(f"{GATE}/candlesticks", params={"contract": f"{coin}_USDT", "interval": "1h", "from": a, "to": b}, timeout=20)
            d = r.json() if r.status_code == 200 else []
        except Exception:
            d = []
        out += [(int(x["t"]) * 1000, float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])) for x in d if isinstance(x, dict)]
        a = b + 3600; time.sleep(0.15)
    out = sorted(set(out))
    return out or None

def gate_funding(coin, t0, t1):
    try:
        r = S.get(f"{GATE}/funding_rate", params={"contract": f"{coin}_USDT", "from": t0 // 1000, "to": t1 // 1000, "limit": 1000}, timeout=20)
        d = r.json() if r.status_code == 200 else []
        return sorted((int(x["t"]) * 1000, float(x["r"])) for x in d if isinstance(x, dict)) or None
    except Exception:
        return None

# ───────────── торговля ─────────────
def idx_at(s, t):
    """Первый бар с началом ≥ t (или None)."""
    i = int(np.searchsorted(s["t"], t))
    return i if i < len(s["t"]) else None

def short_trade(s, i, end_t, stop=None, tp=None):
    """Шорт с открытия бара i до начала бара ≥ end_t (или раньше по стопу/тейку). Стоп и тейк в одной свече → стоп."""
    if i is None: return None
    p0 = float(s["o"][i]); j_end = idx_at(s, end_t)
    j_end = len(s["t"]) if j_end is None else j_end
    if j_end <= i: return None
    hs, ls = s["h"][i:j_end], s["l"][i:j_end]
    n = len(hs)
    ks = int(np.argmax(hs >= p0 * (1 + stop))) if stop is not None and (hs >= p0 * (1 + stop)).any() else n
    kt = int(np.argmax(ls <= p0 * (1 - tp))) if tp is not None and (ls <= p0 * (1 - tp)).any() else n
    k = min(ks, kt)
    last = k if k < n else n - 1
    mae = float(hs[:last + 1].max() / p0 - 1); mfe = float(1 - ls[:last + 1].min() / p0)
    if k < n:
        hit_stop = ks <= kt                                   # в одной свече — стоп
        return {"r": -stop if hit_stop else tp, "mae": mae, "mfe": mfe, "exit": "стоп" if hit_stop else "тейк",
                "bars": k + 1, "t_in": int(s["t"][i]), "t_out": int(s["t"][i + k])}
    return {"r": 1 - float(s["c"][j_end - 1]) / p0, "mae": mae, "mfe": mfe, "exit": "время", "bars": n,
            "t_in": int(s["t"][i]), "t_out": int(s["t"][j_end - 1]) + BAR}

def hourly(s, i0, i1):
    """5-мин бары [i0, i1) → часовые (h, c) по полным часам от i0."""
    hs, cs = [], []
    for a in range(i0, i1 - H + 1, H):
        hs.append(float(s["h"][a:a + H].max())); cs.append(float(s["c"][a + H - 1]))
    return hs, cs

def entries(s, T, D):
    """Время входа (индекс бара) по каждой гипотезе, только по закрытым барам."""
    iT = idx_at(s, T - BAR + 1)
    if iT is None or s["t"][iT] > T: iT = max(0, (iT or 1) - 1)
    pT = float(s["o"][iT]) if s["t"][iT] <= T else None
    if pT is None: return {}, None
    n = len(s["t"]); iD = idx_at(s, D); iD = n if iD is None else iD
    E = {"A": idx_at(s, T + 60_000), "A60": idx_at(s, T + 3_600_000)}
    # B
    mx = pT; pumped = False; E["B"] = None
    for j in range(iT, min(iD, idx_at(s, T + 72 * 3_600_000) or iD)):
        mx = max(mx, s["h"][j]); pumped = pumped or mx >= pT * 1.05
        if pumped and s["c"][j] <= mx * 0.95 and j + 1 < iD: E["B"] = j + 1; break
    # C
    up = False; E["C"] = None
    for j in range(iT, min(iD, idx_at(s, T + 7 * 86_400_000) or iD)):
        up = up or s["h"][j] >= pT * 1.03
        if up and s["c"][j] <= pT and j + 1 < iD: E["C"] = j + 1; break
    # D
    i24 = idx_at(s, T + 86_400_000); E["D"] = None
    if i24 and i24 < iD:
        m24 = float(s["l"][iT:i24].min()); broke = False
        for j in range(i24, iD):
            if not broke:
                broke = s["c"][j] < m24 * 0.99
            elif s["h"][j] >= m24 * 0.995 and s["c"][j] < m24 and j + 1 < iD:
                E["D"] = j + 1; break
    # E
    for X in (72, 24, 6):
        tX = D - X * 3_600_000
        E[f"E{X}"] = idx_at(s, tX) if tX > T + 60_000 else None
    # F
    E["F"] = None; i1h = idx_at(s, T + 3_600_000)
    if i1h:
        for j in range(max(i1h, iT + 36), iD - 1):
            v = s["v"][j - 35:j + 1].sum()
            if v > 0 and s["tb"][j - 35:j + 1].sum() / v <= 0.45 and s["c"][j] < pT: E["F"] = j + 1; break
    # G
    E["G"] = None
    hs, cs = hourly(s, iT, iD)
    pump = False; low_run = 0
    for k in range(1, len(hs)):
        if k <= 48: pump = pump or hs[k] >= pT * 1.03
        if not pump: continue
        low_run = low_run + 1 if hs[k] < hs[k - 1] else 0
        if low_run >= 3 and cs[k] < pT:
            j = iT + (k + 1) * H
            if j < iD: E["G"] = j
            break
    return E, pT

HOLDS = {"4ч": 4, "24ч": 24, "72ч": 72, "до_делистинга": None}
STOPS = [0.10, 0.15, 0.25, None]; TPS = [0.10, 0.20, 0.30, None]

def funding_cost(fund, t_in, t_out):
    """Плата шорта за удержание: фактический фандинг Gate (шорт получает положительную ставку) или оценка."""
    if fund:
        return -sum(r for t, r in fund if t_in < t <= t_out), "факт"
    return FUND_EST * (t_out - t_in) / 3_600_000, "оценка"

def evaluate(s, btc, E, T, D, fund):
    out = {}
    for code, i in E.items():
        if i is None: continue
        for hk, hrs in HOLDS.items():
            end = D if hrs is None else min(D, int(s["t"][i]) + hrs * 3_600_000)
            for stop in STOPS:
                for tp in TPS:
                    tr = short_trade(s, i, end, stop, tp)
                    if not tr: continue
                    fc, src = funding_cost(fund, tr["t_in"], tr["t_out"])
                    b = None
                    if btc is not None:
                        bi, bo = idx_at(btc, tr["t_in"]), idx_at(btc, tr["t_out"] - 1)
                        if bi is not None and bo is not None: b = float(btc["c"][bo] / btc["o"][bi] - 1)
                    out[(code, hk, stop, tp)] = {"r": tr["r"], "net": tr["r"] - COST - fc, "fund": src, "mae": tr["mae"],
                                                 "exit": tr["exit"], "hours": tr["bars"] / H, "vs_btc": None if b is None else tr["r"] + b}
    return out

# ───────────── статистика ─────────────
def boot_ci(vals_by_ann, n=2000, seed=1):
    keys = list(vals_by_ann); rnd = random.Random(seed)
    if len(keys) < 5: return None
    ms = []
    for _ in range(n):
        xs = [v for k in (keys[rnd.randrange(len(keys))] for _ in keys) for v in vals_by_ann[k]]
        if xs: ms.append(sum(xs) / len(xs))
    ms.sort(); return [round(ms[int(0.025 * len(ms))] * 100, 2), round(ms[int(0.975 * len(ms)) - 1] * 100, 2)]

def summ(rows, key="net"):
    xs = [r[key] for r in rows if r.get(key) is not None]
    if not xs: return None
    by = {}
    for r in rows:
        if r.get(key) is not None: by.setdefault(r["ann"], []).append(r[key])
    sd = st.stdev(xs) if len(xs) > 1 else 0
    return {"n": len(xs), "объявлений": len(by), "среднее_%": round(st.mean(xs) * 100, 2), "медиана_%": round(st.median(xs) * 100, 2),
            "в_плюсе_%": round(sum(x > 0 for x in xs) / len(xs) * 100), "t": round(st.mean(xs) / (sd / len(xs) ** 0.5), 2) if sd > 0 else None,
            "ДИ95_по_объявлениям_%": boot_ci(by)}

PEERS = ["ADAUSDT", "XRPUSDT", "DOGEUSDT", "LINKUSDT", "DOTUSDT", "LTCUSDT", "TRXUSDT", "ATOMUSDT", "NEARUSDT", "FILUSDT",
         "UNIUSDT", "AAVEUSDT", "ETCUSDT", "XLMUSDT", "ALGOUSDT", "VETUSDT", "SANDUSDT", "MANAUSDT", "AXSUSDT", "APEUSDT",
         "CHZUSDT", "GALAUSDT", "EGLDUSDT", "THETAUSDT", "ICPUSDT", "FTMUSDT", "GRTUSDT", "CRVUSDT", "SNXUSDT", "ARUSDT"]

def peer_short(t_in, t_out, exclude, rnd, k=5):
    """Средний шорт k случайных ликвидных альткоинов (не из объявления) на том же отрезке — контроль рынка альтов."""
    rs = []
    for sym in rnd.sample([p for p in PEERS if p[:-4] not in exclude], k):
        s = series(sym, t_in - BAR, t_out + BAR)
        if s is None: continue
        i, j = idx_at(s, t_in), idx_at(s, t_out - 1)
        if i is None or j is None or j <= i: continue
        rs.append(1 - float(s["c"][j]) / float(s["o"][i]))
    return sum(rs) / len(rs) if rs else None

def main(out):
    os.makedirs(out, exist_ok=True)
    NOW = int(time.time() * 1000); prnd = random.Random(11)
    t_start = time.time()
    arts, ev = announcements()
    json.dump({"статей_в_каталоге": len(arts), "объявлений_о_делистинге": len(ev)}, open(f"{out}/00_counts.json", "w"), ensure_ascii=False)
    json.dump(ev, open(f"{out}/01_events.json", "w"), ensure_ascii=False, indent=0)
    btc_cache = {}
    rows = []; skipped = {}
    for e in ev:
        if time.time() - t_start > 4.5 * 3600: skipped["время_вышло"] = skipped.get("время_вышло", 0) + 1; continue
        T, D = e["T"], e["D"]
        t0, t1 = T - 32 * 86_400_000, D + 3_600_000
        key = (t0 // 86_400_000, t1 // 86_400_000)
        if key not in btc_cache: btc_cache[key] = series("BTCUSDT", t0, t1)
        btc = btc_cache[key]
        for c in e["coins"]:
            s = series(f"{c}USDT", t0, t1)
            if s is None or s["t"][-1] < T + 4 * 3_600_000:
                skipped["нет_пары_USDT_или_свечей"] = skipped.get("нет_пары_USDT_или_свечей", 0) + 1; continue
            E, pT = entries(s, T, D)
            if pT is None:
                skipped["нет_цены_в_момент_объявления"] = skipped.get("нет_цены_в_момент_объявления", 0) + 1; continue
            g = gate_hourly(c, T - 3_600_000, D + 7 * 86_400_000)
            fund = gate_funding(c, T, D + 86_400_000) if g else None
            ev_res = evaluate(s, btc, E, T, D, fund)
            # контроль: та же монета за 30 дней до объявления, 4 ч
            ic = idx_at(s, T - 30 * 86_400_000)
            ctrl = short_trade(s, ic, (int(s["t"][ic]) + 4 * 3_600_000) if ic is not None else 0) if ic is not None else None
            # режим рынка
            reg = None
            if btc is not None:
                b0, b1 = idx_at(btc, T - 7 * 86_400_000), idx_at(btc, T)
                if b0 is not None and b1 is not None:
                    x = btc["o"][b1] / btc["o"][b0] - 1; reg = "рост" if x > 0.03 else "падение" if x < -0.03 else "боковик"
            # путь цены (для разбора, как MOVER)
            iT = idx_at(s, T); iD = idx_at(s, D) or len(s["t"])
            path = {}
            if iT is not None and iD > iT:
                seg_h, seg_l = s["h"][iT:iD], s["l"][iT:iD]
                k_max = int(seg_h.argmax())
                path = {"цена_объявления": pT, "макс_после_%": round((float(seg_h.max()) / pT - 1) * 100, 1),
                        "часов_до_макс": round(k_max / H, 1), "мин_до_делистинга_%": round((float(seg_l.min()) / pT - 1) * 100, 1),
                        "к_делистингу_%": round((float(s["c"][iD - 1]) / pT - 1) * 100, 1), "часов_до_делистинга": round((D - T) / 3_600_000, 1)}
                if g:
                    gD = [x for x in g if x[0] >= D]
                    g7 = [x for x in g if x[0] >= D + 7 * 86_400_000 - 3_600_000]
                    if gD and g7: path["gate_через_7_дней_после_делистинга_%"] = round((g7[0][1] / gD[0][1] - 1) * 100, 1)
            for (code, hk, stop, tp), v in ev_res.items():
                rows.append(dict(v, ann=e["id"], coin=c, T=T, code=code, hold=hk, stop=stop, tp=tp, regime=reg, gate=bool(g), done=D <= NOW))
            for code in ("A", "E24"):                      # контроль альткоинами для долгого удержания (без стопа и тейка)
                i = E.get(code)
                if i is None or D > NOW: continue
                tr = short_trade(s, i, D)
                if not tr: continue
                pr = peer_short(tr["t_in"], tr["t_out"], set(e["coins"]), prnd)
                if pr is not None:
                    rows.append({"ann": e["id"], "coin": c, "T": T, "code": f"ALT_CTRL_{code}", "hold": "до_делистинга", "stop": None, "tp": None,
                                 "net": tr["r"] - pr, "r": tr["r"], "peer": pr, "regime": reg, "gate": bool(g), "done": True})
            rows.append({"ann": e["id"], "coin": c, "T": T, "code": "КОНТРОЛЬ", "hold": "4ч", "stop": None, "tp": None, "regime": reg,
                         "net": (ctrl["r"] - COST) if ctrl else None, "r": ctrl["r"] if ctrl else None, "gate": bool(g)})
            with open(f"{out}/02_paths.jsonl", "a") as f:
                f.write(json.dumps({"coin": c, "T": T, "D": D, "title": e["title"], "regime": reg, "gate": bool(g), "path": path,
                                    "входы": {k: (None if v is None else int(s["t"][v])) for k, v in E.items()}}, ensure_ascii=False) + "\n")
    # ── итоги
    anns = sorted({r["ann"]: r["T"] for r in rows}.items(), key=lambda x: x[1])
    cut = anns[int(len(anns) * 0.6)][1] if anns else 0
    res = {"монет_в_расчёте": len({(r["ann"], r["coin"]) for r in rows}), "объявлений": len(anns), "пропущено": skipped,
           "граница_подбор_проверка": dt.datetime.utcfromtimestamp(cut / 1000).strftime("%Y-%m-%d") if cut else None,
           "главный_выход_4ч_стоп25": {}, "главный_выход_до_делистинга_стоп25": {}, "лучшее_на_подборе_и_проверка": {},
           "по_годам_A_4ч": {}, "по_режиму_A_4ч": {}, "контроль": None, "биржа_Gate_есть_перп_A_4ч": None}
    sel = lambda code, hold, stop, tp: [r for r in rows if r["code"] == code and r["hold"] == hold and r["stop"] == stop and r["tp"] == tp]
    codes = ["A", "A60", "B", "C", "D", "E72", "E24", "E6", "F", "G"]
    total_coins = res["монет_в_расчёте"] or 1
    for code in codes:
        for hold, dst in (("4ч", "главный_выход_4ч_стоп25"), ("до_делистинга", "главный_выход_до_делистинга_стоп25")):
            rr = sel(code, hold, 0.25, None)
            if hold == "до_делистинга": rr = [r for r in rr if r.get("done")]
            if code.startswith("E") and hold == "4ч": continue
            sm = summ(rr)
            if sm:
                sm["сработал_в_%_монет"] = round(len(rr) / total_coins * 100)
                sm["сверх_BTC_%"] = (summ(rr, "vs_btc") or {}).get("среднее_%")
                sm["средний_худший_ход_против_%"] = round(st.mean(r["mae"] for r in rr) * 100, 1)
                sm["сквиз_≥15%_против_%"] = round(sum(r["mae"] >= 0.15 for r in rr) / len(rr) * 100)
                sm["фандинг_факт_%"] = round(sum(r["fund"] == "факт" for r in rr) / len(rr) * 100)
            res[dst][code] = sm
        # лучший выход — выбор на подборе, итог на проверке
        best = None
        for hold in HOLDS:
            for stop in STOPS:
                for tp in TPS:
                    fit = [r for r in sel(code, hold, stop, tp) if r["T"] < cut and (hold != "до_делистинга" or r.get("done"))]
                    if len(fit) >= 15:
                        m = st.mean(r["net"] for r in fit)
                        if best is None or m > best[0]: best = (m, hold, stop, tp)
        if best:
            test = [r for r in sel(code, best[1], best[2], best[3]) if r["T"] >= cut and (best[1] != "до_делистинга" or r.get("done"))]
            res["лучшее_на_подборе_и_проверка"][code] = {"выход": {"удержание": best[1], "стоп": best[2], "тейк": best[3]},
                                                         "подбор_среднее_%": round(best[0] * 100, 2), "проверка": summ(test)}
    a4 = sel("A", "4ч", 0.25, None)
    for y in sorted({dt.datetime.utcfromtimestamp(r["T"] / 1000).year for r in a4}):
        res["по_годам_A_4ч"][y] = summ([r for r in a4 if dt.datetime.utcfromtimestamp(r["T"] / 1000).year == y])
    for g in ("рост", "боковик", "падение"):
        res["по_режиму_A_4ч"][g] = summ([r for r in a4 if r["regime"] == g])
    res["контроль"] = summ([r for r in rows if r["code"] == "КОНТРОЛЬ"])
    for code in ("A", "E24"):
        cc = [r for r in rows if r["code"] == f"ALT_CTRL_{code}"]
        res[f"сверх_случайных_альтов_{code}_до_делистинга_без_стопа"] = {
            "делистинг_шорт": summ([dict(r, net=r["r"]) for r in cc]), "случайные_альты_шорт": summ([dict(r, net=r["peer"]) for r in cc]),
            "разница": summ(cc)}
    for code in ("A", "E24"):
        rr = [r for r in sel(code, "до_делистинга", None, None) if r.get("done")]
        res[f"по_годам_{code}_до_делистинга_без_стопа"] = {y: summ([r for r in rr if dt.datetime.utcfromtimestamp(r["T"] / 1000).year == y])
                                                     for y in sorted({dt.datetime.utcfromtimestamp(r["T"] / 1000).year for r in rr})}
    res["незавершённых_событий_монет"] = len({(r["ann"], r["coin"]) for r in rows if r.get("done") is False})
    res["биржа_Gate_есть_перп_A_4ч"] = summ([r for r in a4 if r["gate"]])
    res["счётчик_проверок"] = f"{len(codes)} гипотез × 4×4×4 выходов = {len(codes) * 64}; главные — 2 выхода × {len(codes)}"
    json.dump(res, open(f"{out}/03_summary.json", "w"), ensure_ascii=False, indent=1, default=str)
    mover = [json.loads(l) for l in open(f"{out}/02_paths.jsonl")] if os.path.exists(f"{out}/02_paths.jsonl") else []
    json.dump([m for m in mover if m["coin"] in ("MOVER", "MOVR")], open(f"{out}/04_mover.json", "w"), ensure_ascii=False, indent=1)
