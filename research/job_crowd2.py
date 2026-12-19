"""ТОЛПА-2 (19.12.2026, аудит → «да» владельца, п. 6): голоса «толпы и потоков» эксперта v2 — на годе истории Binance.

Связь с журналом (важно): похожие идеи уже проваливались в ТОЛПА-1 (13–14.12, job_crowd.py, Gate, 180 дн): Т2 «вся толпа в лонге»,
Т1 «толпа против крупных», Ф1/Ф2 (фандинг), К1/К1з (ликвидации) — ❌. Поэтому в эксперте v2 эти голоса с 19.12 имеют вес 0
(как компас). ТОЛПА-2 — не повтор, а последняя проверка тех же идей на другой бирже (Binance — главный рынок, Gate — малая
доля толпы), на 12 месяцах и ровно в тех правилах, которые стоят в эксперте. Не пройдут — вес 0 навсегда; ликвидаций и стакана
в архиве Binance нет — их не проверяем (вес 0 по ТОЛПА-1 остаётся).

ПРЕДРЕГИСТРАЦИЯ (до расчёта; правила — ровно те, что стоят в job_brain.py v2, votes()):
  Данные: архив Binance USDT-M, 12 полных месяцев 01.12.2025–30.11.2026: метрики (5 мин; берётся запись на начале часа), часовые
  свечи, фандинг. Монеты: бессрочные USDT Gate с оборотом ≥ $3 млн сейчас (как вселенная эксперта), у которых есть архив Binance
  (имя XXXUSDT или 1000XXXUSDT), до 80 по обороту. Перекос выжившего — записан как ограничение.
  Сигнал в час T (по данным на T): вход — открытие часа T+1, выход — через H = 8 ч или 24 ч. По монете и правилу — без наложения
  (следующий сигнал не раньше выхода прошлого).
  Правила (сторона d = +1 лонг, −1 шорт):
   C1 толпа:     доля счетов лонг/шорт (count_long_short_ratio) > 1,8 → шорт; < 0,6 → лонг.
   C2 крупные:   позиции крупных лонг/шорт (sum_toptrader_long_short_ratio) < 1 при толпе > 1 → шорт; > 1 при толпе < 1 → лонг.
   C3 ОИ:        ОИ в $ за 8 ч > +3% → по знаку хода цены за 8 ч; < −3% → против знака.
   C4 фандинг:   последняя ставка > +0,03% → шорт; < −0,03% → лонг (в эксперте — текущая ставка Gate; здесь — Binance, ближайшая).
   C5 сумма:     C1+C2+C3+C4 с равными весами; сумма ≥ 2 по модулю → по её знаку.
  5 правил × 2 срока = 10 проверок. Мера — d × (ход монеты − ход BTC). Итог — d × ход монеты − 0,2% (фандинг не учтён — заметка).
  t — кластеры по дням. Время 70/30. Порог — Бонферрони на 1002 проверки журнала → t ≥ 4,06; закрытые видны только у прошедших.
  Что делать с итогом (решено заранее): прошедшее правило получает вес по своему счёту; проваленное — вес 0 в эксперте (как компас).
"""
import io, os, time, zipfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests
import mapkit as K

ARC = "https://data.binance.vision/data/futures/um"
START, END = dt.date(2025, 12, 1), dt.date(2026, 11, 30)
HS = (8, 24); COST = 0.002; MAXC = 80
PLAN = {"проверок": 10, "порог_t": K.thr_default(), "что": "ТОЛПА-2: правила толпы/крупных/ОИ/фандинга из эксперта v2 на годе истории Binance"}
S = requests.Session()

def get(url, tries=3):
    for k in range(tries):
        try:
            r = S.get(url, timeout=30)
            if r.status_code == 200: return r.content
            if r.status_code == 404: return None
        except Exception:
            pass
        time.sleep(1 + 2 * k)
    return None

def unzip_rows(b):
    if not b: return []
    try:
        z = zipfile.ZipFile(io.BytesIO(b)); txt = z.read(z.namelist()[0]).decode()
    except Exception:
        return []
    out = []
    for ln in txt.splitlines():
        p = ln.split(",")
        if p and p[0][:1].isdigit(): out.append(p)
    return out

def months():
    m, out = dt.date(START.year, START.month, 1), []
    while m <= END:
        out.append(m.strftime("%Y-%m")); m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return out

def days():
    d, out = START, []
    while d <= END: out.append(d.isoformat()); d += dt.timedelta(days=1)
    return out

