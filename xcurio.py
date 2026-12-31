# xcurio.py — 🔎 ДВИГАТЕЛЬ ЛЮБОПЫТСТВА (31.12.2026). Сам замечает странное, задаёт вопрос, проверяет объяснения и из ответа рождает следующий вопрос. Без ИИ, без сделок.
#   ЗАМЕТИТЬ. Раз в час у каждой монеты 12 черт (ход, оборот, тишина, размах, рынок…). Странность — редкое СОЧЕТАНИЕ двух черт: чем реже оно бывало у всех монет за 30 дней, тем больше бит.
#     Промахи прогнозов (/mind/puzzles) приходят сюда же: какие черты были у монеты в час ошибки.
#   ОТЛИЧИТЬ ОТ ШУМА. Вес = биты + сколько монет ведут себя так же сейчас + промах + продолжение начатого. Совпадение у одной монеты один раз весит мало.
#   ПРОВЕРИТЬ. Все прошлые случаи этого сочетания: ход против среднего рынка через 4 и 24 часа. Сторону и срок выбирает ПЕРВАЯ половина месяца, решает ВТОРАЯ: после издержек 0,8% больше нуля и t ≥ 2,
#     вход на час позже держит знак, без лучшей монеты тоже. Рядом та же проверка на ПУСТЫШКЕ (исходы сдвинуты по времени): если пустышки проходят не реже настоящих, двигатель сам пишет, что ловит шум.
#   НЕ ХОДИТЬ ПО КРУГУ. Закрытый вопрос помнит свою подпись и второй раз не открывается. Мало случаев — ждёт 14 дней, не больше двух раз. Совсем небывалое копится в «коллекции редкостей» и входит в очередь, когда его уже можно проверить.
#   НЕ БРОСАТЬ НАЧАТОЕ. За час две проверки: сначала продолжение начатого, потом самый весомый новый. Глубина цепочки до 3.
#   ЖИВОЙ ЭКЗАМЕН. Прошло на истории — это ещё гипотеза. Дальше 30 живых случаев: доход > 0 и t ≥ 2 — «держится вживую», иначе закрыто.
#   Свечи берёт готовые у xfree, ничего не копирует. Страницы: /curio, /curio/brief, /curio/log. Выключатель XCURIO_ON=0.
import calendar, collections, html, json, logging, math, os, random, sys, threading, time
from array import array
from flask import request, jsonify
import mm_scanner as mm
import xpaper

log = logging.getLogger("xcurio")
VERSION = "xcurio v1.0 · 31.12"
ON = os.environ.get("XCURIO_ON", "1") == "1"
COST, HOR, MINN, MAXQ, DEEP, WAIT, LIVE_N, RARE = .008, (4, 24), 40, 120, 3, 14 * 86400, 30, 60
L, LOCK = {}, threading.RLock()

TRAIT = [  # имя, что значит «+», что значит «−»
    ("час", "резко выросла за час", "резко упала за час"), ("четыре", "за 4 часа сильно обогнала рынок", "за 4 часа сильно отстала от рынка"), ("сутки", "за сутки сильно обогнала рынок", "за сутки сильно отстала"), ("неделя", "за неделю сильно обогнала рынок", "за неделю сильно отстала"),
    ("оборот", "оборот часа в 5 раз выше обычного", "оборот часа почти исчез"), ("оборот24", "оборот суток в 2,5 раза выше обычного", "оборот суток упал больше чем вдвое"), ("рынок", "весь рынок растёт", "весь рынок падает"), ("BTC", "BTC рванул вверх", "BTC рванул вниз"),
    ("размах", "качает вдвое сильнее обычного", "замерла в узком коридоре"), ("край", "на максимуме месяца", "на минимуме месяца"), ("полоса", "шесть часов подряд растёт", "шесть часов подряд падает"), ("выходные", "выходные", "")]
