"""ТЕЙК-1 (16.12, решение владельца): можно ли правилом повторить ручные выходы владельца — тейк или «скользящий» выход
для корейской ПЕРЕПЛАТЫ и корейского ПАМПА (сейчас у обоих тейка нет: выход по времени или стопу).

ПРЕДРЕГИСТРАЦИЯ (зафиксировано до данных):
  Данные: часовые свечи Upbit и Bithumb (KRW, если Bithumb отвечает серверам GitHub) и фьючерсов Gate (USDT) с 01.10.2025,
  история фандинга Gate. Сигналы — как в живом xupbit v3.3:
    памп: на Upbit/Bithumb оборот часа ≥ 5× средний час за 7 дн и ≥ $300 тыс., цена за час ≥ +3% и на 2 п.п. больше Gate за тот же
          час, цена там/на Gate 0,8–1,25, обе площадки ≥ 14 дн, оборот Gate за сутки ≥ $1 млн, монета раз в сутки, пропуск при
          фандинге шорта хуже −2% в сутки (за прошлые сутки или по последней ставке × 3). Вход — закрытие часа после
          часа-сигнала. Держим 72 ч, стоп +20% (по high часа, проскальзывание 1%).
    переплата: каждый час цена в Корее / (курс USDT там × цена Gate) − 1 по монетам с оборотом Gate ≥ $1 млн за сутки (≥ 20 монет),
          сверх медианы ≥ 2% и < 50%, монета на бирже раз в сутки. Вход — закрытие того же часа (как живой бот, который смотрит
          раз в 5 мин; часовые свечи — приближение). Держим 24 ч, стоп +15%.
  Издержки: 0,4% на круг + фактический фандинг Gate за удержание (шорт получает положительную ставку, платит отрицательную).
  Варианты выхода (7): база (без тейка); тейк 3 / 5 / 8 / 12 / 20%; скользящий «после +5% — выход при отскоке на 3% от лучшей
  цены», «после +10% — при отскоке на 5%». В одном часе стоп проверяется раньше тейка (худший случай).
  Мера: разница с базой по той же сделке (парная), t по неделям. Время сигналов делится 60/40: вариант выбирается на первых
  60% (лучшая средняя разница с t > 0), один раз проверяется на последних 40%: разница > 0, t ≥ 2, обе половины проверки > 0,
  и сам вариант в плюсе. Порог «сильно уже на поиске» — Бонферрони на 14 проверок (|t| ≥ 2,91). Страховка от заглядывания:
  база переплаты со входом на час позже.
"""
import os, json, math, time, statistics as st, collections, datetime as dt
import requests
from concurrent.futures import ThreadPoolExecutor
import numpy as np

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
START = int(dt.datetime(2025, 10, 1, tzinfo=dt.timezone.utc).timestamp())
END = int(time.time()) // 3600 * 3600 - 3600
NH = (END - START) // 3600 + 1
GT = "https://api.gateio.ws/api/v4/futures/usdt"
KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}
FEE, SLIP = 0.004, 0.01
VARS = [("база", None), ("тейк 3%", ("tp", 0.03)), ("тейк 5%", ("tp", 0.05)), ("тейк 8%", ("tp", 0.08)),
        ("тейк 12%", ("tp", 0.12)), ("тейк 20%", ("tp", 0.20)), ("скольз. +5%/3%", ("tr", 0.05, 0.03)),
        ("скольз. +10%/5%", ("tr", 0.10, 0.05))]
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s); print(s, flush=True)

def get(url, **p):
    for i in range(6):
        try:
            r = S.get(url, params=p, timeout=30)
            if r.status_code == 429:
                time.sleep(1.5 * (i + 1)); continue
            if r.status_code != 200:
                return None
            return r.json()
        except Exception:
            time.sleep(2 * (i + 1))
    return None

def ix(t):
    return (int(t) - START) // 3600

