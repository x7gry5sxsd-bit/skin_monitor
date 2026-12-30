"""МИНУТА-2: сторона отдельно, выбор по худшим дням, все дни истории — перекрёстная проверка по дням. Правила — PREREG.md."""
import glob, json, math, os, collections, numpy as np, joblib
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.linear_model import LogisticRegression
from feat import NAMES
F = sorted(glob.glob("data/**/*.npz", recursive=True)); X, Y, M, C, DAY, TH = [], [], [], [], [], []
for f in F:
    d = np.load(f); b = os.path.basename(f)[:-4]; X.append(d["X"].astype(np.float32)); Y.append(d["Y"]); M.append(d["M"]); C.append(d["C"]); DAY += [b[:7]] * len(d["Y"]); TH += ["thin" in b] * len(d["Y"])
X, Y, M, C, DAY, TH = np.vstack(X), np.concatenate(Y), np.vstack(M), np.concatenate(C), np.array(DAY), np.array(TH); days = sorted(set(DAY)); print("файлов", len(F), "строк", len(Y), "дней", len(days), "тонких", TH.mean().round(2))
j = {n: i for i, n in enumerate(NAMES)}; sp = np.maximum(X[:, j["спред"]], .02)
def add(X):
    sp = np.maximum(X[:, j["спред"]], .02); g = lambda n: X[:, j[n]]; go, gb = g("okx_разрыв") / sp, g("bn_разрыв") / sp
    return np.column_stack([X, np.clip(go, -20, 20), np.clip(gb, -20, 20), np.clip(np.nanmean(np.column_stack([np.nan_to_num(go), np.nan_to_num(gb)]), 1), -20, 20), g("okx_ход5") - g("ход5"), g("bn_ход5") - g("ход5"), g("btc_ход5") / 10, g("ход60") * g("оборот60")])
Z = add(X); E = NAMES + ["okx_в_спредах", "bn_в_спредах", "обе_в_спредах", "okx_минус_gate5", "bn_минус_gate5", "btc5", "ход60хоборот"]; up, mv = Y > 0, Y != 0; fold = np.array([days.index(d) % 6 for d in DAY])
LF = [E.index(n) for n in ("перекос1", "перекос1_10с", "перекос5", "микроцена", "ход5", "ход15", "ход60", "поток10", "поток60", "okx_ход5", "okx_ход15", "okx_поток10", "bn_ход5", "bn_поток10", "btc_ход5", "btc_ход15", "btc_разрыв", "обе_в_спредах", "okx_минус_gate5", "bn_минус_gate5")]
lin = lambda A: np.clip(np.nan_to_num(A[:, LF]), -5, 5); OOF = {"деревья": np.zeros((len(Y), 2)), "линейная": np.zeros((len(Y), 2))}
hs = lambda n, l: HGB(max_iter=n, learning_rate=.05, max_leaf_nodes=l, min_samples_leaf=1500, l2_regularization=50, max_bins=127, early_stopping=False, random_state=0)
for k in range(6):
    a, b = fold != k, fold == k; mm = hs(120, 16).fit(Z[a], mv[a]); pm = mm.predict_proba(Z[b])[:, 1]; q = a & mv; OOF["деревья"][b] = np.column_stack([hs(150, 12).fit(Z[q], up[q]).predict_proba(Z[b])[:, 1], pm]); L = LogisticRegression(C=.01, max_iter=200).fit(lin(Z[q]), up[q]); OOF["линейная"][b] = np.column_stack([L.predict_proba(lin(Z[b]))[:, 1], pm]); print("часть", k, flush=True)
def cool(i):
    last, o = {}, []
    for q in i[np.argsort(M[i, 0], kind="stable")]:
        if M[q, 0] - last.get(C[q], 0) >= 60: last[C[q]] = M[q, 0]; o.append(q)
    return np.array(o, int)
def ct(x, g):
    x = np.asarray(x, float); d = collections.defaultdict(float); mu = x.mean()
    for a, q in zip(x - mu, g): d[q] += a
    k = len(d); return mu / (math.sqrt(sum(v * v for v in d.values()) * k / (k - 1)) / len(x)) if k > 3 else float("nan")
def rep(nm, i, s):
    if len(i) < 100: print("%-52s мало %d" % (nm, len(i))); return None
    y = Y[i]; ok = np.sign(y) == s; g = M[i, 0] // 3600; dd = [ok[DAY[i] == d].mean() for d in days if (DAY[i] == d).sum() >= 10]; mom = np.sign(M[i, 1]); mo = y != 0
    r = {"n": len(i), "верно": ok.mean(), "без_стоит": ok[mo].mean(), "t50": ct(ok[mo] - .5, g[mo]), "ход_бп": 1e4 * (s * y).mean(), "t_ход": ct(s * y, g), "p25_дней": np.quantile(dd, .25), "худший_день": min(dd), "дней": len(dd), "как_шло": (np.sign(y) == mom).mean(), "назад": (np.sign(y) == -mom).mean(), "спред_бп": 1e4 * np.median(M[i, 2])}
    print("%-52s" % nm, {k: round(float(v), 3 if abs(v) < 1.5 else 2) for k, v in r.items()}, flush=True); return {k: float(v) for k, v in r.items()}
