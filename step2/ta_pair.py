"""Связи: пары представителей семей и данных о людях, девять клеток, вместе и по порядку. Аргументы: эпоха, свеча, перемешать, номер прогона каталога. PREREG_PUPIL.md"""
import sys; RID = int(sys.argv[4]); src = open("step2/ta_scan.py").read(); A_, B_ = src.split("pd = L2.pd; i0"); exec(A_.replace("import sys, os; ", "import sys, os; ")); pd = L2.pd
from scipy.cluster.hierarchy import linkage, fcluster; from scipy.spatial.distance import squareform
fetch(RID, f"scan-*", "sc"); FM = {e: np.load(glob.glob(f"sc/**/scan_{e}_{TF}_0.npz", recursive=True)[0]) for e in ("y22", "old", "new")}; cm_ = sorted(set.intersection(*[set(map(str, x["names"][x["kind"] != "событие"])) for x in FM.values()])); F = np.mean([np.abs(x["fam"][np.ix_(k, k)]) for x in FM.values() for k in [[list(map(str, x["names"])).index(n) for n in cm_]]], 0); X_ = 1-np.clip((F+F.T)/2, 0, 1); np.fill_diagonal(X_, 0); cl = fcluster(linkage(squareform(X_, checks=False), "average"), .3, "distance"); REP = [cm_[g[np.argmax(F[np.ix_(g, g)].mean(1))]] for c in np.unique(cl) for g in [np.where(cl == c)[0]]]; kd = dict(zip(map(str, FM["new"]["names"]), map(str, FM["new"]["kind"]))); K = {n: kd[n] for n in REP}; L2.ONLY = set(REP)
if SH > 0:
    for k in ("prem", "W7", "W0", "W1", "top"): z[k] = np.roll(z[k], N//2, 1)
    z["H"], z["q"], z["tb"], z["cf"] = H.astype(np.float32), q.astype(np.float32), tb.astype(np.float32), cf.astype(np.float32); z["lsr"], z["oi"] = np.exp(lsr).astype(np.float32), np.exp(oi).astype(np.float32)
PN = ["люди: "+x for x in ("позиции сутки", "позиции неделя", "толпа", "толпа сдвиг сутки", "толпа сдвиг 3д", "крупные", "премия", "вошли за сутки", "боль лонгов", "боль шортов", "оборот", "покупки")]+["люди: фандинг сутки", "люди: фандинг неделя"]; NM = REP+PN; nr, nk = len(REP), len(NM); print(ERA, TF, SH, "семей", nr, "столбцов", nk, flush=True)
mm = np.memmap("/tmp/x.dat", np.float32, "w+", shape=(len(S_), nk, M)); mm[:] = np.nan; del mm
def work(i):
    s = series(i)
    if s is None: return 0
    a, b, x = s
    try: A = L2.raw(*x, cdl=0)
    except Exception: return 0
    X = np.memmap("/tmp/x.dat", np.float32, "r+", shape=(len(S_), nk, M)); k = np.where((S_ >= a) & (S_ < b))[0]; j = S_[k]-a; Y = np.full((len(k), nr), np.nan, np.float32)
    for m, n in enumerate(REP):
        if n in A: Y[:, m] = np.clip(L2.norm(A[n], K[n], x[3]), -1e30, 1e30)[j]
    X[k, :nr, i] = Y; return 1
t0 = time.time()
with Pool(4) as pool: n = sum(pool.imap_unordered(work, range(M), 4))
X = np.memmap("/tmp/x.dat", np.float32, "r+", shape=(len(S_), nk, M)); print("монет", n, "за %.0f с" % (time.time()-t0), flush=True)
with np.errstate(all="ignore"):
    for a, t in enumerate(LOOK): X[a, nr:nr+12] = snap(z, t)[:, 6:].T; X[a, nr+12] = cf[:, t]-cf[:, t-24]; X[a, nr+13] = cf[:, t]-cf[:, t-168]
lc = np.log(H[:, 3]); HP = HZ[1:]; lag = 24*(1 if TF < 24 else 1)//max(TF, 4) if TF < 24 else 1
@njit(parallel=True)
def states(X):
    K, n = X.shape; S = np.full((K, n), -1, np.int8)
    for k in prange(K):
        g = np.where(np.isfinite(X[k]))[0]
        if len(g) < 12: continue
        o = np.argsort(X[k][g]); v = X[k][g]; m = len(g)
        if v[o[m//3]] == v[o[0]] and v[o[-1]] == v[o[0]]: continue
        u, w = v[o[m//3]], v[o[2*m//3]]
        for a in range(m): S[k, g[a]] = 0 if v[a] < u else 2 if v[a] >= w else 1
    return S
@njit(parallel=True)
def cells(A, B, Y, WS, WN_, sym):
    K, n = A.shape; h = len(Y)
    for p in prange(K):
        s = np.zeros((9, h)); c = np.zeros(9)
        for q in range(p if sym else 0, K):
            s[:] = 0; c[:] = 0
            for i in range(n):
                if A[p, i] >= 0 and B[q, i] >= 0:
                    k = A[p, i]*3+B[q, i]; c[k] += 1
                    for a in range(h): s[k, a] += Y[a, i]
            for k in range(9):
                if c[k] >= 3:
                    WN_[p, q, k] += 1
                    for a in range(h): WS[p, q, k, a] += s[k, a]/c[k]
PM = {}
def perm(t):
    b = t//720
    if b not in PM:
        r = np.random.default_rng(-1000*SH+b); s = max(b*720, 731); w = np.where(ok[:, s], wof(at(D, s)), -1); m = np.full(M, -1)
        for j in range(3): g = np.where(w == j)[0]; m[g] = r.permutation(g)
        PM[b] = m
    return PM[b]
def col(a, g, t):
    if SH >= 0: return np.asarray(X[a][:, g], np.float64)
    pm = perm(t)[g]; return np.where(pm >= 0, X[a][:, np.maximum(pm, 0)], np.nan).astype(np.float64)
yr = yrs(z, N); Y5 = [y for y in YS if (yr[LOOK] == y).sum() > 100]; nh = len(HP); OUT = {}
for mode, sym in (("вместе", True), ("порядок", False)):
    AC = np.zeros((3, len(Y5), nk, nk, 9, nh, 3), np.float32)                          # сумма недель, квадраты, число
    for j in range(3):
        cur = None; WS = np.zeros((nk, nk, 9, nh)); WC = np.zeros((nk, nk, 9)); 
        def flush():
            if cur is None or cur[1] not in Y5: return
            m = np.divide(WS, WC[..., None], out=np.zeros_like(WS), where=WC[..., None] > 0); g = (WC > 0)[..., None]; a = AC[j, Y5.index(cur[1])]; a[..., 0] += m; a[..., 1] += m*m; a[..., 2] += g
        for a, t in enumerate(LOOK):
            if t+2+max(HP) >= N or a < lag: continue
            k = (t//168, yr[t])
            if k != cur: flush(); cur = k; WS[:] = 0; WC[:] = 0
            g = np.where(ok[:, t] & (wof(at(D, t)) == j) & np.isfinite(lc[:, t+1]))[0]; Y = np.array([np.expm1(lc[g, t+1+h]-lc[g, t+1])-(cf[g, t+2+h]-cf[g, t+2]) for h in HP]); q_ = np.isfinite(Y).all(0); g, Y = g[q_], Y[:, q_]
            if len(g) < 15: continue
            Y = np.clip(Y-Y.mean(1, keepdims=True), -1, 1); S1 = states(col(a, g, t)); S0 = S1 if sym else states(col(a-lag, g, t)); cells(S0, S1, Y, WS, WC, sym)
        flush()
    n = AC[..., 2]; m = AC[..., 0]/np.maximum(n, 1); sd = np.sqrt(np.maximum(AC[..., 1]/np.maximum(n, 1)-m*m, 1e-14)*n/np.maximum(n-1, 1)); T = np.where(n >= 12, m/sd*np.sqrt(n), np.nan).astype(np.float32); OUT["T_"+("s" if sym else "o")] = T.astype(np.float16); OUT["A_"+("s" if sym else "o")] = np.where(n >= 12, m, np.nan).astype(np.float32); print(mode, "за %.0f с" % (time.time()-t0), flush=True)
os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/pair_{ERA}_{TF}_{SH}.npz", NM=np.array(NM), HP=np.array(HP), Y5=np.array(Y5), nr=nr, **OUT); print("конец")
