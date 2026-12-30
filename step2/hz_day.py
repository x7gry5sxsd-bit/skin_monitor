"""Горизонты 1/5/15/60 минут: день Tardis → признаки минуты + длинные ходы, исходы на четырёх сроках. Запуск: hz_day.py ГГГГ-ММ набор"""
import sys, os; sys.path.insert(0, "step2/minute")
import numpy as np
from hist import *                                              # тот же сборщик, что и у минуты
from feat import cs
H = (60, 300, 900, 3600)
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: R = {c: D for c, D in ex.map(one, COINS) if D is not None}
    X, Y, M, C = [], [], [], []; B = R.get("BTC"); bm = np.log((ffill(B["bid"])+ffill(B["ask"]))/2) if B is not None else None
    for c, D in R.items():
        if SET == "thin" and c == "BTC": continue
        first = np.argmax(np.isfinite(D["bid"])); i = np.arange(max(3700, first+3700), N-3605, 60)
        if len(i) < 300 or np.isfinite(D["bid"]).mean() < .05: print(c, "мало стакана"); continue
        x, mid = feats(D, i, B); lm = np.log(mid); q = np.zeros(N); q[60:] = (lm[60:]-lm[:-60])**2; cq = cs(q); sg = np.maximum(np.sqrt((cq[i+1]-cq[i+1-3600])/3600), 1e-4); e = [(lm[i]-lm[i-k])/sg/np.sqrt(k/60) for k in (900, 3600)]
        for b, a in ((D["gb"], D["gs"]), (D["nb"], D["ns"])):
            u, v = cs(b), cs(a)
            for k in (900, 3600): p, w = u[i+1]-u[i+1-k], v[i+1]-v[i+1-k]; e.append((p-w)/(p+w+1e-12))
        e += [(bm[i]-bm[i-k])/5e-4 for k in (300, 900, 3600)] if bm is not None else [np.full(len(i), np.nan)]*3; e.append(((i % 28800)/28800)); e.append(((i % 3600)/3600))
        X.append(np.column_stack([x]+e).astype(np.float32)); Y.append(np.column_stack([lm[i+1+h]-lm[i+1] for h in H])); M.append(np.column_stack([T0+i, sg, ((ffill(D["ask"])-ffill(D["bid"]))/mid)[i]])); C += [c]*len(i)
    os.makedirs("out", exist_ok=True); np.savez_compressed(f"out/{ym}_{SET}.npz", X=np.vstack(X), Y=np.concatenate(Y).astype(np.float32), M=np.vstack(M), C=np.array(C)); print("монет", len(R), "строк", len(C))
