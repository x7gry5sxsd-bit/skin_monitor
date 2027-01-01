"""Один проход каталога: эпоха, срок свечи, перемешать ли часы. → недельные суммы по каждому индикатору, миру, сроку. PREREG_PUPIL.md"""
import sys, os; ERA, TF, SH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.environ["OMP_NUM_THREADS"] = "1"
from two_lib import *
import ta_lib2 as L2
from multiprocessing import Pool
from numba import prange
if ERA == "y20": fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "data"); z = np.load(glob.glob("data/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); z["ok"] = z["ok"] & ~np.array([n in STB for n in z["names"]])[:, None]; PPL = False
else: z = load((ERA,))[ERA]; PPL = True
H, q, tb = z["H"].astype(float), np.nan_to_num(z["q"].astype(float)), z["tb"].astype(float); M, _, N = H.shape; D = worlds(z)[0]; cf = z["cf"].astype(float); lsr = np.log(z["lsr"].astype(float)) if PPL else None; oi = np.log(np.where(z["oi"] > 0, z["oi"], np.nan).astype(float)) if PPL else None; ok = z["ok"].copy()
if SH > 0:
    rg = np.random.default_rng(100+SH); p = np.concatenate([a+rg.permutation(min(720, N-a)) for a in range(0, N, 720)]); lc = np.log(H[:, 3]); pc = np.concatenate([np.full((M, 1), np.nan), lc[:, :-1]], 1); g = np.isfinite(lc) & np.isfinite(pc); R = np.where(g[:, None], np.log(H)-pc[:, None], 0.)[:, :, p]; fin = np.isfinite(lc); C = np.cumsum(R[:, 3], 1); P0 = np.concatenate([np.zeros((M, 1)), C[:, :-1]], 1); H = np.exp(P0[:, None]+R); H[:, 1] = H[:, :4].max(1); H[:, 2] = np.minimum(H[:, 0], np.minimum(H[:, 2], H[:, 3])); H[np.repeat(~fin[:, None], 4, 1)] = np.nan; q, tb = q[:, p], tb[:, p]; fr = np.diff(cf, axis=1)[:, p]; cf = np.concatenate([np.zeros((M, 1)), np.cumsum(fr, 1)], 1)
    if PPL: f = lambda x: np.nan_to_num(x[:, :1])+np.cumsum(np.nan_to_num(np.diff(x, axis=1, prepend=x[:, :1]))[:, p], 1); lsr, oi = f(lsr), f(oi)
off = (-(z["T0"]//3600)) % 24 % TF; nb = (N-off)//TF; f = lambda a: a[:, off:off+nb*TF].reshape(M, nb, TF)
with np.errstate(all="ignore"): O_, H_, L_, C_, V_ = f(H[:, 0])[:, :, 0], np.nanmax(f(H[:, 1]), 2), np.nanmin(f(H[:, 2]), 2), f(H[:, 3])[:, :, -1], f(q).sum(2); T_ = (np.nan_to_num(f(tb))*f(q)).sum(2)/np.maximum(V_, 1)
st = {1: 4, 4: 1, 24: 1}[TF]; end = off+TF*np.arange(1, nb+1)-1                                     # час закрытия каждой свечи
S_ = np.array([k for k in range(nb) if (end[k]+1+z["T0"]//3600) % max(TF, 4) == 0 and end[k] >= 730]); LOOK = end[S_]; HZ = (4, 24, 72) if TF < 24 else (24, 72, 168)
def series(i):
    g = np.where(np.isfinite(C_[i]))[0]
    if len(g) < 260: return None
    a, b = g[0], g[-1]+1; d = pd.DataFrame(dict(o=O_[i, a:b], h=H_[i, a:b], l=L_[i, a:b], c=C_[i, a:b])).ffill(); d["o"] = d["o"].fillna(d["c"]); return a, b, [d[k].to_numpy() for k in "ohlc"]+[V_[i, a:b]/d["c"].to_numpy(), np.where(V_[i, a:b] > 0, T_[i, a:b], .5)]
pd = L2.pd; i0 = list(z["names"]).index("BTC"); a_, b_, x_ = series(i0); K, W = L2.probe(*x_); NM = list(K); print(ERA, TF, SH, "выходов годных", len(NM), "негодных", len(W), "не посчиталось", L2.BAD, flush=True); [print("   негодный:", k, "|", v) for k, v in W.items()] if not SH and ERA == "new" else None
mm = np.memmap("/tmp/x.dat", np.float32, "w+", shape=(len(S_), len(NM), M)); mm[:] = np.nan; del mm
def work(i):
    s = series(i)
    if s is None: return 0
    a, b, x = s
    try: A = L2.raw(*x)
    except Exception as e: return 0
    X = np.memmap("/tmp/x.dat", np.float32, "r+", shape=(len(S_), len(NM), M)); k = np.where((S_ >= a) & (S_ < b))[0]; j = S_[k]-a
    Y = np.full((len(k), len(NM)), np.nan, np.float32)
    for m, n in enumerate(NM):
        if n in A: Y[:, m] = np.clip(L2.norm(A[n], K[n], x[3]), -1e30, 1e30)[j]
    X[k, :, i] = Y; return 1
t0 = time.time()
with Pool(4) as pool: n = sum(pool.imap_unordered(work, range(M), 4))
print("монет", n, "за %.0f с" % (time.time()-t0), flush=True); X = np.memmap("/tmp/x.dat", np.float32, "r", shape=(len(S_), len(NM), M)); lc = np.log(H[:, 3])
@njit(cache=False, parallel=True)
def spread(X, Y, ev):
    """X[K, n], Y[h, n] → верхние 20% минус нижние 20%; для событий — ход по знаку"""
    K, n = X.shape; h = len(Y); R = np.full((K, h), np.nan)
    for k in prange(K):
        v = X[k]; g = np.isfinite(v); m = g.sum()
        if m < 15: continue
        if ev[k]:
            for a in range(h):
                s = 0.; w = 0.
                for i in range(n):
                    if g[i] and v[i] != 0 and np.isfinite(Y[a, i]): s += np.sign(v[i])*Y[a, i]; w += 1
                if w > 0: R[k, a] = s/w
            continue
        u = np.sort(v[g]); lo, hi = u[int(.2*m)], u[min(int(.8*m), m-1)]
        if not hi > lo: continue
        for a in range(h):
            s1 = s0 = n1 = n0 = 0.
            for i in range(n):
                if g[i] and np.isfinite(Y[a, i]):
                    if v[i] >= hi: s1 += Y[a, i]; n1 += 1
                    elif v[i] <= lo: s0 += Y[a, i]; n0 += 1
            if n1 > 2 and n0 > 2: R[k, a] = s1/n1-s0/n0
    return R
ev = np.array([K[n] == "событие" for n in NM]); wk = LOOK//168; uw = np.unique(wk); iw = {w: k for k, w in enumerate(uw)}; nh = len(HZ)+(3 if PPL else 1); SU = np.zeros((len(NM), 3, nh, len(uw))); CN = np.zeros_like(SU); MK = np.full((len(S_), 3, len(HZ)), np.nan); FB = np.full((len(S_), len(NM)), np.nan, np.float32); FC = np.full((len(S_), 2, len(NM)), np.nan, np.float32); rows = []; rg = np.random.default_rng(1); NP = 4 if SH < 0 else 0; PM = {}; SP_ = np.zeros((NP, *SU.shape)); CP = np.zeros_like(SP_)
def perm(p, t):
    b = t//720
    if (p, b) not in PM:
        r = np.random.default_rng(1000*p+b); s = max(b*720, 731); w = np.where(ok[:, s], wof(at(D, s)), -1); m = np.full(M, -1)
        for j in range(3): g = np.where(w == j)[0]; m[g] = r.permutation(g)
        PM[p, b] = m
    return PM[p, b]
for a, t in enumerate(LOOK):
    if t+2+max(HZ) >= N: continue
    d = at(D, t); w = wof(d); x = np.asarray(X[a]); FB[a] = x[:, i0]
    for j in range(3):
        g = np.where(ok[:, t] & (w == j) & np.isfinite(lc[:, t+1]))[0]
        if len(g) < 8: continue
        Y = []
        for h in HZ: y = np.expm1(lc[g, t+1+h]-lc[g, t+1])-(cf[g, t+2+h]-cf[g, t+2]); MK[a, j, HZ.index(h)] = np.nanmean(y); Y.append(y-np.nanmean(y))
        tbf = np.nanmean(tb[g, t+1:t+25], 1)*100; Y.append(tbf-np.nanmean(tbf))
        if PPL: y = lsr[g, t+24]-lsr[g, t]; Y.append(y-np.nanmean(y)); y = np.clip(oi[g, t+24]-oi[g, t], -1, 1); Y.append(y-np.nanmean(y))
        if j != 1: FC[a, j//2] = np.nanmedian(x[:, g], 1)
        if len(g) < 15: continue
        
        for p in range(NP):
            pm = perm(p, t)[g]; xx = np.where(pm >= 0, x[:, np.maximum(pm, 0)], np.nan); R = spread(xx.astype(np.float64), np.array(Y), ev); m = np.isfinite(R); k = iw[wk[a]]; SP_[p][:, j, :, k][m] += R[m]; CP[p][:, j, :, k][m] += 1
        R = spread(x[:, g].astype(np.float64), np.array(Y), ev); m = np.isfinite(R); k = iw[wk[a]]; SU[:, j, :, k][m] += R[m]; CN[:, j, :, k][m] += 1
    if not SH and rg.random() < 80/len(LOOK):
        g = np.where(ok[:, t])[0]; v = x[:, g]; rows.append(np.stack([(rankdata(np.nan_to_num(r, nan=np.nanmedian(r) if np.isfinite(r).any() else 0))-.5)/len(g) for r in v]).astype(np.float32))
yw = np.array([time.gmtime(z["T0"]+int(w)*168*3600+84*3600).tm_year for w in uw]); fam = None
if rows: Q = np.concatenate(rows, 1); Q = Q-Q.mean(1, keepdims=True); sd = Q.std(1)+1e-9; fam = (Q@Q.T)/Q.shape[1]/np.outer(sd, sd)
os.makedirs("give", exist_ok=True); np.savez_compressed(f"give/scan_{ERA}_{TF}_{SH}.npz", names=np.array(NM), kind=np.array([K[n] for n in NM]), bad=np.array([f"{k}|{v}" for k, v in {**W, **L2.BAD}.items()]), HZ=np.array(HZ), SU=SU.astype(np.float32), CN=CN.astype(np.float32), yw=yw, uw=uw, MK=MK, FB=FB, FC=FC, LOOK=LOOK, SP=SP_.astype(np.float32), CP=CP.astype(np.float32), T0=z["T0"], fam=fam if fam is not None else np.zeros(0)); print("готово за %.0f с" % (time.time()-t0), "конец")
