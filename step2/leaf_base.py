"""После рывка: как часто назад, сколько приносит возврат и сколько отнимает продолжение. Описание уже открытых данных, новых проверок нет."""
from lib import *
import glob; D = {}
for f in sorted(glob.glob("data/**/l*.npz", recursive=True)): z = np.load(f); D[os.path.basename(f)[1:8]] = {k: z[k] for k in "XYK"}; FN = [str(x) for x in z["F"]]
def t_(v, g): u, k = np.unique(g, return_inverse=True); m = v.mean(); d = np.bincount(k, v-m); return m/(math.sqrt((d**2).sum()*len(u)/(len(u)-1))/len(v))
P = {"январь–сентябрь 2026": [f"2026-{m:02d}" for m in range(1, 10)], "октябрь–декабрь 2026": ["2026-10", "2026-11", "2026-12"], "2025": ["2025-03", "2025-07", "2025-10"]}
for lab, ms in P.items():
    X, Y, K = (np.concatenate([D[m][k] for m in ms]) for k in "XYK"); real = K[:, 3] == 1; mv = X[:, FN.index("Ш ход")]; g = K[:, 0]//86400
    for nm, w0 in (("все рывки", real), ("рывки от 1,5%", real & (mv >= 1.5)), ("рывки от 3%", real & (mv >= 3)), ("пустышка", ~real)):
        for late, off in (("через 2 с", 0), ("через 10 с", 5)):
            if nm != "все рывки" and off: continue
            o = []
            for i, h in enumerate((1, 5, 15)):
                v = Y[:, off+i].astype(float); w = w0 & np.isfinite(v) & (v != 0); u = -v[w]; b = u > 0; o.append(f"{h} мин: назад {100*b.mean():.1f}% (t {t_(b-.5, g[w]):.1f}), когда назад +{100*u[b].mean():.3f}%, когда дальше −{100*-u[~b].mean():.3f}%, в среднем {100*u.mean():+.4f}% (t {t_(u, g[w]):.1f})")
            r = Y[:, 3]; w = w0 & (r != 0); print(f"{lab}, {nm}, вход {late}, n {w0.sum()}:", " | ".join(o), f"| уровень туда раньше {100*(r[w] > 0).mean():.1f}% (t {t_((r[w] > 0)-.5, g[w]):.1f})" if not off else "", flush=True)
