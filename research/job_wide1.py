"""ШИРОКО-1 (19.12.2026, решение владельца «да» в 20:09): признаки экспертной группы с бесплатной историей — проверка на прошлом.

ПРЕДРЕГИСТРАЦИЯ (записано до загрузки данных; правила — ровно те, что стоят в реестре мозга, job_brainlab.SEEDS):
  Монеты: бессрочные USDT Gate с оборотом ≥ $3 млн сейчас, у которых есть архив Binance USDT-M (XXXUSDT или 1000XXXUSDT),
  до 80 по обороту. Перекос выжившего (сегодняшний список) — записан как ограничение.
  Точка — начало часа T; все метрики только по данным ДО T (свеча, открытая в T−1 ч, и раньше; снимок стакана — последний до T).
  Вход — открытие перпа Binance в T, выход — открытие в T+24 ч. Мера = d × (ход монеты − средний ход всех монет за те же 24 ч);
  итог = d × ход монеты − 0,2% (фандинг не учтён — заметка). По монете и правилу — без наложения (следующая точка после выхода).
  Ранг «~р» — место монеты среди всех монет того же часа с этой метрикой (0…1, середина при равенстве), нужно ≥ 10 монет в час.
  Метрики (как в записи вперёд, но из истории):
    перекос_2% и глубина ±1% — архив Binance bookDepth (уровни ±1% и ±2%, notional; последний снимок до T); 6 мес. 06–11.2026,
      до 50 монет; глубина_1%_к_обороту = (покупки+продажи в ±1%) / оборот перпа Binance за 24 ч.
    тейкер_перекос_1ч = (2 × покупки тейкеров − оборот) / оборот свечи T−1 ч (перп Binance).
    базис_перп_спот_бп = (закрытие перпа / закрытие спота Binance свечи T−1 ч − 1) × 10 000; доля_спота_в_обороте — за 24 ч.
    HL_против_Gate_бп и HL_оборот_к_Gate — часовые свечи Hyperliquid (до 5000 ч, ~7 мес.) против свечей Gate.
    сектор_6ч/24ч — медиана хода монет того же сектора CoinGecko (самый узкий сектор с ≥ 4 монетами, без самой монеты, ≥ 3 других);
      монета_к_сектору — ход монеты минус сектор. Членство в секторах — сегодняшнее (ограничение).
    упоминаний_24ч — упоминания монеты в публичных Telegram-каналах WatcherGuru, cointelegraph, coindesk, binance_announcements
      за [T−24 ч, T) (лента листается назад, до 800 страниц на канал); окно — с самой поздней из дат, до которых долистаны
      все 4 канала (не раньше 01.06.2026); тикер/название — как в записи вперёд (job_brainfeed.coin_rx).
    пустышка — псевдослучайное число по монете и часу (проверка метода; не должна пройти).
  Проверки (17): W1 +перекос_2%~р>0,9; W2 −перекос_2%~р<0,1; W3 +глубина_1%_к_обороту~р<0,2 и тейкер~р>0,8; W4 − то же с тейкер~р<0,2;
    W5 +базис~р<0,1; W6 −базис~р>0,9; W7 +доля_спота~р>0,9 и ход_6ч>0; W8 +HL_против_Gate~р>0,9; W9 −HL_против_Gate~р<0,1;
    W10 +HL_оборот_к_Gate~р>0,9 и тейкер>0,1; W11 +сектор_24ч>5 и монета_к_сектору_24ч<−3; W12 −сектор_24ч<−5 и монета_к_сектору_24ч>3;
    W13 +монета_к_сектору_24ч~р>0,9 и сектор_24ч<0; W14 +сектор_6ч~р>0,9 и монета_к_сектору_6ч<0; W15 +упоминаний_24ч~р>0,9 и ход_24ч<5;
    W16 +пустышка>0,9; W17 −пустышка>0,9.
  Время 70/30 по окну данных каждой проверки (12 мес., 6 мес. или окно Hyperliquid). Порог — Бонферрони на все проверки журнала
  вместе с этими 17: N = 1019 → t ≥ 4,06. Закрытые видны только у прошедших поиск (mapkit.seal). Источник недоступен → проверка
  «нет данных» (в N всё равно считается).
  Что делать с итогом (решено заранее): прошедший признак — предложение владельцу добавить голос эксперту (только бумага);
  проваленный — остаётся в реестре мозга копиться вперёд (там свой порог), но в разборах помечается «на истории ❌».
  Пустышка прошла → метод сломан, результаты задания не принимаются.
"""
import io, os, re, time, zipfile, zlib, json, collections, datetime as dt
from statistics import NormalDist
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests
import mapkit as K
import job_brainfeed as FEED

