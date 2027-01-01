"""Проверка без сети: выдуманные монеты, правила как в PREREG_DECIDE.md"""
import math, sys, types
import numpy as np
sys.path.insert(0, "service"); import decide as D
DAY = 86400; T0 = (D.START//DAY+1)*DAY; r = np.random.default_rng(1); N = 200; BAD = []
def ck(n, x): print("ok " if x else "НЕТ", n); BAD.append(n) if not x else None
P = {}
for i in range(130):
    c = "BTC" if i == 0 else f"C{i}"; dr = .004 if i == 0 else r.normal(0, .004); v = .02 if i == 0 else r.uniform(.03, .08); P[c] = 100*np.exp(np.cumsum(r.normal(dr, v, 400)))
P["C5"][150:] = np.linspace(P["C5"][149], P["C5"][149]*3, 250)                            # ровный рост: должна быть в очереди
def js(u, tries=2, **q):
    c = q.get("contract", "")[:-5]; d0 = T0-200*DAY
    if u == "contracts": return [dict(name=k+"_USDT", status="trading", contract_type="") for k in P]+[dict(name="AAPL_USDT", status="trading", contract_type="stocks")]
    px = lambda t, k=c: float(P[k][min(399, int((t-d0)//DAY))]); now = NOW[0]
    if u == "tickers": L = [dict(contract=k+"_USDT", volume_24h_quote="9e7", last=str(px(now, k))) for k in P]; return [x for x in L if x["contract"] == q["contract"]] if "contract" in q else L
    if u == "candlesticks" and q["interval"] == "1d": a = []; t = int(now//DAY)*DAY; return [dict(t=x, o=str(px(x-DAY)), h=str(max(px(x-DAY), px(x))*1.005), l=str(min(px(x-DAY), px(x))*.995), c=str(px(x)), sum="2e7") for x in range(t-129*DAY, t+DAY, DAY) if x > d0]
    if u == "candlesticks": return [dict(t=x, o=str(px(x)), h=str(px(x)), l=str(px(x)), c=str(px(x))) for x in range(int(q["from"]), int(q["to"]), 3600)]
    if u == "funding_rate": return [dict(t=int(now//DAY)*DAY-28800*k, r="0.0001") for k in range(100)]
    if u == "contract_stats": return [dict(time=(int(now//DAY)-k)*DAY, long_taker_size=100+hash((c, k)) % 20, short_taker_size=100, open_interest=1000+hash((c, k, 1)) % 300, lsr_account=1+(hash((c, k, 2)) % 100)/100) for k in range(10)]
NOW = [T0+300]; D.js = js; Z = D.fresh(); W = []; D.write = lambda Z, log: W.extend(log)
import json
for d in range(70):
    for h in (300, 6*3600, 18*3600): NOW[0] = T0+d*DAY+h; D.step(Z, NOW[0]); Z = json.loads(json.dumps(Z))
M = Z["утро"]; ck("акций нет", all(g["c"] != "AAPL" for g in Z["тени"]+Z["тени_закрыты"])); ck("утро есть, монет > 100", M and M["монет"] > 100); en = [x for x in W if x["что"] == "вход"]; ck("были входы", len(en) > 3); ck("один вход в день", len({x["t"]//DAY for x in en}) == len(en)); ck("не больше пяти сделок", len(Z["открытые"]) <= 5)
ck("риск 1%: доля × отмена ≤ 1%", all(x["доля"]*3*x["m"] <= .0101 for x in en)); ck("стоп ниже входа на 3 размаха", all(abs(x["стоп"]/x["px"]-1+3*x["m"]) < 1e-3 for x in en)); ck("входы только вверх", all(x["s"] == 1 for x in en)); ck("без входов, когда биткоин слаб", all(x["вошли"] is False for x in W if x["что"] == "утро" and not x["биткоин"]["рост"]))
cl = [x for x in W if x["что"] == "решение"]; ck("сделки закрываются", len(cl) > 2); ck("ошибка около −1R", all(x["R"] > -2.5 for x in cl)); ck("промахи рождают вопросы", len(Z["вопросы"]) > 0 or all(x["R"] > 0 for x in cl)); ck("тени в обе стороны", {1, -1} <= {g["s"] for g in Z["тени"]+Z["тени_закрыты"]}); ck("веса в границах", all(0 <= v <= 2 for k, v in Z["веса"].items() if not k.endswith("±"))); ck("кривая счёта по дням", len(Z["дни"]) == 70)
a = Z["счета"]["решение"]; e = 100.
for x in cl: e *= 1+x["доля"]*x["итог"]
ck("счёт сходится с журналом", abs(e-a["$"]) < .01); ck("аналитик выключен", D.analyst() is None); ck("граф есть", len(M["лучший"]["график"]) == len(M["лучший"]["средняя"]) == 90 if M.get("лучший") else True); ck("прибор с нулём не меняет выбор", all(not x["изменил"] for x in M["приборы"] if x["вес"] == 0))
# доверие: прибор, который врёт, теряет вес; нулевой, который помогает, получает
Q = D.fresh(); rg = np.random.default_rng(2)
for k in range(240): u, v = rg.random(2); Q["тени_закрыты"].append(dict(s=1, t=T0+k*DAY//2, rk={"сила": u, "толпа": v, "фандинг": .5}, R=float(-3*u+1.5-4*(v-.5)+rg.normal(0, .5)), c="X"))
D.trust(Q); ck("врущий прибор теряет вес", Q["веса"]["сила"] < .5); ck("помощник из нуля получает вес", Q["веса"]["толпа"] > .4 and Q["веса"]["толпа±"] == 1)
g = dict(c="X", rk={"сила": .99, "толпа": .5}, конец=T0, R=-1); D.ask(Q, g); D.ask(Q, g); D.answer(Q); ck("вопрос один, промахов два", len(Q["вопросы"]) == 1 and Q["вопросы"][0]["промахов"] == 2); ck("тени ответили на вопрос", Q["вопросы"][0]["ответ"] in ("да, проверено", "похоже, да"))
import think; x = [dict(D.look(c, D.days(c, int(NOW[0]//DAY)*DAY), int(NOW[0]//DAY)*DAY), rk={}) for c in list(P)[:40]]; [D.more(y, int(NOW[0]//DAY)*DAY) for y in x]; L, t = think.dossier(x, M); ck("досье: 12 монет, имён нет", len(L) == 12 and not any(y["c"]+" " in t for y in L) and "BTC" not in t)
class Rq:
    status_code = 200
    def json(z): return {"content": [{"type": "text", "text": '{"монета": 2, "сторона": "вниз", "отмена": 2, "дней": 5, "почему": "a", "сломает": "b"}'}]}
import os; os.environ["ANTHROPIC_API_KEY"] = "test"; think.requests = types.SimpleNamespace(post=lambda *a, **k: Rq()); lg = []; think.decide(Z, x, [], [], M, NOW[0], lg); ck("аналитик ведёт свой счёт", len(Z["аналитика"]) == 1 and Z["счета"]["аналитик"]["$"] == 100 and Z["аналитика"][0]["стоп"] > Z["аналитика"][0]["px"]); n = Z["счета"]["решение"]["сделок"]
for d in range(8): NOW[0] += DAY; D.step(Z, NOW[0])
ck("аналитик вышел по сроку или стопу", Z["счета"]["аналитик"]["сделок"] == 1); print("\nсделок", len(cl), "счёт %.1f" % a["$"], "вопросов", len(Z["вопросы"]), "ОШИБКИ:" if BAD else "ВСЁ ХОРОШО", BAD); sys.exit(bool(BAD))
