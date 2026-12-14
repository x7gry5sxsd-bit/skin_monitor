# xcompass.py — 🧭 ГЛАВНЫЙ МОДЕЛИСТ: сценарии + независимые аналитики + красная команда + сверка (v2, 07.12).
#   Ничего не торгует и алертов не шлёт. Решение по монете и горизонту (24 ч, 72 ч): LONG / SHORT / NO TRADE.
#
#   УРОВНИ (экономия ресурсов): 1) сценарный движок xscen по ВСЕМ монетам кеша xfree (часовые свечи уже в памяти — без новых
#   запросов, кроме одного запроса тикеров Gate за фандингом); 2) аналитики — только по монетам, где есть событие или тренд;
#   3) красная команда и итог — по кандидатам. ИИ не вызывается.
#
#   СЦЕНАРНЫЙ ДВИЖОК (xscen): 1000 путей блочного бутстрепа на монету и горизонт, масштаб по волатильности последних 24 ч.
#   Проверка на истории (07.12, Gate 1 ч, 3627 прогнозов, итог на второй половине по времени): смесь 50/50 с климатологией
#   монеты — навык Брайера: «движение ≥5% за 24 ч» +0,050 (logloss 0,524 против 0,549), три исхода рост/падение/боковик +0,036,
#   «тейк первым» +0,016. Сам движок без смеси переуверен на краях — поэтому вероятности выдаются после смеси.
#   Направление движок НЕ угадывает (асимметрия путей: «вниз» сбылось в 59% при базе 55%, «вверх» 48% при 45% — не используется).
#
#   АНАЛИТИКИ (статус по журналу; в решении участвуют только «проверено»):
#     поведение/Корея  — сигнал корейского пампа xupbit ≤24 ч → ШОРТ; история 148 сигналов: отстаёт >5% за 24 ч в 60% (база 12%).
#                        Сдвиг подбирается так, чтобы движок воспроизвёл 60% (эмпирическое условное распределение).   ПРОВЕРЕНО
#     новости/делистинг — открытый шорт xbdl по делистингу Binance → ШОРТ; история 52 монеты с перпом Gate: −7,4% за 4 ч,
#                        в плюсе 79%, каждый год. Сдвиг: среднее −7% к 24 ч (без продолжения падения — консервативно).  ПРОВЕРЕНО
#     тренд            — xtrend (8 крупных): выше средней 50 дней и рост 30 дней → ЛОНГ на 72 ч; история 2020–2026: за 72 ч
#                        +1,49% против +0,02% вне тренда, P(рост) 0,518 против 0,493. На 24 ч эффект мал (0,508/0,501).   ПРОВЕРЕНО
#     тег мониторинга, OKX, фьючерс Binance — xbdl бумага                                                ⚠️ только довод
#     токеномика       — крупный разлок ≤3 дней (xmodel): отставание до разлока 69% (не доказано)        ⚠️ только довод
#     деривативы       — фандинг: учитывается в издержках; позиционирование толпы и OI на истории ❌ (GF1–4, M8) — риск
#     потоки           — переводы на биржи (xflow) ❌ на истории — не используется
#     новости прочие   — xnews: после поста цена не идёт (N5–N6 ❌) — только довод
#     стакан           — истории стакана нет (xbook выключен) — нет данных
#     психология       — xpsy (12.12): сработавшие гипотезы ПС за 6 ч — только довод; FOMO/паника ≥ 80 — контрдовод
#                        красной команды; снимок индексов пишется к каждому прогнозу (разбор промахов, ПС5)
#   КРАСНАЯ КОМАНДА: устаревшие свечи → NO TRADE; аналитики спорят → NO TRADE; шорт при P(+10% за 24 ч) ≥ 0,3 — довод
#   «риск сквиза» (только запись: на живом корейском шорте разницы пока не видно, вето не доказано); фандинг против позиции
#   съедает ожидание → NO TRADE; один источник не считается дважды (сигнал xupbit и прогноз «памп_корея» — одна семья).
#   АУДИТ 12.12 (v2.1): сдвиг аналитика действует только на измеренном горизонте (делистинг −7% — только 24 ч, на 72 ч не
#   продолжается и не «проверено»; Корея — своя доля для 24 ч и 72 ч, сигнал «проверено» только первые 3 ч); зерно путей
#   своё у каждой монеты; общий генератор random процесса не трогаю; монеты с < 600 свечей — как в проверке — не считаю.
#   Проверено на истории только 24 ч (вероятности величины, смесь с климатологией); 72 ч и сдвиги аналитиков в движке — нет.
#   A16 (14.12): тренд-лонг решается по своей мерке — P(доходность > 0 за 72 ч) ≥ 0,5 и среднее после издержек и фандинга > 0,
#   держать 72 ч без тейка/стопа (так он и проверялся); сверка такого решения — тоже «держать до конца срока».
#   РЕШЕНИЕ: LONG/SHORT только если ожидание сделки после издержек (тейк/стоп по первому касанию в путях, 0,25% + фандинг) > 0
#   и вероятность выбранного направления ≥ XCP_PMIN (0,55). Иначе NO TRADE с причиной.
#   СВЕРКА: каждое решение LONG/SHORT и выборка NO TRADE сверяются по часовым свечам кеша: исход 3 классов (Брайер, logloss
#   против климатологии), попадание направления, фактический результат сделки с теми же тейком/стопом и издержками.
#   «confidence_calibration» станет «verified» только после ≥30 сверок с навыком > 0.
#   Страницы (?t=STATS_TOKEN): /compass, /compass/coin?c=BTC, /compass/skill, /compass/brief. XCP_ON=0 — выключить.
import os, sys, time, json, math, random, threading, logging, statistics, zlib
import requests
from flask import jsonify, request
import mm_scanner as mm
import xpaper
import xscen

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xcompass v2.3 · 14.12"
ON = env("XCP_ON", "1") == "1"
N_PATHS = int(env("XCP_PATHS", "1000"))
PMIN = float(env("XCP_PMIN", "0.55"))
COST = 0.0025
W_MIX = 0.5                                    # доля движка в смеси с климатологией (выбрано на подборе, 07.12)
HOR = {24: {"band": 0.02, "tp": 0.05, "sl": 0.03}, 72: {"band": 0.03, "tp": 0.08, "sl": 0.05}}
KR_FRESH = 3 * 3600                            # корейский сигнал «проверено» только первые 3 ч: история мерила ход от сигнала
MIN_BARS = 600                                 # как в research/sc_val.py: меньше свечей — движок не проверялся
VALIDATED = {24: "24 ч: вероятности величины (смесь 50/50 с климатологией) проверены на истории 07.12; сдвиги аналитиков — нет",
             72: "72 ч: движок на истории НЕ проверялся (порог 3%, тейк 8%/стоп 5%) — только сверка вперёд"}
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
log = logging.getLogger("xcompass")
L = {}
LOCK = threading.RLock()

