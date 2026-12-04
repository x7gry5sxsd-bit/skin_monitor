# xdelist.py — БУМАГА «делистинг в Корее → шорт на Gate» (исследование 29.11). НИЧЕГО НЕ ТОРГУЕТ.
#   Upbit объявляет о прекращении торгов монетой (거래지원 종료) → корейская розница сбрасывает, Gate отстаёт.
#   История 2026 (7 объявлений с перпом на Gate: BONK, JASMY, STORJ, RVN, ZIL, BLUR, NOM): шорт сверх BTC после издержек
#   с открытия дня объявления +8% за сутки, +21% за 7 дней (7 из 7); со следующего дня +11% за 7 дней; средняя альта в те же дни ≈ 0…+2%.
#   Предупреждения (거래 유의 종목 지정): +8% за 7 дней, 4 из 5 — тоже пишу, отдельной строкой.
#   Раз в XDL_EVERY_S (60 с) читаю объявления Upbit (api-manager.upbit.com, категория «거래»). Новое объявление о делистинге
#   или предупреждении монеты, у которой есть перп на Gate, → сразу бумажный шорт по текущей цене Gate (вход в день объявления,
#   как только увидел), $XDL_USD (300) ×3, стоп +XDL_SL (30%), выход через XDL_HOLD_D (7) дней. Итог после комиссии 0,075% ×2
#   и проскальзывания. Если API объявлений с сервера закрыт — это видно на странице (связь: ошибка), сделок не будет.
#   Страницы (?t=STATS_TOKEN): /delist — всё (JSON), /delist/brief — коротко (&tg=1 — в Telegram). XDL_ON=0 — выкл.
import os, re, sys, time, json, threading, logging, datetime as dt
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xdelist v1.2 · 29.11"
ON = env("XDL_ON", "1") == "1"
EVERY = max(5.0, float(env("XDL_EVERY_S", "8")))   # (v1.1) 20 с: листинг важно поймать в первую минуту
USD = float(env("XDL_USD", "300")); LEV = 3
SL = float(env("XDL_SL", "0.30")); HOLD_D = float(env("XDL_HOLD_D", "7"))
FRESH_H = 6                                            # объявления старше 6 ч при первом запуске не беру
TAKER, SLIP = 0.00075, 0.001
URLS = ["https://api-manager.upbit.com/api/v1/announcements?os=web&page=1&per_page=30&category=trade",
        "https://api-manager.upbit.com/api/v1/announcements?os=web&page=1&per_page=30"]
TG_CH = env("XDL_TG", "upbit_news")                   # (v1.1) официальный Telegram-канал Upbit — публичная веб-страница t.me/s/<канал>
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xdelist")
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Origin": "https://upbit.com", "Referer": "https://upbit.com/"})
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def say(text):
    mm.tg("🧪🇰🇷⛔ ДЕЛИСТИНГ-ШОРТ · бумага: " + text)

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'delist_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("seen", {}), ("open", []), ("done", []), ("events", []), ("net", {}), ("start", int(time.time()))):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        try:
            xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('delist_v1', %s)
                        ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(L),))
        except Exception:
            log.exception("xdelist save")

def walk(x):
    """Все словари с заголовком из ответа API (структура ответа может меняться)."""
    if isinstance(x, dict):
        if "title" in x: yield x
        for v in x.values(): yield from walk(v)
    elif isinstance(x, list):
        for v in x: yield from walk(v)

def ts_of(n):
    for k in ("listed_at", "first_listed_at", "created_at", "updated_at", "date"):
        v = n.get(k)
        if v:
            try:
                return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
            except ValueError:
                pass
    return None

def kind_of(title):
    if "신규 거래지원" in title or "신규 디지털 자산 거래지원" in title: return "листинг"
    if "거래지원 종료" in title or "거래 지원 종료" in title: return "делистинг"
    if "유의 종목 지정" in title or "유의종목 지정" in title: return "предупреждение"
    return None

