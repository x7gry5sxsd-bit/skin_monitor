"""ЛАБ-1 (14.12): пять идей «вне привычного» на бесплатной истории. Формулы и сетки зафиксированы 14.12 ДО данных.
Протокол: время каждой идеи делится 70/30; ПОИСК (выбор варианта из маленькой сетки) — только на первых 70%; выбранный
вариант проверяется на закрытых 30% ОДИН раз. Поправка на перебор: 5 идей → проверка проходит при t ≥ 2,6 (≈ p < 0,005,
одна сторона) и плюсе на поиске. t считается по кластерам (неделя/месяц/событие) — сделки одного кластера зависимы.
Ход — сверх BTC (кроме фандинга), издержки в каждой сделке. Ничего не торгует.

  Л1 «логистика денег»: стейблкоины на сети растут быстрее всех стейблкоинов → родной токен сети сверх BTC.
     (Отличие от N2 журнала: там общий выпуск → BTC; здесь — куда переезжают деньги между сетями.)
  Л2 «экономика внимания»: всплеск просмотров статьи Википедии о монете → монета отстаёт от BTC (внимание приходит в конце).
  Л3 «теория игр / две популяции»: фандинг Hyperliquid сильно выше (ниже) Binance → против переплачивающих.
     (Отличие от M8: там расписание расчётов на одной бирже; здесь — разница между биржами с разной публикой.)
  Л4 «ритмы людей»: зарплата в Корее (25-е) → альты корейских бирж сверх BTC; праздники (Соллаль, Чусок) → отстают.
     (Отличие от H4/M9: там час суток и экспирации; здесь — календарь денег корейской розницы.)
  Л5 «сеть разработчиков»: всплеск коммитов в репозитории монеты → монета сверх BTC (работа видна раньше цены)."""
import io, json, math, os, random, time, zipfile
from datetime import datetime, timezone, timedelta
import requests

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (research)"
DAY = 86400
T_PASS = 2.6
CUT = 0.7

def get(url, params=None, js=None, tries=4, raw=False):
    for k in range(tries):
        try:
            r = S.post(url, json=js, timeout=30) if js is not None else S.get(url, params=params, timeout=30)
            if r.status_code == 200: return r.content if raw else r.json()
            if r.status_code in (202, 429): time.sleep(5 + 5 * k); continue
            return None
        except Exception:
            time.sleep(2 + 2 * k)
    return None

