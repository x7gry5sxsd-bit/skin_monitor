from best_atoms import *
nm, P, W, Q, G2, cf = setup(); A = atoms(nm, P, W, Q, cf); ok = Q["ok"]; N = ok.shape[1]; OUT = {}; print("ситуаций", len(A)); okl = [np.where(ok[:, t])[0] for t in range(N)]; NS = 200 if ERA in ("new", "old") else 0; rg = np.random.default_rng(5); FK = {}
end = (ts(2026, 12, 1)-T0)//3600 if ERA == "new" else N
for h in (4, 24, 72):
    R, M = outcomes(P, Q, cf, h)
    for k, a in A.items():
        I, T = dedupe(a[:, 1500:], h); T = T+1500; v = np.isfinite(R[I, T]) & np.isfinite(M[T]) & (T+h+2 < end); I, T = I[v], T[v]; e = R[I, T]-M[T]; r = R[I, T]; OUT[f"{k}|{h}#t"] = (T0//3600+T).astype(np.int32); OUT[f"{k}|{h}#r"] = np.round(r, 4).astype(np.float32); OUT[f"{k}|{h}#m"] = np.round(M[T], 4).astype(np.float32); OUT[f"{k}|{h}#i"] = I.astype(np.int16)
        if NS and len(I) >= 30:
            yb = (T0+T*3600)//(86400*max(h//24, 1)); Y_ = np.array([time.gmtime(T0+int(t)*3600).tm_year for t in T]); u, c = np.unique(T, return_counts=True); f = np.empty((NS, len(T)), np.float32); od = np.argsort(T, kind="stable"); p = 0
            for t, n in zip(u, c): kk = okl[t][np.isfinite(R[okl[t], t])]; f[:, od[p:p+n]] = R[rg.choice(kk, (NS, n)), t]-M[t]; p += n
            for y_ in np.unique(Y_):                                                        # по годам и суткам: суммы, чтобы потом сложить эпохи
                m = Y_ == y_; g = yb[m]; uu, jj = np.unique(g, return_inverse=True); D = np.zeros((NS, len(uu))); [np.add.at(D[s], jj, f[s][m]) for s in range(NS)]; FK[f"{k}|{h}|{y_}"] = (D.astype(np.float32), np.bincount(jj).astype(np.int32))
    print(h, "ч готово", flush=True)
o = f"step2/out/{os.path.basename(sys.argv[0])[:-3]}"; np.savez_compressed(f"{o}/ev.npz", имена=np.array(nm), **OUT)
if NS: np.savez_compressed(f"{o}/fake.npz", **{f"{k}#d": v[0] for k, v in FK.items()}, **{f"{k}#n": v[1] for k, v in FK.items()})
print({k.split("|")[0]: len(v) for k, v in OUT.items() if k.endswith("|24#t")})
