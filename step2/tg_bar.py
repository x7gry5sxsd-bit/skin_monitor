"""Планка для Telegram: сколько в день выходит крупных бурь и как часто сбываются. Октябрь–декабрь 2026, та же таблица «качнёт»."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import sklearn, sklearn.ensemble; sys.path = _p
from lib import *
import glob, pickle; PK = pickle.load(open("step2/out/front_live/model.pkl", "rb")); ST = json.load(open("step2/out/leaf_storm/storm.json")); HZ = (1, 5, 15, 60, 240, 1440); QQ = np.linspace(0, 1, 201); D = []
for f in sorted(glob.glob("data/**/f2026-1*.npz", recursive=True)): z = np.load(f); D.append((z["X"], z["Y"], z["K"], z["S"])); FN = [str(x) for x in z["F"]]
ix = [FN.index(n) for n in PK["F"]]
for h in (5, 15):
    q0 = np.array(ST[str(h)]); i = HZ.index(h); R = []
    for X, Y, K, S_ in D:
        sh = Y[:, -1]*math.sqrt(h); s = np.exp(PK["sc"][h].predict(X[:, ix]))*sh; u = np.maximum(Y[:, 5*i+1], -Y[:, 5*i+2]); best = np.zeros((len(sh), 2))
        for k in (1, 1.5, 2, 3, 4): p = 1-np.interp(k*sh/s, q0, QQ); w = p >= .7; best[w] = np.c_[p, k*sh][w]
        w = best[:, 1] > 0; R.append(np.c_[K[w, 0], K[w, 1]+1000*len(R), best[w], u[w]])
    R = np.concatenate(R); R = R[np.argsort(R[:, 0])]; days = len(set(R[:, 0]//1440)); print(f"\n{h} мин: дней {days}, случаев с вероятностью от 70%: {len(R)}")
    for X_ in (.01, .015, .02, .025, .03, .04, .05, .07, .1):
        last = {}; o = []
        for t, c, p, e, u in R[R[:, 2+1] >= X_]:
            if t-last.get(c, -9e9) < 180: continue
            last[c] = t; o.append((t//1440, p, u >= e, u, len({a for a in last}) ))
        if not o: continue
        o = np.array(o); n = np.bincount((o[:, 0]-o[:, 0].min()).astype(int)); print(f"  от {100*X_:g}%: в день {len(o)/days:.1f} (медиана {np.median(n):.0f}, худший {n.max()}), обещала {100*o[:, 1].mean():.0f}% сбылось {100*o[:, 2].mean():.0f}%, средний размах {100*o[:, 3].mean():.1f}%")
