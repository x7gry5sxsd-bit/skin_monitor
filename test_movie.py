"""Тесты динамичной стрелки без сети: кадр против расчёта руками, сеть на numpy против формул, минута за минутой, что сдвинуло, границы, сделка, переворот, соперники, ночь и память, запись."""
import math, os, sys, json, tempfile, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "service")); import numpy as np, where as W, movie as M
REAL = time.time; T = 1798848000.; NOW = [T]; W.time.time = lambda: NOW[0]; W.js = lambda *a, **k: None; rg = np.random.default_rng(1)
# игрушечный мозг: те же размеры, свои веса
d = tempfile.mkdtemp(); h, K, ns, nc = 8, 4, 26, 14; w = {}
for n in range(2):
    for k, s in {"s.0.weight": (32, ns), "s.0.bias": (32,), "s.2.weight": (32, 32), "s.2.bias": (32,), "i.weight": (48, nc+32), "i.bias": (48,), "g.weight_ih_l0": (3*h, 48), "g.weight_hh_l0": (3*h, h), "g.bias_ih_l0": (3*h,), "g.bias_hh_l0": (3*h,), "ex.weight": (K*10, h+32), "ex.bias": (K*10,), "ga.weight": (K, h+32), "ga.bias": (K,)}.items(): w[f"{n}|{k}"] = rg.normal(0, .25, s)
# игрушечный лес: два дерева, вверх против хода последней минуты и по премии
nf = 4+6*13+26+1; wd = dict(root=[0, 3], feat=[4, 0, 0, 4+8, 0, 0], thr=[0., 0, 0, .05, 0, 0], left=[1, 1, 2, 4, 4, 5], right=[2, 1, 2, 5, 4, 5], val=[0, .01, -.01, 0, .002, -.002], nan=[True]*6, leaf=[False, True, True, False, True, True]); w.update({"t_"+k: np.array(v) for k, v in wd.items()})
np.savez(d+"/brain.npz", MED=np.zeros(ns), SM=np.zeros(ns), SD=np.ones(ns), CM=np.zeros(nc), CD=np.ones(nc), **w); J = dict(сетей=2, граница=.05, границы=[.02, .03, .05], порог=.0001, специалистов=K, основа=0., признаков=nf, поправка=[0., 4.], кто=[str(i) for i in range(ns)], история="—"); json.dump(J, open(d+"/brain.json", "w")); MD = M.MIND[0] = M.Mind(d)
X = rg.normal(size=(1, 31, nc)); s = rg.normal(size=(1, ns)); p, H, g = MD.run(X, s); p2 = None; H2 = None
for t in range(31): p2, H2, _ = MD.run(X[:, t:t+1], s, H2)
assert np.allclose(p, p2) and abs(p.sum()-1) < 1e-9 and abs(g.sum()-1) < 1e-9                       # минута за минутой = весь фильм сразу
if "torch" in sys.modules or os.environ.get("TORCH"):
    import torch; G = torch.nn.GRU(48, h, batch_first=True); q = {k: torch.tensor(w["0|g."+k], dtype=torch.float32) for k in ("weight_ih_l0", "weight_hh_l0", "bias_ih_l0", "bias_hh_l0")}; G.load_state_dict(q); u = rg.normal(size=(1, 5, 48)); o = G(torch.tensor(u, dtype=torch.float32))[0][0, -1].detach().numpy(); hh = np.zeros((1, h))
# рынок из 42 монет
N = ["BTC", "ETH"]+[f"C{i}" for i in range(40)]; F = W.Feed(N, {c: 1. for c in N}); B = M.Brain(MD); P = {c: 100. for c in N}; OI = {c: 1e6 for c in N}; F.sh = {c: 10. for c in N}; F.fd = {c: (int(T)+7200, 14400) for c in N}
for c in N: F.mb[c] = W.collections.OrderedDict((int(T)-60*k, (100*math.exp(.0004*((k*7) % 11-5)), 100.2, 99.8, 5e4)) for k in range(1500, 0, -1)); F.h7[c] = [(int(T)-3600*k, 103., 97.) for k in range(168, 0, -1)]; F.st[c] = {int(T)-300*k: (1e6, 1.5, 1.1) for k in range(300, 0, -1)}
def sec(n=1, buy=.5, vol=1000., hot=()):
    for _ in range(n):
        NOW[0] += 1
        for c in N: v = vol if c in hot or not hot else 1000.; b = buy if c in hot or not hot else .5; F.ticker({"contract": c+"_USDT", "index_price": P[c]*.999, "total_size": OI[c], "funding_rate": ".0001", "volume_24h_quote": "5e6"}); F.trade(c, b*v/P[c], P[c], NOW[0]-.1, 0); F.trade(c, -(1-b)*v/P[c], P[c], NOW[0]-.1, 0); F.quote(c, P[c]*.9999, P[c]*1.0001, 1e3*NOW[0]-200)
        F.tick()
        if int(NOW[0]) % 60 == 0: W.minute(F, NOW[0])
