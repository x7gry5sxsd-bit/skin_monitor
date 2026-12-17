# xchart.py — 📈 /chart (16.12): одна монета — график за 7 дней и ОДНА большая стрелка ядра xcore: ВВЕРХ, ВНИЗ или
#   «ПРЕИМУЩЕСТВА НЕТ». Рядом простыми словами: вероятность, срок, почему (какие модули голосуют) и как часто такие стрелки
#   сбывались раньше. Вверху — 5 монет с самыми уверенными стрелками. НИЧЕГО НЕ ТОРГУЕТ, только читает ядро и свечи xfree.
#
#   v1.2 (17.12, «да» владельца): опора стрелки — только «проверено» или голос, заработавший вес на своей проверке вперёд;
#   кандидат без своих закрытых сделок (например, тренд CoinGecko) стрелку не ставит.
#   Стрелка ставится, только если ядро действительно «знает» направление (иначе — «преимущества нет», без угадывания):
#     1) сумма голосов |S| ≥ XCO_SMIN (как для бумаги ядра) и есть сценарий (коридор цены);
#     2) в сторону стрелки голосует хотя бы один модуль с доказательством: «проверено», «кандидат» или «довод», который уже
#        заработал вес на своей проверке вперёд (≥ 60 случаев, ≥ 10 дней, t > 0). Одни непроверенные доводы — не стрелка;
#     3) против не голосует ни один проверенный модуль (если проверенные спорят — преимущества нет).
#   «Как часто сбывались»: бумажные сделки ядра той же стороны и той же силы (24 ч, после 0,4% издержек) — доля в плюсе и
#   доля, где сделка обогнала рынок. Меньше 20 сделок — пишу «истории мало», а вероятность беру из коридора монеты.
#   Страницы (?t=STATS_TOKEN или READ_TOKEN): /chart?c=BTC (HTML), /chart/brief (текст: 5 стрелок). XCH_ON=0 — выключить.
import os, sys, time, html, urllib.parse
from flask import request, Response
import mm_scanner as mm

VERSION = "xchart v1.2 · 17.12"
ON = os.environ.get("XCH_ON", "1") == "1"
MIN_HIST = 20
_NOLOCK = __import__("contextlib").nullcontext()
BUCKETS = ((0.5, 1.0, "средняя"), (1.0, 2.0, "сильная"), (2.0, 99.0, "очень сильная"))

def core():
    return sys.modules.get("xcore")

def ok():
    return request.args.get("t") == mm.STATS_TOKEN

def orig_token():
    """Ключ так, как его набрали в адресе (READ_TOKEN не подменяется на основной ключ в ссылках страницы)."""
    return (urllib.parse.parse_qs(request.environ.get("QUERY_STRING", "")).get("t") or [""])[0]

def bucket(s):
    a = abs(s)
    for lo, hi, nm in BUCKETS:
        if lo <= a < hi: return lo, hi, nm
    return None

def learned(X, code):
    s = X.vote_stat(code, 24)
    return bool(s and s["n"] >= 60 and s["дней"] >= 10 and s["t"] > 0)

def arrow(X, fc):
    """→ {dir: 1/−1/0, why_none, support: [голоса за], against: [голоса против]}."""
    S = fc.get("оценка") or 0.0; side = 1 if S > 0 else -1 if S < 0 else 0
    V = [v for v in fc.get("голоса") or [] if v.get("w", 0) > 0]
    sup = [v for v in V if v["dir"] == side and (v["st"] == "проверено" or learned(X, v["code"]))]   # (v1.2) кандидат — только с весом
    agn = [v for v in V if side and v["dir"] == -side]
    res = {"dir": 0, "S": S, "support": sup, "for": [v for v in V if v["dir"] == side], "against": agn}
    if not side or abs(S) < X.SMIN or not fc.get("сценарии"):
        res["why_none"] = (f"голоса почти уравновешены или слабые (сумма {S:+.2f}, нужно не меньше ±{X.SMIN:g})"
                           if fc.get("сценарии") or not side else "нет коридора цены — не на что ставить цель и стоп")
    elif not sup:
        res["why_none"] = ("в эту сторону голосуют только кандидаты и доводы без своих проверенных сделок — это не знание, а догадка")
    elif any(v["st"] == "проверено" for v in agn):
        res["why_none"] = "проверенные модули спорят между собой"
    else:
        res["dir"] = side
    return res

