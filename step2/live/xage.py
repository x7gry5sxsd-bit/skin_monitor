# xage.py — ⏳ ВОЗРАСТ ЗАКОНОМЕРНОСТИ (31.12.2026). Чистые функции без сети и памяти: ими пользуются xany и xmind. НИЧЕГО НЕ ТОРГУЕТ.
#   Доверие складывается из истории и живых суток (или недель): живое весит тем больше, чем оно свежее (половина веса за 30 суток), а история тает (половина за 180 суток).
#   Нет живых подтверждений — вероятность сама сползает к монетке. Так закономерность стареет, даже если её никто не опроверг.
#   Состояния заданы заранее: меньше 10 групп — «мало живых сверок»; свежая доля выше истории на свою погрешность — «крепнет»; ниже — «стареет»; 20 групп и не лучше монетки — «погасла»; иначе «держится».
import math

BORN = 1798675200                                                                # 31.12.2026: с этого дня история больше не пополняется
HALF, FADE = 30, 180                                                             # суток до половины веса: живое и история


def fresh(now, t, half=HALF): return .5 ** (max(now - t, 0) / 86400 / half)


def mean(G, now, half=HALF):
    """G — [(время группы, значение)] → (среднее с весом свежести, его погрешность) или (None, None)."""
    if not G: return None, None
    w = [fresh(now, t, half) for t, _ in G]; s = sum(w); m = sum(a * v for a, (_, v) in zip(w, G)) / s
    if len(G) < 3: return m, None
    n = s * s / sum(a * a for a in w); return m, math.sqrt(sum(a * (v - m) ** 2 for a, (_, v) in zip(w, G)) / s / max(n - 1, 1))


def prob(p0, k, G, now, half=HALF):
    """p0 — доля на истории, k — сколько групп она весит. Растаявшая часть истории заменяется монеткой."""
    h = k * fresh(now, BORN, FADE); w = [fresh(now, t, half) for t, _ in G]
    return (h * p0 + (k - h) * .5 + sum(a * v for a, (_, v) in zip(w, G))) / (k + sum(w))


def state(p0, G, now, half=HALF):
    m, e = mean(G, now, half)
    if len(G) < 10: return "мало живых сверок"
    if len(G) >= 20 and m <= .5: return "погасла"
    return "крепнет" if m >= p0 + e else "стареет" if m <= p0 - e else "держится"


def income(V, now, half=HALF):
    """V — [(время, чистый итог сделки)] → словами, остаётся ли доход вживую."""
    if len(V) < 10: return f"вживую пока неизвестно: {len(V)} из 10 сверок" + (f", в среднем {pct(sum(v for _, v in V) / len(V))}" if V else "")
    m, e = mean(V, now, half); return f"вживую {'остаётся' if m > 0 and e and m >= 2 * e else 'не остаётся' if m <= 0 else 'не доказан'}: {pct(m)} на сделку, {len(V)} сверок"


def pct(v): return f"{v * 100:+.1f}%".replace(".", ",").replace("-", "−")
