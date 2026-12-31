# xcalm.py — 🎣 ТИХИЙ СКАЛЬП, страница (31.12.2026). Бумага: запись идёт на GitHub (ветка claude/calm-live), сервер только показывает. НИЧЕГО НЕ ТОРГУЕТ, заявок не ставит.
#   Сети стоят в тихую погоду и снимаются перед бурей. Заявка исполняется, только если сделка прошла хуже её цены или до неё дошла очередь; задержка 0,3 с; комиссия обычного счёта; остаток закрывается по рынку.
#   Рядом всегда та же сеть без прогноза бури: видно, помогает ли зрение. Правила: PREREG_CALM.md в той ветке. Страницы: /calm, /calm/brief, /calm/log. Выключатель XCALM_ON=0.
import html, logging, os, threading, time
from flask import request, jsonify
import mm_scanner as mm
import xsay

log = logging.getLogger("xcalm")
VERSION = "xcalm v1.0 · 31.12"
ON = os.environ.get("XCALM_ON", "1") == "1"
BR, FILE = "claude/calm-state", "calm.json"
L, LOCK = {}, threading.RLock()

def lt(t, f="%d.%m %H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))
def esc(x): return html.escape(str(x), quote=True)
def n_(v, d=2): return "—" if v is None else f"{v:+.{d}f}".replace(".", ",").replace("-", "−")
def usd(v, d=2): return "—" if v is None else f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.{d}f} $".replace(".", ",")
def pct(bp, d=3): return "—" if bp is None else f"{bp / 100:+.{d}f}%".replace(".", ",").replace("-", "−")
def ok(): return request.args.get("t") == mm.STATS_TOKEN

def step(d=None):
    if d is None: h, d = xsay.fresh(BR, FILE, L.get("sha")); L["sha"] = h
    if not d:
        if not L.get("d"): L["err"] = "запись не прочитал"
        return False
    with LOCK: L["d"] = d; L.pop("err", None)
    return True

def loop():
    time.sleep(75)
    while True:
        try: step()
        except Exception as e: L["err"] = type(e).__name__; log.exception("xcalm")
        time.sleep(30)

def status(now):
    d = L.get("d")
    if not d: return "Запись ещё не прочитана." + (f" {L['err']}." if L.get("err") else "")
    a = (now - d["t"]) / 60; return f"Запись {lt(d['t'])} Мск, монет {d['монет']}, заявка {d['заявка']:.0f} $." + (f" ⚠️ Запись молчит {a:.0f} минут." if a > 10 else "")

def per(a): return 1e4 * a["итог"] / a["$"] if a.get("$") else None                    # остаток на сделку, сотые доли процента
def line(s):
    a = s["всего"]
    if not a["n"]: return "сделок ещё не было"
    D = [x["итог"] for x in s["дни"].values()]; return f"сделок {a['n']}, осталось {usd(a['итог'])} ({pct(per(a))} на сделку), самая большая потеря {usd(a.get('худшая_$', 0))} ({a['худ_монета']}), дней в плюсе {sum(x > 0 for x in D)} из {len(D)}"

def brief():
    if not ON: return "выключен (XCALM_ON=0)"
    d = L.get("d") or {}; return "\n".join([f"🎣 ТИХИЙ СКАЛЬП, бумага · {VERSION}", status(time.time())] + [f"{s['имя']}: {line(s)}" for s in (d.get("сети") or {}).values()])

CSS = "<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px}h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}.c{border:1px solid #8886;border-radius:12px;padding:12px 16px;margin:10px 0}.b{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.b b{display:block;font-size:22px}.m{opacity:.75;font-size:15px}.s{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #8884;font-size:15px;white-space:nowrap}</style>"
def tab(h, R): return "<div class=s><table><tr>" + "".join(f"<th>{esc(x)}" for x in h) + "</tr>" + "".join("<tr>" + "".join(f"<td>{esc(x)}" for x in r) + "</tr>" for r in R) + "</table></div>"
def big(s):
    a = s["всего"]; D = [x["итог"] for x in s["дни"].values()]; q = [("Сделок", a["n"]), ("Осталось после издержек", usd(a["итог"])), ("На сделку", pct(per(a))), ("Самая большая потеря", usd(a.get("худшая_$", 0))), ("Дней в плюсе", f"{sum(x > 0 for x in D)} из {len(D)}"), ("Сейчас на руках", f"{s['ждёт_выхода']} шт., {usd(s['на_руках'])}")]
    return "<div class=b>" + "".join(f"<div class=m>{esc(k)}<b>{esc(v)}</b></div>" for k, v in q) + "</div>"

