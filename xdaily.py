# xdaily.py — 📋 ЕЖЕДНЕВНАЯ СВОДКА ВСЕЙ СИСТЕМЫ (14.12). Раз в сутки в XDY_HOUR (по умолчанию 09:00 Москвы) — в Telegram,
#   и всегда на странице /daily (?t=STATS_TOKEN). 8 разделов: здоровье, деньги, модули, психология, гипотезы, новое,
#   что упускаем, риски; 6а — «Прогноз роста» (тренд-лонг, CoinGecko-лонг, лонги ядра) и строка о прикрытии шортов. Правило: если данных нет — пишу «нет данных» и почему, ничего не додумываю. Ничего не торгует.
#   v1.2 (16.12): разделы 9–11 и «Мои решения» — отчёт ночной охоты, реестр сигналов, живое против истории (из xreg, /map).
#   XDY_ON=0 — выключить.
import os, sys, time, json, threading, logging
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xdaily v1.5 · 18.12"
ON = env("XDY_ON", "1") == "1"
HOUR = int(env("XDY_HOUR", "9"))
LIVE_MODS = ("xupbit", "xshortlive", "xbdl")
log = logging.getLogger("xdaily")
L = {}
LOCK = threading.RLock()

def msk(t=None, f="%d.%m %H:%M"):
    return time.strftime(f, time.gmtime((t if t is not None else time.time()) + 3 * 3600))

def mod(n):
    return sys.modules.get(n)

def mL(n):
    return getattr(mod(n), "L", None) or {}

def nodata(e):
    return f"нет данных ({str(e)[:90]})"

def brief_of(name, lines=1):
    m = mod(name)
    if not m: return "нет данных (модуль не загружен)"
    if not hasattr(m, "brief"): return "нет данных (у модуля нет короткой сводки)"
    try:
        t = m.brief()
        return "\n".join(str(t).splitlines()[:lines]) if isinstance(t, str) else "нет данных (страница без текста)"
    except Exception as e:
        return nodata(e)

# ───────────── разделы ─────────────
def health(now, S):
    out = []
    try:
        b = [x for x in mL("xsys").get("boots") or [] if now - x.get("t", 0) <= 86400]
        out.append(f"Перезапусков за сутки: {len(b)}" + (" (" + "; ".join(f"{msk(x['t'], '%H:%M')} {x.get('причина_прошлого_конца')}" for x in b[-5:]) + ")" if b else ""))
        S["boots"] = len(b)
    except Exception as e:
        out.append("Перезапуски: " + nodata(e))
    errs = []
    for n in sorted(k for k in sys.modules if k.startswith("x")):
        Lm = getattr(sys.modules[n], "L", None)
        if isinstance(Lm, dict) and Lm.get("err"): errs.append(f"{n}: {str(Lm['err'])[:70]}")
    S["errs"] = errs
    out.append("Ошибки модулей: " + ("; ".join(errs[:8]) if errs else "нет"))
    off = sorted(n for n in sys.modules if n.startswith("x") and getattr(sys.modules[n], "ON", True) is False)
    if off: out.append("Выключены: " + ", ".join(off))
    try:
        cnt = dict((getattr(mod("xbase"), "ST", {}) or {}).get("cnt") or {})
        prev = L.get("base_cnt") or {}
        if prev:
            still = [k for k, v in cnt.items() if prev.get(k) == v and k not in ("fear_greed", "tga", "macro", "listing_ann", "kr_notice", "stablecoins")]
            S["stalled"] = still
            out.append("Сбор без новых событий за сутки (возможно, стоит): " + (", ".join(still) if still else "нет"))
        L["base_cnt"] = cnt
    except Exception as e:
        out.append("База событий: " + nodata(e))
    return out

def closed_live(now):
    rows = []
    for n in ("xupbit", "xshortlive"):
        for d in mL(n).get("done") or []:
            if d.get("mode") == "live" and now - (d.get("t_close") or 0) <= 86400:
                rows.append((n, d.get("coin"), d.get("kind"), float(d.get("pnl") or 0), d.get("outcome")))
    return rows

