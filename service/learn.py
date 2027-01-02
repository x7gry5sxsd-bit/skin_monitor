"""НОЧНАЯ УЧЁБА СТРЕЛКИ. Каждую ночь лес растёт заново: история бурь 2022–2026 плюс всё живое кино. Три памяти: «старое» (без живого), «всё» (живое наравне) и «свежее громче» (живое весит в десять раз больше).
Какой верить, решает следующий день: каждая ночь сначала судит вчерашние леса на буре, которой они не видели. Работает рядом со службой, вполсилы, без ключей; отдельная программа, чтобы не мешать слушать."""
import glob, io, json, math, os, subprocess, sys, time, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DIR = "state/forest"; MEM = {"старое": 0., "всё": 1., "свежее громче": 10.}; REPO = os.environ.get("GITHUB_REPOSITORY", "x7gry5sxsd-bit/skin_monitor")
def films(since=0, d="log"):
    """живое кино с известным концом → кадры, кто, время, минута, итог в пользу «вверх»"""
    X, S, T, M, Y = [], [], [], [], []
    for f in sorted(glob.glob(d+"/*_kino.npz")):
        try: z = np.load(f); A, B, I, O = z["X"], z["S"], z["id"], z["исход"]
        except Exception: continue
        for a, b, i, o in zip(A, B, I, O):
            t = int(str(i).rsplit("-", 1)[1])
            if t < since: continue
            for q in json.loads(str(o)):
                if q.get("L") is not None and np.isfinite(a[30+q["m"]]).any(): X.append(a[:31+q["m"]]); S.append(b); T.append(t); M.append(q["m"]); Y.append((q["L"]-q["S"])/2)
    return X, np.array(S, float), np.array(T), np.array(M, int), np.array(Y, float)
def table(B, F):
    """строки леса из живого кино"""
    X, S, T, M, Y = F; o = np.zeros((len(X), B.nf), np.float32)
    for m in np.unique(M): g = np.where(M == m)[0]; o[g] = B.snap(np.stack([X[i] for i in g]), B.full(S[g]), int(m))
    return o
def weight(T):
    """сто монет одной четверти часа не кричат хором"""
    _, j, c = np.unique(T//900, return_inverse=True, return_counts=True); return 1/np.sqrt(c[j])
def grow(A, y, w, it=200):
    from sklearn.ensemble import HistGradientBoostingRegressor as H
    return plain(H(max_iter=it, learning_rate=.05, max_leaf_nodes=24, min_samples_leaf=800 if len(A) > 50000 else 40, l2_regularization=100., random_state=1).fit(A, y, sample_weight=w))
def plain(M):
    """лес → обычные таблицы, которые служба читает без учебника"""
    Q = {k: [] for k in ("root", "feat", "thr", "left", "right", "val", "nan", "leaf")}; o = 0
    for p in M._predictors:
        n = p[0].nodes; lf = n["is_leaf"].astype(bool); r = np.arange(len(n)); Q["root"].append(o)
        for k, v in (("feat", np.where(lf, 0, n["feature_idx"])), ("thr", np.where(lf, 0., n["num_threshold"])), ("left", np.where(lf, r, n["left"])+o), ("right", np.where(lf, r, n["right"])+o), ("val", n["value"]), ("nan", n["missing_go_to_left"].astype(bool)), ("leaf", lf)): Q[k].append(v)
        o += len(n)
    return {**{k: np.array(v) if k == "root" else np.concatenate(v) for k, v in Q.items()}, "b0": float(np.ravel(M._baseline_prediction)[0])}
def base():
    """таблица истории: собрана step2/movie_g.py, лежит вложением в том запуске"""
    import requests
    J = json.load(open(os.path.join(HERE, "brain.json"), encoding="utf-8")); H = {"Authorization": "Bearer "+os.environ.get("GH_TOKEN", ""), "Accept": "application/vnd.github+json"}; r = requests.get(f"https://api.github.com/repos/{REPO}/actions/runs/{J['таблица']}/artifacts", headers=H, timeout=30).json(); a = next(x for x in r["artifacts"] if x["name"] == "movie_g"); b = requests.get(a["archive_download_url"], headers=H, timeout=600).content; z = zipfile.ZipFile(io.BytesIO(b)); return np.load(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith("base.npz")))))
def load(k):
    p = f"{DIR}/{k}.npz"
    if not os.path.exists(p): return None
    z = np.load(p); return {n: (float(z[n]) if n == "b0" else z[n]) for n in z.files}
def night(B, J, F, H, now):
    """сначала суд, потом учёба"""
    X, S, T, M, Y = F; J.setdefault("счёт", dict.fromkeys(MEM, 0.)); J.setdefault("ночей", 0); g = T >= J.get("до", 1e18) if len(T) else np.zeros(0, bool)
    if len(T): A = table(B, F); w = weight(T)
    if g.sum() and len(set((T[g]//900).tolist())) >= 20:
        for k in MEM: t = load(k); J["счёт"][k] += float((w[g]*((B.wood(A[g].astype(float), t)-Y[g])**2-Y[g]**2)).sum()/w[g].sum()*1e4)
        J["ночей"] += 1
    os.makedirs(DIR, exist_ok=True)
    for k, v in MEM.items():
        if v == 0 and load(k): continue                                                          # «старое» растить заново незачем
        a = (H["A"].astype(np.float32), H["y"], H["w"]) if not v or not len(T) else (np.concatenate([H["A"].astype(np.float32), A]), np.concatenate([H["y"], Y]), np.concatenate([H["w"], v*w])); np.savez_compressed(f"{DIR}/n_{k}.npz", **grow(*a)); os.replace(f"{DIR}/n_{k}.npz", f"{DIR}/{k}.npz"); del a
    J.update(до=int(now), учился=int(now)//86400, фильмов=len(set(T.tolist())) if len(T) else 0, строк=int(len(T)), помнит=min(J["счёт"], key=J["счёт"].get) if J["ночей"] >= 5 else "всё"); return J
def main():
    os.nice(19); time.sleep(240); import movie as V; B = V.Mind(); p = "state/forest.json"; end = time.time()+int(os.environ.get("SEC", "19800"))-1500; inst = 0
    while time.time() < end:
        J = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
        if J.get("учился") != int(time.time())//86400 and time.time() % 86400 > 600:
            try:
                if not inst: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "scikit-learn"], check=True); inst = 1
                t = time.time(); J = night(B, J, films(), base(), time.time()); J["минут"] = round((time.time()-t)/60, 1); os.makedirs("state", exist_ok=True); json.dump(J, open(p+".n", "w", encoding="utf-8"), ensure_ascii=False); os.replace(p+".n", p); print("учёба:", J, flush=True)
            except Exception as e: print("учёба не удалась:", repr(e)[:300], flush=True); time.sleep(1800)
        time.sleep(300)
if __name__ == "__main__": main()
