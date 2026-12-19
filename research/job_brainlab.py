"""ЛАБОРАТОРИЯ МОЗГА (19.12.2026, задачи владельца А и Б). Помощники для job_brain.py v2. Ничего не торгует.

Правила (записаны до работы):
  Метрики на час t (только данные ДО t; строка contract_stats Gate с time=T описывает час [T, T+1) — берём строки с time ≤ t−1 ч):
    график: оборот_3ч_к_суткам, сжатие_12ч_к_48ч, до_макс_7дн_%, до_мин_7дн_%, ход_6ч_%, ход_24ч_%; рынок: BTC_6ч_%;
    толпа: счета_лонг_шорт, крупные_лонг_шорт, тейкеры_покупка_продажа; деньги: ОИ_8ч_%, ликв_лонг_4ч_к_ОИ_%, ликв_шорт_4ч_к_ОИ_%,
    фандинг_% (последняя ставка Gate ≤ t); киты: HL_лучшие_нетто_млн, HL_худшие_нетто_млн (снимки бота xfwd, ближайший ≤ t).
    Нет на момент t (честно): новости и соцсети, стакан, сектор — в слепой проверке не используются.
  Итог часа t: ход за 24 ч (закрытие t+24 ч к закрытию t−1), макс. рост и макс. падение за 24 ч.
  Сильное движение — как в разборе: ≥ max(6%, 2,5 × обычный суточный ход монеты).

  А. Базовая частота и реестр признаков.
    Флаги для базовой частоты разбора: оборот>2, оборот<0,7, сжатие<0,4, до_макс<5%, до_мин<5%, BTC_6ч>+2%, BTC_6ч<−2%,
    ход_24ч>+5%, ход_24ч<−5%. Для каждого сильного движения — его набор флагов; база — все монеты-часы окна −48…−24 ч
    с тем же набором: сколько раз и в скольких пришло сильное движение в ту же сторону.
    Реестр: признак = 1–3 условия «метрика >|< порог» + сторона (вверх/вниз). Источник — предложения Opus из разбора и из
    «случай — контроль». Каждый день: окно −48…−24 ч, все монеты; срабатывание — первый час на монету в окне; доход — сторона ×
    ход за 24 ч − 0,2%; контроль — среднее по всем монетам-часам окна (та же сторона). Копится по дням.
    Предложить владельцу как новый тип точки: ≥ 30 дней со срабатываниями, разница «признак − контроль» > 0 в обеих половинах дней,
    средний доход после 0,2% > 0, t по дням ≥ Φ⁻¹(1 − 0,025/N), N — число признаков в реестре. Одиночные условия на метриках графика
    (оборот, сжатие, до_макс/мин, ход) не предлагаются — провалены в журнале (B2, G1, G2, B4, L2, ENTRY-1).
  Б. «Случай — контроль» вслепую.
    Для каждого сильного движения — 4 двойника: монеты в тот же час с ближайшими метриками графика (оборот, сжатие, до_макс,
    до_мин, ход_24ч), у которых за 24 ч НЕ было сильного движения в ту же сторону. Группа из 5 без отметки, порядок случайный.
    Шаг 1 (вслепую): Opus по всем метрикам на час начала выбирает, какая монета сделает сильное движение (сторона дана). Случайно — 20%.
    Шаг 2 (после ответа): Opus видит победителя и называет отличия — только в виде условий на метриках (идут в реестр) или
    «отличия не нашлось». Счёт угадываний копится.
  Раз в неделю (воскресенье после 09:00): 3 строки — какие признаки копятся и их счёт, как часто слепой Opus угадывает, что предлагаю.
"""
import json, math, random, time, collections
from statistics import NormalDist
import numpy as np
import mapkit as K
import job_snap as SN

METRICS = ["оборот_3ч_к_суткам", "сжатие_12ч_к_48ч", "до_макс_7дн_%", "до_мин_7дн_%", "ход_6ч_%", "ход_24ч_%", "BTC_6ч_%",
           "счета_лонг_шорт", "крупные_лонг_шорт", "тейкеры_покупка_продажа", "ОИ_8ч_%", "ликв_лонг_4ч_к_ОИ_%", "ликв_шорт_4ч_к_ОИ_%",
           "фандинг_%", "HL_лучшие_нетто_млн", "HL_худшие_нетто_млн"]
