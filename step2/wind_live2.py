"""Две живые модели: «волна» (своё по секундам: BTC, рынок монет, поток, что не дошло) и «ветер» (только внешнее). Учёба май–сентябрь, подгонка октябрь–ноябрь, контроль декабрь по свежим ценам."""
exec(open("step2/wind_live.py").read().split("for h, j in YC.items():")[0])
F = {os.path.basename(f)[1:8]: np.load(f) for f in glob.glob("data/**/y*.npz", recursive=True)}; print("свежие цены:", list(F))
def fresh(m): z, K = F[m], D[m]["K"]; assert (z["K"][:, :2] == K[:, :2]).all(); return z["Y"]
for nm, cc in (("волна", own), ("ветер", [i for i in use if N[i][0] == "В"])):
    PK = dict(N=[N[i] for i in cc], h={}, версия=nm+" 1", sk=sklearn.__version__)
    for h, j in YC.items():
        y = [b["Y"][:, j].astype(float) for b in (a, c, t)]; k = [np.isfinite(v) & (v != 0) for v in y]; m = HC(max_iter=200, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=2000, l2_regularization=20, random_state=1).fit(a["X"][k[0]][:, cc], y[0][k[0]] > 0)
        fc = np.concatenate([fresh(q) for q in ("2026-10", "2026-11")]); fy = fc[:, 1+4*(1, 5, 15).index(h)]; kf = np.isfinite(fy) & (fy != 0); q = m.predict_proba(c["X"][kf][:, cc])[:, 1]; i = IR(out_of_bounds="clip", y_min=.05, y_max=.95).fit(q, fy[kf] > 0); pc = i.predict(q); th = max(.55, float(np.quantile(np.maximum(pc, 1-pc), .97))); u = np.abs(fy[kf])/(c["K"][kf, 2]*math.sqrt(h))
        ft = fresh("2026-12"); y2 = ft[:, 1+4*(1, 5, 15).index(h)]; k2 = np.isfinite(y2) & (y2 != 0); p = i.predict(m.predict_proba(t["X"][k2][:, cc])[:, 1]); yy = y2[k2] > 0; C = np.maximum(p, 1-p); ok = (p >= .5) == yy; mv = y2[k2]*np.where(p >= .5, 1, -1); g = t["K"][k2, 0]//86400
        print(f"{nm}, {h} мин, декабрь по свежим ценам: верно {100*ok.mean():.2f}% |", " | ".join(f"порог {x:.3f} ({w.sum()}): {100*C[w].mean():.1f}→{100*ok[w].mean():.1f}, ход {1e4*mv[w].mean():+.2f} (t {t_(mv[w], g[w]):.1f}), вверх {100*(p[w] >= .5).mean():.0f}%" for x in (float(np.quantile(C, .9)), th, float(np.quantile(C, .99))) for w in [C >= x] if w.sum() > 50), flush=True); PK["h"][h] = (m, i.X_thresholds_, i.y_thresholds_, (float(np.quantile(u, .25)), float(np.quantile(u, .9))), th)
    pickle.dump(PK, open(f"step2/out/wind_live2/{dict(волна='wave', ветер='wind')[nm]}.pkl", "wb"))
