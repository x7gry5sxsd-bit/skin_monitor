"""Н. Почему на графиках с новостью точнее: след или состав монет."""
from anylib import *
import gzip as gz
B = pickle.load(gz.open("step2/out/any_new/model.pkl.gz", "rb")); D = make(); I, T, X0 = D["I"], D["T"], D["X"]; X = np.column_stack([X0, B["pc"].transform((D["SH"]-B["mu"])/B["sd"]).astype(np.float32)]); te = T >= (ts(2026, 1, 1)-T0)//3600; nm = D["nm"]; names = D["names"]
src = open("step2/any_new.py").read(); a = src.index('R = json.load(gzip.open("step2/out/news_get'); b = src.index('NX = np.column_stack'); exec(src[a:b]); n24 = nf(0, 24); n7 = nf(0, 168); tone = nf(1, 24)
for h in (24, 72, 168):
    Z = D["Z"][h]; p = B["MD"]["против рынка", h].predict_proba(X)[:, 1]; v = te & np.isfinite(Z); hit = np.where(v, ((p > .5) == (Z > 0)).astype(float), np.nan); u = abs(p-.5); sz = X0[:, names.index("размах")]; g = T//BLK[h]; N_ = n24 > 0
    print("\n%d ч: с новостью %.1f%% (n %d), без %.1f%%; уверенность с новостью %.3f, без %.3f; ответ «отстанет» у %.0f%% и %.0f%%" % (h, 100*np.nanmean(hit[v & N_]), (v & N_).sum(), 100*np.nanmean(hit[v & ~N_]), u[v & N_].mean(), u[v & ~N_].mean(), 100*(p[v & N_] < .5).mean(), 100*(p[v & ~N_] < .5).mean()))
    qs = np.digitize(sz, np.quantile(sz[v], np.linspace(.1, .9, 9))); qu = np.digitize(u, np.quantile(u[v], np.linspace(.1, .9, 9))); st = qs*100+qu*2+(p > .5); base_ = {s_: np.nanmean(hit[v & ~N_ & (st == s_)]) for s_ in np.unique(st[v])}; k = np.where(v & N_)[0]; d = np.array([hit[j]-base_.get(st[j], np.nan) for j in k]); f = np.isfinite(d); d, k = d[f], k[f]; hf = T[k] < np.median(T[k])
    print("   (1) против таких же по размаху, уверенности и стороне: %+.1f п.п. (t %.1f), половины %+.1f / %+.1f" % (100*d.mean(), ct(d, g[k]), 100*d[hf].mean(), 100*d[~hf].mean()))
    dd, gg, kk = [], [], []; by = collections.defaultdict(list); [by[I[j]].append(j) for j in np.where(v & ~N_ & (n7 == 0))[0]]
    for j in k:
        z = [q for q in by.get(I[j], []) if abs(T[q]-T[j]) <= 21*24 and (p[q] > .5) == (p[j] > .5)]
        if len(z) >= 3: dd.append(hit[j]-np.mean(hit[z])); gg.append(g[j]); kk.append(u[j]-np.mean(u[z]))
    print("   (2) та же монета, та же сторона, дни без новостей рядом: %+.1f п.п. (t %.1f), n %d; уверенность в день новости выше на %.3f" % (100*np.mean(dd), ct(dd, gg), len(dd), np.mean(kk)))
    if h == 24:
        c = collections.Counter(nm[I[j]] for j in k); print("   монет с новостью", len(c), "чаще всего", c.most_common(15)); top = {a for a, _ in c.most_common(10)}; m = np.array([nm[I[j]] in top for j in k]); print("   без десяти самых частых: %+.1f п.п. (t %.1f), n %d" % (100*d[~m].mean(), ct(d[~m], g[k][~m]), (~m).sum()))
        for lab, z in (("хорошая", tone[k] > 0), ("плохая", tone[k] < 0), ("без тона", tone[k] == 0), ("одна новость", n24[k] == 1), ("две и больше", n24[k] > 1), ("говорю «отстанет»", p[k] < .5), ("говорю «обгонит»", p[k] > .5)): print("      %s: n %d, сырые %.1f%%, сверх таких же %+.1f п.п. (t %.1f); монета против рынка среднее %+.2f%%, медиана %+.2f%%" % (lab, z.sum(), 100*hit[k][z].mean(), 100*d[z].mean(), ct(d[z], g[k][z]) if z.sum() > 30 else 0, 100*np.expm1(Z[k][z]).mean(), 100*np.median(Z[k][z])))
        for n_ in ("размах", "вошли за сутки", "оборот сутки/неделя", "толпа", "покупки 24ч", "ОИ 24ч", "ход 24ч", "лонги в убытке", "шорты в убытке", "оборот"): x = X0[:, names.index(n_)]; print("      %-22s с новостью %+.2f, без %+.2f" % (n_, np.nanmedian(x[v & N_]), np.nanmedian(x[v & ~N_])))
        s = np.sign(p[k]-.5); y = D["Y"][24][k]; fu = D["F"][24][k]; r = s*(np.expm1(y)-fu)-.004; q = np.isfinite(r); print("   деньги на графиках с новостью: %+.2f%% (t %.1f)" % (100*r[q].mean(), ct(r[q], g[k][q])))
