"""КАРТА-1 №2, №3, №4, №9 (17.12): межмонетные портфели на перпах Gate — недельный ребаланс, после всех издержек.

Что проверяется (у всех: лонг 10 монет / шорт 10 монет, по 0,5 капитала на ногу, ребаланс в понедельник 00:00 UTC):
  №2 XS7 / XS28 / XS84 — доходность за 7 / 28 / 84 дня: победители против проигравших. Сторона не задана теорией
     (в работах крипто — моментум 1–4 недели и разворот дальше месяца; есть и краткий разворот) → знак берётся с поиска.
  №3 MAX7 / MAX28 — «лотерейные» монеты: самый большой дневной рост за 7 / 28 дней. Шорт самых «лотерейных», лонг самых
     спокойных (толпа переплачивает за лотерейный билет) — сторона задана заранее.
  №4 RSJ7 / RSJ28 — перекос скачков по 4-часовым ходам: (вверх² − вниз²)/(все²) за 7 / 28 дней → знак с поиска.
  №9 CTREND — трендовый фактор: 7 скользящих средних цены (3…200 дн) / цена, ранги по монетам; вес каждой — средний
     наклон недельных регрессий за прошлые 52 недели (только уже известные недели). Лонг лучших прогнозов.
ИСПОЛНИМОСТЬ НА GATE (до данных):
  Монеты — перпы USDT Gate со средним оборотом ≥ $5 млн/сутки за 28 дней до ребаланса и ≥ 30 дней истории. Вход и выход —
  открытие дневной свечи понедельника. Издержки на оборот: тейкер 0,05% + проскальзывание 0,03% (оборот ≥ $100 млн),
  0,08% (≥ $20 млн), 0,15% (меньше). Фандинг — фактический по каждой позиции за неделю. Итог — на капитал.
  Время 2021-01 → сейчас; граница поиска 70% недель. Мера и итог — чистая недельная доходность портфеля (t по неделям).
  Ошибка выжившего: снятые с торгов перпы Gate в API не видны — записывается как оговорка (для лонга проигравших завышает итог).
"""
import math, time, datetime as dt, collections
from concurrent.futures import ThreadPoolExecutor
import warnings
import numpy as np
import mapkit as K
warnings.filterwarnings("ignore")

PLAN = {"№": [2, 3, 4, 9], "проверок": 8,
        "что": "XS7, XS28, XS84 (знак с поиска), MAX7, MAX28 (шорт лотерейных), RSJ7, RSJ28 (знак с поиска), CTREND — недельные портфели 10/10 после издержек и фандинга"}
D0 = int(dt.datetime(2020, 9, 1, tzinfo=dt.timezone.utc).timestamp())
START = int(dt.datetime(2021, 1, 4, tzinfo=dt.timezone.utc).timestamp())     # понедельник
DAY, WEEK = 86400, 7 * 86400
NLEG, MINVOL, FEE = 10, 5e6, 0.0005
MAS = (3, 5, 10, 20, 50, 100, 200)

def slip(v):
    return 0.0003 if v >= 1e8 else (0.0008 if v >= 2e7 else 0.0015)

