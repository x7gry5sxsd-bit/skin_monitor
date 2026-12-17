"""ОХОТА ЗА ВЫНУЖДЕННЫМИ УЧАСТНИКАМИ (16.12) — каждую ночь на серверах GitHub (расписание в main: .github/workflows/nightly.yml).

Идея: перевес у нас на истории был только там, где кто-то ОБЯЗАН купить или продать (листинг в Корее, делистинг Binance,
тег мониторинга). Поэтому каждую ночь проверяю каталог таких ситуаций на свежей истории объявлений бирж.

ПРЕДРЕГИСТРАЦИЯ (правила записаны до данных; менять задним числом нельзя — только добавлять новые гипотезы с новым id):
  Событие — объявление биржи. Монеты — тикеры из заголовка, у которых есть перп Gate. Одна монета в одной гипотезе —
  не чаще раза в 7 дней (первое объявление). Вход — закрытие часовой свечи Gate, начавшейся не раньше чем через 1 ч после
  объявления (страховка от заглядывания и от нашей задержки). Выход — через H (1 / 3 / 7 дн) по закрытию часа, без стопа.
  Издержки 0,4% на круг + фактический фандинг Gate за удержание. Мера — ход в нашу сторону СВЕРХ BTC за то же окно
  (рынок вычитается), и отдельно — итог сделки после издержек.
  Протокол: при первом расчёте, где у гипотезы ≥ 30 событий, граница 70/30 по времени ЗАМОРАЖИВАЕТСЯ. Поиск (первые 70%):
  ≥ 20 событий, сверх BTC > 0 с t по неделям ≥ порога Бонферрони на ВСЕ проверки журнала (226 до охоты + все проверки охоты),
  итог сделки > 0, обе половины поиска > 0. Прошедшие поиск — ОДИН раз смотрятся на закрытых 30%, когда там ≥ 10 созревших
  событий: сверх BTC > 0 с t ≥ 2 и итог > 0 → «✅ прошла» → тихая бумага бота (без денег). Вердикты замораживаются.
  F08 — контроль конвейера: листинг Upbit → шорт уже доказан (t 4,2); если F08 не проходит, ослеп сам конвейер.

Каталог (направление — со стороны вынужденного участника):
  F01 OKX делистинг спота → шорт (держатели обязаны продать)
  F02 OKX делистинг фьючерса/свопа → шорт (открытые позиции закрываются принудительно)
  F03 OKX снижение плеча / маржинальных уровней / залога → шорт (принудительное снижение позиций)
  F04 OKX раздача (Jumpstart, airdrop, distribution) → шорт (получатели продают бесплатные монеты)
  F05 Upbit окончание торгов (거래지원 종료) → шорт
  F06 Upbit метка предупреждения (유의 종목 지정, не снятие) → шорт
  F07 Upbit приостановка ввода/вывода по монете (입출금 중단) → шорт на Gate после возобновления не проверяю — только описание:
      направление не задано вынужденностью, поэтому F07 НЕ торговая гипотеза (копится как событие).
  F08 Upbit новый листинг (신규 거래지원, KRW) → шорт (контроль конвейера)

ДОБАВЛЕНО 17.12 (v2, новые id; старые вердикты не трогаются; порог — на все проверки вместе с новыми):
  F09 Upbit приостановка ввода/вывода (события F07) → шорт: арбитраж закрыт, держатели в Корее не могут вывести —
      проверяю, что делает мировая цена. F10 — то же событие → лонг (направление вынужденностью не задано, проверяю обе
      стороны; это 6 проверок, они входят в поправку).
  F11 Binance Futures снижает плечо / меняет маржинальные уровни (Leverage & Margin Tiers) → шорт: держатели крупных позиций
      обязаны довнести маржу или сократить позицию.
  F12 Binance Futures снимает перп с торгов (Delist ... Perpetual) → шорт: открытые позиции закрываются принудительно.
  Источник Binance — официальный Telegram-канал объявлений (t.me/s/binance_announcements), время — время поста.
"""
import os, re, json, math, time, statistics as st, collections, datetime as dt
from statistics import NormalDist
import requests

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
GT = "https://api.gateio.ws/api/v4/futures/usdt"
HOURS = (24, 72, 168)
COST = 0.004
BASE_TESTS = 226                     # проверено до охоты (счётчик журнала на 14.12)
HIST_FROM = int(dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc).timestamp())
PREV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prev_hunt.json")
HYP = {
    "F01": ("OKX: делистинг спота", "шорт", -1),
    "F02": ("OKX: делистинг фьючерса или свопа", "шорт", -1),
    "F03": ("OKX: снижение плеча, маржинальных уровней или залога", "шорт", -1),
    "F04": ("OKX: раздача (Jumpstart, airdrop)", "шорт", -1),
    "F05": ("Upbit: окончание торгов монетой", "шорт", -1),
    "F06": ("Upbit: метка предупреждения", "шорт", -1),
    "F08": ("Upbit: новый листинг (контроль конвейера)", "шорт", -1),
    "F09": ("Upbit: приостановка ввода/вывода → шорт", "шорт", -1),
    "F10": ("Upbit: приостановка ввода/вывода → лонг", "лонг", 1),
    "F11": ("Binance: снижение плеча / маржинальные уровни фьючерса", "шорт", -1),
    "F12": ("Binance: снятие перпа с торгов", "шорт", -1),
}
ALIAS = {"F09": "F07", "F10": "F07"}          # гипотезы на событиях другой группы
LOG = []
STOP = {"OKX", "USDT", "USD", "USDC", "SPOT", "API", "UTC", "KRW", "BTC_", "NFT", "DEX", "CEX", "AND", "THE", "FOR", "ETF", "VIP", "P2P",
        "WEB", "APP", "EU", "US", "UK", "OTC", "TRY", "EUR", "BRL", "AED", "SGD", "AUD"}

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s[:300]); print(s, flush=True)

