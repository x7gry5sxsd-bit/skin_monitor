"""Загадка листа на одном сроке: leaf_fit_<минут>.py. Правила — PREREG_LEAF.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import sklearn; from sklearn.ensemble import HistGradientBoostingClassifier as HC; from sklearn.isotonic import IsotonicRegression as IR; from sklearn.metrics import roc_auc_score as AUC; sys.path = _p
from lib import *
import glob
JOB = os.path.basename(sys.argv[0])[:-3]; H = int(JOB.split("_")[-1]); hi = (1, 5, 15).index(H); TAU = (0, 5, 15, 30, 60, 180); D = {}
for f in sorted(glob.glob("data/**/l*.npz", recursive=True)): z = np.load(f); D[os.path.basename(f)[1:8]] = {k: z[k] for k in "XZYEK"}; FN = [str(x) for x in z["F"]]
print("срок", H, "минут; событий по месяцам:", {m: (int((d["K"][:, 3] == 1).sum())) for m, d in D.items()}, flush=True)
P_ = {"учёба": [f"2026-{m:02d}" for m in range(1, 8)], "подгонка": ["2026-08", "2026-09"], "2026": ["2026-10", "2026-11", "2026-12"], "2025": ["2025-03", "2025-07", "2025-10"]}
def B(ms, real=1): 
    o = {k: np.concatenate([D[m][k] for m in ms if m in D]) for k in "XZYEK"}; w = o["K"][:, 3] == real; o = {k: v[w] for k, v in o.items()}; o["day"] = (o["K"][:, 0]//86400).astype(int); return o
R = {k: B(v) for k, v in P_.items()}; N0 = {k: B(v, 0) for k, v in P_.items()}
ya = lambda b, ti, late=0: b["Y"][:, (5*late if ti == 0 else 10+5*(ti-1))+hi].astype(float); rc = lambda b, ti: b["Y"][:, (0 if ti == 0 else 10+5*(ti-1))+3]
cp = [i for i, n in enumerate(FN) if n[0] in "ПТ"]; cs = [i for i, n in enumerate(FN) if n[0] == "Ш"]; cb = [i for i, n in enumerate(FN) if n[0] == "С"]
def mat(b, s, ti): 
    x = [b["X"][:, cp]]
    if "Ш" in s: x.append(b["X"][:, cs])
    if "С" in s: x.append(b["X"][:, cb])
    if "Я" in s and ti: x.append(b["Z"][:, 10*(ti-1):10*ti])
    return np.concatenate(x, 1)
clf = lambda: HC(max_iter=180, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=1000, l2_regularization=20, random_state=1); br = lambda p, y: (p-y)**2
def dt_(v, g):
    v, g = np.asarray(v, float), np.asarray(g); u, k = np.unique(g, return_inverse=True); n = len(v)
    if len(u) < 8: return float("nan")
    m = v.mean(); d = np.bincount(k, v-m); se = math.sqrt((d**2).sum()*len(u)/(len(u)-1))/n; return m/se if se > 0 else float("nan")
def model(s, ti, tgt, mix=False):
    a, c = R["учёба"], R["подгонка"]; Y = tgt(a, ti); k = np.isfinite(Y) & (Y != 0); y = Y[k] > 0
    if mix: y = np.random.default_rng(3).permutation(y)
    m = clf().fit(mat(a, s, ti)[k], y); Yc = tgt(c, ti); kc = np.isfinite(Yc) & (Yc != 0); i = IR(out_of_bounds="clip", y_min=.05, y_max=.95).fit(m.predict_proba(mat(c, s, ti)[kc])[:, 1], Yc[kc] > 0); f0 = (Yc[kc] > 0).mean()
    return (lambda b: i.predict(m.predict_proba(mat(b, s, ti))[:, 1])), f0
def rep(p, f0, b, ti, tgt, q0=None, mv=None, extra=None):
    Y = tgt(b, ti); k = np.isfinite(Y) & (Y != 0)
    if extra is not None: k &= extra
    y = Y[k] > 0; P = p[k]; g = b["day"][k]; c = np.maximum(P, 1-P); h = (P >= .5) == y; mv = (mv if mv is not None else tgt(b, ti))[k]*np.where(P >= .5, 1, -1); o = f"n {k.sum()} туда же {100*y.mean():.1f}% верно {100*h.mean():.1f}% AUC {AUC(y, P):.3f} выигрыш {100*(1-br(P, y).mean()/br(f0, y).mean()):+.2f}% t {dt_(br(f0, y)-br(P, y), g):.1f}"
    for x in (.1, .03, .01):
        th = q0[x] if q0 else np.quantile(c, 1-x); w = c >= th
        if w.sum() > 50: o += f" | {100*x:g}% ({w.sum()}): {100*c[w].mean():.0f}→{100*h[w].mean():.1f} ход {100*mv[w].mean():+.3f}% t {dt_(mv[w], g[w]):.1f} туда {100*(P[w] >= .5).mean():.0f}%"
    return o
Z = {}
for k in ("2026", "2025"):
    for lab, S_ in (("шаг", R), ("пустышка", N0)):
        b = S_[k]; print(f"{lab} {k}: дальше туда же, %:", " ".join(f"τ{TAU[t]} {100*np.mean(v[v != 0] > 0):.1f} ({100*v.mean():+.3f}%)" for t in range(6) for v in [ya(b, t)[np.isfinite(ya(b, t))]]))
print("\n=== КОГДА РОЖДАЕТСЯ СТОРОНА")
for ti, t in enumerate(TAU):
    G = {}
    for s in (("П", "ПШ", "ПШЯ", "ПШЯС") if t else ("П", "ПШ", "ПШС")):
        p, f0 = model(s, ti, ya); C = p(R["подгонка"]); c = np.maximum(C, 1-C); q0 = {x: np.quantile(c, 1-x) for x in (.1, .03, .01)}
        for k in ("2026", "2025"): G[s, k] = p(R[k]); print(f"τ {t:3} {s:5} {k}:", rep(G[s, k], f0, R[k], ti, ya, q0), flush=True)
        if t == 0 and s == "ПШ":
            for k in ("2026", "2025"): print(f"      вход через 10 с {k}:", rep(G[s, k], f0, R[k], ti, lambda b, ti: ya(b, ti, 1), q0)); big = R[k]["X"][:, FN.index("Ш ход")] >= 1.5; print(f"      прыжки от 1,5% {k}:", rep(G[s, k], f0, R[k], ti, ya, q0, extra=big))
        if t == 30 and s == "ПШЯ":
            for k in ("2026", "2025"): big = R[k]["X"][:, FN.index("Ш ход")] >= 1.5; print(f"      прыжки от 1,5% {k}:", rep(G[s, k], f0, R[k], ti, ya, q0, extra=big))
    L = [s for s in ("П", "ПШ", "ПШЯ", "ПШЯС", "ПШС") if (s, "2026") in G]
    for a, b_ in zip(L, L[1:]):
        o = []
        for k in ("2026", "2025"): Y = ya(R[k], ti); w = np.isfinite(Y) & (Y != 0); y = Y[w] > 0; o.append(f"{k} t {dt_(br(G[a, k][w], y)-br(G[b_, k][w], y), R[k]['day'][w]):.1f}")
        print(f"      {b_} против {a}:", ", ".join(o))
p, f0 = model("ПШ", 0, ya, True); print("перемешанные ответы:", rep(p(R["2026"]), f0, R["2026"], 0, ya))
print("\n=== ПРИБОРЫ ПООДИНОЧКЕ, τ 0"); a, c = R["учёба"], R["подгонка"]
gr = {"ход до": "П ход", "место, края и стопы": ("П впереди", "П позади", "П круглое"), "размах": ("П размах", "П S", "П тишина"), "оборот": "П оборот", "покупки до": "П поток", "позиции и застрявшие": ("П позиции", "П застрявшие"), "фандинг и толпа": ("П фандинг", "П |", "Т "), "рынок": ("П рынок", "П BTC"), "время": ("П час", "П минута"), "память": ("П было", "П прежние"), "сила и скорость шага": ("Ш сила", "Ш ход", "Ш длится", "Ш рывок", "Ш последние", "Ш откат"), "сделки шага": ("Ш поток", "Ш деньги", "Ш цена", "Ш сделок", "Ш крупная", "Ш средняя"), "BTC в шаге": ("Ш btc", "Ш eth"), "стакан": "С "}; Y = ya(a, 0); k = Y != 0; Yc = ya(c, 0); kc = Yc != 0
for n, g in gr.items():
    ix = [i for i, x in enumerate(FN) if x.startswith(g)]; m = clf().fit(a["X"][k][:, ix], Y[k] > 0); i = IR(out_of_bounds="clip").fit(m.predict_proba(c["X"][kc][:, ix])[:, 1], Yc[kc] > 0); o = []
    for q in ("2026", "2025"): y_ = ya(R[q], 0); w = y_ != 0; y = y_[w] > 0; P = i.predict(m.predict_proba(R[q]["X"][w][:, ix])[:, 1]); o.append(f"{q}: AUC {AUC(y, P):.3f} выигрыш {100*(1-br(P, y).mean()/br((Yc[kc] > 0).mean(), y).mean()):+.2f}% t {dt_(br((Yc[kc] > 0).mean(), y)-br(P, y), R[q]['day'][w]):.1f}")
    print(f"  {n}:", " | ".join(o))
print("\n=== ДЕВЯТЬ МЫСЛЕЙ (доля «туда же», ход после входа)"); X = lambda b, n: b["X"][:, FN.index(n)]
TH = [("1 ускоряется", lambda b: X(b, "Ш последние 5с") > .5, 0, 1), ("2 впереди тонко", lambda b: X(b, "С перевес 1") < -math.log(2), 0, 1), ("3 рывок", lambda b: X(b, "Ш рывок") > .7, 0, -1), ("3 плавный", lambda b: (X(b, "Ш длится") >= 30) & (X(b, "Ш рывок") < .3), 0, 1), ("4 по ходу суток", lambda b: X(b, "П ход 1440") > .5, 0, 1), ("4 против суток", lambda b: X(b, "П ход 1440") < -.5, 0, -1), ("5 пробил край суток", lambda b: X(b, "П впереди 1440") < X(b, "Ш сила")/math.sqrt(15), 0, -1), ("6 поток ≥75%", lambda b: X(b, "Ш поток") >= .5, 0, 1), ("6 поток ≤55%", lambda b: X(b, "Ш поток") <= .1, 0, -1), ("7 с BTC", lambda b: X(b, "Ш btc 60") >= 2, 0, 1), ("7 одиночный", lambda b: np.abs(X(b, "Ш btc 60")) < .5, 0, -1), ("8 откат ≤20%", lambda b: b["Z"][:, 20] >= -.2, 3, 1), ("8 откат ≥50%", lambda b: b["Z"][:, 20] <= -.5, 3, -1), ("9 против толпы", lambda b: X(b, "П фандинг") <= -.3, 0, 1)]
for n, f, ti, s in TH:
    o = []
    for q in ("учёба", "2026", "2025"): v = ya(R[q], ti); w = f(R[q]) & np.isfinite(v); u = v[w]; al = v[np.isfinite(v)]; o.append(f"{q} n {w.sum()} {100*np.mean(u[u != 0] > 0):.1f}% (все {100*np.mean(al[al != 0] > 0):.1f}) ход {100*u.mean():+.3f}% t {dt_(u, R[q]['day'][w]):.1f}")
    print(f"  {n} ждали {'туда же' if s > 0 else 'обратно'}:", " | ".join(o))
if H == 15:
    print("\n=== КАКОЙ УРОВЕНЬ РАНЬШЕ (±1 обычный ход за 15 минут от входа)")
    for ti, t in enumerate(TAU):
        s = "ПШЯ" if t else "ПШ"; p, f0 = model(s, ti, rc); C = p(R["подгонка"]); c_ = np.maximum(C, 1-C); q0 = {x: np.quantile(c_, 1-x) for x in (.1, .03, .01)}
        for k in ("2026", "2025"): v = rc(R[k], ti); print(f"τ {t:3} {k}: дошло до одного из двух {100*np.mean(v != 0):.0f}% |", rep(p(R[k]), f0, R[k], ti, rc, q0, mv=ya(R[k], ti)), flush=True)
