"""Синоптик, часть 2: простая модель, деревья, соперники. Строго на прошлом, квартал за кварталом, с зазором. Аргументы: early|late запуск_случаев. PREREG_FIRE.md, шаг 2"""
import sys; part, RS = sys.argv[1], int(sys.argv[2])
from fire_lib import *
from scipy.stats import norm, spearmanr
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import HistGradientBoostingClassifier as HC, HistGradientBoostingRegressor as HR
from sklearn.preprocessing import StandardScaler
fetch(RS, "sky_ev", "sky"); z = np.load(glob.glob("sky/**/sky.npz", recursive=True)[0]); X0 = z["X"].astype(float); Y0 = z["Y"].astype(float); I0 = json.loads(str(z["I"])); FN = [str(a) for a in z["FN"]]; T_ = np.array([i["t"] for i in I0]); END = 1798761600; HB = (4, 16, 96); LV = {4: (.0245, .061), 16: (.049, .122), 96: (.12, .30)}
if part == "early": g = T_ < CUT-86400*2; X0, Y0, T_ = X0[g], Y0[g], T_[g]; I0 = [i for i, a in zip(I0, g) if a]; END = CUT
S_ = np.array([i["s"] for i in I0]); fi = {n: i for i, n in enumerate(FN)}; yi = {"ход": 0, "лонг": 1, "лонг чем": 2, "шорт": 3, "шорт чем": 4, "размах": 5, "верх": 6, "низ": 7}
def quarters(a, b):
    o = []
    for y in range(2020, 2027):
        for m in (1, 4, 7, 10): t = __import__("calendar").timegm((y, m, 1, 0, 0, 0)); o.append(t)
    o.append(1798761600); return [(p, q) for p, q in zip(o, o[1:]) if p >= a and q <= b]
def prep(X, mu=None):
    """пустое — серединой прошлого; обрезка по краям прошлого"""
    if mu is None: mu = (np.nanmedian(X, 0), np.nanquantile(X, .01, axis=0), np.nanquantile(X, .99, axis=0)); mu = tuple(np.where(np.isfinite(a), a, 0) for a in mu)
    return np.clip(np.where(np.isfinite(X), X, mu[0]), mu[1], mu[2]), mu
def rw_first(s, tp, sl, n=400):
    """случайная цена: шанс коснуться +tp раньше −sl (в логарифмах, обе стороны даны положительными) за срок с размахом s → (тейк, стоп, время)"""
    s = np.maximum(np.asarray(s, float), 1e-4); a, b = tp, sl; W = a+b; k = np.arange(1, 200)[None]; st = s[:, None]**2/2; L = (np.pi*k/W)**2*st
    surv = (2/np.pi/k*(1-(-1.)**k)*np.sin(np.pi*k*b/W)*np.exp(-L)).sum(1); up = b/W+(2/np.pi/k*(-1.)**k*np.sin(np.pi*k*b/W)*np.exp(-L)).sum(1); up = np.clip(up, 1e-4, 1-1e-4); surv = np.clip(surv, 1e-4, 1-1e-4); dn = np.clip(1-up-surv, 1e-4, 1); q = np.stack([up, dn, surv], 1); return q/q.sum(1, keepdims=True)
def ll(P, y): return -np.log(np.clip(P[np.arange(len(y)), y], 1e-4, 1))
def wf(X, y, t, N, kind, cls, Q):
    """вперёд по кварталам: прогноз на каждый случай квартала по модели, выученной на закрытом прошлом"""
    n = len(y); P = np.full((n, cls) if cls else n, np.nan); gap = max(N*900, 86400); last = None
    for a, b in Q:
        tr = t+gap < a; te = (t >= a) & (t < b)
        if te.sum() == 0 or tr.sum() < 200 or (cls and min(np.bincount(y[tr].astype(int), minlength=cls)) < 10): continue
        A, mu = prep(X[tr]); B, _ = prep(X[te], mu); w = None
        if kind == "среднее": p = np.bincount(y[tr].astype(int), minlength=cls)/tr.sum() if cls else y[tr].mean(); P[te] = p; continue
        if kind == "простая":
            sc = StandardScaler().fit(A); m = LogisticRegression(C=.05, max_iter=400).fit(sc.transform(A), y[tr].astype(int)) if cls else Ridge(alpha=200).fit(sc.transform(A), y[tr]); P[te] = m.predict_proba(sc.transform(B)) if cls else m.predict(sc.transform(B))
        else: kw = dict(max_iter=150, max_depth=3, learning_rate=.05, min_samples_leaf=40, l2_regularization=5., random_state=1); m = (HC(**kw).fit(A, y[tr].astype(int)) if cls else HR(**kw).fit(A, y[tr])); P[te] = m.predict_proba(B) if cls else m.predict(B)
    return P
def auc(p, y):
    from scipy.stats import rankdata
    r = rankdata(p); k = y.sum(); return (r[y > 0].sum()-k*(k+1)/2)/max(k*(len(y)-k), 1)
def rel(p, y):
    """сказал — сбылось: пять корзин поровну, средний разрыв"""
    o = np.argsort(p); b = np.array_split(o, 5); return [(p[i].mean(), y[i].mean(), len(i)) for i in b], float(np.mean([abs(p[i].mean()-y[i].mean()) for i in b]))
def eps(s): 
    """независимые случаи: обвал — один обвал, остальное — неделя"""
    return (lambda I: np.array([i.get("k", 0) for i in I])*604800) if s == "обвал" else None