def get(url, **p):
    for i in range(5):
        try:
            r = S.get(url, params=p, timeout=30)
            if r.status_code == 429: time.sleep(2 * (i + 1)); continue
            if r.status_code != 200: return None
            return r.json()
        except Exception:
            time.sleep(2 * (i + 1))
    return None

# ───────── объявления ─────────
def okx_ann():
    """→ [(t, annType, title)] или None, если OKX не отвечает."""
    ty = get("https://www.okx.com/api/v5/support/announcement-types")
    types = [x.get("annType") for x in (ty or {}).get("data") or [] if x.get("annType")]
    if not types: return None
    log("OKX типы объявлений:", ", ".join(types))
    want = [t for t in types if re.search(r"delist|trading-update|jumpstart|airdrop|new-listing|deposit", t)]
    out = []
    for at in want:
        for page in range(1, 80):
            d = get("https://www.okx.com/api/v5/support/announcements", annType=at, page=page)
            dd = ((d or {}).get("data") or [{}])[0]
            items = dd.get("details") or []
            if not items: break
            for x in items:
                out.append((int(x.get("pTime") or 0) / 1000, at, x.get("title") or ""))
            if min(int(x.get("pTime") or 0) for x in items) / 1000 < HIST_FROM or page >= int(dd.get("totalPage") or 1): break
            time.sleep(0.25)
    return out

def upbit_tg(channel="upbit_news", tag="upbit"):
    """(16.12) Telegram-канал (Upbit — запасной путь, Binance — основной): t.me/s/<канал>, листаю назад до HIST_FROM. Время — время поста."""
    out, before = [], None
    for _ in range(600):
        try:
            r = S.get(f"https://t.me/s/{channel}", params={"before": before} if before else None, timeout=30)
        except Exception:
            time.sleep(3); continue
        if r.status_code != 200: break
        ids, old = [], False
        for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
            pid = re.search(r'data-post="[^"/]+/(\d+)"', blk)
            txt = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
            tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
            if not pid: continue
            ids.append(int(pid.group(1)))
            if txt and tm:
                t = dt.datetime.fromisoformat(tm.group(1).replace("Z", "+00:00")).timestamp()
                body = re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", txt.group(1))).replace("&amp;", "&")
                out.append((t, tag, body[:1500])); old |= t < HIST_FROM
        if not ids or old: break
        before = min(ids); time.sleep(0.4)
    return out or None

def upbit_ann():
    out = []
    for page in range(1, 400):
        d = get("https://api-manager.upbit.com/api/v1/announcements", os="web", page=page, per_page=20, category="trade")
        data = (d or {}).get("data") or {}
        items = data.get("notices") or data.get("list") or []
        if not items: break
        old = False
        for x in items:
            ts = x.get("first_listed_at") or x.get("listed_at") or x.get("created_at")
            try: t = dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
            except Exception: continue
            out.append((t, "upbit", x.get("title") or ""))
            old |= t < HIST_FROM
        if old or page >= int(data.get("total_pages") or 1): break
        time.sleep(0.25)
    return out or None