def history(X, side, S):
    """Как сбывались бумажные стрелки ядра той же стороны и силы (24 ч)."""
    b = bucket(S)
    if not b: return None
    xs = [p for p in X.L.get("done") or [] if p.get("kind") == "ядро" and p.get("итог") is not None
          and p["side"] == side and b[0] <= abs(p.get("S") or 0) < b[1]]
    ex = [p["сверх"] for p in xs if p.get("сверх") is not None]
    return {"сила": b[2], "n": len(xs), "в_плюсе_%": round(100 * sum(p["итог"] > 0 for p in xs) / len(xs)) if xs else None,
            "ср_%": round(100 * sum(p["итог"] for p in xs) / len(xs), 2) if xs else None,
            "обогнали_рынок_%": round(100 * sum(x > 0 for x in ex) / len(ex)) if ex else None, "n_рынок": len(ex)}

def ranked(X, n=5):
    F = X.L.get("view") or {}
    out = []
    for fc in F.values():
        a = arrow(X, fc)
        if a["dir"]: out.append((abs(a["S"]), fc, a))
    return [(fc, a) for _, fc, a in sorted(out, key=lambda x: -x[0])[:n]]

def word(d):
    return {1: "ВВЕРХ", -1: "ВНИЗ", 0: "ПРЕИМУЩЕСТВА НЕТ"}[d]

BASE_UP, BASE_DN = 0.132, 0.104            # климатология касания +10% / −10% за 24 ч (журнал, блок F)

def move_line(coin):
    """(v1.1) «Где ход» — надёжная часть модели xfree: вероятность касания ±10% за 24 ч против обычной. Направление — не отсюда."""
    r = next((x for x in (getattr(sys.modules.get("xfree"), "L", {}) or {}).get("last") or [] if x.get("coin") == coin), None)
    if not r: return None
    up, dn = float(r.get("up") or 0), float(r.get("dn") or 0)
    k = max(up / BASE_UP, dn / BASE_DN)
    if k < 1.5: return f"Сильного хода модель не ждёт: касание +10% за сутки {up:.0%}, −10% {dn:.0%} (обычно {BASE_UP:.0%} / {BASE_DN:.0%})."
    return (f"⚡ Сильный ход вероятнее обычного в {k:.1f} раза: касание +10% за сутки {up:.0%}, −10% {dn:.0%} "
            f"(обычно {BASE_UP:.0%} / {BASE_DN:.0%}). Это модель «где» — она проверена. «Куда» она не знает: "
            "разница вверх/вниз у неё почти случайна, поэтому направление беру только из причины хода.")

