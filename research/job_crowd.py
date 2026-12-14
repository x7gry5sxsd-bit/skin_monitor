"""ТОЛПА-1 v2 (13.12, исправлено время contract_stats — см. align_offset): поведение толпы в ключевой точке цены → ход дальше. Формулы ПРЕДРЕГИСТРИРОВАНЫ 13.12 до данных
(пороги ниже не подбирались; перебора нет). Данные: Gate перпы (120 самых ликвидных сейчас — ошибка выжившего
записывается), 1 ч свечи, contract_stats (ОИ, ликвидации лонгов/шортов, доля счетов в лонге, тейкеры, крупные счета),
история фандинга, ~180 дней.

Вход — открытие следующего часа после закрытой свечи-сигнала (и вариант «на час позже» — защита от заглядывания вперёд
через время публикации contract_stats). Стоп задан заранее: 4 ч — 5%, 24 ч — 10%, 72 ч — 15% (проскальзывание 0,2%),
выход по времени. Издержки 0,4% на сделку + фактический фандинг за удержание. Пауза на монету × гипотезу × горизонт —
пока открыта сделка (сделки не перекрываются).

Подбор — первые 60% времени, проверка — последние 40% (формулы фиксированы, поэтому «подбор» — только проверка знака).
Сверх рынка: из итога сделки вычитается средний итог случайных сделок той же стороны и горизонта в тот же день
(контроль — случайные часы тех же монет). Значимость — t по дням (сделки одного дня зависимы) и бутстреп по дням.
Порог: 17 гипотез × 3 горизонта = 51 проверка → t ≥ 3,1 (≈ поправка на множественность)."""
import json, math, os, random, time
import numpy as np
import requests

GATE = "https://api.gateio.ws/api/v4/futures/usdt"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
DAYS, WARM, NCOIN = 180, 35, 120
COST, SLIP = 0.004, 0.002
HOR = (4, 24, 72)
SL = {4: 0.05, 24: 0.10, 72: 0.15}
T_PASS = 3.1
CUT = 0.6

HYP = {   # код: (название, сторона, механизм — что делает толпа)
    "К1":  ("капитуляция лонгов", 1, "ликвидации лонгов ×8 к неделе и ≥0,2% ОИ, свеча −3%, оборот ×2 — продают, лишь бы прекратить боль → отскок"),
    "К1з": ("капитуляция шортов (сквиз)", -1, "ликвидации шортов ×8 и ≥0,2% ОИ, свеча +3%, оборот ×2 — вынужденные покупки кончились → откат"),
    "Ф1":  ("FOMO на вершине", -1, "+15% за сутки, ОИ +20% за сутки, фандинг ≥0,03%, тейкеры-покупатели ×1,2 — догоняют выросшую цену с плечом"),
    "Ф2":  ("шорты платят и терпят", 1, "фандинг ≤ −0,05%, а цена за сутки не упала больше 2% — шорты платят, цена не идёт → сквиз"),
    "Л1":  ("отыгрыш: плечо снова после слива", -1, "за 3–24 ч до этого слив лонгов, ОИ уже +8% от дна, цена ниже доуровня на 3%+ — заходят крупнее → второй слив"),
    "Л1з": ("отыгрыш шортов после сквиза", 1, "за 3–24 ч сквиз шортов, ОИ +8% от дна, цена выше досквизового на 3%+ — шорты снова заходят → второй сквиз"),
    "У1":  ("безубыток толпы", -1, "цена впервые возвращается снизу к уровню массового входа (час максимального прироста ОИ за 14 дн), после которого падала на 15%+ — выходят «в ноль»"),
    "Я1":  ("пробой максимума месяца при толпе в лонге", -1, "закрытие выше максимума 30 дн, доля лонгов ≥90% своей недели — пробой «для толпы» не держится"),
    "Я2в": ("круглое число сверху", -1, "первое за неделю касание круглого уровня (1/2/5·10ⁿ) снизу после +5% за сутки, закрытие под ним"),
    "Я2н": ("круглое число снизу", 1, "первое за неделю касание круглого уровня сверху после −5% за сутки, закрытие над ним"),
    "С1в": ("охота за стопами шортов", -1, "прокол максимума суток с ликвидациями шортов ×3 к неделе и закрытие ниже — стопы сняли, разворот"),
    "С1н": ("охота за стопами лонгов", 1, "прокол минимума суток с ликвидациями лонгов ×3 и закрытие выше — стопы сняли, разворот"),
    "Т1":  ("толпа против крупных (лонг)", -1, "доля счетов в лонге ≥95% недели, а крупные счета ≤30% своей недели — рынок наказывает большинство"),
    "Т1з": ("толпа против крупных (шорт)", 1, "доля счетов в лонге ≤5% недели, крупные ≥70% — против большинства"),
    "Т2":  ("вся толпа в лонге", -1, "доля счетов в лонге ≥95% недели и лонгов вдвое больше шортов — закон подлости"),
    "Т2з": ("вся толпа в шорте", 1, "доля счетов в лонге ≤5% недели и лонг/шорт ≤ 0,8"),
    "П3з": ("шорты в ловушке (повтор ПС3з)", 1, "доля лонгов ≤10% недели, ОИ +5% за 6 ч, цена за 6 ч не падает — формула xpsy"),
}

