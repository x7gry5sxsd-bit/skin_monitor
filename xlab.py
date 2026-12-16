# xlab.py — 🔬 ЛАБОРАТОРИЯ (14.12): поиск без гипотез по базе событий xbase + сбор вперёд новых источников.
#   НИЧЕГО НЕ ТОРГУЕТ, в Telegram не пишет (итог — в /lab/brief и в ежедневной сводке через /all).
#
#   ПЕРЕБОР БЕЗ ГИПОТЕЗ (раз в сутки). Все события base_ev с ценой: одиночные типы (тип, вид) и ПАРЫ «событие A, затем B по той
#   же монете в течение 24 ч» × горизонты 1 ч / 4 ч / 24 ч / 7 дн; ход — сверх BTC (для альтов), издержки — как в xbase.
#   Защита от самообмана: при первом запуске граница по времени ЗАМОРАЖИВАЕТСЯ — первые 70% событий для поиска, последние 30%
#   закрыты. Поиск — только на 70%: проходят единицы с n ≥ 20, ≥ 5 днями, плюсом после издержек и |t по дням| выше порога
#   Бонферрони (0,05 / число проверенных единиц). Находки ЗАМОРАЖИВАЮТСЯ и один раз проверяются на закрытых 30% (тот же знак,
#   плюс после издержек, t ≥ 2). Итог проверки больше не пересчитывается; новые события после заморозки — отдельной строкой
#   «вперёд» (копится, не влияет на вердикт).
#
#   СБОР ВПЕРЁД (таблица lab_ts, в памяти ничего не копится):
#     deribit_skew  BTC/ETH раз в час: перекос опционов ≈ IV пута (страйк ~0,9 цены) − IV колла (~1,1), ближайшая экспирация 7–40 дн;
#     hl_ctx        Hyperliquid раз в час: фандинг, открытый интерес, премия к оракулу по 40 монетам;
#     app_rank      раз в сутки: места приложений бирж в топ-100 бесплатных App Store (США и Корея);
#     github        раз в неделю: коммиты за 52 недели по ~30 репозиториям крупных монет (ЛАБ-1 Л5 — кандидат, мало данных);
#   v1.1 (16.12): ПРОВЕРКА ЗАКРЫТОЙ ЧАСТИ ЖДЁТ ДАННЫХ. В v1 она прошла в день заморозки, когда у событий закрытой части ещё
#   не было отметок цены на горизонте находки (n = 0 → «нет данных»), и запиралась навсегда. Теперь: находки фиксируются один
#   раз (первый поиск, где они есть), а вердикт по каждой выносится один раз — когда горизонт созрел для всей закрытой части
#   (заморозка + горизонт + 1 сутки на отметки). Старый пустой итог v1 (все «нет данных») сбрасывается: закрытая часть тогда
#   не была увидена, протокол не нарушен.
#   Страницы (?t=STATS_TOKEN): /lab, /lab/brief. XLB_ON=0 — выключить.
import os, sys, time, json, math, threading, logging, statistics, re, calendar
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xlab v1.1 · 16.12"
HSEC = {"1h": 3600, "4h": 4 * 3600, "24h": 86400, "7d": 7 * 86400}
ON = env("XLB_ON", "1") == "1"
HZ = ("1h", "4h", "24h", "7d")
PAIR_WIN = 24 * 3600
MIN_N, MIN_DAYS = 20, 5
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
log = logging.getLogger("xlab")
L = {}
LOCK = threading.RLock()
APPS = {"coinbase": "Coinbase", "binance": "Binance", "crypto.com": "Crypto.com", "kraken": "Kraken", "okx": "OKX",
        "bybit": "Bybit", "upbit": "Upbit", "bithumb": "Bithumb", "robinhood": "Robinhood", "phantom": "Phantom",
        "metamask": "MetaMask", "trust": "Trust Wallet", "toss": "Toss", "moonshot": "Moonshot", "pump": "Pump.fun"}

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3 * 3600))

def mod(n):
    return sys.modules.get(n)