def explain(X, fc, a):
    """Простые слова: вероятность, срок, почему, как сбывались. → (заголовок, [строки])."""
    lines = []
    ml = move_line(fc["coin"])
    if not a["dir"]:
        lines.append(f"Ядро не знает, куда пойдёт цена: {a['why_none']}. Не угадываю.")
        if ml: lines.append(ml)
        if a["for"] or a["against"]:
            lines.append("Что сейчас говорят модули (для сведения): " + "; ".join(v["why"] for v in (a["for"] + a["against"])[:5]))
        return lines
    sc = fc["сценарии"]["А"]; h = history(X, a["dir"], a["S"])
    p_cor = sc.get("P_направления_24ч")
    if h and h["n"] >= MIN_HIST:
        lines.append(f"Вероятность: в похожих случаях раньше ({h['n']} бумажных сделок ядра, {h['сила']} стрелка) цена через 24 ч "
                     f"ушла в нашу сторону с плюсом после издержек в {h['в_плюсе_%']}% случаев, в среднем {h['ср_%']:+.2f}%"
                     + (f"; рынок обогнали в {h['обогнали_рынок_%']}% из {h['n_рынок']}" if h["n_рынок"] else "") + ".")
    else:
        lines.append(f"Вероятность: своей истории у таких стрелок пока мало ({h['n'] if h else 0} из {MIN_HIST} сделок) — честной цифры нет. "
                     + (f"По коридору монеты ход больше 2% в эту сторону за 24 ч бывает в {p_cor:.0%} случаев — это фон, а не заслуга ядра."
                        if p_cor is not None else ""))
    lines.append(f"Срок: 24 часа. План: цель {a['dir'] * sc['цель_%']:+.1f}% ({sc['цель']:.6g}), выход при ходе против на {sc['стоп_%']:.1f}% "
                 f"({sc['стоп']:.6g}).")
    st_name = {"проверено": "проверен на истории", "кандидат": "кандидат, копит проверку", "довод": "довод"}
    why = [f"{v['why']} — {st_name.get(v['st'], v['st'])}" + (", заработал вес на проверке" if v["st"] == "довод" and learned(X, v["code"]) else "")
           for v in sorted(a["for"], key=lambda v: -v["w"] * v["s"])[:5]]
    lines.append("Почему: " + "; ".join(why) + ".")
    if a["against"]:
        lines.append("Против: " + "; ".join(v["why"] for v in a["against"][:3]) + ".")
    if ml: lines.append(ml)
    lines.append("Ядро пока на бумаге: его стрелки ещё не доказаны, это прогноз, а не сигнал к сделке. Решение о деньгах — ваше.")
    return lines

# ───────────── график (SVG без внешних библиотек) ─────────────
def svg(d, fc, a):
    W, H, PL, PR, PT, PB = 900, 340, 64, 120, 16, 34
    n = min(168, len(d["t"]))
    if n < 2: return "<p>Свечей пока нет.</p>"
    t, c, hi, lo = list(d["t"])[-n:], list(d["c"])[-n:], list(d["h"])[-n:], list(d["l"])[-n:]
    ys = hi + lo
    sc = (fc.get("сценарии") or {}).get("А") if a["dir"] else None
    if sc: ys += [sc["цель"], sc["стоп"]]
    y0, y1 = min(ys), max(ys); pad = (y1 - y0) * 0.06 or y1 * 0.01; y0 -= pad; y1 += pad
    X = lambda i: PL + (W - PL - PR) * i / (n - 1)
    Y = lambda v: PT + (H - PT - PB) * (1 - (v - y0) / (y1 - y0))
    g = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="график цены за 7 дней">']
    for k in range(5):
        v = y0 + (y1 - y0) * k / 4
        g.append(f'<line x1="{PL}" x2="{W - PR}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>'
                 f'<text x="{PL - 6}" y="{Y(v) + 4:.1f}" class="ax" text-anchor="end">{v:.5g}</text>')
    for i in range(n):
        if (t[i] + 3 * 3600) % 86400 == 0:
            g.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{PT}" y2="{H - PB}" class="grid"/>'
                     f'<text x="{X(i):.1f}" y="{H - 12}" class="ax" text-anchor="middle">{time.strftime("%d.%m", time.gmtime(t[i] + 3 * 3600))}</text>')
    band = " ".join(f"{X(i):.1f},{Y(hi[i]):.1f}" for i in range(n)) + " " + " ".join(f"{X(i):.1f},{Y(lo[i]):.1f}" for i in reversed(range(n)))
    g.append(f'<polygon points="{band}" class="band"/>')
    g.append('<polyline fill="none" class="line" points="' + " ".join(f"{X(i):.1f},{Y(c[i]):.1f}" for i in range(n)) + '"/>')
    xe, ye = X(n - 1), Y(c[-1])
    g.append(f'<circle cx="{xe:.1f}" cy="{ye:.1f}" r="4" class="dot"/>')
    if sc:
        cls = "up" if a["dir"] > 0 else "dn"
        for v, nm, k in ((sc["цель"], "цель", cls), (sc["стоп"], "выход", "stop")):
            above = v > c[-1]
            g.append(f'<line x1="{xe:.1f}" x2="{W - 8}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{k}" stroke-dasharray="5 4"/>'
                     f'<text x="{W - 8}" y="{Y(v) + (-5 if above else 14):.1f}" class="ax" text-anchor="end">{nm} {v:.5g}</text>')
        g.append(f'<line x1="{xe + 6:.1f}" y1="{ye:.1f}" x2="{W - PR + 40:.1f}" y2="{Y(sc["цель"]):.1f}" class="{cls}" '
                 f'stroke-width="4" marker-end="url(#ah)"/>')
        g.insert(1, f'<defs><marker id="ah" markerUnits="userSpaceOnUse" markerWidth="16" markerHeight="16" refX="8" refY="8" '
                    f'orient="auto"><path d="M0,0 L16,8 L0,16 z" class="{cls}f"/></marker></defs>')
    g.append(f'<text x="{W - PR + 10}" y="{PT + 12}" class="ax">+24 ч</text>')
    g.append("</svg>")
    return "".join(g)