def classify(src, at, title):
    T = title.lower()
    if src == "okx":
        if "delist" in at or "delist" in T:
            return "F02" if re.search(r"perpetual|futures|swap|expiry", T) else ("F01" if not re.search(r"margin|convert|earn|loan", T) else None)
        if ("trading-update" in at or "adjust" in T) and re.search(r"leverage|tier|margin|collateral|position limit", T) \
                and re.search(r"adjust|reduc|lower|decreas|updat|change", T):
            return "F03"
        if "jumpstart" in at or re.search(r"airdrop|jumpstart|distribut", T):
            return "F04"
        return None
    if src == "binance":
        if re.search(r"leverage", T) and re.search(r"tier|margin", T) and re.search(r"updat|adjust|reduc|lower|decreas", T):
            return "F11"
        if "delist" in T and "perpetual" in T: return "F12"
        return None
    if "거래지원 종료" in title: return "F05"
    if "유의 종목" in title and "해제" not in title and "지정" in title: return "F06"
    if "입출금" in title and "중단" in title: return "F07"
    if "신규 거래지원" in title and "KRW" in title: return "F08"
    return None

def tickers(src, title, gc):
    if src == "upbit":
        c = re.findall(r"\(([A-Z0-9]{2,12})\)", title)
    elif src == "binance":
        c = [x[:-4] for x in re.findall(r"(?<![A-Za-z0-9])([A-Z0-9]{2,15}USDT)(?![A-Za-z0-9])", title)]
    else:
        c = re.findall(r"(?<![A-Za-z0-9])([A-Z][A-Z0-9]{1,11})(?![A-Za-z0-9])", title)
    out = []
    for x in c:
        x = x.replace("USDT", "") if x.endswith("USDT") and len(x) > 5 else x
        if x in STOP or x not in gc or x in out: continue
        out.append(x)
    return out

# ───────── цены ─────────
_BTC = {}
def candles(coin, a, b):
    d = get(f"{GT}/candlesticks", contract=f"{coin}_USDT", interval="1h", **{"from": int(a), "to": int(b)})
    return {int(x["t"]): float(x["c"]) for x in d or [] if float(x.get("c") or 0) > 0}

