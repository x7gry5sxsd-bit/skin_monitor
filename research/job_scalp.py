"""СКАЛЬП-2 / СТАКАН-1 (17.12): даёт ли стакан и поток сделок Gate перевес на 2–10 минут, который переживает комиссии,
если входить ТОЛЬКО лимитным ордером (мейкер) и честно учитывать, что ордер исполняется не всегда и чаще всего тогда,
когда цена пошла против нас.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  Данные: Tardis, бесплатные файлы за 1-е число каждого месяца, фьючерсы Gate (стакан 5 уровней + сделки), 01.2025–12.2026,
  12 монет: SOL DOGE XRP SUI WIF PEPE ADA LINK AVAX LTC BNB ETH. Сетка — каждая секунда (последний снимок стакана в секунде).
  Признаки в момент t (только прошлое): imb1 — перекос лучших заявок (покупка − продажа)/(сумма); imb5 — то же по 5 уровням;
  flow10 / flow60 — доля рыночных покупок минус продаж за 10 / 60 с.
  А (есть ли сигнал вообще): для каждого признака (4) и горизонта 120 / 300 / 600 с (3) — 12 проверок. Сигнал: признак
  в верхних 2% (лонг) или нижних 2% (шорт) своей монеты, пороги — по части поиска; моменты — раз в 5 с. Мера — ход середины
  стакана в нашу сторону, б.п. Сравнение с издержками: мейкер+мейкер 4 б.п., мейкер+тейкер 7 б.п. (Gate VIP0: 0,02% / 0,05%).
  Б (можно ли заработать): лучшая пара «признак × горизонт» с поиска. Вход — лимитный ордер (poc) по лучшей цене нашей стороны;
  считается исполненным, только если в следующие 30 с прошла сделка ХУЖЕ нашей цены (мы в конце очереди — худший случай),
  иначе отмена без сделки. Выход через горизонт: лимитный по лучшей цене другой стороны, если за 60 с цена прошла сквозь него —
  мейкер, иначе по рынку (тейкер). Итог — после комиссий. Новая сделка по монете — только после выхода из прошлой.
  Время делится: поиск — 01.2025–05.2026, закрытая часть — 06.2026–12.2026 (один раз). t — по блокам «монета × день × час».
  Порог А на поиске — Бонферрони на все проверки журнала (271 + 13 = 284 → t ≥ 3,76). Б проходит, если на поиске итог > 0 с t ≥ 3,76
  и обе половины > 0, а на закрытой части итог > 0 с t ≥ 2. Если Б не проходит — обычный скальп по стакану не строим.
"""
import io, json, math, os, time, collections
from statistics import NormalDist
import subprocess, sys
try:
    import pandas as pd
except ImportError:                                  # (17.12) на сервере GitHub pandas не стоит — ставлю сам
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pandas"])
    import pandas as pd
import numpy as np, requests

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
COINS = ["SOL", "DOGE", "XRP", "SUI", "WIF", "PEPE", "ADA", "LINK", "AVAX", "LTC", "BNB", "ETH"]
MONTHS = [(y, m) for y in (2025, 2026) for m in range(1, 13)]
CLOSED_FROM = (2026, 6)
FEATS = ["imb1", "imb5", "flow10", "flow60"]
HOR = (120, 300, 600)
MAKER, TAKER = 2.0, 5.0                  # б.п.
FILL_S, EXIT_S, EVERY = 30, 60, 5
N_TESTS = 271 + len(FEATS) * len(HOR) + 1
THR = round(NormalDist().inv_cdf(1 - 0.025 / N_TESTS), 2)
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s[:300]); print(s, flush=True)

def dl(ty, y, m, c):
    url = f"https://datasets.tardis.dev/v1/gate-io-futures/{ty}/{y}/{m:02d}/01/{c}_USDT.csv.gz"
    for i in range(3):
        try:
            r = S.get(url, timeout=120)
            if r.status_code == 200: return r.content
            if r.status_code == 404: return None
        except Exception:
            time.sleep(5 * (i + 1))
    return None

