"""БАЗАР-1 (16.12, задача владельца): система сама находит «психологические фазы» рынка по поведению участников и проверяет,
что было ПОСЛЕ похожих фаз в прошлом — без моих правил «если толпа сделала X». ТОЛПА-1 проверяла 17 моих формул (прошла одна
как кандидат); здесь формул нет: фазы ищет сам алгоритм, а проверка — честная, на закрытой части.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  Данные: Gate, 120 самых торгуемых перпов, 180 дней, часовые свечи + статистика контрактов (ОИ, ликвидации, доля счетов
  в лонге, крупные счета, тейкеры) + фандинг; время статистики выровнено по цене (align_offset из ТОЛПА-1 v2).
  Момент — каждый 4-й час (сделки не перекрываются по смыслу соседних часов). Поведение в момент — 12 чисел только из прошлого:
   цена за 24 ч и за 6 ч, оборот к своей неделе, ОИ за 24 ч, доля толпы в лонге (к своей неделе), крупные счета (к своей неделе),
   тейкеры покупка/продажа, ликвидации лонгов и шортов (к своей неделе), фандинг, место цены в диапазоне недели, расстояние до
   максимума 30 дн. Каждое — в устойчивую z-оценку (медиана и разброс — по части поиска), обрезка ±4.
  Фазы: k-средние, 12 фаз, на первых 60% времени (поиск). Название фазы — 3 самых сильных отклонения её центра, словами.
  Исход: ход монеты сверх средней монеты того же момента за 24 и 72 ч, от открытия следующего часа. Сделка в сторону знака
  среднего на поиске; издержки 0,4% + фандинг по ставке на входе.
  Перевес фазы: на поиске |t по дням| ≥ порога Бонферрони (247 проверок журнала + 24 здесь = 271 → t ≥ 3,73), сделка после
  издержек > 0, обе половины поиска того же знака; затем ОДИН раз — закрытые 40% (каждый момент → ближайшая фаза): сверх
  рынка того же знака с t ≥ 2 и сделка > 0 → «✅ фаза с направлением». Остальные фазы — «атлас»: описание, что обычно бывает
  дальше (размах, доля сильных ходов), без торговли.
"""
import json, math, os, time, collections
from statistics import NormalDist
import numpy as np
import job_crowd as JC

DAYS, WARM, NCOIN = 180, 35, 120
K, ITER, SEEDS = 12, 30, 5
HOR = (24, 72)
COST = 0.004
CUT = 0.6
N_TESTS = 247 + K * len(HOR)
THR = round(NormalDist().inv_cdf(1 - 0.025 / N_TESTS), 2)
FEAT = ["r24", "r6", "voln", "oi24", "lsr", "top", "taker", "liqL", "liqS", "fund", "pos7", "dd30"]
WORDS = {   # (если выше нормы, если ниже нормы)
    "r24": ("цена за сутки сильно выросла", "цена за сутки сильно упала"),
    "r6": ("рывок вверх за 6 ч", "провал за 6 ч"),
    "voln": ("оборот намного выше обычного", "оборот вялый"),
    "oi24": ("в монету набирают позиции (ОИ растёт)", "позиции закрывают (ОИ падает)"),
    "lsr": ("толпа в лонге больше обычного", "толпа ушла в шорт"),
    "top": ("крупные счета в лонге", "крупные счета в шорте"),
    "taker": ("покупают по рынку (жадность)", "продают по рынку (страх)"),
    "liqL": ("выносят лонги (ликвидации)", "лонги не ликвидируют"),
    "liqS": ("выносят шорты (ликвидации)", "шорты не ликвидируют"),
    "fund": ("лонги переплачивают фандинг", "шорты переплачивают фандинг"),
    "pos7": ("цена у верха недели", "цена у дна недели"),
    "dd30": ("у максимума месяца", "далеко под максимумом месяца"),
}
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s[:300]); print(s, flush=True)

