# xflow.py — ПЕРЕВОДЫ НА БИРЖИ И ПОТОК GATE (06.12). НИЧЕГО НЕ ТОРГУЕТ: сбор вперёд, правила, бумага, алерты.
#
#   1) ПЕРЕВОДЫ (он-чейн, Ethereum). Источник — Blockscout API (без ключа): переводы токена с метками адресов
#      (биржа, депозит, горячий кошелёк; DEX отдельно). Раз в XFL_EVERY (15 мин) по каждому токену из xflow_tokens.json
#      (62 монеты с перпом Gate и однозначным контрактом в Ethereum) — новые переводы → по часам: на биржи / с бирж в $
#      (цена Gate), число переводов, крупные одиночные. Строки по часам — в таблицу onchain_flow (история для проверки).
#   2) ПОТОК GATE. Раз в час — фандинг и базис (марк против индекса) по всем ликвидным перпам в таблицу gate_flow.
#      OI, агрессоры и ликвидации Gate отдаёт за ~180 дней (contract_stats) — их собирать не нужно, проверены на истории
#      (журнал, блок O: ни одно правило «кто ведёт ход» не прошло).
#   ПРАВИЛА (зафиксированы 06.12, проверяются только вперёд — истории переводов с метками мало):
#     приток на биржи за 4 ч ≥ XFL_IN4 (10%) оборота Gate за сутки → «отстанет от рынка >5% за 24 ч — 25%» (у случайной 12%);
#     вывод с бирж за 4 ч ≥ XFL_IN4 → «обгонит >5% за 24 ч — 20%» (у случайной 11%);
#     одиночный перевод на биржу ≥ XFL_BIG (5%) оборота Gate → алерт 🔗 и тот же прогноз, что для притока.
#     Прогнозы пишутся в журнал xmodel: категория «переводы», источник «правила». Не больше одного на монету и сторону в сутки.
#   Флаги: XFL_ON, XFL_TG (0 — алерты 🔗 выкл.: на истории правила ❌), XFL_EVERY, XFL_PAGES (6), XFL_IN4, XFL_BIG, XFL_TG_MAX (6). Страницы: /flow, /flow/brief (?t=STATS_TOKEN).
import os, re, time, json, threading, logging, datetime as dt
from zoneinfo import ZoneInfo
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xflow v1 · 06.12"
ON = env("XFL_ON", "1") == "1"
TG_ON = env("XFL_TG", "0") == "1"     # на истории правила ❌ (журнал, блок O) — алерты 🔗 выключены, сбор и журнал идут
EVERY = int(env("XFL_EVERY", "900")); PAGES = int(env("XFL_PAGES", "6"))
IN4 = float(env("XFL_IN4", "0.10")); BIG = float(env("XFL_BIG", "0.05")); TG_MAX = int(env("XFL_TG_MAX", "6"))
BS = "https://eth.blockscout.com/api/v2"
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
FR = ZoneInfo("Europe/Berlin")
log = logging.getLogger("xflow")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
TOK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "xflow_tokens.json")))
L = {"last": {}, "h": {}, "big": [], "cool": {}, "sent": {}, "src": {}, "t_gate": 0, "err": None}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return dt.datetime.fromtimestamp(t, FR).strftime(f)

for sql in ("CREATE TABLE IF NOT EXISTS onchain_flow(coin TEXT, t BIGINT, cex_in REAL, cex_out REAL, n_in INT, n_out INT, big_in REAL, "
            "big_out REAL, px REAL, PRIMARY KEY (coin, t))",
            "CREATE TABLE IF NOT EXISTS gate_flow(coin TEXT, t BIGINT, funding REAL, basis REAL, px REAL, vol24 REAL, PRIMARY KEY (coin, t))"):
    try: xpaper.q(sql)
    except Exception: log.exception("xflow table")

DEX = ("uniswap", "sushiswap", "pool", "dex", "aggregator", "router", "1inch", "paraswap", "velora", "curve", "balancer", "0x:", "cow")
CEX = ("exchange", "deposit", "hot wallet", "binance", "coinbase", "okx", "bybit", "gate", "kraken", "kucoin", "upbit", "bithumb",
       "bitget", "mexc", "htx", "huobi", "crypto.com", "bitfinex", "gemini", "bitstamp", "bitkub")

def kind(a):
    tags = " ".join(t.get("name", "") for t in ((a.get("metadata") or {}).get("tags") or [])).lower() + " " + str(a.get("name") or "").lower()
    if any(k in tags for k in DEX): return "dex", ""
    for k in CEX:
        if k in tags:
            lab = next((t.get("name") for t in ((a.get("metadata") or {}).get("tags") or []) if k in t.get("name", "").lower()), k)
            return "cex", lab
    return "", ""

def gate_prices():
    tk = S.get(f"{GATE}/tickers", timeout=20).json()
    return {t["contract"][:-5]: t for t in tk if t["contract"].endswith("_USDT")}