ARC = "https://data.binance.vision/data"
START, END = dt.date(2025, 12, 1), dt.date(2026, 11, 30)
BOOK0 = dt.date(2026, 6, 1)
MAXC, MAXBOOK, COST, H = 80, 50, 0.002, 24
NTOT = 1019
THR = round(NormalDist().inv_cdf(1 - 0.025 / NTOT), 2)
PLAN = {"проверок": 17, "порог_t": THR, "что": "ШИРОКО-1: признаки экспертной группы (стакан, тейкеры, базис, спот, Hyperliquid, сектор, "
        "упоминания, пустышки) на истории Binance/Hyperliquid/Telegram"}
TGCH = ["WatcherGuru", "cointelegraph", "coindesk", "binance_announcements"]
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (skin_monitor research)"
SAMPLE = {}

def ts(x):
    return int(dt.datetime(x.year, x.month, x.day, tzinfo=dt.timezone.utc).timestamp())

def get(url, tries=3, timeout=30):
    for k in range(tries):
        try:
            r = S.get(url, timeout=timeout)
            if r.status_code == 200: return r.content
            if r.status_code == 404: return None
        except Exception:
            pass
        time.sleep(1 + 2 * k)
    return None

def unzip_lines(b):
    if not b: return []
    try:
        z = zipfile.ZipFile(io.BytesIO(b)); return z.read(z.namelist()[0]).decode("utf-8", "ignore").splitlines()
    except Exception:
        return []

