"""SMC-1 (19.12.2026): разметка графика «как Smart Money Concepts» на истории всех ликвидных монет Gate — честный счёт после
комиссий по каждому типу сетапа. Задача владельца 19.12: «Сначала прогони разметку и решение по истории всех монет за год, покажи
честный счёт после комиссий по каждому типу сетапа».

ПРАВИЛА ЗАПИСАНЫ ДО РАСЧЁТА (предрегистрация; файл выложен в GitHub до первого запуска — время коммита это подтверждает).

Монеты: бессрочные USDT-контракты Gate с оборотом за сутки ≥ $1 млн на момент запуска, не больше 350 (по обороту).
  Перекос выжившего: монеты, удалённые за год, в выборку не попадают — записано как ограничение.
Пары таймфреймов (история Gate: 1ч ≈ 1 год, 15м ≈ 104 дн, 5м ≈ 35 дн):
  P1: контекст 4ч → вход 1ч, последние 365 дн, удержание ≤ 72 ч;
  P2: контекст 1ч → вход 15м, последние 100 дн, удержание ≤ 24 ч;
  P3: контекст 15м → вход 5м, последние 34 дн, удержание ≤ 8 ч.
Разметка (одинаково для лонга и зеркально для шорта; всё известно только после закрытия нужных свечей — без заглядывания вперёд):
  * Свинг (фрактал k=2): минимум/максимум свечи строже двух соседних слева и справа; известен после закрытия 2-й свечи справа.
  * Пул ликвидности: подтверждённые свинг-минимумы входного ТФ за последние 48 свечей, ещё не пробитые закрытием.
  * Снятие ликвидности: тень свечи ниже такого минимума, закрытие — обратно выше него. Минимум снятия = low этой свечи.
  * Слом структуры (CHoCH/BOS вверх): в течение 12 свечей после снятия закрытие выше последнего подтверждённого свинг-максимума;
    если раньше цена ушла ниже минимума снятия — сетап отменён.
  * Вход: открытие следующей свечи. Стоп: минимум снятия − 0,05%. Риск R должен быть 0,2–8% цены, иначе пропуск.
  * Цель 1: ближайший подтверждённый свинг-максимум входного ТФ выше входа (пул ликвидности), но в пределах 1R…3R; нет — 1,5R.
  * Цель 2: ближайший подтверждённый свинг-максимум старшего ТФ выше цели 1, в пределах цель 1 + 0,5R … 6R; нет — 3R.
  * Ведение: половина закрывается на цели 1, стоп остатка — в безубыток; остаток — цель 2, безубыток или конец удержания.
    Стоп и цель в одной свече — считается стоп (осторожно). В свече цели 1 цель 2 и безубыток не проверяются.
  * Издержки: 0,2% на круг (комиссии 2 × 0,05% + проскальзывание 2 × 0,05%) + фактический фандинг Gate за время сделки.
  * По монете и типу одновременно не больше одной сделки.
  Зоны старшего ТФ (для S3/S4), живут 50 свечей старшего ТФ, гибнут при закрытии за дальней границей:
  * Имбаланс (FVG): low свечи i+1 > high свечи i−1 → зона [high(i−1), low(i+1)].
  * Ордер-блок: последняя медвежья свеча перед закрытием выше последнего подтверждённого свинг-максимума (слом вверх) → [low, high].
  * «Реакция от зоны»: тень свечи снятия заходит в зону (low ≤ верх зоны), закрытие не ниже низа зоны.
  Тренд старшего ТФ: два последних подтверждённых свинг-максимума и минимума — оба выше прежних → вверх, оба ниже → вниз, иначе боковик.
Типы сетапа (4) × пары (3) = 12 проверок; сторона задаётся механизмом (лонг после снятия минимумов, шорт — максимумов), лонги и
шорты вместе:
  S1 — снятие ликвидности + слом структуры;
  S2 — S1 по тренду старшего ТФ;
  S3 — S1 со снятием в зоне старшего ТФ (FVG или ордер-блок);
  S4 — полный сетап: снятие ликвидности → реакция от зоны → слом структуры → вход, по тренду старшего ТФ.
Мера и итог: чистый % сделки после издержек. t — с кластерами по дням (сделки одного дня зависимы).
Протокол (как у всей карты): время 70/30; порог — Бонферрони на все проверки журнала: 748 (dir) + 71 (карта-1) + 2 (компас)
  + 156 (композит и режимы) + 12 (эта) = 989 → t ≥ Φ⁻¹(1 − 0,025/989) ≈ 4,1. Поиск проходит: n ≥ 20, мера > 0, t ≥ порога,
  итог > 0, обе половины поиска > 0. Закрытые 30% показываются только у прошедших: мера > 0, t ≥ 2, итог > 0 → ✅.
  «Кандидат»: на поиске t ≥ 2 и итог > 0, ниже порога. ⚠️ — если t > 8 или |итог| > 5%: проверить вручную.
Решение ИИ на истории не прогоняется: тысячи запросов к Opus и риск, что модель помнит эти цены. Оно проверяется вперёд.
"""
import json, os, time, math, bisect, collections
from statistics import NormalDist
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import mapkit as K

