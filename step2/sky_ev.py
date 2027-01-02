"""Синоптик, часть 1: случаи трёх ситуаций, приборы до входа, исходы четырёх вопросов. PREREG_FIRE.md, шаг 2. Аргументы: запуск_Кореи запуск_мира"""
import sys; RK, RW = int(sys.argv[1]), int(sys.argv[2])
from fire_lib import *
G, kc, ix = grid(RK, RW); HT0 = G["T0"]; nm = [str(x) for x in G["names"]]; nx = {n: i for i, n in enumerate(nm)}; NHr = G["HC"].shape[2]; HB = (4, 16, 96); LV = {4: (.0245, .061), 16: (.049, .122), 96: (.12, .30)}
fetch(53086705350, "scan-*", "m15"); fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "y20"); Z20 = np.load(glob.glob("y20/**/hour_y20.npz", recursive=True)[0]); Z20 = {k: Z20[k] for k in Z20.files}; n20 = {str(x): i for i, x in enumerate(Z20["names"])}
M15 = {}
def y15(Y):
    if Y not in M15: m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); M15[Y] = (int(m["T0"]), {str(x): i for i, x in enumerate(m["names"])}, m["X"])
    return M15[Y]
D0 = 1796083200
def bars(c, t, a, b):
    """H L C монеты Binance от бара −a до +b вокруг закрытия t (бар 0 закрылся в t)"""
    o = np.full((3, a+b+1), np.nan); s = t-900*(a+1)
    for Y in range(time.gmtime(s).tm_year, time.gmtime(t+900*b).tm_year+1):
        if not 2020 <= Y <= 2026: continue
        t0, n, X = y15(Y)
        if c in n: k = (s-t0)//900+np.arange(a+b+1); g = (k >= 0) & (k < X.shape[2]); o[:, g] = np.where(np.isfinite(X[:, n[c]][:, k[g]]), X[:, n[c]][:, k[g]], o[:, g])
    if t+900*b > D0:                                                                                  # декабрь 2026 — только монеты Кореи
        j = next((j for j, b_ in enumerate(G["bn"]) if str(b_) == c), None)
        if j is not None: k = (s-HT0)//900+np.arange(a+b+1); g = (k >= (D0-HT0)//900) & (k < G["W"].shape[2]); o[:, g] = np.where(np.isfinite(G["W"][j][:, k[g]]), G["W"][j][:, k[g]], o[:, g])
    return o
def hours(c, t, w=720):
    """часы монеты до t: цена, оборот, покупки, позиции, толпа, крупные, премия, фандинг (накопл.)"""
    if t-HT0 >= 3600*(w+1) and c in nx:
        h = (t-HT0)//3600-1; i = nx[c]; s = slice(h-w+1, h+1); f = lambda k: G[k][i, s].astype(float); return dict(C=G["HC"][i, 3, s].astype(float), H=G["HC"][i, 1, s].astype(float), Q=f("Q"), TB=f("TB"), OI=f("OI"), LS=f("LS"), TP=f("TP"), PR=f("PR"), F=G["CF"][i, h-w+1:h+2].astype(float), s7=float(G["S7"][i, h]), Q7=float(G["Q7"][i, h]), age=float(np.isfinite(G["HC"][i, 3, :h+1]).sum()))
    if c in n20:
        h = (t-int(Z20["T0"]))//3600-1; i = n20[c]; 
        if h < w+1 or h >= Z20["ok"].shape[1]: return None
        s = slice(h-w+1, h+1); e = np.full(w, np.nan); return dict(C=Z20["H"][i, 3, s].astype(float), H=Z20["H"][i, 1, s].astype(float), Q=Z20["q"][i, s].astype(float), TB=Z20["tb"][i, s].astype(float), OI=e, LS=e, TP=e, PR=e, F=Z20["cf"][i, h-w+1:h+2].astype(float), s7=float(Z20["s7"][i, h]), Q7=float(Z20["q"][i, h-167:h+1].sum()/7), age=float(np.isfinite(Z20["H"][i, 3, :h+1]).sum()))
