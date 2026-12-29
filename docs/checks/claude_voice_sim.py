"""Проверка правил допуска теневого голоса моделированием (этап 2, 30.12.2026). Ничего не торгует, в сеть не ходит.
Ходы монет настоящие: research-results/crowd/02_trades.jsonl (24 ч, 178 дней). Умение голоса задаём сами и смотрим, что решит правило.
Запуск: python claude_voice_sim.py путь/к/02_trades.jsonl
Оговорка: сделки со стопом из ленты выброшены, поэтому самые большие ходы занижены; доли — приближённые."""
import sys, json, math, collections
import numpy as np
from scipy import stats

rng = np.random.default_rng(20261230)
LOOKS = (60, 120, 180)                    # дни проверок; других проверок нет
ALPHA = 0.01                              # общий риск ложного допуска, поровну на три проверки
COST = 0.004                              # монета + противовес, по 0,2% на круг
LAM = 10                                  # осторожность калибровки: столько «пустых» дней добавлено

def load(path, median=True):
    P = {}
    for line in open(path):
        x = json.loads(line)
        if x["H"] == 24 and x["lag"] == 0 and not x["stop"]:
            P.setdefault((int(x["t"] // 86400), x["c"]), []).append(x["side"] * (x["r"] + 0.004))
    D = collections.defaultdict(list)
    for (d, _), v in P.items(): D[d].append(np.mean(v))
    return [np.array(v) - (np.median(v) if median else 0) for v in D.values() if len(v) >= 20]     # ход сверх медианы дня

def calibrate(q, y):
    """Калибровка только по прошлым дням: p = 0,5 + s·(q − 0,5), s от 0 до 1. q, y: дни × монеты."""
    num = ((q - .5) * (y - .5)).sum(1); den = ((q - .5) ** 2).sum(1)
    cn = np.concatenate([[0], np.cumsum(num)[:-1]]); cd = np.concatenate([[0], np.cumsum(den)[:-1]])
    s = np.clip(cn / (cd + LAM * den.mean() + 1e-12), 0, 1)
    return .5 + s[:, None] * (q - .5)

def voice(days, n, K, skill, claimed, silent=0.0):
    """n дней × K монет → по дням: выигрыш Брайера у формулы 50/50, итог сделки после издержек; None у молчания."""
    r = np.array([rng.choice(days[i], K, replace=False) for i in rng.integers(0, len(days), n)])
    side = np.where(rng.random((n, K)) < skill, np.sign(r), -np.sign(r)); side[side == 0] = 1
    q = .5 + side * (claimed - .5); q = np.where(rng.random((n, K)) < silent, .5, q)
    y = (r > 0).astype(float); p = calibrate(q, y); act = q != .5
    gain = (.25 - (p - y) ** 2).mean(1)
    k = act.sum(1); net = np.where(k > 0, ((side * r - COST) * act).sum(1) / np.maximum(k, 1), 0)
    return gain, net, int(act.sum())

def t(x): return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)) + 1e-12)

