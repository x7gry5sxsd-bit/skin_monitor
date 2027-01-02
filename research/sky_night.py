"""Ночь синоптика (02.01.2027): общая память всех модулей и учёба. Запускает .github/workflows/sky-night.yml, без ключей и сделок.
1. Память: записи служб из веток claude/*-live и бумага сервера (/sky/memory) → один вид → ветка claude/sky-state, memory/ДЕНЬ.jsonl.gz. Старше 45 дней остаётся только сводка.
2. Голоса: у каждого «говорил → сбылось»; поправка включается, только если на свежей трети случаев она честнее.
3. Синоптик: новая модель учится на архиве (base.npz) и живых случаях. Каждую ночь рождается тень; свежие случаи судят её и старую модель. Тень видела только то, что закрылось до этих случаев. Меньше потеря при ≥ 30 случаях и t ≥ 1 — новая встаёт на место старой.
Условия: step2/PREREG_FIRE.md, раздел 3. Аргумент: папка с веткой состояния."""
import collections, gzip, json, math, os, subprocess, sys, time, warnings; warnings.simplefilter("ignore")
import numpy as np, requests
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
OUT = sys.argv[1] if len(sys.argv) > 1 else "state"; URL = os.environ.get("SKY_URL", "https://skin-monitor.onrender.com/sky/memory"); HB = (4, 16, 96); KEEP_D = 45; NOW = int(time.time())
LIVE = {"now-live": "Сейчас", "forecast-live": "Прогнозы", "minutes-live": "Живые минуты", "moment-live": "В моменте", "where-live": "Куда", "movie-live": "Стрелка", "deal-live": "Живая сделка", "calm-live": "Тихий скальп", "decide-live": "Решение"}; DAY = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t + 28800))
sh = lambda *a: subprocess.run(a, capture_output=True, text=True).stdout
def jl(p, d): return json.load(open(f"{OUT}/{p}")) if os.path.exists(f"{OUT}/{p}") else d
def js(p, d): json.dump(d, open(f"{OUT}/{p}", "w"), ensure_ascii=False, separators=(",", ":"), default=float)

# ── 1. память ──
def norm(m, r):
    """запись службы → общий вид или None"""
    if m == "Живые минуты":
        v = (r.get("и") or {}).get(str(r.get("h"))); return dict(id=f"м-{r['c']}-{r['t']}-{r.get('г')}", м=m, г=r.get("г"), c=r["c"], t=r["t"], T=r["t"] + 60 * r["h"], s=r.get("s"), итог=v[0]) if v else None
    if r.get("верно") is None and r.get("итог") is None: return None
    g = {"Сейчас": lambda: f"{r.get('г')}, {r.get('h')} мин", "Прогнозы": lambda: f"{r.get('вид')}, {r.get('h')} мин"}.get(m, lambda: r.get("голос") or r.get("имя") or ("сеть " + str(r.get("k")) if "k" in r else m))()
    s = r.get("s"); o = dict(id=f"{m}-{r.get('id') or (str(r.get('c')) + str(r.get('t')))}", м=m, г=g, c=r.get("c"), t=r.get("t"), T=r.get("до") or r.get("t2") or r.get("T") or (r["t"] + 60 * r["h"] if r.get("h") and r.get("t") else r.get("t")), s=s, p=r.get("p") if s != 0 or m in ("Прогнозы", "Сейчас") else None, верно=r.get("верно"), итог=r.get("итог") if r.get("итог") is not None else None, ход=r.get("ход"))
    if m == "Тихий скальп": o["итог"] = round((r.get("бп") or 0) / 1e4, 6)                          # у скальпа итог в базисных пунктах
    o = {k: v for k, v in o.items() if v is not None}; return [o | dict(id=f"{o['id']}-{k}", г=f"{r.get('w', '')} {k}".strip(), итог=v) for k, v in o["итог"].items() if isinstance(v, (int, float))] if isinstance(o.get("итог"), dict) else o
