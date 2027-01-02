"""Стрелка сделки, часть 3. early — ищу на взлётах до 27.10.2025 и замораживаю; late — один раз проверяю на взлётах с 29.10.2025. PREREG_HELM.md. Аргументы: запуск съёмки, early|late"""
from helm_lib import *; import pickle
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
RUN, PH = sys.argv[1], sys.argv[2]; t_ = time.time(); FZ = "step2/out/helm_frozen"; os.makedirs(FZ, exist_ok=True); os.makedirs("give", exist_ok=True)
X, I = load(RUN, *((0, MID) if PH == "early" else (MID+2*86400, 9e12))); T = trade(X); ok = np.isfinite(T["px"]) & np.array([e["c"] != "AVNT" for e in I]); X = X[ok]; I = [e for e, k in zip(I, ok) if k]; T = {k: v[ok] for k, v in T.items()}; S, V, REM, FL, LV = hand(X, T); F = feats(X, I, T); t = np.array([e["t"] for e in I]); E = np.array([e["E"] == 1 for e in I]); print(PH, "взлётов", len(I), "сделок Е", E.sum(), DAY(t.min()), DAY(t.max()), "за %.0f с" % (time.time()-t_), flush=True)
chk = np.array([e.get("итог", np.nan) for e in I]); print("сверка с прежним расчётом: простая рука %+.3f%% против %+.3f%%, разошлись больше 0,1 п.п. у %d" % (100*S[E].mean(), 100*np.nanmean(chk[E]), (np.abs(S[E]-chk[E]) > .001).sum())); print("все взлёты, простая рука: %+.2f%% (t %+.1f)" % (100*tt(S, t)[0], tt(S, t)[1]), "чем кончились сделки Е", collections.Counter(T["W"][E])); f = lambda n: F[:, :, fi[n]]
# ───── сила и ожидаемый ход: прямая линия по здоровым падениям
PW = ["перевес60", "позиции60", "рынок60", "премия60", "оборот60"]; hs = np.maximum(f("размах")/math.sqrt(24), 1e-4)
def design(): A = np.stack([np.nan_to_num(f(n)) for n in PW], 2).astype(np.float64); return np.clip(A, -5, 5)
A = design(); y = f("ход60")/hs; y2 = None
if PH == "early":
    g = (T["W"] == "тейк")[:, None] & LV & (np.arange(LIM)[None] >= 60) & (np.arange(LIM)[None] % 10 == 0); a = np.column_stack([np.ones(g.sum()), A[g]]); be = np.linalg.solve(a.T@a+np.eye(6), a.T@np.clip(y[g], -8, 8)); sd = float(np.std(np.clip(y[g], -8, 8)-a@be)); json.dump(dict(be=be.tolist(), sd=sd, PW=PW), open(FZ+"/force.json", "w"), ensure_ascii=False)
