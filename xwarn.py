# xwarn.py — 🚨 СИСТЕМА РАННЕГО ОБНАРУЖЕНИЯ (часть 6, v1, 13.12). Ничего не торгует, алертов не шлёт (пока не докажет навык).
#   Задача: замечать подготовку сильного движения раньше, чем оно видно в цене, и честно мерить, насколько раньше и какой ценой.
#   Раз в час (после xfree и xpsy), по монетам кеша xfree, СЕМЬИ предупреждений (каждая — своя причина, без «индикаторов по свечам»,
#   которые на истории не работают, см. журнал ENTRY-1):
#     модель   — xfree: вероятность коснуться ±10% за 24 ч ≥ XW_PMIN (0,5) — у модели проверенный навык по величине хода;
#     корея    — свежий корейский памп (xupbit, ≤ 3 ч) или переплата ≥ 3% (xupbit prem, ≤ 2 ч) — проверенный поведенческий эффект;
#     толпа    — xpsy: FOMO ≥ 85 или паника ≥ 85, перегруз лонгов/шортов (довод, не доказано);
#     психология — сработавшие гипотезы ПС за 2 ч (довод, не доказано).
#   Стадии (по каждой монете): ПРЕДУПРЕЖДЕНИЕ → ПОДТВЕРЖДЕНИЕ (за 6 ч ход ≥ 3% в ожидаемую сторону или вторая независимая семья)
#   → СИГНАЛ (только если у xcompass по монете LONG/SHORT — торгует лишь доказанное) → ОТМЕНА (24 ч без события или ход против ≥ 5%).
#   ИЗМЕРЕНИЕ: через 24 ч по часовым свечам — было ли событие (касание ±10% от цены предупреждения), через сколько часов (опережение),
#   какой был худший ход против ожидаемой стороны до события (цена преждевременности). Контроль: каждый час 10 случайных монет без
#   предупреждения — та же мерка. Семья полезна, только если доля событий заметно выше контроля и опережение > 0.
#   Страницы (?t=STATS_TOKEN или READ_TOKEN): /warn, /warn/brief. XW_ON=0 — выключить. Хранение — paper_xarb id='warn_v1'.
import os, sys, time, json, random, threading, logging, statistics
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xwarn v1 · 13.12"
ON = env("XW_ON", "1") == "1"
PMIN = float(env("XW_PMIN", "0.5"))
PSY_OK = {x for x in env("XW_PSY_OK", "").split(",") if x}   # 14.12: ПС3з оказался ошибкой времени данных — пока ни одна ПС не доказана
EVENT, CONFIRM, AGAINST, HOURS = 0.10, 0.03, 0.05, 24
log = logging.getLogger("xwarn")
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3 * 3600))

def mod(n):
    return sys.modules.get(n)

# ───────────── семьи предупреждений (чистые функции) ─────────────
def families(c, now, xf_row, psy_view, psy_flags, kr_pump, kr_prem):
    """→ [(семья, сторона −1/0/+1, причина)]. Сторона 0 — ждём движения любой стороны."""
    out = []
    if xf_row:
        up, dn = xf_row.get("up", 0), xf_row.get("dn", 0)
        if max(up, dn) >= PMIN:
            side = 1 if up - dn >= 0.1 else -1 if dn - up >= 0.1 else 0
            out.append(("модель", side, f"P(+10%) {up:.2f}, P(−10%) {dn:.2f}"))
    if kr_pump:
        out.append(("корея", -1, f"корейский памп {kr_pump}"))
    elif kr_prem:
        out.append(("корея", -1, f"переплата Кореи {kr_prem:+.1f}%"))
    if psy_view:
        if (psy_view.get("fomo") or 0) >= 85: out.append(("толпа", -1, f"FOMO {psy_view['fomo']}"))
        if (psy_view.get("panic") or 0) >= 85: out.append(("толпа", 1, f"паника {psy_view['panic']}"))
        if psy_view.get("перегруз") == "лонги": out.append(("толпа", -1, "перегруз лонгов"))
        if psy_view.get("перегруз") == "шорты": out.append(("толпа", 1, "перегруз шортов"))
    for f in psy_flags or []:                     # (14.12) только гипотезы ПС, прошедшие честную проверку на истории (XW_PSY_OK)
        if f["code"] in PSY_OK:
            out.append(("психология", f["dir"], f"{f['code']} {f['name']}"))
    return out

def side_of(fams):
    s = sum(x[1] for x in fams)
    return 1 if s > 0 else -1 if s < 0 else 0

