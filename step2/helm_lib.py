"""Стрелка сделки: общее. Взлёты по минутам → сделка 12/30, остаток от каждой минуты, приборы каждой минуты. PREREG_HELM.md"""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
import os, glob, json, math, time, collections, subprocess, warnings; warnings.simplefilter("ignore"); import numpy as np
B0, LIM, COST, TP, SL = 240, 1440, .004, .12, .30; MID = 1761523200; DAY = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
def fetch(run, pat, d):
    for _ in range(5):
        r = subprocess.run(["gh", "run", "download", str(run), "-R", os.environ.get("GITHUB_REPOSITORY", "x7gry5sxsd-bit/skin_monitor"), "-p", pat, "-D", d], capture_output=True, text=True)
        if r.returncode == 0: return
        time.sleep(5)
    print("не скачал:", r.stderr[:300])
def load(run, lo=0, hi=9e12, d="hl"):
    fetch(run, "scan-*", d); X, I = [], []
    for f in sorted(glob.glob(d+"/**/helm_*.npz", recursive=True)):
        z = np.load(f); i = json.loads(str(z["I"])); g = np.array([lo <= e["t"] < hi for e in i])
        if g.any(): X.append(z["X"][g]); I += [e for e, k in zip(i, g) if k]
    return np.concatenate(X), I
def ff(a):
    """последнее известное вдоль минут"""
    k = np.where(np.isfinite(a), np.arange(a.shape[1]), 0); np.maximum.accumulate(k, axis=1, out=k); return np.take_along_axis(a, k, 1)
def trade(X):
    """сделка Е у каждого взлёта: вход, конец (минута, ход цены, чем), цена по минутам"""
    o, h, l, c = (X[:, i, B0:B0+LIM].astype(float) for i in range(4)); n = len(X); E = np.full(n, LIM-1); R = np.full(n, np.nan); W = np.array(["время"]*n, object); px = np.full(n, np.nan)
    for i in range(n):
        g = np.where(np.isfinite(c[i]))[0]
        if not len(g) or g[0] > 2: continue
        p = px[i] = o[i, g[0]]; a = np.where(h[i] >= p*(1+SL))[0]; b = np.where(l[i] < p*(1-TP))[0]; a = a[0] if len(a) else 9999; b = b[0] if len(b) else 9999
        if a == b == 9999: E[i], R[i] = g[-1], c[i, g[-1]]/p-1
        elif a <= b: E[i], R[i], W[i] = a, max(p*(1+SL), o[i, a])/p-1, "стоп"
        else: E[i], R[i], W[i] = b, -TP, "тейк"
    return dict(px=px, E=E, R=R, W=W)
def hand(X, T):
    """итог простой руки, итог выхода после каждой минуты m (цена — открытие следующей), остаток и итог переворота"""
    n = len(X); px, E, R = T["px"], T["E"], T["R"]; c = ff(X[:, 3, B0:B0+LIM+1].astype(float)); o = X[:, 0, B0:B0+LIM+1].astype(float); nx = np.where(np.isfinite(o[:, 1:]), o[:, 1:], c[:, :-1]); fu = X[:, 15, B0:B0+LIM+1].astype(float); fE = np.take_along_axis(fu, np.minimum(E+1, LIM)[:, None], 1)[:, 0]-fu[:, 0]; S = -R-COST+fE; fm = fu[:, 1:]-fu[:, :1]
    rx = nx/px[:, None]-1; V = -rx-COST+fm; m = np.arange(LIM)[None]; live = m+1 < E[:, None]                        # сделка ещё открыта, когда сигнал исполнится
    F = ((1+R)[:, None]/(1+rx)-1)-COST-(fE[:, None]-fm); rem = S[:, None]-V; return S, np.where(live, V, np.nan), np.where(live, rem, np.nan), np.where(live, F, np.nan), live