def gather():
    seen = jl("seen.json", {}); N = collections.defaultdict(list)
    for b, m in LIVE.items():
        subprocess.run(["git", "fetch", "-q", "--depth", "1", "origin", f"claude/{b}"]); h = sh("git", "rev-parse", "FETCH_HEAD").strip(); n = 0
        for f in sh("git", "ls-tree", "-r", h, "--name-only").split("\n"):
            if not f.endswith(".jsonl") or "log/" not in f or f.endswith("_pass.jsonl"): continue
            L = [l for l in sh("git", "show", f"{h}:{f}").split("\n") if l.strip()]; k = f"{b}:{f}"
            for l in L[seen.get(k, 0):]:
                try: r = norm(m, json.loads(l))
                except Exception: r = None
                for a in r if isinstance(r, list) else [r] if r else []: N[DAY(a.get("T") or a["t"])].append(a); n += 1
            seen[k] = len(L)
        print(f"{m}: новых записей {n}", flush=True)
    try: d = requests.get(URL, timeout=180); S = d.json().get("записи", []) if d.status_code == 200 else []; print("сервер: записей", len(S), "код", d.status_code)
    except Exception as e: S = []; print("сервер не ответил:", type(e).__name__)
    for r in S: N[DAY(r.get("T") or r.get("t") or NOW)].append(r)
    os.makedirs(f"{OUT}/memory", exist_ok=True); tot = jl("summary.json", {}); new = 0
    for d, R in N.items():
        p = f"{OUT}/memory/{d}.jsonl.gz"; old = [json.loads(l) for l in gzip.open(p, "rt")] if os.path.exists(p) else []; ids = {r["id"] for r in old}; A = []
        if not old and d < DAY(NOW - KEEP_D * 86400): continue                                    # уже свёрнуто в сводку
        for r in R:
            if r["id"] not in ids: ids.add(r["id"]); A.append(r)
        new += len(A)
        for r in A:
            t = tot.setdefault(f"{r['м']}|{r.get('г')}", dict(n=0, верно=0, p=0., с_p=0, итог=0., с_итогом=0)); t["n"] += 1; t["верно"] += int(r.get("верно") or 0)
            if r.get("p") is not None and r.get("верно") is not None: t["p"] += r["p"]; t["с_p"] += 1
            if r.get("итог") is not None: t["итог"] += r["итог"]; t["с_итогом"] += 1
        if A:
            with gzip.GzipFile(p, "wb", mtime=0) as f: f.write("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in old + A).encode())
    for f in os.listdir(f"{OUT}/memory"):
        if f[:10] < DAY(NOW - KEEP_D * 86400): os.remove(f"{OUT}/memory/{f}")
    js("seen.json", seen); js("summary.json", tot); print("в память добавлено", new, "дней", len(os.listdir(f"{OUT}/memory")))
    return [json.loads(l) for f in sorted(os.listdir(f"{OUT}/memory")) for l in gzip.open(f"{OUT}/memory/{f}", "rt")], tot

# ── 2. голоса ──
def voices(R):
    V = collections.defaultdict(list); o = []
    for r in R:
        if r.get("p") is not None and r.get("верно") is not None and 0 < r["p"] < 1: V[f"{r['м']}: {r.get('г')}"].append((r["t"], r["p"], int(r["верно"])))
    for k, v in V.items():
        if len(v) < 20: continue
        v.sort(); t, p, y = (np.array(a, float) for a in zip(*v)); x = np.log(p / (1 - p))[:, None]; c = len(v) * 2 // 3; e = dict(имя=k, n=len(v), говорил=round(p.mean(), 4), сбылось=round(y.mean(), 4))
        if len(v) >= 90 and 5 < y[:c].sum() < c - 5: m = LogisticRegression(C=1.).fit(x[:c], y[:c]); q = np.clip(m.predict_proba(x[c:])[:, 1], .01, .99); L = lambda a: -(y[c:] * np.log(a) + (1 - y[c:]) * np.log(1 - a)); d = L(np.clip(p[c:], .01, .99)) - L(q); e["честнее"] = round(float(d.mean()), 5); z = d.mean() / max(d.std() / math.sqrt(len(d)), 1e-9); e.update(поправка=[round(float(m.coef_[0, 0]), 4), round(float(m.intercept_[0]), 4)]) if z >= 1 else None
        o.append(e)
    return sorted(o, key=lambda e: -e["n"])

# ── 3. синоптик ──
def cod(v): return np.where(v == 1, 0, np.where(v == -1, 1, 2))
def logit(Z, y, k):
    """веса и сдвиги на все k ответов; ответа в прошлом не было — почти ноль"""
    c = np.unique(y)
    if k == 2: return dict(w=[[0.] * Z.shape[1]], b=[6. if c[0] else -6.]) if len(c) < 2 else (lambda m: dict(w=m.coef_.round(5).tolist(), b=m.intercept_.round(5).tolist()))(LogisticRegression(C=.05, max_iter=600).fit(Z, y))
    w, b = np.zeros((k, Z.shape[1])), np.full(k, -9.)
    if len(c) == 1: b[c[0]] = 0.
    else:
        m = LogisticRegression(C=.05, max_iter=600).fit(Z, y); W, B = (m.coef_, m.intercept_) if len(c) > 2 else (np.concatenate([-m.coef_ / 2, m.coef_ / 2]), np.concatenate([-m.intercept_ / 2, m.intercept_ / 2]))
        for i, a in enumerate(c): w[a], b[a] = W[i], B[i]
    return dict(w=w.round(5).tolist(), b=b.round(5).tolist())
def train(X, Y, lim):
    """простая модель, та же, что в проверке (step2/sky_b.py): сжатие C 0,05 и гребень 200"""
    f = lambda a: np.where(np.isfinite(a), a, 0.); mu, lo, hi = f(np.nanmedian(X, 0)), f(np.nanquantile(X, .01, axis=0)), f(np.nanquantile(X, .99, axis=0)); A = np.clip(np.where(np.isfinite(X), X, mu), lo, hi); S = StandardScaler().fit(A); Z = S.transform(A); T = {}; U = {}
    for j, N in enumerate(HB): g = Ridge(alpha=200).fit(Z, np.log(np.maximum(Y[:, 5, j], 1e-5))); T[str(N)] = dict(лонг=logit(Z, cod(Y[:, 2, j]), 3), шорт=logit(Z, cod(Y[:, 4, j]), 3), верх=logit(Z, Y[:, 6, j].astype(int), 2), низ=logit(Z, Y[:, 7, j].astype(int), 2), размах=dict(w=g.coef_.round(5).tolist(), b=round(float(g.intercept_), 5))); e = Y[:, 0, j]; U[str(N)] = [round(float(v), 4) for v in ((e < -.004).mean(), (np.abs(e) <= .004).mean(), (e > .004).mean())]
    t = cod(Y[:, 4, 2]) == 2; v = -Y[t, 0, 2]; M = dict(n=len(X), mu=mu.round(5).tolist(), lo=lo.round(5).tolist(), hi=hi.round(5).tolist(), m=S.mean_.round(6).tolist(), s=S.scale_.round(6).tolist(), задачи=T, обычно=U, срок_шорт=round(float(v.mean()), 5), срок_разброс=round(float(v.std()), 5)); q = out(M, X)["96"]; ev = q["шорт"][:, 0] * .116 - q["шорт"][:, 1] * .304 + q["шорт"][:, 2] * M["срок_шорт"]; M["порог"] = round(float(np.quantile(ev[lim][-1000:], 2 / 3)), 5); return M
def out(M, X):
    """прогноз модели на пачку случаев, та же арифметика, что на сервере (xsky.predict)"""
    a = lambda k: np.array(M[k]); Z = (np.clip(np.where(np.isfinite(X), X, a("mu")), a("lo"), a("hi")) - a("m")) / np.where(a("s") == 0, 1, a("s")); o = {}
    for N in HB:
        T = M["задачи"][str(N)]; r = {}
        for k in ("лонг", "шорт"): v = Z @ np.array(T[k]["w"]).T + np.array(T[k]["b"]); v = np.exp(v - v.max(1, keepdims=True)); r[k] = v / v.sum(1, keepdims=True)
        for k in ("верх", "низ"): r[k] = 1 / (1 + np.exp(-np.clip(Z @ np.array(T[k]["w"][0]) + T[k]["b"][0], -40, 40)))
        r["размах"] = np.exp(Z @ np.array(T["размах"]["w"]) + T["размах"]["b"]); o[str(N)] = r
    return o
def loss(P, Y):
    """потеря на случай за сутки: что первым, новый максимум, размах"""
    p = P["96"]; c = cod(Y[:, 4, 2]); u = Y[:, 6, 2]; w = np.clip(p["верх"], .01, .99); return -np.log(np.clip(p["шорт"][np.arange(len(c)), c], .01, 1)) - (u * np.log(w) + (1 - u) * np.log(1 - w)) + (np.log(p["размах"]) - np.log(np.maximum(Y[:, 5, 2], 1e-5))) ** 2
def lively(R):
    """живые случаи синоптика из памяти в том же виде, что архив"""
    X, Y, S, T, E = [], [], [], [], []
    for r in R:
        F = r.get("факт") or {}
        if r["м"] != "Синоптик" or not all(str(N) in F and "нет" not in F[str(N)] for N in HB): continue
        X.append([np.nan if v is None else v for v in r["x"]]); Y.append([[F[str(N)][k] for N in HB] for k in ("ход", "ход", "лонг", "шорт_ход", "шорт", "размах", "верх", "низ")]); S.append(r["г"]); T.append(r["t"]); E.append(r["г"] == "взлёт" or bool(r.get("одна")))
    return (np.array(X, float).reshape(-1, 54), np.array(Y, float).reshape(-1, 8, 3), np.array(S), np.array(T), np.array(E, bool))
def main():
    R, tot = gather(); z = np.load(f"{OUT}/base.npz"); X, Y, S, T, E = z["X"].astype(float), z["Y"].astype(float), z["S"].astype(str), z["T"], z["E"]; x, y, s, t, e = lively(R); old = jl("sky.json", {}); ghost = jl("ghost.json", {}); A = [np.concatenate(a) for a in ((X, x), (Y, y), (S, s), (T, t), (E, e))]; new = {}
    for k in ("взлёт", "костёр", "горит4"): g = A[2] == k; i = np.where(g)[0][np.argsort(A[3][g])]; new[k] = train(A[0][i], A[1][i], A[4][i] if A[4][i].sum() > 50 else np.ones(len(i), bool)); print(k, "случаев", g.sum(), "живых", int((s == k).sum()), "порог ожидания %.2f%%" % (100 * new[k]["порог"]))
    J = ghost.get("суд", []); done = {a[0] for a in J}
    for k in (ghost.get("сет") or {}):                                                            # тень прошлой ночи против действующей на случаях, которых тень не видела
        g = np.where((s == k) & (t > ghost["t"]))[0]; g = [i for i in g if f"{k}-{t[i]}-{x[i, 22]:.4f}" not in done]
        if g: a, b = loss(out(old["сет"][k], x[g]), y[g]), loss(out(ghost["сет"][k], x[g]), y[g]); J += [[f"{k}-{t[i]}-{x[i, 22]:.4f}", round(float(u), 4), round(float(v), 4)] for i, u, v in zip(g, a, b)]
    d = np.array([a[1] - a[2] for a in J]) if J else np.zeros(0); tt = float(d.mean() / max(d.std(ddof=1) / math.sqrt(len(d)), 1e-9)) if len(d) > 2 else 0.; win = len(d) >= 30 and d.mean() > 0 and tt >= 1; no = old.get("номер", 0)
    if not old.get("сет") or win: M, no, J = new, no + 1, []; why = "первая модель" if no == 1 else f"новая встала на место старой: лучше на {len(d)} свежих случаях"
    else: M = old["сет"]; why = f"новая ещё не доказала, что лучше: {len(d)} свежих случаев из 30" if len(d) < 30 else f"новая не лучше на {len(d)} свежих случаях, осталась старая"
    js("ghost.json", dict(t=NOW, сет=new, суд=J[-600:])); js("sky.json", dict(t=NOW, номер=no, суд_словами=why, сет=M, голоса=voices(R), память=dict(записей=int(sum(v["n"] for v in tot.values())), голосов=len(tot), модулей=sorted({k.split("|")[0] for k in tot})))); print(why, "| t %.1f" % tt); print("память:", {k: v["n"] for k, v in sorted(tot.items(), key=lambda a: -a[1]["n"])[:25]})
if __name__ == "__main__": main()
