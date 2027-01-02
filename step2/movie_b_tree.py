"""Кино, часть 2: деревья и сеть с памятью. Учёба 2022–2024, выбор февраль–ноябрь 2025. 2026 год не читается. PREREG_MOVIE.md. Аргументы: запуск, вид (gru|tree|mem)"""
import subprocess, sys; KIND = sys.argv[2]
if KIND == "gru": subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True)
from movie_lib import *
import json, pickle
D = load(sys.argv[1], "2022-01", "2025-11"); TR = D["M"] <= "2024-12"; VA = ~TR; rg = np.random.default_rng(7); os.makedirs("give", exist_ok=True); print("учёба", TR.sum(), "выбор", VA.sum(), flush=True); t_ = time.time()
MED = np.nanmedian(D["S"][TR], 0); D["S"] = np.where(np.isfinite(D["S"]), D["S"], MED); SM, SD = D["S"][TR].mean(0), D["S"][TR].std(0)+1e-6; n_s = len(D["STN"])
for a in range(0, len(D["C"]), 100000): np.nan_to_num(D["C"][a:a+100000], copy=False, posinf=0, neginf=0)
def sub(g): return {k: (v[g] if isinstance(v, np.ndarray) and len(v) == len(D["t"]) else v) for k, v in D.items()}
V = sub(VA); GR = {W: gross(V, W) for W in WS}
def judge(edge, lab, al=5):
    """edge[W]: ожидаемый ход в сторону + за границу W, событие × минута. Порог и граница — на выборе. → лучший (t) и таблица"""
    best = None; print("\\n "+lab)
    for W in WS:
        E = edge[W]; tc = np.corrcoef(E[:, 5], np.nan_to_num(GR[W][0][:, 5]-GR[W][1][:, 5]))[0, 1]
        for q in (.02, .05, .1, .2):
            th = np.nanquantile(np.abs(E), 1-q); side = np.where(np.abs(E) >= th, np.sign(E), 0).astype(np.int8); T = trades(V, side, W)
            if len(T["net"]) < 200: continue
            a = tt(T["net"], T["en"]); print("   граница %.0f%%, громких минут %.0f%% (порог %.2f%%): сделок %d четв. %d, верно %.1f%%, деньги %+.2f%% (t %+.1f), минута входа %.0f, вверх %.0f%%, связь на 5-й %.3f" % (100*W, 100*q, 100*th, len(T["net"]), a[2], 100*(T["r"] > 0).mean(), 100*a[0], a[1], np.median(T["m"]), 100*(T["s"] > 0).mean(), tc), flush=True)
            if best is None or a[1] > best[0]: best = (a[1], W, float(th), q, T)
    t, W, th, q, T = best; print("  лучшее на выборе: граница", W, "порог %.4f" % th); rep(V, T, W, lab+" (выбор)", al); E = edge[W]; L, S, _ = GR[W]
    print("  КРИВАЯ: вход на твёрдой минуте, самые громкие 10% этой минуты: "+" | ".join((lambda g, r, t0: "%d: верно %.1f%% %+.2f%% (t %+.1f)" % (m, 100*np.mean(r > 0), 100*tt(r-COST, t0)[0], tt(r-COST, t0)[1]))(*(lambda g: (g, np.where(E[g, m] > 0, L[g, m], S[g, m]), V["t"][g]))(np.where((np.abs(E[:, m]) >= np.quantile(np.abs(E[:, m]), .9)) & np.isfinite(L[:, m]))[0])) for m in (0, 1, 2, 3, 4, 5, 7, 10, 15, 20, 30)), flush=True)
    print("  КРИВАЯ: все бури подряд: "+" | ".join("%d: %.1f%%" % (m, 100*np.nanmean(np.where(E[:, m] > 0, L[:, m], S[:, m]) > 0)) for m in (0, 1, 2, 3, 5, 7, 10, 15, 20, 30)), flush=True); return best
