# xcore.py — 🧠 ЯДРО (14.12): прогноз по ВСЕМ монетам из ВСЕХ модулей сразу — лонг и шорт, вход/цель/стоп, рейтинг,
#   постоянная самопроверка на бумаге и обучение весов. НИЧЕГО НЕ ТОРГУЕТ и в Telegram не пишет (итоги — в /daily).
#
#   КАЖДЫЙ ЧАС по каждой монете кеша xfree (все перпы Gate с оборотом ≥ $0,3 млн) собираю «голоса» модулей:
#     проверено (вес 1): открытый листинговый шорт xupbit (памп и переплата — кандидаты, см. поправку 16.12),
#                        делистинг Binance (xbdl), тренд (xtrend, лонг);
#     довод (вес 0,25, пока не проверен вперёд): асимметрия компаса к климатологии, модель xfree (вверх/вниз),
#                        FOMO/паника и перегруз толпы (xpsy), гипотезы ПС за 6 ч, раннее обнаружение (xwarn), новости,
#                        фандинг, режим рынка, моментум 24 ч, у дна/вершины недели.
#   Оценка S = Σ вес × сторона × сила. Направление = знак S. Вероятности и коридор — из компаса (24 ч), а если монеты
#   нет в компасе — из климатологии монеты (её же свечи). Сценарий А: в сторону S, цель — квартиль коридора, стоп —
#   крайний 5% квантиль (3–15%). Сценарий Б: если цена прошла стоп А — ход в обратную сторону до другого края коридора.
#
#   ОБУЧЕНИЕ (постоянный поиск): 1) каждый голос записывается при появлении (пауза 24 ч на монету × голос), через 4 и 24 ч
#   считается ход монеты в сторону голоса СВЕРХ средней монеты того же часа (без заглядывания: вход — открытие следующего
#   часа). По каждому голосу копится n, среднее, t по дням, обе половины. Голос «довод» с n ≥ 60 и ≥ 10 днями получает
#   вес из своей проверки (t/3, от −1 до 1,5; минус — работает наоборот). 2) БУМАГА ЯДРА: каждый час 3 лучших лонга и
#   3 лучших шорта (|S| ≥ XCO_SMIN) + 1 случайная сделка-контроль, стоп/цель сценария А, 24 ч, издержки 0,4%.
#   Ступень ядра: «алерты (ждут вашего да)» — когда ≥ 50 сделок, лучше контроля, t по дням ≥ 2,5 и плюс в обеих половинах.
#   v1.1 (14.12): статус «кандидат» (вес 0,5): охота за стопами шортов (ТОЛПА-1 v2) и CoinGecko-тренд; бумага «cg_лонг» —
#   каждый новый вход в топ-15 трендов CoinGecko → лонг 7 дней без стопа (как в кандидате xbase), до 30+ сделок на новых данных.
#   v1.4 (16.12): ЧЕСТНАЯ ПРОВЕРКА БУМАГИ ЯДРА — СВЕРХ РЫНКА. Случайный контроль берёт случайную сторону, поэтому в падающем
#   рынке ядро «обыгрывает» его просто тем, что шортит. Теперь у каждой сделки ядра и контроля считается и ход сверх средней
#   монеты за то же окно (сторона × (итог − ход рынка)), а ступень требует: ≥ 50 сделок, лучше контроля, СВЕРХ РЫНКА > 0
#   с t по дням ≥ 2,5 и в обеих половинах. Старые сделки досчитываются, пока их свечи есть в кеше xfree.
#   Поправка 16.12: корейский памп и переплата — «кандидат» (вес 0,5), не «проверено»: на истории t 1,2–1,8 (research/README
#   22.11). «Проверено» у Кореи остаётся только открытый листинговый шорт (t 4,2).
#   v1.5 (17.12, «да» владельца): памп и переплата снова «проверено» — ТЕЙК-1, 14,5 мес: памп +5,1% (t 5,4), переплата +1,9% (t 5,9),
#   обе держатся на последних 40% времени.
#   v1.6 (17.12, САМОНАСТРОЙКА): вес голоса считается по ЖИВЫМ результатам с затуханием — день назад весит 1, неделю назад ½,
#   две недели — ¼ (XCO_HALF_D = 7); если в текущем режиме рынка (рост / падение / боковик) у голоса уже ≥ 5 дней — вес только
#   по дням этого режима. Ослаб — вес падает (вплоть до отрицательного: голос начинает работать «наоборот» только при t ≤ −2,5
#   на ≥ 60 случаях), усилился — растёт. Новые голоса входят с малым весом (довод 0,25) и набирают вес сами. Каждые сутки
#   снимок весов — в сводке «кто набрал и кто потерял вес».
#   v1.7 (18.12, задача владельца): (1) t ПО ДНЯМ — одно число на день (среднее голосов дня), t = среднее дней / (ст. откл. дней / √дней);
#   прежний t (кластеры по дням) при 3–4 днях сильно занижает разброс — «компас t 17,8» был на ≤ 4 днях. В /core/votes и сводке
#   теперь видно «дней» и «t по дням». (2) ПЕРЕВЁРНУТЫЕ ГОЛОСА — отдельные сигналы вперёд, правила записаны 18.12 04:00 Мск ДО проверки:
#   «паника_обр» — паника ≥ 80 → шорт 24 ч (за толпой, а не против); «фандинг_обр» — фандинг ≥ 0,01%/8 ч → в сторону толпы
#   (плюсовой → лонг, минусовой → шорт). Копятся только с момента записи (INV_FROM), в оценку S не входят (вес 0), проверка —
#   короткий список вперёд (поправка только на список, порог t по дням ≥ 2,81 при ≥ 30 случаях и ≥ 10 днях).
#   Страницы (?t=STATS_TOKEN): /core, /core/brief, /core/coin?c=XRP, /core/votes. XCO_ON=0 — выключить.
import os, sys, time, json, math, random, threading, logging, statistics
from flask import jsonify, request
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xcore v1.7 · 18.12"
ON = env("XCO_ON", "1") == "1"
SMIN = float(env("XCO_SMIN", "0.5"))
INV_FROM = 1797555600                            # (v1.7) 18.12.2026 04:00 Мск — запись правил «наоборот»
INV = {"паника": "паника_обр", "фандинг": "фандинг_обр"}
TOPN = int(env("XCO_TOP", "3"))
COST = 0.004
HV = (4, 24)
W0 = {"проверено": 1.0, "кандидат": 0.5, "довод": 0.25}
CG_H = 168                                   # CoinGecko-лонг: держать 7 дней, как в кандидате xbase
log = logging.getLogger("xcore")
L = {}
LOCK = threading.RLock()
T0 = time.time()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3 * 3600))          # Москва