# ───────────── перебор ─────────────
def outcomes(rows):
    """base_ev → [{t, sym, unit (тип/вид), day, r{H}, c}] — ход сверх BTC, издержки как в xbase."""
    xb = mod("xbase"); cost_of = getattr(xb, "cost_of", lambda s, src: 0.004)
    out = []
    for t, kind, sub, sym, src, p0, b0, m in rows:
        try:
            m = json.loads(m or "{}")
        except Exception:
            continue
        r = {}
        for k in HZ:
            x = m.get(k)
            if not x or not x[0] or not p0: continue
            v = x[0] / p0 - 1
            if sym != "BTC" and b0 and x[1]: v = (1 + v) / (x[1] / b0) - 1
            r[k] = v
        if r: out.append({"t": int(t), "sym": sym, "u": f"{kind}/{sub}", "k": kind, "day": int(t) // 86400, "r": r, "c": cost_of(sym, src)})
    return out

def units(ev, part):
    """Одиночные единицы и пары (A → B ≤ 24 ч, та же монета). part — список событий (поиск или закрытая часть)."""
    U = {}
    for e in part:
        U.setdefault(e["u"], []).append(e)
        U.setdefault(e["k"] + "/все", []).append(e)
    by = {}
    for e in ev: by.setdefault(e["sym"], []).append(e)
    ids = {id(e) for e in part}
    for sym, xs in by.items():
        xs.sort(key=lambda e: e["t"])
        for j, b in enumerate(xs):
            if id(b) not in ids: continue
            seen = set()
            for a in reversed(xs[:j]):
                if b["t"] - a["t"] > PAIR_WIN: break
                if a["u"] == b["u"] or a["u"] in seen: continue
                seen.add(a["u"])
                U.setdefault(f"{a['u']} → {b['u']}", []).append(b)
    return U

def unit_stat(xs, H):
    vals = [(e["r"][H], e["day"], e["c"]) for e in xs if H in e["r"]]
    n = len(vals)
    if n < 5: return None
    m = sum(v for v, _, _ in vals) / n; c = sum(cc for _, _, cc in vals) / n
    days = {}
    for v, d, _ in vals: days[d] = days.get(d, 0.0) + (v - m)
    se = math.sqrt(sum(g * g for g in days.values())) / n
    return {"n": n, "дней": len(days), "ход_%": round(100 * m, 3), "t": round(m / se, 2) if se > 0 else 0.0,
            "после_издержек_%": round(100 * (abs(m) - c), 3), "сторона": "лонг" if m > 0 else "шорт"}

def search(ev, cut):
    part = [e for e in ev if e["t"] < cut]
    U = units(ev, part)
    tested = []
    for u, xs in U.items():
        for H in HZ:
            s = unit_stat(xs, H)
            if s and s["n"] >= MIN_N and s["дней"] >= MIN_DAYS: tested.append((u, H, s))
    M = max(1, len(tested))
    tcrit = statistics.NormalDist().inv_cdf(1 - 0.025 / M)
    found = [{"единица": u, "горизонт": H, "поиск": s} for u, H, s in tested if abs(s["t"]) >= tcrit and s["после_издержек_%"] > 0]
    found.sort(key=lambda f: -abs(f["поиск"]["t"]))
    near = sorted(({"единица": u, "горизонт": H, "поиск": s} for u, H, s in tested if s["после_издержек_%"] > 0),
                  key=lambda f: -abs(f["поиск"]["t"]))[:10]
    return {"проверено_единиц": M, "порог_t": round(tcrit, 2), "находки": found[:20], "ближе_всего_к_порогу": near}

WAIT = "⏳ ждёт отметок закрытой части"

def ready_at(freeze_t, H):
    """(v1.1) Когда у всех событий закрытой части (до заморозки) созреет отметка горизонта H (+ сутки запаса)."""
    return freeze_t + HSEC[H] + 86400

def final_check(ev, cut, freeze_t, finds, prev=None, now=None):
    """(v1.1) Вердикт по каждой находке — один раз, когда её горизонт созрел; уже вынесенные вердикты не пересчитываются."""
    now = now or time.time()
    closed = [e for e in ev if cut <= e["t"] < freeze_t]
    U = units(ev, closed); out = []
    done = {(p["единица"], p["горизонт"]): p for p in (prev or []) if p.get("вердикт") != WAIT}
    for f in finds:
        key = (f["единица"], f["горизонт"])
        if key in done:
            out.append(done[key]); continue
        if now < ready_at(freeze_t, f["горизонт"]):
            out.append(dict(f, закрытые_30=None, вердикт=WAIT, срок=lt(ready_at(freeze_t, f["горизонт"])))); continue
        s = unit_stat(U.get(f["единица"], []), f["горизонт"])
        same = bool(s and (s["ход_%"] > 0) == (f["поиск"]["ход_%"] > 0))
        ok = bool(s and same and s["после_издержек_%"] > 0 and abs(s["t"]) >= 2.0)
        out.append(dict(f, закрытые_30=s, вердикт="✅ подтвердилась" if ok else "❌ не подтвердилась" if s else
                        "нет данных: в закрытой части меньше 5 событий"))
    return out

def forward(ev, freeze_t, finds):
    later = [e for e in ev if e["t"] >= freeze_t]
    U = units(ev, later)
    return [{"единица": f["единица"], "горизонт": f["горизонт"], "вперёд": unit_stat(U.get(f["единица"], []), f["горизонт"])} for f in finds]

def run_search():
    rows = xpaper.q("SELECT t, kind, sub, sym, src, p0, b0, m FROM base_ev WHERE p0 > 0", fetch=True) or []
    ev = outcomes(rows)
    if len(ev) < 200: L["err_search"] = f"событий с ценой {len(ev)} — мало"; return
    ts_ = sorted(e["t"] for e in ev)
    with LOCK:
        if not L.get("cut"):                                   # граница замораживается один раз навсегда
            L["cut"] = ts_[int(0.7 * len(ts_))]; L["freeze_t"] = int(time.time())
            L["n_at_freeze"] = len(ev)
        cut, freeze_t = L["cut"], L["freeze_t"]
    with LOCK:                             # (v1.1) пустой итог v1 (n = 0 у всех) — закрытая часть не была увидена: сбрасываю
        fin = L.get("final") or []
        if L.get("final_done") and fin and not L.get("finds") and all(
                (x.get("вердикт") or "").startswith("нет данных") and not x.get("закрытые_30") for x in fin):
            L["finds"] = [{k: x[k] for k in ("единица", "горизонт", "поиск")} for x in fin]
            L["final_done"] = False; L["final"] = None; L["reset_v11"] = int(time.time())
    if not L.get("finds"):                 # находки фиксируются ОДИН раз — первый поиск, где они есть
        sr = search(ev, cut)
        with LOCK:
            L["search"] = sr
            if sr["находки"]: L["finds"] = sr["находки"]
    if L.get("finds") and not L.get("final_done"):   # вердикт по находке — один раз, когда созрел её горизонт
        fin = final_check(ev, cut, freeze_t, L["finds"], L.get("final"))
        with LOCK:
            L["final"] = fin; L["final_t"] = int(time.time())
            L["final_done"] = all(x["вердикт"] != WAIT for x in fin)
    with LOCK:
        L["fwd"] = forward(ev, freeze_t, [f for f in L.get("final") or []])
        L["n_events"] = len(ev); L["t_search"] = int(time.time()); L["err_search"] = None

# ───────────── сбор вперёд ─────────────
def db_init():
    xpaper.q("""CREATE TABLE IF NOT EXISTS lab_ts(src TEXT, sym TEXT, t BIGINT, v1 DOUBLE PRECISION, v2 DOUBLE PRECISION,
                v3 DOUBLE PRECISION, PRIMARY KEY (src, sym, t))""")

def put(rows):
    if not rows: return
    conn = xpaper.psycopg2.connect(mm.DB_URL, connect_timeout=20)
    try:
        with conn, conn.cursor() as cur:
            cur.executemany("INSERT INTO lab_ts(src, sym, t, v1, v2, v3) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", rows)
    finally:
        conn.close()

def deribit_skew(cur, now):
    d = S.get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", params={"currency": cur, "kind": "option"},
              timeout=20).json().get("result") or []
    spot = next((x.get("underlying_price") for x in d if x.get("underlying_price")), None)
    if not spot: return None
    exps = {}
    for x in d:
        m = re.match(rf"{cur}-(\d+[A-Z]{{3}}\d+)-(\d+)-([CP])", x.get("instrument_name", ""))
        if not m or not x.get("mark_iv"): continue
        try:
            ex = calendar.timegm(time.strptime(m.group(1), "%d%b%y")) + 8 * 3600     # экспирация Deribit — 08:00 UTC
        except Exception:
            continue
        days = (ex - now) / 86400
        if 7 <= days <= 40: exps.setdefault(ex, []).append((float(m.group(2)), m.group(3), float(x["mark_iv"])))
    if not exps: return None
    ex = min(exps); opts = exps[ex]
    pick = lambda typ, k: min((o for o in opts if o[1] == typ), key=lambda o: abs(o[0] - k * spot), default=None)
    put_, call_, atm = pick("P", 0.9), pick("C", 1.1), pick("C", 1.0)
    if not (put_ and call_ and atm): return None
    return put_[2] - call_[2], atm[2], (ex - now) / 86400

def collect_hour(now):
    t = int(now) // 3600 * 3600; rows = []
    for cur in ("BTC", "ETH"):
        try:
            r = deribit_skew(cur, now)
            if r: rows.append(("deribit_skew", cur, t, round(r[0], 3), round(r[1], 3), round(r[2], 1)))
        except Exception as e:
            L["err_deribit"] = str(e)[:100]
    try:
        d = S.post("https://api.hyperliquid.xyz/info", json={"type": "metaAndAssetCtxs"}, timeout=20).json()
        uni, ctx = d[0]["universe"], d[1]
        best = sorted(((u["name"], c) for u, c in zip(uni, ctx) if not u.get("isDelisted")),
                      key=lambda z: -float(z[1].get("dayNtlVlm") or 0))[:40]
        for nm, c in best:
            rows.append(("hl_ctx", nm, t, float(c.get("funding") or 0), float(c.get("openInterest") or 0) * float(c.get("markPx") or 0),
                         float(c.get("premium") or 0)))
    except Exception as e:
        L["err_hl"] = str(e)[:100]
    put(rows); L["n_hour"] = len(rows)

def collect_day(now):
    t = int(now) // 86400 * 86400; rows = []
    for cc in ("us", "kr"):
        try:
            d = S.get(f"https://rss.applemarketingtools.com/api/v2/{cc}/apps/top-free/100/apps.json", timeout=20).json()
            for i, a in enumerate((d.get("feed") or {}).get("results") or []):
                nm = (a.get("name") or "").lower()
                for key, label in APPS.items():
                    if key in nm: rows.append(("app_rank", f"{cc}:{label}", t, i + 1, None, None))
        except Exception as e:
            L["err_app"] = str(e)[:100]
    put(rows); L["n_day"] = len(rows)

def gh_repos(now):
    """Карта монета → репозиторий GitHub (из CoinGecko, обновляю раз в 30 дней; ≤ 30 репозиториев — лимит GitHub 60/ч)."""
    if L.get("gh_repos") and now - L.get("gh_repos_t", 0) < 30 * 86400: return L["gh_repos"]
    mk = S.get("https://api.coingecko.com/api/v3/coins/markets", params={"vs_currency": "usd", "order": "market_cap_desc",
               "per_page": 120, "page": 1}, timeout=20).json() or []
    rp = {}
    for x in mk:
        sym = (x.get("symbol") or "").upper()
        if sym in ("USDT", "USDC", "BTC", "DAI", "FDUSD", "USDE", "WBTC", "STETH", "WETH") or len(rp) >= 30: continue
        try:
            d = S.get(f"https://api.coingecko.com/api/v3/coins/{x['id']}", params={"localization": "false", "tickers": "false",
                      "market_data": "false", "community_data": "false", "developer_data": "false"}, timeout=20).json()
        except Exception:
            continue
        gh = [u for u in ((d or {}).get("links", {}).get("repos_url", {}).get("github") or []) if u.count("/") >= 4]
        if gh:
            r = gh[0].rstrip("/").split("github.com/")[-1]
            if r.count("/") == 1: rp[sym] = r
        time.sleep(4)
    L["gh_repos"], L["gh_repos_t"] = rp, int(now)
    return rp

def collect_week(now):
    """Раз в неделю (понедельник): коммиты за 52 недели по ~30 репозиториям → lab_ts src='github' (идея С2/ЛАБ-1 Л5:
    на истории 13 + 6 сделок — мало; копим, пока не будет ≥ 60 событий всплеска)."""
    rows = []
    for sym, rp in gh_repos(now).items():
        for k in range(2):
            try:
                r = S.get(f"https://api.github.com/repos/{rp}/stats/commit_activity", timeout=20)
            except Exception:
                break
            if r.status_code == 200 and isinstance(r.json(), list) and r.json():
                rows += [("github", sym, int(w["week"]), int(w["total"]), None, None) for w in r.json()]; break
            time.sleep(10)
        time.sleep(1)
    put(rows); L["n_week"] = len(rows)

def counts():
    r = xpaper.q("SELECT src, COUNT(*), MIN(t), MAX(t) FROM lab_ts GROUP BY src", fetch=True) or []
    return {s: {"строк": n, "с": lt(a), "по": lt(b)} for s, n, a, b in r}

# ───────────── цикл ─────────────
def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'lab_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {}); L["loaded"] = 1

def save():
    if L.get("loaded"):
        with LOCK:
            js = json.dumps({k: v for k, v in L.items() if not k.startswith("err")}, ensure_ascii=False)
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('lab_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (js,))

def loop():
    time.sleep(420)
    try:
        load(); db_init()
    except Exception as e:
        L["err"] = f"старт: {e}"; log.exception("xlab start")
    last_h = last_d = last_s = None; last_w = L.get("last_w")
    while True:
        now = time.time()
        try:
            h, d = int(now) // 3600, int(now) // 86400
            if h != last_h: collect_hour(now); last_h = h
            if d != last_d and time.gmtime(now).tm_hour >= 1: collect_day(now); last_d = d
            w = int(now) // (7 * 86400)
            if w != last_w and time.gmtime(now).tm_wday == 0 and time.gmtime(now).tm_hour >= 3:
                try:
                    collect_week(now)
                except Exception as e:
                    L["err_gh"] = str(e)[:100]
                last_w = L["last_w"] = w
            if d != last_s and time.gmtime(now).tm_hour >= 2:
                run_search(); last_s = d
                xs = mod("xsys")
                if xs and hasattr(xs, "trim"): xs.trim("после перебора xlab")
            save(); L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xlab")
        time.sleep(300)

# ───────────── страницы ─────────────
def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def brief():
    if not ON: return "выключен (XLB_ON=0)"
    t = f"🔬 {VERSION}. "
    if not L.get("cut"):
        t += "Перебор событий xbase — первый запуск после 02:00 UTC (граница 70/30 заморозится один раз)."
    else:
        sr = L.get("search") or {}
        t += (f"Перебор: событий {L.get('n_events')}, граница поиск/закрыто {lt(L['cut'], '%d.%m')} (заморожена {lt(L['freeze_t'], '%d.%m')}); "
              f"проверено единиц {sr.get('проверено_единиц')}, порог t {sr.get('порог_t')}; находок {len(sr.get('находки') or [])}.")
        for f in (L.get("final") or [])[:6]:
            z = f.get("закрытые_30") or {}
            t += (f"\n  {f['вердикт']}: {f['единица']} {f['горизонт']} — поиск {f['поиск']['ход_%']:+.2f}% (t {f['поиск']['t']}), "
                  + (f"проверка после {f.get('срок')}" if f["вердикт"] == WAIT else
                     f"закрытые {z.get('ход_%', '—')}% (t {z.get('t', '—')}, n {z.get('n', 0)})"))
        if not L.get("final"):
            near = sr.get("ближе_всего_к_порогу") or []
            t += "\n  Находок выше порога нет. Ближе всего: " + "; ".join(
                f"{x['единица']} {x['горизонт']} t {x['поиск']['t']}" for x in near[:4])
    try:
        c = counts()
        t += "\nСбор вперёд: " + ("; ".join(f"{k} {v['строк']} строк с {v['с']}" for k, v in c.items()) or "пока пусто")
    except Exception as e:
        t += f"\nСбор вперёд: нет данных ({str(e)[:60]})"
    for k in ("err", "err_search", "err_deribit", "err_hl", "err_app", "err_gh"):
        if L.get(k): t += f"\n{k}: {L[k]}"
    return t

@mm.app.route("/lab")
def lab_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "граница": L.get("cut") and lt(L["cut"]), "заморожено": L.get("freeze_t") and lt(L["freeze_t"]),
                        "перебор": L.get("search"), "проверка_закрытых_30": L.get("final"), "вперёд": L.get("fwd"),
                        "сбор": counts() if L.get("loaded") else None})

@mm.app.route("/lab/brief")
def lab_brief():
    if not ok(): return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

if ON:
    threading.Thread(target=loop, daemon=True, name="xlab").start()