def resolve(w, d, now):
    """Сверка по часовым свечам (d — кеш xfree): событие, опережение, худший ход против, подтверждение, отмена."""
    ts = list(d["t"]); i = next((k for k, t in enumerate(ts) if t >= w["t0"]), None)
    if i is None: return False
    px, side = w["px"], w["side"]
    done = now >= w["t0"] + HOURS * 3600 + 3600
    ev = None; adv = 0.0; conf = None; cancel = None
    for k in range(i, min(len(ts), i + HOURS)):
        hi, lo, cl = d["h"][k] / px - 1, d["l"][k] / px - 1, d["c"][k] / px - 1
        hrs = (ts[k] - w["t0"]) / 3600 + 1
        up_hit, dn_hit = hi >= EVENT, lo <= -EVENT
        if ev is None and (up_hit or dn_hit):
            if up_hit and dn_hit: ev = ("обе", hrs)
            else: ev = ("вверх" if up_hit else "вниз", hrs)
        if ev is None:
            adv = max(adv, (hi if side < 0 else -lo if side > 0 else 0.0))
        if conf is None and hrs <= 6 and side and side * cl >= CONFIRM: conf = hrs
        if cancel is None and side and -side * cl >= AGAINST and ev is None: cancel = hrs
    w.update(событие=ev[0] if ev else None, опережение_ч=ev[1] if ev else None, против_до_события=round(adv, 4),
             подтверждено_ч=conf, отмена_ч=cancel)
    if side and ev and ev[0] != "обе":
        w["в_сторону"] = (ev[0] == "вверх") == (side > 0)
    if done:
        w["итог"] = True
    return done

# ───────────── цикл ─────────────
def step():
    now = time.time(); t_h = int(now) // 3600 * 3600
    xf = mod("xfree"); C = getattr(xf, "CACHE", {}) or {}
    if not C: L["err"] = "кеш xfree пуст"; return
    rows = {r["coin"]: r for r in (getattr(xf, "L", {}) or {}).get("last") or []}
    xp, xu, xc = mod("xpsy"), mod("xupbit"), mod("xcompass")
    view = (getattr(xp, "L", {}) or {}).get("view") or {}
    U = getattr(xu, "L", {}) or {}
    pumps = {s["coin"]: f"{s.get('src')} +{s.get('ur1')}%" for s in U.get("pump_sig") or [] if now - s.get("t", 0) <= 3 * 3600}
    prem = {}
    for e in U.get("prem") or []:
        if now - e.get("t", 0) <= 2 * 3600 and e.get("ex", 0) >= 3: prem[e["coin"]] = max(prem.get(e["coin"], 0), e["ex"])
    decided = (getattr(xc, "L", {}) or {}).get("now") or {}
    active = {w["c"] for w in L["w"] if "итог" not in w}
    new = []                                            # сверка каждого предупреждения — со следующего полного часа (без заглядывания)
    for c, d in C.items():
        if c in active or len(d["t"]) < 30 or t_h - d["t"][-1] > 2 * 3600: continue
        flags = xp.flags_for(c, now, 2) if xp and hasattr(xp, "flags_for") else []
        fams = families(c, now, rows.get(c), view.get(c), flags, pumps.get(c), prem.get(c))
        if not fams: continue
        side = side_of(fams)
        w = {"c": c, "t": int(now), "t0": t_h + 3600, "px": float(d["c"][-1]), "side": side, "семьи": sorted({f[0] for f in fams}),
             "причины": [f[2] for f in fams][:6], "стадия": "предупреждение"}
        if len(w["семьи"]) >= 2: w["стадия"] = "подтверждение"
        if c in decided: w["стадия"] = "сигнал"; w["решение"] = decided[c]
        new.append(w)
    # контроль: 10 случайных монет без предупреждений
    pool = [c for c in C if c not in active and c not in {w["c"] for w in new} and len(C[c]["t"]) >= 30]
    rnd = random.Random(t_h)
    ctrl = [{"c": c, "t": int(now), "t0": t_h + 3600, "px": float(C[c]["c"][-1]), "side": 0, "семьи": ["КОНТРОЛЬ"], "стадия": "контроль"}
            for c in rnd.sample(pool, min(10, len(pool)))]
    with LOCK:
        L["w"] = (L["w"] + new + ctrl)[-8000:]
        for w in L["w"]:
            if "итог" in w: continue
            d = C.get(w["c"])
            if d is None:
                if now - w["t"] > 3 * 86400: w["итог"] = None
                continue
            resolve(w, d, now)
            if "итог" not in w and w.get("подтверждено_ч") and w["стадия"] == "предупреждение": w["стадия"] = "подтверждение"
            if "итог" not in w and w.get("отмена_ч"): w["стадия"] = "отмена"
        L["t_run"] = int(now); L["err"] = None
    save()