def btc(a, b):
    """Часовые закрытия BTC с кешем по месяцам."""
    out = {}
    for m in range(int(a) // (30 * 86400), int(b) // (30 * 86400) + 1):
        if m not in _BTC:
            _BTC[m] = candles("BTC", m * 30 * 86400, (m + 1) * 30 * 86400)
        out.update(_BTC[m])
    return out

def funding(coin, a, b):
    d = get(f"{GT}/funding_rate", contract=f"{coin}_USDT", limit=1000, **{"from": int(a), "to": int(b)})
    return [(int(x["t"]), float(x["r"])) for x in d or []]

def trade(coin, t, side):
    """→ {H: (итог, сверх_BTC)} для созревших горизонтов; None — нет свечей."""
    e0 = (int(t + 3600) // 3600) * 3600                      # свеча, начавшаяся ≥ 1 ч после объявления; вход — её закрытие
    now = time.time()
    c = candles(coin, e0 - 3600, e0 + max(HOURS) * 3600 + 3600)
    if e0 not in c: return None
    b = btc(e0 - 3600, e0 + max(HOURS) * 3600 + 3600)
    F = funding(coin, e0, e0 + max(HOURS) * 3600 + 3600)
    p0, b0 = c[e0], b.get(e0); res = {}
    for H in HOURS:
        k = e0 + H * 3600
        if k + 3600 > now: continue
        if k not in c or not b0 or k not in b: continue
        r = side * (c[k] / p0 - 1); rb = side * (b[k] / b0 - 1)
        fund = sum(-side * x for tt, x in F if e0 + 3600 < tt <= k + 3600)          # шорт получает положительную ставку
        res[H] = (r - COST + fund, r - rb)
    return res

# ───────── статистика ─────────
def wk(t): return int(t) // (7 * 86400)

def tstat(xs, ts):
    n = len(xs)
    if n < 3: return 0.0
    m = sum(xs) / n; g = collections.defaultdict(float)
    for x, t in zip(xs, ts): g[wk(t)] += x - m
    se = math.sqrt(sum(v * v for v in g.values())) / n
    return round(m / se, 2) if se > 0 else 0.0

def summ(ev, H):
    rows = [(e["t"], e["r"][str(H)]) for e in ev if str(H) in e["r"]]
    if not rows: return None
    ts = [r[0] for r in rows]; tr = [r[1][0] for r in rows]; ex = [r[1][1] for r in rows]; h = len(rows) // 2
    return {"n": len(rows), "итог_%": round(100 * st.mean(tr), 2), "сверх_BTC_%": round(100 * st.mean(ex), 2), "t": tstat(ex, ts),
            "в_плюсе_%": round(100 * sum(x > 0 for x in tr) / len(tr)),
            "половины_сверх_%": [round(100 * st.mean(ex[:h]), 2) if h else None, round(100 * st.mean(ex[h:]), 2)]}

# ───────── основа ─────────
def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time(); now = time.time()
    prev = {}
    try: prev = json.load(open(PREV))
    except Exception:
        try:                                    # (v2) запуск не из ночного расписания — прошлый реестр из ветки итогов
            r = S.get("https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/hunt/registry.json", timeout=30)
            prev = r.json() if r.status_code == 200 else {}
            log("прошлый реестр — из research-results" if prev else "прошлого реестра охоты нет — первый запуск")
        except Exception:
            log("прошлого реестра охоты нет — первый запуск")
    P = {h["id"]: h for h in prev.get("гипотезы") or []}
    gc = {x["name"][:-5] for x in (get(f"{GT}/contracts") or []) if x.get("name", "").endswith("_USDT")}
    log("перпов Gate:", len(gc))
    src = {}
    ok_ = okx_ann(); src["okx"] = f"{len(ok_)} объявлений" if ok_ is not None else "не отвечает серверам GitHub"
    up_ = upbit_ann(); src["upbit"] = f"{len(up_)} объявлений (API)" if up_ is not None else None
    if up_ is None:
        up_ = upbit_tg()
        src["upbit"] = f"{len(up_)} постов (API закрыт — Telegram-канал Upbit)" if up_ is not None else "не отвечает ни API, ни Telegram"
    bn_ = upbit_tg("binance_announcements", "binance")
    if bn_:                                          # (17.12) диагностика: как выглядят посты Binance и сколько совпадений по словам
        low = [b[2].lower() for b in bn_]
        log("Binance: «leverage»", sum("leverage" in x for x in low), "· «delist»", sum("delist" in x for x in low),
            "· «perpetual»", sum("perpetual" in x for x in low), "· «плеч»", sum("плеч" in x for x in low))
        for b in bn_[:3] + [x for x in bn_ if "leverage" in x[2].lower() or "delist" in x[2].lower()][:4]:
            log("Binance пример:", time.strftime("%d.%m.%Y", time.gmtime(b[0])), b[2][:220].replace("\n", " | "))
    src["binance"] = f"{len(bn_)} постов (Telegram-канал Binance)" if bn_ else "Telegram-канал Binance не отвечает"
    log("источники:", src)
    raw = [("okx", *x) for x in ok_ or []] + [("upbit", *x) for x in up_ or []] + [("binance", t, at, ti) for t, at, ti in bn_ or []]
    ev = collections.defaultdict(list); seen = {}
    for s, t, at, title in sorted(raw, key=lambda x: x[1]):
        if t < HIST_FROM: continue
        h = classify(s, at, title)
        if not h: continue
        for c in tickers(s, title, gc):
            k = (h, c)
            if t - seen.get(k, -1e18) < 7 * 86400: continue
            seen[k] = t
            ev[h].append({"t": t, "c": c, "title": title[:120]})
    for h, a in ALIAS.items():
        ev[h] = [dict(e) for e in ev.get(a, [])]
    log("событий по гипотезам:", {k: len(v) for k, v in ev.items()})
    for h, xs in ev.items():
        if h not in HYP: continue
        side = HYP[h][2]
        for e in xs:
            pe = next((y for y in (P.get(h) or {}).get("события") or [] if y["c"] == e["c"] and abs(y["t"] - e["t"]) < 60
                       and len(y.get("r") or {}) == len(HOURS)), None)
            if pe: e["r"] = pe["r"]; continue                                      # созревшие — из прошлой ночи
            try: r = trade(e["c"], e["t"], side)
            except Exception as x: r = None; log("сделка", h, e["c"], str(x)[:80])
            e["r"] = {str(k): [round(v[0], 5), round(v[1], 5)] for k, v in (r or {}).items()}
            time.sleep(0.05)
    n_tests = len(HYP) * len(HOURS)
    N = BASE_TESTS + n_tests
    thr = round(NormalDist().inv_cdf(1 - 0.025 / N), 2)
    reg = {"t": int(now), "проверок_всего": N, "порог_t": thr, "источники": src, "гипотезы": [], "журнал": LOG}
    report = {"новых_событий": 0, "новые_вердикты": [], "на_бумагу": [], "в_копилке": []}
    for h, (name, sd, side) in HYP.items():
        xs = [e for e in ev.get(h, []) if e.get("r")]
        old = P.get(h) or {}
        rec = {"id": h, "если": name, "то": f"{sd} перпа Gate, вход через ≥ 1 ч, держать 1 / 3 / 7 дн", "сторона": side,
               "событий": len(xs), "события": xs[-400:], "граница": old.get("граница"), "вердикты": dict(old.get("вердикты") or {}),
               "свежие": [{"c": e["c"], "t": e["t"], "title": e["title"]} for e in ev.get(h, []) if now - e["t"] <= 48 * 3600]}
        report["новых_событий"] += max(0, len(xs) - (old.get("событий") or 0))
        if not rec["граница"] and len(xs) >= 30:
            rec["граница"] = sorted(e["t"] for e in xs)[int(0.7 * len(xs))]
        cut = rec["граница"]
        rec["поиск"], rec["закрытые"] = {}, {}
        for H in HOURS:
            key = str(H)
            if not cut:
                rec["вердикты"].setdefault(key, f"⏳ копим ({len(xs)} из 30 событий)"); continue
            se = [e for e in xs if e["t"] < cut]; cl = [e for e in xs if e["t"] >= cut]
            s = summ(se, H); rec["поиск"][key] = s
            v = rec["вердикты"].get(key, "")
            if v.startswith(("✅", "❌")): continue                                # вердикт заморожен
            if not s or s["n"] < 20:
                rec["вердикты"][key] = f"⏳ копим (на поиске {s['n'] if s else 0} из 20)"; continue
            ok_s = s["t"] >= thr and s["сверх_BTC_%"] > 0 and s["итог_%"] > 0 and all((x or 0) > 0 for x in s["половины_сверх_%"])
            if not ok_s:
                rec["вердикты"][key] = f"❌ провалена на поиске (сверх BTC {s['сверх_BTC_%']:+.2f}%, t {s['t']}, порог {thr})"
                report["новые_вердикты"].append(f"{h} {H // 24} дн: {rec['вердикты'][key]}"); continue
            c = summ(cl, H); rec["закрытые"][key] = c
            if not c or c["n"] < 10:
                rec["вердикты"][key] = f"⏳ прошла поиск, ждёт закрытую часть ({c['n'] if c else 0} из 10)"; continue
            ok_c = c["сверх_BTC_%"] > 0 and c["t"] >= 2 and c["итог_%"] > 0
            rec["вердикты"][key] = (f"✅ прошла: закрытые 30% {c['итог_%']:+.2f}% после издержек, сверх BTC {c['сверх_BTC_%']:+.2f}%, t {c['t']}"
                                    if ok_c else f"❌ не подтвердилась на закрытых 30% (сверх BTC {c['сверх_BTC_%']:+.2f}%, t {c['t']})")
            report["новые_вердикты"].append(f"{h} {H // 24} дн: {rec['вердикты'][key]}")
            if ok_c: report["на_бумагу"].append(f"{h} {name}, {H // 24} дн")
        rec["статус"] = ("доказан" if any(v.startswith("✅") for v in rec["вердикты"].values()) else
                         "провален" if rec["вердикты"] and all(v.startswith("❌") for v in rec["вердикты"].values()) else "кандидат")
        if rec["статус"] == "кандидат": report["в_копилке"].append(f"{h}: {'; '.join(sorted(set(rec['вердикты'].values())))[:120]}")
        reg["гипотезы"].append(rec)
    reg["отчёт"] = report; reg["секунд"] = round(time.time() - t0)
    json.dump(reg, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False)
    log("готово за", reg["секунд"], "с; отчёт:", report)