def tsec(x):
    x = x.strip()
    try:
        v = float(x)
        return int(v / 1e6) if v > 1e14 else int(v / 1e3) if v > 1e11 else int(v)        # мкс (спот с 2025) / мс / с
    except Exception:
        try: return int(dt.datetime.strptime(x[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())
        except Exception: return None

def months(a=START, b=END):
    m, out = dt.date(a.year, a.month, 1), []
    while m <= b:
        out.append(m.strftime("%Y-%m")); m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return out

def klines(market, sym):
    """→ {час: (открытие, закрытие, оборот $, покупки тейкеров $)} (часовые свечи архива Binance)."""
    out = {}
    base = f"{ARC}/futures/um/monthly/klines" if market == "um" else f"{ARC}/spot/monthly/klines"
    for ym in months():
        lines = unzip_lines(get(f"{base}/{sym}/1h/{sym}-1h-{ym}.zip"))
        if lines and f"kl_{market}" not in SAMPLE: SAMPLE[f"kl_{market}"] = lines[:2]
        for ln in lines:
            p = ln.split(",")
            if len(p) < 11 or not p[0][:1].isdigit(): continue
            t = tsec(p[0])
            if t is None: continue
            try: out[t] = (float(p[1]), float(p[4]), float(p[7]), float(p[10]))
            except Exception: continue
    return out

def find_sym(base):
    for sym in (f"{base}USDT", f"1000{base}USDT"):
        if get(f"{ARC}/futures/um/monthly/klines/{sym}/1h/{sym}-1h-{START.strftime('%Y-%m')}.zip"): return sym
    return None

def book(sym):
    """→ {час H: (перекос ±2%, глубина ±1% в $)} — последний снимок bookDepth перед H."""
    days = []; d = BOOK0
    while d <= END: days.append(d.isoformat()); d += dt.timedelta(days=1)
    def one(day):
        lines = unzip_lines(get(f"{ARC}/futures/um/daily/bookDepth/{sym}/{sym}-bookDepth-{day}.zip"))
        if lines and "book" not in SAMPLE: SAMPLE["book"] = lines[:14]
        snaps = collections.defaultdict(dict)
        for ln in lines:
            p = ln.split(",")
            if len(p) < 4: continue
            t = tsec(p[0])
            if t is None: continue
            try: snaps[t][round(float(p[1]), 2)] = float(p[3])
            except Exception: continue
        res = {}
        for t in sorted(snaps):
            L = snaps[t]
            if not all(k in L for k in (-2.0, 2.0, -1.0, 1.0)): continue
            Hh = (t // 3600 + 1) * 3600                                     # снимок до часа H
            b2, a2 = L[-2.0], L[2.0]
            res[Hh] = ((b2 - a2) / max(1.0, b2 + a2), L[-1.0] + L[1.0])     # последний снимок часа перезаписывает прежние
        return res
    out = {}
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(one, days): out.update(r)
    return out

def hl_candles(name):
    end = int(time.time() * 1000); start = end - 5000 * 3600 * 1000
    try:
        r = S.post("https://api.hyperliquid.xyz/info", json={"type": "candleSnapshot", "req": {"coin": name, "interval": "1h", "startTime": start, "endTime": end}}, timeout=30).json()
        if r and "hl" not in SAMPLE: SAMPLE["hl"] = r[:1]
        return {int(x["t"]) // 1000: (float(x["c"]), float(x["v"]) * float(x["c"])) for x in r or [] if isinstance(x, dict)}
    except Exception as e:
        K.log("HL", name, str(e)[:60]); return {}

def sectors():
    sec, names = collections.defaultdict(list), {}
    for cat, lab in FEED.SECTORS.items():
        for k in range(4):
            r = None
            try: r = S.get(f"{FEED.CG}/coins/markets", params={"vs_currency": "usd", "category": cat, "per_page": 250, "page": 1}, timeout=30)
            except Exception: pass
            if r is not None and r.status_code == 200:
                for x in r.json():
                    s_ = str(x.get("symbol", "")).upper(); sec[s_].append(lab); names.setdefault(s_, str(x.get("name", "")))
                break
            time.sleep(20 + 20 * k)
        time.sleep(13)
    return dict(sec), names

def telegram(t_from, maxpages=800):
    """Посты публичных каналов (через t.me/s, листаю назад) → [(время, текст)]."""
    out, stat = [], {}
    for ch in TGCH:
        before, n, oldest = None, 0, None
        while n < maxpages:
            r = None
            try: r = S.get(f"https://t.me/s/{ch}" + (f"?before={before}" if before else ""), timeout=20)
            except Exception: pass
            if r is None or r.status_code != 200: time.sleep(5); n += 1; continue
            ids = []
            for blk in r.text.split('class="tgme_widget_message_wrap')[1:]:
                mi = re.search(r'data-post="[^/"]+/(\d+)"', blk); mt = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
                tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
                if mi: ids.append(int(mi.group(1)))
                if not (mt and tm): continue
                t = FEED._ts_iso(tm.group(1))
                if t: out.append((t, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", mt.group(1))))); oldest = t if oldest is None else min(oldest, t)
            n += 1
            if not ids or (oldest and oldest < t_from): break
            before = min(ids); time.sleep(0.6)
        stat[ch] = {"страниц": n, "с": time.strftime("%d.%m.%Y", time.gmtime(oldest)) if oldest else None, "t0": oldest}
        K.log("Telegram", ch, stat[ch])
    return out, stat

def rank_by_hour(M, key):
    """M[c][T][key] → M[c][T][key+'~р'] (ранг среди монет того же часа)."""
    by = collections.defaultdict(list)
    for c, d in M.items():
        for T, m in d.items():
            if key in m: by[T].append((m[key], c))
    for T, lst in by.items():
        if len(lst) < 10: continue
        vals = sorted(v for v, c in lst); n = len(vals)
        for v, c in lst:
            M[c][T][key + "~р"] = (np.searchsorted(vals, v, "left") + np.searchsorted(vals, v, "right")) / 2 / n

RULES = [("W1", [("перекос_2%~р", ">", 0.9)], 1, "book"), ("W2", [("перекос_2%~р", "<", 0.1)], -1, "book"),
         ("W3", [("глубина_1%_к_обороту~р", "<", 0.2), ("тейкер_перекос_1ч~р", ">", 0.8)], 1, "book"),
         ("W4", [("глубина_1%_к_обороту~р", "<", 0.2), ("тейкер_перекос_1ч~р", "<", 0.2)], -1, "book"),
         ("W5", [("базис_перп_спот_бп~р", "<", 0.1)], 1, "year"), ("W6", [("базис_перп_спот_бп~р", ">", 0.9)], -1, "year"),
         ("W7", [("доля_спота_в_обороте~р", ">", 0.9), ("ход_6ч_%", ">", 0)], 1, "year"),
         ("W8", [("HL_против_Gate_бп~р", ">", 0.9)], 1, "hl"), ("W9", [("HL_против_Gate_бп~р", "<", 0.1)], -1, "hl"),
         ("W10", [("HL_оборот_к_Gate~р", ">", 0.9), ("тейкер_перекос_1ч", ">", 0.1)], 1, "hl"),
         ("W11", [("сектор_24ч_%", ">", 5), ("монета_к_сектору_24ч_%", "<", -3)], 1, "year"),
         ("W12", [("сектор_24ч_%", "<", -5), ("монета_к_сектору_24ч_%", ">", 3)], -1, "year"),
         ("W13", [("монета_к_сектору_24ч_%~р", ">", 0.9), ("сектор_24ч_%", "<", 0)], 1, "year"),
         ("W14", [("сектор_6ч_%~р", ">", 0.9), ("монета_к_сектору_6ч_%", "<", 0)], 1, "year"),
         ("W15", [("упоминаний_24ч~р", ">", 0.9), ("ход_24ч_%", "<", 5)], 1, "tg"),
         ("W16", [("пустышка", ">", 0.9)], 1, "year"), ("W17", [("пустышка", ">", 0.9)], -1, "year")]

def holds(m, conds):
    for k, op, thr in conds:
        v = m.get(k)
        if v is None or not (v > thr if op == ">" else v < thr): return False
    return True

def main(out):
    t0 = time.time(); now = int(time.time())
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    gcoins = [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
              if x.get("contract", "").endswith("_USDT") and float(x.get("volume_24h_quote") or 0) >= 3e6]
    U = {}                                                                     # монета Gate → данные
    for c in gcoins:
        if len(U) >= MAXC: break
        base = c[:-5]; sym = find_sym(base)
        if not sym: continue
        pp = klines("um", sym)
        if len(pp) < 4000: continue
        U[c] = {"sym": sym, "perp": pp, "spot": klines("spot", sym.replace("1000", "", 1) if sym.startswith("1000") else sym)}
        if len(U) % 10 == 0: K.log(f"монет {len(U)}, {time.time() - t0:.0f} с")
    K.log(f"ШИРОКО-1: монет {len(U)} из {len(gcoins)}")
    sec, names = sectors(); K.log("секторов у монет:", sum(1 for c in U if sec.get(c[:-5].upper())))
    for i, c in enumerate(list(U)[:MAXBOOK]):
        U[c]["book"] = book(U[c]["sym"])
        if i % 10 == 9: K.log(f"стакан: {i + 1} монет, {time.time() - t0:.0f} с")
    hlmeta = {}
    try:
        r = S.post("https://api.hyperliquid.xyz/info", json={"type": "meta"}, timeout=30).json()
        for u in r.get("universe") or []:
            nm = u["name"]; hlmeta[nm[1:] if nm.startswith("k") and nm[1:].isupper() else nm.upper()] = nm
    except Exception as e: K.log("HL meta", str(e)[:60])
    for c in U:
        nm = hlmeta.get(c[:-5].upper())
        if not nm: continue
        hl = hl_candles(nm)
        if len(hl) < 1000: continue
        k = 1000.0 if nm.startswith("k") else 1.0
        g = K.fut_candles(c, "1h", min(hl), max(hl) + 3600)
        U[c]["hl"] = {t: (v[0] / k, v[1]) for t, v in hl.items()}; U[c]["gate"] = g
    K.log("с Hyperliquid:", sum(1 for c in U if U[c].get("hl")), f"{time.time() - t0:.0f} с")
    posts, tgstat = telegram(ts(BOOK0))
    olds = [v.get("t0") for v in tgstat.values()]
    tg_from = max([ts(BOOK0)] + [x for x in olds if x]) if olds and all(olds) else None
    rx = {c: FEED.coin_rx(c[:-5].upper(), names.get(c[:-5].upper(), "")) for c in U}
    ment = collections.defaultdict(list)
    for t, txt in posts:
        for c, (rs, rn) in rx.items():
            if rs.search(txt) or (rn and rn.search(txt)): ment[c].append(t)
    for c in ment: ment[c] = np.array(sorted(set(ment[c])))
    # ── метрики на час T (данные до T) ──
    M = {c: {} for c in U}
    allT = sorted({t for c in U for t in U[c]["perp"] if ts(START) + 25 * 3600 <= t <= ts(END)})
    for c, D in U.items():
        P, Sp, B, HLd, G = D["perp"], D["spot"], D.get("book") or {}, D.get("hl") or {}, D.get("gate") or {}
        for T in allT:
            a = T - 3600
            if a not in P or T - 25 * 3600 not in P or T - 7 * 3600 not in P: continue
            o, cl, qv, tb = P[a]; m = {}
            m["ход_6ч_%"] = (cl / P[T - 7 * 3600][1] - 1) * 100; m["ход_24ч_%"] = (cl / P[T - 25 * 3600][1] - 1) * 100
            if qv > 0: m["тейкер_перекос_1ч"] = (2 * tb - qv) / qv
            qv24 = sum(P[T - q * 3600][2] for q in range(1, 25) if T - q * 3600 in P)
            if a in Sp and Sp[a][1] > 0:
                m["базис_перп_спот_бп"] = (cl / Sp[a][1] - 1) * 1e4
                sq24 = sum(Sp[T - q * 3600][2] for q in range(1, 25) if T - q * 3600 in Sp)
                if sq24 + qv24 > 0: m["доля_спота_в_обороте"] = sq24 / (sq24 + qv24)
            if T in B:
                m["перекос_2%"] = B[T][0]
                if qv24 > 0: m["глубина_1%_к_обороту"] = B[T][1] / qv24
            if a in HLd and a in G and G[a][3] > 0:
                m["HL_против_Gate_бп"] = (HLd[a][0] / G[a][3] - 1) * 1e4
                hv = sum(HLd[T - q * 3600][1] for q in range(1, 25) if T - q * 3600 in HLd); gv = sum(G[T - q * 3600][4] for q in range(1, 25) if T - q * 3600 in G)
                if gv > 0: m["HL_оборот_к_Gate"] = hv / gv
            if tg_from and T >= tg_from + 86400:
                arr = ment.get(c); m["упоминаний_24ч"] = float(np.searchsorted(arr, T) - np.searchsorted(arr, T - 86400)) if arr is not None else 0.0
            m["пустышка"] = (zlib.crc32(f"{c}|{T}".encode()) % 10000) / 10000.0
            M[c][T] = m
    members = collections.defaultdict(set)
    for c in U:
        for x in sec.get(c[:-5].upper()) or []: members[x].add(c)
    for c in U:
        ss = [x for x in sec.get(c[:-5].upper()) or [] if len(members[x]) >= 4]
        if not ss: continue
        sc = min(ss, key=lambda x: (len(members[x]), x)); oth = [o for o in members[sc] if o != c]
        for T, m in M[c].items():
            r6 = [M[o][T]["ход_6ч_%"] for o in oth if T in M[o]]; r24 = [M[o][T]["ход_24ч_%"] for o in oth if T in M[o]]
            if len(r6) >= 3:
                s6, s24 = float(np.median(r6)), float(np.median(r24))
                m.update({"сектор_6ч_%": s6, "сектор_24ч_%": s24, "монета_к_сектору_6ч_%": m["ход_6ч_%"] - s6, "монета_к_сектору_24ч_%": m["ход_24ч_%"] - s24})
    for k in ("перекос_2%", "глубина_1%_к_обороту", "тейкер_перекос_1ч", "базис_перп_спот_бп", "доля_спота_в_обороте", "HL_против_Gate_бп",
              "HL_оборот_к_Gate", "монета_к_сектору_24ч_%", "сектор_6ч_%", "упоминаний_24ч"):
        rank_by_hour(M, k)
    # ── исход и средний ход всех монет ──
    R = {}
    for c, D in U.items():
        P = D["perp"]
        for T in M[c]:
            if T in P and T + H * 3600 in P and P[T][0] > 0: R[(c, T)] = P[T + H * 3600][0] / P[T][0] - 1
    mk = collections.defaultdict(list)
    for (c, T), r in R.items(): mk[T].append(r)
    mk = {T: float(np.mean(v)) for T, v in mk.items() if len(v) >= 10}
    hl0 = min([min(U[c]["hl"]) for c in U if U[c].get("hl")] or [ts(START)])
    win = {"year": (ts(START), ts(END)), "book": (ts(BOOK0), ts(END)), "tg": (tg_from or ts(END), ts(END)), "hl": (max(hl0, ts(START)), ts(END))}
    tests = []; names_ = {"book": "стакан Binance", "year": "архив Binance", "hl": "Hyperliquid", "tg": "Telegram"}
    for n, (tid, conds, d, src) in enumerate(RULES, 1):
        a, b = win[src]; rows = []
        for c in M:
            busy = 0
            for T in sorted(M[c]):
                if T < busy or not (a <= T <= b) or (c, T) not in R or T not in mk: continue
                if not holds(M[c][T], conds): continue
                r = R[(c, T)]; rows.append((T, d * (r - mk[T]), d * r - COST)); busy = T + H * 3600
        cut = int(a + K.CUT * (b - a))
        name = ("лонг" if d > 0 else "шорт") + ": " + " и ".join(f"{k}{op}{thr}" for k, op, thr in conds)
        note = None if rows else f"нет данных ({names_[src]})"
        tests.append(K.test(f"WIDE1_{tid}", n, name, rows, cut, side="задана правилом реестра", note=note,
                            extra={"источник": names_[src], "окно": [time.strftime("%d.%m.%Y", time.gmtime(a)), time.strftime("%d.%m.%Y", time.gmtime(b))],
                                   "граница": time.strftime("%d.%m.%Y", time.gmtime(cut))}))
    pl = [t for t in tests if t["id"] in ("WIDE1_W16", "WIDE1_W17") and K.passes(t.get("поиск"), THR)]
    K.save(out, "wide1", PLAN, tests, {"монет": len(U), "со_стаканом": sum(1 for c in U if U[c].get("book")),
                                       "с_HL": sum(1 for c in U if U[c].get("hl")), "постов_Telegram": len(posts), "telegram": tgstat,
                                       "секторов": len(members), "пустышка_прошла": bool(pl), "образцы": SAMPLE,
                                       "секунд": round(time.time() - t0)})