CHART = {"оборот_3ч_к_суткам", "сжатие_12ч_к_48ч", "до_макс_7дн_%", "до_мин_7дн_%", "ход_6ч_%", "ход_24ч_%"}
FLAGS = {"оборот>2": ("оборот_3ч_к_суткам", ">", 2), "оборот<0,7": ("оборот_3ч_к_суткам", "<", 0.7), "сжатие<0,4": ("сжатие_12ч_к_48ч", "<", 0.4),
         "до_макс<5%": ("до_макс_7дн_%", "<", 5), "до_мин<5%": ("до_мин_7дн_%", "<", 5), "BTC_6ч>+2%": ("BTC_6ч_%", ">", 2),
         "BTC_6ч<−2%": ("BTC_6ч_%", "<", -2), "ход_24ч>+5%": ("ход_24ч_%", ">", 5), "ход_24ч<−5%": ("ход_24ч_%", "<", -5)}
FAILED_TXT = ("Провалено в журнале (не предлагать): сжатие волатильности (G1), накопление — оборот ×3 при плоской цене (G2), «начало "
              "разгона» и 11 признаков на входе — оборот, сила часа, пробой 30-дн. максимума, рост 24/72 ч, BTC за 4 ч (B1, B2: AUC 0,47–0,51), "
              "пробой 30-дн. максимума (B4), пробой 7-дн. максимума в росте (L2), 10 форм входа включая сжатие и ложный пробой (ENTRY-1), "
              "толпа: вся толпа в лонге/шорте, толпа против крупных, фандинг-крайности, капитуляция по ликвидациям (ТОЛПА-1, ТОЛПА-2), "
              "у дна/у вершины недели, моментум и разворот по дням (D-серия), компас, утечка перед анонсами Binance (E7).")
COST = 0.002

def f(x):
    try: return float(x)
    except Exception: return float("nan")

# ───────────── метрики по монете ─────────────
def coin_series(c, now, btc, hl):
    cs = [x for x in SN.candles(c, "1h", 260) if x[0] + 3600 <= now]
    if len(cs) < 200: return None
    T = np.array([x[0] for x in cs]); O = np.array([x[1] for x in cs], float); H = np.array([x[2] for x in cs], float)
    L = np.array([x[3] for x in cs], float); C = np.array([x[4] for x in cs], float); V = np.array([x[5] for x in cs], float)
    st = sorted([x for x in SN.stats(c, "1h", 100) if isinstance(x, dict)], key=lambda x: int(x.get("time") or 0))
    stt = [int(x.get("time") or 0) for x in st]
    fu = K.get(f"{K.GATE}/futures/usdt/funding_rate", {"contract": c, "limit": 30}) or []
    fu = sorted([(int(x["t"]), f(x["r"])) for x in fu if isinstance(x, dict) and "t" in x])
    lr = np.diff(np.log(C)); sd24 = float(np.std(lr[-200:])) * math.sqrt(24) * 100
    return {"c": c, "T": T, "O": O, "H": H, "L": L, "C": C, "V": V, "st": st, "stt": stt, "fu": fu, "sd24": sd24, "btc": btc, "hl": hl}

def metrics_at(S, i):
    """Метрики на начало часа i (данные до него)."""
    T, H, L, C, V = S["T"], S["H"], S["L"], S["C"], S["V"]
    if i < 170: return None
    t = int(T[i]); m = {}
    m["оборот_3ч_к_суткам"] = float(V[i - 3:i].mean() / max(1e-9, V[i - 24:i].mean()))
    m["сжатие_12ч_к_48ч"] = float((H[i - 12:i].max() - L[i - 12:i].min()) / max(1e-12, H[i - 48:i].max() - L[i - 48:i].min()))
    m["до_макс_7дн_%"] = float((H[i - 168:i].max() / C[i - 1] - 1) * 100); m["до_мин_7дн_%"] = float((1 - L[i - 168:i].min() / C[i - 1]) * 100)
    m["ход_6ч_%"] = float((C[i - 1] / C[i - 7] - 1) * 100); m["ход_24ч_%"] = float((C[i - 1] / C[i - 25] - 1) * 100)
    b = S["btc"]; m["BTC_6ч_%"] = float((b[t - 3600] / b[t - 7 * 3600] - 1) * 100) if (t - 3600 in b and t - 7 * 3600 in b) else float("nan")
    k = int(np.searchsorted(S["stt"], t - 3600, "right")) - 1
    if k >= 8:
        a, a8 = S["st"][k], S["st"][k - 8]; oi = f(a.get("open_interest_usd"))
        m["счета_лонг_шорт"] = f(a.get("lsr_account")); m["крупные_лонг_шорт"] = f(a.get("top_lsr_size")); m["тейкеры_покупка_продажа"] = f(a.get("lsr_taker"))
        m["ОИ_8ч_%"] = (oi / f(a8.get("open_interest_usd")) - 1) * 100 if f(a8.get("open_interest_usd")) > 0 else float("nan")
        ll = sum(f(x.get("long_liq_usd")) for x in S["st"][k - 3:k + 1]); sl = sum(f(x.get("short_liq_usd")) for x in S["st"][k - 3:k + 1])
        m["ликв_лонг_4ч_к_ОИ_%"] = 100 * ll / oi if oi > 0 else float("nan"); m["ликв_шорт_4ч_к_ОИ_%"] = 100 * sl / oi if oi > 0 else float("nan")
    fu = [r for tt, r in S["fu"] if tt <= t]
    m["фандинг_%"] = fu[-1] * 100 if fu else float("nan")
    snap = None
    for tt, d in S["hl"]:
        if tt <= t: snap = d
    coin = S["c"][:-5].upper()
    if snap:
        g = ((snap.get("good") or {}).get("монеты") or {}).get(coin) or {}; bd = ((snap.get("bad") or {}).get("монеты") or {}).get(coin) or {}
        m["HL_лучшие_нетто_млн"] = f(g.get("нетто_$", 0)) / 1e6; m["HL_худшие_нетто_млн"] = f(bd.get("нетто_$", 0)) / 1e6
    return {k: round(v, 3) for k, v in m.items() if isinstance(v, float) and math.isfinite(v)}