res = {}
for n, P in OOF.items():
    p = P[:, 0]; cf = np.where(p >= .5, p, 1 - p) * P[:, 1]; s = np.where(p >= .5, 1, -1)
    for q in (.001, .0025, .005, .01, .03, .1):
        th = np.quantile(cf, 1 - q)
        for lab, m in (("все", slice(None)), ("крупные", ~TH), ("тонкие", TH)): 
            k = cf >= th; k = k & m if lab != "все" else k; i = cool(np.where(k)[0]); r = rep(f"{n}, верхние {100 * q:g}%, {lab}", i, s[i]) if len(i) else None
            if r: res[f"{n}|{q}|{lab}"] = {**r, "порог": float(th)}
go, gb, gm = Z[:, E.index("okx_в_спредах")], Z[:, E.index("bn_в_спредах")], X[:, j["okx_разрыв"]]
for k in (1, 2, 4):
    m = (np.nan_to_num(go) * np.sign(np.nan_to_num(gb)) >= k) & (np.nan_to_num(gb) * np.sign(np.nan_to_num(go)) >= k); s = np.sign(np.nan_to_num(go))
    for lab, t in (("все", np.ones(len(Y), bool)), ("крупные", ~TH), ("тонкие", TH)): i = cool(np.where(m & t)[0]); r = rep(f"правило: обе биржи ушли ≥ {k} спр., {lab}", i, s[i]); res[f"правило{k}|{lab}"] = r
    i = cool(np.where(m & (abs(gm) >= .5))[0]); r = rep(f"  и разрыв ≥ 0,5 минутного размаха, k={k}", i, s[i]); i = cool(np.where(m & (abs(gm) >= 1))[0]); r = rep(f"  и разрыв ≥ 1 минутного размаха, k={k}", i, s[i])
best = max([(res[f"{n}|0.005|все"]["p25_дней"], n) for n in OOF] + [(res[f"правило{k}|все"]["p25_дней"], f"правило{k}") for k in (1, 2, 4) if res.get(f"правило{k}|все")]); print("\nВЫБОР по 25-му процентилю дней:", best)
p = OOF["деревья"][:, 0]; cf = np.where(p >= .5, p, 1 - p) * OOF["деревья"][:, 1]; th = np.quantile(cf, .995); i = cool(np.where(cf >= th)[0]); s = np.where(p[i] >= .5, 1, -1); ok = np.sign(Y[i]) == s
print("\nпочему одни минуты предсказуемы (верхние 0,5% деревьев): доля верных по группам")
for n in ("обе_в_спредах", "перекос1", "ход60", "ход15", "оборот60", "спред", "размах5к30", "btc_ход60", "btc_разрыв", "поток10"):
    v = np.nan_to_num(Z[i, E.index(n)]); a = v * s if n not in ("оборот60", "спред", "размах5к30") else v; q = np.quantile(a, [0, .25, .5, .75, 1]); print("  %-16s (по ходу прогноза)" % n if n not in ("оборот60", "спред", "размах5к30") else "  %-16s" % n, ["%.2g…%.2g: %.0f%%" % (x, y, 100 * ok[(a >= x) & (a <= y)].mean()) for x, y in zip(q[:-1], q[1:])])
hr = collections.defaultdict(list); [hr[(int(t) // 3600)].append(o) for t, o in zip(M[i, 0], ok)]; big = [np.mean(v) for v in hr.values() if len(v) >= 10]; print("  часов с 10+ прогнозами:", len(big), "верных ≥70%% в %.0f%% часов, ≤30%% в %.0f%%" % (100 * np.mean(np.array(big) >= .7), 100 * np.mean(np.array(big) <= .3)))
q = mv; m1, m2, L = hs(120, 16).fit(Z, mv), hs(150, 12).fit(Z[q], up[q]), LogisticRegression(C=.01, max_iter=200).fit(lin(Z[q]), up[q])
joblib.dump({"move": m1, "side": m2, "lin": L, "LF": LF, "E": E, "best": best[1], "th": {k: v["порог"] for k, v in res.items() if v and "порог" in v and k.endswith("все")}}, "model2.joblib", compress=3); json.dump(res, open("result2.json", "w"), ensure_ascii=False, indent=1)