JOB = "smc"
N_TOTAL = 748 + 71 + 2 + 156 + 12
THR = round(NormalDist().inv_cdf(1 - 0.025 / N_TOTAL), 2)
PLAN = {"проверок": 12, "порог_t": THR, "проверок_всего_в_журнале": N_TOTAL, "предрегистрация": "см. шапку job_smc.py"}
MIN_VOL, MAX_COINS = 1e6, 350
COST = 0.002
PAIRS = {  # id: (вход, шаг входа, контекст, шаг контекста, дней, удержание в свечах входа)
    "P1": ("1h", 3600, "4h", 14400, 365, 72),
    "P2": ("15m", 900, "1h", 3600, 100, 96),
    "P3": ("5m", 300, "15m", 900, 34, 96),
}
PAIR_NAME = {"P1": "4ч → 1ч, год", "P2": "1ч → 15м, ~100 дн", "P3": "15м → 5м, ~34 дн"}
TYPES = {"S1": "снятие ликвидности + слом структуры", "S2": "S1 по тренду старшего ТФ",
         "S3": "S1 со снятием в зоне старшего ТФ", "S4": "полный: снятие → реакция от зоны → слом → вход, по тренду"}
W_POOL, W_CHOCH, ZONE_LIFE = 48, 12, 50

# ───────────────────────── разметка ─────────────────────────
def pivots(h, l):
    """Индексы свинг-максимумов и минимумов (k=2, строго)."""
    n = len(h); sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    if n < 5: return sh, sl
    a = h[2:-2]
    sh[2:-2] = (a > h[1:-3]) & (a > h[:-4]) & (a > h[3:-1]) & (a > h[4:])
    b = l[2:-2]
    sl[2:-2] = (b < l[1:-3]) & (b < l[:-4]) & (b < l[3:-1]) & (b < l[4:])
    return sh, sl