# ───────────── данные Gate ─────────────
def get(path, **p):
    for k in range(4):
        try:
            r = S.get(f"{GATE}/{path}", params=p, timeout=25)
            if r.status_code == 200: return r.json()
        except Exception:
            pass
        time.sleep(1 + k)
    return []

def fetch_candles(c, t0, t1):
    out = {}; a = t0
    while a < t1:
        b = min(t1, a + 1900 * 3600)
        for x in get("candlesticks", contract=c, interval="1h", **{"from": a, "to": b}) or []:
            if isinstance(x, dict):
                out[int(x["t"])] = (float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0))
        a = b + 3600; time.sleep(0.1)
    return out

def fetch_stats(c, t0, t1):
    out = {}; a = t0
    while a < t1:
        b = min(t1, a + 900 * 3600)
        for x in get("contract_stats", contract=c, interval="1h", limit=1000, **{"from": a, "to": b}) or []:
            if isinstance(x, dict): out[int(x["time"])] = x
        a = b + 3600; time.sleep(0.1)
    return out

def fetch_funding(c, t0, t1):
    out = {}; a = t0
    while a < t1:
        b = min(t1, a + 60 * 86400)
        for x in get("funding_rate", contract=c, limit=1000, **{"from": a, "to": b}) or []:
            if isinstance(x, dict): out[int(x["t"])] = float(x["r"])
        a = b; time.sleep(0.1)
    return out

def align_offset(cd, stt):
    """Сдвиг времени строк contract_stats по цене: строка time=T описывает состояние в момент T+off, где off выбирается
    так, чтобы mark_price строки совпал с ценой закрытия свечи, закрывшейся в T+off. (13.12: первая версия считала off=0,
    а по всем 117 монетам mark совпал с закрытием на час позже — признаки «видели» следующий час → заглядывание вперёд.)"""
    best = None
    for off in (-3600, 0, 3600, 7200):
        errs = []
        for T, x in stt.items():
            cnd = cd.get(T + off - 3600); mk = fnum(x, "mark_price")
            if cnd and mk > 0 and cnd[3] > 0: errs.append(abs(mk / cnd[3] - 1))
        if len(errs) > 100:
            e = float(np.median(errs))
            if best is None or e < best[1]: best = (off, e)
    return best

# ───────────── признаки (всё — только по данным до конца свечи i) ─────────────
def fnum(x, k):
    try:
        v = x.get(k)
        return float(v) if v not in (None, "") else np.nan
    except (TypeError, ValueError):
        return np.nan

def roll_mean_prev(a, w):
    """Среднее a[i-w:i] (без текущего), NaN пропускаются."""
    v = np.where(np.isfinite(a), a, 0.0); n = np.isfinite(a).astype(float)
    cv = np.concatenate([[0.0], np.cumsum(v)]); cn = np.concatenate([[0.0], np.cumsum(n)])
    i = np.arange(len(a)); lo = np.maximum(0, i - w)
    s = cv[i] - cv[lo]; k = cn[i] - cn[lo]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(k >= w * 0.5, s / np.maximum(k, 1), np.nan)