def klines(sym):
    px = {}
    for ym in months():
        for p in unzip_rows(get(f"{ARC}/monthly/klines/{sym}/1h/{sym}-1h-{ym}.zip")):
            px[int(p[0]) // 1000] = float(p[1])                       # открытие часа
    return px

def funding(sym):
    fr = {}
    for ym in months():
        for p in unzip_rows(get(f"{ARC}/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip")):
            fr[int(p[0]) // 1000] = float(p[-1])
    return fr

def metrics(sym):
    def one(day):
        rows = {}
        for p in unzip_rows(get(f"{ARC}/daily/metrics/{sym}/{sym}-metrics-{day}.zip")):
            try:
                t = int(dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())
            except Exception:
                try: t = int(float(p[0])) // (1000 if float(p[0]) > 1e11 else 1)       # время в мс/с
                except Exception: continue
            if t % 3600 == 0:
                rows[t] = (float(p[3] or 0), float(p[5] or 0), float(p[6] or 0))   # ОИ $, крупные (позиции), толпа (счета)
        return rows
    out = {}
    with ThreadPoolExecutor(12) as ex:
        for r in ex.map(one, days()): out.update(r)
    return out

def find_sym(c):
    base = c[:-5]
    for sym in (f"{base}USDT", f"1000{base}USDT"):
        if get(f"{ARC}/monthly/klines/{sym}/1h/{sym}-1h-{START.strftime('%Y-%m')}.zip"): return sym
    return None

def signals(px, me, fr):
    """→ {правило: [(час T, сторона)]} по правилам эксперта v2."""
    out = {k: [] for k in ("C1", "C2", "C3", "C4", "C5")}
    ft = sorted(fr); fv = [fr[t] for t in ft]
    for T in sorted(me):
        if T - 8 * 3600 not in me or T not in px or T - 8 * 3600 not in px: continue
        oi, top, crowd = me[T]; oi0 = me[T - 8 * 3600][0]
        v1 = -1 if crowd > 1.8 else 1 if 0 < crowd < 0.6 else 0
        v2 = -1 if (top < 1 and crowd > 1) else 1 if (top > 1 and 0 < crowd < 1) else 0
        dp = px[T] / px[T - 8 * 3600] - 1; doi = oi / oi0 - 1 if oi0 > 0 else 0
        v3 = (int(np.sign(dp)) if doi > 0.03 else -int(np.sign(dp)) if doi < -0.03 else 0)
        k = np.searchsorted(ft, T, "right") - 1; rate = fv[k] if k >= 0 else 0.0
        v4 = -1 if rate > 0.0003 else 1 if rate < -0.0003 else 0
        s = v1 + v2 + v3 + v4; v5 = int(np.sign(s)) if abs(s) >= 2 else 0
        for key, v in (("C1", v1), ("C2", v2), ("C3", v3), ("C4", v4), ("C5", v5)):
            if v: out[key].append((T, v))
    return out

def main(out):
    t0 = time.time()
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    coins = [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
             if x.get("contract", "").endswith("_USDT") and float(x.get("volume_24h_quote") or 0) >= 3e6]
    btc = klines("BTCUSDT")
    K.log(f"ТОЛПА-2: кандидатов {len(coins)}, BTC часов {len(btc)}")
    rows = {f"{r}_{h}h": [] for r in ("C1", "C2", "C3", "C4", "C5") for h in HS}; used = []
    for c in coins:
        if len(used) >= MAXC: break
        sym = find_sym(c)
        if not sym: continue
        px, fr = klines(sym), funding(sym); me = metrics(sym)
        if len(px) < 2000 or len(me) < 2000: continue
        used.append(sym)
        sg = signals(px, me, fr)
        for rule, lst in sg.items():
            for H in HS:
                busy = 0
                for T, d in lst:
                    if T < busy: continue
                    a, b = T + 3600, T + 3600 + H * 3600
                    if a not in px or b not in px or a not in btc or b not in btc: continue
                    r = px[b] / px[a] - 1; rb = btc[b] / btc[a] - 1
                    rows[f"{rule}_{H}h"].append((a, d * (r - rb), d * r - COST)); busy = b
        if len(used) % 10 == 0: K.log(f"монет {len(used)}, {time.time() - t0:.0f} с")
    names = {"C1": "толпа (счета лонг/шорт)", "C2": "крупные против толпы", "C3": "ОИ и цена за 8 ч", "C4": "фандинг ±0,03%", "C5": "сумма четырёх голосов"}
    cut = int(dt.datetime(START.year, START.month, START.day, tzinfo=dt.timezone.utc).timestamp()) + K.CUT * (END - START).days * 86400
    tests = []; n = 0
    for key in rows:
        n += 1; rule, h = key.split("_")
        tests.append(K.test(f"CROWD2_{key}", n, f"{names[rule]} → {h}", rows[key], cut, side="задана правилом эксперта"))
    K.save(out, "crowd2", PLAN, tests, {"монет": len(used), "символы": used, "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
                                       "секунд": round(time.time() - t0)})