def admitted(gain, net):
    for n in LOOKS:
        g, m = gain[:n], net[:n]
        if t(g) >= stats.t.isf(ALPHA / len(LOOKS), n - 1) and m.mean() > 0 and t(m) >= 1 and g[:n // 2].mean() > 0 and g[n // 2:].mean() > 0:
            return n
    return 0

def rollback(gain):
    """Снять вес: t выигрыша за последние 45 дней ≤ −1 (первая проверка — через 21 день, потом раз в неделю)."""
    for n in range(21, len(gain) + 1, 7):
        if t(gain[max(0, n - 45):n]) <= -1: return n
    return 0

if __name__ == "__main__":
    days = load(sys.argv[1]); S = 2000
    mv = np.mean([np.abs(d).mean() for d in days])
    print(f"дней {len(days)}; средний |ход| за 24 ч сверх медианы {100 * mv:.2f}%; безубыточно при издержках {100 * COST:.1f}% — угадывать {100 * (.5 + COST / 2 / mv):.1f}%")
    print("пороги t:", [round(float(stats.t.isf(ALPHA / 3, n - 1)), 2) for n in LOOKS])
    for K, silent in ((20, 0.0), (20, 0.5), (20, 0.75)):
        print(f"\nмонет в день {K}, «молчу» {100 * silent:.0f}%")
        for skill, claimed in ((.50, .55), (.50, .65), (.53, .58), (.55, .60), (.57, .60), (.60, .60), (.60, .75), (.63, .63)):
            R = [voice(days, 180, K, skill, claimed, silent) for _ in range(S if skill == .5 else S // 4)]
            a = np.array([admitted(g, m) for g, m, _ in R])
            print(f"  угадывает {100 * skill:.0f}%, заявляет {100 * claimed:.0f}%: итог {100 * np.mean([m.mean() for _, m, _ in R]):+.2f}%; "
                  f"допущен к 60/120/180 дню {100 * np.mean(a == 60):.1f}/{100 * np.mean((a > 0) & (a <= 120)):.1f}/{100 * np.mean(a > 0):.1f}%")
    print("\nнадзор после допуска (калибровка заморожена на 0,10 от 50/50), 20 монет, «молчу» 50%")
    for skill in (.50, .55, .60, .63):
        o = []
        for _ in range(800):
            r = np.array([rng.choice(days[i], 10, replace=False) for i in rng.integers(0, len(days), 120)])
            right = rng.random(r.shape) < skill; p = np.where(right, .6, .4); g = (.25 - (p - 1) ** 2).mean(1); o.append(rollback(g))
        o = np.array(o); print(f"  угадывает {100 * skill:.0f}%: вес снят за 30/60/120 дней {100 * np.mean((o > 0) & (o <= 30)):.0f}/{100 * np.mean((o > 0) & (o <= 60)):.0f}/{100 * np.mean(o > 0):.0f}%")
    print("\nесли вопрос — «вырастет ли цена», а голос в 70% дней ставит все монеты в одну сторону (угадывает 60%)")
    raw = load(sys.argv[1], median=False); ok = 0
    for _ in range(800):
        g = np.empty(180); m = np.empty(180)
        for j, i in enumerate(rng.integers(0, len(raw), 180)):
            r = rng.choice(raw[i], 20, replace=False) * (1 if rng.random() < .5 else -1)
            if rng.random() < .7:
                side = np.full(20, (np.sign(np.median(r)) or 1) * (1 if rng.random() < .6 else -1))
            else:
                side = np.where(rng.random(20) < .6, np.sign(r), -np.sign(r))
            p = .5 + side * .1; g[j] = (.25 - (p - (r > 0)) ** 2).mean(); m[j] = (side * r).mean() - COST / 2
        ok += admitted(g, m) > 0
    print(f"  допущен к 180 дню {100 * ok / 800:.0f}%")
    print("\nобычное правило: смотреть каждую неделю, «доказан» при t ≥ 2 хотя бы раз за 180 дней; умения нет")
    hit = 0
    for _ in range(3000):
        x = voice(days, 180, 20, .5, .55)[1] + COST; hit += any(t(x[:n]) >= 2 for n in range(14, 181, 7))
    h = hit / 3000; print(f"  один голос {100 * h:.0f}%; хотя бы один из 15 — {100 * (1 - (1 - h) ** 15):.0f}%")
    print("\nнынешнее правило «мозга» (own_weight): начальный вес 0,3 без единого случая; после 20 случаев вес = 2·(верно+1)/22 − 1")
    f = lambda k: 2 * (k + 1) / 22 - 1
    print("  голос без умения:", f"вес ≥ 0,2 — {100 * sum(b.pmf(k) for k in range(21) if f(k) >= .2):.0f}%; хотя бы один из 5 таких голосов — {100 * (1 - (1 - sum(b.pmf(k) for k in range(21) if f(k) >= .2)) ** 5):.0f}%")