def pct_prev(a, w):
    """Доля значений a[i-w:i] меньше a[i]."""
    out = np.full(len(a), np.nan)
    for i in range(w, len(a)):
        if not np.isfinite(a[i]): continue
        win = a[i - w:i]; win = win[np.isfinite(win)]
        if len(win) >= w // 2: out[i] = (win < a[i]).mean()
    return out

def roll_max_prev(a, w):
    out = np.full(len(a), np.nan)
    for i in range(w, len(a)):
        seg = a[i - w:i]
        if np.isfinite(seg).sum() >= w * 0.8: out[i] = np.nanmax(seg)
    return out

def roll_min_prev(a, w):
    return -roll_max_prev(-a, w)

def round_up(x):
    if not x > 0: return np.nan
    k = math.floor(math.log10(x))
    for m in (1, 2, 5, 10):
        r = m * 10 ** k
        if r > x * (1 + 1e-9): return r
    return 10 ** (k + 1)

def round_dn(x):
    if not x > 0: return np.nan
    k = math.floor(math.log10(x))
    for m in (10, 5, 2, 1):
        r = m * 10 ** k
        if r < x * (1 - 1e-9): return r
    return 5 * 10 ** (k - 1)

def build(cd, stt, fund, t0, t1, off=0):
    """Сетка часов t0…t1 → массивы. Свече i (закрытие в t[i]+3600) соответствует строка статистики, описывающая состояние
    в момент t[i]+3600: её time = t[i]+3600−off (off — из align_offset). Вариант «вход на час позже» — проверка устойчивости."""
    t = np.arange(t0, t1 + 1, 3600); N = len(t)
    A = {k: np.full(N, np.nan) for k in ("o", "h", "l", "c", "v", "oi", "liqL", "liqS", "lsr", "tk", "top", "mark")}
    for j, ts in enumerate(t):
        x = cd.get(int(ts))
        if x: A["o"][j], A["h"][j], A["l"][j], A["c"][j], A["v"][j] = x
        s = stt.get(int(ts) + 3600 - off)
        if s:
            A["oi"][j] = fnum(s, "open_interest_usd"); A["liqL"][j] = fnum(s, "long_liq_usd"); A["liqS"][j] = fnum(s, "short_liq_usd")
            A["lsr"][j] = fnum(s, "lsr_account"); A["tk"][j] = fnum(s, "lsr_taker"); A["top"][j] = fnum(s, "top_lsr_size")
            A["mark"][j] = fnum(s, "mark_price")
    for k in ("lsr", "tk", "top", "oi"):
        A[k] = np.where(A[k] > 0, A[k], np.nan)
    A["t"] = t
    fts = np.array(sorted(fund)); frs = np.array([fund[x] for x in fts]) if len(fts) else np.array([])
    A["fts"], A["frs"] = fts, frs
    fnow = np.full(N, np.nan)                                    # последний начисленный фандинг к концу свечи
    if len(fts):
        idx = np.searchsorted(fts, t + 3600, side="right") - 1
        ok = idx >= 0; fnow[ok] = frs[idx[ok]]
    c, o = A["c"], A["o"]
    def sh(a, k):
        b = np.full(N, np.nan); b[k:] = a[:-k]; return b
    with np.errstate(invalid="ignore", divide="ignore"):
        F = {"ret1": c / sh(c, 1) - 1, "r6": c / sh(c, 6) - 1, "r24": c / sh(c, 24) - 1,
             "voln": A["v"] / roll_mean_prev(A["v"], 168),
             "oi6": A["oi"] / sh(A["oi"], 6) - 1, "oi24": A["oi"] / sh(A["oi"], 24) - 1,
             "liqLn": A["liqL"] / np.maximum(roll_mean_prev(A["liqL"], 168), 1.0), "liqSn": A["liqS"] / np.maximum(roll_mean_prev(A["liqS"], 168), 1.0),
             "liqLoi": A["liqL"] / A["oi"], "liqSoi": A["liqS"] / A["oi"],
             "lsr_pct": pct_prev(A["lsr"], 169), "top_pct": pct_prev(A["top"], 169),
             "hi24": roll_max_prev(A["h"], 24), "lo24": roll_min_prev(A["l"], 24), "hi30": roll_max_prev(A["h"], 720),
             "hi7": roll_max_prev(A["h"], 168), "lo7": roll_min_prev(A["l"], 168), "fund": fnow}
    return A, F