def coins_of(title):
    return [c for c in re.findall(r"\(([A-Z0-9]{2,12})\)", title) if c not in ("KRW", "BTC", "USDT")]

def fetch_tg():
    """(v1.1) Публичная страница канала t.me/s/upbit_news: последние ~20 сообщений, без входа в аккаунт."""
    r = S.get(f"https://t.me/s/{TG_CH}", timeout=20, headers={"Accept": "text/html"})
    if r.status_code != 200:
        return None, f"Telegram HTTP {r.status_code}"
    out = []
    for blk in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
        pid = re.search(r'data-post="[^"/]+/(\d+)"', blk)
        txt = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
        tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
        if pid and txt:
            t = re.sub(r"<br\s*/?>", "\n", txt.group(1)); t = re.sub(r"<[^>]+>", "", t)
            t = t.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
            out.append({"id": "tg" + pid.group(1), "title": t[:400], "listed_at": tm.group(1) if tm else None})
    return out, "ок (Telegram)"

API_FAIL = {"n": 0}
def fetch():
    last = None
    for u in (URLS if API_FAIL["n"] < 5 or API_FAIL["n"] % 50 == 0 else []):   # (v1.2) API закрыт — изредка перепроверяю, читаю канал
        API_FAIL["n"] += 1
        try:
            r = S.get(u, timeout=20)
            if r.status_code == 200:
                API_FAIL["n"] = 0
                return list(walk(r.json())), "ок"
            last = f"HTTP {r.status_code}"
        except Exception as e:
            last = str(e)[:80]
    try:                                               # (v1.1) API закрыт защитой — читаю официальный канал Upbit
        items, st = fetch_tg()
        if items is not None:
            return items, f"{st}; API: {last}"
        last = f"{last}; {st}"
    except Exception as e:
        last = f"{last}; Telegram: {str(e)[:60]}"
    return None, last

def gate_px(coin):
    try:
        t = S.get(f"{GATE}/tickers", params={"contract": f"{coin}_USDT"}, timeout=15).json()
        return float(t[0]["last"]) if isinstance(t, list) and t else None
    except Exception:
        return None