CSS = """body{font:15px/1.45 -apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#fafaf8;color:#1d1d1f}
main{max-width:960px;margin:0 auto;padding:16px}h1{font-size:20px;margin:4px 0 12px}
.top{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}.chip{padding:6px 10px;border-radius:8px;background:#fff;border:1px solid #ddd;
text-decoration:none;color:inherit}.chip b{margin-left:4px}.cu{color:#0a7d38}.cd{color:#b3261e}.cn{color:#666}
form{margin:8px 0 14px}input{font:inherit;padding:6px 8px;border:1px solid #ccc;border-radius:6px;width:140px}
button{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid #888;background:#fff}
.card{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:14px 16px;margin-bottom:14px}
.big{font-size:44px;font-weight:700;line-height:1.1}.big small{font-size:16px;font-weight:400;color:#666;display:block}
.grid{stroke:#eee}.ax{font-size:11px;fill:#777}.band{fill:#e9eef7}.line{stroke:#2c4f9e;stroke-width:1.6}.dot{fill:#2c4f9e}
.up{stroke:#0a7d38}.dn{stroke:#b3261e}.stop{stroke:#999}.upf{fill:#0a7d38}.dnf{fill:#b3261e}
ul{padding-left:18px;margin:6px 0}li{margin:4px 0}.muted{color:#777;font-size:13px}"""