def money(now, S):
    out = []
    try:
        s = mod("xbal").snapshot()
        cap = s["total"]; prev = L.get("cap")
        S["cap"], S["cap_chg"] = cap, (cap - prev if prev else None)
        out.append(f"Капитал ${cap:.2f}" + (f", за сутки {cap - prev:+.2f}$" if prev else ", за сутки — нет данных (первая сводка)")
                   + f", с {s['start_date']}: {s['since_start']:+.2f}$")
        L["cap"] = cap
    except Exception as e:
        out.append("Капитал: " + nodata(e)); S["cap_chg"] = None
    try:
        rows = closed_live(now)
        if rows:
            pn = [r[3] for r in rows]
            out.append(f"Живые закрытые за сутки: {len(rows)}, итог {sum(pn):+.2f}$, в плюсе {round(100 * sum(p > 0 for p in pn) / len(pn))}%, "
                       f"худшая {min(pn):+.2f}$ — " + "; ".join(f"{r[1]} ({r[2] or r[0]}) {r[3]:+.2f}$ {r[4]}" for r in rows[:8]))
        else:
            out.append("Живые закрытые за сутки: 0")
        S["live_sum"] = sum(r[3] for r in rows)
    except Exception as e:
        out.append("Живые сделки: " + nodata(e))
    try:
        bd = [p for p in mL("xbdl").get("done") or [] if p.get("live_n") and p.get("итог") is not None and now - p.get("t", 0) <= 2 * 86400]
        if bd: out.append("Делистинг вживую (2 сут): " + "; ".join(f"{p['c']} {p['итог'] * 100:+.1f}%" for p in bd))
    except Exception as e:
        out.append("Делистинг: " + nodata(e))
    try:
        xc = mod("xcore")
        if xc:
            d = [p for p in mL("xcore").get("done") or [] if p.get("итог") is not None and now - p["t0"] - 24 * 3600 <= 86400 and p.get("kind") == "ядро"]
            out.append(f"Бумага ядра за сутки: {len(d)} сделок" + (f", ср {sum(p['итог'] for p in d) / len(d) * 100:+.2f}%" if d else ""))
    except Exception as e:
        out.append("Бумага ядра: " + nodata(e))
    pz = []
    for n in LIVE_MODS:
        t = brief_of(n, 40)
        pz += [f"{n}: {ln.strip()[:110]}" for ln in t.splitlines() if "пауза" in ln.lower() and "выкл" not in ln.lower() and "пауза: \"\"" not in ln]
    out.append("Сработавшие лимиты/паузы: " + ("; ".join(pz[:5]) if pz else "нет") + ". Общего дневного лимита нет (решение владельца).")
    return out

def modules():
    return [f"{n}: {brief_of(n, 1)[:170]}" for n in ("xupbit", "xshortlive", "xbdl", "xcore", "xwarn", "xregime", "xrelay", "xdelist")]

def psychology():
    t = brief_of("xpsy", 8)
    return [ln for ln in t.splitlines()[1:8]] or [t]

def hypotheses(S):
    out = []
    xc = mod("xcore")
    if not xc: return ["нет данных (ядро не загружено)"]
    try:
        out.append(f"Ядро (бумага, 24 ч): ступень — {xc.ladder()}")
        s, c = xc.paper_stats("ядро"), xc.paper_stats("контроль")
        if s: out.append(f"  ядро: {s['n']} сделок, в плюсе {s['в_плюсе_%']}%, ср {s['ср_%']:+.2f}% (плюс {s['ср_плюс_%']}, минус {s['ср_минус_%']}), t {s['t']}, половины {s['половины_%']}")
        if c: out.append(f"  контроль: {c['n']} сделок, ср {c['ср_%']:+.2f}%")
        vs = [(k[:-3], xc.vote_stat(k[:-3], 24)) for k in (xc.L.get("vs") or {}) if k.endswith("|24")]
        inv = [x for x in vs if x[0].endswith("_обр") and x[1]]
        vs = [x for x in vs if x[1] and x[1]["n"] >= 30 and not x[0].endswith("_обр")]
        good = sorted((x for x in vs if x[1]["t"] >= 2), key=lambda x: -x[1]["t"])
        bad = sorted((x for x in vs if x[1]["t"] <= -2), key=lambda x: x[1]["t"])
        S["bad_votes"] = [k for k, _ in bad]
        tdl = lambda v: f", дней {v['дней']}, t по дням {v['t_по_дням']:+.1f}" if v.get("t_по_дням") is not None else f", дней {v['дней']}"
        out.append("Голоса, которые работают (t ≥ 2): " + ("; ".join(f"{k} n{v['n']} {v['сверх_рынка_%']:+.2f}% t{v['t']:+.1f}{tdl(v)}" for k, v in good[:6]) or "пока нет")
                   + ". Верить можно только при ≥ 10 днях: при 3–4 днях t завышен.")
        out.append("Голоса, которые работают наоборот (t ≤ −2): " + ("; ".join(f"{k} n{v['n']} t{v['t']:+.1f}{tdl(v)}" for k, v in bad[:6]) or "нет"))
        out.append("Перевёрнутые правила (вперёд с 18.12, короткий список): " + ("; ".join(f"{k} n{v['n']} {v['сверх_рынка_%']:+.2f}%{tdl(v)}" for k, v in inv)
                                                                                  or "ещё нет созревших случаев"))
    except Exception as e:
        out.append("Ядро: " + nodata(e))
    try:
        ws = mod("xwarn").stats() if mod("xwarn") else None
        if ws: out.append("Раннее обнаружение (касание ±10% за 24 ч): " + json.dumps(ws, ensure_ascii=False)[:300])
    except Exception as e:
        out.append("Раннее обнаружение: " + nodata(e))
    return out

