# xtok.py — РАЗОВАЯ ВЫГРУЗКА TOKENOMIST (06.12). НИЧЕГО НЕ ТОРГУЕТ.
#   Ключ TOKENOMIST_KEY — только в Render env. Подписка Pro на месяц: 1 000 запросов, окно −1…+1 год.
#   При старте (если выгрузка не закончена) в фоне, 1 запрос в 1,2 с: список токенов (1 запрос) → по всем токенам с перпом Gate:
#   1) события разлоков (v5/unlock/events, все страницы одним запросом), 2) распределение (v5/allocations),
#   3) график выпуска по дням (v5/daily-emission). Порядок — сначала события по всем, потом распределение, потом выпуск;
#   стоп, когда израсходовано XTK_MAX (950) запросов по счётчику Tokenomist (metadata.credit.used) или своему.
#   Ответы — строками в таблицу tok_raw (ключ → JSON), повторный запуск ничего не скачивает дважды.
#   Страницы (?t=STATS_TOKEN): /tok/status — прогресс и расход; /tok/dump?kind=events|alloc|emission|list&part=N — данные частями
#   (для сохранения в репозиторий). XTK_ON=0 — выключить.
import os, re, time, json, threading, logging
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

KEY = os.getenv("TOKENOMIST_KEY", "").strip()
ON = os.getenv("XTK_ON", "0").strip() == "1"        # (06.12) выгрузка закончена и сохранена в data/tokenomist — по умолчанию выкл.
MAX = int(os.getenv("XTK_MAX", "950"))
API = "https://api.tokenomist.ai"
HOSTS = ["https://api.tokenomist.ai", "https://api.unlocks.app"]
# (v1.1) 403 на v5: пробуем версии и хосты — ошибки кредит не тратят. Для каждой версии — как спрашивать список и данные токена.
VERS = {
    "v5": {"list": ("/v5/token/list", {}), "events": ("/v5/unlock/events/{id}", {"pageSize": 5000}),
           "alloc": ("/v5/allocations/{id}", {}), "emission": ("/v5/daily-emission/{id}", {"pageSize": 2000})},
    "v4": {"list": ("/v4/token/list", {}), "events": ("/v4/unlock/events", {"tokenId": "{id}"}),
           "alloc": ("/v2/allocations", {"tokenId": "{id}"}), "emission": ("/v2/daily-emission", {"tokenId": "{id}"})},
    "v3": {"list": ("/v3/token/list", {}), "events": ("/v3/unlock/events", {"tokenId": "{id}"}),
           "alloc": ("/v2/allocations", {"tokenId": "{id}"}), "emission": ("/v2/daily-emission", {"tokenId": "{id}"})},
    "v2": {"list": ("/v2/token/list", {}), "events": ("/v2/unlock/events", {"tokenId": "{id}"}),
           "alloc": ("/v2/allocations", {"tokenId": "{id}"}), "emission": ("/v2/daily-emission", {"tokenId": "{id}"})},
    "v1": {"list": ("/v1/token/list", {}), "events": ("/v1/unlock/events", {"tokenId": "{id}"}),
           "alloc": ("/v1/allocations", {"tokenId": "{id}"}), "emission": ("/v1/daily-emission", {"tokenId": "{id}"})},
}
log = logging.getLogger("xtok")
S = requests.Session(); S.headers.update({"x-api-key": KEY, "User-Agent": "skin_monitor"})
ST = {"used": 0, "limit": None, "own": 0, "done": 0, "todo": 0, "err": None, "state": "ожидание", "log": []}

def clean_once():
    """(06.12) Выгрузка сохранена в data/tokenomist — сырую таблицу (~100 МБ) удаляем один раз, будущие разлоки (upcoming) оставляем."""
    try:
        if xpaper.q("SELECT 1 FROM paper_xarb WHERE id = 'tok_clean_v1'", fetch=True): return
        if xpaper.q("SELECT to_regclass('tok_raw')", fetch=True)[0][0]:
            keep = xpaper.q("SELECT k, kind, t, js FROM tok_raw WHERE kind = 'upcoming'", fetch=True)
            xpaper.q("DROP TABLE tok_raw")                     # DROP сразу освобождает место на диске (DELETE — нет)
            xpaper.q("CREATE TABLE IF NOT EXISTS tok_raw(k TEXT PRIMARY KEY, kind TEXT, t BIGINT, js TEXT)")
            for row in keep: xpaper.q("INSERT INTO tok_raw VALUES (%s,%s,%s,%s)", row)
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('tok_clean_v1', '{}') ON CONFLICT DO NOTHING")
        ST["clean"] = "сырая таблица удалена"
    except Exception as e:
        ST["clean"] = f"ошибка: {str(e)[:120]}"; log.exception("xtok clean")

