# xdata.py — служебные страницы для базы данных исследований. Только чтение, ничего не торгует.
#   Ключи берутся из переменных Render и никогда не выводятся в ответ.
#   /data/keys?t=TOKEN                       — какие ключи есть и отвечает ли сервис (дешёвые проверочные запросы)
#   /data/odds?t=TOKEN&path=sports/upcoming/odds&regions=eu&markets=h2h   — The Odds API v4 (ODDS_API_KEY)
#   /data/fred?t=TOKEN&path=series/observations&series_id=DGS10            — FRED (FRED_API_KEY)
#   /data/helius?t=TOKEN&method=getSlot&params=[]                          — Solana RPC через Helius (HELIUS_API_KEY), только get-методы
import os, re, json, time, requests
from flask import jsonify, request
import mm_scanner as mm

def _key(name):
    return os.getenv(name, "").strip()

def _ok():
    return bool(mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN)

def _clean(s, *keys):
    s = str(s)
    for k in keys:
        if k:
            s = s.replace(k, "***")
    return s[:300]

PATH_RE = re.compile(r"^[A-Za-z0-9_/\-]{1,120}$")

def _args(skip):
    return {k: v for k, v in request.args.items() if k not in skip}

# ---------- The Odds API ----------
def odds_get(path, params):
    k = _key("ODDS_API_KEY")
    p = dict(params); p["apiKey"] = k
    r = requests.get("https://api.the-odds-api.com/v4/" + path.strip("/"), params=p, timeout=30)
    left = {h: r.headers.get(h) for h in ("x-requests-remaining", "x-requests-used", "x-requests-last")}
    return r, left

@mm.app.route("/data/odds")
def data_odds():
    if not _ok():
        return "forbidden", 403
    if not _key("ODDS_API_KEY"):
        return jsonify({"ошибка": "нет ODDS_API_KEY в переменных Render"}), 400
    path = request.args.get("path", "sports")
    if not PATH_RE.match(path) or not path.startswith("sports"):
        return jsonify({"ошибка": "path должен начинаться с sports"}), 400
    try:
        r, left = odds_get(path, _args({"t", "path"}))
        try:
            body = r.json()
        except Exception:
            body = _clean(r.text, _key("ODDS_API_KEY"))
        return jsonify({"код": r.status_code, "лимит": left, "данные": body})
    except Exception as e:
        return jsonify({"ошибка": _clean(e, _key("ODDS_API_KEY"))}), 502

# ---------- FRED ----------
FRED_OK = {"series", "series/observations", "series/search", "series/updates", "releases",
           "release/dates", "releases/dates", "category/series", "series/vintagedates"}

@mm.app.route("/data/fred")
def data_fred():
    if not _ok():
        return "forbidden", 403
    k = _key("FRED_API_KEY")
    if not k:
        return jsonify({"ошибка": "нет FRED_API_KEY в переменных Render"}), 400
    path = request.args.get("path", "series/observations").strip("/")
    if path not in FRED_OK:
        return jsonify({"ошибка": "разрешены: " + ", ".join(sorted(FRED_OK))}), 400
    p = _args({"t", "path"}); p["api_key"] = k; p["file_type"] = "json"
    try:
        r = requests.get("https://api.stlouisfed.org/fred/" + path, params=p, timeout=30)
        try:
            return jsonify({"код": r.status_code, "данные": r.json()})
        except Exception:
            return jsonify({"код": r.status_code, "данные": _clean(r.text, k)})
    except Exception as e:
        return jsonify({"ошибка": _clean(e, k)}), 502

# ---------- Helius (Solana RPC) ----------
def helius_rpc(method, params):
    k = _key("HELIUS_API_KEY")
    r = requests.post("https://mainnet.helius-rpc.com/?api-key=" + k,
                      json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=30)
    return r

@mm.app.route("/data/helius")
def data_helius():
    if not _ok():
        return "forbidden", 403
    k = _key("HELIUS_API_KEY")
    if not k:
        return jsonify({"ошибка": "нет HELIUS_API_KEY в переменных Render"}), 400
    method = request.args.get("method", "getSlot")
    if not re.match(r"^get[A-Za-z]{2,60}$", method):
        return jsonify({"ошибка": "разрешены только методы чтения get…"}), 400
    try:
        params = json.loads(request.args.get("params", "[]"))
        if not isinstance(params, list):
            raise ValueError("params должен быть списком")
    except Exception as e:
        return jsonify({"ошибка": "params: " + str(e)[:100]}), 400
    try:
        r = helius_rpc(method, params)
        try:
            return jsonify({"код": r.status_code, "данные": r.json()})
        except Exception:
            return jsonify({"код": r.status_code, "данные": _clean(r.text, k)})
    except Exception as e:
        return jsonify({"ошибка": _clean(e, k)}), 502