NT = len(TRAIT)
BIG = [  # вопросы, для которых двигателю не хватает данных: их решает исследование (docs/HAND.md)
    ("Что бывает, когда у того, кто обязан купить, кончились деньги?", "На Hyperliquid видно задания, которые биржа оборвала из-за нехватки залога. Покупатель исчез не по своей воле. Кто теперь держит цену?", "первый взгляд: 118 случаев, через час −0,30% против его стороны, t 2,2. Мало, чтобы верить"),
    ("Одна ли рука ведёт разные монеты?", "У робота редкая подпись в размере заявки. Если одна подпись видна сразу в нескольких монетах, у них один хозяин. Когда он уходит из одной, что с сёстрами?", "данные есть, не проверял"),
    ("Что бывает, когда маркетмейкер ослеп?", "Его заявки застыли, а другие биржи идут дальше. Это поломка, осторожность или знание? И кто первым успевает по старой цене?", "нужны минуты со стаканом: копятся на /live")]

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))
def pc(v, d=1): return "нет" if v is None else f"{v * 100:+.{d}f}%".replace(".", ",").replace("-", "−")

# ───────────── черты: всё в байтах, чтобы не занимать память ─────────────
def sgn(x, a): return 1 if x >= a else -1 if x <= -a else 0

def world(C, h, nap=0.0):
    """Свечи {монета: {t,c,h,l,v}} → таблица черт и будущих ходов против среднего рынка. h — начало текущего часа, последняя закрытая свеча h−3600."""
    H = 720; T0 = h - H * 3600; Z = {}
    for c, d in C.items():
        p = array("d", [0.0]) * H; v = array("d", [0.0]) * H; n = 0
        for t, x, q in zip(d["t"], d["c"], d["v"]):
            j = (int(t) - T0) // 3600
            if 0 <= j < H and x > 0: p[j] = x; v[j] = q; n += 1
        if n < H * .9 or p[H - 1] <= 0: continue
        for j in range(1, H):
            if p[j] <= 0: p[j] = p[j - 1]
        k = next((j for j in range(H) if p[j] > 0), 0)
        for j in range(k): p[j] = p[k]
        Z[c] = (array("d", (math.log(x) for x in p)), v)
    N = sorted(Z)
    if len(N) < 30: return None
    m = [0.0] * H
    for c in N:
        l = Z[c][0]
        for j in range(1, H): m[j] += min(max(l[j] - l[j - 1], -.3), .3)
    M = [0.0] * H
    for j in range(1, H): M[j] = M[j - 1] + m[j] / len(N)
    b = Z["BTC"][0] if "BTC" in Z else None; X, F = {}, {}
    for c in N:
        l, v = Z[c]; x = array("b", bytes(H * NT)); f = {k: array("f", [float("nan")]) * H for k in HOR}; s2 = sv = 0.0; hi = collections.deque(); lo = collections.deque(); up = dn = 0
        for j in range(1, H):
            r = l[j] - l[j - 1]; s2 += r * r; sv += v[j]
            if j > 168: q = l[j - 168] - l[j - 169]; s2 -= q * q; sv -= v[j - 168]
            up = up + 1 if r > 0 else 0; dn = dn + 1 if r < 0 else 0
            while hi and l[hi[-1]] <= l[j]: hi.pop()
            while lo and l[lo[-1]] >= l[j]: lo.pop()
            hi.append(j); lo.append(j)
            if j < 170: continue
            s = math.sqrt(max(s2, 1e-10) / 168); a = sv / 168; e = lambda w: (l[j] - l[j - w] - M[j] + M[j - w]) / (s * math.sqrt(w)); d24 = sum((l[i] - l[i - 1]) ** 2 for i in range(j - 23, j + 1)); v24 = sum(v[j - 23:j + 1]) / 24; o = j * NT; wd = ((T0 + j * 3600) // 86400 + 4) % 7
            x[o] = sgn((r - m[j] / len(N)) / s, 3); x[o + 1] = sgn(e(4), 3); x[o + 2] = sgn(e(24), 2.5); x[o + 3] = sgn(e(168), 2); x[o + 4] = 1 if a > 0 and v[j] >= 5 * a else -1 if v[j] <= .1 * a else 0; x[o + 5] = 1 if v24 >= 2.5 * a else -1 if v24 <= .4 * a else 0
            x[o + 6] = sgn(M[j] - M[j - 4], .015); x[o + 7] = sgn(b[j] - b[j - 1], .008) if b else 0; q = math.sqrt(d24 / 24) / s; x[o + 8] = 1 if q >= 2 else -1 if q <= .35 else 0; x[o + 9] = 1 if hi[0] == j and j >= 480 else -1 if lo[0] == j and j >= 480 else 0; x[o + 10] = 1 if up >= 6 else -1 if dn >= 6 else 0; x[o + 11] = 1 if wd in (0, 6) else 0
        for k in HOR:
            for j in range(170, H - k - 1): f[k][j] = (math.exp(l[j + 1 + k] - l[j + 1]) - math.exp(M[j + 1 + k] - M[j + 1]))      # вход через час после того, как увидели: цену видимого часа взять нельзя
        X[c], F[c] = x, f
        if nap: time.sleep(nap)
    return {"монеты": N, "X": X, "F": F, "H": H, "T0": T0}

def has(x, j, sig):
    o = j * NT; return all(x[o + k] == s for k, s in sig)

def find(W, sig, lo=170, hi=None, gap=24):
    """Все часы, где у монеты есть это сочетание; монета не чаще раза в сутки. → [(монета, час)]"""
    o = []; hi = hi or W["H"]; k0, s0 = sig[0]
    for c in W["монеты"]:
        x = W["X"][c]; l = -99; col = x[k0::NT]
        for j in range(lo, hi):
            if col[j] == s0 and j - l >= gap and has(x, j, sig): o.append((c, j)); l = j
    return o

def tval(V):
    """V — [(сутки, доход)] → среднее, t с учётом связи внутри суток"""
    n = len(V)
    if n < 5: return (sum(x for _, x in V) / n if n else 0.0), 0.0
    m = sum(x for _, x in V) / n; B = collections.defaultdict(float)
    for d, x in V: B[d] += x - m
    k = len(B); s = math.sqrt(sum(b * b for b in B.values()) * k / (k - 1)) / n if k > 3 else 0.0; return m, m / s if s else 0.0

def study(W, sig, shift=0, late=0):
    """Первая половина выбирает сторону и срок, вторая решает. shift — пустышка: исход берётся из другого времени той же монеты."""
    E = find(W, sig, hi=W["H"] - 26 - late); H = W["H"]; mid = 170 + (H - 196) // 2
    def get(c, j, k): j = 170 + (j + late - 170 + shift) % (H - 196); v = W["F"][c][k][j]; return None if v != v else v
    A = [e for e in E if e[1] < mid - 24]; B = [e for e in E if e[1] >= mid]
    if len(E) < MINN or min(len(A), len(B)) < 12: return {"n": len(E), "итог": "мало"}
    best = None
    for k in HOR:
        m, t = tval([(j // 24, v) for c, j in A for v in [get(c, j, k)] if v is not None])
        if best is None or abs(t) > abs(best[2]): best = (k, 1 if m > 0 else -1, t, m)
    k, s, ta, ma = best; V = [(c, j // 24, s * v - COST) for c, j in B for v in [get(c, j, k)] if v is not None]
    if len(V) < 12: return {"n": len(E), "итог": "мало"}
    m, t = tval([v[1:] for v in V]); by = collections.Counter()
    for c, _, v in V: by[c] += v
    c0 = by.most_common(1)[0][0]; r = [v for c, _, v in V if c != c0]
    return {"n": len(E), "монет": len({c for c, _ in E}), "срок": k, "сторона": s, "до": round(s * ma - COST, 4), "после": round(m, 4), "t": round(t, 1), "верно": round(sum(v > -COST for *_, v in V) / len(V), 2), "без_лучшей": round(sum(r) / max(len(r), 1), 4), "лучшая": c0, "итог": "прошло" if m > 0 and t >= 2 and sum(r) > 0 else "нет"}

# ───────────── вопросы ─────────────
def key(sig): return "·".join(f"{TRAIT[k][0]}{'+' if s > 0 else '−'}" for k, s in sorted(sig))

def say(sig): return ", ".join(TRAIT[k][1] if s > 0 else TRAIT[k][2] for k, s in sorted(sig))

def tell(k): N = {TRAIT[i][0]: i for i in range(NT)}; return say([(N[x[:-1]], 1 if x[-1] == "+" else -1) for x in k.split("·")])

def notice(W, now):
    """Самые редкие сочетания двух черт в последнем закрытом часе."""
    H = W["H"]; cnt = collections.Counter(); tot = 0
    for c in W["монеты"]:
        x = W["X"][c]
        for j in range(170, H):
            o = j * NT; a = [(k, x[o + k]) for k in range(NT) if x[o + k]]; tot += 1
            for p in range(len(a)):
                for q in range(p): cnt[a[q], a[p]] += 1
    S = collections.defaultdict(list)
    for c in W["монеты"]:
        o = (H - 1) * NT; x = W["X"][c]; a = [(k, x[o + k]) for k in range(NT) if x[o + k]]
        for p in range(len(a)):
            for q in range(p): S[a[q], a[p]].append(c)
    o = [{"sig": list(s), "бит": round(math.log2(tot / cnt[s]), 1), "монеты": m[:6], "сейчас": len(m), "было": cnt[s]} for s, m in S.items()]; return sorted(o, key=lambda z: -weigh(z))

def weigh(z): return z["бит"] + 1.5 * math.log2(1 + min(z["сейчас"], 16)) + (3 if z.get("промах") else 0) + (4 if z.get("родитель") else 0)

def misses(W):
    """Промахи прогнозов из общего списка: какие черты были у монеты в час ошибки."""
    X = sys.modules.get("xmind"); o = []
    try: P = X.puzzles(30) if X else []
    except Exception: P = []
    for p in P:
        c = p.get("монета")
        if c not in W["X"] or not p.get("когда"): continue
        try: t = time.strptime(f"{p['когда']} {time.gmtime().tm_year}", "%d.%m %H:%M %Y"); j = (calendar.timegm(t) - 3 * 3600 - W["T0"]) // 3600 - 1
        except ValueError: continue
        if not 170 <= j < W["H"]: continue
        x = W["X"][c]; a = [(k, x[j * NT + k]) for k in range(NT) if x[j * NT + k]]
        if len(a) >= 2: o.append({"sig": a[:2], "бит": 6.0, "монеты": [c], "сейчас": 1, "было": 0, "промах": str(p.get("вопрос") or "")[:160]})
    return o

def ask(z, now):
    s = [tuple(q) for q in z["sig"]]; m = ", ".join(z["монеты"][:4]); w = say(s)
    q = {"id": key(s), "sig": s, "t": int(now), "бит": z["бит"], "сейчас": z["сейчас"], "монеты": z["монеты"], "статус": "ждёт", "глубина": z.get("глубина", 1), "попыток": 0, "видел": 1}
    q["вопрос"] = z.get("вопрос") or (f"Прогноз по {m} не сбылся, когда монета: {w}. Это случайность или так бывает всегда?" if z.get("промах") else f"{m}: {w}. Так бывает редко. Куда монеты идут после этого?")
    q["версии"] = ["это усталость: пойдёт обратно", "это начало: пойдёт дальше", "это случай: ничего не будет"]
    if z.get("родитель"): q["родитель"] = z["родитель"]
    if z.get("промах"): q["промах"] = z["промах"]
    return q

def intake(Z, now):
    """Новые вопросы в очередь. Закрытые не открываю, похожие считаю, а не повторяю."""
    Q = L.setdefault("очередь", []); D = L.setdefault("закрыто", {}); ids = {q["id"]: q for q in Q}; n = 0
    for z in Z:
        k = key([tuple(q) for q in z["sig"]])
        if k in ids: q = ids[k]; q["видел"] += 1; q["монеты"] = z["монеты"] or q["монеты"]; q["бит"] = max(q["бит"], z["бит"]); q["промах"] = z.get("промах") or q.get("промах"); continue
        if k in D: D[k]["видел"] = D[k].get("видел", 1) + 1; continue
        if z.get("было", 99) < RARE and not z.get("промах") and not z.get("родитель"):      # ответить пока нечем: коплю в коллекции, очередь не засоряю
            B = L.setdefault("редкости", {}); B[k] = {"t": int(now), "видел": (B.get(k) or {}).get("видел", 0) + 1, "монеты": z["монеты"], "бит": z["бит"], "было": z["было"]}
            if len(B) > 200: B.pop(min(B, key=lambda k: B[k]["t"]))
            continue
        (L.get("редкости") or {}).pop(k, None); q = ask(z, now); Q.append(q); ids[k] = q; n += 1
        if n >= 3: break                                                          # не больше трёх новых в час: иначе очередь растёт быстрее ответов
    if len(Q) > MAXQ: Q.sort(key=lambda q: -rank(q, now)); drop = [q for q in Q[MAXQ:] if q["статус"] == "ждёт"]; L["вытеснено"] = L.get("вытеснено", 0) + len(drop); L["очередь"] = [q for q in Q if q not in drop]
    return n

def rank(q, now): return weigh({"бит": q["бит"], "сейчас": q["сейчас"], "промах": q.get("промах"), "родитель": q.get("родитель")}) + min(math.log2(q["видел"]), 4) + min((now - q["t"]) / 86400, 5) * .5      # давно ждущий понемногу поднимается

def choose(now, n=2):
    """Продолжение начатого, потом самые весомые из остальных."""
    Q = [q for q in L.get("очередь") or [] if q["статус"] == "ждёт" or q["статус"] == "мало данных" and now >= q.get("снова", 0)]; o = sorted((q for q in Q if q.get("родитель")), key=lambda q: -rank(q, now))[:1]
    return o + sorted((q for q in Q if q not in o), key=lambda q: -rank(q, now))[:n - len(o)]

def child(W, q, r):
    """Прошло — «у кого сильнее?»: третья черта, которая лучше всего делит случаи первой половины."""
    if q["глубина"] >= DEEP: return None
    s = [tuple(x) for x in q["sig"]]; H = W["H"]; mid = 170 + (H - 196) // 2; E = [e for e in find(W, s, hi=mid - 24)]; have = {k for k, _ in s}; best = None
    for k in range(NT):
        if k in have: continue
        for z in (1, -1):
            a = [r["сторона"] * W["F"][c][r["срок"]][j] for c, j in E if W["X"][c][j * NT + k] == z and W["F"][c][r["срок"]][j] == W["F"][c][r["срок"]][j]]
            if len(a) >= 15 and (best is None or sum(a) / len(a) > best[0]): best = (sum(a) / len(a), (k, z))
    if not best: return None
    s2 = s + [best[1]]; return {"sig": s2, "бит": q["бит"] + 1, "монеты": q["монеты"], "сейчас": q["сейчас"], "глубина": q["глубина"] + 1, "родитель": q["id"], "вопрос": f"Ответ «{q['id']}» подтвердился на истории. Он сильнее, если ещё и так: {TRAIT[best[1][0]][1] if best[1][1] > 0 else TRAIT[best[1][0]][2]}?"}

def answer(W, q, now, rnd=random):
    """Одна проверка: ответ, пустышка рядом, следующий вопрос."""
    s = [tuple(x) for x in q["sig"]]; r = study(W, s); q["попыток"] += 1; q["проверен"] = int(now); q["ответ"] = r
    if r["итог"] == "мало":
        q["статус"] = "мало данных"; q["снова"] = int(now + WAIT); q["почему"] = f"случаев {r['n']}, нужно {MINN}"
        if q["попыток"] >= 3: shut(q, "за месяц ожидания случаев так и не хватило", now)
        return q
    L["проверок"] = L.get("проверок", 0) + 1; f = study(W, s, shift=rnd.randint(100, 400)); P = L.setdefault("пустышка", [0, 0]); P[0] += 1; P[1] += f["итог"] == "прошло"; L["прошло"] = L.get("прошло", 0) + (r["итог"] == "прошло")
    if r["итог"] == "прошло":
        z = study(W, s, late=1)
        if z.get("после") is None or z["после"] <= 0 or z["сторона"] != r["сторона"]: return shut(q, "на час позже знак не держится: это удача одной границы", now)
        q["статус"] = "живой экзамен"; q["живые"] = []; q["почему"] = f"{'вверх' if r['сторона'] > 0 else 'вниз'} против рынка за {r['срок']} ч, на второй половине {pc(r['после'])} после издержек, t {r['t']}"; k = child(W, q, r)
        if k and key(k["sig"]) not in L.setdefault("закрыто", {}) and all(x["id"] != key(k["sig"]) for x in L["очередь"]): L["очередь"].append(ask(k, now))
        return q
    return shut(q, "первая половина месяца обещала, вторая не подтвердила" if r["до"] > 0 else "движения не хватает на издержки", now)

def think(W, now, need=2, tries=12):
    """Две настоящие проверки за обход. Вопрос, на который случаев не хватает, откладывается и места не занимает."""
    o = []
    for _ in range(tries):
        z = [q for q in choose(now, 1)]
        if not z: break
        o.append(answer(W, z[0], now))
        if sum(q["статус"] != "мало данных" for q in o) >= need: break
    return o

def shut(q, why, now):
    q["статус"] = "закрыто"; q["почему"] = why; r = q.get("ответ") or {}; L.setdefault("закрыто", {})[q["id"]] = {"t": int(now), "вопрос": q["вопрос"], "почему": why, "ответ": {k: r.get(k) for k in ("n", "срок", "сторона", "до", "после", "t")}, "родитель": q.get("родитель"), "видел": q["видел"], "живых": len(q.get("живые") or [])}
    L["очередь"] = [x for x in L.get("очередь") or [] if x["id"] != q["id"]]
    if len(L["закрыто"]) > 1500: k = min(L["закрыто"], key=lambda k: L["закрыто"][k]["t"]); L["закрыто"].pop(k)
    return q

def live(W, now):
    """Живой экзамен: случай пишется в час, когда виден, сверяется по свечам в срок."""
    H = W["H"]
    for q in [q for q in L.get("очередь") or [] if q["статус"] == "живой экзамен"]:
        s = [tuple(x) for x in q["sig"]]; r = q["ответ"]; V = q["живые"]; k = r["срок"]
        for c in W["монеты"]:
            if has(W["X"][c], H - 1, s) and not any(v["c"] == c and now - v["t"] < 86400 for v in V): V.append({"c": c, "t": W["T0"] + (H - 1) * 3600})
        for v in V:
            j = (v["t"] - W["T0"]) // 3600
            if "и" not in v and 0 <= j < H - k - 1 and c_ok(W, v["c"]): f = W["F"][v["c"]][k][j]; v["и"] = None if f != f else round(r["сторона"] * f - COST, 4)
        D = [(v["t"] // 86400, v["и"]) for v in V if v.get("и") is not None]
        if len(D) >= LIVE_N:
            m, t = tval(D); q["живой_итог"] = {"n": len(D), "остаётся": round(m, 4), "t": round(t, 1)}
            if m > 0 and t >= 2: q["статус"] = "держится вживую"; q["почему"] = f"вживую {len(D)} случаев, {pc(m)} после издержек, t {t:.1f}"
            elif len(D) >= 3 * LIVE_N or m <= 0: shut(q, f"вживую не подтвердилось: {len(D)} случаев, {pc(m)}", now)

def c_ok(W, c): return c in W["F"]

def honest():
    a, (n, b) = L.get("прошло", 0), L.get("пустышка") or [0, 0]
    if n < 20: return f"Проверок с ответом {n}: судить о самом двигателе рано, нужно 20."
    return f"Настоящих вопросов прошло {a} из {n}, пустышек {b} из {n}. " + ("Двигатель пока ловит шум: пустышки проходят не реже." if b >= a else "Настоящие проходят чаще пустышек.")

def step(now=None, C=None, nap=.02):
    """Раз в час, через 8 минут после закрытия часа: свечи уже собраны, живые модули отработали."""
    now = now or time.time(); h = int(now) // 3600 * 3600
    if L.get("h") == h or now - h < 480: return False
    C = C if C is not None else dict(getattr(sys.modules.get("xfree"), "CACHE", None) or {}); C = {c: d for c, d in C.items() if len(d["t"]) and int(d["t"][-1]) == h - 3600}; W = world(C, h, nap)
    if not W: L["err"] = f"свечей мало: {len(C)}"; return False
    with LOCK:
        live(W, now); Z = notice(W, now); L["странное"] = Z[:8]; intake(misses(W)[:2] + Z, now); q_ = think(W, now); L.update(h=h, t=int(now), монет=len(W["монеты"]), думал=[q["id"] for q in q_]); L.pop("err", None)
        J = L.setdefault("дневник", []); J += [{"t": int(now), "id": q["id"], "вопрос": q["вопрос"], "статус": q["статус"], "почему": q.get("почему")} for q in q_]; L["дневник"] = J[-300:]
    log.info("xcurio: монет %s, очередь %s, закрыто %s, проверено %s", L["монет"], len(L["очередь"]), len(L.get("закрыто") or {}), L["думал"]); return True

# ───────────── хранение ─────────────
KEEP = ("очередь", "закрыто", "дневник", "проверок", "прошло", "пустышка", "вытеснено", "h", "t", "монет", "думал", "странное", "редкости")
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'curio_v1'", fetch=True); L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1

def save():
    if not L.get("loaded"): return
    with LOCK: js = json.dumps({k: L[k] for k in KEEP if k in L}, ensure_ascii=False)
    xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('curio_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def loop():
    time.sleep(420)
    while not L.get("loaded"):
        try: load()
        except Exception as e: L["err"] = f"загрузка: {type(e).__name__}"; log.exception("xcurio load"); time.sleep(60)
    while True:
        try:
            if step(): save()
        except Exception as e: L["err"] = f"шаг: {type(e).__name__}"; log.exception("xcurio step"); time.sleep(600)
        time.sleep(60)

# ───────────── страницы ─────────────
def ok(): return request.args.get("t") == mm.STATS_TOKEN
def esc(x): return html.escape(str(x), quote=True)
MARK = {"ждёт": "❔", "мало данных": "⏳", "живой экзамен": "🟡", "держится вживую": "✅", "закрыто": "❌"}

def status():
    if not L.get("t"): return "Первый обход ещё не прошёл: он бывает раз в час." + (f" {L['err']}." if L.get("err") else "")
    return f"Обход {lt(L['t'])} Мск, монет {L['монет']}. В очереди {len(L.get('очередь') or [])}, закрыто {len(L.get('закрыто') or {})}, проверок {L.get('проверок', 0)}." + (f" Сбой: {L['err']}." if L.get("err") else "")

def brief():
    if not ON: return "выключен (XCURIO_ON=0)"
    now = time.time(); Q = sorted(L.get("очередь") or [], key=lambda q: -rank(q, now)); o = [f"🔎 ЛЮБОПЫТСТВО · {VERSION}", status(), honest(), ""]
    o += [f"{MARK[q['статус']]} {q['вопрос']} {('— ' + q['почему']) if q.get('почему') else ''}" for q in Q[:10]]; J = (L.get("дневник") or [])[-6:][::-1]; return "\n".join(o + ["", "Последние ответы:"] + [f"{MARK[j['статус']]} {lt(j['t'])} {j['вопрос']} — {j['почему']}" for j in J])

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.m{opacity:.75;font-size:15px}</style>"

def block(q):
    r = q.get("ответ") or {}; v = q.get("живые") or []; n = sum(x.get("и") is not None for x in v)
    return (f"<div class=c>{MARK[q['статус']]} <b>{esc(q['вопрос'])}</b><div class=m>{esc(q['статус'])} · задан {lt(q['t'])} Мск · редкость {q['бит']} бит · встречал {q['видел']} раз{' · продолжение «' + esc(q['родитель']) + '»' if q.get('родитель') else ''}</div>" + (f"Ответ: {esc(q['почему'])}. " if q.get("почему") else f"Версии: {esc('; '.join(q['версии']))}.")
            + (f"<br>Случаев на истории {r['n']}, вживую {n} из {LIVE_N}." if v else "") + "</div>")

@mm.app.route("/curio")
def curio_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        Q = sorted(L.get("очередь") or [], key=lambda q: -rank(q, now)); a = [q for q in Q if q["статус"] in ("живой экзамен", "держится вживую")]; w = [q for q in Q if q not in a]
        b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Очередь загадок</title>" + CSS + f"<h1>Очередь загадок</h1><div class=m>{esc(status())} {esc(honest())} Вопросы рождает сама система, без ИИ. Сделок нет.</div>"
        b += "<h2>Прошли историю, сдают живой экзамен</h2>" + ("".join(block(q) for q in a) or "<p>Пока ни одного. Это нормально: почти все странности оказываются случайностью.</p>")
        b += "<h2>Ждут ответа</h2>" + ("".join(block(q) for q in w[:15]) or "<p>Очередь пуста.</p>") + (f"<p class=m>Ещё {len(w) - 15}: /curio/log</p>" if len(w) > 15 else "")
        B = sorted((L.get("редкости") or {}).items(), key=lambda x: (-x[1]["t"], -x[1]["бит"]))[:8]
        if B: b += "<h2>Коллекция редкостей</h2><p class=m>Так ещё почти не бывало, проверить нечем. Коплю случаи.</p>" + "".join(f"<p>{esc(', '.join(v['монеты'][:4]))}: {esc(tell(k))} <span class=m>({v['было']} часов за месяц)</span></p>" for k, v in B)
        b += "<h2>Последние ответы</h2>" + "".join(f"<p>{MARK[j['статус']]} <b>{esc(j['вопрос'])}</b><br>{esc(j['почему'])} <span class=m>({lt(j['t'])} Мск)</span></p>" for j in (L.get("дневник") or [])[-12:][::-1])
        b += "<h2>Большие вопросы: нужны исследование или новые данные</h2>" + "".join(f"<div class=c><b>{esc(q)}</b><br>{esc(t)}<div class=m>{esc(s)}</div></div>" for q, t, s in BIG)
    return b

@mm.app.route("/curio/brief")
def curio_brief():
    if not ok(): return "forbidden", 403
    with LOCK: return brief(), 200, {"Content-Type": "text/plain; charset=utf-8"}

@mm.app.route("/curio/log")
def curio_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "состояние": status(), "честность": honest(), "очередь": L.get("очередь") or [], "закрыто": L.get("закрыто") or {}, "дневник": (L.get("дневник") or [])[::-1], "странное_сейчас": L.get("странное"), "редкости": L.get("редкости") or {}, "большие": BIG})

if ON:
    threading.Thread(target=loop, daemon=True, name="xcurio").start()