try:
    xpaper.q("CREATE TABLE IF NOT EXISTS tok_raw(k TEXT PRIMARY KEY, kind TEXT, t BIGINT, js TEXT)")
    if os.getenv("XTK_CLEAN", "1").strip() == "1": clean_once()
except Exception:
    log.exception("xtok table")

def have(k):
    r = xpaper.q("SELECT 1 FROM tok_raw WHERE k = %s", (k,), fetch=True)
    return bool(r)

def put(k, kind, js):
    xpaper.q("INSERT INTO tok_raw VALUES (%s,%s,%s,%s) ON CONFLICT (k) DO UPDATE SET js = EXCLUDED.js, t = EXCLUDED.t",
             (k, kind, int(time.time()), json.dumps(js, ensure_ascii=False)))

def probe():
    """Какая версия и хост принимают ключ (по списку токенов). Ответ с ошибкой кредит не тратит."""
    ST["probe"] = []
    for host in HOSTS:
        for v in ("v5", "v4", "v3", "v2", "v1"):
            path, params = VERS[v]["list"]
            try:
                r = S.get(host + path, params=params, timeout=60)
                try: j = r.json()
                except Exception: j = {"errorMessage": r.text[:120]}
                ST["probe"].append(f"{host.split('//')[1]}{path}: {r.status_code} {str(j.get('errorMessage') or '')[:80] if isinstance(j, dict) else ''}")
                if r.status_code == 200 and isinstance(j, dict) and j.get("status") is not False and j.get("data"):
                    ST["own"] += 1
                    cr = (j.get("metadata") or {}).get("credit") or {}
                    if cr.get("used") is not None: ST["used"], ST["limit"] = cr["used"], cr.get("limit")
                    return host, v, j
            except Exception as e:
                ST["probe"].append(f"{host}{path}: {str(e)[:80]}")
            time.sleep(1.5)
    return None, None, None

def call(path, params=None):
    if ST["own"] >= MAX or (ST["used"] and ST["used"] >= MAX):
        raise RuntimeError("лимит выгрузки XTK_MAX исчерпан")
    for k in range(4):
        r = S.get(ST.get("host", API) + path, params=params or {}, timeout=60)
        ST["own"] += 1 if r.status_code == 200 else 0
        try: j = r.json()
        except Exception: j = {"status": False, "errorMessage": r.text[:200]}
        cr = ((j.get("metadata") or {}).get("credit") or {}) if isinstance(j, dict) else {}
        if cr.get("used") is not None: ST["used"], ST["limit"] = cr["used"], cr.get("limit")
        if r.status_code == 200: return j
        if r.status_code in (429, 500, 503): time.sleep(10 * (k + 1)); continue
        return {"status": False, "statusCode": r.status_code, "errorMessage": (j or {}).get("errorMessage")}
    return {"status": False, "statusCode": r.status_code, "errorMessage": "повторы исчерпаны"}

