"""Кино, часть 5: ЗАКРЫТОЕ ВРЕМЯ, январь–декабрь 2026, открываю один раз. Модели, границы и пороги заморожены на выборе (2025). PREREG_MOVIE.md. Аргументы: запуск кино, запуск деревьев, запуск сети"""
import subprocess, sys; subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True)
from movie_lib import *
import json, pickle, torch, torch.nn as nn
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
R0, RT, RG = sys.argv[1:4]; fetch(int(RT), "movie_b_tree", "mt"); fetch(int(RG), "movie_b_gru", "mg"); g1 = lambda d, n: glob.glob(d+"/**/"+n, recursive=True)[0]; BT, BG = json.load(open(g1("mt", "tree.json"))), json.load(open(g1("mg", "gru.json"))); NZ = np.load(g1("mg", "gru_norm.npz")); D = load(R0, "2022-01", "2026-12"); HO = D["M"] >= "2026-01"; t_ = time.time(); print("всего бурь", len(HO), "закрытое время", HO.sum(), "заморожено: деревья", BT, "сеть", BG, flush=True)
D["S"] = np.where(np.isfinite(D["S"]), D["S"], NZ["MED"]).astype(np.float32)
for a in range(0, len(D["C"]), 100000): np.nan_to_num(D["C"][a:a+100000], copy=False, posinf=0, neginf=0)
V = {k: (v[HO] if isinstance(v, np.ndarray) and len(v) == len(D["t"]) else v) for k, v in D.items()}; CN = D["CHN"]; USE = [i for i, n in enumerate(CN) if n != "от бури"]; n_s = len(D["STN"]); nc = len(CN); os.makedirs("give", exist_ok=True)
def snap(X, m, g=None):
    C = (X["C"] if g is None else X["C"][g]).astype(np.float32); S = X["S"] if g is None else X["S"][g]; z = 31+m; o = [C[:, 13, z-1], C[:, 13, 30], C[:, 13, 26:z].max(1)-C[:, 13, z-1], C[:, 13, z-1]-C[:, 13, 26:z].min(1)]
    for a, b in ((z-1, z), (z-3, z), (z-5, z), (31, z) if m else (30, 31), (26, 31), (1, 26)): o += list(C[:, USE, a:b].mean(2).T)
    return np.column_stack(o+[S, np.full(len(S), m, np.float32)]).astype(np.float32)
class Net(nn.Module):
    def __init__(z, h=64, K=4, drop=.1):
        super().__init__(); z.s = nn.Sequential(nn.Linear(n_s, 32), nn.SiLU(), nn.Linear(32, 32)); z.i = nn.Linear(nc+32, 48); z.g = nn.GRU(48, h, batch_first=True); z.dr = nn.Dropout(drop); z.ex = nn.Linear(h+32, K*10); z.ga = nn.Linear(h+32, K); z.K = K
    def forward(z, x, s):
        e = z.s(s); e2 = e[:, None].expand(-1, x.shape[1], -1); o, _ = z.g(torch.nn.functional.silu(z.i(torch.cat([x, e2], 2)))); o = z.dr(torch.cat([o, e2], 2)[:, 30:]); y = z.ex(o).view(*o.shape[:2], z.K, 10); w = torch.softmax(z.ga(o), -1)[..., None]; return (y*w).sum(2), w[..., 0]
SD_ = torch.load(g1("mg", "gru.pt")); NETS = []
for s in SD_: n = Net(); n.load_state_dict(s); n.eval(); NETS.append(n)
def gru(X):
    cm, cd = torch.tensor(NZ["CM"], dtype=torch.float32), torch.tensor(NZ["CD"], dtype=torch.float32); ST = torch.from_numpy(((X["S"]-NZ["SM"])/NZ["SD"]).clip(-6, 6).astype(np.float32)); C = torch.from_numpy(X["C"]); o, GA = [], []
    with torch.no_grad():
        for a in range(0, len(ST), 8192):
            x = ((C[a:a+8192].float().transpose(1, 2)-cm)/cd).clamp(-8, 8); q = [n(x, ST[a:a+8192]) for n in NETS]; o.append(np.mean([torch.stack([torch.softmax(y[..., 3*k:3*k+3], -1) for k in range(3)], 2).numpy() for y, _ in q], 0).astype(np.float32)); GA.append(q[0][1].numpy()[:, ::10].astype(np.float16))
    return np.concatenate(o), np.concatenate(GA)