M.world(F, T); assert abs(F.mk24) < .5 and abs(F.cr["C3"]-1) < 1e-6, (F.mk24, F.cr["C3"])
sec(700); P["C1"] *= 1.03; sec(2); i, r, ms, seen = F.fire.pop(); x = M.wake(F, B, i, r, ms, seen, NOW[0]); assert not B.P and M.NOTE["рано: ещё не слышал получаса"] == 1                       # не слышал получаса — молчу
sec(1700)
for k in range(30): P["C5"] *= 1.0006; OI["C5"] *= .9995; sec(1, .7, 9000., ("C5",))
i, r, ms, seen = F.fire.pop(); assert N[i] == "C5"; x = M.wake(F, B, i, r, ms, seen, NOW[0]); assert len(B.P) == 1 and len(x["X"]) == 31 and x["P"][0][0] == 0; f_ = dict(zip(M.CHN, x["X"][-1])); sg = x["sg"]; s1 = sg/math.sqrt(5); e = F.last+1; c1, c0 = F.A["p"][i, e-1], F.A["p"][i, e-61]
assert abs(f_["ход"]-np.clip((c1-c0)/s1, -25, 25)) < 1e-4 and .55 < f_["покупки"]+.5 < .71 and f_["оборот"] > 0 and abs(f_["премия"]-100*(c1-math.log(P["C5"]*.999))) < 1e-4 and abs(f_["от бури"]-(c1-x["c5"])/sg) < 1e-3 and f_["где закрылась"] > .4, f_
q0 = dict(zip(M.CHN, x["X"][5])); assert abs(q0["ход"]) < .1 and abs(q0["покупки"]) < 1e-6 and abs(q0["позиции"]) < 1e-3 and abs(q0["рынок"]) < .2, q0; S = x["S"]; assert S[0] == 1 and abs(S[1]-math.log(sg)) < 1e-9 and S[18:].sum() == 1 and abs(S[14]-(int(T)+7200-NOW[0])/3600) < 1e-6 and abs(S[10]-math.log(1.5)) < 1e-3, S
assert x["P"][0][4] in M.SGR or x["P"][0][4] in M.GRP; assert len(B.T) == 1 and x["вошёл"]; g = B.T[0]; M.follow(F, B, NOW[0]+.5); assert "px" not in g; sec(2); M.follow(F, B, NOW[0]); assert abs(g["px"]/P["C5"]-1) < 2e-4 and g["случ"][0] != "C5"; s0 = g["s"]
# минута за минутой: пять кадров, сделка одна, кадр из слышимых секунд
F.fire.clear()
for m in range(1, 6):
    for _ in range(60): sec(1, .8, 5000., ("C5",)); M.minute(F, B, NOW[0]); M.follow(F, B, NOW[0])
    M.track(F, B, NOW[0]); assert len(x["X"]) == 31+m and x["P"][-1][0] == m, (m, len(x["X"]))