def signals(A, F):
    """Булевы массивы по кодам (свеча i закрыта → сигнал). NaN в сравнении → False."""
    N = len(A["t"]); c, h, l = A["c"], A["h"], A["l"]
    g = lambda k: F[k]
    with np.errstate(invalid="ignore"):
        flushL = (g("liqLn") >= 8) & (g("liqLoi") >= 0.002)
        flushS = (g("liqSn") >= 8) & (g("liqSoi") >= 0.002)
        Sg = {
            "К1": flushL & (g("ret1") <= -0.03) & (g("voln") >= 2),
            "К1з": flushS & (g("ret1") >= 0.03) & (g("voln") >= 2),
            "Ф1": (g("r24") >= 0.15) & (g("oi24") >= 0.20) & (g("fund") >= 0.0003) & (A["tk"] >= 1.2),
            "Ф2": (g("fund") <= -0.0005) & (g("r24") >= -0.02),
            "Я1": (c > g("hi30")) & (g("lsr_pct") >= 0.9),
            "С1в": (h > g("hi24")) & (c < g("hi24")) & (g("liqSn") >= 3) & (A["liqS"] > 0),
            "С1н": (l < g("lo24")) & (c > g("lo24")) & (g("liqLn") >= 3) & (A["liqL"] > 0),
            "Т1": (g("lsr_pct") >= 0.95) & (g("top_pct") <= 0.3),
            "Т1з": (g("lsr_pct") <= 0.05) & (g("top_pct") >= 0.7),
            "Т2": (g("lsr_pct") >= 0.95) & (A["lsr"] >= 2.0),
            "Т2з": (g("lsr_pct") <= 0.05) & (A["lsr"] <= 0.8),
            "П3з": (g("lsr_pct") <= 0.1) & (g("oi6") >= 0.05) & (g("r6") >= -0.005),
        }
    L1 = np.zeros(N, bool); L1z = np.zeros(N, bool); U1 = np.zeros(N, bool); R2v = np.zeros(N, bool); R2n = np.zeros(N, bool)
    fL = np.flatnonzero(flushL); fS = np.flatnonzero(flushS)
    oi = A["oi"]
    for i in range(24, N):
        if not np.isfinite(c[i]): continue
        # Л1 / Л1з: слив/сквиз 3–24 ч назад, ОИ отстроился ≥8% от минимума после него, цена всё ещё за доуровнем
        for fl, arr, sgn in ((fL, L1, -1), (fS, L1z, 1)):
            js = fl[(fl >= i - 24) & (fl <= i - 3)]
            if len(js):
                j = int(js[0])
                if j < 1: continue
                seg = oi[j:i + 1]
                if np.isfinite(seg).sum() >= 3 and np.isfinite(oi[i]) and np.isfinite(c[j - 1]):
                    if oi[i] / np.nanmin(seg) - 1 >= 0.08:
                        if (sgn < 0 and c[i] <= c[j - 1] * 0.97) or (sgn > 0 and c[i] >= c[j - 1] * 1.03):
                            arr[i] = True
        # У1: уровень массового входа — час максимального прироста ОИ за [i−336, i−24]
        if i >= 337 and np.isfinite(c[i - 1]):
            d_oi = oi[i - 336:i - 24] - oi[i - 337:i - 25]
            if np.isfinite(d_oi).sum() > 200:
                m = i - 336 + int(np.nanargmax(d_oi))
                Lv = c[m]
                if np.isfinite(Lv) and np.nanmin(l[m:i]) <= Lv * 0.85 and c[i] >= Lv * 0.98 and c[i - 1] < Lv * 0.98:
                    U1[i] = True
        # Я2: круглые числа, первое касание за неделю
        if i >= 169 and np.isfinite(c[i - 1]):
            ru, rd = round_up(c[i - 1]), round_dn(c[i - 1])
            if h[i] >= ru and c[i] < ru and np.nanmax(h[i - 168:i]) < ru and F["r24"][i] >= 0.05: R2v[i] = True
            if l[i] <= rd and c[i] > rd and np.nanmin(l[i - 168:i]) > rd and F["r24"][i] <= -0.05: R2n[i] = True
    Sg.update({"Л1": L1, "Л1з": L1z, "У1": U1, "Я2в": R2v, "Я2н": R2n})
    return Sg