RM = {}
def rmarket(src):
    """средний ход монет в игре по часам; биткоин; ширина за сутки"""
    H, ok, n = (G["HC"][:, 3], G["OK"], nx) if src else (Z20["H"][:, 3], Z20["ok"], n20); c = np.log(H.astype(float)); r = np.clip(np.diff(c, axis=1, prepend=np.nan), -.3, .3); r = np.where(ok, r, np.nan); m = np.nan_to_num(np.nanmean(r, 0)); up = np.full(len(m), np.nan)
    for h in range(24, len(m)): v = (c[:, h]-c[:, h-24])[ok[:, h]]; v = v[np.isfinite(v)]; up[h] = (v > 0).mean() if len(v) > 10 else np.nan
    return np.cumsum(m), c[n["BTC"]], up, m
RM[1] = rmarket(1); RM[0] = rmarket(0)
fee = lambda c, a, b: (lambda A: A if np.isfinite(A) else 0.)(fundb(c, a, b))
def fundb(c, a, b):
    if a >= HT0+3600 and c in nx: f = G["CF"][nx[c]]; return float(f[min((b-HT0)//3600, len(f)-1)]-f[min((a-HT0)//3600, len(f)-1)])
    if c in n20: f = Z20["cf"][n20[c]]; return float(f[min(max((b-int(Z20["T0"]))//3600, 0), len(f)-1)]-f[min(max((a-int(Z20["T0"]))//3600, 0), len(f)-1)])
    return 0.
KF = {}
for s in ("upbit", "bithumb"): E, base = fires(G, s); KF[s] = (E, base); KI = globals().setdefault("KI", {}); [KI.setdefault((s, a), []).append(e) for a, e in E]
def korea(c, t):
    """Корея к закрытию t: торгуется, оборот к обычному, доля Кореи в обороте, переплата, часов с последнего костра"""
    o = [0., 0., np.nan, np.nan, 200.]; cc = next((k for k in (c, c[4:] if c.startswith("1000") else c) if k in ix), None); b = (t-HT0)//900-1
    if cc is None or b < 800: return o
    i = ix[cc]; best = 0
    for s in ("upbit", "bithumb"):
        K = G[s]
        if not K["raw"][i, max(0, b-96):b+1].any(): continue
        o[0] = 1.; v = float(K["V4"][i, b]); m = v/max(float(KF[s][1][i, b]), 1e-9); best = max(best, m); p = float(K["pr"][i, b]); o[3] = p if np.isfinite(p) else o[3]; h = (t-HT0)//3600-1; w = float(G["Q"][G["bix"][i], h]); o[2] = np.nan_to_num(o[2])+min(v/float(K["fx"][b])/max(w, 1.), 20)
        q = [b-e for e in KI.get((s, i), ()) if e <= b]; o[4] = min(o[4], min(q)/4 if q else 200.)
    o[1] = math.log1p(min(best, 500)); return o
FN = ["ход15м", "ход30м", "ход1ч", "ход2ч", "ход4ч", "ход12ч", "ход24ч", "ход3д", "ход7д", "ход30д", "размах", "размах1ч/неделя", "размах4ч/неделя", "размах24ч/неделя", "до верха суток", "до низа суток", "до верха недели", "место в сутках", "место в неделе", "самый большой бар", "оборот1ч", "оборот24ч", "оборот монеты", "покупки1ч", "покупки4ч", "покупки24ч", "позиции1ч", "позиции4ч", "позиции24ч", "позиции7д", "толпа", "толпа24ч", "крупные", "премия", "фандинг24ч", "возраст", "взлётов за месяц", "рынок1ч", "рынок4ч", "рынок24ч", "рынок7д", "биткоин1ч", "биткоин24ч", "биткоин7д", "ширина", "размах рынка", "час sin", "час cos", "выходной", "в Корее", "оборот Кореи", "доля Кореи", "переплата", "часов с костра"]
def feat(c, t, B, a):
    """B — бары H L C, a — номер бара 0"""
    h = hours(c, t)
    if h is None or not np.isfinite(h["s7"]) or not np.isfinite(B[2, a]): return None
    C = np.log(ffill(B[2:3, :a+1])[0]); s = h["s7"]; r = np.diff(C, prepend=C[0]); r = np.where(np.isfinite(r), r, 0); R = lambda k: (C[-1]-C[-1-k])/(s*math.sqrt(k/96)) if len(C) > k and np.isfinite(C[-1-k]) else np.nan; rv = lambda k: math.sqrt((r[-k:]**2).sum()*96/k)
    hi = lambda k: np.nanmax(B[0, a-k+1:a+1]); lo = lambda k: np.nanmin(B[1, a-k+1:a+1]); p = B[2, a]; rw = max(rv(min(672, a)), 1e-6); lc = np.log(ffill(h["C"][None])[0]); Q, TB, OI, LS = h["Q"], h["TB"], h["OI"], h["LS"]; src = 1 if t-HT0 >= 3600*721 else 0; cm, lb, up, m = RM[src]; H_ = (t-(HT0 if src else int(Z20["T0"])))//3600-1; d = lambda x, k: float(x[H_]-x[H_-k])
    def tb(k): q = np.nansum(Q[-k:]); return float(np.nansum(Q[-k:]*TB[-k:])/q) if q > 0 else np.nan
    def oi(k): return float(np.log(OI[-1]/OI[-1-k])) if OI[-1] > 0 and OI[-1-k] > 0 else np.nan
    hr = lc[4:]-lc[:-4]; big = np.where(hr > .12)[0]; cnt = 0; last = -99
    for q in big:
        if q-last > 24: cnt += 1
        last = q
    g = time.gmtime(t); hh = 2*math.pi*(g.tm_hour+g.tm_min/60)/24; q7 = max(h["Q7"], 1.); ls = lambda k: float(math.log(LS[-k])) if np.isfinite(LS[-k]) and LS[-k] > 0 else np.nan; tp = h["TP"][-1]
    x = [R(1), R(2), R(4), R(8), R(16), R(48), R(96), R(288), R(672), float(lc[-1]-lc[0]) if np.isfinite(lc[0]) else np.nan, math.log(s), math.log(max(rv(4), 1e-5)/rw), math.log(max(rv(16), 1e-5)/rw), math.log(max(rv(96), 1e-5)/rw), math.log(hi(96)/p)/s, math.log(p/lo(96))/s, math.log(hi(min(672, a))/p)/s, (p-lo(96))/max(hi(96)-lo(96), 1e-12), (p-lo(min(672, a)))/max(hi(min(672, a))-lo(min(672, a)), 1e-12), float(np.abs(r[-96:]).max()/s), math.log(max(np.nansum(Q[-1:]), 1)*24/q7), math.log(max(np.nansum(Q[-24:]), 1)/q7), math.log(q7), tb(1), tb(4), tb(24), oi(1), oi(4), oi(24), oi(168), ls(1), ls(1)-ls(25), math.log(tp) if np.isfinite(tp) and tp > 0 else np.nan, float(np.arcsinh(h["PR"][-1]/10)) if np.isfinite(h["PR"][-1]) else np.nan, float(np.arcsinh((h["F"][-1]-h["F"][-25])*1000)), math.log(h["age"]), cnt, d(cm, 1), d(cm, 4), d(cm, 24), d(cm, 168), d(lb, 1), d(lb, 24), d(lb, 168), float(up[H_]), float(np.std(m[H_-167:H_+1])*math.sqrt(24)), math.sin(hh), math.cos(hh), float(g.tm_wday >= 5), *korea(c, t)]
    return x
YN = ["ход", "лонг", "лонг чем", "шорт", "шорт чем", "размах", "верх", "низ"]
def outc(c, t, B, a):
    """исходы N=4,16,96: ход; лонг/шорт тейк-стоп (деньги, 1 тейк, −1 стоп, 0 время); размах; пробой верха суток; низа 4 часов"""
    p = B[2, a]; o = []; up, dn = np.nanmax(B[0, a-95:a+1]), np.nanmin(B[1, a-15:a+1])
    for N in HB:
        H, L, C = B[:, a+1:a+1+N]; g = np.where(np.isfinite(C))[0]; tp, sl = LV[N]
        if len(g) < N*.9: return None
        e = C[g[-1]]/p-1; r = np.diff(np.log(ffill(np.concatenate([[p], C])[None])[0])); O = [e]
        for sd in (1, -1):
            U, D = (H >= p*(1+tp), L <= p*(1-sl)) if sd > 0 else (L <= p*(1-tp), H >= p*(1+sl)); u = np.where(U)[0]; d = np.where(D)[0]; u = u[0] if len(u) else 9999; d = d[0] if len(d) else 9999; k = min(u, d); k = g[-1] if k == 9999 else k; f = fundb(c, t, t+900*(k+1)); v = sd*e if u == d == 9999 else -sl if d <= u else tp; O += [v-COST-sd*f, 0 if u == d == 9999 else -1 if d <= u else 1]
        o.append(O+[math.sqrt(float((r**2).sum())), float(np.nanmax(H) >= up*1.0001), float(np.nanmin(L) <= dn*.9999)])
    return np.array(o).T
S = []                                                                                                # ситуация, монета Binance, время входа (закрытие бара 0), метка
for e in json.load(open("step2/out/helm_a/ev.json")):
    if e["c"] != "AVNT": S.append(("взлёт", e["c"], int(e["t"]), dict(E=e["E"], r1=e["r1"], sh=e["sh"], z=e["z"], w=e["w"], итог=e.get("итог"), чем=e.get("чем"))))
mk = G["MK"][0]; cm = np.cumsum(np.nan_to_num(mk)); last = -999; NC = 0
for h in range(800, NHr-30):
    if np.expm1(cm[h]-cm[h-24]) <= -.08 and h-last >= 48:
        last = h; NC += 1; g = [i for i in np.where(G["OK"][:, h])[0] if nm[i] != "AVNT"]; S += [("обвал", nm[i], HT0+(h+1)*3600, dict(k=NC)) for i in g]; print("обвал", DAY(HT0+h*3600), "рынок за сутки %.1f%%, монет %d, дальше за сутки %+.1f%%" % (100*np.expm1(cm[h]-cm[h-24]), len(g), 100*G["MK"][1, h]), flush=True)
for s in ("upbit", "bithumb"):
    E, base = KF[s]
    for i, t in E:
        if kc[i] == "AVNT" or t+200 >= G["W"].shape[2]: continue
        m = moments(life(G, s, i, t, base)); w = "одна" if float(G[s]["k1"][i, t]-G[s]["w1"][i, t]) >= .02 else "мир"; c = str(G["bn"][i]); S.append(("костёр", c, HT0+(t+1)*900, dict(б=s, w=w, m="загорелся")))
        if m["погас"] >= 0: S.append(("костёр", c, HT0+(t+1+m["погас"])*900, dict(б=s, w=w, m="погас")))
print("случаев", collections.Counter(a[0] for a in S), "обвалов", NC, flush=True); X, Y, I = [], [], []; t_ = time.time(); S.sort(key=lambda a: a[2])
for k, (sit, c, t, q) in enumerate(S):
    for Y_ in [y for y in M15 if y < time.gmtime(t).tm_year-1]: del M15[Y_]
    B = bars(c, t, 672, 97); x = feat(c, t, B, 672); y = outc(c, t, B, 672) if x is not None else None
    if y is None: continue
    X.append(x); Y.append(y); I.append(dict(s=sit, c=c, t=t, **q))
    if k % 5000 == 0: print(k, len(X), "%.0f с" % (time.time()-t_), flush=True)
X = np.array(X, np.float32); Y = np.array(Y, np.float32); os.makedirs("give", exist_ok=True); np.savez_compressed("give/sky.npz", X=X, Y=Y, I=np.array(json.dumps(I, ensure_ascii=False)), FN=np.array(FN), YN=np.array(YN)); print("готово", X.shape, Y.shape, collections.Counter(i["s"] for i in I), "пустых:", {n: round(float(np.isnan(X[:, j]).mean()), 2) for j, n in enumerate(FN) if np.isnan(X[:, j]).mean() > .02})
e = [(i, y) for i, y in zip(I, Y) if i["s"] == "взлёт" and i["E"] and i.get("итог") is not None]; a = np.array([i["итог"] for i, _ in e]); b = np.array([y[3, 2] for _, y in e]); print("сверка с минутным расчётом: сделок Е", len(e), "связь %.3f, среднее %+.2f%% и %+.2f%%" % (np.corrcoef(a, b)[0, 1], 100*a.mean(), 100*b.mean()))