FN = ["от входа", "возраст", "лучшее", "худшее", "без нового дна", "ход5", "ход15", "ход60", "ход240", "качка60", "взлёт", "рывок в ходах", "размах", "мир", "отдано от взлёта", "покупки15", "покупки60", "покупки с входа", "перевес60", "перевес с входа", "оборот60", "спот есть", "спот покупки60", "спот перевес60", "премия", "премия60", "премия с входа", "позиции15", "позиции60", "позиции с входа", "позиции до входа", "толпа", "толпа с входа", "крупные с входа", "рынок60", "рынок с входа", "биткоин60", "фандинг с входа"]
def feats(X, I, T):
    """приборы на закрытии каждой минуты сделки: n × 1440 × приборы"""
    n = len(X); px = T["px"]; lc = ff(np.log(X[:, 3].astype(float))); lc = np.where(np.isfinite(lc), lc, np.log(px)[:, None]); m = np.arange(LIM); j = B0+m; cs = lambda a: np.concatenate([np.zeros((n, 1)), np.cumsum(np.nan_to_num(a.astype(float)), 1)], 1); w = lambda C, k: C[:, j+1]-C[:, np.maximum(j+1-k, 0)]; en = lambda C: C[:, j+1]-C[:, B0:B0+1]; at = lambda a, k: a[:, j]-a[:, np.maximum(j-k, 0)]; q, b = cs(X[:, 4]), cs(X[:, 5]); sq, sb = cs(X[:, 7]), cs(X[:, 8]); L = np.log(px)[:, None]; e = lc[:, j]
    lo = np.minimum.accumulate(np.where(np.isfinite(X[:, 2, B0:B0+LIM]), np.log(X[:, 2, B0:B0+LIM].astype(float)), np.inf), 1); lo = np.minimum(lo, L); hi = np.maximum.accumulate(np.where(np.isfinite(X[:, 1, B0:B0+LIM]), np.log(X[:, 1, B0:B0+LIM].astype(float)), -np.inf), 1); hi = np.maximum(hi, L); nl = np.concatenate([np.zeros((n, 1), bool), lo[:, 1:] < lo[:, :-1]-1e-9], 1); nl[:, 0] = True; k = np.where(nl, m[None], 0); np.maximum.accumulate(k, axis=1, out=k); vr = np.maximum(q[:, B0]-q[:, B0-75], 1.)[:, None]/75*60; svr = np.maximum(sq[:, B0]-sq[:, B0-75], 1.)[:, None]/75*60; sp = np.isfinite(X[:, 6]).mean(1) > .5
    r2 = cs(np.diff(lc, axis=1, prepend=lc[:, :1])**2); g = lambda c_: ff(np.where(X[:, c_] > 0, X[:, c_], np.nan).astype(float)); oi, ls, tp = (np.log(g(c_)) for c_ in (10, 11, 12)); pr = 100*ff(X[:, 9].astype(float)); mk, bt = X[:, 13].astype(float), X[:, 14].astype(float); fu = X[:, 15].astype(float); sh = lambda B, Q, k: np.where(w(Q, k) > 0, w(B, k)/np.maximum(w(Q, k), 1e-9), .5); ev = lambda a: a[:, j]-a[:, B0-1:B0]; a_ = lambda k_: np.array([e_[k_] for e_ in I], float)[:, None]*np.ones((1, LIM)); s7 = a_("s7")
    F = [L-e, np.broadcast_to(m[None]/60., e.shape), L-lo, hi-L, (m[None]-k)/60., at(lc, 5), at(lc, 15), at(lc, 60), at(lc, 240), np.sqrt(np.maximum(w(r2, 60), 0)), a_("r1"), a_("z"), s7, a_("w"), (L-e)/a_("r1"), sh(b, q, 15), sh(b, q, 60), np.where(en(q) > 0, en(b)/np.maximum(en(q), 1e-9), .5), (2*w(b, 60)-w(q, 60))/vr, (2*en(b)-en(q))/vr, np.log((w(q, 60)+.01*vr)/vr), np.broadcast_to(sp[:, None], e.shape), np.where(sp[:, None], sh(sb, sq, 60), np.nan), np.where(sp[:, None], (2*w(sb, 60)-w(sq, 60))/svr, np.nan), pr[:, j], at(pr, 60), ev(pr), at(oi, 15), at(oi, 60), ev(oi), np.broadcast_to((oi[:, B0-1]-oi[:, B0-76])[:, None], e.shape), ls[:, j], ev(ls), ev(tp), at(mk, 60), ev(mk), at(bt, 60), fu[:, j]-fu[:, B0:B0+1]]
    return np.stack([np.asarray(f, np.float32) for f in F], 2)
fi = {n: i for i, n in enumerate(FN)}
def tt(x, t, wk=604800):
    """среднее по сделкам, t по неделям"""
    x = np.asarray(x, float); g = np.isfinite(x); x, t = x[g], np.asarray(t)[g]
    if len(x) < 20: return np.nan, 0.
    _, iv = np.unique(t//wk, return_inverse=True); s = np.bincount(iv, x-x.mean()); return x.mean(), x.mean()/max(math.sqrt((s**2).sum())/len(x), 1e-12)
def acct(v, t, st=.05):
    """счёт от 100 по порядку выходов → итог, просадка, худший месяц"""
    a = pk = 100.; dd = 0; M = collections.defaultdict(float)
    for i in np.argsort(t): d = a*st*v[i]; M[DAY(t[i])[:7]] += d/a; a += d; pk = max(pk, a); dd = min(dd, a/pk-1)
    return a, 100*dd, 100*min(M.values())
def first(Z, live, m0=5):
    """первая минута, когда стрелка погасла, пока сделка жива; −1 — не гасла"""
    Z = Z & live; Z[:, :m0] = False; return np.where(Z.any(1), Z.argmax(1), -1)
class Match:
    """что в среднем остаётся сделке на том же расстоянии от входа и в том же возрасте"""
    def __init__(z, x, rem, live, step=5): m = np.arange(0, LIM, step); z.qa = (30, 90, 240, 480, 900); a = np.broadcast_to(np.arange(LIM)[None], x.shape)[:, m]; v = x[:, m]; r = rem[:, m]; g = live[:, m] & np.isfinite(r); z.qx = np.quantile(v[g], np.arange(1, 8)/8); k = z.key(v[g], a[g]); n = np.bincount(k, minlength=48); z.M = np.bincount(k, r[g], 48)/np.maximum(n, 1)
    def key(z, x, a): return np.searchsorted(z.qx, x)*6+np.searchsorted(z.qa, a)
    def __call__(z, x, a): return z.M[z.key(x, a)]