# ───────────── сделка со стопом ─────────────
def trade(A, i0, side, H):
    """Вход по открытию бара i0, стоп SL[H] по high/low, иначе выход по открытию бара i0+H. → (итог, время выхода, стоп?)"""
    N = len(A["t"])
    if i0 + H >= N: return None
    o, h, l = A["o"], A["h"], A["l"]
    if not (np.isfinite(o[i0:i0 + H + 1]).all() and np.isfinite(h[i0:i0 + H]).all() and np.isfinite(l[i0:i0 + H]).all()): return None
    e = o[i0]; sl = SL[H]
    if not e > 0: return None
    hit = np.flatnonzero(l[i0:i0 + H] <= e * (1 - sl)) if side > 0 else np.flatnonzero(h[i0:i0 + H] >= e * (1 + sl))
    if len(hit):
        k = i0 + int(hit[0]); x = e * (1 - sl) * (1 - SLIP) if side > 0 else e * (1 + sl) * (1 + SLIP)
        tx = A["t"][k] + 3600; stop = True
    else:
        x = o[i0 + H]; tx = A["t"][i0 + H]; stop = False
    te = A["t"][i0]
    fsum = 0.0
    if len(A["fts"]):
        a, b = np.searchsorted(A["fts"], te, side="right"), np.searchsorted(A["fts"], tx, side="right")
        fsum = float(A["frs"][a:b].sum())
    r = side * (x / e - 1) - COST - side * fsum
    return float(r), int(tx), stop