MT = pickle.load(open(g1("mt", "tree_%s.pkl" % BT["W"]), "rb")); ET = np.stack([MT.predict(snap(V, m)) for m in range(31)], 1); PG, GA = gru(V); kW = WS.index(BG["W"]); EG = BG["W"]*(PG[:, :, kW, 0]-PG[:, :, kW, 1]); print("прогнозы готовы за %.0f с" % (time.time()-t_), flush=True)
day = (V["t"]//86400).astype(int)
def cc(a, b):
    k = np.isfinite(a) & np.isfinite(b); o = [np.corrcoef(a[q], b[q])[0, 1] for d in np.unique(day[k]) for q in [k & (day == d)] if q.sum() > 40 and a[q].std() > 0]; o = np.array(o); return "%.4f (t %.1f)" % (o.mean(), o.mean()/(o.std()/math.sqrt(len(o))+1e-9))
def side(E, th): return np.where(np.abs(E) >= th, np.sign(E), 0).astype(np.int8)
def look(nm, E, W, th, main):
    L, S, Mn = gross(V, W); y = (L-S)/2; print("\n===", nm, "граница ±%.0f%%, порог %.3f%%" % (100*W, 100*th)); T = trades(V, side(E, th), W); rep(V, T, W, nm+(" — ГЛАВНЫЙ" if main else ""), 20, full=True)
    for q in (.02, .05, .1): rep(V, trades(V, side(E, np.quantile(np.abs(E), 1-q)), W), W, "  громкие %.0f%% этого времени" % (100*q))
    print("  КРИВАЯ все бури: "+" | ".join("%d: %.1f%% %+.2f%%" % (m, 100*tt((r > 0).astype(float), V["t"])[0], 100*tt(r-COST, V["t"])[0]) for m in (0, 1, 2, 3, 5, 7, 10, 15, 20, 30) for r in [np.where(E[:, m] > 0, L[:, m], S[:, m])]))
    print("  КРИВАЯ громкие 10%: "+" | ".join("%d: %.1f%% (по четв. %.1f) %+.2f%% t %+.1f" % (m, 100*np.nanmean(r > 0), 100*tt((r > 0).astype(float), V["t"][g])[0], 100*tt(r-COST, V["t"][g])[0], tt(r-COST, V["t"][g])[1]) for m in (0, 1, 2, 3, 5, 7, 10, 15, 20, 30) for g in [np.where((np.abs(E[:, m]) >= np.quantile(np.abs(E[:, m]), .9)) & np.isfinite(L[:, m]))[0]] for r in [np.where(E[g, m] > 0, L[g, m], S[g, m])]))
    print("  связь с исходом внутри суток: "+" | ".join("%d: %s, прогноз первой минуты %s, только новое %s" % (m, cc(E[:, m], y[:, m]), cc(E[:, 0], y[:, m]), cc(E[:, m]-E[:, 0], y[:, m])) for m in (1, 5, 15, 30)))
    c = np.abs(E[:, ::5]).ravel(); r = np.where(E > 0, L, S)[:, ::5].ravel(); tq = np.repeat(V["t"], E[:, ::5].shape[1]); print("  обещал → вышло (до издержек, по четвертям): "+" | ".join("%+.2f → %+.2f%% верно %.0f" % (100*c[g].mean(), 100*tt(r[g], tq[g])[0], 100*np.nanmean(r[g] > 0)) for a, b in zip((0, .5, .8, .95, .99), (.5, .8, .95, .99, 1)) for g in [(c >= np.quantile(c, a)) & (c <= np.quantile(c, b))]))
    if T is not None and len(T["net"]) > 30:
        d = (T["en"]//86400).astype(int); u, j = np.unique(d, return_inverse=True); sm = np.bincount(j, T["net"]); o = np.argsort(-sm); print("  лучшие дни: "+", ".join("%s %d сд. %+.2f%% вверх %.0f%%" % (time.strftime("%m-%d", time.gmtime(u[i]*86400)), (j == i).sum(), 100*T["net"][j == i].mean(), 100*(T["s"][j == i] > 0).mean()) for i in o[:5])+" | худшие: "+", ".join("%s %d сд. %+.2f%%" % (time.strftime("%m-%d", time.gmtime(u[i]*86400)), (j == i).sum(), 100*T["net"][j == i].mean()) for i in o[-3:])); mo = V["M"][T["i"]]; print("  по месяцам: "+", ".join("%s %+.2f%% (%d)" % (q[5:], 100*T["net"][mo == q].mean(), (mo == q).sum()) for q in sorted(set(mo))))
        # стрелка перевернулась при открытой сделке: что осталось прежней стороне
        fl = np.sign(E[T["i"]]) == -T["s"][:, None]; fl &= np.arange(31)[None] > T["m"][:, None]; h = fl.any(1); f1 = fl.argmax(1); g = np.where(h & (T["ex"] > T["en"]+60*(f1-T["m"])))[0]; r = np.where(T["s"][g] > 0, L[T["i"][g], f1[g]], S[T["i"][g], f1[g]]); print("  переворот при открытой сделке: %d из %d, остаток прежней стороны с этой минуты %+.2f%% (t %+.1f)" % (len(g), len(T["net"]), 100*tt(r, T["en"][g])[0], tt(r, T["en"][g])[1]))
    return T
main = "сеть" if BG["t"] >= BT["t"] else "деревья"; TT = look("ДЕРЕВЬЯ (учёба 2022–2024)", ET, BT["W"], BT["th"], main == "деревья"); TG = look("СЕТЬ С ПАМЯТЬЮ (учёба 2022–2024)", EG, BG["W"], BG["th"], main == "сеть")
print("\nчестность сети (граница %.0f%%), по четвертям: " % (100*BG["W"])+" | ".join("говорит %.0f → сбылось %.1f (четв. %d)" % (100*c[g].mean(), 100*a[0], a[2]) for L, S, M_ in [gross(V, BG["W"])] for pu, pd in [(PG[:, :, kW, 0], PG[:, :, kW, 1])] for c, hit, ok in [(np.maximum(pu, pd)/(pu+pd), np.where(pu > pd, L, S) > 0, (M_ < 240) & np.isfinite(L))] for lo, hi in ((.5, .52), (.52, .55), (.55, .6), (.6, .65), (.65, .7), (.7, 1)) for g in [ok & (c >= lo) & (c < hi)] if g.sum() > 300 for a in [tt(hit[g].astype(float), np.repeat(V["t"][:, None], 31, 1)[g])]))
print("специалисты: доля внимания "+", ".join("%.0f%%" % (100*x) for x in GA.astype(np.float32).mean((0, 1))))
print("\n=== СОПЕРНИКИ: простые правила"); af = V["aft"]
for W in (.03, .05):
    for m, a in ((5, .01), (5, .02), (15, .01), (15, .02)): s1 = np.where(np.abs(af[:, m]) >= a, np.sign(af[:, m]), 0).astype(np.int8); rep(V, trades(V, at_minute(s1, m), W), W, "±%.0f%%: за ходом первых %d минут от %.0f%%" % (100*W, m, 100*a))
    dn = (V["d"] < 0) & (af[:, 5] < 0); rep(V, trades(V, at_minute(np.where(dn, -1, 0).astype(np.int8), 5), W), W, "±%.0f%%: буря вниз, подтвердилась за 5" % (100*W))
k = V["sit"] == SN.index("обвал без продавцов"); print("\n=== ВТОРАЯ ДОГАДКА (записана до открытия): только «обвал без продавцов», громкие 10% ситуации на выборе"); E2 = np.load(g1("mt", "tree_va.npz"))["0.05"]; X2 = load(R0, "2025-02", "2025-11"); th2 = np.quantile(np.abs(E2[X2["sit"] == SN.index("обвал без продавцов")]), .9); del X2; E5 = ET if BT["W"] == .05 else None
if E5 is not None: rep(V, trades(V, side(E5, th2)*k[:, None], .05), .05, "обвал без продавцов, порог %.2f%%" % (100*th2), 20)
print("\n=== УЧИТСЯ КАЖДЫЙ МЕСЯЦ ЗАНОВО, помнит всё (деревья ±5%)", flush=True); rg = np.random.default_rng(7); Y5 = (lambda L, S, _: (L-S)/2)(*gross(D, .05)); qh = (D["t"]//900).astype(np.int64); _, iv, ct = np.unique(qh, return_inverse=True, return_counts=True); wq = 1/np.sqrt(ct[iv]); EM = np.zeros_like(ET)
for mo in sorted(set(V["M"])):
    gv = np.where(V["M"] == mo)[0]; tr = np.where(D["t"] < V["t"][gv].min()-86400)[0]; ix = rg.choice(tr, 700000); ms = rg.choice(31, len(ix)); A, y, w = [], [], []
    for m in range(31): g = ix[ms == m]; g = g[np.isfinite(Y5[g, m])]; A.append(snap(D, m, g)); y.append(Y5[g, m]); w.append(wq[g])
    M = HGB(max_iter=150, learning_rate=.05, max_leaf_nodes=24, min_samples_leaf=800, l2_regularization=100., random_state=1).fit(np.concatenate(A), np.concatenate(y), sample_weight=np.concatenate(w)); EM[gv] = np.stack([M.predict(snap(V, m, gv)) for m in range(31)], 1)
TM = look("ДЕРЕВЬЯ, каждый месяц заново", EM, .05, BT["th"] if BT["W"] == .05 else float(np.quantile(np.abs(EM), 1-BT["q"])), False); pickle.dump(M, open("give/tree_last.pkl", "wb"))
np.savez_compressed("give/closed.npz", ET=ET.astype(np.float16), EG=EG.astype(np.float16), EM=EM.astype(np.float16)); print("конец за %.0f с" % (time.time()-t_))
