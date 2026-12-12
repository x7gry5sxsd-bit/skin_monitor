"""Проверка сценарного движка на истории. Gate 1 ч, 15.01–25.11.2026.

ПРАВИЛО (07.12, первая редакция): 16 000 случайных пар (монета, день) — прогноз в 00:00 UTC по 720 прошлым часам;
оборот 24 ч ≥ $300 тыс. Исходы: рост > порога / падение < −порога / боковик; |r| ≥ 5%; лонг тейк/стоп — что раньше.
База: климатология той же монеты по прошлым 720 часам. Варианты движка raw / ewma — выбор на первой половине по времени,
итог на второй. 400 путей на прогноз.
(В строке документации первой редакции стояло «6000» — опечатка от черновика; в коде и журнале 16 000. См. журнал, SC-аудит.)

ИСПРАВЛЕНИЯ АУДИТА (12.12, v2) — зарегистрированы ДО повторного расчёта:
  1. Свечи с нулевым объёмом НЕ удаляются: удаление сжимало время (блок 6 «часов» и окно 24 «часа» становились длиннее
     суток), а на сервере (xcompass) они не удаляются — проверка должна считать то же, что и прод.
  2. Окно истории и горизонт обязаны быть непрерывными по времени (каждый час на месте); иначе прогноз пропускается.
  3. Пары (монета, день) берутся без повторов (раньше ~3–8% пар повторялись и считались дважды).
  4. Зерно путей — своё у каждой пары (раньше t % 1000 давал всего 5 разных зёрен на все прогнозы).
  5. Навык — с 95% доверительным интервалом бутстрепом по ДНЯМ (прогнозы одного дня связаны общим рынком).
  6. E3 (новое, 12.12): тот же протокол для 72 ч (порог 3%, тейк 8%/стоп 5%) — 72 ч раньше не проверялся вовсе.
  7. Сравнение «как было / как стало» не делаю на тех же данных выбором лучшего: итог — только по исправленному протоколу.
  Свеча, где задеты и тейк, и стоп: считается стоп (консервативно) — одинаково в движке, в исходах и в климатологии.

Запуск: SC_DATA=путь/g1h.pkl SC_OUT=путь/sc_val.pkl [SC_PAIRS=16000] [SC_PATHS=400] python3 research/sc_val.py
D[монета] — массив numpy [t, o, h, l, c, оборот] часовых свечей по возрастанию t.
"""
import os, sys, math, random, pickle, zlib, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import xscen

DATA = os.environ.get("SC_DATA", "/home/claude/research/g1h.pkl")
OUT = os.environ.get("SC_OUT", "/home/claude/research/nw/sc_val.pkl")
N_PAIRS = int(os.environ.get("SC_PAIRS", "16000"))
PATHS = int(os.environ.get("SC_PATHS", "400"))
T0, T1 = int(os.environ.get("SC_T0", "1768435200")), int(os.environ.get("SC_T1", "1795564800"))
HIST = 720
CFG = {24: {"band": 0.02, "tp": 0.05, "sl": 0.03}, 72: {"band": 0.03, "tp": 0.08, "sl": 0.05}}


def contiguous(ts):
    return len(ts) < 2 or all(ts[k + 1] - ts[k] == 3600 for k in range(len(ts) - 1))


def first_touch(o, hi, lo, tp, sl):
    """Лонг от o: 1 — тейк раньше стопа, 0 — стоп раньше или ничего. Свеча с обоими касаниями — стоп."""
    for h, l in zip(hi, lo):
        if l <= o * (1 - sl): return 0
        if h >= o * (1 + tp): return 1
    return 0