def outcome(S, i):
    """Итог 24 ч после начала часа i: ход, макс. рост, макс. падение (%), было ли сильное движение вверх/вниз."""
    T, H, L, C = S["T"], S["H"], S["L"], S["C"]
    j = i + 24
    if j > len(C): return None
    base = C[i - 1]; up = (H[i:j].max() / base - 1) * 100; dn = (1 - L[i:j].min() / base) * 100; thr = max(6.0, 2.5 * S["sd24"])
    return {"ход_%": float((C[j - 1] / base - 1) * 100), "вверх": bool(up >= thr), "вниз": bool(dn >= thr)}

def load_all(coins, now, bot):
    bb = SN.candles("BTC_USDT", "1h", 260); btc = {x[0]: x[4] for x in bb}
    hl = []
    try:
        d = bot("/fwd/export", kind="hl", since=now - 3 * 86400, limit=100) or {}
        hl = sorted((int(r["t"]), r["d"]) for r in d.get("rows") or [])
    except Exception:
        pass
    out = {}
    for c in coins:
        try:
            S = coin_series(c, now, btc, hl)
            if S: out[c] = S
        except Exception as e:
            K.log("лаборатория мозга", c, str(e)[:60])
    return out

# ───────────── А. базовая частота и реестр ─────────────
def holds(m, cond):
    k, op, thr = cond; v = m.get(k)
    return v is not None and (v > thr if op == ">" else v < thr)

def flagset(m): return tuple(sorted(n for n, cnd in FLAGS.items() if holds(m, cnd)))

def window(ALL, now, a_h=48, b_h=24):
    """Монеты-часы окна [now−a, now−b): (монета, i, метрики, итог)."""
    out = []
    for c, S in ALL.items():
        T = S["T"]
        for i in range(int(np.searchsorted(T, now - a_h * 3600)), int(np.searchsorted(T, now - b_h * 3600))):
            m = metrics_at(S, i); o = outcome(S, i)
            if m and o: out.append((c, i, m, o))
    return out

def base_rate(W, fs, side):
    hits = [o for c, i, m, o in W if all(n in flagset(m) for n in fs)] if fs else []
    if not hits: return {"раз": 0}
    k = sum(o["вверх" if side > 0 else "вниз"] for o in hits)
    allk = sum(o["вверх" if side > 0 else "вниз"] for c, i, m, o in W)
    return {"раз": len(hits), "движение_пришло": k, "доля_%": round(100 * k / len(hits), 1), "у_всех_монет_%": round(100 * allk / max(1, len(W)), 1)}

def norm_feature(x):
    """Предложение Opus → признак реестра или None (если не по метрикам или провалено в журнале)."""
    try:
        conds = []
        for cnd in (x.get("условия") or [])[:3]:
            k, op, thr = str(cnd.get("метрика")), str(cnd.get("условие")), float(cnd.get("порог"))
            if k not in METRICS or op not in (">", "<"): return None
            conds.append((k, op, round(thr, 2)))
        side = 1 if str(x.get("сторона", "")).startswith("вверх") else -1 if str(x.get("сторона", "")).startswith("вниз") else 0
        if not conds or not side: return None
        if len(conds) == 1 and conds[0][0] in CHART: return None                # провалено (B2/G1/G2/B4/L2/ENTRY-1)
        key = ("+" if side > 0 else "−") + " & ".join(f"{k}{op}{thr}" for k, op, thr in sorted(conds))
        return {"ключ": key, "условия": conds, "сторона": side, "почему": str(x.get("почему", ""))[:200]}
    except Exception:
        return None