def htf_context(T, o, h, l, c, step):
    """Старший ТФ (уже в «лонговом» пространстве): тренд после закрытия каждой свечи, зоны спроса, свинг-максимумы.
    → (t_close[], trend[] (+1/−1/0), zones [(t_known, t_dead, bottom, top)], swing_highs [(t_known, price)])"""
    n = len(c); sh, sl = pivots(h, l); tclose = T + step
    trend = np.zeros(n, int); SH, SL = [], []; zones = []; swh = []
    last_bear = None; zone_open = []
    for i in range(n):
        p = i - 2
        if p >= 2:
            if sh[p]: SH.append(h[p]); swh.append((tclose[i], h[p]))
            if sl[p]: SL.append(l[p])
        if len(SH) >= 2 and len(SL) >= 2:
            trend[i] = 1 if (SH[-1] > SH[-2] and SL[-1] > SL[-2]) else (-1 if (SH[-1] < SH[-2] and SL[-1] < SL[-2]) else 0)
        # гибель зон: закрытие ниже низа
        for z in zone_open:
            if z[1] is None and (c[i] < z[2] or i - z[4] > ZONE_LIFE): z[1] = tclose[i]
        zone_open = [z for z in zone_open if z[1] is None]
        # FVG: свечи i−2, i−1, i → зона [h(i−2), l(i)], известна после закрытия i
        if i >= 2 and l[i] > h[i - 2]:
            z = [tclose[i], None, h[i - 2], l[i], i]; zones.append(z); zone_open.append(z)
        # ордер-блок: закрытие выше последнего подтверждённого свинг-максимума
        if SH and c[i] > SH[-1] and (i == 0 or c[i - 1] <= SH[-1]) and last_bear is not None:
            j = last_bear; z = [tclose[i], None, l[j], h[j], i]; zones.append(z); zone_open.append(z)
        if c[i] < o[i]: last_bear = i
    Z = np.array([(z[0], z[1] if z[1] is not None else 9e18, z[2], z[3]) for z in zones] or np.zeros((0, 4)), float).reshape(-1, 4)
    return tclose, trend, Z, swh, step

def setups(T, o, h, l, c, step, ctx, hold):
    """Сетапы «лонга» на входном ТФ. → список сделок-заготовок по типам."""
    tclose_h, trend_h, Z, swh, cst = ctx
    n = len(c); sh, sl = pivots(h, l); out = []
    lows = []          # активные пулы: [idx, price]
    highs = []         # подтверждённые максимумы: (idx, price)
    pend = None        # (idx снятия, минимум снятия, t закрытия свечи снятия, в_зоне, тренд)
    busy_until = {k: -1 for k in TYPES}
    zt = Z[:, 0]
    swh_t = [x[0] for x in swh]
    for j in range(n):
        p = j - 2
        if p >= 2:
            if sl[p]: lows.append([p, l[p]])
            if sh[p]: highs.append((p, h[p]))
        lows = [x for x in lows if x[0] >= j - W_POOL]
        # отмена/слом после снятия
        if pend is not None:
            sj, smin, st, inz, tr = pend
            if l[j] < smin or j > sj + W_CHOCH:
                pend = None
            else:
                if highs and c[j] > highs[-1][1] and j + 1 < n:
                    e = o[j + 1]; stop = smin - abs(smin) * 0.0005; R = e - stop
                    if R > 0 and 0.002 <= R / abs(e) <= 0.08:
                        up = [x[1] for x in highs[-60:] if x[1] > e + abs(e) * 0.001]
                        t1 = min(up) if up else e + 1.5 * R
                        t1 = min(max(t1, e + R), e + 3 * R)
                        te = T[j + 1]
                        k = bisect.bisect_right(swh_t, te)
                        cand = [x[1] for x in swh[max(0, k - 100):k] if x[1] > t1]
                        t2 = min(cand) if cand else e + 3 * R
                        t2 = min(max(t2, t1 + 0.5 * R), e + 6 * R)
                        out.append({"j": j + 1, "t": int(te), "e": e, "stop": stop, "t1": t1, "t2": t2, "R": R, "zone": inz, "trend": tr})
                    pend = None
        # новое снятие ликвидности
        sw = [x for x in lows if l[j] < x[1] < c[j] or (l[j] < x[1] and c[j] > x[1])]
        if sw:
            tcl = T[j] + step
            k = bisect.bisect_right(tclose_h, tcl) - 1
            tr = int(trend_h[k]) if k >= 0 else 0
            kz = int(np.searchsorted(zt, tcl, "right")); k0 = int(np.searchsorted(zt, tcl - (ZONE_LIFE + 2) * cst, "left"))
            zz = Z[k0:kz]
            inz = bool(len(zz) and np.any((zz[:, 1] > tcl) & (l[j] <= zz[:, 3]) & (c[j] >= zz[:, 2]) & (zz[:, 3] > zz[:, 2])))
            pend = (j, l[j], tcl, inz, tr)
        # закрытием пробитые и снятые пулы больше не пулы
        lows = [x for x in lows if not (l[j] < x[1])]
    return out