# ───────────── цены ─────────────
def bn_klines(sym, interval, start_ms, end_ms):
    out = {}; a = start_ms
    step = {"1d": DAY, "1h": 3600}[interval] * 1000
    while a < end_ms:
        d = get("https://data-api.binance.vision/api/v3/klines", {"symbol": sym, "interval": interval, "startTime": a, "limit": 1000})
        if not d: break
        for x in d: out[int(x[0]) // 1000] = (float(x[1]), float(x[4]))
        if len(d) < 1000: break
        a = int(d[-1][0]) + step
        time.sleep(0.15)
    return out                                     # {начало свечи (с): (открытие, закрытие)}

PX = {}
def daily(sym, start=1577836800):
    k = (sym, "1d")
    if k not in PX:
        PX[k] = bn_klines(f"{sym}USDT", "1d", start * 1000, int(time.time()) * 1000)
    return PX[k]

def ret_close(dd, d0, d1):
    """Доходность от закрытия дня d0 до закрытия дня d1 (d — полночь UTC)."""
    a, b = dd.get(d0), dd.get(d1)
    return (b[1] / a[1] - 1) if a and b and a[1] > 0 else None

# ───────────── статистика ─────────────
def stats(tr):
    """tr: [{r, k (кластер), t}] → n, ср, % в плюсе, t по кластерам, ДИ бутстрепом по кластерам."""
    if len(tr) < 5: return None
    rs = [x["r"] for x in tr]; n = len(rs); m = sum(rs) / n
    cl = {}
    for x in tr: cl.setdefault(x["k"], []).append(x["r"])
    g = [sum(v) - m * len(v) for v in cl.values()]
    se = math.sqrt(sum(z * z for z in g)) / n
    keys = list(cl.values()); rnd = random.Random(3); bs = []
    for _ in range(800):
        smp = [keys[rnd.randrange(len(keys))] for _ in keys]
        bs.append(sum(sum(v) for v in smp) / sum(len(v) for v in smp))
    bs.sort()
    return {"n": n, "кластеров": len(cl), "ср_%": round(100 * m, 2), "в_плюсе_%": round(100 * sum(r > 0 for r in rs) / n),
            "t": round(m / se, 2) if se > 0 else 0.0, "ДИ95_%": [round(100 * bs[20], 2), round(100 * bs[779], 2)]}

def protocol(name, story, variants, t_min, t_max):
    """variants: {имя: [сделки]}. Поиск на первых 70% времени, лучший вариант — один раз на закрытых 30%."""
    cut = t_min + CUT * (t_max - t_min)
    search = {}
    for v, tr in variants.items():
        s = stats([x for x in tr if x["t"] < cut])
        if s: search[v] = s
    out = {"идея": name, "суть": story, "граница_поиск_проверка": datetime.fromtimestamp(cut, timezone.utc).strftime("%Y-%m-%d"),
           "вариантов_в_сетке": len(variants), "поиск": search}
    if not search:
        out["вердикт"] = "нет данных"; return out
    best = max(search, key=lambda v: search[v]["t"])
    chk = stats([x for x in variants[best] if x["t"] >= cut])
    out["выбран_на_поиске"] = best; out["проверка_закрытых_30%"] = chk
    ok = bool(chk and chk["ср_%"] > 0 and chk["t"] >= T_PASS and search[best]["ср_%"] > 0)
    out["вердикт"] = ("✅ прошла" if ok else "⏳ кандидат (знак тот же, t < 2,6)" if chk and chk["ср_%"] > 0 and search[best]["ср_%"] > 0
                      else "❌ не прошла" if chk else "нет данных на проверке")
    if chk and (chk["в_плюсе_%"] >= 80 or chk["ср_%"] >= 8):
        out["слишком_хорошо"] = "проверить: нет ли заглядывания/выжившего"
    return out

def midnight(ts): return int(ts) // DAY * DAY

# ───────────── Л1: стейблкоины по сетям ─────────────
CHAINS = {"Ethereum": "ETH", "Solana": "SOL", "Tron": "TRX", "BSC": "BNB", "Arbitrum": "ARB", "Avalanche": "AVAX",
          "Polygon": "POL", "Optimism": "OP", "Sui": "SUI", "Aptos": "APT", "Near": "NEAR", "Sei": "SEI", "TON": "TON",
          "Algorand": "ALGO", "Stellar": "XLM", "Hedera": "HBAR", "Cardano": "ADA", "Celo": "CELO", "Mantle": "MNT", "Kava": "KAVA"}

def llama_chain(ch):
    d = get(f"https://stablecoins.llama.fi/stablecoincharts/{ch}") or []
    out = {}
    for x in d:
        try:
            v = ((x.get("totalCirculatingUSD") or x.get("totalCirculating") or {}).get("peggedUSD"))
            if v: out[midnight(int(x["date"]))] = float(v)
        except Exception:
            pass
    return out

def idea1(out):
    tot = llama_chain("all")                              # все стейблкоины всех сетей
    btc = daily("BTC"); variants = {}; diag = {}; tmin, tmax = 9e18, 0
    data = {}
    for ch, tok in CHAINS.items():
        s = llama_chain(ch); px = daily(tok) if s else {}
        diag[ch] = {"дней_стейблов": len(s), "дней_цены": len(px)}
        if len(s) > 200 and len(px) > 200: data[ch] = (s, px)
    for thr in (0.03, 0.05, 0.10):
        for H in (3, 7):
            tr = []
            for ch, (s, px) in data.items():
                busy = 0
                for d in sorted(s):
                    if d < busy or s.get(d - 7 * DAY, 0) <= 0 or tot.get(d, 0) <= 0 or tot.get(d - 7 * DAY, 0) <= 0: continue
                    rel = (s[d] / s[d - 7 * DAY] - 1) - (tot[d] / tot[d - 7 * DAY] - 1)
                    if rel < thr or s[d] < 50e6: continue               # сеть с ≥ $50 млн стейблкоинов
                    e = d + DAY                                          # вход — закрытие следующего дня (данные дня d известны после)
                    r, rb = ret_close(px, e, e + H * DAY), ret_close(btc, e, e + H * DAY)
                    if r is None or rb is None: continue
                    tr.append({"r": r - rb - 0.004, "k": e // (7 * DAY), "t": e, "c": ch}); busy = e + H * DAY
                    tmin, tmax = min(tmin, e), max(tmax, e)
            variants[f"рост сети сверх всех ≥{int(thr * 100)}% за 7 дн → лонг токена сверх BTC {H} дн"] = tr
    out["Л1"] = protocol("Л1 логистика денег (стейблкоины по сетям)", "деньги переезжают в сеть раньше, чем растёт её токен",
                         variants, tmin, tmax); out["Л1"]["данные"] = diag

# ───────────── Л2: Википедия ─────────────
WIKI = {"BTC": "Bitcoin", "ETH": "Ethereum", "DOGE": "Dogecoin", "SOL": "Solana_(blockchain_platform)", "XRP": "XRP_Ledger",
        "ADA": "Cardano_(blockchain_platform)", "LTC": "Litecoin", "SHIB": "Shiba_Inu_(cryptocurrency)", "DOT": "Polkadot_(cryptocurrency)",
        "TRX": "Tron_(cryptocurrency)", "AVAX": "Avalanche_(blockchain_platform)", "LINK": "Chainlink_(blockchain)", "XMR": "Monero",
        "PEPE": "Pepe_(cryptocurrency)", "TON": "Toncoin", "BNB": "Binance", "HBAR": "Hedera_(distributed_ledger)",
        "XLM": "Stellar_(payment_network)", "BCH": "Bitcoin_Cash", "ETC": "Ethereum_Classic", "ATOM": "Cosmos_(blockchain)",
        "ALGO": "Algorand", "FIL": "Filecoin", "NEAR": "Near_Protocol", "UNI": "Uniswap", "AAVE": "Aave", "ICP": "Internet_Computer",
        "APT": "Aptos_(blockchain)", "SUI": "Sui_(blockchain)", "ARB": "Arbitrum", "WLD": "Worldcoin", "TAO": "Bittensor",
        "ZEC": "Zcash", "DASH": "Dash_(cryptocurrency)", "EOS": "EOS.IO", "XTZ": "Tezos", "VET": "VeChain", "SAND": "The_Sandbox",
        "MANA": "Decentraland", "AXS": "Axie_Infinity", "TRUMP": "$Trump", "BONK": "Bonk_(cryptocurrency)", "FLOKI": "Floki"}

def wiki(article):
    d = get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{article}/daily/20200101/"
            + datetime.now(timezone.utc).strftime("%Y%m%d"))
    out = {}
    for x in (d or {}).get("items", []):
        ts = int(datetime.strptime(x["timestamp"][:8], "%Y%m%d").replace(tzinfo=timezone.utc).timestamp())
        out[ts] = x["views"]
    return out

def idea2(out):
    btc = daily("BTC"); diag = {}; data = {}; tmin, tmax = 9e18, 0
    for c, a in WIKI.items():
        if c == "BTC": continue
        v = wiki(a); px = daily(c) if v else {}
        diag[c] = {"дней_просмотров": len(v), "дней_цены": len(px)}
        if len(v) > 200 and len(px) > 200: data[c] = (v, px)
        time.sleep(0.1)
    variants = {}
    for k in (2, 3, 5):
        for H in (7, 14):
            tr = []
            for c, (v, px) in data.items():
                ds = sorted(v); busy = 0
                for i in range(30, len(ds)):
                    d = ds[i]
                    if d < busy: continue
                    base = sorted(v[x] for x in ds[i - 30:i])[15]
                    if base < 300 or v[d] < k * base: continue
                    e = d + DAY
                    r, rb = ret_close(px, e, e + H * DAY), ret_close(btc, e, e + H * DAY)
                    if r is None or rb is None: continue
                    tr.append({"r": -(r - rb) - 0.004, "k": e // (7 * DAY), "t": e, "c": c}); busy = e + H * DAY
                    tmin, tmax = min(tmin, e), max(tmax, e)
            variants[f"просмотры ≥×{k} к медиане 30 дн → монета отстаёт от BTC {H} дн (шорт пары)"] = tr
    out["Л2"] = protocol("Л2 экономика внимания (Википедия)", "внимание розницы приходит в конце движения — после всплеска монета отстаёт",
                         variants, tmin, tmax); out["Л2"]["данные"] = diag

# ───────────── Л3: фандинг Hyperliquid против Binance ─────────────
HL = ["BTC", "ETH", "SOL", "DOGE", "XRP", "AVAX", "LINK", "ARB", "OP", "SUI", "APT", "BNB", "LTC", "INJ", "TIA", "SEI", "NEAR",
      "AAVE", "WIF", "ADA", "DOT", "ATOM", "FIL", "TRX", "WLD", "ENA", "ONDO", "JUP", "TAO", "HYPE"]

def hl_funding(c, start_ms):
    out = {}; a = start_ms; now = int(time.time() * 1000)
    while a < now:
        d = get("https://api.hyperliquid.xyz/info", js={"type": "fundingHistory", "coin": c, "startTime": a})
        if not d: break
        for x in d: out[int(x["time"]) // 1000 // 3600 * 3600] = float(x["fundingRate"])
        last = int(d[-1]["time"])
        if last <= a or len(d) < 400: break
        a = last + 1; time.sleep(0.2)
    return out                                             # {час: ставка за час}

def bn_funding(c, months):
    out = {}
    for ym in months:
        b = get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{c}USDT/{c}USDT-fundingRate-{ym}.zip", raw=True)
        if not b: continue
        try:
            z = zipfile.ZipFile(io.BytesIO(b)); txt = z.read(z.namelist()[0]).decode()
            for ln in txt.splitlines()[1:]:
                p = ln.split(",")
                out[int(p[0]) // 1000 // 3600 * 3600] = float(p[2])
        except Exception:
            pass
    return out                                             # {час расчёта: ставка за период (обычно 8 ч)}

def idea3(out):
    start = int(datetime(2023, 6, 1, tzinfo=timezone.utc).timestamp())
    months = []; d = datetime(2023, 6, 1)
    while d < datetime.now():
        months.append(d.strftime("%Y-%m")); d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    diag = {}; data = {}; tmin, tmax = 9e18, 0
    for c in HL:
        hf = hl_funding(c, start * 1000); bf = bn_funding(c, months) if hf else {}
        px = bn_klines(f"{c}USDT", "1h", start * 1000, int(time.time()) * 1000) if hf and bf else {}
        diag[c] = {"часов_HL": len(hf), "расчётов_Binance": len(bf), "часов_цены": len(px)}
        if len(hf) > 2000 and len(bf) > 300 and len(px) > 2000: data[c] = (hf, bf, px)
    variants = {}
    for q in (0.0002, 0.0005, 0.001):
        for H in (8, 24):
            tr = []
            for c, (hf, bf, px) in data.items():
                busy = 0
                for T in sorted(bf):
                    if T < busy: continue
                    hl8 = [hf.get(T - 3600 * k) for k in range(8)]
                    if any(x is None for x in hl8): continue
                    gap = sum(hl8) - bf[T]                    # HL за 8 ч минус Binance за тот же период
                    if abs(gap) < q: continue
                    side = -1 if gap > 0 else 1              # против тех, кто переплачивает
                    e = T + 3600                              # вход — открытие следующего часа после расчёта
                    a, b = px.get(e), px.get(e + H * 3600)
                    if not a or not b: continue
                    fu = sum(bf.get(e + 3600 * k, 0.0) for k in range(H))     # фактический фандинг Binance за удержание
                    tr.append({"r": side * (b[0] / a[0] - 1) - 0.002 - side * fu, "k": e // DAY, "t": e, "c": c}); busy = e + H * 3600
                    tmin, tmax = min(tmin, e), max(tmax, e)
            variants[f"|HL − Binance| ≥ {q * 100:.2f}% за 8 ч → против переплачивающих, {H} ч"] = tr
    out["Л3"] = protocol("Л3 две популяции (фандинг Hyperliquid против Binance)",
                         "на Hyperliquid другие трейдеры: когда они платят сильно больше Binance — они перегружены, цена идёт против них",
                         variants, tmin, tmax); out["Л3"]["данные"] = diag

# ───────────── Л4: корейский календарь ─────────────
HOLI = [("2021-02-11", "2021-02-13"), ("2021-09-20", "2021-09-22"), ("2022-01-31", "2022-02-02"), ("2022-09-09", "2022-09-12"),
        ("2023-01-21", "2023-01-24"), ("2023-09-28", "2023-10-01"), ("2024-02-09", "2024-02-12"), ("2024-09-16", "2024-09-18"),
        ("2025-01-28", "2025-01-30"), ("2025-10-05", "2025-10-08"), ("2026-02-16", "2026-02-18"), ("2026-09-24", "2026-09-26")]

def ts(s): return int(datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())

def idea4(out):
    mk = get("https://api.upbit.com/v1/market/all") or []
    krw = sorted({x["market"][4:] for x in mk if x.get("market", "").startswith("KRW-")} - {"BTC", "ETH", "XRP", "USDT", "USDC", "SOL", "DOGE"})
    btc = daily("BTC", ts("2021-01-01")); px = {}
    for c in krw[:120]:
        d = daily(c, ts("2021-01-01"))
        if len(d) > 300: px[c] = d
    diag = {"монет_KRW_Upbit": len(krw), "с_ценой_Binance": len(px)}
    variants = {}; tmin, tmax = 9e18, 0
    for a, b in ((-1, 2), (0, 3), (-1, 1)):
        tr = []
        for y in range(2021, 2027):
            for mth in range(1, 13):
                d = datetime(y, mth, 25, tzinfo=timezone.utc)
                while d.weekday() >= 5: d -= timedelta(days=1)          # выходные → зарплата в пятницу
                p = int(d.timestamp())
                e0, e1 = p + a * DAY, p + b * DAY
                if e1 > time.time() - DAY: continue
                rb = ret_close(btc, e0, e1)
                if rb is None: continue
                for c, dd in px.items():
                    r = ret_close(dd, e0, e1)
                    if r is not None: tr.append({"r": r - rb - 0.004, "k": p, "t": p, "c": c})
                tmin, tmax = min(tmin, p), max(tmax, p)
        variants[f"зарплата 25-го: лонг корейских альтов сверх BTC с дня {a:+d} до {b:+d}"] = tr
    out["Л4"] = protocol("Л4 ритмы людей: корейская зарплата", "в день зарплаты розница Кореи получает деньги и покупает свои монеты",
                         variants, tmin, tmax)
    tr = []
    for s0, s1 in HOLI:
        e0, e1 = ts(s0) - DAY, ts(s1)
        rb = ret_close(btc, e0, e1)
        if rb is None: continue
        for c, dd in px.items():
            r = ret_close(dd, e0, e1)
            if r is not None: tr.append({"r": -(r - rb) - 0.004, "k": e0, "t": e0, "c": c})
    out["Л4б"] = {"идея": "Л4б праздники Кореи (Соллаль, Чусок): корейские альты отстают от BTC (шорт пары)",
                  "все_праздники": stats(tr), "праздников": len(HOLI), "примечание": "12 праздников — мало для вывода; только описание"}
    out["Л4"]["данные"] = diag

# ───────────── Л5: GitHub ─────────────
def idea5(out):
    mk = get("https://api.coingecko.com/api/v3/coins/markets", {"vs_currency": "usd", "order": "market_cap_desc", "per_page": 120, "page": 1}) or []
    repos = {}; diag = {"монет": len(mk), "запросов_github": 0, "ответов_202_или_лимит": 0}
    for x in mk:
        sym = x["symbol"].upper()
        if sym in ("USDT", "USDC", "BTC", "DAI", "FDUSD", "USDE", "WBTC", "STETH", "WETH"): continue
        d = get(f"https://api.coingecko.com/api/v3/coins/{x['id']}", {"localization": "false", "tickers": "false", "market_data": "false",
                                                                        "community_data": "false", "developer_data": "false"})
        time.sleep(4)
        gh = [u for u in ((d or {}).get("links", {}).get("repos_url", {}).get("github") or []) if u.count("/") >= 4]
        if gh: repos[sym] = gh[0].rstrip("/").split("github.com/")[-1]
        if len(repos) >= 28: break                          # без ключа GitHub даёт 60 запросов в час
    btc = daily("BTC"); hist = {}
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok: S.headers["Authorization"] = f"Bearer {tok}"
    for sym, rp in repos.items():
        if rp.count("/") != 1: continue
        w = None
        for k in range(2):
            try:
                r = S.get(f"https://api.github.com/repos/{rp}/stats/commit_activity", timeout=30); diag["запросов_github"] += 1
            except Exception:
                continue
            if r.status_code == 200 and isinstance(r.json(), list) and r.json(): w = r.json(); break
            diag["ответов_202_или_лимит"] += 1; time.sleep(10)
        if w: hist[sym] = {int(x["week"]): int(x["total"]) for x in w}
        time.sleep(1)
    diag["репозиториев_с_историей"] = len(hist)
    variants = {}; tmin, tmax = 9e18, 0
    for H in (14, 28):
        tr = []
        for sym, wk in hist.items():
            px = daily(sym)
            ws = sorted(wk); busy = 0
            for i in range(8, len(ws)):
                w0 = ws[i]
                base = sum(wk[x] for x in ws[i - 8:i]) / 8
                if w0 < busy or wk[w0] < 20 or wk[w0] < 2 * max(base, 1): continue
                e = midnight(w0 + 8 * DAY)                    # неделя (вс–сб) закончилась → вход в понедельник
                r, rb = ret_close(px, e, e + H * DAY), ret_close(btc, e, e + H * DAY)
                if r is None or rb is None: continue
                tr.append({"r": r - rb - 0.004, "k": e // (7 * DAY), "t": e, "c": sym}); busy = e + H * DAY
                tmin, tmax = min(tmin, e), max(tmax, e)
        variants[f"коммиты недели ≥ ×2 к 8 неделям (≥20) → монета сверх BTC {H} дн"] = tr
    out["Л5"] = protocol("Л5 сеть разработчиков (GitHub)", "работа команды видна в коде раньше, чем в цене", variants, tmin, tmax)
    out["Л5"]["данные"] = diag; out["Л5"]["ограничение"] = "GitHub отдаёт только последние 52 недели — проверка короткая"

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time(); res = {"версия": "ЛАБ-1 · 14.12", "порог_t": T_PASS}
    for name, fn in (("Л1", idea1), ("Л2", idea2), ("Л3", idea3), ("Л4", idea4), ("Л5", idea5)):
        try:
            fn(res)
        except Exception as e:
            import traceback
            res[name] = {"ошибка": traceback.format_exc()[-1500:]}
        res["сек"] = int(time.time() - t0)
        json.dump(res, open(f"{out}/01_summary.json", "w"), ensure_ascii=False, indent=1)   # пишу после каждой идеи
