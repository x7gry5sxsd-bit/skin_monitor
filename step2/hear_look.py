"""Смотрю: двойники по всем приборам с противоположным финалом. Учебные годы. Лист 1 — без финала, лист 2 — с финалом."""
from hear_lib import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
Z = load(("y22", "old")); rg = np.random.default_rng(11); P = []
for e, z in Z.items():
    n = z["H"].shape[2]; c = z["H"][:, 3]; X, I, Y = [], [], []
    for h in range(800, n-100, 31):
        S = snap(z, h); f = np.log(c[:, h+72]/c[:, h])/z["s7"][:, h]/1.7; k = np.where(z["ok"][:, h] & np.isfinite(S).all(1) & np.isfinite(f) & (np.abs(f) >= 1.1))[0]; X += list(S[k]); I += [(e, i, h) for i in k]; Y += list(f[k])
    X = np.array(X); Y = np.array(Y); print(e, len(X)); U = (X-np.median(X, 0))/(np.quantile(X, .84, 0)-np.quantile(X, .16, 0)+1e-9)*2; U = np.clip(U, -4, 4); act = np.abs(X[:, 1]) + np.abs(X[:, 2]); cand = rg.permutation(np.where(act > np.quantile(act, .5))[0])[:2500]; D = []
    for j in cand:
        d = ((U-U[j])**2).sum(1); d[(np.sign(Y) == np.sign(Y[j])) | np.array([x[1] == I[j][1] or abs(x[2]-I[j][2]) < 336 for x in I])] = 1e9; m = int(np.argmin(d)); D.append((d[m], j, m))
    D.sort(); used = set(); k = 0
    for d, a, b in D:
        if {a, b} & used or k >= (12 if e == "y22" else 24): continue
        used |= {a, b}; k += 1; P.append((round(float(d), 1), e, I[a], I[b], float(Y[a]), float(Y[b])))
P = [P[i] for i in rg.permutation(len(P))]; os.makedirs("step2/out/hear_look", exist_ok=True); KEY = []
def draw(ax, e, i, h, fut, ttl):
    z = Z[e]; w = 336; a, b = h-w, h+(96 if fut else 0)+1; x = np.arange(a, b)-h; c = z["H"][i, 3, a:b]/z["H"][i, 3, h]*100; ax[0].plot(x, c, lw=.9, color="k"); ax[0].axvline(0, color="r", lw=.6); ax[0].set_title(ttl, fontsize=8, pad=2); ax[0].grid(alpha=.3); g = np.where(x <= 0)[0]
    L = z["lsr"][i, a:h+1]; o = z["oi"][i, a:h+1]; o = o/o[-1]*100; ax[1].plot(x[g], L, lw=.8, color="tab:blue"); t = ax[1].twinx(); t.plot(x[g], o, lw=.8, color="tab:orange"); t.tick_params(labelsize=5)
    tb = np.convolve(np.nan_to_num(z["tb"][i, a:h+1], nan=.5)-.5, np.ones(12)/12, "same")*100; q = z["q"][i, a:h+1]; ax[2].bar(x[g], q/np.nanmean(q), width=1, color="0.75"); t = ax[2].twinx(); t.plot(x[g], tb, lw=.8, color="tab:green"); t.axhline(0, lw=.4, color="g"); t.set_ylim(-8, 8); t.tick_params(labelsize=5)
    for q_ in ax: q_.tick_params(labelsize=5); q_.set_xlim(-w, 98 if fut else 4)
for s in range(0, len(P), 4):
    sub = P[s:s+4]
    fl = [int(rg.integers(2)) for _ in sub]
    for fut in (0, 1):
        F, A = plt.subplots(6, 4, figsize=(15, 11), gridspec_kw=dict(height_ratios=[3, 1.3, 1.3]*2))
        for k, (d, e, a, b, ya, yb) in enumerate(sub):
            for r, (m, y) in enumerate(((a, ya), (b, yb)) if fl[k] else ((b, yb), (a, ya))):
                draw(A[3*r:3*r+3, k], e, m[1], m[2], fut, f"пара {s+k+1}{'АБ'[r]}, непохожесть {d}" + (f"  финал {'ВВЕРХ' if y > 0 else 'ВНИЗ'} {y:+.1f}" if fut else ""))
                if not fut: KEY.append((f"{s+k+1}{'АБ'[r]}", "вверх" if y > 0 else "вниз"))
        F.tight_layout(pad=.4); F.savefig(f"step2/out/hear_look/s{s//4+1}_{'b' if fut else 'a'}.png", dpi=95); plt.close(F)
json.dump(KEY, open("give/key.json", "w"), ensure_ascii=False); print("пар", len(P), "ключ во вложении")
