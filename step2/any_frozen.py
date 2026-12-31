"""Замороженная модель 2025 года на другом времени."""
from anylin import *
import gzip as gz
B = pickle.load(gz.open("step2/out/any_new/model.pkl.gz", "rb")); D = make(); I, T = D["I"], D["T"]; X = np.column_stack([D["X"], B["pc"].transform((D["SH"]-B["mu"])/B["sd"]).astype(np.float32)]); al = np.ones(len(T), bool)
X[:, B["names"].index("фандинг сутки")] = np.where(np.isfinite(D["cf"][I, T]), X[:, B["names"].index("фандинг сутки")], np.nan)
for A, L_ in (("вверх/вниз", D["Y"]), ("против рынка", D["Z"])):
    for h in HZ:
        p = B["MD"][A, h].predict_proba(X)[:, 1]; u = abs(p-.5); print(" %s %3d ч: %s; если всегда «вниз» — %.1f%%" % (A, h, sho(acc(p, L_[h], T, h)), 100*np.mean(L_[h][np.isfinite(L_[h])] < 0)))
        for n_, z in (("верхние 20%", 1), ("верхние 5%", 2), ("верхний 1%", 3)): k = u >= B["TH"][A, h][z]; print("      %s (%.1f%% графиков): %s | %s" % (n_, 100*k.mean(), sho(acc(p, L_[h], T, h, k)), money(p, D, h, k)))
        k = np.maximum(p, 1-p) >= .55; print("      обещано ≥ 55%%: %.1f из 100, %s" % (100*k.mean(), sho(acc(p, L_[h], T, h, k))), flush=True)
        if OLD and ERA == "old": 
            for y_ in (0, 1): k = (T//8760) == y_; print("      год %d: %s" % (2023+y_, sho(acc(p, L_[h], T, h, k))))
br = brain(D)
for n_, s_ in (("новички и платящие", -1), ("старожилы", 1)): k = br == s_; print(" мозг, %s: %.1f из 100, 24 ч %s; 72 ч %s" % (n_, 100*k.mean(), sho(acc(np.where(br > 0, .9, .1), D["Z"][24], T, 24, k)), sho(acc(np.where(br > 0, .9, .1), D["Z"][72], T, 72, k))))
y = D["Z"][24]; print(" по одному признаку, 24 ч против рынка:"); rs = sorted(((tt(a), n_, a.mean()) for n_, a in ((n_, ic(X[:, j], y, T//24)) for j, n_ in enumerate(B["names"])) if len(a) > 9), key=lambda r: -abs(r[0]))
for a, n_, m in rs[:20]: print("    %-24s %+.3f (t %.1f)" % (n_, m, a))

L_ = json.load(open("step2/out/any_two/lin.json")); R = rankm(D); per = {"2022": al} if ERA == "y22" else {"2023": T < 8760, "2024": T >= 8760}
print("\n=== Л9 и Л10 на закрытом времени ===")
for y_, k in per.items():
    print(y_)
    for h in (24, 72, 168): report(y_+" деревья", B["MD"]["против рынка", h].predict_proba(X)[:, 1], D, h, k, B["TH"]["против рынка", h][1:3]); report(y_+" мерка", lp(L_, h, R), D, h, k, L_[str(h)]["th"][1:3])
    for h in (24, 72, 168):
        p = lp(L_, h, R); u = abs(p-.5); th = [0]+L_[str(h)]["th"]+[1]
        for a, b in zip(th, th[1:]):
            for s_ in (-1, 1): c = k & (u >= a) & (u < b) & ((p > .5) == (s_ > 0)); print("  СТУПЕНЬ %s | %d ч | %+d | от %.4f | n %d | верно %s | доллары %.1f%%" % (y_, h, s_, a, c.sum(), sho(acc(p, D["Z"][h], T, h, c)), 100*np.nanmean((np.sign(D["Y"][h]) == s_)[c]) if c.sum() else 0))
