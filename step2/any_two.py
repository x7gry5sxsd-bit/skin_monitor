from anylin import *
import gzip as gz
from sklearn.linear_model import LogisticRegression as LR
B = pickle.load(gz.open("step2/out/any_new/model.pkl.gz", "rb")); D = make(); I, T = D["I"], D["T"]; X = np.column_stack([D["X"], B["pc"].transform((D["SH"]-B["mu"])/B["sd"]).astype(np.float32)]); SPL = (ts(2026, 1, 1)-T0)//3600; tr, te = T < SPL-170, T >= SPL; R = rankm(D); L_ = {"признаки": LN}
print("=== Л9. Деревья и один размах, 2026 ===")
for h in (24, 72, 168): report("деревья", B["MD"]["против рынка", h].predict_proba(X)[:, 1], D, h, te, B["TH"]["против рынка", h][1:3])
print("\n=== Л10. Простая мерка, 2026 ==="); Q4 = (ts(2025, 10, 1)-T0)//3600
for h in (24, 72, 168):
    y = D["Z"][h]; f = lambda k: LR(C=1.0, max_iter=500).fit(R[k & np.isfinite(y)], y[k & np.isfinite(y)] > 0); m = f(tr); q = f(T < Q4-170); v = (T >= Q4) & (T < SPL-170); u = abs(q.predict_proba(R[v])[:, 1]-.5); L_[str(h)] = dict(w=[round(float(x), 4) for x in m.coef_[0]], b=round(float(m.intercept_[0]), 4), th=[round(float(np.quantile(u, z)), 4) for z in (.5, .8, .95, .99)]); print(h, "веса", dict(zip(LN, L_[str(h)]["w"])))
    report("мерка", lp(L_, h, R), D, h, te, L_[str(h)]["th"][1:3])
json.dump(L_, open("step2/out/any_two/lin.json", "w"), ensure_ascii=False)
def steps(nm_, D, k):
    for h in (24, 72, 168):
        p = lp(L_, h, R); u = abs(p-.5); th = [0]+L_[str(h)]["th"]+[1]
        for a, b in zip(th, th[1:]):
            for s_ in (-1, 1): c = k & (u >= a) & (u < b) & ((p > .5) == (s_ > 0)); print("  СТУПЕНЬ %s | %d ч | %+d | от %.4f | n %d | верно %s | доллары %.1f%%" % (nm_, h, s_, a, c.sum(), sho(acc(p, D["Z"][h], T, h, c)), 100*np.nanmean((np.sign(D["Y"][h]) == s_)[c]) if c.sum() else 0))
print("\nступени"); steps("2026", D, te)
from scipy.stats import skew
z = D["Z"][24][te & np.isfinite(D["Z"][24])]; w = D["w"][te & np.isfinite(D["Z"][24])]; q_ = np.digitize(w, np.quantile(w, np.linspace(.1, .9, 9)))
print("\nпочему прыгучие отстают: размах → доля отставших, медиана, среднее против рынка"); [print("   десятая %d (%.1f%% в сутки): отстали %.1f%%, медиана %+.2f%%, среднее %+.2f%%" % (j+1, 100*np.median(w[q_ == j]), 100*(z[q_ == j] < 0).mean(), 100*np.median(z[q_ == j]), 100*np.expm1(z[q_ == j]).mean())) for j in range(10)]
