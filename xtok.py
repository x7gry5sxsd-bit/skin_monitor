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
ON = os.getenv("XTK_ON", "1").strip() == "1"
MAX = int(os.getenv("XTK_MAX", "950"))
API = "https://api.tokenomist.ai"
log = logging.getLogger("xtok")
S = requests.Session(); S.headers.update({"x-api-key": KEY, "User-Agent": "skin_monitor"})
ST = {"used": 0, "limit": None, "own": 0, "done": 0, "todo": 0, "err": None, "state": "ожидание", "log": []}

try:
    xpaper.q("CREATE TABLE IF NOT EXISTS tok_raw(k TEXT PRIMARY KEY, kind TEXT, t BIGINT, js TEXT)")
except Exception:
    log.exception("xtok table")

def have(k):
    r = xpaper.q("SELECT 1 FROM tok_raw WHERE k = %s", (k,), fetch=True)
    return bool(r)

def put(k, kind, js):
    xpaper.q("INSERT INTO tok_raw VALUES (%s,%s,%s,%s) ON CONFLICT (k) DO UPDATE SET js = EXCLUDED.js, t = EXCLUDED.t",
             (k, kind, int(time.time()), json.dumps(js, ensure_ascii=False)))

def call(path, params=None):
    if ST["own"] >= MAX or (ST["used"] and ST["used"] >= MAX):
        raise RuntimeError("лимит выгрузки XTK_MAX исчерпан")
    for k in range(4):
        r = S.get(API + path, params=params or {}, timeout=60)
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
    if not have("list"):
        j = call("/v5/token/list")
        if not j.get("status"): raise RuntimeError(f"список токенов: {j}")
        put("list", "list", j["data"])
    lst = json.loads(xpaper.q("SELECT js FROM tok_raw WHERE k = 'list'", fetch=True)[0][0])
    tk = requests.get("https://api.gateio.ws/api/v4/futures/usdt/tickers", timeout=30).json()
    vol = {t["contract"][:-5]: float(t.get("volume_24h_quote") or 0) for t in tk if t["contract"].endswith("_USDT")}
    best = {}
    for x in lst:                                       # тикер → токен Tokenomist с наибольшей капитализацией
        s = str(x.get("symbol") or "").upper()
        if s in vol and (s not in best or (x.get("marketCap") or 0) > (best[s].get("marketCap") or 0)): best[s] = x
    order = sorted(best, key=lambda s: -vol[s])
    put("map", "map", {s: best[s]["id"] for s in order})
    plan = [(f"ev:{s}", "events", f"/v5/unlock/events/{best[s]['id']}", {"pageSize": 5000}) for s in order]
    plan += [(f"al:{s}", "alloc", f"/v5/allocations/{best[s]['id']}", None) for s in order]
    plan += [(f"em:{s}", "emission", f"/v5/daily-emission/{best[s]['id']}", {"pageSize": 2000}) for s in order]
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

def loop():
    time.sleep(120)
    if not KEY:
        ST["state"] = "нет ключа TOKENOMIST_KEY"; return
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
    return jsonify({"состояние": ST["state"], "запросов_tokenomist": ST["used"], "лимит": ST["limit"], "своих_запросов": ST["own"],
                    "предел_выгрузки": MAX, "сделано": ST["done"], "всего": ST["todo"], "в_базе": dict(n), "ошибка": ST["err"], "ошибки": ST["log"]})

@mm.app.route("/tok/dump")
def tok_dump():
    if not ok(): return "forbidden", 403
    kind = request.args.get("kind", "events"); part = int(request.args.get("part", 0)); size = int(request.args.get("size", 40))
    rows = xpaper.q("SELECT k, js FROM tok_raw WHERE kind = %s ORDER BY k LIMIT %s OFFSET %s", (kind, size, part * size), fetch=True)
    return mm.app.response_class(json.dumps({k: json.loads(js) for k, js in rows}, ensure_ascii=False), mimetype="application/json")

if ON:
    threading.Thread(target=loop, daemon=True).start()
