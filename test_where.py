"""Тесты мозга «Куда» без сети: паспорт против расчёта руками, ситуации до исхода, пробуждение и пауза, вход через секунду, тейк/стоп/срок, соперники, паспорта, экзамен, вопрос ночи, запись."""
import math, os, sys, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "service")); import numpy as np, where as W
T = 1798848000.; NOW = [T]; W.time.time = lambda: NOW[0]; W.js = lambda *a, **k: None; rg = np.random.default_rng(1); N = ["BTC", "ETH"]+[f"C{i}" for i in range(40)]; F = W.Feed(N, {c: 1. for c in N}); B = W.Brain(); P = {c: 100. for c in N}; OI = {c: 1e6 for c in N}
for c in N: F.mb[c] = W.collections.OrderedDict((int(T)-60*k, (100*math.exp(.0005*((k*7) % 5-2)),)*1+(100.2, 99.8, 5e4)) for k in range(1500, 0, -1)); F.h7[c] = [(int(T)-3600*k, 103., 97.) for k in range(168, 0, -1)]; F.st[c] = {int(T)-300*k: (1e6, 1.5, 1.1) for k in range(300, 0, -1)}
def sec(n=1, buy=.5, vol=1000.):
    for _ in range(n):
        NOW[0] += 1
        for c in N:
            F.ticker({"contract": c+"_USDT", "index_price": P[c], "total_size": OI[c], "funding_rate": ".0001", "volume_24h_quote": "5e6"}); F.trade(c, buy*vol/P[c], P[c], NOW[0]-.1, 0); F.trade(c, -(1-buy)*vol/P[c], P[c], NOW[0]-.1, 0); F.quote(c, P[c]*.9999, P[c]*1.0001, 1e3*NOW[0]-200)
        F.tick()
