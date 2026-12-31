import os, subprocess, sys, time
t = time.time(); print(subprocess.run([sys.executable, "-u", "step2/leaf_get.py", "2026-10"], env=dict(os.environ, PER="4"), capture_output=True, text=True).__repr__()[-6000:]); print(round(time.time()-t))
import numpy as np
z = np.load("data/l2026-10.npz"); X, Z, Y, E, K, F = (z[k] for k in "XZYEKF"); r = K[:, 3] == 1; print(X.shape, Z.shape, Y.shape, E.shape, r.sum()); 
for n, a, b in zip(F, np.nanmedian(X[r], 0), np.isnan(X[r]).mean(0)): print(n, round(float(a), 3), round(float(b), 3), end=" | ")
print(); print("Y", np.nanmean(Y[r], 0).round(5)); print("пустышка", np.nanmean(Y[~r], 0).round(5)); print("E", np.nanmedian(E[r], 0).round(3)); print("Z", np.nanmedian(Z[r], 0).round(3)); print("спред/2", np.median(K[:, 5]))