def stats():
    done = [w for w in L.get("w") or [] if w.get("итог")]
    fams = sorted({f for w in done for f in w["семьи"]})
    out = {}
    for f in fams:
        g = [w for w in done if f in w["семьи"]]
        ev = [w for w in g if w.get("событие")]
        dirs = [w for w in g if w.get("side") and "в_сторону" in w]
        out[f] = {"n": len(g), "событие_±10%_за_24ч_%": round(len(ev) / len(g) * 100, 1),
                  "опережение_медиана_ч": statistics.median([w["опережение_ч"] for w in ev]) if ev else None,
                  "против_до_события_ср_%": round(statistics.mean(w["против_до_события"] for w in g) * 100, 2),
                  "в_ожидаемую_сторону_%": round(sum(w["в_сторону"] for w in dirs) / len(dirs) * 100) if dirs else None,
                  "подтверждено_%": round(sum(1 for w in g if w.get("подтверждено_ч")) / len(g) * 100) if f != "КОНТРОЛЬ" else None}
    base = out.get("КОНТРОЛЬ", {}).get("событие_±10%_за_24ч_%")
    for f, v in out.items():
        if f != "КОНТРОЛЬ" and base:
            v["во_сколько_раз_чаще_контроля"] = round(v["событие_±10%_за_24ч_%"] / base, 2) if base > 0 else None
            v["вывод"] = ("копим (n < 100)" if v["n"] < 100 else
                          "полезна" if (v.get("во_сколько_раз_чаще_контроля") or 0) >= 2 and (v["опережение_медиана_ч"] or 0) >= 2 else "не видно пользы")
    return out

def active_for(c):
    return next(({k: w[k] for k in ("стадия", "семьи", "причины", "side", "t") if k in w}
                 for w in reversed(L.get("w") or []) if w["c"] == c and "итог" not in w and w["стадия"] != "контроль"), None)

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'warn_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    L.setdefault("w", []); L["loaded"] = 1

def save():
    if L.get("loaded"):
        with LOCK:
            js = json.dumps(L, ensure_ascii=False)
        xpaper.q("INSERT INTO paper_xarb(id, js) VALUES ('warn_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))

def loop():
    time.sleep(540)                                     # после xfree (4 мин) и xpsy (7 мин)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xwarn load"); time.sleep(60)
    while True:
        try:
            now = time.time()
            if now - L.get("t_run", 0) >= 3600 - 120 and time.gmtime(now).tm_min >= 12:
                step()
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xwarn")
        time.sleep(60)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

def brief():
    W = L.get("w") or []; now = time.time()
    act = [w for w in W if "итог" not in w and w["стадия"] != "контроль"]
    t = f"🚨 {VERSION}. " + (f"Расчёт {lt(L['t_run'])} (Мск). " if L.get("t_run") else "ещё не считал. ")
    t += f"Сейчас: предупреждений {sum(w['стадия'] == 'предупреждение' for w in act)}, подтверждений {sum(w['стадия'] == 'подтверждение' for w in act)}, " \
         f"сигналов {sum(w['стадия'] == 'сигнал' for w in act)}, отмен {sum(w['стадия'] == 'отмена' for w in act)}."
    top = sorted(act, key=lambda w: -len(w["семьи"]))[:6]
    if top: t += "\n" + "; ".join(f"{w['c']} {w['стадия']} ({', '.join(w['семьи'])}{', ↓' if w['side'] < 0 else ', ↑' if w['side'] > 0 else ''})" for w in top)
    st = stats()
    if st:
        t += "\nСверка (24 ч, событие = касание ±10%): " + " | ".join(
            f"{f}: n={v['n']}, событий {v['событие_±10%_за_24ч_%']}%" + (f" (×{v['во_сколько_раз_чаще_контроля']} к контролю)" if v.get("во_сколько_раз_чаще_контроля") else "")
            + (f", опережение {v['опережение_медиана_ч']} ч" if v.get("опережение_медиана_ч") else "") for f, v in st.items())
    else:
        t += "\nСверка: первые итоги через 25 ч после запуска."
    if L.get("err"): t += f"\nОшибка: {L['err']}"
    return t

@mm.app.route("/warn")
def warn_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        act = [w for w in L.get("w") or [] if "итог" not in w and w["стадия"] != "контроль"]
        return jsonify({"версия": VERSION, "сверка_по_семьям": stats(), "активные": act[-100:], "расчёт": L.get("t_run"), "ошибка": L.get("err")})

@mm.app.route("/warn/brief")
def warn_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        txt = brief() if L.get("loaded") else ("ещё загружается" if ON else "выключен (XW_ON=0)")
    return txt, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