sec(300); P["C3"] *= 1.03; sec(3); assert not F.fire; P["C3"] /= 1.03; sec(117); assert not F.fire
# взлёт одной монеты на закрытии шортов
for k in range(20): P["C5"] *= 1.001; OI["C5"] *= .999; sec(1, .6, 9000.)
assert len(F.fire) == 1, F.fire; i, r, ms, seen = F.fire.pop(); assert N[i] == "C5" and .015 <= r < .02; x = W.wake(F, B, i, r, ms, seen, NOW[0]); V = x["V"]
assert x["ситуация"] == 1 and "шорты" in x["кто"] and abs(V["ход5"]-(math.log(P["C5"]/100))) < 2e-4 and abs(V["поз5"]-math.log(OI["C5"]/1e6)) < 3e-4, V; assert .5 < V["покупки5"] < .6 and abs(V["рынок5"]) < .001 and V["оборот5"] > 0 and abs(V["лонги/шорты"]-math.log(1.5)) < 1e-3 and abs(V["верх7"]-math.log(103/P["C5"])) < 2e-3; assert 0 <= x["мс"] < 9000, x["мс"]; B.lat.clear()
assert abs(V["оборот5"]-math.log((20*9000+280*1000)/(5e4*60/12+1))) < .05 and V["покупки60до"] is None and V["крупность"] is None, (V["оборот5"], V["покупки60до"])                              # часа сделок ещё не слышал: оборот беру из минут биржи, остальное честно пусто
# та же монета молчит 15 минут
P["C5"] *= 1.02; sec(3); assert not F.fire
# ситуации
S = lambda d, **k: W.situation({**dict.fromkeys(("ход5", "рынок5", "поз5", "покупки5", "оборот5"), None), "ход5": .02*d, "рынок5": 0., "поз5": 0., "покупки5": .5+.1*d, "оборот5": 2., **k}, d); assert [S(1, рынок5=.01), S(1, поз5=-.01), S(-1, поз5=-.01), S(1, покупки5=.45), S(-1, покупки5=.55), S(1, оборот5=.5), S(1), S(-1), S(1, поз5=None)] == [0, 1, 2, 3, 4, 5, 6, 7, 6]
# голос говорит, вход через секунду по цене покупателя, исход, соперники
k0 = "шорты сгорели"; v = W.VO["голоса"][k0]; v["c"] = .01; v["b"] = -9.; v["тейк"], v["стоп"] = .05, .1; s, p, k, loud = W.decide(V, 1, 1, "C5", B); assert (s, k, p) == (-1, k0, v["верно"]); assert W.decide(V, 6, 1, "C5", B)[0] == 0
def go(c): i = F.i[c]; P[c] *= 1.02; sec(1, .6, 9000.); F.fire.clear(); OI[c] *= .98; sec(1, .6, 9000.); return W.wake(F, B, i, .02, 1e3*NOW[0]-200, NOW[0], NOW[0])
x = go("C7"); assert x["s"] == -1 and len(B.T) == 1, (x["ситуация"], x["s"]); W.follow(F, B, NOW[0]+.5); assert "px" not in B.T[0]; sec(2); W.follow(F, B, NOW[0]); g = B.T[0]; assert abs(g["px"]-P["C7"]*.9999) < 1e-6 and g["случ"][0] != "C7" and g["тейк"] < g["px"] < g["стоп"]; y = go("C7"); assert y["s"] == 0                                                   # одна монета — одна сделка
P["C7"] *= .93/1.02; sec(1); F.fire.clear(); W.follow(F, B, NOW[0]); assert not B.T and B.done[-1]["почему"] == "тейк" and abs(B.done[-1]["итог"]-(.05-.004)) < 1e-4 and B.done[-1]["верно"] == 1 and B.acc["мозг"] > 100 > B.acc["обратная"]
go("C9"); sec(2); W.follow(F, B, NOW[0]); P["C9"] *= 1.15; OI["C9"] *= 1.2; sec(1); F.fire.clear(); W.follow(F, B, NOW[0]); g = B.done[-1]; assert g["почему"] == "стоп" and g["итог"] < -.14 and "сломалась" in g and g["верно"] == 0          # стоп по цене, которая есть
go("C11"); sec(2); W.follow(F, B, NOW[0]); g = B.T[0]; T_ = g["T"]; W.follow(F, B, T_+1); W.follow(F, B, T_+7); assert B.done[-1]["почему"] == "срок" and B.done[-1]["случайная"] is not None
# вверх после общего падения: только крупные и только от порога
U = {**V, "ход5": -.02, "рынок5": -.02}; assert W.decide(U, 0, -1, "ETH", B)[:1] == (1,) and W.decide(U, 0, -1, "C3", B)[0] == 0 and W.decide({**U, "рынок5": -.01}, 0, -1, "ETH", B)[0] == 0
# паспорта, счёт, запись
n = len(B.P); assert n >= 5; t0 = B.P[0]["t"]; sec(950); F.fire.clear(); W.settle(F, B, NOW[0]); assert B.P[0]["r5"] is not None and B.P[0]["r15"] is not None and "r60" not in B.P[0]; o = W.view(F, B, NOW[0]); s = W.json.dumps(o, ensure_ascii=False, default=float); assert "NaN" not in s and o["ситуации"] and o["задержка"]["медиана"] < 400 and o["экзамен"][k0]["четвертей"] >= 1 and not o["экзамен"][k0]["доказан"], s[:400]
# экзамен и честный шанс
B.done.clear(); [B.done.append(dict(голос=k0, t=int(T)+900*3*i, t2=int(T)+900*3*i+60, верно=int(i % 10 < 7), p=.62, итог=.02 if i % 10 < 7 else -.02, случайная=-.004)) for i in range(240)]; e = W.exam(B)[k0]; assert e["четвертей"] == 240 and e["суток"] == 8 and e["доказан"], e; assert .65 < B.chance(k0) < .69; B.done.clear()
# ночь: вопрос рождается из разницы и проверяется только на новых бурях
B.P.clear(); mk = lambda i, t: dict(id=str(i), c="C1", t=int(t), d=1, ситуация=6, s=0, x0=0., V={"покупки5": .6 if i % 2 else .8, "поз5": .01*(i % 3)}, r5=.01, r15=.01 if i % 2 else -.01, r60=.01, кто="", ход=.02, p=None, голос=None, мс=200); [B.pas.append(mk(i, T+900*i)) for i in range(90)]; B.day = int(T)//86400-5; L = W.night(B, T+900*90+86400-((T+900*90) % 86400)+700); assert L and B.q[-1]["признак"] == "покупки5" and B.q[-1]["вверх_если"] == "меньше" and L["главная"], (L, B.q); t1 = B.q[-1]["t"]; assert W.answers(B)[0]["четвертей"] == 0; [B.pas.append(mk(i, t1+900*(i+1))) for i in range(20)]; a = W.answers(B)[0]; assert a["четвертей"] == 20 and a["верно"] == 1.
# секунды сдвигаются без потери
a = F.A["p"][5, F.last-10]; F.t0 -= 0; j0 = F.t0; sec(CAP := W.CAP-F.j()); assert F.t0 > j0 and np.isfinite(F.A["p"][5, F.last]); W.minute(F, NOW[0]); assert len(F.mb["C5"]) <= 1500
print("всё хорошо")