QQ = quarters(__import__("calendar").timegm((2021, 1, 1, 0, 0, 0)), END); RES = {}; PRED = {}
print("половина:", part, "случаев", collections.Counter(S_))
SETS = {"взлёт": S_ == "взлёт", "обвал": S_ == "обвал", "костёр загорелся": np.array([i["s"] == "костёр" and i["m"] == "загорелся" for i in I0]), "костёр погас": np.array([i["s"] == "костёр" and i["m"] == "погас" for i in I0])}
for nm, g in SETS.items():
    X, Y, t = X0[g], Y0[g], T_[g]; I = [i for i, a in zip(I0, g) if a]; tw = np.array([i.get("k", 0) for i in I])*604800 if nm == "обвал" else t; show = t >= CUT if part == "late" else np.ones(len(t), bool); print("\n########", nm, "случаев", len(t), "на экзамене", int(show.sum()))
    for j, N in enumerate(HB):
        e = Y[:, 0, j]; y1 = np.where(e > .004, 2, np.where(e < -.004, 0, 1)); cod = lambda v: np.where(v == 1, 0, np.where(v == -1, 1, 2)); tasks = {"ход (вниз/стоит/вверх)": (y1, 3), "лонг (тейк/стоп/время)": (cod(Y[:, 2, j]), 3), "шорт (тейк/стоп/время)": (cod(Y[:, 4, j]), 3), "пробой верха суток": (Y[:, 6, j].astype(int), 2), "пробой низа 4ч": (Y[:, 7, j].astype(int), 2)}
        lv = np.log(np.maximum(Y[:, 5, j], 1e-5)); bm = np.log(np.maximum(np.exp(X[:, fi["размах"]]+np.nan_to_num(X[:, fi["размах24ч/неделя"]]))*math.sqrt(N/96), 1e-5)); V = {k: wf(X, lv, t, N, k, 0, QQ) for k in ("простая", "деревья")}; ok = np.isfinite(V["простая"]) & show & np.isfinite(bm)
        if ok.sum() < 60: print("  N=%d: мало случаев (%d)" % (N, ok.sum())); continue
        print("\n  N=%d (%s), случаев %d\n    размах: связь с исходом — «как за сутки» %.2f, простая %.2f, деревья %.2f; ошибка (лог) %.3f / %.3f / %.3f" % (N, {4: "час", 16: "4 часа", 96: "сутки"}[N], ok.sum(), *(spearmanr(a[ok], lv[ok])[0] for a in (bm, V["простая"], V["деревья"])), *(np.std((a-lv)[ok]) for a in (bm, V["простая"], V["деревья"])))); PRED[nm, N, "размах"] = V
        for tn, (y, c) in tasks.items():
            P = {k: wf(X, y, t, N, k, c, QQ) for k in ("среднее", "простая", "деревья")}; PRED[nm, N, tn] = P; k = np.isfinite(P["среднее"][:, 0]) & np.isfinite(P["простая"][:, 0]) & show
            if k.sum() < 60: continue
            b0 = ll(P["среднее"][k], y[k]); o = []
            if tn[:4] in ("лонг", "шорт"): sg = np.exp(V["простая"]); u, d = LV[N]; R = np.full((len(y), 3), np.nan); m = np.isfinite(sg); R[m] = rw_first(sg[m], math.log(1+u), -math.log(1-d)) if tn[:4] == "лонг" else rw_first(sg[m], -math.log(1-u), math.log(1+d)); P["блуждание"] = R; PRED[nm, N, tn] = P
            for kk in [a for a in ("блуждание", "простая", "деревья") if a in P]:
                q = b0-ll(P[kk][k], y[k]); m, T = tt(q, tw[k]); tgt = {"ход (вниз/стоит/вверх)": 2, "лонг (тейк/стоп/время)": 1, "шорт (тейк/стоп/время)": 1}.get(tn, 1); r, gp = rel(P[kk][k][:, tgt], (y[k] == tgt).astype(float)); o.append("%s %+.4f (t %+.1f), различает %.2f, разрыв %.0f п." % (kk, m, T, auc(P[kk][k][:, tgt], (y[k] == tgt).astype(float)), 100*gp)); RES["|".join((nm, str(N), tn, kk))] = dict(dll=m, t=T, auc=auc(P[kk][k][:, tgt], (y[k] == tgt).astype(float)), gap=gp, n=int(k.sum()), корзины=r)
            if "блуждание" in P: kk2 = k & np.isfinite(P["блуждание"][:, 0]); q = ll(P["блуждание"][kk2], y[kk2])-ll(P["простая"][kk2], y[kk2]); m, T = tt(q, tw[kk2]); o.append("ПРОСТАЯ ПРОТИВ БЛУЖДАНИЯ %+.4f (t %+.1f)" % (m, T)); RES["|".join((nm, str(N), tn, "простая−блуждание"))] = dict(dll=m, t=T); o.append("корзины простой: "+" ".join("%.0f→%.0f" % (100*a, 100*b) for a, b, _ in RES["|".join((nm, str(N), tn, "простая"))]["корзины"]))
            print("    %-24s факт %s | лучше среднего: %s" % (tn, "/".join("%.0f" % (100*(y[k] == q).mean()) for q in range(c)), "; ".join(o)))
os.makedirs("give", exist_ok=True); import pickle; pickle.dump(dict(PRED=PRED, SETS=SETS, T=T_, I=I0), open(f"give/sky_pred_{part}.pkl", "wb")); os.makedirs("step2/out/sky_b", exist_ok=True); json.dump(RES, open(f"step2/out/sky_b/{part}.json", "w"), ensure_ascii=False, default=float)