def new_things():
    xc = mod("xcore")
    if not xc or not xc.L.get("t_run"): return ["нет данных (ядро ещё не считало)"]
    out = []
    for nm, sd in (("Лонг", 1), ("Шорт", -1)):
        out += [f"{nm}: " + xc.line(f) for f in xc.top(sd, 3)]
    return out or ["сильных ситуаций сейчас нет"]

def growth(S):
    """«Прогноз роста» (14.12): только источники «проверено» и «кандидат» + лонги ядра. По монете: вероятность, срок,
    ожидание после издержек, как часто такие прогнозы сбывались; без проверки на новых данных — «рано доверять»."""
    out = []
    # 1) тренд-лонг (проверено на истории 2020–2026; A16 — решение компаса на 72 ч)
    try:
        xc = mod("xcompass"); V = mL("xcompass").get("view") or {}
        ts = xc.trend_stats() if xc and hasattr(xc, "trend_stats") else {"n": 0}
        hit = (f"сбывалось: {ts['n']} сверок, в плюсе {ts['в_плюсе_%']}%, ср {ts['ср_%']:+.2f}%" if ts.get("n")
               else "сверок на новых данных ещё нет")
        early = "" if ts.get("n", 0) >= 30 else " — рано доверять"
        rows = [(c, v["72h"]) for c, v in V.items() if (v.get("72h") or {}).get("decision_kind") == "тренд"]
        if rows:
            for c, f in rows:
                out.append(f"📈 {c} — тренд-лонг (проверено на истории): P(доходность > 0) 51,8% за 72 ч, ожидание после издержек "
                           f"{(f.get('expected_value_after_costs') or 0) * 100:+.2f}%; {hit}{early}")
        else:
            st = (mL("xtrend").get("state") or {})
            on = [c for c, x in st.items() if x.get("выше_средней") and (x.get("доходность_30д_%") or 0) > 0]
            out.append("📈 Тренд-лонг (проверено на истории): сейчас ни одна из 8 крупных монет не в тренде" if not on
                       else f"📈 Тренд-лонг: в тренде {', '.join(on)}, но компас ещё не пересчитал 72 ч")
        dn = mL("xtrend").get("done") or []
        if dn:
            r = [x.get("r_%", 0) for x in dn]
            out.append(f"   бумага TR50 (держать до выхода из тренда): сделок {len(r)}, в плюсе {round(100 * sum(x > 0 for x in r) / len(r))}%, "
                       f"ср {sum(r) / len(r):+.2f}%" + ("" if len(r) >= 30 else " — рано доверять"))
    except Exception as e:
        out.append("Тренд-лонг: " + nodata(e))
    # 2) CoinGecko-лонг (кандидат)
    try:
        xc = mod("xcore")
        if xc:
            cs = xc.paper_stats("cg_лонг")
            hit = (f"на новых данных: {cs['n']} сделок, в плюсе {cs['в_плюсе_%']}%, ср {cs['ср_%']:+.2f}%" if cs else "на новых данных закрытых сделок ещё нет")
            op = [p for p in xc.L.get("open") or [] if p.get("kind") == "cg_лонг"]
            if op:
                for p in op[-6:]:
                    out.append(f"🦎 {p['c']} — CoinGecko-лонг (кандидат): вход {msk(p['t0'])}, держать до {msk(p['t0'] + 7 * 86400)}; "
                               f"на старых данных 70% в плюс, +9,5% после издержек; {hit} — рано доверять")
            else:
                out.append(f"🦎 CoinGecko-лонг (кандидат): новых входов в топ-15 нет; {hit}; ступень — {xc.cg_ladder()}"
                           + (f" ({xc.L['cg_note']})" if xc.L.get("cg_note") else ""))
    except Exception as e:
        out.append("CoinGecko-лонг: " + nodata(e))
    # 3) лонги ядра (не проверены — учатся вперёд)
    try:
        xc = mod("xcore")
        if xc and xc.L.get("t_run"):
            ps = xc.paper_stats("ядро", 1)
            hit = (f"лонги ядра сбывались: {ps['n']} сделок, в плюсе {ps['в_плюсе_%']}%, ср {ps['ср_%']:+.2f}%" if ps else "сверок лонгов ядра ещё нет")
            ev = f"{ps['ср_%']:+.2f}%" if ps and ps["n"] >= 30 else "нет данных"
            for f in xc.top(1, 5):
                a = f["сценарии"]["А"]
                pd = f"{a['P_направления_24ч']:.0%}" if a.get("P_направления_24ч") is not None else "—"
                out.append(f"🧠 {f['coin']} — лонг ядра (оценка {f['оценка']:+.2f}): P(рост > 2% за 24 ч) {pd}, срок 24 ч, "
                           f"цель {a['цель_%']:+.1f}%, стоп {a['стоп_%']:.1f}%, ожидание после издержек {ev}; {hit} — рано доверять")
    except Exception as e:
        out.append("Лонги ядра: " + nodata(e))
    # 4) прикрытие шортов
    try:
        sh = []
        for p in (mL("xupbit").get("pos") or {}).values():
            if p.get("mode") == "live": sh.append(float(p.get("n") or 0) * float(p.get("cs") or 0) * float(p.get("px") or 0))
        for p in (mL("xshortlive").get("pos") or {}).values():
            if p.get("mode") == "live": sh.append(float(p.get("n") or 0) * float(p.get("cs") or 0) * float(p.get("px") or 0))
        if sh:
            out.append(f"🛡 Прикрытие: живых шортов {len(sh)} на ~${sum(sh):.0f}; живых лонгов нет — все лонги выше только на бумаге, "
                       "поэтому сейчас ничего не прикрывают. При резком росте рынка теряют все шорты сразу. Прикрытие даст только живой "
                       "лонг (первым — тренд-лонг: он зарабатывает как раз на росте) — включается только с вашего «да».")
        else:
            out.append("🛡 Прикрытие: живых шортов сейчас нет — прикрывать нечего.")
    except Exception as e:
        out.append("Прикрытие: " + nodata(e))
    return out