def mod(n):
    return sys.modules.get(n)

def mL(n):
    return getattr(mod(n), "L", None) or {}

# ───────────── голоса модулей ─────────────
def votes(c, now, ctx):
    """→ [{code, dir, s (сила 0…1), st (проверено/довод), why}]. ctx — общие данные часа (собираются один раз)."""
    V = []
    add = lambda code, d, s, st, why: V.append({"code": code, "dir": d, "s": round(max(0.0, min(1.0, s)), 2), "st": st, "why": why})
    for sg in ctx["kr_pump"].get(c, []):
        age = (now - sg.get("t", 0)) / 3600
        add("корея_памп", -1, 1.0 if age <= 3 else 0.5, "проверено", f"корейский памп {age:.0f} ч назад ({sg.get('src')})")
        break
    pr = ctx["kr_prem"].get(c)
    if pr:
        add("корея_переплата", -1, 1.0 if pr[1] <= 2 else 0.5, "проверено", f"в Корее дороже обычного на {pr[0]:.1f}% ({pr[1]:.0f} ч назад)")
    for p in ctx["kr_pos"].get(c, []):
        add(f"корея_{p.get('kind')}", -1, 0.7, "проверено" if p.get("kind") in ("listing", "pump", "prem") else "кандидат",
            f"открыт шорт xupbit ({p.get('kind')}, {p.get('mode')})")
    if c in ctx["delist"]:
        add("делистинг", -1, 1.0, "проверено", "делистинг Binance: вынужденные продажи")
    st = ctx["trend"].get(c)
    if st and st.get("выше_средней") and (st.get("доходность_30д_%") or 0) > 0:
        add("тренд", 1, 0.6, "проверено", f"выше средней 50 дн, рост за 30 дн {st.get('доходность_30д_%')}%")
    cv = ctx["compass"].get(c)
    if cv:
        p, cl = cv.get("probabilities") or {}, cv.get("_clim") or {}
        asym = (p.get("up", 0) - p.get("down", 0)) - (cl.get("up", 0) - cl.get("down", 0))
        if abs(asym) >= 0.02:
            add("компас", 1 if asym > 0 else -1, abs(asym) / 0.1, "довод", f"компас: перекос к климатологии {asym * 100:+.1f} п.п.")
    xf = ctx["xfree"].get(c)
    if xf and abs(xf.get("up", 0) - xf.get("dn", 0)) >= 0.1:
        d = 1 if xf["up"] > xf["dn"] else -1
        add("модель", d, abs(xf["up"] - xf["dn"]) / 0.3, "довод", f"модель: P(+10%) {xf['up']:.2f}, P(−10%) {xf['dn']:.2f}")
    pv = ctx["psy"].get(c) or {}
    if (pv.get("fomo") or 0) >= 80: add("FOMO", -1, (pv["fomo"] - 70) / 30, "довод", f"FOMO {pv['fomo']}: догоняют выросшую цену")
    if (pv.get("panic") or 0) >= 80: add("паника", 1, (pv["panic"] - 70) / 30, "довод", f"паника {pv['panic']}: продают на дне")
    if pv.get("перегруз") == "лонги": add("перегруз_лонгов", -1, 0.6, "довод", "толпа в лонге выше 90% своей недели")
    if pv.get("перегруз") == "шорты": add("перегруз_шортов", 1, 0.6, "довод", "толпа в шорте сильнее 90% своей недели")
    cg = ctx["cg"].get(c)
    if cg:
        add("coingecko_тренд", 1, 0.7, "кандидат", f"вошла в топ-15 трендов CoinGecko {(now - cg) / 3600:.0f} ч назад "
            "(на старых данных +9,5% за 7 дн после издержек, 70% — на новых данных копим бумагу)")
    k0 = ctx["candle"].get(c)
    if k0 and (pv.get("лик_шорт_к_неделе") or 0) >= 3 and k0["sweep_hi"]:   # ТОЛПА-1 v2 (14.12): кандидат, проверка 24 ч +0,79%, 56% в плюсе
        add("охота_за_стопами_шортов", -1, 0.7, "кандидат", f"прокол максимума суток с ликвидациями шортов ×{pv['лик_шорт_к_неделе']:.0f} и возврат")
    if (pv.get("лик_лонг_к_неделе") or 0) >= 8 and (pv.get("лик_лонг_к_ОИ") or 0) >= 0.002 and (pv.get("r1_%") or 0) <= -3 \
            and (pv.get("оборот_часа_к_норме") or 0) >= 2:                  # ТОЛПА-1 v2: проверка +4,1% сверх рынка за 24 ч, но подбор минус
        add("капитуляция_лонгов", 1, 0.7, "довод", f"слив лонгов ×{pv['лик_лонг_к_неделе']:.0f} к неделе, свеча {pv['r1_%']:+.1f}%")
    for f in ctx["psy_flags"].get(c, [])[:3]:
        add(f"ПС_{f['code']}", f["dir"], 0.5, "довод", f"{f['code']} {f['name']} (не проверено)")
    w = ctx["warn"].get(c)
    if w and w.get("side"):
        add("раннее_обнаружение", w["side"], 0.6 if w.get("стадия") == "подтверждение" else 0.3, "довод",
            f"{w.get('стадия')}: {', '.join(w.get('семьи') or [])}")
    nd = sum(n.get("dir") or 0 for n in ctx["news"].get(c, []))
    if nd: add("новости", 1 if nd > 0 else -1, min(1, abs(nd) / 2), "довод", f"новости за 24 ч: {ctx['news'][c][0]['title'][:60]}")
    fu = ctx["fund"].get(c)
    if fu is not None and abs(fu) >= 0.0005:
        add("фандинг", -1 if fu > 0 else 1, abs(fu) / 0.002, "довод", f"фандинг {fu * 100:+.3f}%/8 ч — {'лонги' if fu > 0 else 'шорты'} платят")
    rg = ctx["regime"]
    if rg in ("рост", "падение"): add("режим", 1 if rg == "рост" else -1, 0.3, "довод", f"режим рынка: {rg}")
    k = ctx["candle"].get(c)
    if k:
        # (14.12) после хода ≥ 15% за сутки направление по журналу не известно: лонг вдогонку ❌ (H7), шорт после пампа ❌ (H2) —
        # голос не даю, чтобы ядро не «покупало вершину» пампа
        if 0.05 <= abs(k["r24"]) < 0.15: add("моментум", 1 if k["r24"] > 0 else -1, abs(k["r24"]) / 0.2, "довод", f"за 24 ч {k['r24'] * 100:+.1f}%")
        if k["to_lo"] <= 0.03: add("у_дна_недели", 1, 0.4, "довод", f"в {k['to_lo'] * 100:.1f}% от минимума 7 дн")
        if k["to_hi"] <= 0.03: add("у_вершины_недели", -1, 0.4, "довод", f"в {k['to_hi'] * 100:.1f}% от максимума 7 дн")
    return V

