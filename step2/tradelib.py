"""Живая сделка: загрузка минут, флаги, деньги. Правила — PREREG_TRADE.md."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
import warnings; warnings.simplefilter("ignore")
from lib import *
import glob
from scipy.stats import rankdata
JN = {"new": "trade_ev", "old": "trade_ev_old", "y22": "trade_ev_22", "n6": "trade_ev6", "o6": "trade_ev6_old", "y6": "trade_ev6_22", "z6": "trade_ev6_20"}; K = 289; NAMES = {1: "новички, вниз", 2: "шорты платят, вниз", 3: "взлёт без покупателей, вниз", 4: "старожилы, вверх", 5: "разгорается, вверх", 6: "взлёт без покупателей в любую минуту, вниз"}; COST = .004
F0, F1, F2_ = ts(2026, 1, 1), ts(2026, 7, 1), ts(2026, 12, 1)
class Tr: pass
def load(era, ws):
    """сделки причин ws одной эпохи"""
    E = json.load(gzip.open(f"step2/out/{JN[era]}/ev.json.gz")); A = collections.defaultdict(list)
    for f in sorted(glob.glob(f"data/**/tm_{era}_*.npz", recursive=True)):
        z = np.load(f); k = np.array([E[i]["w"] in ws for i in z["id"]])
        for q in z.files: A[q].append(z[q][k])
    A = {q: np.concatenate(v) for q, v in A.items()}; o = np.argsort(A["id"]); A = {q: v[o] for q, v in A.items()}; D = Tr(); D.E = e = [E[i] for i in A["id"]]; D.A = A; D.n = n = len(e); D.w = np.array([x["w"] for x in e]); D.d = np.where((D.w <= 3) | (D.w == 6), -1, 1); D.t0 = np.array([x["t"]+x["m"]*60 for x in e]); D.day = D.t0//86400; D.m = np.array([x["m"] for x in e]); D.s7 = np.array([x["s7"] for x in e]); D.W = np.array([x["W"] for x in e], float); D.f = np.diff(np.array([x["f"] for x in e], float)*1e-6, axis=1, prepend=0)
    D.c = [x["c"] for x in e]; D.prem = np.array([x["pr"] for x in e], float); D.r = np.array([[np.nan if v is None else v for v in x["r"]] for x in e], float); D.sc = np.array([x["sc"] for x in e], float); D.qd = np.array([x["q"] for x in e], float)
    if era in ("new", "n6"): D.era = np.where(D.t0 < F0, "учёба", np.where(D.t0 < F1, "выбор", np.where(D.t0 < F2_, "закрытое 2026", "декабрь 2026")))
    else: D.era = np.full(n, {"old": "2023–2024", "o6": "2023–2024", "z6": "2020–2021"}.get(era, "2022"))
    D.o, D.h, D.l, D.cl = (A["p"][:, j].astype(np.float32)*1e-4 for j in range(4)); D.C5 = np.concatenate([A["p5"].astype(np.float32)*1e-4, D.cl[:, 4:1445:5]], 1)       # закрытия пятиминуток: 288 до и 289 после
    q, b, nn = np.expm1(A["q"].astype(np.float32))[:, :1445], A["b"].astype(np.float32)[:, :1445], np.expm1(A["n"].astype(np.float32))[:, :1445]; g = lambda x: x.reshape(n, 289, 5).sum(2); Q = np.concatenate([np.expm1(A["q5"].astype(np.float32)), g(q)], 1); B = np.concatenate([np.expm1(A["q5"].astype(np.float32))*A["b5"], g(q*b)], 1); NN = np.concatenate([np.expm1(A["n5"].astype(np.float32)), g(nn)], 1); PM = g(A["pm"][:, :1445].astype(np.float32))/5
    M = A["m"]; oi = M[:, :, 0]; lo = A["m0"][:, 0][:, None]+oi; px = np.log(A["ref"])[:, None]+np.concatenate([D.C5[:, :1], D.C5[:, :576]], 1); notional = np.exp(np.clip(lo+px, 0, 30)); doi = np.concatenate([np.zeros((n, 1)), np.diff(oi, axis=1)], 1); inf = np.full((n, 577), np.nan, np.float32); inf[:, 1:] = np.minimum(.5, .1*Q[:, :576]/notional[:, 1:])+np.maximum(doi[:, 1:], 0); inf[:, 0] = inf[:, 1]   # приток пятиминутки, закончившейся в момент j
    D.oi, D.ls, D.top, D.tk = oi, M[:, :, 2], M[:, :, 1], M[:, :, 3]; cs = lambda x: np.concatenate([np.zeros((n, 1)), np.cumsum(np.nan_to_num(x), 1)], 1); D.cQ, D.cB, D.cN, D.cP = cs(Q), cs(B), cs(NN), cs(np.concatenate([np.zeros((n, 288), np.float32), PM], 1)); D.cI = np.concatenate([np.zeros((n, 1)), np.cumsum(np.nan_to_num(inf), 1)], 1); D.has = np.isfinite(oi[:, 288:]).mean(1) > .8
    D.mk = {}
    for c in ("BTC", "ETH"):
        z = np.load(glob.glob(f"data/**/mk_{era}_{c}.npz", recursive=True)[0]); T = z["t"]; X = z["c"]; ix = {int(a): i for i, a in enumerate(T)}; flat = X.reshape(-1); base = np.array([ix[int(a)] for a in D.t0//86400*86400])*1440+(D.t0 % 86400)//60; cont = np.concatenate([np.arange(-1440, 1445, 5)]); j = np.clip(base[:, None]+cont-1, 0, len(flat)-1); D.mk[c] = np.nan_to_num(flat[j]).astype(np.float32)      # закрытие минуты до момента
    return D
def win(C, k, w): j = 288+k; return C[:, j]-C[:, j-w]                       # сумма последних w пятиминуток до момента k
def flags(D):
    """n×K×6: горит ли флаг в момент k (только прошлое)"""
    n = D.n; F = np.zeros((n, K, 6), bool); sh = D.d < 0; b6 = (D.cI[:, 289]-D.cI[:, 217])/72; b24 = (D.cI[:, 289]-D.cI[:, 1])/288; l0 = D.ls[:, 288]; d = D.d
    for k in range(K):
        i1, i3 = (D.cI[:, 289+k]-D.cI[:, 277+k])/12, (D.cI[:, 289+k]-D.cI[:, 253+k])/36; F[:, k, 0] = np.where(sh, i1 >= 2*b6, i3 <= .5*b6); F[:, k, 1] = d*(D.ls[:, 288+k]-l0) >= .1 if False else -d*(l0-D.ls[:, 288+k]) >= .1
        q, b = win(D.cQ, k, 12), win(D.cB, k, 12); s = b/np.maximum(q, 1e-9); F[:, k, 2] = np.where(sh, s >= .54, s <= .46) & (q > 0); pr = D.C5[:, 287+k]-D.C5[:, 275+k]; F[:, k, 3] = (D.oi[:, 288+k]-D.oi[:, 276+k] >= .03) & (d*pr < 0); x = D.mk["BTC"]; F[:, k, 4] = d*(x[:, 288+k]-x[:, 276+k]) <= -.01; F[:, k, 5] = sh & (i3 <= .5*b24)
    ini = F[:, :1].copy(); seen = np.maximum.accumulate(~F, 1); return F & seen                 # горел при входе — ждём, пока погаснет
def path(D):
    """ход сделки по минутам в деньгах от входа: открытие минуты"""
    return D.d[:, None]*np.expm1(D.o)
def fund(D):
    """выплаты по пятиминуткам: сделка теряет (d × ставка), если держит в этот миг"""
    G = np.zeros((D.n, K), np.float32)
    for h in range(1, 26):
        k = (60*h-D.m)//5; ok = (k < K) & (h < D.f.shape[1]); G[np.where(ok)[0], k[ok]] += D.f[ok, h] if h < D.f.shape[1] else 0
    return D.d[:, None]*G
def pnl(D, w, lag=1, end=288):
    """w: n×K, доля позиции, решённая в момент k; действует с открытия минуты 5k+lag. Доход за вычетом выплат и издержек."""
    P = path(D); T = np.clip(5*np.arange(K)+lag, 0, 1445); T[0] = 0; X = P[:, T]; X = np.where(np.arange(K) <= end, X, P[:, [min(5*end, 1445)]]); dX = np.diff(X, axis=1); W_ = w[:, :K-1]*(np.arange(K-1) < end); return (W_*dX).sum(1)-(W_*fund(D)[:, 1:]).sum(1)-COST
def hold(D): return np.ones((D.n, K), np.float32)
def stop(D, s, end=288):
    """стоп по цене: по минутным крайностям"""
    P = path(D); d = D.d; adv = np.where(d[:, None] < 0, np.expm1(D.h), -np.expm1(D.l))[:, :5*end]; hit = adv >= s; any_ = hit.any(1); j = np.where(any_, hit.argmax(1), 5*end); i = np.arange(D.n); ex = np.where(any_, np.minimum(-s, P[i, np.minimum(j+1, 1445)]), P[i, min(5*end, 1445)]); f = np.cumsum(fund(D), 1); return ex-f[i, np.minimum(j//5, K-1)]-COST, any_, j
def rule_a(F, half=True):
    """правило А → доля позиции по времени"""
    n5 = F[:, :, :5].sum(2); w = np.ones(n5.shape, np.float32); w[n5 == 1] = .5 if half else 1.; w[n5 >= 2] = 0; w[F[:, :, 5]] = 0; w[:, 0] = 1; return np.minimum.accumulate(w, 1)
def line(lab, v, day, base=None):
    v = np.asarray(v, float); s = "%-34s n %d, суток %d | остаток %+.2f%% (t %.2f), медиана %+.2f, в плюсе %.0f%%, худший %+.0f%%, 1%% худших %+.0f%%, разброс %.1f" % (lab, len(v), len(set(day)), 100*v.mean(), ct(v, day), 100*np.median(v), 100*(v > 0).mean(), 100*v.min(), 100*v[v <= np.quantile(v, .01)].mean(), 100*v.std())
    if base is not None: x = v-base; s += " | против «без выхода» %+.2f п.п. (t %.2f)" % (100*x.mean(), ct(x, day))
    return s
def auc(v, y):
    k = np.isfinite(v); v, y = v[k], y[k]; r = rankdata(v); n1 = y.sum(); n0 = len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 > 4 and n0 > 4 else np.nan
def auct(v, y, d):
    k = np.isfinite(v)
    if y[k].sum() < 8: return np.nan, np.nan
    b, t = slope_t(rankdata(v[k])/k.sum(), y[k].astype(float), d[k]); return auc(v, y), t