def first(mask):
    return int(np.argmax(mask)) if mask.any() else None

def simulate(s, T, o, h, l, c, hold):
    """Ведение сделки по свечам входного ТФ (лонговое пространство). → (доля результата без издержек, t выхода, цель1, цель2, стоп)."""
    e, stop, t1, t2 = s["e"], s["stop"], s["t1"], s["t2"]; a = s["j"]; b = min(len(c), a + hold); E = abs(e)
    L_, H_ = l[a:b], h[a:b]
    i_st, i_1 = first(L_ <= stop), first(H_ >= t1)
    if i_st is not None and (i_1 is None or i_st <= i_1):                       # стоп раньше цели 1 (или в одной свече)
        return (stop - e) / E, int(T[a + i_st]) + 1, False, False, True
    if i_1 is None:                                                             # ни стопа, ни цели — выход по времени
        return (c[b - 1] - e) / E, int(T[b - 1]) + 1, False, False, False
    r = 0.5 * (t1 - e) / E; a2 = a + i_1 + 1
    if a2 >= b: return r + 0.5 * (c[b - 1] - e) / E, int(T[b - 1]) + 1, True, False, False
    L2, H2 = l[a2:b], h[a2:b]
    i_be, i_2 = first(L2 <= e), first(H2 >= t2)
    if i_be is not None and (i_2 is None or i_be <= i_2): return r, int(T[a2 + i_be]) + 1, True, False, False
    if i_2 is not None: return r + 0.5 * (t2 - e) / E, int(T[a2 + i_2]) + 1, True, True, False
    return r + 0.5 * (c[b - 1] - e) / E, int(T[b - 1]) + 1, True, False, False

def arr(d):
    ts = sorted(d); a = np.array([d[t][:4] for t in ts], float)
    return np.array(ts, float), a[:, 0], a[:, 1], a[:, 2], a[:, 3]

def run_coin(c, now):
    res = {f"{tp}_{pp}": [] for tp in TYPES for pp in PAIRS}
    try:
        F = K.funding(c, now - 366 * 86400, now)
        need = {}
        for pp, (iv, st, civ, cst, days, hold) in PAIRS.items():
            for (i_, s_) in ((iv, st), (civ, cst)): need[i_] = (s_, max(days, need.get(i_, (0, 0))[1]))
        cache = {i_: K.fut_candles(c, i_, now - d_ * 86400, now, step=s_) for i_, (s_, d_) in need.items()}
        for pp, (iv, st, civ, cst, days, hold) in PAIRS.items():
            t0 = now - days * 86400
            dl = {t: v for t, v in cache[iv].items() if t >= t0}
            dh = {t: v for t, v in cache[civ].items() if t >= t0 - 60 * cst}
            if len(dl) < 300 or len(dh) < 60: continue
            T, o, h, l, cl = arr(dl); TH, oh, hh, lh, ch = arr(dh)
            for side in (1, -1):
                if side > 0:
                    O, H, L, C = o, h, l, cl; OH, HH, LH, CH = oh, hh, lh, ch
                else:
                    O, H, L, C = -o, -l, -h, -cl; OH, HH, LH, CH = -oh, -lh, -hh, -ch
                ctx = htf_context(TH, OH, HH, LH, CH, cst)
                S = setups(T, O, H, L, C, st, ctx, hold)
                SIM = {}
                for tp in TYPES:
                    busy = -1
                    for q, s in enumerate(S):
                        if tp in ("S2", "S4") and s["trend"] != 1: continue
                        if tp in ("S3", "S4") and not s["zone"]: continue
                        if s["j"] <= busy: continue
                        if q not in SIM: SIM[q] = simulate(s, T, O, H, L, C, hold)
                        r, tx, a1, a2, stp = SIM[q]
                        fund = -side * K.fund_sum(F, s["t"], tx)
                        net = r - COST + fund
                        busy = s["j"] + int((tx - s["t"]) / st)
                        res[f"{tp}_{pp}"].append((s["t"], net, net, side, a1, a2, stp, s["R"] / abs(s["e"])))
    except Exception as ex:
        K.log("ошибка", c, str(ex)[:120])
    return c, res