# ---------- проверка ключей ----------
@mm.app.route("/data/keys")
def data_keys():
    if not _ok():
        return "forbidden", 403
    out = {}
    names = ["ODDS_API_KEY", "FRED_API_KEY", "HELIUS_API_KEY", "ETHERSCAN_KEY", "COINGECKO_KEY", "CMC_KEY", "FINNHUB_KEY",
             "ALPHAVANTAGE_KEY", "BLS_KEY", "GITHUB_TOKEN", "API_FOOTBALL_KEY", "PKLIST_TOKEN", "COINALYZE_KEY"]
    for n in names:
        out[n] = {"есть": bool(_key(n)), "длина": len(_key(n))}
    if _key("ODDS_API_KEY"):
        try:
            r, left = odds_get("sports", {})  # список видов спорта не тратит лимит
            out["ODDS_API_KEY"]["ответ"] = r.status_code
            out["ODDS_API_KEY"]["осталось_запросов"] = left.get("x-requests-remaining")
        except Exception as e:
            out["ODDS_API_KEY"]["ответ"] = _clean(e, _key("ODDS_API_KEY"))
    if _key("FRED_API_KEY"):
        try:
            r = requests.get("https://api.stlouisfed.org/fred/series",
                             params={"series_id": "DGS10", "api_key": _key("FRED_API_KEY"), "file_type": "json"}, timeout=20)
            out["FRED_API_KEY"]["ответ"] = r.status_code
            if r.status_code != 200:
                out["FRED_API_KEY"]["текст"] = _clean(r.text, _key("FRED_API_KEY"))
        except Exception as e:
            out["FRED_API_KEY"]["ответ"] = _clean(e, _key("FRED_API_KEY"))
    if _key("HELIUS_API_KEY"):
        try:
            r = helius_rpc("getHealth", [])
            out["HELIUS_API_KEY"]["ответ"] = r.status_code
            try:
                out["HELIUS_API_KEY"]["результат"] = r.json().get("result") or r.json().get("error")
            except Exception:
                pass
        except Exception as e:
            out["HELIUS_API_KEY"]["ответ"] = _clean(e, _key("HELIUS_API_KEY"))
    if _key("ETHERSCAN_KEY"):
        try:
            r = requests.get("https://api.etherscan.io/v2/api",
                             params={"chainid": 1, "module": "proxy", "action": "eth_blockNumber", "apikey": _key("ETHERSCAN_KEY")}, timeout=20)
            out["ETHERSCAN_KEY"]["ответ"] = r.status_code
        except Exception as e:
            out["ETHERSCAN_KEY"]["ответ"] = _clean(e, _key("ETHERSCAN_KEY"))
    tests = {  # (v2) дешёвые проверочные запросы для новых ключей
        "COINGECKO_KEY": lambda k: requests.get("https://api.coingecko.com/api/v3/ping", headers={"x-cg-demo-api-key": k}, timeout=20),
        "CMC_KEY": lambda k: requests.get("https://pro-api.coinmarketcap.com/v1/key/info", headers={"X-CMC_PRO_API_KEY": k}, timeout=20),
        "FINNHUB_KEY": lambda k: requests.get("https://finnhub.io/api/v1/quote", params={"symbol": "AAPL", "token": k}, timeout=20),
        "ALPHAVANTAGE_KEY": lambda k: requests.get("https://www.alphavantage.co/query", params={"function": "GLOBAL_QUOTE", "symbol": "IBM", "apikey": k}, timeout=20),
        "BLS_KEY": lambda k: requests.post("https://api.bls.gov/publicAPI/v2/timeseries/data/", json={"seriesid": ["CUSR0000SA0"], "registrationkey": k}, timeout=20),
        "API_FOOTBALL_KEY": lambda k: requests.get("https://v3.football.api-sports.io/status", headers={"x-apisports-key": k}, timeout=20),
        "COINALYZE_KEY": lambda k: requests.get("https://api.coinalyze.net/v1/exchanges", headers={"api_key": k}, timeout=20),
        "GITHUB_TOKEN": lambda k: requests.get("https://api.github.com/rate_limit", headers={"Authorization": "Bearer " + k}, timeout=20),
    }
    for n, f in tests.items():
        k = _key(n)
        if not k:
            continue
        try:
            r = f(k)
            out[n]["ответ"] = r.status_code
            body = r.text[:400]
            if n == "API_FOOTBALL_KEY":
                try:
                    j = r.json(); acc = (j.get("response") or {})
                    out[n]["тариф"] = (acc.get("subscription") or {}).get("plan")
                    out[n]["запросов_сегодня"] = (acc.get("requests") or {})
                    if j.get("errors"): out[n]["текст"] = _clean(str(j["errors"]), k)
                except Exception:
                    pass
                continue
            bad = ("Invalid" in body or "invalid" in body or "error" in body.lower()[:200] and n in ("ALPHAVANTAGE_KEY", "BLS_KEY"))
            if r.status_code != 200 or bad:
                out[n]["текст"] = _clean(body, k)
        except Exception as e:
            out[n]["ответ"] = _clean(e, k)
    return jsonify(out)