def main(out):
    t0 = time.time(); now = int(time.time()) // DAY * DAY
    cs = [x["name"] for x in K.contracts()]
    K.log("перпов USDT:", len(cs))
    with ThreadPoolExecutor(6) as ex:
        dd = dict(zip(cs, ex.map(lambda c: K.fut_candles(c, "1d", D0, now + DAY), cs)))
    days = np.arange(D0, now + DAY, DAY); nd = len(days); idx = {int(t): i for i, t in enumerate(days)}
    O = np.full((len(cs), nd), np.nan); C = O.copy(); V = O.copy(); MX = O.copy()
    for j, c in enumerate(cs):
        for t, (o, h, l, cl, v) in dd[c].items():
            i = idx.get(int(t))
            if i is not None: O[j, i], C[j, i], V[j, i] = o, cl, v
    K.log("дневки загружены", f"{time.time() - t0:.0f} с")
    with np.errstate(invalid="ignore", divide="ignore"):
        R1 = C / np.concatenate([np.full((len(cs), 1), np.nan), C[:, :-1]], axis=1) - 1     # дневной ход
    weeks = [t for t in range(START, now - WEEK + 1, WEEK)]
    def at(t): return idx[int(t)]
    # ── вселенная и признаки на каждый ребаланс ──
    U = {}
    for T in weeks:
        i = at(T)
        if i < 200: continue
        vol28 = np.nanmean(V[:, i - 28:i], axis=1)
        hist = np.sum(np.isfinite(C[:, :i]), axis=1)
        ok = (vol28 >= MINVOL) & (hist >= 30) & np.isfinite(O[:, i]) & np.isfinite(C[:, i - 1])
        U[T] = np.flatnonzero(ok)
    ever = sorted({int(j) for v in U.values() for j in v})
    K.log("недель:", len(U), "монет хоть раз во вселенной:", len(ever))
    # 4-часовые свечи — только для монет из вселенной (для RSJ)
    with ThreadPoolExecutor(6) as ex:
        h4 = dict(zip(ever, ex.map(lambda j: K.fut_candles(cs[j], "4h", START - 30 * DAY, now + DAY), ever)))
    K.log("4ч загружены", f"{time.time() - t0:.0f} с")
    H4 = {}
    for j, x in h4.items():
        ks = sorted(x); H4[j] = (np.array(ks, dtype=np.int64), np.log(np.array([x[t][3] for t in ks], float)))
    def rsj(j, a, b):
        ts_, lc = H4.get(j, (np.array([], dtype=np.int64), np.array([])))
        i0, i1 = np.searchsorted(ts_, a), np.searchsorted(ts_, b)
        if i1 - i0 < 0.8 * (b - a) / 14400: return np.nan
        r = np.diff(lc[i0:i1]); up = float(np.sum(r[r > 0] ** 2)); dn = float(np.sum(r[r < 0] ** 2))
        return (up - dn) / (up + dn) if up + dn > 0 else np.nan
    # ── сигналы ──
    SIG = collections.defaultdict(dict)        # имя → T → {j: значение}
    CT_X, CT_R = {}, {}
    for T in sorted(U):
        i = at(T); u = U[T]
        p = C[:, i - 1]
        with np.errstate(invalid="ignore", divide="ignore"):
            for name, w in (("XS7", 7), ("XS28", 28), ("XS84", 84)):
                v = p / C[:, i - 1 - w] - 1
                SIG[name][T] = {int(j): float(v[j]) for j in u if np.isfinite(v[j])}
            for name, w in (("MAX7", 7), ("MAX28", 28)):
                seg = R1[:, i - w:i]
                v = np.where(np.sum(np.isfinite(seg), axis=1) >= 0.8 * w, np.nanmax(np.where(np.isfinite(seg), seg, -9), axis=1), np.nan)
                SIG[name][T] = {int(j): float(v[j]) for j in u if np.isfinite(v[j])}
            for name, w in (("RSJ7", 7), ("RSJ28", 28)):
                SIG[name][T] = {int(j): v for j in u for v in [rsj(int(j), T - w * DAY, T)] if np.isfinite(v)}
            X = []
            for n in MAS:
                ma = np.nanmean(C[:, max(0, i - n):i], axis=1)
                X.append(ma / p)
            X = np.vstack(X).T                                      # монеты × 7
            CT_X[T] = {int(j): X[j] for j in u}
            nxt = at(T + WEEK) if T + WEEK in idx else None
            if nxt is not None:
                CT_R[T] = {int(j): float(O[j, nxt] / O[j, i] - 1) for j in u if np.isfinite(O[j, nxt]) and O[j, i] > 0}
    def rankmat(M):
        """Ранги по монетам в каждом столбце → [−0,5; 0,5]."""
        return M.argsort(axis=0).argsort(axis=0) / max(len(M) - 1, 1) - 0.5
    # CTREND: наклоны недельных регрессий; прогноз — средние наклоны прошлых 52 известных недель
    BETA = {}
    for T in sorted(CT_X):
        if T not in CT_R: continue
        js = [j for j in CT_X[T] if j in CT_R[T] and np.all(np.isfinite(CT_X[T][j]))]
        if len(js) < 30: continue
        Z = rankmat(np.vstack([CT_X[T][j] for j in js]))
        y = np.array([CT_R[T][j] for j in js]); y = np.clip(y, -0.9, 3.0)
        Z1 = np.column_stack([np.ones(len(js)), Z])
        BETA[T] = np.linalg.lstsq(Z1, y, rcond=None)[0][1:]
    for T in sorted(CT_X):
        past = [BETA[s] for s in BETA if T - 52 * WEEK <= s <= T - WEEK]
        if len(past) < 26: continue
        b = np.mean(past, axis=0)
        js = [j for j in CT_X[T] if np.all(np.isfinite(CT_X[T][j]))]
        if len(js) < 30: continue
        Z = rankmat(np.vstack([CT_X[T][j] for j in js]))
        SIG["CTREND"][T] = dict(zip(js, (Z @ b).tolist()))
    # ── портфели: выбор ног ──
    def legs(sig, T, side):
        """side +1: лонг верхних, шорт нижних; −1 — наоборот. → {j: вес}"""
        s = sig.get(T) or {}
        if len(s) < 3 * NLEG: return None
        order = sorted(s, key=lambda j: s[j])
        lo, hi = order[:NLEG], order[-NLEG:]
        w = {}
        for j in hi: w[j] = w.get(j, 0) + side * 0.5 / NLEG
        for j in lo: w[j] = w.get(j, 0) - side * 0.5 / NLEG
        return w
    STRATS = {"XS7": (2, "two"), "XS28": (2, "two"), "XS84": (2, "two"), "MAX7": (3, -1), "MAX28": (3, -1),
              "RSJ7": (4, "two"), "RSJ28": (4, "two"), "CTREND": (9, 1)}
    W = {}
    for name, (num, sd) in STRATS.items():
        for side in ((1, -1) if sd == "two" else (sd,)):
            W[(name, side)] = {T: legs(SIG[name], T, side) for T in sorted(U)}
    need = collections.defaultdict(lambda: [10 ** 12, 0])
    for wt in W.values():
        for T, w in wt.items():
            for j in (w or {}):
                need[j][0] = min(need[j][0], T); need[j][1] = max(need[j][1], T + WEEK)
    K.log("монет в ногах:", len(need), "— загружаю фандинг", f"{time.time() - t0:.0f} с")
    with ThreadPoolExecutor(6) as ex:
        FU = dict(zip(list(need), ex.map(lambda j: K.funding(cs[j], need[j][0] - DAY, need[j][1] + DAY), list(need))))
    K.log("фандинг загружен", f"{time.time() - t0:.0f} с")
    # ── доходность по неделям ──
    def run(wt):
        rows, prev = [], {}
        for T in sorted(wt):
            w = wt[T]
            if not w: prev = {}; continue
            i = at(T); i2 = idx.get(T + WEEK)
            if i2 is None: continue
            gross = fund = 0.0
            for j, x in w.items():
                o0, o1 = O[j, i], O[j, i2]
                if not np.isfinite(o1):                      # снят с торгов внутри недели — последнее закрытие
                    seg = C[j, i:i2]; o1 = seg[np.isfinite(seg)][-1] if np.isfinite(seg).any() else o0
                gross += x * (o1 / o0 - 1)
                fund += x * K.fund_sum(FU.get(j, []), T, T + WEEK)     # лонг (x>0) платит положительную ставку
            vol28 = np.nanmean(V[:, i - 28:i], axis=1)
            keys = set(w) | set(prev)
            cost = sum(abs(w.get(j, 0) - prev.get(j, 0)) * (FEE + slip(vol28[j] if np.isfinite(vol28[j]) else 0)) for j in keys)
            net = gross - fund - cost
            rows.append((T, net, net, gross, fund, cost)); prev = w
        return rows
    allT = sorted(U); cut = allT[0] + K.CUT * (allT[-1] - allT[0])
    tests, info = [], {}
    for name, (num, sd) in STRATS.items():
        R = {side: run(W[(name, side)]) for side in ((1, -1) if sd == "two" else (sd,))}
        for side, rr in R.items():
            if rr:
                info[f"{name}{'+' if side > 0 else '-'}"] = {"недель": len(rr), "валовая_%": round(100 * float(np.mean([r[3] for r in rr])), 3),
                                                            "фандинг_%": round(100 * float(np.mean([r[4] for r in rr])), 3),
                                                            "издержки_%": round(100 * float(np.mean([r[5] for r in rr])), 3)}
        base = {side: [r[:3] for r in rr] for side, rr in R.items()}
        title = {"XS7": "Победители/проигравшие 7 дн", "XS28": "Победители/проигравшие 28 дн", "XS84": "Победители/проигравшие 84 дн",
                 "MAX7": "Лотерейные 7 дн → шорт", "MAX28": "Лотерейные 28 дн → шорт", "RSJ7": "Перекос скачков 7 дн",
                 "RSJ28": "Перекос скачков 28 дн", "CTREND": "Трендовый фактор"}[name]
        if sd == "two":
            tst = K.two_sided(name, num, title, {1: base[1], -1: base[-1]}, cut, period=WEEK)
            tst["сторона"] = tst["сторона"].replace("лонг", "лонг верхних").replace("шорт", "лонг нижних")
        else:
            tst = K.test(name, num, title, base[sd], cut, period=WEEK, side="задана заранее")
        tst["мера"] = "чистая недельная доходность портфеля на капитал"
        tests.append(tst)
    K.save(out, "m_xs", PLAN, tests, {"перпов": len(cs), "монет_во_вселенной": len(ever), "недель": len(U),
                                       "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)), "разбивка": info,
                                       "оговорка": "снятые с торгов перпы Gate в API не видны (ошибка выжившего)",
                                       "секунд": round(time.time() - t0)})

if __name__ == "__main__":
    main("out/m_xs")
