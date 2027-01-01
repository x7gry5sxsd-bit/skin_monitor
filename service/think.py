"""ДУМАЮЩИЙ АНАЛИТИК: место под ключ API. Выключен. Включает только владелец: секрет ANTHROPIC_API_KEY и переменная DECIDE_AI=1.
Раз в день читает досье рынка и 12 монет, выбирает одну монету, сторону, отмену и срок. Ведёт СВОЙ бумажный счёт и на решение машины не влияет.
Цена при одном решении в день: Opus 5.6 около 4–8 $ в месяц, Sonnet 5.6 около 2–4 $. На экзамене прошлого соперников не победил (docs/DECIDE.md)."""
import json, math, os, re, requests
import numpy as np
ASK = """Ты управляешь одним бумажным счётом. Ниже рынок и монеты без имён. Думай от большого к малому: какой сегодня рынок, куда идут деньги, кто сидит в каждой монете и что ему придётся делать. Для выбранной монеты запиши две истории, вверх и вниз, и факт, который сломает твою. Рядом спорят психолог толпы, трейдер, управляющий фондом и адвокат дьявола, решаешь ты один. Можно не входить. Ошибка должна быть маленькой, выигрыш большим.
Ответь только JSON: {"монета": номер или 0, "сторона": "вверх" или "вниз", "отмена": 1..4 дневных размаха, "дней": 1..30, "почему": "две короткие фразы", "сломает": "один факт"}"""
def dossier(P, M):
    r = np.random.default_rng(M["день"]//86400); o = sorted((x for x in P if x["c"] != "BTC"), key=lambda x: -x["r30"]); g = lambda v: v if isinstance(v, float) and np.isfinite(v) else -9
    L = o[:3]+o[-2:]+sorted(o, key=lambda x: -g(x.get("o1")))[:2]+sorted(o, key=lambda x: -g(x.get("f7")))[:1]+sorted(o, key=lambda x: g(x.get("f7")))[:1]; L = list({x["c"]: x for x in L+[o[i] for i in r.permutation(len(o))[:6]]}.values())[:12]; L = [L[i] for i in r.permutation(len(L))]; p = lambda v, d=0: "нет" if v is None or not np.isfinite(v) else f"{100*v:+.{d}f}%"
    T = [f"Рынок: биткоин к средней за 50 дней {p(M['биткоин']['px']/M['биткоин']['sma']-1)}, выше своей средней {100*M['выше_средней']:.0f}% из {M['монет']} монет, новых максимумов {M['вверх']}, новых минимумов {M['вниз']}."]
    for i, x in enumerate(L, 1): c = x["A"][:, 4]; T.append(f"{i}. ход за 1/3/7/30 дней {p(c[-1]/c[-2]-1)} {p(c[-1]/c[-4]-1)} {p(c[-1]/c[-8]-1)} {p(c[-1]/c[-31]-1)}; от максимума 50 дней {p(c[-1]/x['A'][-50:, 2].max()-1)}; дневной размах {p(x['s'], 1)}; открытые позиции за день и неделю {p(x.get('o1'))} {p(x.get('o7'))}; толпа лонг/шорт {x.get('ls') or 0:.2f}, сдвиг за 3 дня {p(x.get('l3'))}; фандинг за неделю {p(x.get('f7'), 2)}; покупки по рынку {100*(x.get('tb') or .5):.0f}%; путь за 10 дней {' '.join(p(c[-k]/c[-1]-1) for k in range(10, 1, -1))}")
    return L, "\n".join(T)
def decide(Z, P, U, N, M, now, log):
    import decide as D
    L, text = dossier(P, M); r = requests.post("https://api.anthropic.com/v1/messages", timeout=300, headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}, json={"model": os.environ.get("DECIDE_MODEL", "claude-opus-5-6"), "max_tokens": 6000, "system": ASK, "messages": [{"role": "user", "content": text}]})
    if r.status_code != 200: D.NOTE["аналитик"] = f"ответ {r.status_code}"; return
    a = json.loads(re.search(r"\{.*\}", "".join(b.get("text", "") for b in r.json()["content"]), re.S)[0]); Z["счета"].setdefault("аналитик", {"$": 100., "сделок": 0, "плюс": 0, "R": 0., "пик": 100., "просадка": 0.}); Z.setdefault("аналитика", []); n = int(a.get("монета") or 0)
    if 1 <= n <= len(L) and len(Z["аналитика"]) < D.SLOTS:
        x = L[n-1]; s = 1 if a["сторона"] == "вверх" else -1; k = float(np.clip(float(a["отмена"]), 1, 4)); g = D.openg(x, s, now, x["px"], M["день"]); g.update(k=k, стоп=g["px"]*(1-s*k*x["s"]), доля=round(min(D.CAP, D.RISK/(k*x["s"])), 4), до=int(now+86400*float(np.clip(float(a["дней"]), 1, 30))), почему=[str(a["почему"])[:300]], сломает=str(a["сломает"])[:200]); Z["аналитика"].append(g); log.append(dict(что="аналитик вошёл", **g))