def verdict(t):
    s, cl = t.get("поиск"), t.get("закрытые")
    if not s: return "нет данных"
    ok = s["n"] >= 20 and s["мера_%"] > 0 and s["t"] >= THR and s["итог_%"] > 0 and all((x or 0) > 0 for x in s["половины_%"])
    flag = " ⚠️ проверить вручную" if (abs(s["t"]) > 8 or abs(s["итог_%"]) > 5) else ""
    if ok:
        if cl and cl["n"] >= 10 and cl["мера_%"] > 0 and cl["t"] >= 2 and cl["итог_%"] > 0: return "✅ прошла поиск и закрытые" + flag
        return "❌ прошла поиск, не подтвердилась на закрытых" + flag
    if s["t"] >= 2 and s["итог_%"] > 0: return "кандидат (ниже порога)" + flag
    return "❌ не прошла" + flag

def main(out):
    now = int(time.time()) // 3600 * 3600
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    vol = {x["contract"]: float(x.get("volume_24h_quote") or 0) for x in tk if isinstance(x, dict) and x.get("contract", "").endswith("_USDT")}
    coins = [c for c, v in sorted(vol.items(), key=lambda kv: -kv[1]) if v >= MIN_VOL][:MAX_COINS]
    K.log(f"SMC-1: монет {len(coins)}, порог t {THR} (проверок всего {N_TOTAL})")
    ALL = collections.defaultdict(list); t0 = time.time(); done = 0
    with ThreadPoolExecutor(4) as ex:
        for c, res in ex.map(lambda x: run_coin(x, now), coins):
            done += 1
            for k, v in res.items():
                ALL[k] += [r + (c,) for r in v]
            if done % 25 == 0: K.log(f"готово {done}/{len(coins)} за {time.time() - t0:.0f} с")
    tests, diag = [], {}
    num = 0
    for tp, tname in TYPES.items():
        for pp, (iv, st, civ, cst, days, hold) in PAIRS.items():
            num += 1; key = f"{tp}_{pp}"; rows = ALL.get(key) or []
            cut = now - days * 86400 + K.CUT * days * 86400
            t = K.test(f"SMC1_{key}", num, f"{tname} — {PAIR_NAME[pp]}", [(r[0], r[1], r[2]) for r in rows], cut,
                       side="задана механизмом (лонг после снятия минимумов, шорт — максимумов)")
            se = [r for r in rows if r[0] < cut]
            def part(rs):
                if not rs: return None
                return {"n": len(rs), "лонгов": sum(r[3] > 0 for r in rs), "цель1_раньше_стопа_%": round(100 * np.mean([r[4] for r in rs])),
                        "цель2_%": round(100 * np.mean([r[5] for r in rs])), "стоп_%": round(100 * np.mean([r[6] for r in rs])),
                        "риск_R_медиана_%": round(100 * float(np.median([r[7] for r in rs])), 2),
                        "лонг_ср_%": round(100 * float(np.mean([r[1] for r in rs if r[3] > 0])), 3) if any(r[3] > 0 for r in rs) else None,
                        "шорт_ср_%": round(100 * float(np.mean([r[1] for r in rs if r[3] < 0])), 3) if any(r[3] < 0 for r in rs) else None,
                        "монет": len({r[8] for r in rs})}
            t["разбивка_поиска"] = part(se)          # только поиск: закрытая часть не подглядывается
            t["вердикт"] = verdict(t)
            if not t["вердикт"].startswith(("✅", "❌ прошла")): t["закрытые"] = None   # закрытые — только у прошедших
            tests.append(t)
            K.log(key, t["вердикт"], (t["поиск"] or {}).get("n"), (t["поиск"] or {}).get("мера_%"), (t["поиск"] or {}).get("t"))
    K.save(os.path.join(out, JOB), JOB, PLAN, tests, {"монет": len(coins), "секунд": int(time.time() - t0), "порог_t": THR})