assert abs(x["X"][-1][3]-.3) < 1e-4 and len(B.T) == 1 and [q["m"] for q in x["q"]] == [0, 1, 2, 3, 5]
# пересчёт всего фильма разом даёт тот же шанс
p, _, _ = MD.run(MD.eye(np.stack(x["X"]))[None], x["s_"][None]); assert abs(p[0][0]/(p[0][0]+p[0][1])-x["P"][-1][7]) < 1e-3
A = MD.snap(np.stack(x["X"])[None], MD.full(x["S"])[None], 5); assert A.shape == (1, nf) and abs(A[0, 4]-x["X"][-1][0]) < 2e-2 and abs(A[0, 4+13]-np.mean([v[0] for v in x["X"][-3:]])) < 2e-2 and A[0, -1] == 5; e = (.01 if A[0, 4] <= 0 else -.01)+(.002 if A[0, 12] <= .05 else -.002); assert abs(MD.wood(A)[0]-e) < 1e-12 and abs(x["P"][-1][2]-e) < 1e-5 and abs(x["P"][-1][1]-M.sig(4*e/.05)) < 1e-4, (e, x["P"][-1])
# граница: пятнадцатая секунда следующей минуты решает
up = s0 > 0; P["C5"] *= 1.07 if up else .93; sec(5); M.follow(F, B, NOW[0]); assert not B.T and B.done[-1]["почему"] == "тейк" and abs(B.done[-1]["итог"]-(.05-.004)) < 2e-3 and B.acc["стрелка"] > 100 > B.acc["обратная"]; M.track(F, B, NOW[0]); assert all(q["L"] is not None for q in x["q"]) and (x["q"][0]["L"] > 0) == up and abs(max(x["q"][0]["L"], x["q"][0]["S"])-.05) < 1e-9, x["q"]
F.fire.clear(); assert "случайная" not in B.done[-1]; M.follow(F, B, B.done[-1]["T"]+1); assert B.done[-1]["случайная"] is not None and B.acc["случайная"] != 100
# правило пятнадцати минут и конец фильма
for _ in range(26*60): sec(1); F.fire.clear(); M.minute(F, B, NOW[0]); M.follow(F, B, NOW[0])
assert len(x["X"]) == 61 and len(B.R) == 1 and B.R[0]["s"] == (1 if up else -1) and len(x["q"]) == 10; n = len(x["P"]); M.minute(F, B, NOW[0]+99); assert len(x["P"]) == n
for q in x["q"]: q["L"], q["S"] = (q["L"], q["S"]) if q["L"] is not None else (.05, -.05)
M.track(F, B, NOW[0]); assert not B.P and len(B.pas) == 1 and len(B.reel) == 1
# переворот пишется, сделку не трогает
g = dict(id="Z", c="C7", t=int(NOW[0]), d=1, s=1, p=.6, голос="стрелка", минута=0, ситуация=0, после=0, срок=240, тейк_=.05, стоп_=.05, край=0); B.T.append(g); M.follow(F, B, NOW[0]); y = dict(x, id="Z", c="C7", i=F.i["C7"], X=x["X"][:33], P=x["P"][:2], q=[], h=None, вошёл=1); MD.J["поправка"] = [-9., 4.]; WT = MD.T["val"]; MD.T["val"] = WT*0-.02; M.think(F, B, y, NOW[0], [x["X"][33]]); assert g["переворот"][1] == 3 and B.T and y["P"][-1][3] == -1; MD.J["поправка"] = [0., 4.]; MD.T["val"] = WT; B.T.clear()
# кино бури ложится в журнал, ночь учится на нём и судит вчерашние леса на новом дне
import learn as LR; os.chdir(d); W.sh = lambda c: type('R', (), dict(returncode=0, stdout=''))(); W.time.time = REAL; from sklearn.ensemble import HistGradientBoostingRegressor as HG; LR.grow = lambda a, y, w: (lambda i: LR.plain(HG(max_iter=12, min_samples_leaf=40).fit(a[i], y[i])))(rg.choice(len(a), 3000, p=w/w.sum()))
def fake(t, k):
    z = {q: x[q] for q in x}; z["id"] = f"K{k}-{t}"; z["t"] = t; z["X"] = [v+rg.normal(0, .3, nc).astype(np.float32) for v in x["X"]]; z["q"] = [dict(m=m, L=.05*np.sign(z["X"][30+m][0]) if rg.random() < .9 else -.05*np.sign(z["X"][30+m][0])) for m in (0, 5, 15)]; [q.update(S=-q["L"]) for q in z["q"]]; return z                                          # мир, где прав ход последней минуты
B.reel = [fake(int(T)+900*k, k) for k in range(120)]; M.journal(B, []); Fm = LR.films(); assert len(Fm[0]) == 360 and not B.reel and abs(LR.table(MD, Fm)[0, 4]-Fm[0][0][-1][0]) < 1e-3
H0 = dict(A=rg.normal(size=(2000, nf)).astype(np.float16), y=rg.normal(0, .03, 2000), w=np.ones(2000)); J1 = LR.night(MD, {}, Fm, H0, T+900*121); assert J1["ночей"] == 0 and J1["помнит"] == "всё" and sorted(os.listdir("state/forest")) == sorted(k+".npz" for k in LR.MEM)
A_ = LR.table(MD, Fm); hg = HG(max_iter=20, min_samples_leaf=20).fit(A_, Fm[4]); assert np.abs(hg.predict(A_)-MD.wood(A_.astype(float), LR.plain(hg))).max() < 1e-9      # таблицы = учебник
for n in range(5): import glob; [os.remove(f) for f in glob.glob("log/*")]; B.reel = [fake(int(T)+86400*(n+1)+900*k, k) for k in range(60)]; M.journal(B, []); J1 = LR.night(MD, J1, LR.films(), H0, T+86400*(n+1)+900*61)
assert J1["ночей"] == 5 and J1["помнит"] == "свежее громче" and J1["счёт"]["свежее громче"] < J1["счёт"]["старое"], J1; json.dump(J1, open("state/forest.json", "w")); assert MD.fresh() and not MD.fresh() and MD.mem["ночей"] == 5; os.chdir(HERE); W.time.time = lambda: NOW[0]
# запись и экзамен
o = M.view(F, B, NOW[0]); s = json.dumps(o, ensure_ascii=False, default=float); assert "NaN" not in s and o["кривая"][0]["четвертей"] == 1 and o["закрытые"] and not o["экзамен"]["доказан"], s[:300]; E = M.exam([dict(t=int(T)+2700*i, итог=.02 if i % 10 < 7 else -.02, верно=int(i % 10 < 7), p=.62, случайная=-.004) for i in range(240)]); assert E["доказан"] and E["четвертей"] == 240
# доли Binance и глухие минуты
F.A["b"][:, F.last-119:F.last+1] = 0; F.A["s"][:, F.last-119:F.last+1] = 0; j = F.j(int(NOW[0])//60*60-60); F.mb["C3"][int(NOW[0])//60*60-60] = (100., 100., 100., 6000.); M.deaf(F, F.last-119); a = F.i["C3"]; assert abs((F.A["b"][a, j:j+60]+F.A["s"][a, j:j+60]).sum()-6000) < 1
print("всё хорошо")