Q = json.load(open(FZ+"/force.json")); be, sd = np.array(Q["be"]), Q["sd"]; pred = be[0]+A@be[1:]; res = (np.clip(y, -8, 8)-pred)/sd; r2 = np.concatenate([np.zeros((len(X), 60)), res[:, :-60]], 1); res2 = (res+r2)/math.sqrt(2); print("ожидаемый ход за час (в обычных ходах) =", dict(zip(["всегда"]+PW, be.round(3))), "| разброс", round(sd, 2)); del A
mA = np.arange(LIM)[None]; old = mA >= 60; x = f("от входа"); up60 = f("ход60") >= 0; C = {}
for k in (1., 1.5, 2.): C["сила без результата", f"час, {k}"] = (res >= k) & old; C["сила без результата", f"два часа, {k}"] = (res2 >= k) & (mA >= 120)
for k in (.08, .15, .25): C["набились шорты", f"позиций +{100*k:.0f}%"] = (f("позиции с входа") >= k) & up60 & (mA >= 30)
for h in (1, 2, 4): [C.__setitem__(("нет нового дна", f"{h} ч, в плюсе меньше {100*d:.0f}%"), (f("без нового дна") >= h) & (x < d)) for d in (.03, .06)]
for k in (.52, .535, .55): C["покупатели вернулись", f"фьючерс {100*k:.1f}%"] = (f("покупки60") >= k) & (f("ход60") > 0) & old; C["покупатели вернулись", f"спот {100*k:.1f}%"] = (f("спот покупки60") >= k) & (f("ход60") > 0) & old
for k in (.01, .02, .03): C["рынок тянет", f"+{100*k:.0f}%"] = f("рынок с входа") >= k
n5 = sum(a.astype(np.int8) for a in (C["сила без результата", "час, 1.5"], C["набились шорты", "позиций +15%"], C["нет нового дна", "2 ч, в плюсе меньше 3%"], C["покупатели вернулись", "фьючерс 53.5%"], C["рынок тянет", "+2%"])); C["двое из пяти", "двое"] = n5 >= 2; C["двое из пяти", "трое"] = n5 >= 3
# ───── обученная модель: остаток сделки; рядом та, что видит только расстояние и возраст
def xs(i, m, only): Z = np.column_stack([F[i, m], res[i, m], pred[i, m]]).astype(np.float32); return Z[:, [0, 1]] if only else Z
def grow(ev, only, sd_):
    rg = np.random.default_rng(sd_); i = np.repeat(ev, 40); m = rg.integers(5, LIM, len(i)); g = LV[i, m] & np.isfinite(REM[i, m]); i, m = i[g], m[g]; _, iv, ct = np.unique(i, return_inverse=True, return_counts=True); return HGB(max_iter=150, learning_rate=.05, max_leaf_nodes=16, min_samples_leaf=400, l2_regularization=50., random_state=1).fit(xs(i, m, only), np.clip(REM[i, m], -.4, .4), sample_weight=1/np.sqrt(ct[iv]))
def say(M, ev, only):
    o = np.full((len(ev), LIM), np.nan, np.float32); i, m = np.where(LV[ev]); 
    for a in range(0, len(i), 400000): o[i[a:a+400000], m[a:a+400000]] = M.predict(xs(ev[i[a:a+400000]], m[a:a+400000], only))
    return o
P = {}
if PH == "early":
    ed = np.quantile(t, np.arange(7)/6)
    for only, nm in ((False, "модель"), (True, "расстояние")):
        o = np.full((len(X), LIM), np.nan, np.float32)
        for a, b in zip(ed[:-1], ed[1:]): te = np.where((t >= a) & (t <= b))[0]; tr = np.where((t < a-2*86400) | (t > b+2*86400))[0]; o[te] = say(grow(tr, only, 1), te, only)
        P[nm] = o; pickle.dump(grow(np.arange(len(X)), only, 1), open(f"{FZ}/{nm}.pkl", "wb")); print(nm, "готова за %.0f с" % (time.time()-t_), flush=True)
else:
    for only, nm in ((False, "модель"), (True, "расстояние")): P[nm] = say(pickle.load(open(f"{FZ}/{nm}.pkl", "rb")), np.arange(len(X)), only)
