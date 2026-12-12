# xscen.py — СЦЕНАРНЫЙ ДВИЖОК (07.12; 12.12 — drift_hours: сдвиг только на измеренном отрезке). Чистые функции, без сети и без numpy: используется и на сервере (xcompass),
#   и в исследовательской среде для проверки на истории (тот же код — нет расхождения «тест/прод»).
#   Метод: блочный бутстреп часовых свечей монеты за последние ~30 дней (блоки по 6 ч сохраняют автокорреляцию и кластеры
#   волатильности, хвосты — эмпирические, без допущения нормальности). Каждая свеча хранится как (макс., мин., закрытие)
#   относительно открытия — поэтому видно, что раньше коснулось: тейк или стоп. Внутри одного часа, если задеты оба, считаю
#   худший исход (стоп) — консервативно.
#   Средний дрейф вычитается: движок НЕ угадывает направление сам. Направление добавляется только сдвигом (tilt) от
#   проверенных аналитиков — сдвиг подбирается так, чтобы движок воспроизвёл историческую условную частоту события.
#   Масштаб волатильности (вариант «ewma»): отношение волатильности последних 24 ч к волатильности выборки, в пределах 0,5–2,5.
import math, random

BLOCK = 6

def bars(o, h, l, c):
    """Свечи → [(ln(h/o), ln(l/o), ln(c/o))]; пропускает битые."""
    out = []
    for oo, hh, ll, cc in zip(o, h, l, c):
        if oo > 0 and hh > 0 and ll > 0 and cc > 0:
            out.append((math.log(hh / oo), math.log(ll / oo), math.log(cc / oo)))
    return out

def demean(B):
    if not B: return B
    m = sum(b[2] for b in B) / len(B)
    return [(x - m, y - m, z - m) for x, y, z in B]

def vol_scale(B, recent=24, lo=0.5, hi=2.5):
    if len(B) < recent * 3: return 1.0
    def sd(xs):
        mu = sum(xs) / len(xs); return math.sqrt(sum((x - mu) ** 2 for x in xs) / max(1, len(xs) - 1))
    s_all = sd([b[2] for b in B]); s_rec = sd([b[2] for b in B[-recent:]])
    return min(hi, max(lo, s_rec / s_all)) if s_all > 0 else 1.0

def simulate(B, n=1000, H=24, scale=1.0, drift=0.0, tps=None, seed=None, drift_hours=None):
    """n путей по H часов. drift — лог-сдвиг за час, действует первые drift_hours часов (None — весь путь; 12.12: чтобы
    эффект, измеренный на 24 ч, не продолжался линейно на 72 ч). tps: {имя: (тейк, стоп, сторона ±1)} для первого касания.
    Возвращает конечные лог-доходности и исходы первого касания (простая доходность сделки до издержек)."""
    rnd = random.Random(seed)
    dh = H if drift_hours is None else max(0, int(drift_hours))
    N = len(B)
    if N < BLOCK * 4: return None
    tps = tps or {}
    ends = []; touch = {k: [] for k in tps}
    # уровни в лог-цене: лонг — тейк ln(1+tp), стоп ln(1−sl); шорт — тейк ln(1−tp), стоп ln(1+sl). Исход — простая доходность сделки.
    lim = {k: ((math.log(1 + tp), math.log(1 - sl)) if sd > 0 else (math.log(1 - tp), math.log(1 + sl)), tp, sl, sd)
           for k, (tp, sl, sd) in tps.items()}
    for _ in range(n):
        p = 0.0; left = H; done = {}; hour = 0
        while left > 0:
            s = rnd.randrange(0, N - BLOCK + 1)
            for j in range(s, s + min(BLOCK, left)):
                hh, ll, cc = B[j]
                dr = drift if hour < dh else 0.0; hour += 1
                hi = p + hh * scale + dr; lo = p + ll * scale + dr
                for k, ((a1, a2), tp, sl, sd) in lim.items():
                    if k in done: continue
                    if sd > 0:
                        if lo <= a2: done[k] = -sl                 # стоп раньше тейка в одном часе — консервативно
                        elif hi >= a1: done[k] = tp
                    else:
                        if hi >= a2: done[k] = -sl
                        elif lo <= a1: done[k] = tp
                p += cc * scale + dr
            left -= BLOCK
        ends.append(p)
        for k, (_, tp, sl, sd) in lim.items():
            touch[k].append(done.get(k, math.expm1(p) * sd))
    return ends, touch

def summarize(ends, band):
    """Распределение конечной доходности: P(рост/падение/боковик), квантили, P(|r| ≥ 5%/10%)."""
    n = len(ends); r = sorted(math.expm1(x) for x in ends)
    q = lambda f: r[min(n - 1, max(0, int(f * n)))]
    up = sum(1 for x in r if x > band) / n; dn = sum(1 for x in r if x < -band) / n
    return {"up": round(up, 3), "down": round(dn, 3), "sideways": round(1 - up - dn, 3),
            "mean": round(sum(r) / n, 4), "median": round(q(0.5), 4),
            "q05": round(q(0.05), 4), "q25": round(q(0.25), 4), "q75": round(q(0.75), 4), "q95": round(q(0.95), 4),
            "p_up5": round(sum(1 for x in r if x >= 0.05) / n, 3), "p_dn5": round(sum(1 for x in r if x <= -0.05) / n, 3),
            "p_up10": round(sum(1 for x in r if x >= 0.10) / n, 3), "p_dn10": round(sum(1 for x in r if x <= -0.10) / n, 3)}

def trade_stats(outs, tp, sl, cost):
    """Исходы первого касания (простые доходности) → P(тейк первым), P(стоп первым), EV после издержек."""
    n = len(outs)
    return {"p_tp": round(sum(1 for x in outs if x >= tp - 1e-12) / n, 3), "p_sl": round(sum(1 for x in outs if x <= -sl + 1e-12) / n, 3),
            "ev": round(sum(outs) / n - cost, 4)}

def calibrate_drift(B, H, scale, target_p, thr, side=-1, n=600, seed=1):
    """Сдвиг за час, при котором P(доходность за H ч ≤ −thr) (side=−1) или ≥ +thr (side=+1) равна target_p — так
    историческая условная частота события переносится в распределение. Бисекция по лог-сдвигу."""
    lo, hi = -0.02, 0.02
    base = simulate(B, n=n, H=H, scale=scale, seed=seed)
    if base is None: return 0.0
    ends0 = base[0]
    for _ in range(30):
        mid = (lo + hi) / 2
        if side < 0:
            p = sum(1 for x in ends0 if math.expm1(x + mid * H) <= -thr) / len(ends0)
            if p > target_p: lo = mid
            else: hi = mid
        else:
            p = sum(1 for x in ends0 if math.expm1(x + mid * H) >= thr) / len(ends0)
            if p < target_p: lo = mid
            else: hi = mid
    return (lo + hi) / 2