def y_(X, W): L, S, _ = gross(X, W); return (L-S)/2
if KIND in ("tree", "mem"):
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    CN = D["CHN"]; USE = [i for i, n in enumerate(CN) if n != "от бури"]
    def snap(X, m, g=None):
        """накопленный кадр минуты m: суммы и средние за 1, 3, 5 минут, с начала бури, в буре и до неё"""
        C = (X["C"] if g is None else X["C"][g]).astype(np.float32); S = X["S"] if g is None else X["S"][g]; z = 31+m; o = [C[:, 13, z-1], C[:, 13, 30], C[:, 13, 26:z].max(1)-C[:, 13, z-1], C[:, 13, z-1]-C[:, 13, 26:z].min(1)]
        for a, b in ((z-1, z), (z-3, z), (z-5, z), (31, z) if m else (30, 31), (26, 31), (1, 26)): o += list(C[:, USE, a:b].mean(2).T)
        return np.column_stack(o+[S, np.full(len(S), m, np.float32)]).astype(np.float32)
    def fit(X, idx, W, it=200, n=900000):
        """по три случайные минуты от бури; вес — чтобы сто монет одной минуты не кричали хором"""
        ix = rg.choice(idx, min(n, 3*len(idx)), replace=len(idx)*3 > len(idx)); ms = rg.choice(31, len(ix)); A_, Y, WT = [], [], []; qh = (X["t"]//900).astype(np.int64); u, iv, ct = np.unique(qh, return_inverse=True, return_counts=True); w = 1/np.sqrt(ct[iv])
        yy = y_(X, W)
        for m in range(31): g = ix[ms == m]; y = yy[g, m]; k = np.isfinite(y); A_.append(snap(X, m, g[k])); Y.append(y[k]); WT.append(w[g[k]])
        return HGB(max_iter=it, learning_rate=.05, max_leaf_nodes=24, min_samples_leaf=800, l2_regularization=100., random_state=1).fit(np.concatenate(A_), np.concatenate(Y), sample_weight=np.concatenate(WT))
    if KIND == "tree":
        ED = {}
        for W in WS:
            M = fit(D, np.where(TR)[0], W); ED[W] = np.stack([M.predict(snap(V, m)) for m in range(31)], 1); pickle.dump(M, open(f"give/tree_{W}.pkl", "wb")); print("деревья", W, "за %.0f с" % (time.time()-t_), flush=True)
        b = judge(ED, "ДЕРЕВЬЯ на накопленном кадре"); np.savez_compressed("give/tree_va.npz", **{str(W): ED[W].astype(np.float32) for W in WS}); json.dump(dict(W=b[1], th=b[2], q=b[3], t=b[0]), open("give/tree.json", "w"))
    else:
        print("ПАМЯТЬ: учусь на последних k месяцах, судит следующий; граница 3%"); MS = sorted(set(D["M"])); VM = sorted(set(V["M"])); W = .03; res = {}
        for k in (3, 12, 99):
            E = np.zeros((len(V["t"]), 31), np.float32)
            for mo in VM: i = MS.index(mo); tr = np.isin(D["M"], MS[max(0, i-k-(1 if k < 99 else 0)):i-0][:-1] if False else MS[max(0, i-k):i]); tr &= D["t"] < V["t"][V["M"] == mo].min()-86400; M = fit(D, np.where(tr)[0], W, 150, 500000); g = np.where(V["M"] == mo)[0]; E[g] = np.stack([M.predict(snap(V, m, g)) for m in range(31)], 1)
            y = np.nan_to_num(y_(V, W)); day = (V["t"]//86400).astype(int); c = []
            for dd in np.unique(day): g = day == dd; a, b = E[g][:, 1:16:3].ravel(), y[g][:, 1:16:3].ravel(); c.append(np.corrcoef(a, b)[0, 1] if len(a) > 60 and a.std() > 0 else np.nan)
            c = np.array(c); c = c[np.isfinite(c)]; print("  помнит %s месяцев: связь с исходом внутри суток %.4f (t %.1f)" % (k if k < 99 else "все", c.mean(), c.mean()/(c.std()/math.sqrt(len(c)))), flush=True); res[k] = c.mean()
            for q in (.05, .1, .2): th = np.quantile(np.abs(E), 1-q); rep(V, trades(V, np.where(np.abs(E) >= th, np.sign(E), 0).astype(np.int8), W), W, f"помнит {k if k < 99 else 'все'}, громких {100*q:.0f}%")
        print("лучше помнит", max(res, key=res.get))
if KIND == "gru":
    import torch, torch.nn as nn; torch.set_num_threads(4); torch.manual_seed(1)
    nc = len(D["CHN"]); CM = np.array([D["C"][TR][::37, i].astype(np.float32).mean() for i in range(nc)]); CD = np.array([D["C"][TR][::37, i].astype(np.float32).std() for i in range(nc)])+1e-3
    def lab(X, W): L, S, M = gross(X, W); return np.where(~np.isfinite(L), -1, np.where((M < 240) & (L > 0), 0, np.where((M < 240) & (S > 0), 1, 2))).astype(np.int64)
    class Net(nn.Module):
        """кадры по минутам + кто эта монета и какая ситуация; K специалистов и тот, кто решает, кого слушать"""
        def __init__(z, h=64, K=4, drop=.1):
            super().__init__(); z.s = nn.Sequential(nn.Linear(n_s, 32), nn.SiLU(), nn.Linear(32, 32)); z.i = nn.Linear(nc+32, 48); z.g = nn.GRU(48, h, batch_first=True); z.dr = nn.Dropout(drop); z.ex = nn.Linear(h+32, K*10); z.ga = nn.Linear(h+32, K); z.K = K
        def forward(z, x, s):
            e = z.s(s); e2 = e[:, None].expand(-1, x.shape[1], -1); o, _ = z.g(torch.nn.functional.silu(z.i(torch.cat([x, e2], 2)))); o = z.dr(torch.cat([o, e2], 2)[:, 30:]); y = z.ex(o).view(*o.shape[:2], z.K, 10); w = torch.softmax(z.ga(o), -1)[..., None]; return (y*w).sum(2), w[..., 0]
    CT = torch.from_numpy(D["C"]); ST = torch.from_numpy(((D["S"]-SM)/SD).clip(-6, 6).astype(np.float32)); cm, cd = torch.tensor(CM, dtype=torch.float32), torch.tensor(CD, dtype=torch.float32); Y = torch.from_numpy(np.stack([lab(D, W) for W in WS], 2)); YR = torch.from_numpy(np.clip(np.nan_to_num(y_(D, .05))/.05, -2, 2).astype(np.float32)); qh = (D["t"]//900).astype(np.int64); u, iv, ct = np.unique(qh, return_inverse=True, return_counts=True); WT = torch.from_numpy((1/np.sqrt(ct[iv])).astype(np.float32)); WT /= WT[torch.from_numpy(TR)].mean(); XB = lambda i: (((CT[i].float().transpose(1, 2)-cm)/cd).clamp(-8, 8), ST[i]); ce = nn.CrossEntropyLoss(reduction="none", ignore_index=-1)
    def loss_(y, i): l = sum(ce(y[..., 3*k:3*k+3].reshape(-1, 3), Y[i][:, :, k].reshape(-1)).view(len(i), 31).mean(1) for k in range(3))/3+.3*nn.functional.smooth_l1_loss(y[..., 9], YR[i], reduction="none").mean(1); return (l*WT[i]).mean()
    itr, iva = np.where(TR)[0], np.where(VA)[0]
    def prob(net, idx):
        net.eval(); P = []
        with torch.no_grad():
            for a in range(0, len(idx), 8192): y, w = net(*XB(torch.from_numpy(idx[a:a+8192]))); P.append(torch.stack([torch.softmax(y[..., 3*k:3*k+3], -1) for k in range(3)], 2).numpy().astype(np.float32))
        return np.concatenate(P)
    NETS = []; base = None
    for seed in (1, 2, 3):
        torch.manual_seed(seed); r2 = np.random.default_rng(seed); net = Net(); op = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=.02); EP = 6; nb = len(itr)//1024; sch = torch.optim.lr_scheduler.OneCycleLR(op, 2e-3, total_steps=EP*nb+1); bb = None
        for ep in range(EP):
            net.train(); p = r2.permutation(itr); tl = 0
            for a in range(nb): i = torch.from_numpy(p[a*1024:a*1024+1024]); op.zero_grad(); y, _ = net(*XB(i)); l = loss_(y, i); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); op.step(); sch.step(); tl += l.item()
            net.eval()
            with torch.no_grad(): vl = float(np.mean([loss_(net(*XB(torch.from_numpy(iva[a:a+8192])))[0], torch.from_numpy(iva[a:a+8192])).item() for a in range(0, len(iva), 8192)]))
            print("  сеть", seed, "круг", ep+1, "учёба %.5f выбор %.5f" % (tl/nb, vl), "за %.0f с" % (time.time()-t_), flush=True)
            if bb is None or vl < bb[0]: bb = (vl, {k: v.clone() for k, v in net.state_dict().items()})
        net.load_state_dict(bb[1]); NETS.append(net)
    PV = np.mean([prob(n, iva) for n in NETS], 0); ED = {W: W*(PV[:, :, k, 0]-PV[:, :, k, 1]) for k, W in enumerate(WS)}; b = judge(ED, "СЕТЬ С ПАМЯТЬЮ (среднее трёх)", 10)
    print("  честность на выборе (граница 3%): "+" | ".join("говорит %.0f → сбылось %.1f (n %d)" % (100*q.mean(), 100*y.mean(), len(q)) for lo, hi in ((.5, .52), (.52, .55), (.55, .6), (.6, .7), (.7, 1)) for q, y in [(lambda pu, pd, Yv: (lambda c, hit, g: (c[g], hit[g]))(np.maximum(pu, pd)/(pu+pd), np.where(pu > pd, Yv == 0, Yv == 1), (Yv < 2) & (Yv >= 0) & (np.maximum(pu, pd)/(pu+pd) >= lo) & (np.maximum(pu, pd)/(pu+pd) < hi)))(PV[:, :, 1, 0], PV[:, :, 1, 1], Y[iva][:, :, 1].numpy())] if len(q) > 200))
    torch.save([n.state_dict() for n in NETS], "give/gru.pt"); np.savez("give/gru_norm.npz", MED=MED, SM=SM, SD=SD, CM=CM, CD=CD); np.savez_compressed("give/gru_va.npz", P=PV.astype(np.float16)); json.dump(dict(W=b[1], th=b[2], q=b[3], t=b[0]), open("give/gru.json", "w"))
print("конец за %.0f с" % (time.time()-t_))