def day(t): return int(t // 86400)

def tday(xs, ts):
    n = len(xs)
    if n < 5: return 0.0
    m = float(np.mean(xs)); g = collections.defaultdict(float)
    for x, t in zip(xs, ts): g[day(t)] += x - m
    se = math.sqrt(sum(v * v for v in g.values())) / n
    return round(m / se, 2) if se > 0 else 0.0

def feats(A, F, i):
    c = A["c"]
    hi7, lo7 = F["hi7"][i], F["lo7"][i]
    with np.errstate(invalid="ignore", divide="ignore"):
        v = [F["r24"][i], F["r6"][i], math.log(F["voln"][i]) if F["voln"][i] > 0 else np.nan, F["oi24"][i],
             F["lsr_pct"][i], F["top_pct"][i], math.log(A["tk"][i]) if A["tk"][i] > 0 else np.nan,
             math.log1p(F["liqLn"][i]) if np.isfinite(F["liqLn"][i]) else np.nan,
             math.log1p(F["liqSn"][i]) if np.isfinite(F["liqSn"][i]) else np.nan, F["fund"][i],
             (c[i] - lo7) / (hi7 - lo7) if hi7 > lo7 else np.nan, c[i] / F["hi30"][i] - 1 if F["hi30"][i] > 0 else np.nan]
    return np.array(v, float)

def kmeans(X, k, seed):
    rnd = np.random.default_rng(seed)
    C = X[rnd.choice(len(X), 1)]
    for _ in range(k - 1):                                    # k-means++
        d = np.min(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        C = np.vstack([C, X[rnd.choice(len(X), 1, p=d / d.sum())]])
    for _ in range(ITER):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        C = np.vstack([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
    inert = float(((X - C[lab]) ** 2).sum())
    return C, lab, inert

def assign(X, C):
    out = np.empty(len(X), int)
    for a in range(0, len(X), 20000):
        out[a:a + 20000] = np.argmin(((X[a:a + 20000, None, :] - C[None]) ** 2).sum(-1), axis=1)
    return out

def name(c):
    idx = np.argsort(-np.abs(c))[:3]
    return "; ".join(WORDS[FEAT[j]][0 if c[j] > 0 else 1] for j in idx if abs(c[j]) >= 0.5) or "обычное состояние, без перекосов"

def stats(rows, side):
    if not rows: return None
    ts = [r["t"] for r in rows]; ex = [side * r["ex"] for r in rows]; tr = [side * r["r"] - COST - side * r["f"] for r in rows]
    h = len(rows) // 2
    return {"n": len(rows), "сверх_рынка_%": round(100 * float(np.mean(ex)), 2), "t": tday(ex, ts),
            "сделка_после_издержек_%": round(100 * float(np.mean(tr)), 2), "в_плюсе_%": round(100 * float(np.mean([x > 0 for x in tr]))),
            "половины_сверх_%": [round(100 * float(np.mean(ex[:h])), 2) if h else None, round(100 * float(np.mean(ex[h:])), 2)],
            "размах_медиана_%": round(100 * float(np.median([abs(r["r"]) for r in rows])), 2),
            "ход_больше_10%_доля": round(float(np.mean([abs(r["r"]) >= 0.10 for r in rows])), 3)}

def main(out):
    os.makedirs(out, exist_ok=True); t_start = time.time()
    now = int(time.time()) // 3600 * 3600; t_first = now - DAYS * 86400; t0 = t_first - WARM * 86400
    tk = JC.get("tickers")
    coins = [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
             if x["contract"].endswith("_USDT") and x["contract"] != "BTC_USDT"][:NCOIN]
    rows, skipped = [], {}
    for c in coins:
        if time.time() - t_start > 4 * 3600: skipped[c] = "время"; continue
        try:
            cd = JC.fetch_candles(c, t0, now); stt = JC.fetch_stats(c, t0, now); fund = JC.fetch_funding(c, t0, now)
        except Exception as e:
            skipped[c] = str(e)[:60]; continue
        if len(cd) < 24 * 60 or len(stt) < 24 * 30: skipped[c] = f"свечей {len(cd)}, статистики {len(stt)}"; continue
        al = JC.align_offset(cd, stt)
        if not al or al[1] > 0.003: skipped[c] = f"время статистики не совместилось: {al}"; continue
        A, F = JC.build(cd, stt, fund, t0, now, al[0])
        T, o = A["t"], A["o"]
        for i in range(0, len(T) - max(HOR) - 2, 4):
            if T[i] < t_first: continue
            x = feats(A, F, i)
            if not np.isfinite(x).all(): continue
            r = {}
            for H in HOR:
                a, b = o[i + 1], o[i + 1 + H]
                if not (np.isfinite(a) and np.isfinite(b) and a > 0): break
                r[H] = b / a - 1
            if len(r) < len(HOR): continue
            fu = F["fund"][i] if np.isfinite(F["fund"][i]) else 0.0
            rows.append({"c": c, "t": int(T[i + 1]), "x": x, "r": r, "fund": float(fu)})
    log("монет:", len(coins) - len(skipped), "моментов:", len(rows), "пропущено:", len(skipped), f"{time.time() - t_start:.0f} с")
    if len(rows) < 5000:
        json.dump({"ошибка": "мало данных", "моментов": len(rows), "пропущены": skipped, "журнал": LOG},
                  open(os.path.join(out, "01_summary.json"), "w"), ensure_ascii=False, indent=1); return
    # рынок: средний ход всех монет того же момента
    mk = {H: collections.defaultdict(list) for H in HOR}
    for z in rows:
        for H in HOR: mk[H][z["t"]].append(z["r"][H])
    mkm = {H: {t: float(np.mean(v)) for t, v in mk[H].items()} for H in HOR}
    cut = t_first + int(DAYS * CUT) * 86400
    X = np.array([z["x"] for z in rows]); ts = np.array([z["t"] for z in rows]); se = ts < cut
    med = np.median(X[se], 0); iqr = np.subtract(*np.percentile(X[se], [75, 25], 0)); iqr[iqr == 0] = 1
    Z = np.clip((X - med) / (iqr / 1.349), -4, 4)
    best = None
    sub = np.flatnonzero(se)
    if len(sub) > 60000: sub = np.random.default_rng(0).choice(sub, 60000, replace=False)
    for sd in range(SEEDS):
        C, _, inert = kmeans(Z[sub], K, sd)
        if best is None or inert < best[1]: best = (C, inert)
    C = best[0]; lab = assign(Z, C)
    log("фазы найдены", f"{time.time() - t_start:.0f} с")
    phases = []
    for j in range(K):
        ph = {"фаза": j + 1, "что_происходит": name(C[j]), "центр": {FEAT[q]: round(float(C[j][q]), 2) for q in range(len(FEAT))},
              "доля_времени_%": round(100 * float((lab[se] == j).mean()), 1), "по_горизонтам": {}}
        for H in HOR:
            R = [{"t": rows[q]["t"], "r": rows[q]["r"][H], "ex": rows[q]["r"][H] - mkm[H][rows[q]["t"]], "f": rows[q]["fund"] * H / 8}
                 for q in np.flatnonzero(lab == j)]
            Rs = [z for z in R if z["t"] < cut]; Rc = [z for z in R if z["t"] >= cut]
            m = float(np.mean([z["ex"] for z in Rs])) if Rs else 0.0
            side = 1 if m > 0 else -1
            s = stats(Rs, side)
            ok = bool(s and abs(s["t"]) >= THR and s["сверх_рынка_%"] > 0 and s["сделка_после_издержек_%"] > 0
                      and all((v or 0) > 0 for v in s["половины_сверх_%"]))
            c_ = stats(Rc, side) if ok else None                 # закрытая часть — только для прошедших поиск, один раз
            okc = bool(c_ and c_["сверх_рынка_%"] > 0 and c_["t"] >= 2 and c_["сделка_после_издержек_%"] > 0)
            ph["по_горизонтам"][f"{H}ч"] = {
                "сторона": "лонг" if side > 0 else "шорт", "поиск": s, "закрытые": c_,
                "описание_закрытые": None,                       # (19.12) запечатано: закрытая часть у непрошедших не показывается
                "вердикт": ("✅ фаза с направлением" if okc else "❌ не подтвердилась на закрытых 40%" if ok else
                            "атлас: направления нет (только описание)")}
        phases.append(ph)
    res = {"порог_t": THR, "проверок_всего": N_TESTS, "моментов": len(rows), "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
           "монет": len(coins) - len(skipped), "фазы": phases, "пропущены": skipped, "секунд": round(time.time() - t_start), "журнал": LOG}
    res["итог"] = [f"фаза {p['фаза']} ({p['что_происходит']}), {h}: {v['сторона']} — {v['вердикт']}"
                   for p in phases for h, v in p["по_горизонтам"].items() if v["вердикт"].startswith(("✅", "❌"))] or ["ни одна фаза не дала направления"]
    json.dump(res, open(os.path.join(out, "01_summary.json"), "w"), ensure_ascii=False, indent=1)
    log("итог:", res["итог"])