for nm in P:
    g = LV & np.isfinite(P[nm]) & (mA % 15 == 0); gE = g & E[:, None]; d = np.broadcast_to((t//604800)[:, None], g.shape); print("связь «%s» с настоящим остатком: все %.3f, сделки Е %.3f" % (nm, np.corrcoef(P[nm][g], REM[g])[0, 1], np.corrcoef(P[nm][gE], REM[gE])[0, 1]), "| по ступеням прогноза, сделки Е: "+" ".join("%+.1f→%+.1f" % (100*P[nm][gE][k].mean(), 100*REM[gE][k].mean()) for q in [np.quantile(P[nm][gE], np.arange(6)/5)] for k in [(P[nm][gE] >= q[i]) & (P[nm][gE] <= q[i+1]) for i in range(5)]))
    for k in (0., -.003, -.006, -.01): C["обученная модель" if nm == "модель" else "только расстояние", "меньше %+.1f%%" % (100*k)] = np.nan_to_num(P[nm], nan=9.) < k
MT = Match(x[E], REM[E], LV[E]); tE, SE, VE, RE, FE, LE, WE, xE = t[E], S[E], V[E], REM[E], FL[E], LV[E], T["W"][E], x[E]; endE = T["E"][E]; rg = np.random.default_rng(4); nE = E.sum(); R_ = {}
def judge(Z, full=False):
    a = first(Z[E].copy(), LE); on = a >= 0; i = np.where(on)[0]; v = SE.copy(); v[i] = VE[i, a[i]]; d = v-SE; fl = SE.copy(); fl[i] = VE[i, a[i]]+FE[i, a[i]]; m, tv = tt(d, tE); r = RE[i, a[i]]; adj = r-MT(xE[i, a[i]], a[i]); z = dict(n=int(nE), погасла=int(on.sum()), m=m, t=tv, рука=v.mean(), зря=float((r > 0).mean()) if len(i) else np.nan, тейк=float((WE[i] == "тейк").mean()) if len(i) else np.nan, спас=int(((WE[i] == "стоп")).sum()), стопов=int((WE == "стоп").sum()), минута=float(np.median(a[i])) if len(i) else np.nan, остаток=tt(r, tE[i]), вычел=tt(adj, tE[i]), переворот=tt(fl-SE, tE), сам_переворот=tt(FE[i, a[i]], tE[i]), без5=(d.sum()-np.sort(d)[-5:].sum())/nE, худшая=v.min(), счёт=acct(v, tE+60*np.where(on, a, endE)), a=a, d=d, v=v)
    if full:
        o = []
        for _ in range(300):
            s = rg.permutation(a[i]); k = rg.permutation(nE)[:len(s)]; u = np.zeros(nE); g = s+1 < endE[k]; u[k[g]] = -RE[k[g], s[g]]; o.append(np.nanmean(u))
        z["чужое"] = (float(np.mean(o)), float(np.quantile(o, .95)), float((m > np.array(o)).mean()))
    return z
def line(k, z): print("  %-22s %-28s погасла %3d из %d, минута %4.0f | прибавка %+.2f п.п. (t %+.1f), без 5 лучших %+.2f | рука %+.2f%% | зря %2.0f%%, из них были бы тейком %2.0f%% | стопов поймала %d из %d | остаток после сигнала %+.2f%% (t %+.1f), минус расстояние %+.2f (t %+.1f) | с переворотом %+.2f (t %+.1f) | худшая %.0f%%, счёт %.0f, просадка %.1f%%, худший месяц %.1f%%" % (k[0], k[1], z["погасла"], z["n"], z["минута"], 100*z["m"], z["t"], 100*z["без5"], 100*z["рука"], 100*z["зря"], 100*z["тейк"], z["спас"], z["стопов"], 100*z["остаток"][0], z["остаток"][1], 100*z["вычел"][0], z["вычел"][1], 100*z["переворот"][0], z["переворот"][1], 100*z["худшая"], *z["счёт"]), flush=True)
print("\nПРОСТАЯ РУКА 12/30: %d сделок, %+.2f%% (t %+.1f), счёт %.0f, просадка %.1f%%, худший месяц %.1f%%" % (nE, 100*SE.mean(), tt(SE, tE)[1], *acct(SE, tE+60*endE))); print("КАНДИДАТЫ")
for k, Z in C.items(): R_[k] = judge(Z); line(k, R_[k])
if PH == "early":
    B = {k: z for k, z in R_.items() if k[0] != "только расстояние" and z["погасла"] >= 20}; g = {k: z for k, z in B.items() if z["t"] >= 1}; k = max(g or B, key=lambda k: B[k]["m"]); kd = max((k for k in R_ if k[0] == "только расстояние"), key=lambda k: R_[k]["m"]); json.dump(dict(главная=k, расстояние=kd), open(FZ+"/choice.json", "w"), ensure_ascii=False); print("\nГЛАВНАЯ СТРЕЛКА (заморожена):", k, "| t ≥ 1 у", len(g), "| соперник-расстояние:", kd)
ch = json.load(open(FZ+"/choice.json")); k, kd = tuple(ch["главная"]), tuple(ch["расстояние"]); z = judge(C[k], True); zd = judge(C[kd], True); print("\nГЛАВНАЯ", k); line(k, z); print("  чужое время: в среднем %+.2f п.п., 95%% не выше %+.2f, стрелка лучше %.0f%%" % (100*z["чужое"][0], 100*z["чужое"][1], 100*z["чужое"][2])); print("РАССТОЯНИЕ", kd); line(kd, zd); dd = tt(z["d"]-zd["d"], tE); print("  стрелка минус расстояние %+.2f п.п. (t %+.1f)" % (100*dd[0], dd[1]))
a = z["a"]; i = np.where(a >= 0)[0]; st = np.where(WE == "стоп")[0]; lead = endE[st]-a[st]; print("  сделки, дошедшие до стопа: %d; стрелка погасла раньше у %d, за сколько минут до стопа: %s; потеря у пойманных %.1f%% вместо %.1f%%" % (len(st), (a[st] >= 0).sum(), np.quantile(lead[a[st] >= 0], (.25, .5, .75)).round() if (a[st] >= 0).any() else "—", 100*z["v"][st][a[st] >= 0].mean() if (a[st] >= 0).any() else 0, 100*SE[st][a[st] >= 0].mean() if (a[st] >= 0).any() else 0)); print("  когда гаснет, минут с входа (четверти): ", np.quantile(a[i], (.1, .25, .5, .75, .9)).round() if len(i) else "—")
if PH == "late": base = acct(SE, tE+60*endE); ok_ = dict(прибавка=z["m"] > 0 and z["t"] >= 2.5, расстояние=dd[0] > 0, чужое=z["чужое"][2] >= .95, без5=z["без5"] > 0, просадка=z["счёт"][1] >= base[1]); print("\nРЕШЕНИЕ:", ok_, "→", "СТРЕЛКА ВЕДЁТ СДЕЛКУ" if all(ok_.values()) else "стрелка пишет рядом, сделкой не управляет")
# сколько минут до стопа видны приборы: сделки со стопом против остальных на том же расстоянии
print("\nЧТО ВИДНО ПЕРЕД СТОПОМ: приборы за 30, 60, 120, 240 минут до стопа, минус среднее остальных сделок того же возраста (в их разбросах)")
for n in ("от входа", "ход60", "позиции с входа", "позиции60", "покупки60", "спот покупки60", "премия", "фандинг с входа", "рынок с входа", "толпа с входа", "оборот60", "качка60", "без нового дна"):
    G = f(n)[E]; o = []
    for w in (30, 60, 120, 240):
        d = []
        for s in st:
            m = endE[s]-w
            if m < 30: continue
            g = LE[:, m] & (WE != "стоп") & (np.abs(xE[:, m]-xE[s, m]) < .02); d.append((G[s, m]-np.nanmean(G[g, m]))/max(np.nanstd(G[g, m]), 1e-9)) if g.sum() > 15 else None
        d = np.array(d, float); d = d[np.isfinite(d)]; o.append("%+.2f (t %+.1f)" % (d.mean(), d.mean()/(d.std()/math.sqrt(len(d))+1e-9)) if len(d) > 10 else "мало")
    print("  %-18s %s" % (n, " | ".join(o)))
json.dump({" · ".join(k): {a: (float(v) if np.isscalar(v) else [float(q) for q in v]) for a, v in z.items() if a not in ("a", "d", "v")} for k, z in R_.items()}, open(f"step2/out/helm_b_{PH}.json", "w"), ensure_ascii=False); np.savez_compressed("give/hands.npz", t=tE, S=SE, v=z["v"], a=z["a"], end=endE); print("конец за %.0f с" % (time.time()-t_))
