"""Мозг день за днём: голоса изменений сверх монетки по расстояниям, память H, деньги. PREREG_MOMENT.md, разделы 3 и 5"""
import sys; from two_lib import *
fetch(int(sys.argv[1]), "scan-*", "mo"); FS = sorted((f for f in glob.glob("mo/**/mom_*.npz", recursive=True) if f[-11:-4] >= "2026-07"), key=lambda f: f[-11:-4]); Z = [np.load(f) for f in FS]; FN = sorted({str(x) for z in Z for x in z["FN"]}); X0 = np.concatenate([np.stack([z["X"][:, list(z["FN"]).index(n)] if n in z["FN"] else np.full(len(z["X"]), np.nan) for n in FN], 1) for z in Z]); O0 = np.concatenate([z["O"] for z in Z]); HS = (1, 3, 7, 14, 30, 60, 9999); CNT = 0
def ct(x, d): u, iv = np.unique(d, return_inverse=True); s = np.bincount(iv, x-x.mean()); return x.mean()/max(math.sqrt((s**2).sum())/len(x), 1e-12) if len(x) > 5 else 0.
sig = lambda x: 1/(1+np.exp(-np.clip(x, -30, 30))); lgt = lambda p: np.log(p/(1-p))
class Prep:
    """голоса каждого дня — против медианы всего, что было раньше; один раз"""
    def __init__(z, X, tK, tm):
        z.day = (tK//86400).astype(int); z.D = np.unique(z.day); z.I = [np.where(z.day == d)[0] for d in z.D]; z.B = np.zeros((len(X), X.shape[1]+1)); z.B[:, -1] = 1.; z.med = []
        for i, d in enumerate(z.D):
            h = np.concatenate(z.I[max(0, i-30):i] or [np.arange(0)]).astype(int)
            if len(h) > 200: m = np.nanmedian(X[h], 0); x = X[z.I[i]]; z.B[z.I[i], :-1] = np.where(np.isfinite(x), np.where(x > m, 1., -1.), 0.); z.med = m
        z.fin = tK+tm*60 < (z.day+1)*86400
def brain(P, y, q, H, kind, lam=200., out=False):
    K = P.B.shape[1]; A = np.zeros((K, K)); b = np.zeros(K); p = np.full(len(y), np.nan); dec = .5**(1/H); L = np.full(K, lam); L[-1] = 20.; w = np.zeros(K)
    for i, I in enumerate(P.I):
        if i >= 11:
            if kind == "вместе": w = np.linalg.solve(A+np.diag(L*.24), b)
            else: u = b/(np.diag(A)+L*.24); k = (u@b)/max(u@A@u, 1e-9); w = u*min(max(k, 0), 1)
            p[I] = sig(lgt(q[I])+P.B[I]@w)
        J = I[P.fin[I]] if i >= 1 else I[:0]; B = P.B[J]; A = dec*A+(B*(q[J]*(1-q[J]))[:, None]).T@B; b = dec*b+B.T@(y[J]-q[J])
    return (p, w, A, b) if out else p
def ll(y, p): p = np.clip(p, .01, .99); return -(y*np.log(p)+(1-y)*np.log(1-p))
def auc(y, p): r = rankdata(p); n = y.sum(); return (r[y > 0].sum()-n*(n+1)/2)/max(n*(len(y)-n), 1)
def alien(day, rg):
    D = np.unique(day); o = np.arange(len(day)); I = {a: np.where(day == a)[0] for a in D}
    for k in range(0, len(D), 7):
        P = D[k:k+7]
        for a, b in zip(P, rg.permutation(P)): i, j = I[a], I[b]; o[i] = j[np.arange(len(i))*len(j)//len(i)]
    return o
def money(g, p, O, q, lab, thr=0., show=True, idx=None):
    global CNT; CNT += 1; hw = .5*O[:, 3]; W = hw*(1-q); L = hw*q; e1, e2 = p*W-(1-p)*L-.004, (1-p)*L-p*W-.004; s = np.where(e1 > np.maximum(e2, thr), 1, np.where(e2 > thr, -1, 0)); O_ = O if idx is None else O[idx]; k = g & np.isfinite(p) & (s != 0)
    if k.sum() < 15:
        if show: print("    %-34s сделок %d" % (lab, k.sum()))
        return 0., 0., int(k.sum())
    a = np.where(s == 1, O_[:, 28], O_[:, 29])[k]-.004; z = np.where(s == 1, O_[:, 29], O_[:, 28])[k]-.004; rn = np.where(s == 1, O_[:, 30], -O_[:, 30])[k]-.004; bt = np.where(s == 1, O_[:, 31], -O_[:, 31])[k]-.004; d = (O[k, 0]//86400).astype(int)
    if show: print("    %-34s сделок %5d (против волны %d), в сутки %.1f, плюс %.0f%%, остаток %+.3f%% (t %+.1f), без лучшей %+.3f%%, худшая %+.1f%% | обратная %+.3f%% | случайная %+.3f%% | биткоин %+.3f%% | обещал %+.3f%%" % (lab, k.sum(), (s[k] == 1).sum(), k.sum()/len(np.unique((O[g, 0]//86400).astype(int))), 100*(a > 0).mean(), 100*a.mean(), ct(a, d), 100*np.sort(a)[:-1].mean(), 100*a.min(), 100*z.mean(), 100*rn.mean(), 100*bt.mean(), 100*np.maximum(e1, e2)[k].mean()))
    return 100*a.mean(), ct(a, d), int(k.sum())
rg = np.random.default_rng(2); SAVE = {}
for kd, kn in ((0, "ОТКАТ"), (1, "ЕЩЁ ИДЁТ")):
    for d in (1, -1, 0):
        hw = .5*O0[:, 3]; w1 = np.where(O0[:, 6] > 0, O0[:, 28], np.where(O0[:, 6] < 0, hw-O0[:, 29], .25*O0[:, 3])); q0 = 1-w1/hw; g = (O0[:, 4] == kd) & (O0[:, 6] != 0) & ((O0[:, 2] == d) if d else True) & (O0[:, 7] > 1) & (q0 > .02) & (q0 < .98) & np.isfinite(q0); o = np.argsort(O0[g, 0], kind="stable"); X, O, q = X0[g][o], O0[g][o], q0[g][o]; y = (O[:, 6] > 0).astype(float); P = Prep(X, O[:, 0], O[:, 7]); day = P.day; cut = P.D[int(len(P.D)*2/3)]; BEST = []; print("\n== %s, %s: событий %d, суток %d; назад %.1f%%, монетка %.1f%% ==" % (kn, {1: "вершина", -1: "дно", 0: "вместе"}[d], len(y), len(P.D), 100*y.mean(), 100*q.mean()), flush=True)
        for kind in ("порознь", "вместе"):
            for H in HS: p = brain(P, y, q, H, kind); f = np.isfinite(p); a, b = f & (day < cut), f & (day >= cut); u, v = ll(y[a], q[a])-ll(y[a], p[a]), ll(y[b], q[b])-ll(y[b], p[b]); CNT += 1; BEST.append((u.mean(), kind, H, p)); print("  голоса %-8s память %4s сут: польза сверх монетки, учёба %+.5f (t %+.1f) | проверка %+.5f (t %+.1f); AUC проверка %.3f, у монетки %.3f" % (kind, H if H < 999 else "вся", u.mean(), ct(u, day[a]), v.mean(), ct(v, day[b]), auc(y[b], p[b]), auc(y[b], q[b])))
        _, kind, H, p = max(BEST, key=lambda b: b[0]); f = np.isfinite(p); b = f & (day >= cut); print("  выбрано по учёбе: голоса %s, память %s. ДЕНЬГИ, последняя треть:" % (kind, H if H < 999 else "вся")); [money(b, p, O, q, f"ожидание больше {100*t:.1f}%", t) for t in (0., .002, .005, .01)]; money(f & (day < cut), p, O, q, "учёба, больше 0"); money(b, q, O, q, "монетка (без голосов)")
        A_ = []
        for _ in range(12): ix = alien(day, rg); Oa = O.copy(); qa = q[ix]; pa = brain(P, y[ix], qa, H, kind); u = ll(y[ix][b], qa[b])-ll(y[ix][b], pa[b]); O2 = O[ix].copy(); O2[:, 0] = O[:, 0]; A_.append((u.mean(), *money(b, pa, O2, qa, "", show=False)))
        print("    чужое будущее, 12 раз: польза %+.5f…%+.5f; остаток %s" % (min(x[0] for x in A_), max(x[0] for x in A_), " ".join("%+.2f(%d)" % (x[1], x[3]) for x in A_))); rk = rankdata(O[b, 3])/b.sum(); ex = (y[b]-q[b])*np.sign(p[b]-q[b]); print("    БУРЯ И СТОРОНА: правота сверх монетки по пятым частям размера волны, п.п.:", " ".join("%+.1f" % (100*ex[(rk > k/5) & (rk <= (k+1)/5)].mean()) for k in range(5)), "| верхняя t %+.1f, нижняя t %+.1f" % (ct(ex[rk > .8], day[b][rk > .8]), ct(ex[rk <= .2], day[b][rk <= .2])))
        if kd == 0: _, w, A, bb = brain(P, y, q, H, kind, out=True); SAVE[d] = dict(имена=FN, H=H, вид=kind, медианы=[None if not np.isfinite(v) else round(float(v), 6) for v in P.med], A=np.round(A, 3).tolist(), b=np.round(bb, 4).tolist(), lam=200.); print("    сильнейшие голоса сейчас:", "; ".join("%s %+.3f" % (FN[i] if i < len(FN) else "сдвиг", w[i]) for i in np.argsort(-abs(w))[:10]))
os.makedirs("give", exist_ok=True); json.dump(SAVE, open("give/brain.json", "w"), ensure_ascii=False); print("@@"+json.dumps({str(k): v for k, v in SAVE.items()}, ensure_ascii=False, separators=(",", ":"))); print("\nпроверок", CNT, "конец")