# ───────── загрузка ─────────
def kr_candles(src, coin):
    """→ (close[NH], vol_krw[NH]) или None."""
    c = np.full(NH, np.nan); v = np.zeros(NH); to = None; got = 0
    while True:
        p = {"market": f"KRW-{coin}", "count": 200}
        if to: p["to"] = to
        d = get(f"{KR[src]}/candles/minutes/60", **p)
        if not isinstance(d, list) or not d: break
        first = None
        for x in d:
            t = int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())
            first = t if first is None else min(first, t)
            i = ix(t)
            if 0 <= i < NH:
                c[i] = float(x["trade_price"]); v[i] = float(x.get("candle_acc_trade_price") or 0); got += 1
        if first is None or first <= START or len(d) < 200: break
        to = dt.datetime.fromtimestamp(first, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        time.sleep(0.11)
    return (c, v) if got else None

def gate_candles(coin):
    """→ (high, low, close, vol_usd) по часам или None. Свечи — с запасом 15 дн до START (возраст, средний оборот)."""
    a0 = START
    h = np.full(NH, np.nan); l = np.full(NH, np.nan); c = np.full(NH, np.nan); v = np.zeros(NH); got = 0
    a = a0
    while a <= END:
        b = min(END, a + 1900 * 3600)
        d = get(f"{GT}/candlesticks", contract=f"{coin}_USDT", interval="1h", **{"from": a, "to": b})
        for x in d or []:
            i = ix(int(x["t"]))
            if 0 <= i < NH:
                h[i], l[i], c[i] = float(x["h"]), float(x["l"]), float(x["c"]); v[i] = float(x.get("sum") or 0); got += 1
        a = b + 3600
        time.sleep(0.05)
    return (h, l, c, v) if got else None

def gate_first(coin):
    """Время первой свечи Gate (для возраста фьючерса): дневные свечи за всё время."""
    d = get(f"{GT}/candlesticks", contract=f"{coin}_USDT", interval="1d", **{"from": START - 400 * 86400, "to": START + 30 * 86400})
    return min((int(x["t"]) for x in d), default=None) if isinstance(d, list) and d else None

def funding(coin):
    """[(t, r)] — история ставок фандинга Gate за период."""
    out, a = {}, START - 2 * 86400
    while a < END:
        d = get(f"{GT}/funding_rate", contract=f"{coin}_USDT", limit=1000, **{"from": a, "to": END})
        if not isinstance(d, list) or not d: break
        for x in d: out[int(x["t"])] = float(x["r"])
        mx = max(int(x["t"]) for x in d)
        if mx <= a or len(d) < 1000: break
        a = mx + 1
    return sorted(out.items())

# ───────── сделка ─────────
def fund_sum(F, t0, t1):
    return sum(r for t, r in F if t0 < t <= t1)

def simulate(g, F, ie, hold, sl, var):
    """Шорт: вход по close часа ie, далее свечи ie+1…ie+hold. → доходность на сумму позиции (после издержек и фандинга)."""
    h, l, c = g[0], g[1], g[2]
    if ie + hold >= NH or not np.isfinite(c[ie]): return None
    p0 = c[ie]; best = p0; act = False; exit_r = None; k_exit = hold
    for k in range(1, hold + 1):
        j = ie + k
        if not (np.isfinite(h[j]) and np.isfinite(l[j]) and np.isfinite(c[j])): return None
        if h[j] >= p0 * (1 + sl):                                   # стоп — первым (худший случай)
            exit_r, k_exit = -(sl + SLIP), k; break
        if var and var[0] == "tr" and act and h[j] >= best * (1 + var[2]):
            exit_r, k_exit = 1 - best * (1 + var[2]) / p0, k; break
        best = min(best, l[j])
        if var and var[0] == "tr" and not act and best <= p0 * (1 - var[1]): act = True
        if var and var[0] == "tp" and l[j] <= p0 * (1 - var[1]):
            exit_r, k_exit = var[1], k; break
    if exit_r is None: exit_r = 1 - c[ie + hold] / p0
    t_in = START + (ie + 1) * 3600; t_out = START + (ie + k_exit + 1) * 3600       # закрытие свечи = начало следующей
    return float(exit_r - FEE + fund_sum(F, t_in, t_out))

# ───────── статистика ─────────
def wk(t): return int(t) // (7 * 86400)

def cl_t(xs, ts):
    n = len(xs)
    if n < 3: return 0.0
    m = sum(xs) / n; g = collections.defaultdict(float)
    for x, t in zip(xs, ts): g[wk(t)] += x - m
    se = math.sqrt(sum(v * v for v in g.values())) / n
    return round(m / se, 2) if se > 0 else 0.0

def summ(rows, name):
    """rows: [(t, {вариант: r})] → таблица по вариантам: среднее, в плюсе, разница с базой и её t, половины."""
    out = {}
    if not rows: return out
    ts = [t for t, _ in rows]; h = len(rows) // 2
    for v, _ in VARS:
        xs = [R[v] for _, R in rows]; ds = [R[v] - R["база"] for _, R in rows]
        out[v] = {"n": len(xs), "ср_%": round(100 * st.mean(xs), 2), "в_плюсе_%": round(100 * sum(x > 0 for x in xs) / len(xs)),
                  "t": cl_t(xs, ts), "разница_с_базой_%": round(100 * st.mean(ds), 2), "t_разницы": cl_t(ds, ts),
                  "половины_разницы_%": [round(100 * st.mean(ds[:h]), 2) if h else None, round(100 * st.mean(ds[h:]), 2)]}
    return out

def verdict(rows, kind):
    rows = sorted(rows, key=lambda r: r[0])
    if len(rows) < 30: return {"вердикт": f"мало сигналов ({len(rows)})"}
    cut = rows[int(0.6 * len(rows))][0]
    se, cl = [r for r in rows if r[0] < cut], [r for r in rows if r[0] >= cut]
    S1 = summ(se, "поиск")
    cand = [(v, s) for v, s in S1.items() if v != "база" and s["t_разницы"] > 0]
    res = {"граница": time.strftime("%d.%m.%Y", time.gmtime(cut)), "поиск": S1, "сделок_поиск": len(se), "сделок_проверка": len(cl)}
    if not cand:
        res["вердикт"] = "❌ на поиске ни один тейк не лучше выхода по времени"; return res
    best = max(cand, key=lambda x: x[1]["разница_с_базой_%"])[0]
    res["выбран"] = best
    res["сильно_на_поиске"] = bool(abs(S1[best]["t_разницы"]) >= 2.91)
    C = summ(cl, "проверка"); res["проверка"] = C                  # закрытая часть — смотрим один раз, после выбора
    c = C[best]
    ok = c["разница_с_базой_%"] > 0 and c["t_разницы"] >= 2.0 and all((x or 0) > 0 for x in c["половины_разницы_%"]) and c["ср_%"] > 0
    res["вердикт"] = (f"✅ {best} лучше выхода по времени и на проверке" if ok else
                      f"❌ {best}: на проверке не подтвердился (разница {c['разница_с_базой_%']:+.2f}%, t {c['t_разницы']})")
    return res

def by_month(rows, v):
    m = collections.defaultdict(list)
    for t, R in rows: m[time.strftime("%Y-%m", time.gmtime(t))].append(R[v])
    return {k: [len(x), round(100 * st.mean(x), 2)] for k, x in sorted(m.items())}

# ───────── основа ─────────
def main(out):
    os.makedirs(out, exist_ok=True); t_start = time.time()
    gc = {x["name"][:-5] for x in (get(f"{GT}/contracts") or []) if x["name"].endswith("_USDT")}
    lists = {}
    for src in KR:
        d = get(f"{KR[src]}/market/all")
        lists[src] = sorted({m["market"][4:] for m in d if m["market"].startswith("KRW-")} & gc) if isinstance(d, list) else []
        log(src, "монет с фьючерсом Gate:", len(lists[src]), "" if d else "— биржа не отвечает серверам GitHub")
    coins = sorted(set(lists["upbit"]) | set(lists["bithumb"]))
    G = {}
    def gj(c):
        try: G[c] = gate_candles(c)
        except Exception as e: G[c] = None; log('gate', c, str(e)[:80])
    with ThreadPoolExecutor(4) as ex: list(ex.map(gj, coins + ["BTC"]))
    log("Gate свечи:", sum(1 for v in G.values() if v), "из", len(G), f"{time.time() - t_start:.0f} с")
    K = {}
    todo = [(s, c) for s in KR for c in lists[s] if G.get(c)] + [(s, "USDT") for s in KR if lists[s]]
    def kj(a):
        try: K[a] = kr_candles(*a)
        except Exception as e: K[a] = None; log('kr', a, str(e)[:80])
    with ThreadPoolExecutor(6) as ex: list(ex.map(kj, todo))
    log("Корея свечи:", sum(1 for v in K.values() if v), "из", len(K), f"{time.time() - t_start:.0f} с")

    gvol24 = {c: np.convolve(np.nan_to_num(G[c][3]), np.ones(24))[:NH] for c in coins if G.get(c)}
    FIRST = {}
    sigs = {"памп": [], "переплата": [], "переплата_+1ч": []}
    # ПАМП
    for src in KR:
        for coin in lists[src]:
            k, g = K.get((src, coin)), G.get(coin)
            u = K.get((src, "USDT"))
            if not k or not g or not u: continue
            kc, kv = k; uc = u[0]
            fk = np.argmax(np.isfinite(kc)) if np.isfinite(kc).any() else None
            avg7 = np.convolve(kv, np.ones(168))[:NH] / 168
            cool = -10 ** 9
            for i in range(max(169, 14 * 24), NH - 2):
                if not (np.isfinite(kc[i]) and np.isfinite(kc[i - 1]) and kc[i - 1] > 0): continue
                ur = kc[i] / kc[i - 1] - 1
                if ur < 0.03: continue
                if not np.isfinite(uc[i]) or uc[i] <= 0 or kv[i] / uc[i] < 3e5: continue
                if avg7[i - 1] <= 0 or kv[i] < 5 * avg7[i - 1]: continue
                if not (np.isfinite(g[2][i]) and np.isfinite(g[2][i - 1]) and g[2][i - 1] > 0): continue
                gr = g[2][i] / g[2][i - 1] - 1
                if ur - gr < 0.02 or not 0.8 <= (kc[i] / uc[i]) / g[2][i] <= 1.25: continue
                if fk is None or i - fk < 14 * 24: continue
                if coin not in FIRST:
                    FIRST[coin] = gate_first(coin)
                    if FIRST[coin] is None and np.isfinite(g[2]).any():   # фьючерс моложе окна запроса — первая часовая свеча
                        FIRST[coin] = START + int(np.argmax(np.isfinite(g[2]))) * 3600
                if FIRST[coin] is None or START + i * 3600 - FIRST[coin] < 14 * 86400: continue
                if gvol24[coin][i] < 1e6 or i - cool < 24: continue
                cool = i
                sigs["памп"].append((START + i * 3600, src, coin, i + 1))      # вход — закрытие следующего часа
    # ПЕРЕПЛАТА
    for src in KR:
        u = K.get((src, "USDT"))
        if not u: continue
        uc = u[0]; cool = {}
        mats = [(c, K[(src, c)][0], G[c][2]) for c in lists[src] if K.get((src, c)) and G.get(c)]
        for i in range(24, NH - 1):
            if not np.isfinite(uc[i]) or uc[i] <= 0: continue
            pr = {c: kc[i] / (uc[i] * gc_[i]) - 1 for c, kc, gc_ in mats
                  if np.isfinite(kc[i]) and np.isfinite(gc_[i]) and gc_[i] > 0 and gvol24[c][i] >= 1e6}
            if len(pr) < 20: continue
            med = st.median(pr.values())
            for c, v in pr.items():
                e = v - med
                if 0.02 <= e < 0.5 and i - cool.get(c, -10 ** 9) >= 24:
                    cool[c] = i
                    sigs["переплата"].append((START + i * 3600, src, c, i))
                    sigs["переплата_+1ч"].append((START + i * 3600, src, c, i + 1))
    log("сигналов:", {k: len(v) for k, v in sigs.items()}, f"{time.time() - t_start:.0f} с")
    need = sorted({s[2] for v in sigs.values() for s in v})
    FU = {}
    def fj(c):
        try: FU[c] = funding(c)
        except Exception as e: FU[c] = []; log('fund', c, str(e)[:80])
    with ThreadPoolExecutor(4) as ex: list(ex.map(fj, need))
    res, trades = {"источники": {k: len(v) for k, v in lists.items()}, "период": [time.strftime("%d.%m.%Y", time.gmtime(START)),
                                                                              time.strftime("%d.%m.%Y", time.gmtime(END))]}, {}
    for kind, hold, sl in (("памп", 72, 0.20), ("переплата", 24, 0.15), ("переплата_+1ч", 24, 0.15)):
        rows, skip_f = [], 0
        for t, src, coin, ie in sigs[kind]:
            F = FU.get(coin) or []
            if kind == "памп":                                       # фильтр дорогого фандинга, как в живом боте
                tt = START + (ie + 1) * 3600
                past = 100 * fund_sum(F, tt - 86400, tt)
                last = [r for ft, r in F if ft <= tt]
                cur = 100 * last[-1] * 3 if last else 0.0
                if past <= -2.0 or cur <= -2.0: skip_f += 1; continue
            R = {}
            for v, spec in VARS:
                r = simulate(G[coin], F, ie, hold, sl, spec)
                if r is None: break
                R[v] = r
            if len(R) == len(VARS): rows.append((t, R))
        trades[kind] = [{"t": time.strftime("%Y-%m-%d %H:00", time.gmtime(t)), **{k: round(100 * x, 2) for k, x in R.items()}} for t, R in rows]
        if kind.endswith("+1ч"):
            res[kind] = {"всё": summ(rows, "всё").get("база")}
        else:
            res[kind] = {"пропуск_по_фандингу": skip_f, "всё_время": summ(rows, "всё"), "по_месяцам_база": by_month(rows, "база"),
                         **verdict(rows, kind)}
        log(kind, "сделок", len(rows), "|", res[kind].get("вердикт", ""))
    res["секунд"] = round(time.time() - t_start); res["журнал"] = LOG
    json.dump(res, open(os.path.join(out, "01_summary.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(out, "02_trades.json"), "w") as f: json.dump(trades, f, ensure_ascii=False)