def registry_add(reg, props, src, now):
    n = 0
    for x in props or []:
        F = norm_feature(x)
        if F and F["ключ"] not in reg:
            reg[F["ключ"]] = {**F, "источник": src, "с": now, "дни": {}}; n += 1
    return n

def registry_day(reg, W, day):
    if not W: return
    for side in (1, -1):
        ctrl = float(np.mean([side * o["ход_%"] / 100 for c, i, m, o in W])) - COST
        for key, F in reg.items():
            if F["сторона"] != side or day in F["дни"]: continue
            seen, R = set(), []
            for c, i, m, o in W:
                if c in seen or not all(holds(m, cd) for cd in F["условия"]): continue
                seen.add(c); R.append(side * o["ход_%"] / 100 - COST)
            F["дни"][day] = {"n": len(R), "доход": round(float(np.mean(R)), 5) if R else None, "контроль": round(ctrl, 5)}

def registry_score(reg):
    N = max(1, len(reg)); thr = NormalDist().inv_cdf(1 - 0.025 / N); out = []
    for key, F in reg.items():
        d = [v for k, v in sorted(F["дни"].items()) if v.get("n")]
        if not d: out.append({"ключ": key, "дней": 0}); continue
        diff = np.array([v["доход"] - v["контроль"] for v in d]); ret = np.array([v["доход"] for v in d]); h = len(d) // 2
        t = float(diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff)))) if len(diff) > 2 and diff.std() > 0 else 0.0
        ok = len(d) >= 30 and diff[:h].mean() > 0 and diff[h:].mean() > 0 and ret.mean() > 0 and t >= thr
        out.append({"ключ": key, "дней": len(d), "срабатываний": int(sum(v["n"] for v in d)), "сверх_контроля_%": round(100 * float(diff.mean()), 3),
                    "доход_%": round(100 * float(ret.mean()), 3), "t": round(t, 2), "порог_t": round(thr, 2), "предложить": bool(ok)})
    return sorted(out, key=lambda r: -(r.get("t") or 0))

# ───────────── Б. «случай — контроль» вслепую ─────────────
TW = ["оборот_3ч_к_суткам", "сжатие_12ч_к_48ч", "до_макс_7дн_%", "до_мин_7дн_%", "ход_24ч_%"]

def twins(ALL, mv, k=4):
    S = ALL.get(mv["c"])
    if not S: return None
    i = int(np.searchsorted(S["T"], mv["начало"]))
    m0 = metrics_at(S, i)
    if not m0: return None
    cand = []
    for c, Q in ALL.items():
        if c == mv["c"]: continue
        j = int(np.searchsorted(Q["T"], mv["начало"]))
        if j >= len(Q["T"]) or Q["T"][j] != mv["начало"]: continue
        m = metrics_at(Q, j); o = outcome(Q, j) or {}
        if not m or o.get("вверх" if mv["side"] > 0 else "вниз"): continue
        cand.append((c, m))
    if len(cand) < k: return None
    X = np.array([[m.get(q, 0) for q in TW] for c, m in cand], float); x0 = np.array([m0.get(q, 0) for q in TW], float)
    sd = np.nanstd(np.vstack([X, x0]), 0) + 1e-9; D = np.sqrt(np.nansum(((X - x0) / sd) ** 2, 1))
    return [(mv["c"], m0)] + [cand[q] for q in np.argsort(D)[:k]]