def day_frame(c, y, m):
    """→ DataFrame по секундам: bid, ask, imb1, imb5, flow10, flow60, tmin, tmax; или None."""
    raw = dl("book_snapshot_5", y, m, c) or dl("book_snapshot_25", y, m, c)
    tr = dl("trades", y, m, c)
    if not raw or not tr: return None
    cols = ["timestamp"] + [f"{s}[{i}].{k}" for i in range(5) for s in ("asks", "bids") for k in ("price", "amount")]
    b = pd.read_csv(io.BytesIO(raw), compression="gzip", usecols=cols)
    b["sec"] = (b["timestamp"] // 1_000_000).astype(np.int64)
    b = b.groupby("sec").last()
    bid, ask = b["bids[0].price"], b["asks[0].price"]
    bq1, aq1 = b["bids[0].amount"], b["asks[0].amount"]
    bq5 = sum(b[f"bids[{i}].amount"] for i in range(5)); aq5 = sum(b[f"asks[{i}].amount"] for i in range(5))
    f = pd.DataFrame({"bid": bid, "ask": ask, "imb1": (bq1 - aq1) / (bq1 + aq1), "imb5": (bq5 - aq5) / (bq5 + aq5)})
    t = pd.read_csv(io.BytesIO(tr), compression="gzip", usecols=["timestamp", "side", "price", "amount"])
    t["sec"] = (t["timestamp"] // 1_000_000).astype(np.int64)
    t["sg"] = np.where(t["side"] == "buy", 1.0, -1.0) * t["amount"].abs()
    g = t.groupby("sec").agg(sg=("sg", "sum"), ab=("amount", lambda x: x.abs().sum()), tmin=("price", "min"), tmax=("price", "max"))
    s0 = int(min(f.index.min(), g.index.min())); grid = np.arange(s0, s0 + 86400)
    f = f.reindex(grid).ffill(); g = g.reindex(grid)
    sg, ab = g["sg"].fillna(0), g["ab"].fillna(0)
    for w in (10, 60):
        num, den = sg.rolling(w, min_periods=1).sum(), ab.rolling(w, min_periods=1).sum()
        f[f"flow{w}"] = np.where(den > 0, num / den.replace(0, np.nan), 0.0)
    f["tmin"], f["tmax"] = g["tmin"].values, g["tmax"].values
    f["coin"] = c; f["day"] = f"{y}-{m:02d}"; f["sec"] = grid
    return f.dropna(subset=["bid", "ask"])

def fwd_min(a, w):
    """Минимум a на (t, t+w]: по массиву со значениями NaN."""
    s = pd.Series(a[::-1]).rolling(w, min_periods=1).min().values[::-1]
    return np.concatenate([s[1:], [np.nan]])

def fwd_max(a, w):
    s = pd.Series(a[::-1]).rolling(w, min_periods=1).max().values[::-1]
    return np.concatenate([s[1:], [np.nan]])

def tblock(xs, keys):
    n = len(xs)
    if n < 10: return 0.0
    m = float(np.mean(xs)); g = collections.defaultdict(float)
    for x, k in zip(xs, keys): g[k] += x - m
    se = math.sqrt(sum(v * v for v in g.values())) / n
    return round(m / se, 2) if se > 0 else 0.0

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time()
    days = {}
    for c in COINS:
        for (y, m) in MONTHS:
            if time.time() - t0 > 3.5 * 3600: break
            try:
                f = day_frame(c, y, m)
            except Exception as e:
                log("ошибка", c, y, m, str(e)[:100]); f = None
            if f is None or len(f) < 40000: continue
            mid = ((f["bid"] + f["ask"]) / 2).values
            rec = {"coin": c, "day": f"{y}-{m:02d}", "closed": (y, m) >= CLOSED_FROM, "sec": f["sec"].values,
                   "bid": f["bid"].values, "ask": f["ask"].values, "mid": mid,
                   "spr": ((f["ask"] - f["bid"]) / mid * 1e4).values, "tmin": f["tmin"].values, "tmax": f["tmax"].values}
            for k in FEATS: rec[k] = f[k].values.astype(np.float32)
            rec["spr"] = rec["spr"].astype(np.float32)
            for H in HOR: rec[f"r{H}"] = (np.concatenate([mid[H:] / mid[:-H] - 1, np.full(H, np.nan)]) * 1e4).astype(np.float32)
            rec["fill_long"] = fwd_min(rec["tmin"], FILL_S); rec["fill_short"] = fwd_max(rec["tmax"], FILL_S)
            days[(c, rec["day"])] = rec
        log(c, "дней:", sum(1 for k in days if k[0] == c), f"{time.time() - t0:.0f} с")
    if not days:
        json.dump({"ошибка": "нет данных", "журнал": LOG}, open(os.path.join(out, "01_summary.json"), "w"), ensure_ascii=False); return
    # пороги признаков — по части поиска, отдельно для каждой монеты
    thr = {}
    for c in COINS:
        se = [d for (cc, _), d in days.items() if cc == c and not d["closed"]]
        if not se: continue
        thr[c] = {k: (float(np.nanpercentile(np.concatenate([d[k] for d in se]), 98)),
                      float(np.nanpercentile(np.concatenate([d[k] for d in se]), 2))) for k in FEATS}
    # А: есть ли сигнал
    A = {}
    for k in FEATS:
        for H in HOR:
            for part in ("поиск", "закрытые"):
                xs, keys, spr = [], [], []
                for (c, day), d in days.items():
                    if c not in thr or d["closed"] != (part == "закрытые"): continue
                    hi, lo = thr[c][k]
                    idx = np.arange(0, len(d["mid"]), EVERY)
                    v = d[k][idx]; side = np.where(v >= hi, 1, np.where(v <= lo, -1, 0))
                    r = d[f"r{H}"][idx]; ok = (side != 0) & np.isfinite(r)
                    xs += list(side[ok] * r[ok]); spr += list(d["spr"][idx][ok])
                    keys += [f"{c}|{day}|{int(s // 3600)}" for s in d["sec"][idx][ok]]
                A[f"{k}|{H}|{part}"] = {"n": len(xs), "ход_бп": round(float(np.mean(xs)), 2) if xs else None, "t": tblock(xs, keys),
                                        "спред_бп": round(float(np.median(spr)), 2) if spr else None}
    best = max(((k, H) for k in FEATS for H in HOR), key=lambda kh: A[f"{kh[0]}|{kh[1]}|поиск"]["ход_бп"] or -1e9)
    log("лучшая пара на поиске:", best, A[f"{best[0]}|{best[1]}|поиск"])
    # Б: лимитный вход, честное исполнение, выход лимитным или по рынку
    k, H = best
    def sim(part):
        res, keys, tried, filled = [], [], 0, 0
        for (c, day), d in days.items():
            if c not in thr or d["closed"] != (part == "закрытые"): continue
            hi, lo = thr[c][k]; n = len(d["mid"]); i = 0
            while i < n - H - EXIT_S - FILL_S - 2:
                v = d[k][i]; side = 1 if v >= hi else -1 if v <= lo else 0
                if not side or i % EVERY: i += 1; continue
                tried += 1
                px = d["bid"][i] if side > 0 else d["ask"][i]
                fl = d["fill_long"][i] if side > 0 else d["fill_short"][i]
                if not (np.isfinite(fl) and ((side > 0 and fl < px) or (side < 0 and fl > px))):
                    i += FILL_S; continue                                   # не исполнился — отмена
                filled += 1
                # время исполнения — первая секунда со сделкой сквозь цену
                j = i + 1
                while j <= i + FILL_S and not ((side > 0 and d["tmin"][j] < px) or (side < 0 and d["tmax"][j] > px)): j += 1
                e = j + H
                xp = d["ask"][e] if side > 0 else d["bid"][e]               # выход лимитным по другой стороне
                thru = (np.nanmax(d["tmax"][e + 1:e + 1 + EXIT_S]) > xp) if side > 0 else (np.nanmin(d["tmin"][e + 1:e + 1 + EXIT_S]) < xp)
                if thru:
                    out_px, fee = xp, MAKER + MAKER
                else:
                    q = e + EXIT_S; out_px, fee = (d["bid"][q] if side > 0 else d["ask"][q]), MAKER + TAKER
                r = side * (out_px / px - 1) * 1e4 - fee
                res.append(r); keys.append(f"{c}|{day}|{int(d['sec'][i] // 3600)}")
                i = e + EXIT_S + 1
        h = len(res) // 2
        return {"попыток": tried, "исполнено": filled, "доля_исполнения_%": round(100 * filled / tried, 1) if tried else None,
                "сделок": len(res), "итог_бп": round(float(np.mean(res)), 2) if res else None, "t": tblock(res, keys),
                "в_плюсе_%": round(100 * float(np.mean([x > 0 for x in res]))) if res else None,
                "половины_бп": [round(float(np.mean(res[:h])), 2) if h else None, round(float(np.mean(res[h:])), 2) if res else None]}
    Bs = sim("поиск")
    ok_s = bool(Bs["итог_бп"] is not None and Bs["итог_бп"] > 0 and Bs["t"] >= THR and all((x or 0) > 0 for x in Bs["половины_бп"]))
    Bc = sim("закрытые") if ok_s else None
    ok_c = bool(Bc and Bc["итог_бп"] is not None and Bc["итог_бп"] > 0 and Bc["t"] >= 2)
    verdict = ("✅ скальп по стакану окупает комиссии и на закрытой части" if ok_c else
               "❌ прошёл поиск, но не подтвердился на закрытой части" if ok_s else
               "❌ лимитный скальп по стакану не окупает комиссии на поиске")
    res = {"порог_t": THR, "проверок_всего": N_TESTS, "дней": len(days), "монет": sorted({c for c, _ in days}),
           "А_есть_ли_сигнал": A, "лучшая_пара": {"признак": k, "горизонт_с": H}, "Б_поиск": Bs, "Б_закрытые": Bc,
           "вердикт": verdict, "секунд": round(time.time() - t0), "журнал": LOG}
    json.dump(res, open(os.path.join(out, "01_summary.json"), "w"), ensure_ascii=False, indent=1)
    log("вердикт:", verdict, Bs, Bc)