def run():
    ST["state"] = "работаю"
    host, ver, j = probe()
    if not host: raise RuntimeError("ни одна версия API не приняла ключ — см. probe в /tok/status")
    ST["host"], ST["ver"] = host, ver
    if not have("list"): put("list", "list", j["data"])
    lst = json.loads(xpaper.q("SELECT js FROM tok_raw WHERE k = 'list'", fetch=True)[0][0])
    tk = requests.get("https://api.gateio.ws/api/v4/futures/usdt/tickers", timeout=30).json()
    vol = {t["contract"][:-5]: float(t.get("volume_24h_quote") or 0) for t in tk if t["contract"].endswith("_USDT")}
    best = {}
    for x in lst:                                       # тикер → токен Tokenomist с наибольшей капитализацией
        s = str(x.get("symbol") or "").upper()
        if s in vol and (s not in best or (x.get("marketCap") or 0) > (best[s].get("marketCap") or 0)): best[s] = x
    order = sorted(best, key=lambda s: -vol[s])
    put("map", "map", {s: best[s]["id"] for s in order})
    V = VERS[ver]
    def mk(kind, s):
        path, params = V[kind]; tid = best[s]["id"]
        return path.replace("{id}", tid), {k: (v.replace("{id}", tid) if isinstance(v, str) else v) for k, v in params.items()}
    plan = [(f"ev:{s}", "events", *mk("events", s)) for s in order]
    plan += [(f"al:{s}", "alloc", *mk("alloc", s)) for s in order]
    plan += [(f"em:{s}", "emission", *mk("emission", s)) for s in order]
    ST["todo"] = len(plan)
    for k, kind, path, params in plan:
        if have(k): ST["done"] += 1; continue
        try:
            j = call(path, params)
        except RuntimeError as e:
            ST["state"] = f"стоп: {e}"; return
        if j.get("status"):
            put(k, kind, {"data": j.get("data"), "metadata": {kk: v for kk, v in (j.get("metadata") or {}).items() if kk != "credit"}})
        else:
            put(k, kind, {"error": j}); ST["log"] = (ST["log"] + [f"{k}: {j.get('statusCode')} {j.get('errorMessage')}"])[-30:]
        ST["done"] += 1
        time.sleep(1.2)
    ST["state"] = "готово"

UPC = os.getenv("XTK_UPCOMING", "1").strip() == "1"

def upcoming_loop():
    """(06.12) В конце месяца (28-го и позже) — одно обновление будущих разлоков (1 запрос), пока действует подписка."""
    time.sleep(600)
    while True:
        try:
            g = time.gmtime(); key = time.strftime("%Y-%m", g)
            done = xpaper.q("SELECT 1 FROM tok_raw WHERE k = %s", (f"upcoming:{key}",), fetch=True)
            if KEY and g.tm_mday >= 28 and not done:
                j = call("/v5/unlock/events/upcoming", {"pageSize": 5000})
                if j.get("status"):
                    put(f"upcoming:{key}", "upcoming", {"data": j.get("data")}); ST["upcoming"] = key
                else:
                    ST["upcoming_err"] = str(j)[:200]
        except Exception as e:
            ST["upcoming_err"] = str(e)[:200]
        time.sleep(6 * 3600)

def loop():
    time.sleep(120)
    if not KEY:
        ST["state"] = "нет ключа TOKENOMIST_KEY"; return
    ST["key_len"] = len(KEY)
    try:
        run()
    except Exception as e:
        ST["err"] = str(e)[:200]; ST["state"] = "ошибка"; log.exception("xtok")

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/tok/status")
def tok_status():
    if not ok(): return "forbidden", 403
    n = xpaper.q("SELECT kind, count(*) FROM tok_raw GROUP BY kind", fetch=True)
    return jsonify({"версия_api": ST.get("ver"), "хост": ST.get("host"), "проба": ST.get("probe"), "состояние": ST["state"], "запросов_tokenomist": ST["used"], "лимит": ST["limit"], "своих_запросов": ST["own"],
                    "предел_выгрузки": MAX, "сделано": ST["done"], "всего": ST["todo"], "в_базе": dict(n), "ошибка": ST["err"], "ошибки": ST["log"], "длина_ключа": ST.get("key_len")})

@mm.app.route("/tok/dump")
def tok_dump():
    if not ok(): return "forbidden", 403
    kind = request.args.get("kind", "events"); part = int(request.args.get("part", 0)); size = int(request.args.get("size", 40))
    rows = xpaper.q("SELECT k, js FROM tok_raw WHERE kind = %s ORDER BY k LIMIT %s OFFSET %s", (kind, size, part * size), fetch=True)
    return mm.app.response_class(json.dumps({k: json.loads(js) for k, js in rows}, ensure_ascii=False), mimetype="application/json")

if ON:
    threading.Thread(target=loop, daemon=True).start()
if UPC:
    threading.Thread(target=upcoming_loop, daemon=True).start()