def step(now):
    items, status = fetch()
    L["link"] = {"t": int(now), "status": status}
    if items is None:
        return
    first = not L["seen"]
    for n in items:
        title = str(n.get("title") or ""); k = kind_of(title)
        nid = str(n.get("id") or title)
        if not k or nid in L["seen"]:
            continue
        t_ann = ts_of(n) or now
        L["seen"][nid] = int(now)
        fresh = (now - t_ann) < FRESH_H * 3600
        for coin in coins_of(title):
            if k == "листинг":                         # (v1.1) объявление о листинге → бумажный «лонг до старта» в xupbit
                xu = sys.modules.get("xupbit")
                if xu is None: xu = None
                krw = "KRW" in title or "원화" in title
                act = ("старое объявление (первый запуск) — не беру" if first and not fresh else
                       "рынок не KRW (BTC/USDT) — корейского ажиотажа нет, не беру" if not krw else
                       "уточнение к уже обработанному объявлению" if any(e["coin"] == coin and e["kind"] == "листинг" and now - e["t_seen"] < 86400
                                                                       and e["action"].startswith("лонг") for e in L["events"]) else None)
                if act is None and xu and hasattr(xu, "pre_open"):
                    try:
                        with xu.LOCK:
                            xu.pre_open("upbit", f"KRW-{coin}", now, how="объявление")
                            xu.save()
                        act = f"лонг до старта (бумага) в xupbit, опоздание {round((now - t_ann))} с"
                    except Exception:
                        log.exception("xdelist → xupbit pre_open"); act = "ошибка передачи в xupbit"
                L["events"] = (L["events"] + [{"t_ann": int(t_ann), "t_seen": int(now), "coin": coin, "kind": k, "title": title[:120],
                                               "gate": None, "action": act or "xupbit недоступен"}])[-200:]
                continue
            px = gate_px(coin)
            ev = {"t_ann": int(t_ann), "t_seen": int(now), "coin": coin, "kind": k, "title": title[:120], "gate": px}
            if not px:
                ev["action"] = "на Gate нет перпа"
            elif first and not fresh:
                ev["action"] = "старое объявление (первый запуск) — не беру"
            elif any(p["coin"] == coin for p in L["open"]):
                ev["action"] = "шорт по монете уже открыт"
            else:
                L["open"].append({"coin": coin, "kind": k, "t": int(now), "px": px, "sl": px * (1 + SL), "exit": int(now + HOLD_D * 86400),
                                  "late_min": round((now - t_ann) / 60)})
                ev["action"] = f"шорт (бумага) по {px:.6g}, опоздание {round((now - t_ann) / 60)} мин"
                say(f"Upbit: {title[:90]} → шорт {coin} на Gate по {px:.6g}, стоп +{SL * 100:g}%, держу {HOLD_D:g} дн")
            L["events"] = (L["events"] + [ev])[-200:]
    keep = []
    for p in L["open"]:
        px = gate_px(p["coin"])
        if px is None:
            keep.append(p); continue
        p["hi"] = max(p.get("hi", p["px"]), px)
        out = "стоп" if px >= p["sl"] else "время" if now >= p["exit"] else None
        if not out:
            keep.append(p); continue
        ex = p["sl"] * (1 + SLIP) if out == "стоп" else px
        r = 1 - ex / p["px"] - 2 * (TAKER + SLIP)
        d = dict(p, out=out, ex=ex, t_out=int(now), ret=round(r, 4), pnl=round(r * USD, 2))
        L["done"] = (L["done"] + [d])[-500:]
        nt = L["net"].setdefault(p["kind"], {"n": 0, "pnl": 0.0, "win": 0})
        nt["n"] += 1; nt["pnl"] = round(nt["pnl"] + d["pnl"], 2); nt["win"] += r > 0
        say(f"закрыт {p['coin']} ({p['kind']}): {out}, {r * 100:+.1f}% = {d['pnl']:+.2f}$ на ${USD:g}")
    L["open"] = keep

def brief():
    ln = L.get("link") or {}
    t = (f"{VERSION}. Связь с объявлениями Upbit: {ln.get('status', 'ещё не опрашивал')} ({lt(ln['t']) if ln.get('t') else '—'}). "
         f"Открыто {len(L.get('open', []))}.")
    for k, v in (L.get("net") or {}).items():
        t += f"\n{k}: сделок {v['n']}, в плюсе {v['win']}, итог {v['pnl']:+.2f}$ (на ${USD:g} за сделку)"
    for p in L.get("open", []):
        t += f"\nОткрыт {p['coin']} ({p['kind']}) с {lt(p['t'])} по {p['px']:.6g}, стоп {p['sl']:.6g}, закрою {lt(p['exit'])}"
    for e in L.get("events", [])[-8:]:
        t += f"\n{lt(e['t_ann'])} {e['coin']} — {e['kind']}: {e['action']}"
    return t

def loop():
    time.sleep(100)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xdelist load"); time.sleep(60)
    while True:
        try:
            with LOCK:
                step(time.time()); save()
        except Exception:
            log.exception("xdelist")
        time.sleep(EVERY)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/delist")
def delist_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "связь": L.get("link"), "итог": L.get("net"), "открыто": L.get("open", []),
                        "закрыто": L.get("done", [])[-50:], "объявления": L.get("events", [])[-50:],
                        "настройки": {"позиция_$": USD, "плечо": LEV, "стоп_%": SL * 100, "держу_дн": HOLD_D}})

@mm.app.route("/delist/brief")
def delist_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else "ещё загружается"
    if request.args.get("tg") == "1": say(txt)
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