def sample_pairs(D, n, seed=7):
    rnd = random.Random(seed)
    coins = sorted(c for c in D if len(D[c]) > 1200)
    days = list(range(T0 // 86400, T1 // 86400))
    space = len(coins) * len(days)
    n = min(n, space)
    idx = rnd.sample(range(space), n)                       # без повторов
    return sorted((days[k % len(days)] * 86400, coins[k // len(days)]) for k in idx)


def one(a, i, H, c=""):
    """Прогноз в начале часа i по HIST прошлым часам и исход за H часов. None — если данных недостаточно."""
    cfg = CFG[H]
    if i < HIST + 10 or i + H >= len(a): return None
    seg = a[i - HIST:i]
    if not contiguous(list(seg[:, 0])) or a[i + H, 0] - a[i, 0] != H * 3600 or not contiguous(list(a[i:i + H + 1, 0])):
        return None
    B = xscen.demean(xscen.bars(seg[:, 1], seg[:, 2], seg[:, 3], seg[:, 4]))
    if len(B) < 600: return None
    cl = seg[:, 4]
    w = [cl[k + H] / cl[k] - 1 for k in range(0, len(cl) - H)]
    clim = {"up": sum(x > cfg["band"] for x in w) / len(w), "dn": sum(x < -cfg["band"] for x in w) / len(w),
            "big": sum(abs(x) >= 0.05 for x in w) / len(w)}
    tp = [first_touch(seg[k, 1], seg[k:k + H, 2], seg[k:k + H, 3], cfg["tp"], cfg["sl"]) for k in range(0, len(seg) - H, 6)]
    clim["tp"] = sum(tp) / len(tp)
    o = a[i, 1]
    r = a[i + H, 1] / o - 1
    hit = first_touch(o, a[i:i + H, 2], a[i:i + H, 3], cfg["tp"], cfg["sl"])
    out = {"t": int(a[i, 0]), "r": r, "tp": hit, "clim": clim}
    seed = zlib.crc32(f"{c}|{int(a[i, 0])}|{H}".encode())
    for v in ("raw", "ewma"):
        sc = 1.0 if v == "raw" else xscen.vol_scale(B)
        e, tc = xscen.simulate(B, PATHS, H, sc, 0, {"L": (cfg["tp"], cfg["sl"], 1)}, seed=seed)
        s = xscen.summarize(e, cfg["band"]); ts = xscen.trade_stats(tc["L"], cfg["tp"], cfg["sl"], 0)
        out[v] = {"up": s["up"], "dn": s["down"], "big": s["p_up5"] + s["p_dn5"], "tp": ts["p_tp"]}
    return out


def build(D, H, pairs):
    rows = []
    for t, c in pairs:
        a = D[c]
        i = int((a[:, 0] >= t).argmax())
        if a[i, 0] != t or a[i - 24:i, 5].sum() < 3e5: continue
        x = one(a, i, H, c)
        if x: x["c"] = c; rows.append(x)
    return rows


def brier3(p_up, p_dn, r, band):
    y = (1 if r > band else 0, 1 if r < -band else 0); ys = 1 - y[0] - y[1]; ps = 1 - p_up - p_dn
    return (p_up - y[0]) ** 2 + (p_dn - y[1]) ** 2 + (ps - ys) ** 2


def ll(p, y):
    p = min(max(p, 1e-3), 1 - 1e-3); return -(y * math.log(p) + (1 - y) * math.log(1 - p))


def skill_ci(part, f_model, f_base, n_boot=1000, seed=3):
    """Навык 1 − M/B и 95% ДИ бутстрепом по дням (кластеры — прогнозы одного дня)."""
    days = {}
    for x in part: days.setdefault(x["t"] // 86400, []).append((f_model(x), f_base(x)))
    keys = list(days); rnd = random.Random(seed)
    tot = lambda ks: (sum(m for k in ks for m, _ in days[k]), sum(b for k in ks for _, b in days[k]))
    m, b = tot(keys); point = 1 - m / b if b else float("nan")
    bs = []
    for _ in range(n_boot):
        ks = [keys[rnd.randrange(len(keys))] for _ in keys]; mm, bb = tot(ks)
        if bb: bs.append(1 - mm / bb)
    bs.sort()
    return point, (bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs)) - 1]) if bs else (float("nan"), float("nan"))


def report(rows, H):
    band = CFG[H]["band"]; h = len(rows) // 2
    print(f"\n######## {H} ч: прогнозов {len(rows)} (подбор {h}, проверка {len(rows) - h}), дней {len({x['t'] // 86400 for x in rows})}")
    res = {}
    for name, part in (("подбор (1-я половина)", rows[:h]), ("проверка (2-я половина)", rows[h:])):
        print("==", name, len(part))
        for v in ("raw", "ewma"):
            k3 = skill_ci(part, lambda x: brier3(x[v]["up"], x[v]["dn"], x["r"], band), lambda x: brier3(x["clim"]["up"], x["clim"]["dn"], x["r"], band))
            kb = skill_ci(part, lambda x: (x[v]["big"] - (abs(x["r"]) >= 0.05)) ** 2, lambda x: (x["clim"]["big"] - (abs(x["r"]) >= 0.05)) ** 2)
            kt = skill_ci(part, lambda x: (x[v]["tp"] - x["tp"]) ** 2, lambda x: (x["clim"]["tp"] - x["tp"]) ** 2)
            lb = st.mean(ll(x[v]["big"], abs(x["r"]) >= 0.05) for x in part); lc = st.mean(ll(x["clim"]["big"], abs(x["r"]) >= 0.05) for x in part)
            f = lambda k: f"{k[0]:+.3f} [{k[1][0]:+.3f}…{k[1][1]:+.3f}]"
            print(f"  {v}: 3 исхода навык {f(k3)} | ≥5% навык {f(kb)}, logloss {lb:.4f} против {lc:.4f} | тейк первым {f(kt)}")
            res[(name, v)] = (k3, kb, kt)
    fit, test = rows[:h], rows[h:]
    mix = lambda x, w, k: w * x["ewma"][k] + (1 - w) * x["clim"][k]
    for k, yl in (("big", lambda x: float(abs(x["r"]) >= 0.05)), ("tp", lambda x: float(x["tp"]))):
        best = min((st.mean((mix(x, w, k) - yl(x)) ** 2 for x in fit), w) for w in (0, 0.25, 0.5, 0.75, 1))[1]
        kk = skill_ci(test, lambda x: (mix(x, best, k) - yl(x)) ** 2, lambda x: (x["clim"][k] - yl(x)) ** 2)
        print(f"смесь {k}: w={best} (выбрано на подборе) → проверка навык {kk[0]:+.3f} [{kk[1][0]:+.3f}…{kk[1][1]:+.3f}]")
        res[("mix", k)] = (best, kk)
    best = min((st.mean(brier3(mix(x, w, "up"), mix(x, w, "dn"), x["r"], band) for x in fit), w) for w in (0, 0.25, 0.5, 0.75, 1))[1]
    kk = skill_ci(test, lambda x: brier3(mix(x, best, "up"), mix(x, best, "dn"), x["r"], band),
                  lambda x: brier3(x["clim"]["up"], x["clim"]["dn"], x["r"], band))
    print(f"смесь 3 исхода: w={best} → проверка навык {kk[0]:+.3f} [{kk[1][0]:+.3f}…{kk[1][1]:+.3f}]")
    res[("mix", "3")] = (best, kk)
    return res


def main(D):
    pairs = sample_pairs(D, N_PAIRS)
    out = {}
    for H in (24, 72):
        rows = build(D, H, pairs)
        out[H] = rows
        if len(rows) >= 40: out[f"res{H}"] = report(rows, H)
        else: print(f"{H} ч: прогнозов {len(rows)} — мало")
    return out


if __name__ == "__main__":
    D = pickle.load(open(DATA, "rb"))
    out = main(D)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    pickle.dump(out, open(OUT, "wb"))