def page(coin):
    X = core(); tok = html.escape(orig_token())
    esc = html.escape
    q = lambda c: f"?c={urllib.parse.quote(c)}&t={urllib.parse.quote(orig_token())}"
    head = (f"<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Стрелка ядра — {esc(coin)}</title><style>{CSS}</style><main>")
    if not X or not X.L.get("view"):
        return head + "<h1>Стрелка ядра</h1><p>Ядро ещё считает первый прогноз после перезапуска (до ~25 мин после начала часа). Обновите позже.</p></main>"
    with X.LOCK:
        F = dict(X.L.get("view") or {}); top = ranked(X, 5)
        fc = F.get(coin); a = arrow(X, fc) if fc else None
        lines = explain(X, fc, a) if fc else None
        tr = X.lt(X.L.get("t_run") or 0)
    d = (getattr(sys.modules.get("xfree"), "CACHE", {}) or {}).get(coin)
    out = [head, f"<h1>📈 Стрелка ядра · расчёт {tr} (Мск)</h1>", "<div class=top>"]
    if top:
        for f, aa in top:
            cl = "cu" if aa["dir"] > 0 else "cd"
            out.append(f"<a class=chip href='{q(f['coin'])}'>{esc(f['coin'])}<b class={cl}>{'⬆' if aa['dir'] > 0 else '⬇'}</b> "
                       f"<span class=muted>{aa['S']:+.1f}</span></a>")
    else:
        out.append("<span class=muted>Сейчас ни по одной монете ядро не знает направления — уверенных стрелок нет.</span>")
    out.append("</div>")
    opts = "".join(f"<option value='{esc(c)}'>" for c in sorted(F))
    out.append(f"<form><input name=c list=cs value='{esc(coin)}' autocomplete=off><datalist id=cs>{opts}</datalist>"
               f"<input type=hidden name=t value='{tok}'> <button>Показать</button> <span class=muted>монет в расчёте: {len(F)}</span></form>")
    if not fc:
        out.append(f"<div class=card><div class='big cn'>НЕТ ПРОГНОЗА<small>{esc(coin)} нет в расчёте ядра "
                   "(нет перпа на Gate или оборот меньше $0,3 млн в сутки).</small></div></div></main>")
        return "".join(out)
    cl = {1: "cu", -1: "cd", 0: "cn"}[a["dir"]]; sym = {1: "⬆", -1: "⬇", 0: "⟷"}[a["dir"]]
    out.append(f"<div class=card><div class='big {cl}'>{sym} {esc(coin)}: {word(a['dir'])}"
               f"<small>цена {fc['цена']:.6g} · сумма голосов {a['S']:+.2f}</small></div></div>")
    out.append(f"<div class=card>{svg(d, fc, a) if d else '<p>Свечей монеты нет в кеше.</p>'}"
               "<div class=muted>Синяя линия — цена закрытия часа за 7 дней, полоса — максимум и минимум часа. "
               "Справа — план на 24 ч: цель и уровень выхода, если стрелка есть.</div></div>")
    out.append("<div class=card><ul>" + "".join(f"<li>{esc(x)}</li>" for x in lines) + "</ul></div>")
    out.append(f"<p class=muted>{VERSION}. Стрелка — только если в её сторону голосует хотя бы один проверенный модуль или кандидат "
               "и сумма голосов достаточно сильная; иначе «преимущества нет». Ничего не торгует.</p></main>")
    return "".join(out)

def brief():
    X = core()
    if not X or not X.L.get("view"): return f"{VERSION}: ядро ещё не посчитало прогноз"
    with X.LOCK:
        top = ranked(X, 5); F = X.L.get("view") or {}
        n_arrow = sum(1 for fc in F.values() if arrow(X, fc)["dir"])
        t = f"📈 {VERSION}. Стрелки есть у {n_arrow} из {len(F)} монет, по остальным ядро не знает направления.\n"
        for fc, a in top:
            h = history(X, a["dir"], a["S"])
            sup = ", ".join(sorted({v["code"] for v in a["support"]}))
            t += (f"  {fc['coin']} {word(a['dir'])} {a['S']:+.2f} — опора: {sup}; "
                  + (f"раньше такие сбывались {h['в_плюсе_%']}% (n {h['n']})" if h and h["n"] >= MIN_HIST else
                     f"истории мало (n {h['n'] if h else 0})") + "\n")
        return t.rstrip() if top else t + "  уверенных стрелок сейчас нет"

@mm.app.route("/chart")
def chart_page():
    if not ok(): return "forbidden", 403
    if not ON: return "выключено (XCH_ON=0)"
    X = core()
    coin = (request.args.get("c") or "").upper().strip()
    if not coin:
        with (X.LOCK if X else _NOLOCK):
            top = ranked(X, 1) if X and X.L.get("view") else []
        coin = top[0][0]["coin"] if top else "BTC"
    return Response(page(coin), mimetype="text/html")

@mm.app.route("/chart/brief")
def chart_brief():
    if not ok(): return "forbidden", 403
    if not ON: return "выключено (XCH_ON=0)"
    return Response(brief(), mimetype="text/plain")