# ───────────── статистика ─────────────
def day(t): return int(t // 86400)

def summarize(tr, key="x"):
    """tr: [{r, x, t, tx, stop}] → число, % в плюсе, ср плюс/минус, просадка, t по дням, бутстреп по дням."""
    if len(tr) < 5: return None
    rs = np.array([z["r"] for z in tr]); xs = np.array([z[key] for z in tr])
    n = len(tr); m = xs.mean()
    days = {}
    for z in tr: days.setdefault(day(z["t"]), []).append(z[key])
    g = np.array([sum(v) - m * len(v) for v in days.values()])
    se = math.sqrt((g ** 2).sum()) / n if n else 0
    tcl = m / se if se > 0 else 0.0
    dk = list(days.values()); rnd = random.Random(7); boot = []
    for _ in range(1000):
        smp = [dk[rnd.randrange(len(dk))] for _ in dk]
        tot = sum(sum(v) for v in smp); cnt = sum(len(v) for v in smp)
        boot.append(tot / cnt)
    boot.sort()
    eq = np.cumsum([z["r"] for z in sorted(tr, key=lambda z: z["tx"])])
    dd = float(np.max(np.maximum.accumulate(np.concatenate([[0], eq])) - np.concatenate([[0], eq])))
    win = rs[rs > 0]; los = rs[rs <= 0]
    dsum = {}
    for z in tr: dsum[day(z["tx"])] = dsum.get(day(z["tx"]), 0) + z["r"]
    return {"n": n, "дней": len(days), "в_плюсе_%": round(100 * len(win) / n), "ср_%": round(100 * rs.mean(), 2),
            "ср_плюс_%": round(100 * win.mean(), 2) if len(win) else None, "ср_минус_%": round(100 * los.mean(), 2) if len(los) else None,
            "стопов_%": round(100 * sum(z["stop"] for z in tr) / n), "сверх_рынка_%": round(100 * m, 2), "t_дни": round(tcl, 2),
            "ДИ95_сверх_%": [round(100 * boot[25], 2), round(100 * boot[974], 2)], "уверенность_%": round(100 * sum(b > 0 for b in boot) / len(boot)),
            "просадка_позиций": round(dd, 2), "профит_фактор": round(float(win.sum() / -los.sum()), 2) if len(los) and los.sum() < 0 else None,
            "дней_в_плюсе_%": round(100 * sum(v > 0 for v in dsum.values()) / len(dsum))}

def main(out):
    os.makedirs(out, exist_ok=True); t_start = time.time()
    now = int(time.time()) // 3600 * 3600; t_first = now - DAYS * 86400; t0 = t_first - WARM * 86400
    tk = get("tickers")
    coins = [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
             if x["contract"].endswith("_USDT") and x["contract"] != "BTC_USDT"][:NCOIN]
    ev = []; ctrl = []; diag = {"монеты": [], "пропущены": {}, "поля_статистики": None, "сдвиг_mark": []}
    rnd = random.Random(11)
    for c in coins:
        if time.time() - t_start > 4.5 * 3600: diag["пропущены"][c] = "время"; continue
        cd = fetch_candles(c, t0, now); stt = fetch_stats(c, t0, now); fund = fetch_funding(c, t0, now)
        if len(cd) < 24 * 60 or len(stt) < 24 * 30: diag["пропущены"][c] = f"свечей {len(cd)}, статистики {len(stt)}"; continue
        if diag["поля_статистики"] is None: diag["поля_статистики"] = sorted(next(iter(stt.values())).keys())
        al = align_offset(cd, stt)
        if not al or al[1] > 0.003: diag["пропущены"][c] = f"не удалось совместить статистику со свечами: {al}"; continue
        diag.setdefault("сдвиги", {})[c] = al
        A, F = build(cd, stt, fund, t0, now, al[0])
        ok = np.isfinite(A["mark"]) & np.isfinite(A["o"]) & np.isfinite(A["c"])
        if ok.sum() > 100:        # с чем совпадает mark_price строки «конец свечи»: с закрытием свечи (норма) или позже
            diag["сдвиг_mark"].append([float(np.median(np.abs(A["mark"][ok] / A["c"][ok] - 1))),
                                       float(np.median(np.abs(A["mark"][ok][:-1] / A["c"][ok][1:] - 1)))])
        Sg = signals(A, F)
        diag["монеты"].append({"c": c, "свечей": len(cd), "статистики": len(stt), "фандинга": len(fund),
                               "сигналов": {k: int(v[A["t"] >= t_first].sum()) for k, v in Sg.items()}})
        for code, arr in Sg.items():
            side = HYP[code][1]
            for H in HOR:
                for lag in (0, 1):
                    busy = -1
                    for i in np.flatnonzero(arr):
                        if A["t"][i] < t_first or i <= busy: continue
                        res = trade(A, i + 1 + lag, side, H)
                        if not res: continue
                        busy = i + lag + H
                        ev.append({"code": code, "c": c, "H": H, "lag": lag, "side": side, "t": int(A["t"][i + 1 + lag]),
                                   "r": res[0], "tx": res[1], "stop": res[2]})
        for i in range(len(A["t"]) - 1):                         # контроль: случайные часы, обе стороны
            if A["t"][i] < t_first or rnd.random() > 0.03: continue
            for H in HOR:
                for side in (1, -1):
                    res = trade(A, i + 1, side, H)
                    if res: ctrl.append({"c": c, "H": H, "side": side, "t": int(A["t"][i + 1]), "r": res[0], "tx": res[1], "stop": res[2]})
    # сверх рынка: минус средний итог контроля той же стороны и горизонта в тот же день
    cm = {}
    for z in ctrl: cm.setdefault((z["side"], z["H"], day(z["t"])), []).append(z["r"])
    cut = t_first + int(DAYS * CUT) * 86400
    tot = {}
    for z in ctrl: tot.setdefault((z["side"], z["H"], z["t"] >= cut), []).append(z["r"])
    def base(side, H, t):
        v = cm.get((side, H, day(t)))
        return float(np.mean(v)) if v and len(v) >= 10 else float(np.mean(tot[(side, H, t >= cut)]))
    for z in ev + ctrl: z["x"] = z["r"] - base(z["side"], z["H"], z["t"])
    summ = {}; ladder = {}; too_good = []
    for code in HYP:
        name, side, story = HYP[code]
        for H in HOR:
            g0 = [z for z in ev if z["code"] == code and z["H"] == H and z["lag"] == 0]
            g1 = [z for z in ev if z["code"] == code and z["H"] == H and z["lag"] == 1]
            fit = [z for z in g0 if z["t"] < cut]; chk = [z for z in g0 if z["t"] >= cut]
            mid = cut + (now - cut) // 2
            ch1 = [z for z in chk if z["t"] < mid]; ch2 = [z for z in chk if z["t"] >= mid]
            cc = [z for z in ctrl if z["side"] == side and z["H"] == H and z["t"] >= cut]
            row = {"подбор": summarize(fit), "проверка": summarize(chk), "проверка_1я_половина": summarize(ch1),
                   "проверка_2я_половина": summarize(ch2), "проверка_вход_на_час_позже": summarize([z for z in g1 if z["t"] >= cut]),
                   "контроль_проверка_сырой": summarize(cc, "r")}
            p, f, l1 = row["проверка"], row["подбор"], row["проверка_вход_на_час_позже"]
            h1, h2 = row["проверка_1я_половина"], row["проверка_2я_половина"]
            signs = bool(p and f and l1 and h1 and h2 and f["сверх_рынка_%"] > 0 and p["ср_%"] > 0 and l1["сверх_рынка_%"] > 0
                         and h1["сверх_рынка_%"] > 0 and h2["сверх_рынка_%"] > 0)
            if p and p["n"] >= 30 and p["сверх_рынка_%"] > 0 and p["t_дни"] >= T_PASS and signs:
                lvl = "алерты" if p["n"] >= 100 else "бумага"
            elif p and p["n"] >= 15 and p["сверх_рынка_%"] > 0 and p["t_дни"] >= 2.0 and signs:
                lvl = "бумага (кандидат: сигнал есть, доказательства мало)"
            else:
                lvl = "отброшена"
            if p and p["n"] >= 15 and (p["в_плюсе_%"] >= 75 or p["ср_%"] >= 5 or (p["профит_фактор"] or 0) >= 3):
                too_good.append(f"{code} {H}ч")
            row["ступень"] = lvl
            summ[f"{code} {name} ({'лонг' if side > 0 else 'шорт'}) {H}ч"] = row
            ladder[f"{code} {H}ч"] = lvl
    # портфель прошедших: дни в плюсе на проверке
    keep = {k for k, v in ladder.items() if v in ("алерты", "бумага")}
    port = [z for z in ev if z["lag"] == 0 and z["t"] >= cut and f"{z['code']} {z['H']}ч" in keep]
    json.dump({"монет": len(diag["монеты"]), "дней": DAYS, "граница_подбор_проверка": time.strftime("%Y-%m-%d", time.gmtime(cut)),
               "сделок": len(ev), "контроль": len(ctrl), "порог_t": T_PASS, "ступени": ladder,
               "прошли": sorted(keep), "слишком_хорошо_проверить": too_good,
               "портфель_прошедших_проверка": summarize(port), "итог": summ, "гипотезы": {k: list(v) for k, v in HYP.items()},
               "стопы_%": {h: SL[h] * 100 for h in HOR}, "издержки_%": COST * 100, "сек": int(time.time() - t_start),
               "ограничения": "только перпы Gate, торгуемые сейчас (ошибка выжившего: лонги на истории выглядят лучше); "
                              "новостные паттерны здесь не проверяются; Корея и модули сервера — только на сервере"},
              open(f"{out}/01_summary.json", "w"), ensure_ascii=False, indent=1)
    json.dump(diag, open(f"{out}/00_diag.json", "w"), ensure_ascii=False, indent=1)
    with open(f"{out}/02_trades.jsonl", "w") as fo:
        for z in ev:
            if z["lag"] == 0: fo.write(json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in z.items()}, ensure_ascii=False) + "\n")