def missed(S):
    out = []
    try:
        sides = []
        for p in (mL("xupbit").get("pos") or {}).values():
            if p.get("mode") == "live": sides.append(-1)
        for p in (mL("xshortlive").get("pos") or {}).values():
            if p.get("mode") == "live": sides.append(-1)
        if sides and all(s == -1 for s in sides):
            out.append(f"Все живые позиции ({len(sides)}) — шорты: резкий рост рынка ударит по всем сразу, лонга для прикрытия нет")
    except Exception as e:
        out.append("Позиции: " + nodata(e))
    if S.get("stalled"): out.append("Сбор стоит: " + ", ".join(S["stalled"]) + " — данные собираем, но они не обновляются")
    cov = (mL("xcore").get("cov") or {}).get("крупные_без_прогноза")
    if cov: out.append("Крупные монеты без прогноза ядра: " + "; ".join(cov[:5]))
    if S.get("bad_votes"): out.append("Голоса работают наоборот — их вес уже отрицательный: " + ", ".join(S["bad_votes"][:5]))
    if S.get("errs"): out.append(f"Модулей с ошибкой: {len(S['errs'])} — их данные не попадают в ядро")
    return out[:5] or ["явных пропусков автоматическая проверка не нашла"]

def risks():
    out = []
    try:
        w = (mL("xpsy").get("world") or [{}])[-1]
        out.append(f"Страх/жадность {w.get('fng')}, растут {round((w.get('доля_растущих') or 0) * 100)}% монет, режим {w.get('режим')}")
    except Exception as e:
        out.append("Рынок: " + nodata(e))
    try:
        op = [f"{p.get('coin')} ({p.get('kind')})" for p in (mL("xupbit").get("pos") or {}).values() if p.get("mode") == "live"]
        op += [f"{c} (автошорт)" for c, p in (mL("xshortlive").get("pos") or {}).items() if p.get("mode") == "live"]
        out.append("Открытые живые: " + (", ".join(op) if op else "нет"))
    except Exception as e:
        out.append("Открытые: " + nodata(e))
    for ln in brief_of("xbdl", 6).splitlines():
        if "ДО ДЕЛИСТИНГА" in ln: out.append(ln.strip()[:160])
    for ln in brief_of("xnews", 6).splitlines():
        if ln.startswith("Календарь"): out.append(ln.strip()[:160])
    return out