HALF_D = float(env("XCO_HALF_D", "7"))

def vote_adapt(code, H=24, regime=None, now=None):
    """(v1.6) Проверка вперёд с затуханием по дням и с учётом режима рынка. None — меньше 5 случаев."""
    a = (L.get("vs") or {}).get(f"{code}|{H}")
    if not a or a["n"] < 5: return None
    today = int((now or time.time()) // 86400); RD = L.get("regday") or {}
    days = a["d"]
    if regime:
        same = {k: v for k, v in days.items() if RD.get(k) == regime}
        if len(same) >= 5: days = same
    w = {k: 0.5 ** ((today - int(k)) / HALF_D) for k in days}
    ne = sum(w[k] * v[1] for k, v in days.items())
    if ne <= 0: return None
    m = sum(w[k] * v[0] for k, v in days.items()) / ne
    se = math.sqrt(sum((w[k] * (v[0] - m * v[1])) ** 2 for k, v in days.items())) / ne
    return {"n": a["n"], "дней": len(a["d"]), "дней_в_расчёте": len(days), "режим": regime if days is not a["d"] else None,
            "сверх_рынка_%": round(m * 100, 2), "t": round(m / se, 2) if se > 0 else 0.0}

def weight(code, st):
    """Вес голоса (v1.6): «проверено» — 1, пока живая проверка с затуханием не показала устойчивый минус (t ≤ −2,5 на ≥ 60);
    остальные — 0,25 / 0,5 до 60 случаев и 10 дней, дальше — t живой проверки с затуханием и режимом / 3 (от −1 до 1,5)."""
    s = vote_adapt(code, 24, L.get("regime"))
    if st == "проверено":
        return 0.0 if s and s["n"] >= 60 and s["t"] <= -2.5 else 1.0
    if s and s["n"] >= 60 and s["дней"] >= 10:
        return max(-1.0, min(1.5, s["t"] / 3))
    return W0.get(st, W0["довод"])

# ───────────── данные часа ─────────────
def candle_feats(d):
    cl, hi, lo = d["c"], d["h"], d["l"]
    if len(cl) < 170: return None
    px = cl[-1]
    hi24 = max(hi[-25:-1])
    return {"px": px, "r24": px / cl[-25] - 1, "to_hi": max(hi[-168:]) / px - 1, "to_lo": px / min(lo[-168:]) - 1,
            "sweep_hi": hi[-1] > hi24 and px < hi24}

def context(now, C):
    ctx = {"kr_pump": {}, "kr_prem": {}, "kr_pos": {}, "delist": set(), "trend": {}, "compass": {}, "xfree": {}, "psy": {},
           "psy_flags": {}, "warn": {}, "news": {}, "fund": {}, "regime": None, "candle": {},
           "cg": {c: t for c, t in (L.get("cg_seen") or {}).items() if now - t <= 7 * 86400}}
    U = mL("xupbit")
    for s in U.get("pump_sig") or []:
        if now - s.get("t", 0) < 24 * 3600 and "пропуск" not in str(s.get("state", "")):
            ctx["kr_pump"].setdefault(s.get("coin"), []).append(s)
    for e in U.get("prem") or []:
        if now - e.get("t", 0) <= 24 * 3600 and (e.get("ex") or 0) >= 2:
            old = ctx["kr_prem"].get(e["coin"])
            if not old or e["ex"] > old[0]: ctx["kr_prem"][e["coin"]] = (e["ex"], (now - e["t"]) / 3600)
    for p in (U.get("pos") or {}).values():
        ctx["kr_pos"].setdefault(p.get("coin"), []).append(p)
    for p in mL("xbdl").get("open") or []:
        if not p.get("src") and "итог" not in p: ctx["delist"].add(p.get("c"))
    ctx["trend"] = mL("xtrend").get("state") or {}
    for c, v in (mL("xcompass").get("view") or {}).items():
        if v and v.get("24h"): ctx["compass"][c] = v["24h"]
    ctx["xfree"] = {r["coin"]: r for r in mL("xfree").get("last") or []}
    ctx["psy"] = mL("xpsy").get("view") or {}
    xp = mod("xpsy")
    for f in mL("xpsy").get("flags") or []:
        if now - f.get("t", 0) <= 6 * 3600 and xp is not None:
            ctx["psy_flags"].setdefault(f["c"], []).append({"code": f["code"], "dir": f["dir"], "name": xp.HYP.get(f["code"], ("",))[0]})
    xw = mod("xwarn")
    for w in mL("xwarn").get("w") or []:
        if "итог" not in w and w.get("стадия") not in ("контроль", "отмена"): ctx["warn"][w["c"]] = w
    xn = mod("xnews")
    if xn and hasattr(xn, "coin_news"):
        for c in C:
            try:
                ns = [n for n in xn.coin_news(c, 24) if n.get("dir")]
                if ns: ctx["news"][c] = ns
            except Exception:
                break
    for c, v in ctx["psy"].items():
        if v.get("фандинг_8ч_%") is not None: ctx["fund"][c] = v["фандинг_8ч_%"] / 100
    for c, v in ctx["compass"].items():
        if c not in ctx["fund"] and v.get("funding_8h_%") is not None: ctx["fund"][c] = v["funding_8h_%"] / 100
    xr = mod("xregime")
    try:
        ctx["regime"] = ((xr.current() if xr else {}) or {}).get("режим")
    except Exception:
        pass
    for c, d in C.items():
        try:
            k = candle_feats(d)
            if k: ctx["candle"][c] = k
        except Exception:
            pass
    return ctx

# ───────────── прогноз по монете ─────────────
def corridor(c, d, cv):
    """Коридор 24 ч (доходности): из компаса, иначе — климатология монеты (её же свечи, шаг 1)."""
    if cv and cv.get("quantiles"):
        q = cv["quantiles"]; p = cv.get("probabilities") or {}
        return {"q05": q["q05"], "q25": q["q25"], "q75": q["q75"], "q95": q["q95"], "up": p.get("up"), "down": p.get("down"), "src": "компас"}
    cl = d["c"]
    w = sorted(cl[k + 24] / cl[k] - 1 for k in range(max(0, len(cl) - 721), len(cl) - 24))
    if len(w) < 100: return None
    qq = lambda a: w[int(a * (len(w) - 1))]
    return {"q05": qq(0.05), "q25": qq(0.25), "q75": qq(0.75), "q95": qq(0.95),
            "up": sum(x > 0.02 for x in w) / len(w), "down": sum(x < -0.02 for x in w) / len(w), "src": "климатология монеты"}

def scenario(px, side, co):
    if side > 0:
        tgt, stp = max(0.015, co["q75"]), min(0.15, max(0.03, -co["q05"]))
        b_tgt = co["q05"]
    else:
        tgt, stp = max(0.015, -co["q25"]), min(0.15, max(0.03, co["q95"]))
        b_tgt = co["q95"]
    p_dir = co["up"] if side > 0 else co["down"]
    return {"А": {"сторона": "лонг" if side > 0 else "шорт", "вход": round(px, 8), "цель": round(px * (1 + side * tgt), 8),
                  "стоп": round(px * (1 - side * stp), 8), "цель_%": round(tgt * 100, 2), "стоп_%": round(stp * 100, 2),
                  "P_направления_24ч": round(p_dir, 3) if p_dir is not None else None},
            "Б": {"условие": f"цена прошла стоп А ({px * (1 - side * stp):.6g})", "сторона": "шорт" if side > 0 else "лонг",
                  "цель": round(px * (1 + b_tgt), 8), "цель_%": round(b_tgt * 100, 2)}}

def coin_forecast(c, d, now, ctx):
    k = ctx["candle"].get(c)
    if not k: return None
    V = votes(c, now, ctx)
    for v in V: v["w"] = round(weight(v["code"], v["st"]), 3)
    S = sum(v["w"] * v["dir"] * v["s"] for v in V)
    co = corridor(c, d, ctx["compass"].get(c))
    side = 1 if S > 0 else -1 if S < 0 else 0
    fc = {"coin": c, "t": int(now), "цена": k["px"], "оценка": round(S, 3), "сторона": {1: "лонг", -1: "шорт", 0: "нет"}[side],
          "голоса": V, "коридор_24ч_%": {kk: round(co[kk] * 100, 2) for kk in ("q05", "q25", "q75", "q95")} if co else None,
          "коридор_из": co["src"] if co else None,
          "за": [v["why"] for v in V if side and v["dir"] == side and v["w"] > 0],
          "против": [v["why"] for v in V if side and v["dir"] == -side and v["w"] > 0],
          "проверенных_за": sum(1 for v in V if v["st"] == "проверено" and v["dir"] == side), "_fund": ctx["fund"].get(c)}
    if co and side: fc["сценарии"] = scenario(k["px"], side, co)
    return fc

# ───────────── обучение: голоса вперёд ─────────────
def vote_stat(code, H):
    a = (L.get("vs") or {}).get(f"{code}|{H}")
    if not a or a["n"] < 5: return None
    days = a["d"]; n = a["n"]; m = a["sx"] / n
    g = [v[0] - m * v[1] for v in days.values()]
    se = math.sqrt(sum(x * x for x in g)) / n if n else 0
    ks = sorted(days); half = len(ks) // 2
    h1 = [days[k] for k in ks[:half]]; h2 = [days[k] for k in ks[half:]]
    hm = lambda hs: (sum(x[0] for x in hs) / max(1, sum(x[1] for x in hs))) if hs else None
    return {"n": n, "дней": len(days), "сверх_рынка_%": round(m * 100, 2), "сделка_после_издержек_%": round(a["sr"] / n * 100, 2),
            "в_плюсе_%": round(100 * a["np"] / n), "t": round(m / se, 2) if se > 0 else 0.0, "t_по_дням": tday(days),
            "половины_%": [round((hm(h1) or 0) * 100, 2), round((hm(h2) or 0) * 100, 2)]}

def tday(days):
    """(v1.7) t по дням: каждый день — одно число (среднее голосов дня); t = среднее / (ст. откл. / √дней). Меньше 3 дней — None."""
    xs = [v[0] / v[1] for v in days.values() if v[1]]
    if len(xs) < 3: return None
    sd = statistics.stdev(xs)
    return round(statistics.mean(xs) / (sd / math.sqrt(len(xs))), 2) if sd > 0 else None

def day_means(code, H=24):
    a = (L.get("vs") or {}).get(f"{code}|{H}") or {}
    return {time.strftime("%d.%m", time.gmtime(int(k) * 86400)): [round(100 * v[0] / v[1], 2), v[1]] for k, v in sorted((a.get("d") or {}).items()) if v[1]}

def path(c, t0, H):
    """Часовые (o, h, l, c) с открытия часа t0, H свечей — из кеша xfree; None, если ещё нет."""
    d = (getattr(mod("xfree"), "CACHE", {}) or {}).get(c)
    if not d or not len(d["t"]) or d["t"][-1] < t0 + (H - 1) * 3600 or d["t"][0] > t0: return None
    i = t0 and (t0 - d["t"][0]) // 3600
    if i < 0 or i + H > len(d["t"]) or d["t"][i] != t0: return None
    return [(d["o"][j], d["h"][j], d["l"][j], d["c"][j]) for j in range(i, i + H)]

def mature(now):
    """Созревшие записи голосов (вход — открытие часа t0) → в копилку по голосу и горизонту (сверх средней монеты часа)."""
    keep = []
    for sn in L.get("snap") or []:
        H = sn["H"]
        if now < sn["t0"] + H * 3600 + 600:
            keep.append(sn); continue
        rets = {}
        for c in sn["c"]:
            p = path(c, sn["t0"], H)
            if p and p[0][0] > 0: rets[c] = p[-1][3] / p[0][0] - 1
        if len(rets) >= 20:
            mkt = statistics.mean(rets.values()); day = str(sn["t0"] // 86400)
            for c, codes in sn["c"].items():
                if c not in rets: continue
                for cd in codes:
                    code, d = cd.rsplit(":", 1); d = int(d)
                    x = d * (rets[c] - mkt); r = d * rets[c] - COST
                    a = L["vs"].setdefault(f"{code}|{H}", {"n": 0, "sx": 0.0, "sr": 0.0, "np": 0, "d": {}})
                    a["n"] += 1; a["sx"] += x; a["sr"] += r; a["np"] += r > 0
                    dd = a["d"].setdefault(day, [0.0, 0]); dd[0] += x; dd[1] += 1
                    if len(a["d"]) > 120:
                        for k in sorted(a["d"])[:-120]: a["d"].pop(k)
    L["snap"] = keep

def record_votes(now, F):
    """Голос записывается при появлении: пауза 24 ч на монету × голос (сделки «по голосу» не перекрываются)."""
    t0 = int(now) // 3600 * 3600 + 3600; cool = L.setdefault("vcool", {})
    if L.get("regime"): L.setdefault("regday", {})[str(t0 // 86400)] = L["regime"]   # (v1.6) режим рынка дня входа
    rows = {}
    for c, fc in F.items():
        codes = []
        for v in fc["голоса"]:
            key = f"{c}|{v['code']}"
            if now - cool.get(key, 0) < 24 * 3600: continue
            cool[key] = int(now); codes.append(f"{v['code']}:{v['dir']}")
            if v["code"] in INV and now >= INV_FROM:                 # (v1.7) правило «наоборот» — отдельный сигнал вперёд
                codes.append(f"{INV[v['code']]}:{-int(v['dir'])}")
        rows[c] = codes                                      # монеты без голосов тоже нужны — для средней монеты часа
    for H in HV:
        L["snap"].append({"t0": t0, "H": H, "c": rows})
    L["vcool"] = {k: v for k, v in cool.items() if now - v < 26 * 3600}

# ───────────── CoinGecko-лонг (кандидат, бумага) ─────────────
def cg_step(now, F):
    """Новые входы в топ-15 трендов CoinGecko (список ведёт xbase, раз в 30 мин) → бумажный лонг на 7 дней без стопа,
    вход — открытие следующего часа, если на Gate есть перп (монета в кеше). Пауза 72 ч на монету — как в xbase."""
    cur = list((getattr(mod("xbase"), "ST", {}) or {}).get("trend") or [])
    if not cur: L["cg_note"] = "список трендов пуст — сбор xbase ещё не опрашивал CoinGecko (или выключен XB_OFF)"; return
    prev = L.get("cg_prev")
    L["cg_prev"] = cur; L["cg_t"] = int(now); L["cg_note"] = None
    if prev is None: return                                   # первый опрос — точка отсчёта, без входов
    seen = L.setdefault("cg_seen", {}); t0 = int(now) // 3600 * 3600 + 3600
    for sym in cur:
        if sym in prev or now - seen.get(sym, 0) < 72 * 3600: continue
        seen[sym] = int(now)
        if sym not in F:
            L.setdefault("cg_skip", []).append({"c": sym, "t": int(now), "почему": "нет перпа Gate / нет свечей"}); continue
        fu = (F[sym].get("_fund") or 0.0)
        L["open"].append({"c": sym, "t0": t0, "side": 1, "tp": None, "sl": None, "H": CG_H, "S": 0, "kind": "cg_лонг", "fund": fu})
    L["cg_seen"] = {k: v for k, v in seen.items() if now - v < 8 * 86400}
    L["cg_skip"] = (L.get("cg_skip") or [])[-50:]

# ───────────── бумага ядра ─────────────
def paper_open(now, F):
    t0 = int(now) // 3600 * 3600 + 3600
    busy = {p["c"] for p in L["open"]}
    ranked = [fc for fc in F.values() if fc.get("сценарии") and abs(fc["оценка"]) >= SMIN and fc["coin"] not in busy]
    picks = (sorted((f for f in ranked if f["оценка"] > 0), key=lambda f: -f["оценка"])[:TOPN]
             + sorted((f for f in ranked if f["оценка"] < 0), key=lambda f: f["оценка"])[:TOPN])
    for fc in picks:
        a = fc["сценарии"]["А"]; side = 1 if a["сторона"] == "лонг" else -1
        L["open"].append({"c": fc["coin"], "t0": t0, "side": side, "tp": a["цель_%"] / 100, "sl": a["стоп_%"] / 100,
                          "S": fc["оценка"], "kind": "ядро", "fund": fc.get("_fund") or 0.0, "top": max(fc["голоса"], key=lambda v: v["w"] * v["s"])["code"] if fc["голоса"] else None})
    pool = [fc for fc in F.values() if fc.get("коридор_24ч_%") and fc["coin"] not in busy]
    if pool:                                                  # контроль: случайная монета, случайная сторона, те же правила
        rnd = random.Random(int(now // 3600)); fc = rnd.choice(pool); side = rnd.choice((1, -1))
        q = fc["коридор_24ч_%"]
        tp = max(0.015, (q["q75"] if side > 0 else -q["q25"]) / 100); sl = min(0.15, max(0.03, (-q["q05"] if side > 0 else q["q95"]) / 100))
        L["open"].append({"c": fc["coin"], "t0": t0, "side": side, "tp": tp, "sl": sl, "S": 0, "kind": "контроль", "fund": fc.get("_fund") or 0.0})

def mkt_move(t0, H, memo):
    """(v1.4) Ход средней монеты кеша xfree за окно [открытие часа t0, H свечей]; None — мало монет со свечами."""
    k = (t0, H)
    if k not in memo:
        rets = []
        for c in list((getattr(mod("xfree"), "CACHE", {}) or {}).keys()):
            p = path(c, t0, H)
            if p and p[0][0] > 0: rets.append(p[-1][3] / p[0][0] - 1)
        memo[k] = statistics.mean(rets) if len(rets) >= 20 else None
    return memo[k]

def add_excess(now, memo):
    """(v1.4) Ход сверх рынка для закрытых сделок ядра и контроля (и досчёт старых, пока их свечи в кеше)."""
    for p in L.get("done") or []:
        if p.get("kind") not in ("ядро", "контроль") or p.get("итог") is None or "сверх" in p: continue
        m = mkt_move(p["t0"], p.get("H", 24), memo)
        if m is not None: p["сверх"] = round(p["итог"] - p["side"] * m, 4)
        elif now - p["t0"] > 10 * 86400: p["сверх"] = None

def paper_close(now):
    still = []
    for p in L["open"]:
        H = p.get("H", 24)
        if now < p["t0"] + H * 3600 + 600:
            still.append(p); continue
        pp = path(p["c"], p["t0"], H)
        if not pp:
            if now - p["t0"] > 4 * 86400: p["итог"] = None; p["why"] = "нет свечей"; L["done"].append(p)
            else: still.append(p)
            continue
        e = pp[0][0]; side = p["side"]; r = None; why = "время"
        worst = 0.0
        for o, h, l, c in pp:
            worst = min(worst, side * ((l if side > 0 else h) / e - 1))
            if p.get("sl") is None: continue                                 # CoinGecko-лонг: без стопа и цели, как в кандидате
            hit_sl = (l <= e * (1 - p["sl"])) if side > 0 else (h >= e * (1 + p["sl"]))
            hit_tp = (h >= e * (1 + p["tp"])) if side > 0 else (l <= e * (1 - p["tp"]))
            if hit_sl: r, why = -p["sl"] - 0.002, "стоп"; break           # в одной свече и стоп, и цель — считаю стоп
            if hit_tp: r, why = p["tp"], "цель"; break
        if r is None: r = side * (pp[-1][3] / e - 1)
        fund = side * (p.get("fund") or 0.0) * H / 8                       # фандинг по ставке на входе (оценка)
        p["итог"] = round(r - COST - fund, 4); p["why"] = why; p["day"] = p["t0"] // 86400; p["худшее_%"] = round(worst * 100, 1)
        L["done"].append(p)
    L["open"] = still; L["done"] = L["done"][-2000:]
    try: add_excess(now, {})
    except Exception: log.exception("xcore excess")

def paper_stats(kind, side=None, key="итог"):
    xs = [p for p in L.get("done") or [] if p.get("kind") == kind and p.get(key) is not None and (side is None or p["side"] == side)]
    if not xs: return None
    r = [p[key] for p in xs]; m = statistics.mean(r)
    days = {}
    for p in xs: days.setdefault(p["day"], []).append(p[key])
    g = [sum(v) - m * len(v) for v in days.values()]
    se = math.sqrt(sum(x * x for x in g)) / len(r)
    ks = sorted(days); h = len(ks) // 2
    half = lambda kk: round(statistics.mean([x for k in kk for x in days[k]]) * 100, 2) if kk else None
    return {"n": len(r), "в_плюсе_%": round(100 * sum(x > 0 for x in r) / len(r)), "ср_%": round(m * 100, 2),
            "ср_плюс_%": round(statistics.mean([x for x in r if x > 0]) * 100, 2) if any(x > 0 for x in r) else None,
            "ср_минус_%": round(statistics.mean([x for x in r if x <= 0]) * 100, 2) if any(x <= 0 for x in r) else None,
            "t": round(m / se, 2) if se > 0 else 0.0, "половины_%": [half(ks[:h]), half(ks[h:])],
            "целей": sum(p["why"] == "цель" for p in xs), "стопов": sum(p["why"] == "стоп" for p in xs)}

def ladder():
    s, c, x = paper_stats("ядро"), paper_stats("контроль"), paper_stats("ядро", key="сверх")
    if not s or s["n"] < 50: return f"бумага (сделок {s['n'] if s else 0} из 50 для вывода)"
    if not x or x["n"] < 50: return f"бумага (сверх рынка посчитано {x['n'] if x else 0} из 50)"
    ok = (c and s["ср_%"] > c["ср_%"] and x["ср_%"] > 0 and x["t"] >= 2.5
          and all((v or 0) > 0 for v in x["половины_%"]))
    return "алерты — ждёт вашего «да»" if ok else "бумага (пока не лучше рынка и контроля)"

def cg_ladder():
    s = paper_stats("cg_лонг")
    if not s or s["n"] < 30: return f"бумага (сделок {s['n'] if s else 0} из 30 на новых данных) — рано доверять"
    ok = s["ср_%"] > 0 and s["t"] >= 2.0 and all((x or 0) > 0 for x in s["половины_%"])
    return "кандидат подтверждается на новых данных — алерты только с вашего «да»" if ok else "на новых данных не подтверждается"

# ───────────── цикл ─────────────
def coverage(C, F):
    """Какие ликвидные монеты не попали в расчёт и почему (XRP 14.12)."""
    xf = mod("xfree"); vol = getattr(xf, "LAST_VOL", None) or {}
    big = sorted(vol, key=lambda k: -vol[k])[:40]
    miss = []
    for c in big:
        if c in F: continue
        d = C.get(c)
        miss.append(f"{c}: " + ("нет в кеше свечей" if d is None else f"свечей {len(d['t'])}, последняя {lt(d['t'][-1]) if len(d['t']) else '—'}"))
    return {"монет_с_оборотом": len([v for v in vol.values() if v >= 3e5]) or None, "в_кеше": len(C), "в_прогнозе": len(F),
            "крупные_без_прогноза": miss[:15]}

def step():
    now = time.time()
    C = getattr(mod("xfree"), "CACHE", {}) or {}
    if not C: L["err"] = "кеш xfree пуст — жду"; return False
    if (getattr(mod("xfree"), "L", {}) or {}).get("t", 0) < T0:      # (14.12) после перезапуска — ждать первого полного прохода
        L["err"] = f"кеш xfree загружается ({len(C)} монет) — жду полного прохода"; return False
    ctx = context(now, C)
    F = {}
    for c, d in list(C.items()):
        try:
            fc = coin_forecast(c, d, now, ctx)
            if fc: F[c] = fc
        except Exception as e:
            L["err"] = f"{c}: {str(e)[:120]}"
    with LOCK:
        mature(now); record_votes(now, F); paper_close(now); paper_open(now, F); cg_step(now, F)
        L["view"] = F; L["t_run"] = int(now); L["cov"] = coverage(C, F); L["regime"] = ctx["regime"]
        snap_weights(now)
        if (L.get("err") or "").startswith("кеш"): L["err"] = None
    save()
    return bool(F)

def snap_weights(now):
    """(v1.6) Раз в сутки — снимок весов всех голосов (для «кто набрал / потерял вес»). Храню 14 дней."""
    day = str(int(now + 3 * 3600) // 86400)
    W = L.setdefault("wsnap", {})
    if day in W: return
    codes = {k.rsplit("|", 1)[0] for k in L.get("vs") or {}} - set(INV.values())     # (v1.7) перевёрнутые — не голоса ядра, веса у них нет
    st = {}
    for fc in (L.get("view") or {}).values():
        for v in fc.get("голоса") or []: st.setdefault(v["code"], v["st"])
    W[day] = {c: round(weight(c, st.get(c, "довод")), 3) for c in codes}
    for k in sorted(W)[:-14]: W.pop(k)

def weight_changes():
    """→ (набрали, потеряли): [(голос, было, стало)] между двумя последними снимками; изменения ≥ 0,05."""
    W = L.get("wsnap") or {}
    if len(W) < 2: return None
    a, b = [W[k] for k in sorted(W)[-2:]]
    ch = [(c, a.get(c, 0.0), b[c]) for c in b if abs(b[c] - a.get(c, 0.0)) >= 0.05]
    return (sorted([x for x in ch if x[2] > x[1]], key=lambda x: x[1] - x[2])[:5],
            sorted([x for x in ch if x[2] < x[1]], key=lambda x: x[2] - x[1])[:5])

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'core_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("snap", []), ("vs", {}), ("vcool", {}), ("open", []), ("done", []), ("view", {})):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        with LOCK:
            keep = {k: v for k, v in L.items() if k != "view"}          # прогноз пересчитывается каждый час — в базу не пишу
            js = json.dumps(keep, ensure_ascii=False)
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('core_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (js,))

def loop():
    time.sleep(240)
    try:
        load()
    except Exception as e:
        L["err"] = f"загрузка: {e}"; log.exception("xcore load")
    last_h = None
    while True:
        try:
            h = int(time.time()) // 3600
            # после свечей xfree, компаса и психологии этого часа; (14.12) после перезапуска — сразу, как только есть свечи,
            # а если свечей ещё нет — повтор через минуту, а не через час
            if h != last_h and (time.time() % 3600 >= 25 * 60 or not L.get("view")):
                if step(): last_h = h
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xcore step")
        time.sleep(60)

# ───────────── страницы ─────────────
def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def top(side, n=10):
    F = L.get("view") or {}
    xs = [f for f in F.values() if f.get("сценарии") and (f["оценка"] > 0 if side > 0 else f["оценка"] < 0)]
    return sorted(xs, key=lambda f: -abs(f["оценка"]))[:n]

def line(f):
    a = f["сценарии"]["А"]
    weak = "" if abs(f["оценка"]) >= SMIN else " (слабо — в бумагу не идёт)"
    pd = f" · P {a['P_направления_24ч']:.0%}" if a.get("P_направления_24ч") is not None else ""
    return (f"{f['coin']} {a['сторона']} {f['оценка']:+.2f}{weak}: вход {a['вход']:.6g}, цель {a['цель_%']:+.1f}%, стоп {a['стоп_%']:.1f}%{pd}"
            f" — {'; '.join(f['за'][:3])}" + (f" | против: {'; '.join(f['против'][:2])}" if f["против"] else ""))

def brief():
    if not ON: return "выключен (XCO_ON=0)"
    if not L.get("t_run"): return f"{VERSION}: первый расчёт через ~25 мин после начала часа" + (f" · {L['err']}" if L.get("err") else "")
    if not L.get("view"): return f"{VERSION}: после перезапуска пересчитываю прогноз (жду свечи xfree)" + (f" · {L['err']}" if L.get("err") else "")
    F = L.get("view") or {}; cv = L.get("cov") or {}
    t = (f"🧠 {VERSION}. Расчёт {lt(L['t_run'])} (Мск): монет {len(F)} (в кеше {cv.get('в_кеше')}), режим {L.get('regime') or '—'}.\n"
         "Сценарий А: вход сейчас, цель/стоп — из коридора 24 ч; «за/против» — голоса модулей (проверенные весят больше).\n"
         f"В бумагу ядра идут только ситуации с |оценкой| ≥ {SMIN} (P — вероятность хода > 2% в эту сторону за 24 ч).\n")
    for nm, sd in (("ЛОНГ", 1), ("ШОРТ", -1)):
        xs = top(sd, 5)
        t += f"\n{nm} — лучшие:\n" + ("\n".join("  " + line(f) for f in xs) if xs else "  нет") + "\n"
    s, c = paper_stats("ядро"), paper_stats("контроль")
    t += (f"\nБумага ядра (24 ч, 0,4% издержек): " + (f"сделок {s['n']}, в плюсе {s['в_плюсе_%']}%, ср {s['ср_%']:+.2f}%, t {s['t']}" if s else "сделок пока нет")
          + (f" | контроль: {c['n']}, ср {c['ср_%']:+.2f}%" if c else "") + f" · ступень: {ladder()}")
    x = paper_stats("ядро", key="сверх")
    t += ("\nСверх рынка (главная проверка): " + (f"сделок {x['n']}, ср {x['ср_%']:+.2f}%, t {x['t']}, половины {x['половины_%']}"
                                                  if x else "пока не посчитано"))
    vs = [(k[:-3], vote_stat(k[:-3], 24)) for k in (L.get("vs") or {}) if k.endswith("|24")]
    vs = sorted(((k, v) for k, v in vs if v), key=lambda x: -x[1]["t"])
    if vs:
        t += "\nГолоса на проверке вперёд (24 ч, сверх средней монеты): " + "; ".join(
            f"{k} n{v['n']} {v['сверх_рынка_%']:+.2f}% t{v['t']:+.1f}" for k, v in vs[:8])
    cs = paper_stats("cg_лонг")
    t += (f"\nCoinGecko-лонг (7 дн, бумага): " + (f"сделок {cs['n']}, в плюсе {cs['в_плюсе_%']}%, ср {cs['ср_%']:+.2f}%" if cs else "закрытых пока нет")
          + f", открыто {sum(1 for p in L.get('open') or [] if p.get('kind') == 'cg_лонг')} · {cg_ladder()}" + (f" · {L['cg_note']}" if L.get("cg_note") else ""))
    if cv.get("крупные_без_прогноза"): t += "\nКрупные без прогноза: " + "; ".join(cv["крупные_без_прогноза"][:6])
    if L.get("err"): t += f"\nОшибка: {L['err']}"
    return t

@mm.app.route("/core")
def core_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"версия": VERSION, "расчёт": lt(L.get("t_run") or 0), "лонг": top(1, 10), "шорт": top(-1, 10),
                        "бумага": {"ядро": paper_stats("ядро"), "ядро_лонг": paper_stats("ядро", 1), "ядро_шорт": paper_stats("ядро", -1),
                                   "контроль": paper_stats("контроль"), "ядро_сверх_рынка": paper_stats("ядро", key="сверх"),
                                   "контроль_сверх_рынка": paper_stats("контроль", key="сверх"), "ступень": ladder(), "открыто": len(L.get("open") or [])},
                        "coingecko_лонг": {"бумага": paper_stats("cg_лонг"), "ступень": cg_ladder(), "заметка": L.get("cg_note"),
                                           "открыто": [p for p in L.get("open") or [] if p.get("kind") == "cg_лонг"],
                                           "пропущено": (L.get("cg_skip") or [])[-10:]},
                        "охват": L.get("cov"), "ошибка": L.get("err")})

@mm.app.route("/core/brief")
def core_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        return brief()

@mm.app.route("/core/coin")
def core_coin():
    if not ok(): return "forbidden", 403
    c = (request.args.get("c") or "").upper()
    with LOCK:
        f = (L.get("view") or {}).get(c)
        if f: return jsonify(f)
        return jsonify({"coin": c, "нет_прогноза": "монеты нет в расчёте", "охват": L.get("cov")})

@mm.app.route("/core/votes")
def core_votes():
    if not ok(): return "forbidden", 403
    with LOCK:
        out = {}
        for k in L.get("vs") or {}:
            code, H = k.split("|")
            out.setdefault(code, {})[f"{H}ч"] = vote_stat(code, int(H))
        return jsonify({"голоса": out, "веса_сейчас": {code: weight(code, "довод") for code in out if code not in INV.values()},
                        "живая_проверка_с_затуханием": {code: vote_adapt(code, 24, L.get("regime")) for code in out},
                        "изменения_весов": weight_changes(), "режим": L.get("regime"),
                        "по_дням_24ч_%": {code: day_means(code) for code in out},
                        "перевёрнутые_с": time.strftime("%d.%m.%Y %H:%M UTC", time.gmtime(INV_FROM))})

if ON:
    threading.Thread(target=loop, daemon=True, name="xcore").start()
