"""Кто именно в плюсе среди акций и металлов; сеть, поставленная заранее, — в отдельном прогоне."""
import os, sys; src = open("step2/net_sum.py").read(); exec(src.split('print("\\n=== СРЕДНИЙ РЫБАК')[0])
for q in ((1, 1, .6, 18000, 1, 1), (1, 2, .6, 18000, 1, 1), (0, 1, .6, 18000, 1, 1), (1, 0, 0., 18000, 0, 0)):
    i = CFG.index(q); print("\n", q); R = []
    for c in sorted(set(C[TR == 1])):
        w = (C == c) & (TR == 1); a, b = Z[w & ST][:, i], Z[w & TU][:, i]; o = lambda z: f"{z[:, 1].sum()/max(z[:, 8].sum(), 1e-9):+.1f} б.п. ({z[:, 0].sum():.0f} сделок, {len(z)} дн, + {(z[:, 1] > 0).sum()})" if len(z) and z[:, 0].sum() else "нет"; R.append((-b[:, 0].sum() if len(b) else 0, c, SP[w].mean(), TO[w].mean()/1e6, o(a), o(b)))
    for r in sorted(R): print(f"   {r[1]}: ширина {r[2]:.1f}, оборот {r[3]:.1f} млн $ | {r[4]} → {r[5]}")
    w = (TR == 1) & (Z[:, i, 0] > 0); print("  по дням:", [(time.strftime("%d.%m", time.gmtime(d)), int(Z[w & (D == d)][:, i, 1].sum()), len(set(C[w & (D == d)]))) for d in sorted(set(D[w]))])