def discovery():
    """(v1.2, 16.12) Отчёт открытий за сутки и срез карты перевеса (xreg): реестр, живое против истории, решения."""
    R = mod("xreg")
    if not R: return [("9. Отчёт открытий за сутки", ["нет данных (xreg не загружен)"])]
    try:
        with R.LOCK:
            R.hunt_fetch(time.time())
            d = R.daily_sections()
            disc = R.discovery_text()
        return [("9. Отчёт открытий за сутки", disc),
                ("10. Реестр сигналов (доказано / кандидат / провалено)", d["реестр"]),
                ("11. Живые сигналы: сходится ли живое с историей", d["живое"]),
                ("👉 Мои решения (да / нет) — подробно на /map", [f"{i + 1}. {x}" for i, x in enumerate(d["решения"])])]
    except Exception as e:
        return [("9. Отчёт открытий за сутки", [nodata(e)])]

def direction():
    """(v1.3, 17.12) Первый блок сводки: что нового о направлении за ночь; лучшие входы сейчас; кто набрал / потерял вес."""
    out = []
    R, X, C = mod("xreg"), mod("xcore"), mod("xchart")
    try:
        if R:
            with R.LOCK:
                R.dir_fetch(time.time()); out += R.dir_text()
                if hasattr(R, "map_text"):
                    R.map_fetch(time.time()); out += R.map_text()
        else: out.append("поиск направления: xreg не загружен")
    except Exception as e: out.append(nodata(e))
    try:
        F = mod("xfwd")
        if F: out += F.fwd_text()
    except Exception as e: out.append(nodata(e))
    try:
        if X and C and X.L.get("view"):
            with X.LOCK:
                top = C.ranked(X, 5)
                rows = []
                for fc, a in top:
                    sc = fc["сценарии"]["А"]; h = C.history(X, a["dir"], a["S"]); p = sc.get("P_направления_24ч")
                    prob = (f"раньше сбывались {h['в_плюсе_%']}% (n {h['n']})" if h and h["n"] >= C.MIN_HIST else
                            f"своей истории мало (n {h['n'] if h else 0}); фон по коридору {p:.0%}" if p is not None else "своей истории мало")
                    rows.append(f"{fc['coin']} {'ЛОНГ' if a['dir'] > 0 else 'ШОРТ'}: вход {fc['цена']:.6g}, цель {sc['цель']:.6g} "
                                f"({a['dir'] * sc['цель_%']:+.1f}%), стоп {sc['стоп']:.6g} ({sc['стоп_%']:.1f}%), срок 24 ч; {prob}; "
                                f"опора — {', '.join(sorted({v['code'] for v in a['support']}))}")
            out.append("Лучшие входы сейчас (бумага ядра, не сигнал к деньгам):" if rows else
                       "Лучшие входы сейчас: уверенных стрелок нет — по всем монетам «преимущества нет».")
            out += [f"  {r}" for r in rows]
        wc = X.weight_changes() if X and hasattr(X, "weight_changes") else None
        if wc:
            up, dn = wc
            out.append("Вес набрали: " + (", ".join(f"{c} {a:+.2f}→{b:+.2f}" for c, a, b in up) or "никто") +
                       ". Потеряли: " + (", ".join(f"{c} {a:+.2f}→{b:+.2f}" for c, a, b in dn) or "никто") + ".")
        else:
            out.append("Веса голосов: снимков пока меньше двух — изменения появятся со второго дня.")
    except Exception as e: out.append(nodata(e))
    return out