def lt(t, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime(t + 3600))

def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))

def mod(name):
    return sys.modules.get(name)

def mL(name):
    return getattr(mod(name), "L", None) or {}

def load():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'compass_v1'", fetch=True)
    L.update(json.loads(r[0][0]) if r else {})
    for k, v in (("calls", []), ("now", {}), ("fc", []), ("view", {})):
        L.setdefault(k, v)
    L["loaded"] = 1

def save():
    if L.get("loaded"):
        L["calls"] = L["calls"][-1500:]; L["fc"] = L["fc"][-6000:]
        keep = {k: v for k, v in L.items() if k != "view"}          # полный разбор по монетам пересчитывается каждый час — в базу не пишу
        xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('compass_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (json.dumps(keep),))

def tickers():
    d = requests.get(f"{GATE}/tickers", timeout=20).json()
    return {x["contract"][:-5]: (float(x["last"]), float(x.get("funding_rate") or 0)) for x in d
            if x["contract"].endswith("_USDT") and float(x.get("last") or 0) > 0}

# ───────────── аналитики ─────────────
def analysts(c, now, cache_d):
    out = []
    for s in mL("xupbit").get("pump_sig") or []:
        if s.get("coin") == c and now - s.get("t", 0) < 24 * 3600 and "пропуск" not in str(s.get("state", "")):
            fresh = now - s.get("t", 0) <= KR_FRESH
            out.append({"name": "поведение/Корея", "family": "корея", "status": "проверено" if fresh else "довод", "dir": -1,
                        "h": (24, 72), "tilt": ("p", {24: 0.60, 72: 0.69}, 0.05),
                        "evidence": "корейский памп: розница переплачивает на Upbit/Bithumb, перп Gate догоняет вниз"
                                    + ("" if fresh else f" (сигналу {(now - s.get('t', 0)) / 3600:.0f} ч — ход уже частично прошёл)"),
                        "skill": "148 сигналов 07–11.2026: отстаёт от рынка >5% за 24/72 ч в 60%/69% (база 12%/24%); "
                                 "в движке — как падение >5% (приближение: относительный ход ≠ абсолютный)"})
            break
    for p in mL("xbdl").get("open") or []:
        if p.get("c") != c: continue
        if not p.get("src"):
            out.append({"name": "новости/делистинг", "family": "делистинг", "status": "проверено", "dir": -1, "h": (24,),
                        "tilt": ("m", -0.07, 24), "evidence": "делистинг Binance: вынужденные продажи держателей",
                        "skill": "52 монеты с перпом Gate 2022–2026: −7,4% за 4 ч, в плюсе 79%, устойчиво к удержанию 2–24 ч; "
                                 "72 ч не проверялось"})
        else:
            out.append({"name": f"новости/{p.get('src')}", "family": "делистинг", "status": "довод", "dir": -1,
                        "evidence": f"бумага xbdl ({p.get('src')}): {str(p.get('title', ''))[:80]}", "skill": "не доказано — копим вперёд"})
    st = (mL("xtrend").get("state") or {}).get(c)
    if st:
        on = st.get("выше_средней") and st.get("доходность_30д_%", 0) > 0
        if on:
            out.append({"name": "тренд", "family": "тренд", "status": "проверено", "dir": 1, "h": (72,),
                        "tilt": ("m", 0.0149, 72), "mean": {72: 0.0149}, "p_pos": {72: 0.518},
                        "evidence": f"выше средней 50 дней, рост за 30 дней {st.get('доходность_30д_%')}%",
                        "skill": "дневные 2020–2026, 8 монет: +1,49% за 72 ч против +0,02% вне тренда"})
    xm = mod("xmodel")
    try:
        if xm and xm.unlock_soon(c, 3):
            out.append({"name": "токеномика", "family": "разлок", "status": "довод", "dir": -1,
                        "evidence": "крупный разлок фондов/команды в ближайшие 3 дня", "skill": "отставание до разлока 69% — не доказано"})
    except Exception:
        pass
    xp = mod("xpsy")
    try:
        for f in (xp.flags_for(c, now, 6) if xp else [])[:3]:
            out.append({"name": f"психология/{f['code']}", "family": "психология", "status": "довод", "dir": f["dir"],
                        "evidence": f"{f['name']}: " + ", ".join(f"{k} {v}" for k, v in f["v"].items()),
                        "skill": "предрегистрация 12.12, проверка вперёд копится (/psy)"})
    except Exception:
        pass
    xn = mod("xnews")
    try:
        for n in (xn.coin_news(c, 24) if xn else [])[:3]:
            out.append({"name": "новости", "family": "новости", "status": "довод", "dir": n.get("dir") or 0,
                        "evidence": f"{n['cat']}: {n['title'][:80]}", "skill": "после поста цена уже не идёт (N5–N6 ❌)"})
    except Exception:
        pass
    return out

def tilt_drift(B, scale, t, H):
    """→ (лог-сдвиг за час, сколько часов действует). «p»: доля события на ЭТОМ горизонте из журнала; «m»: средний ход
    за измеренные h0 часов — после h0 сдвиг не продолжается (12.12: раньше −7%/24 ч превращались в −19,6% за 72 ч)."""
    if t[0] == "p":
        _, ps, thr = t
        p = ps.get(H)
        if p is None: return 0.0, 0
        return xscen.calibrate_drift(B, H, scale, p, thr, side=-1, n=500), H
    _, m, h0 = t
    return math.log(1 + m) / h0, min(h0, H)

# ───────────── прогноз по монете ─────────────
def clim(cl, H, band):
    w = [cl[k + H] / cl[k] - 1 for k in range(0, len(cl) - H)]          # шаг 1 — как в проверке на истории
    if not w: return None
    return {"up": sum(x > band for x in w) / len(w), "down": sum(x < -band for x in w) / len(w),
            "big": sum(abs(x) >= 0.05 for x in w) / len(w)}

def forecast(c, d, now, px_fund, xf_up):
    if len(d["t"]) < 300: return None
    stale = int(now) // 3600 * 3600 - d["t"][-1] > 2 * 3600
    o, h, l, cl = list(d["o"]), list(d["h"]), list(d["l"]), list(d["c"])
    B = xscen.demean(xscen.bars(o, h, l, cl))
    if len(B) < MIN_BARS: return None
    sc = xscen.vol_scale(B)
    A = analysts(c, now, d)
    try:
        psy = mod("xpsy").coin_view(c) if mod("xpsy") else None
    except Exception:
        psy = None
    px, fund = px_fund.get(c, (cl[-1], 0.0))
    res = {}
    for H, cfg in HOR.items():
        ver = [a for a in A if a["status"] == "проверено" and H in a.get("h", ())]
        dirs = {a["dir"] for a in ver}
        drift = 0.0; dh = 0; why_drift = None
        if len(dirs) == 1:
            tl = [(tilt_drift(B, sc, a["tilt"], H), a["name"]) for a in ver]
            (drift, dh), why_drift = max(tl, key=lambda x: abs(x[0][0] * x[0][1]))
        seed = zlib.crc32(f"{c}|{int(now // 3600)}|{H}".encode())      # своё зерно у монеты: ошибки монет одного часа не связаны
        sim = xscen.simulate(B, N_PATHS, H, sc, drift, {"L": (cfg["tp"], cfg["sl"], 1), "S": (cfg["tp"], cfg["sl"], -1)},
                             seed=seed, drift_hours=dh)
        if sim is None: continue
        ends, tc = sim
        s = xscen.summarize(ends, cfg["band"]); cm = clim(cl, H, cfg["band"]) or {"up": s["up"], "down": s["down"], "big": s["p_up5"] + s["p_dn5"]}
        up = W_MIX * s["up"] + (1 - W_MIX) * cm["up"]; dn = W_MIX * s["down"] + (1 - W_MIX) * cm["down"]
        evL = xscen.trade_stats(tc["L"], cfg["tp"], cfg["sl"], COST + max(0, fund) * H / 8)
        evS = xscen.trade_stats(tc["S"], cfg["tp"], cfg["sl"], COST + max(0, -fund) * H / 8)
        # красная команда
        counter = []; veto = None
        if stale: veto = "свечи устарели (>2 ч) — данных недостаточно"
        if len(dirs) > 1: veto = "проверенные аналитики спорят о направлении"
        sq = xf_up.get(c, 0)
        if 1 not in dirs and sq >= 0.3:
            counter.append(f"риск сквиза: модельер даёт P(+10% за 24 ч) = {sq:.2f}")
        if fund > 0.001: counter.append(f"фандинг +{fund * 100:.3f}%/8 ч: лонги платят, толпа в лонге")
        if fund < -0.001: counter.append(f"фандинг {fund * 100:.3f}%/8 ч: шорты платят, толпа в шорте")
        if psy:
            if 1 in dirs and (psy.get("fomo") or 0) >= 80: counter.append(f"психология: FOMO {psy['fomo']} — толпа уже в азарте, покупатели могут закончиться")
            if -1 in dirs and (psy.get("panic") or 0) >= 80: counter.append(f"психология: паника {psy['panic']} — продажи могли выдохнуться")
            if psy.get("перегруз"): counter.append(f"психология: перегруз {psy['перегруз']} (толпа у края своей недели) — риск выноса стопов")
        for a in A:
            if a["status"] != "проверено" and a.get("dir") and dirs and a["dir"] not in dirs:
                counter.append(f"{a['name']} против: {a['evidence']}")
        decision = "NO TRADE"; reason = "нет проверенного преимущества по направлению"; kind = None; ev_trend = None
        trend_only = bool(ver) and all(a["family"] == "тренд" for a in ver)
        if not veto and len(dirs) == 1 and trend_only:
            # (14.12, A16) тренд-лонг проверялся как «держать 72 ч»: его мерка — P(доходность > 0) и среднее после издержек,
            # а не P(рост > 3%) с тейком/стопом (порог 0,55 он структурно не проходил: эффект +1,49% за 72 ч).
            dirs.pop(); tv = ver[0]; pp, mu = (tv.get("p_pos") or {}).get(H), (tv.get("mean") or {}).get(H)
            if pp is None or mu is None:
                reason = "тренд проверен только на 72 ч"
            else:
                ev_trend = mu - COST - fund * H / 8               # лонг платит плюсовой фандинг и получает минусовой
                if ev_trend <= 0:
                    reason = f"тренд: после издержек не окупается ({ev_trend * 100:+.2f}% за {H} ч)"
                elif pp < 0.5:
                    reason = f"тренд: P(доходность > 0) {pp:.3f} < 0,5"
                else:
                    decision, kind = "LONG", "тренд"
                    reason = (f"тренд: P(доходность > 0 за {H} ч) = {pp:.3f}, ожидание после издержек и фандинга "
                              f"{ev_trend * 100:+.2f}% — держать {H} ч без тейка и стопа, как в проверке (запас тонкий: почти монетка, плюс — за счёт среднего хода)")
        elif not veto and len(dirs) == 1:
            dd = dirs.pop(); ev = evL if dd > 0 else evS; pdir = up if dd > 0 else dn
            if ev["ev"] <= 0:
                reason = f"ожидание после издержек {ev['ev'] * 100:+.2f}% ≤ 0"
            elif pdir < PMIN:
                reason = f"вероятность направления {pdir:.2f} < {PMIN}"
            else:
                decision = "LONG" if dd > 0 else "SHORT"; reason = f"{why_drift}: ожидание {ev['ev'] * 100:+.2f}%, P = {pdir:.2f}"
        elif veto:
            reason = "красная команда: " + veto
        chosen = ({"ev": round(ev_trend, 4)} if kind == "тренд" else evL if decision == "LONG" else evS if decision == "SHORT" else None)
        res[f"{H}h"] = {
            "coin": c, "timestamp": iso(now), "horizon": f"{H}h", "decision": decision, "reason": reason, "decision_kind": kind,
            "market_regime": ((mod("xregime").current() if mod("xregime") else {}) or {}).get("режим"),
            "probabilities": {"up": round(up, 3), "down": round(dn, 3), "sideways": round(1 - up - dn, 3)},
            "expected_return": s["mean"], "median_return": s["median"],
            "quantiles": {k: s[k] for k in ("q05", "q25", "q75", "q95")},
            "p_move_5pct": round(W_MIX * (s["p_up5"] + s["p_dn5"]) + (1 - W_MIX) * cm["big"], 3),
            "p_up10": s["p_up10"], "p_dn10": s["p_dn10"],
            "levels": {"тейк_%": cfg["tp"] * 100, "стоп_%": cfg["sl"] * 100,
                       "лонг": evL, "шорт": evS},
            "scenario_count": N_PATHS, "scenario_engine_version": "xscen v1.1 (блочный бутстреп 6 ч, ewma, смесь 50/50)",
            "engine_validation": VALIDATED[H],
            "confidence_calibration": calib_status(),
            "evidence": [f"{a['name']}: {a['evidence']} ({a['skill']})" for a in A if a["status"] == "проверено" and H in a.get("h", ())],
            "counter_evidence": counter + [f"{a['name']} (не доказано): {a['evidence']}" for a in A if a["status"] != "проверено"],
            "catalysts": [a["name"] for a in A],
            "risks": [f"квантиль 5%: {s['q05'] * 100:+.1f}%", f"P(−10%) {s['p_dn10']:.2f}", f"P(+10%) {s['p_up10']:.2f}"],
            "invalidation_conditions": inval(A, H),
            "data_quality": "низкое (свечи устарели)" if stale else ("высокое" if len(B) >= 700 else "среднее"),
            "model_agreement": round(len(ver) / max(1, len([a for a in A if a.get("dir")])), 2) if A else None,
            "historical_skill": "; ".join(a["skill"] for a in A if a["status"] == "проверено" and H in a.get("h", ())) or None,
            "expected_value_after_costs": chosen["ev"] if chosen else None,
            "funding_8h_%": round(fund * 100, 4), "price": px, "vol_scale": round(sc, 2), "psychology": psy,
            "early_warning": (mod("xwarn").active_for(c) if mod("xwarn") and hasattr(mod("xwarn"), "active_for") else None),
            "_clim": {"up": round(cm["up"], 3), "down": round(cm["down"], 3)}}
    return res

def inval(A, H):
    out = []
    for a in A:
        if a["status"] != "проверено": continue
        if a["family"] == "корея": out.append("премия Кореи к Gate держится >2 ч или фандинг Gate ниже −2%/сутки")
        if a["family"] == "делистинг": out.append("Binance отменил делистинг / цена выше входа на 25%")
        if a["family"] == "тренд": out.append("дневное закрытие ниже средней 50 дней или доходность 30 дней ≤ 0")
    return out

def calib_status():
    s = skill()
    n = s.get("все", {}).get("n", 0)
    if n < 30: return f"не проверено (сверок {n} из 30)"
    return "verified" if s["все"].get("навык_брайер", -1) > 0 else "хуже климатологии — не доверять"

# ───────────── сверка ─────────────
def realized(d, t0, H, tp, sl, side):
    """По часовым свечам кеша: доходность за H ч от открытия часа прогноза и исход сделки с тейком/стопом."""
    ts = list(d["t"]); i = next((k for k, x in enumerate(ts) if x >= t0), None)
    if i is None or ts[i] != t0 or i + H >= len(ts) or ts[i + H] - ts[i] != H * 3600: return None
    o = d["o"][i]; trade = None
    for j in range(i, i + H):
        if side > 0:
            if d["l"][j] <= o * (1 - sl): trade = -sl; break
            if d["h"][j] >= o * (1 + tp): trade = tp; break
        else:
            if d["h"][j] >= o * (1 + sl): trade = -sl; break
            if d["l"][j] <= o * (1 - tp): trade = tp; break
    r = d["o"][i + H] / o - 1
    if trade is None: trade = r * side
    return r, trade

def verify(now):
    C = getattr(mod("xfree"), "CACHE", {}) or {}
    for f in L["fc"]:
        if "y" in f or now - f["t"] < (f["H"] + 2) * 3600: continue
        d = C.get(f["c"])
        if not d:
            if now - f["t"] > (f["H"] + 48) * 3600: f["y"] = None
            continue
        cfg = HOR[f["H"]]
        rr = realized(d, f["t0"], f["H"], cfg["tp"], cfg["sl"], 1 if f["dec"] == "LONG" else -1)
        if rr is None:
            if now - f["t"] > (f["H"] + 48) * 3600: f["y"] = None
            continue
        r, tr = rr
        if f.get("kind") == "тренд": tr = r * (1 if f["dec"] == "LONG" else -1)     # A16: тренд держится до конца срока
        f["y"] = "up" if r > cfg["band"] else "down" if r < -cfg["band"] else "side"; f["r"] = round(r, 4)
        if f["dec"] != "NO TRADE": f["trade"] = round(tr - COST, 4)

def brier3(p, y):
    t = {"up": 0, "down": 0, "side": 0}; t[y] = 1
    return (p[0] - t["up"]) ** 2 + (p[1] - t["down"]) ** 2 + (1 - p[0] - p[1] - t["side"]) ** 2

def trend_stats():
    """Сверка решений тренд-лонга (A16): сколько, в плюсе %, среднее после издержек — для «Прогноза роста» в сводке."""
    xs = [f["trade"] for f in L.get("fc") or [] if f.get("kind") == "тренд" and "trade" in f]
    if not xs: return {"n": 0}
    return {"n": len(xs), "в_плюсе_%": round(100 * sum(x > 0 for x in xs) / len(xs)), "ср_%": round(statistics.mean(xs) * 100, 2)}

def skill():
    F = [f for f in L.get("fc") or [] if f.get("y")]
    out = {}
    for name, part in (("все", F), ("24h", [f for f in F if f["H"] == 24]), ("72h", [f for f in F if f["H"] == 72]),
                       ("решения", [f for f in F if f["dec"] != "NO TRADE"])):
        if not part: continue
        b = statistics.mean(brier3(f["p"], f["y"]) for f in part); bc = statistics.mean(brier3(f["pc"], f["y"]) for f in part)
        lg = statistics.mean(-math.log(max(1e-3, {"up": f["p"][0], "down": f["p"][1], "side": 1 - f["p"][0] - f["p"][1]}[f["y"]])) for f in part)
        o = {"n": len(part), "брайер": round(b, 4), "брайер_климатология": round(bc, 4), "навык_брайер": round(1 - b / bc, 3) if bc else None,
             "logloss": round(lg, 4)}
        dec = [f for f in part if f["dec"] != "NO TRADE" and "trade" in f]
        if dec:
            o["сделок"] = len(dec); o["в_плюсе_%"] = round(sum(f["trade"] > 0 for f in dec) / len(dec) * 100)
            o["ср_сделка_после_издержек_%"] = round(statistics.mean(f["trade"] for f in dec) * 100, 2)
            o["направление_угадано_%"] = round(sum((f["r"] > 0) == (f["dec"] == "LONG") for f in dec) / len(dec) * 100)
        out[name] = o
    return out

# ───────────── цикл ─────────────
def step():
    now = time.time()
    xf = mod("xfree"); C = getattr(xf, "CACHE", {}) or {}
    if not C: L["err"] = "кеш xfree пуст — жду"; return
    pxf = tickers()
    xf_up = {r["coin"]: r.get("up", 0) for r in (mL("xfree").get("last") or [])}
    view = {}; t_h = int(now) // 3600 * 3600; nt_pool = []
    for c in list(C):
        try:
            fc = forecast(c, C[c], now, pxf, xf_up)
        except Exception as e:
            L["err"] = f"{c}: {str(e)[:120]}"; continue
        if not fc: continue
        view[c] = fc
        for hk, f in fc.items():
            rec = {"c": c, "t": now, "t0": t_h + 3600, "H": int(hk[:-1]), "dec": f["decision"], "kind": f.get("decision_kind"),
                   "p": [f["probabilities"]["up"], f["probabilities"]["down"]], "pc": [f["_clim"]["up"], f["_clim"]["down"]]}
            ps = f.get("psychology")
            if ps: rec["psy"] = [ps.get("fomo"), ps.get("panic"), ps.get("толпа_к_неделе")]   # для разбора промахов (ПС5)
            if f["decision"] != "NO TRADE":
                if not any(x["c"] == c and x["H"] == rec["H"] and x["dec"] == rec["dec"] and now - x["t"] < rec["H"] * 3600 for x in L["fc"][-400:]):
                    L["fc"].append(rec)
            else:
                nt_pool.append(rec)
        time.sleep(0.02)                         # не держать процессор подряд — живым модулям нужен свой квант
    rng = random.Random(int(now // 3600))       # свой генератор: общий random процесса (контроль xshortp, xfree…) не трогаю
    L["fc"].extend(rng.sample(nt_pool, min(10, len(nt_pool))))   # выборка NO TRADE — для калибровки вероятностей
    L["view"] = view; L["t_run"] = now
    L["now"] = {c: {h: {"decision": v["decision"], "reason": v["reason"]} for h, v in fc.items() if v["decision"] != "NO TRADE"}
                for c, fc in view.items() if any(v["decision"] != "NO TRADE" for v in fc.values())}
    verify(now)
    save()

def loop():
    time.sleep(300)
    while not L.get("loaded"):
        try: load()
        except Exception:
            log.exception("xcompass load"); time.sleep(60)
    while True:
        t0 = time.time()
        try:
            with LOCK:
                step()
            L["sec"] = round(time.time() - t0, 1)
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xcompass step")
        time.sleep(max(600, 3600 - (time.time() - t0)))

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/compass")
def compass_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        v = L.get("view") or {}
        return jsonify({"версия": VERSION, "монет_в_расчёте": len(v), "решения_сейчас": L.get("now"),
                        "калибровка": calib_status(), "сверка": skill(), "расчёт_сек": L.get("sec"),
                        "последний_расчёт": lt(L["t_run"]) if L.get("t_run") else None, "ошибка": L.get("err"),
                        "аналитики": {"проверено": ["поведение/Корея (шорт)", "новости/делистинг (шорт)", "тренд (лонг 72 ч)"],
                                      "только_довод": ["тег мониторинга", "OKX/фьючерс Binance", "токеномика", "прочие новости"],
                                      "не_используются": {"деривативы": "❌ GF1–4, M8 — только издержки и риск", "потоки": "❌ OC/xflow",
                                                          "стакан": "нет истории"}}})

@mm.app.route("/compass/coin")
def compass_coin():
    if not ok(): return "forbidden", 403
    c = (request.args.get("c") or "").upper()
    with LOCK:
        return jsonify((L.get("view") or {}).get(c) or {"coin": c, "decision": None, "reason": "нет в расчёте (оборот < $0,3 млн или мало свечей)"})

@mm.app.route("/compass/skill")
def compass_skill():
    if not ok(): return "forbidden", 403
    with LOCK:
        return jsonify({"калибровка": calib_status(), "сверка": skill(), "записей": len(L.get("fc") or [])})

@mm.app.route("/compass/brief")
def compass_brief():
    if not ok(): return "forbidden", 403
    with LOCK:
        now = L.get("now") or {}; s = skill()
    t = "🧭 Компас: " + ("; ".join(f"{c} {h} {v['decision']}" for c, x in now.items() for h, v in x.items()) or "сейчас все монеты — NO TRADE")
    a = s.get("все")
    if a: t += f"\nСверка: n={a['n']}, навык Брайера {a['навык_брайер']:+.3f} к климатологии"
    r = s.get("решения")
    if r and r.get("сделок"): t += f"\nРешения: {r['сделок']} сделок, в плюсе {r['в_плюсе_%']}%, ср {r['ср_сделка_после_издержек_%']:+.2f}%"
    return t, 200, {"Content-Type": "text/plain; charset=utf-8"}

if ON:
    threading.Thread(target=loop, daemon=True).start()