def pull(coin, addr, px):
    """Новые переводы токена (новые сверху) до последнего виденного; по часам в L["h"][coin]."""
    last = L["last"].get(coin, 0); newest = last; p = None; n = 0; cut = True
    for _ in range(PAGES):
        r = S.get(f"{BS}/tokens/{addr}/transfers", params=p, timeout=30)
        if r.status_code != 200: raise RuntimeError(f"Blockscout HTTP {r.status_code}")
        j = r.json(); stop = False
        for x in j.get("items") or []:
            ts = int(dt.datetime.strptime(x["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())
            if ts <= last: stop = True; break
            newest = max(newest, ts); n += 1
            if not last: continue                                     # первый запуск: только запоминаем время
            try: v = int(x["total"]["value"]) / 10 ** int(x["total"].get("decimals") or 18) * px
            except Exception: continue
            fk, fl = kind(x["from"]); tk_, tl = kind(x["to"])
            if fk == tk_: continue                                    # биржа→биржа или прочее→прочее — не поток
            h = L["h"].setdefault(coin, {}).setdefault(str(ts // 3600 * 3600), [0.0, 0.0, 0, 0, 0.0, 0.0])
            if tk_ == "cex":
                h[0] += v; h[2] += 1; h[4] = max(h[4], v)
                if v >= 1e5: L["big"].append({"coin": coin, "t": ts, "usd": round(v), "куда": tl, "откуда": x["from"]["hash"][:10], "tx": x.get("transaction_hash", "")[:14]})
            elif fk == "cex":
                h[1] += v; h[3] += 1; h[5] = max(h[5], v)
        p = j.get("next_page_params")
        if stop or not p: cut = False; break
    L["last"][coin] = newest or int(time.time())
    if last and cut: L["src"].setdefault("обрезано", {})[coin] = int(time.time())   # переводов больше, чем PAGES страниц за интервал
    return n

def flush_hours():
    """Час, закрытый больше 2 ч назад (поздние переводы успели прийти), → строка в таблицу один раз; в памяти — 7 дней."""
    now_h = int(time.time()) // 3600 * 3600; fl = L.setdefault("fl", set())
    for coin, hs in L["h"].items():
        for t in list(hs):
            if int(t) <= now_h - 2 * 3600 and (coin, t) not in fl:
                fl.add((coin, t))
                a = hs[t]
                try:
                    xpaper.q("INSERT INTO onchain_flow VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (coin, t) DO UPDATE SET cex_in=EXCLUDED.cex_in, "
                             "cex_out=EXCLUDED.cex_out, n_in=EXCLUDED.n_in, n_out=EXCLUDED.n_out, big_in=EXCLUDED.big_in, big_out=EXCLUDED.big_out",
                             (coin, int(t), a[0], a[1], a[2], a[3], a[4], a[5], None))
                except Exception:
                    pass
            if int(t) < now_h - 7 * 86400: hs.pop(t, None); fl.discard((coin, t))
    L["big"] = L["big"][-300:]

def net4(coin):
    hs = L["h"].get(coin, {}); now = time.time()
    a = [v for t, v in hs.items() if now - int(t) <= 4 * 3600 + 3600]
    return sum(x[0] for x in a), sum(x[1] for x in a), max([x[4] for x in a] or [0])

def signals(tick):
    try:
        import xmodel as M
    except Exception:
        M = None
    now = time.time()
    day = lt(now, "%Y-%m-%d")
    if L["sent"].get("day") != day: L["sent"] = {"day": day, "n": 0}
    for coin in TOK:
        t = tick.get(coin)
        if not t: continue
        v24 = float(t.get("volume_24h_quote") or 0)
        if v24 < 3e5: continue
        cin, cout, big = net4(coin); net = cin - cout
        for side, cond, why in ((-1, net >= IN4 * v24 or big >= BIG * v24, f"на биржи за 4 ч ${cin / 1e3:.0f}k, с бирж ${cout / 1e3:.0f}k"
                                 + (f", крупный перевод ${big / 1e3:.0f}k" if big >= BIG * v24 else "")),
                                (1, -net >= IN4 * v24, f"с бирж за 4 ч ${cout / 1e3:.0f}k, на биржи ${cin / 1e3:.0f}k")):
            if not cond: continue
            key = f"{coin}|{side}"
            if now - L["cool"].get(key, 0) < 24 * 3600: continue
            L["cool"][key] = int(now)
            share = (net if side < 0 else -net) / v24
            kind_, p, clim = ("lt", 0.25, 0.123) if side < 0 else ("gt", 0.20, 0.113)
            mech = ("держатели переводят токены на биржи — вероятные продажи" if side < 0 else "токены выводят с бирж — продавцы уходят") + f": {why}"
            if M:
                try:
                    with M.LOCK:
                        M.add_fc(coin, kind_, 0.05, 24, p, "переводы", "правила", mech, "поток не подтверждается продажами/покупками за 24 ч",
                                 hist="правило 06.12, проверяется журналом; оборот Gate за сутки — база для доли", clim=clim, alert=False,
                                 extra={"доля_оборота": round(share, 3)})
                except Exception:
                    log.exception("xflow fc")
            if TG_ON and L["sent"]["n"] < TG_MAX:
                L["sent"]["n"] += 1
                last_big = next((b for b in reversed(L["big"]) if b["coin"] == coin), None)
                try:
                    mm.tg(f"🔗 ПЕРЕВОД · {coin} · {'на биржи' if side < 0 else 'с бирж'} {abs(share) * 100:.0f}% суточного оборота Gate · {why}"
                          + (f"\nПоследний крупный: ${last_big['usd'] / 1e3:.0f}k → {last_big['куда']} ({lt(last_big['t'])})" if last_big and side < 0 else "")
                          + f"\nОжидается: {'отстанет от рынка >5% за 24 ч — 25%' if side < 0 else 'обгонит рынок >5% за 24 ч — 20%'} "
                            f"(у случайной монеты {clim * 100:.0f}%) · 🧪 правило, проверяется вперёд. Система: ничего не торгует.")
                except Exception:
                    pass

def gate_snapshot(tick):
    now_h = int(time.time()) // 3600 * 3600
    if L["t_gate"] >= now_h: return
    L["t_gate"] = now_h; n = 0
    for c, t in tick.items():
        try:
            v24 = float(t.get("volume_24h_quote") or 0)
            if v24 < 3e5: continue
            mk, ix = float(t.get("mark_price") or 0), float(t.get("index_price") or 0)
            xpaper.q("INSERT INTO gate_flow VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                     (c, now_h, float(t.get("funding_rate") or 0), (mk / ix - 1) if ix else None, float(t.get("last") or 0), v24))
            n += 1
        except Exception:
            pass
    if now_h % 86400 == 0:
        try: xpaper.q("DELETE FROM gate_flow WHERE t < %s", (now_h - 60 * 86400,))
        except Exception: pass
    L["src"]["gate_flow_rows"] = n

def step():
    tick = gate_prices()
    ok = bad = 0
    for coin, addr in TOK.items():
        t = tick.get(coin)
        if not t: continue
        try:
            pull(coin, addr, float(t.get("last") or 0)); ok += 1
        except Exception as e:
            bad += 1; L["src"]["blockscout_err"] = str(e)[:120]
        time.sleep(0.3)
    L["src"].update(blockscout_ok=ok, blockscout_err_n=bad, t=int(time.time()))
    with LOCK:
        flush_hours(); signals(tick)
    gate_snapshot(tick)

def load():
    try:
        r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'flow_v1'", fetch=True)
        if r: L["cool"] = json.loads(r[0][0]).get("cool", {})
    except Exception:
        log.exception("xflow load")

def save():
    try:
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('flow_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js",
                 (json.dumps({"cool": L["cool"]}),))
    except Exception:
        log.exception("xflow save")

def loop():
    time.sleep(300)
    load()
    while True:
        t0 = time.time()
        try:
            step(); save(); L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xflow")
        time.sleep(max(60, EVERY - (time.time() - t0)))

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def brief():
    rows = []
    for coin in TOK:
        cin, cout, big = net4(coin)
        if cin or cout: rows.append((coin, cin, cout))
    rows.sort(key=lambda r: -(r[1] - r[2]))
    s = L["src"]
    return (f"{VERSION}. Токенов {len(TOK)}, опрос раз в {EVERY // 60} мин; Blockscout: ok {s.get('blockscout_ok', 0)}, ошибок {s.get('blockscout_err_n', 0)}"
            + (f" ({s.get('blockscout_err')})" if s.get("blockscout_err_n") else "") + f"; поток Gate: {s.get('gate_flow_rows', 0)} монет в час.\n"
            "Больше всего на биржи за 4 ч: " + (", ".join(f"{c} +${(a - b) / 1e3:.0f}k" for c, a, b in rows[:5] if a > b) or "—") + "\n"
            "Больше всего с бирж за 4 ч: " + (", ".join(f"{c} −${(b - a) / 1e3:.0f}k" for c, a, b in rows[::-1][:5] if b > a) or "—") + "\n"
            "Крупные переводы на биржи: " + (" | ".join(f"{b['coin']} ${b['usd'] / 1e3:.0f}k → {b['куда']} {lt(b['t'])}" for b in L["big"][-5:]) or "—"))

@mm.app.route("/flow")
def flow_page():
    if not ok(): return "forbidden", 403
    return jsonify({"версия": VERSION, "источники": L["src"], "крупные": L["big"][-50:], "ошибка": L["err"],
                    "за_4ч": {c: dict(zip(("на_биржи", "с_бирж", "крупный"), [round(x) for x in net4(c)])) for c in TOK if any(net4(c))}})

@mm.app.route("/flow/brief")
def flow_brief():
    if not ok(): return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

if ON:
    threading.Thread(target=loop, daemon=True).start()