def build():
    now = time.time(); S = {}
    secs = [("0. НАПРАВЛЕНИЕ: что нового за ночь, лучшие входы, веса", direction()), ("1. Здоровье", health(now, S)), ("2. Деньги за сутки", money(now, S)), ("3. Модули", modules()),
            ("4. Психология толпы", psychology()), ("5. Гипотезы", hypotheses(S)), ("6. Новое (лучшие ситуации ядра)", new_things()),
            ("6а. Прогноз роста (только «проверено» и «кандидат»; без проверки на новых данных — «рано доверять»)", growth(S)),
            ("7. Что мы могли упустить", missed(S)), ("8. Риски", risks())] + discovery()
    live_err = [e for e in S.get("errs", []) if e.split(":")[0] in LIVE_MODS]
    chg = S.get("cap_chg")
    state = ("🔴 нужно вмешаться" if live_err or (chg is not None and S.get("cap") and chg <= -0.05 * S["cap"])
             else "🟡 есть вопросы" if S.get("errs") or (S.get("boots") or 0) > 2 or (chg is not None and chg < 0) or S.get("stalled")
             else "🟢 всё в порядке")
    head = [f"📋 СВОДКА {msk(now)} (Мск) · {VERSION}",
            f"• Состояние: {state}",
            f"• Деньги за сутки: " + (f"{chg:+.2f}$ (капитал ${S['cap']:.2f})" if chg is not None else "нет данных (нужна вчерашняя сводка)"),
            f"• Главное найдено: " + (new_things()[0][:150]),
            f"• Главное упускаем: " + missed(dict(S))[0][:150],
            "• Действия: ответить на сообщения 👉 (если были); остальное — только читать"]
    body = "\n".join(head)
    for t, lines in secs:
        body += f"\n\n{t}\n" + "\n".join(f"  {x}" for x in lines)
    return body

def loop():
    time.sleep(300)
    try:
        r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'daily_v1'", fetch=True)
        if r: L.update(json.loads(r[0][0]))
    except Exception as e:
        L["err"] = f"загрузка: {e}"
    while True:
        try:
            day = msk(None, "%Y-%m-%d")
            if int(msk(None, "%H")) == HOUR and L.get("sent_day") != day:
                with LOCK:
                    txt = build()
                    L["sent_day"] = day; L["last"] = txt; L["t_last"] = int(time.time())
                mm.tg(txt)
                xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('daily_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""",
                         (json.dumps({k: v for k, v in L.items() if k != "err"}, ensure_ascii=False),))
                L["err"] = None
        except Exception as e:
            L["err"] = str(e)[:150]; log.exception("xdaily")
        time.sleep(300)

def brief():
    return L.get("last") or f"{VERSION}: первая сводка придёт в {HOUR:02d}:00 по Москве; сейчас — /daily?t=… (собирается на лету)"

@mm.app.route("/daily")
def daily_page():
    from flask import request
    if request.args.get("t") != mm.STATS_TOKEN: return "forbidden", 403
    with LOCK:
        S_cap, S_cnt = L.get("cap"), L.get("base_cnt")
        try:
            txt = build()
        finally:
            if L.get("sent_day"):                # страница не сдвигает «вчера» для утренней сводки
                L["cap"], L["base_cnt"] = S_cap, S_cnt
    return mm.app.response_class(txt, mimetype="text/plain; charset=utf-8")

@mm.app.route("/daily/brief")
def daily_brief():
    from flask import request
    if request.args.get("t") != mm.STATS_TOKEN: return "forbidden", 403
    return mm.app.response_class(brief(), mimetype="text/plain; charset=utf-8")

if ON:
    threading.Thread(target=loop, daemon=True, name="xdaily").start()