@mm.app.route("/calm")
def calm_page():
    if not ok(): return "forbidden", 403
    now = time.time()
    with LOCK:
        d = L.get("d") or {}; b = "<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Тихий скальп</title>" + CSS + f"<h1>Тихий скальп, бумага</h1><div class=m>{esc(status(now))} Настоящих заявок нет.</div>"
        S = list((d.get("сети") or {}).values())
        if S:
            b += f"<div class=c><b>{esc(S[0]['имя'])}</b>{big(S[0])}</div><p class=m>Заявка исполнилась, только если сделка прошла хуже её цены или до неё дошла очередь. Задержка 0,3 секунды. Комиссия 0,02% лимитная и 0,05% рыночная, фандинг и остатки, закрытые в убыток, внутри. </p>"
            ro = d.get("метроном") or {}; q = [f"{k}: {100 * v['середина']:.0f}% сделок" + (f", больше трети на {len(v['больше_трети'])} рынках ({', '.join(v['больше_трети'][:8])})" if v["больше_трети"] else "") for k, v in ro.items()]
            if q: b += f"<div class=c><b>Робот-метроном {'вернулся' if any(v['середина'] > .3 for v in ro.values()) else 'местами работает' if any(v['больше_трети'] for v in ro.values()) else 'не работает'}</b><br>{esc('; '.join(q))}.<div class=m>На истории эти сети зарабатывали только при нём: сделка ровно каждые 2 секунды, с середины июля по ноябрь 2026. Без него минус. До 9% — случайные совпадения.</div></div>"
            b += "<h2>Все сети рядом</h2><p class=m>Одно и то же время, разные правила. «Меня перебивают» — самая строгая: робот тут же встаёт передо мной.</p>" + tab(("Сеть", "Сделок", "Осталось", "На сделку", "В плюсе", "Закрыто по рынку", "Худшая сделка"), [(s["имя"], s["всего"]["n"], usd(s["всего"]["итог"]), pct(per(s["всего"])), f"{100 * s['всего']['плюс'] / max(s['всего']['n'], 1):.0f}%", f"{100 * s['всего']['рынком'] / max(s['всего']['n'], 1):.0f}%", f"{pct(s['всего']['худшая'], 2)} {s['всего']['худ_монета']}") for s in S])
            days = sorted({x for s in S for x in s["дни"]}, reverse=True)[:40]; b += "<h2>Счёт по дням, Мск</h2>" + tab(("День", *[s["имя"] for s in S]), [(f"{x[8:]}.{x[5:7]}", *[f"{usd(s['дни'][x]['итог'])} ({s['дни'][x]['n']})" if x in s["дни"] else "—" for s in S]) for x in days])
            b += f"<h2>Монеты, {esc(S[0]['имя'])}</h2>" + tab(("Монета", "Сделок", "Осталось", "На сделку"), [(c, n, usd(p, 3), pct(1e4 * p / v if v else None)) for c, n, p, v in S[0]["монеты"][:30]])
            w = lambda k: tab(("Монета", "Жду размах за 5 минут", "Обычно", "Ширина стакана"), [(c, pct(a, 2).lstrip("+"), pct(o, 2).lstrip("+"), pct(q, 2).lstrip("+") if q is not None else "—") for c, a, o, q in d.get(k) or []]); b += "<h2>Погода</h2><p class=m>Самые тихие против своего обычного.</p>" + w("тихо") + "<p class=m>Самые бурные.</p>" + w("бурно")
            nm = {k: s["имя"] for k, s in (d.get("сети") or {}).items()}; b += "<h2>Последние сделки</h2>" + tab(("Закрыта, Мск", "Сеть", "Монета", "Что", "Вход", "Выход", "Итог", "Держал", "Как вышел"), [(lt(g["T"], "%d.%m %H:%M:%S"), nm.get(g["k"], g["k"]), g["c"], "купил, продал" if g["s"] > 0 else "продал, откупил", xsay.num(g["вход"]), xsay.num(g["выход"]), pct(g["бп"]), f"{g['T'] - g['t']} с", "по рынку" if g["рынком"] else "лимитом") for g in d.get("последние") or []])
            if d.get("сбои"): b += f"<p class=m>Сбои за эту часть записи: {esc(', '.join(f'{k} — {v}' for k, v in d['сбои'].items()))}.</p>"
    return b

@mm.app.route("/calm/brief")
def calm_brief():
    if not ok(): return "forbidden", 403
    return "<pre style='font:15px/1.5 system-ui;white-space:pre-wrap'>" + esc(brief()) + "</pre>"

@mm.app.route("/calm/log")
def calm_log():
    if not ok(): return "forbidden", 403
    with LOCK: return jsonify({"версия": VERSION, "ошибка": L.get("err"), "запись": L.get("d")})

if ON: threading.Thread(target=loop, daemon=True, name="xcalm").start()