def case_control(ALL, moves, ask, jparse, now):
    groups = []
    for mv in moves:
        g = twins(ALL, mv)
        if not g: continue
        order = g[:]; random.Random(f"{mv['c']}{mv['начало']}").shuffle(order)
        labels = "ABCDE"[:len(order)]
        groups.append({"движение": mv, "состав": [(labels[q], c, m) for q, (c, m) in enumerate(order)],
                       "ответ": labels[[c for c, m in order].index(mv["c"])]})
    if not groups: return {"t": now, "групп": 0}
    def tab(G, reveal=False):
        mv = G["движение"]; side = "ВВЕРХ" if mv["side"] > 0 else "ВНИЗ"
        s = f"Группа {groups.index(G) + 1}: время {time.strftime('%d.%m %H:00', time.gmtime(mv['начало'] + 3 * 3600))} Мск, одна из монет сделает сильное движение {side} за 24 ч.\n"
        for lab, c, m in G["состав"]:
            s += f"  {lab}{' (' + c[:-5] + ')' if reveal else ''}: {json.dumps(m, ensure_ascii=False)}\n"
        if reveal: s += f"  ПОШЛА: {G['ответ']} ({mv['c'][:-5]}, {mv['размер_%']}%)\n"
        return s
    sys1 = ("Ты — эксперт по рынку. В каждой группе монеты похожи по графику; одна из них в ближайшие 24 ч сделает сильное движение в "
            "указанную сторону. По метрикам на час начала (толпа, деньги, фандинг, киты, график — описание метрик ниже) выбери, какая "
            "именно, и одной строкой — чем выделяется. Названия монет скрыты. Ответ — ТОЛЬКО JSON без двойных кавычек внутри текста.")
    legend = "Метрики: " + ", ".join(METRICS) + ". Строка толпы Gate — за прошлый закрытый час; HL — нетто-позиции лучших/худших кошельков Hyperliquid, млн $."
    u1 = legend + "\n\n" + "\n".join(tab(G) for G in groups) + "\nОтвет JSON: {\"выбор\": [{\"группа\": 1, \"монета\": \"A\", \"чем\": \"…\", \"уверенность\": 0–100}, …]}"
    a1, m1 = ask(["opus", "sonnet"], sys1, u1); j1 = jparse(a1) if a1 else None
    picks = {int(x.get("группа", 0)): str(x.get("монета", "")).strip()[:1].upper() for x in (j1 or {}).get("выбор") or [] if isinstance(x, dict)}
    for q, G in enumerate(groups):
        G["выбор"] = picks.get(q + 1); G["угадал"] = (G["выбор"] == G["ответ"])
    sys2 = ("Теперь ответ известен. Для каждой группы назови отличия победителя от двойников, которые могли быть видны ДО начала, "
            "ТОЛЬКО как условия на метриках (метрика, > или <, порог) и сторону; если отличия нет — так и скажи. Затем — какие отличия "
            "повторяются в нескольких группах. " + FAILED_TXT + " Ответ — ТОЛЬКО JSON без двойных кавычек внутри текста.")
    u2 = legend + "\n\n" + "\n".join(tab(G, True) for G in groups) + (
        "\nОтвет JSON: {\"группы\": [{\"группа\": 1, \"отличие\": \"строка или отличия не нашлось\"}], \"признаки\": [{\"условия\": "
        "[{\"метрика\": \"…\", \"условие\": \">\", \"порог\": число}], \"сторона\": \"вверх|вниз\", \"почему\": \"…\"}]}")
    a2, m2 = ask(["opus", "sonnet"], sys2, u2); j2 = jparse(a2) if a2 else None
    for x in (j2 or {}).get("группы") or []:
        try: groups[int(x.get("группа")) - 1]["отличие"] = str(x.get("отличие", ""))[:200]
        except Exception: pass
    return {"t": now, "групп": len(groups), "угадал": sum(G["угадал"] for G in groups), "случайно_%": 20,
            "группы": [{"монета": G["движение"]["c"], "сторона": G["движение"]["side"], "ответ": G["ответ"], "выбор": G.get("выбор"),
                        "угадал": G["угадал"], "отличие": G.get("отличие", ""), "двойники": [c for l, c, m in G["состав"] if c != G["движение"]["c"]]}
                       for G in groups], "признаки": (j2 or {}).get("признаки") or []}

def blind_stats(hist):
    n = sum(h.get("групп", 0) for h in hist); k = sum(h.get("угадал", 0) for h in hist)
    return {"групп": n, "угадал": k, "доля_%": round(100 * k / n, 1) if n else None, "случайно_%": 20}

def weekly_lines(reg, hist):
    sc = registry_score(reg); bs = blind_stats(hist)
    top = [r for r in sc if r.get("дней")][:3]
    l1 = "Признаки копятся: " + (f"{len(reg)} в реестре; лучшие — " + "; ".join(f"{r['ключ']} ({r['дней']} дн., {r['срабатываний']} раз, сверх контроля {r['сверх_контроля_%']:+}%, t {r['t']})" for r in top) if top else f"{len(reg)} в реестре, счёта ещё нет")
    l2 = f"Слепой Opus угадал победителя {bs['угадал']} из {bs['групп']} ({bs['доля_%']}%; случайно — 20%)" if bs["групп"] else "Слепая проверка: групп ещё нет"
    pr = [r["ключ"] for r in sc if r.get("предложить")]
    l3 = "Предлагаю добавить эксперту: " + (", ".join(pr) if pr else "пока ничего (нужно ≥ 30 дней, обе половины и порог t)")
    return [l1, l2, l3]
