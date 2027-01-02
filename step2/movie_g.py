"""Кино, часть 6: вынуть мозг для живой службы. Деревья и сеть → обычные таблицы, поправка «ход → шанс» по прогнозам 2026 года, кривая истории; сверка живого кода с обученными моделями. Аргументы: кино, деревья, сеть, закрытое, какой лес (tree|last)"""
import subprocess, sys; subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True); subprocess.run("git fetch -q --depth 1 origin claude/movie-live && rm -rf /tmp/live && mkdir /tmp/live && git archive FETCH_HEAD service | tar x -C /tmp/live", shell=True, check=True)
from movie_lib import *
import json, pickle, torch; R0, RT, RG, RC, KIND = sys.argv[1:6]
for r, n, d in ((RT, "movie_b_tree", "mt"), (RG, "movie_b_gru", "mg"), (RC, "movie_c", "mc")): fetch(int(r), n, d)
g1 = lambda d, n: glob.glob(d+"/**/"+n, recursive=True)[0]; BT = json.load(open(g1("mt", "tree.json"))); NZ = np.load(g1("mg", "gru_norm.npz")); Z = np.load(g1("mc", "closed.npz")); W = BT["W"]; E = Z["EM" if KIND == "last" else "ET"].astype(np.float32); M = pickle.load(open(g1("mc", "tree_last.pkl") if KIND == "last" else g1("mt", f"tree_{W}.pkl"), "rb")); V = load(R0, "2026-01", "2026-12"); L, S, _ = gross(V, W); print("бурь", len(L), "лес", KIND, flush=True)
# лес → таблица
Q = dict(root=[], feat=[], thr=[], left=[], right=[], val=[], nan=[], leaf=[]); o = 0
for p in M._predictors:
    n = p[0].nodes; Q["root"].append(o); lf = n["is_leaf"].astype(bool); Q["feat"].append(np.where(lf, 0, n["feature_idx"])); Q["thr"].append(np.where(lf, 0., n["num_threshold"])); Q["left"].append(np.where(lf, np.arange(len(n)), n["left"])+o); Q["right"].append(np.where(lf, np.arange(len(n)), n["right"])+o); Q["val"].append(n["value"]); Q["nan"].append(n["missing_go_to_left"].astype(bool)); Q["leaf"].append(lf); o += len(n)
T = {"t_"+k: np.array(v) if k == "root" else np.concatenate(v) for k, v in Q.items()}; G = {f"{i}|{k}": v.numpy().astype(np.float32) for i, s in enumerate(torch.load(g1("mg", "gru.pt"))) for k, v in s.items()}
# ход → шанс верха: четверть часа — один случай
ms = [0, 5, 10, 15, 20, 30]; y = (L[:, ms] > S[:, ms]).astype(float); ok = np.isfinite(L[:, ms]); x = E[:, ms]/W; tq = np.repeat(V["t"][:, None], len(ms), 1)[ok]; x, y = x[ok], y[ok]; u, iv, ct = np.unique((tq//900).astype(int), return_inverse=True, return_counts=True); w = 1/ct[iv]; A = np.column_stack([np.ones(len(x)), x]); th = np.zeros(2)
for _ in range(30): p = 1/(1+np.exp(-A@th)); th = th-np.linalg.solve((A*(w*p*(1-p))[:, None]).T@A, A.T@(w*(p-y)))
p = 1/(1+np.exp(-A@th)); print("поправка", th, "| говорит → сбылось: "+" | ".join("%.1f → %.1f (четв. %d)" % (100*c[g].mean(), 100*a[0], a[2]) for c, h in [(np.maximum(p, 1-p), (y > .5) == (p > .5))] for lo, hi in ((.5, .52), (.52, .55), (.55, .6), (.6, .7), (.7, 1)) for g in [(c >= lo) & (c < hi)] if g.sum() > 200 for a in [tt(h[g].astype(float), tq[g])]))
K = [[m, round(100*tt((r > 0).astype(float), V["t"])[0], 1), round(100*tt(r-COST, V["t"])[0], 2)] for m in (0, 1, 2, 3, 5, 7, 10, 15, 20, 30) for r in [np.where(E[:, m] > 0, L[:, m], S[:, m])]]; print("кривая", K)
J = dict(сетей=3, граница=W, границы=list(WS), порог=BT["th"], специалистов=4, основа=float(np.ravel(M._baseline_prediction)[0]), поправка=[float(a) for a in th], кто=V["STN"], лес=KIND, деревьев=len(M._predictors), история=dict(кривая=K, текст="")); d = "out/movie_g"; os.makedirs(d, exist_ok=True); np.savez_compressed(d+"/brain.npz", **{k: NZ[k] for k in ("MED", "SM", "SD", "CM", "CD")}, **T, **G); json.dump(J, open(d+"/brain.json", "w", encoding="utf-8"), ensure_ascii=False)
# живой код против обученных моделей
sys.path.insert(0, "/tmp/live/service"); import movie as LV; B = LV.Mind(d); assert list(LV.CHN) == V["CHN"]; rg = np.random.default_rng(5); ix = rg.choice(len(V["t"]), 300, replace=False); e1 = []; e2 = []
for m in (0, 7, 30): X = V["C"][ix][:, :, :31+m].transpose(0, 2, 1); e1.append(np.abs(B.wood(B.snap(X, B.full(V["S"][ix]), m))-E[ix, m]).max())
PG = Z["EG"]
for m in (0, 12): X = B.eye(V["C"][ix][:, :, :31+m].transpose(0, 2, 1)); q, _, _ = B.run(X, B.fix(V["S"][ix])); e2.append(np.abs(W*(q[:, 0]-q[:, 1])-PG[ix, m]).max())
print("живой код против истории: деревья, наибольшая разница", e1, "| сеть", e2, "| размер мозга, КБ", os.path.getsize(d+"/brain.npz")//1000, "+ узлов", o)