# (04.12) состояние сервера: внешний IP (для белых списков ключей бирж), память, время работы, потоки
import resource as _res, threading as _thr
_T0 = time.time()
@mm.app.route("/data/sys")
def data_sys():
    if not _ok():
        return "forbidden", 403
    import xexec_api
    rss = _res.getrusage(_res.RUSAGE_SELF).ru_maxrss / 1024
    try:
        cur = int(open("/proc/self/statm").read().split()[1]) * 4096 / 2 ** 20
    except Exception:
        cur = None
    return jsonify({"внешний_IP": xexec_api.my_ip(), "память_сейчас_МБ": round(cur) if cur else None, "память_пик_МБ": round(rss),
                    "работает_минут": round((time.time() - _T0) / 60), "потоков": _thr.active_count()})


# ---------- Coinalyze (04.12): открытый интерес, фандинг, ликвидации, лонг/шорт по биржам — только чтение ----------
CZ_OK = {"exchanges", "future-markets", "spot-markets", "open-interest", "funding-rate", "predicted-funding-rate",
         "open-interest-history", "funding-rate-history", "predicted-funding-rate-history", "liquidation-history",
         "long-short-ratio-history", "ohlcv-history"}

def cz_get(path, params):
    return requests.get("https://api.coinalyze.net/v1/" + path, params=params, headers={"api_key": _key("COINALYZE_KEY")}, timeout=30)

@mm.app.route("/data/coinalyze")
def data_coinalyze():
    if not _ok():
        return "forbidden", 403
    if not _key("COINALYZE_KEY"):
        return jsonify({"ошибка": "нет COINALYZE_KEY в переменных Render"}), 400
    path = request.args.get("path", "exchanges")
    if path not in CZ_OK:
        return jsonify({"ошибка": "path не из списка", "можно": sorted(CZ_OK)}), 400
    try:
        r = cz_get(path, _args({"t", "path"}))
        try:
            body = r.json()
        except Exception:
            body = _clean(r.text, _key("COINALYZE_KEY"))
        return jsonify({"код": r.status_code, "осталось": r.headers.get("x-ratelimit-remaining"), "данные": body})
    except Exception as e:
        return jsonify({"ошибка": _clean(e, _key("COINALYZE_KEY"))}), 502

# ---------- Etherscan v2 (05.12): переводы токенов, балансы — только чтение, для исследования on-chain потоков ----------
ES_OK = {("account", "tokentx"), ("account", "tokenbalance"), ("account", "txlist"), ("account", "balance"),
         ("block", "getblocknobytime"), ("token", "tokeninfo"), ("stats", "tokensupply")}

@mm.app.route("/data/etherscan")
def data_etherscan():
    if not _ok():
        return "forbidden", 403
    k = _key("ETHERSCAN_KEY")
    if not k:
        return jsonify({"ошибка": "нет ETHERSCAN_KEY в переменных Render"}), 400
    mod, act = request.args.get("module", "stats"), request.args.get("action", "tokensupply")
    if (mod, act) not in ES_OK:
        return jsonify({"ошибка": "разрешены только чтения", "можно": sorted(f"{a}.{b}" for a, b in ES_OK)}), 400
    q = _args({"t"}); q["apikey"] = k; q.setdefault("chainid", "1")
    try:
        r = requests.get("https://api.etherscan.io/v2/api", params=q, timeout=30)
        try:
            return jsonify({"код": r.status_code, "данные": r.json()})
        except Exception:
            return jsonify({"код": r.status_code, "данные": _clean(r.text, k)})
    except Exception as e:
        return jsonify({"ошибка": _clean(e, k)}), 502

# ---------- Hyperliquid (05.12): таблица лучших трейдеров — только чтение, урезанная (верхние N по прибыли за всё время) ----------
@mm.app.route("/data/hl_leaderboard")
def data_hl_leaderboard():
    if not _ok():
        return "forbidden", 403
    n = max(10, min(1000, int(request.args.get("n", "300"))))
    try:
        r = requests.get("https://stats-data.hyperliquid.xyz/Mainnet/leaderboard", timeout=60)
        rows = (r.json() or {}).get("leaderboardRows") or []
        def pnl(x, w):
            for name, perf in x.get("windowPerformances") or []:
                if name == w: return float(perf.get("pnl") or 0)
            return 0.0
        rows.sort(key=lambda x: -pnl(x, "allTime"))
        out = [{"адрес": x.get("ethAddress"), "капитал": float(x.get("accountValue") or 0), "прибыль_всё": pnl(x, "allTime"),
                "прибыль_месяц": pnl(x, "month"), "прибыль_неделя": pnl(x, "week")} for x in rows[:n]]
        return jsonify({"код": r.status_code, "всего": len(rows), "данные": out})
    except Exception as e:
        return jsonify({"ошибка": str(e)[:200]}), 502
