"""Четвёртый круг и листы экзамена. PREREG_HEAR.md"""
from hear_c import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression as LR; from sklearn.metrics import roc_auc_score as auc
Z = load(("y22", "old", "new")); RNG = np.random.default_rng(20270102); DD, D2 = [], []
fetch(RUND, "dec_day", "data"); z_ = np.load(glob.glob("data/**/day.npz", recursive=True)[0]); ib = [str(x) for x in z_["names"]].index("BTC"); bc = z_["c"][ib].astype(float); sm = rollm(bc[None], 50)[0]; WEA = bc > sm
for e, z in Z.items():
    if e == "new" and not OPEN: continue
    c, r, s, do, ok, ev, n, EP = episodes(z); M, N = c.shape; yr = np.array([time.gmtime(z["T0"]+t*3600).tm_year for t in range(N)]); b = list(z["names"]).index("BTC"); mkh = np.nan_to_num(np.nanmean(np.where(ok, r, np.nan), 0)); CM = np.cumsum(mkh); sh = {d: ev[d].sum(0)/np.maximum(n, 1) for d in ev}; gen = (sh[-1] > .15) & (n >= 40); cg = np.concatenate([[0], np.cumsum(gen)]); lone = np.where(sh[-1] < .02, ev[-1].sum(0), 0); cl = np.concatenate([[0], np.cumsum(lone)]); C2 = np.concatenate([[0], np.cumsum(mkh**2)])
    for t in range(823, N-80, 24):
        if cg[t+1]-cg[t-23] > 0 or n[t] < 30: continue
        DD.append((yr[t], t, math.log(math.sqrt((C2[t+1]-C2[t-23])/24)+1e-6), math.log(math.sqrt((C2[t+1]-C2[t-167])/168)+1e-6), math.log1p(100*(cl[t+1]-cl[t-23])/n[t]), float(cg[t+73]-cg[t+1] > 0)))
    w_ = lambda t: bool(WEA[(z["T0"]+(t+1)*3600)//86400-T0//86400-1]); cf = z["cf"]; bk = lambda t, w: np.nanmean(np.where(ok[:, t], np.expm1(c[:, t+1+w]-c[:, t+1]), np.nan)); E1 = EP[-1]
    def ro(t): return (yr[t], t, w_(t), sum(0 < t-x <= 336 for x in E1), *[np.expm1(c[b, t+1+w]-c[b, t+1]) for w in (24, 72)], *[bk(t, w) for w in (24, 72)])
    for t in E1:
        if 800 < t < N-80: D2.append((1, *ro(t)))
    for t in RNG.choice(np.arange(800, N-80), 1500, replace=False):
        if n[t] >= 30: D2.append((0, *ro(int(t))))
DD = np.array(DD); D2 = np.array(D2, float); tr, te = DD[:, 0] <= 2023, DD[:, 0] == 2024
def d1(tr, te, lab):
    o = []
    for nm, k in (("размах", [2, 3]), ("трещины", [4]), ("размах и трещины", [2, 3, 4])): m = LR(C=1).fit(DD[tr][:, k], DD[tr, 5]); o.append("%s AUC %.3f" % (nm, auc(DD[te, 5], m.predict_proba(DD[te][:, k])[:, 1])))
    print("Д1", lab, "суток", te.sum(), "общая сдача в %.0f%%:" % (100*DD[te, 5].mean()), "; ".join(o))
d1(tr, te, "учёба 2022–23 → 2024")
if OPEN: d1(DD[:, 0] <= 2024, DD[:, 0] >= 2025, "учёба 2022–24 → 2025–26")
for wn, wf in (("погода жива", 1), ("погода плохая", 0)):
    for on, of in (("все", None), ("первая за 14 суток", 0), ("повторная", 1)):
        for an, k in (("биткоин 24ч", 5), ("биткоин 72ч", 6), ("рынок 24ч", 7), ("рынок 72ч", 8)):
            o = []
            for y in sorted(set(D2[:, 1]))+["все"]:
                q = D2[(D2[:, 3] == wf) & ((D2[:, 1] == y) if y != "все" else True)]; a = q[(q[:, 0] == 1) & (True if of is None else ((q[:, 4] > 0) == of))][:, k]; c0 = q[q[:, 0] == 0][:, k]; a = a[np.isfinite(a)]
                o.append(f"{y if y == 'все' else int(y)}: " + (f"n {len(a)}" if len(a) < 4 else "n %d %+.2f%% (случайный час %+.2f%%, t %.1f)" % (len(a), 100*(a.mean()-.004), 100*(np.nanmean(c0)-.004), (a.mean()-np.nanmean(c0))/(a.std(ddof=1)/math.sqrt(len(a))))))
            print("Д2", wn+",", on+",", an+":", " | ".join(o))
# листы экзамена
if not os.path.exists("step2/HEAR_EXAM_DONE"):
    z = Z["new"]; c, r, s, do, ok = prep_(z); M, N = c.shape; lo = (ts(2026, 11, 1)-z["T0"])//3600; hi = min(N-76, (ts(2026, 12, 27)-z["T0"])//3600); print("часы экзамена", day(z["T0"]+lo*3600), day(z["T0"]+hi*3600)); CM = np.cumsum(np.nan_to_num(np.nanmean(np.where(ok, r, np.nan), 0))); P = []; us = set(); rg = np.random.default_rng(777)
    while len(P) < 36:
        t = int(rg.integers(lo, hi)); g = np.where(ok[:, t] & np.isfinite(c[:, t-336:t+74]).all(1) & np.isfinite(z["lsr"][:, t-336:t+1]).all(1) & (z["oi"][:, t-336:t+1] > 0).all(1))[0]; g = np.array([i for i in g if i not in us]); a = np.abs(c[g, t]-c[g, t-24])/s[g, t]; g = g[a > np.quantile(a, .5)]; i = int(rg.choice(g)); us.add(i); P.append((i, t))
    sf = set(rg.choice(36, 12, replace=False).tolist()); KEY = []; os.makedirs("step2/out/hear_d", exist_ok=True)
    for sh_ in range(3):
        F, A = plt.subplots(9, 4, figsize=(16, 15), gridspec_kw=dict(height_ratios=[3, 1.2, 1.1]*3))
        for k in range(12):
            q = sh_*12+k; i, t = P[q]; R = k//4; C = k % 4; ix = np.arange(t-335, t+1); dr = r[i, ix]; dm = np.diff(CM)[ix-1]; dl = np.diff(np.log(z["lsr"][i].astype(float)))[ix-1]; dO = do[i, ix]; qq = z["q"][i, ix]; tb = z["tb"][i, ix]
            if q in sf: p = rg.permutation(336); dr, dm, dl, dO, qq, tb = dr[p], dm[p], dl[p], dO[p], qq[p], tb[p]
            up = lambda d, e: np.exp(np.cumsum(np.nan_to_num(d))-np.nansum(d))*e; x = np.arange(-335, 1); a = A[3*R:3*R+3, C]; a[0].plot(x, up(dr, 100), "k", lw=.9); a[0].plot(x, up(dm, 100), color="tab:red", lw=.7, alpha=.7); a[0].set_title(f"{q+1}   размах {100*s[i, t]:.0f}%", fontsize=9, pad=2); a[0].grid(alpha=.3); a[1].plot(x, up(dl, float(z["lsr"][i, t])), color="tab:blue", lw=.8); tw = a[1].twinx(); tw.plot(x, up(dO, 100), color="tab:orange", lw=.8); tw.tick_params(labelsize=5); a[2].bar(x, qq/np.nanmean(qq), width=1, color="0.75"); tw = a[2].twinx(); tw.plot(x, 100*np.convolve(np.nan_to_num(tb, nan=.5)-.5, np.ones(12)/12, "same"), color="tab:green", lw=.8); tw.axhline(0, color="g", lw=.4); tw.set_ylim(-8, 8); tw.tick_params(labelsize=5); [v.tick_params(labelsize=5) for v in a]; KEY.append(dict(n=q+1, i=i, t=t, sh=int(q in sf)))
        F.tight_layout(pad=.4); F.savefig(f"step2/out/hear_d/exam{sh_+1}.png", dpi=88); plt.close(F)
    json.dump(KEY, open("give/hkey.json", "w"))
print("конец")
