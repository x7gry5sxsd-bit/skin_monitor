"""Лист 2: очевидность. PREREG_HEAR.md"""
from hear_c import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fetch(53076116615, "hear_d", "k"); Z = load(("new",))
if 1:
    z = Z["new"]; c, r, s, do, ok = prep_(z); M, N = c.shape; lo = (ts(2026, 11, 1)-z["T0"])//3600; hi = min(N-76, (ts(2026, 12, 27)-z["T0"])//3600); print("часы экзамена", day(z["T0"]+lo*3600), day(z["T0"]+hi*3600)); CM = np.cumsum(np.nan_to_num(np.nanmean(np.where(ok, r, np.nan), 0))); P = []; us = set(); old = {(x['i']) : x['t'] for x in json.load(open(glob.glob('k/**/hkey.json', recursive=True)[0]))}; rg = np.random.default_rng(778)
    while len(P) < 48:
        t = int(rg.integers(lo, hi)); g = np.where(ok[:, t] & np.isfinite(c[:, t-336:t+74]).all(1) & np.isfinite(z["lsr"][:, t-336:t+1]).all(1) & (z["oi"][:, t-336:t+1] > 0).all(1))[0]; g = np.array([i for i in g if i not in us]); a = np.abs(c[g, t]-c[g, t-24])/s[g, t]; g = g[a > np.quantile(a, .5)]; i = int(rg.choice(g)); 
        if i in old and abs(old[i]-t) < 168: continue
        us.add(i); P.append((i, t))
    sf = set(); KEY = []; os.makedirs("step2/out/hear_g", exist_ok=True)
    for sh_ in range(4):
        F, A = plt.subplots(9, 4, figsize=(16, 15), gridspec_kw=dict(height_ratios=[3, 1.2, 1.1]*3))
        for k in range(12):
            q = sh_*12+k; i, t = P[q]; R = k//4; C = k % 4; ix = np.arange(t-335, t+1); dr = r[i, ix]; dm = np.diff(CM)[ix-1]; dl = np.diff(np.log(z["lsr"][i].astype(float)))[ix-1]; dO = do[i, ix]; qq = z["q"][i, ix]; tb = z["tb"][i, ix]
            if q in sf: p = rg.permutation(336); dr, dm, dl, dO, qq, tb = dr[p], dm[p], dl[p], dO[p], qq[p], tb[p]
            up = lambda d, e: np.exp(np.cumsum(np.nan_to_num(d))-np.nansum(d))*e; x = np.arange(-335, 1); a = A[3*R:3*R+3, C]; a[0].plot(x, up(dr, 100), "k", lw=.9); a[0].plot(x, up(dm, 100), color="tab:red", lw=.7, alpha=.7); a[0].set_title(f"{q+1}   размах {100*s[i, t]:.0f}%", fontsize=9, pad=2); a[0].grid(alpha=.3); a[1].plot(x, up(dl, float(z["lsr"][i, t])), color="tab:blue", lw=.8); tw = a[1].twinx(); tw.plot(x, up(dO, 100), color="tab:orange", lw=.8); tw.tick_params(labelsize=5); a[2].bar(x, qq/np.nanmean(qq), width=1, color="0.75"); tw = a[2].twinx(); tw.plot(x, 100*np.convolve(np.nan_to_num(tb, nan=.5)-.5, np.ones(12)/12, "same"), color="tab:green", lw=.8); tw.axhline(0, color="g", lw=.4); tw.set_ylim(-8, 8); tw.tick_params(labelsize=5); [v.tick_params(labelsize=5) for v in a]; KEY.append(dict(n=q+1, i=i, t=t, sh=int(q in sf)))
        F.tight_layout(pad=.4); F.savefig(f"step2/out/hear_g/exam{sh_+1}.png", dpi=88); plt.close(F)
    json.dump(KEY, open("give/gkey.json", "w"))
print("конец")
