"""Стрелка сделки, часть 6: живой код сервера (ветка claude/hand, xhelm.signs) против расчёта на истории. Поздняя половина, сделки Е. Аргумент: запуск съёмки"""
from helm_lib import *; import types
subprocess.run("pip install -q flask requests; git fetch -q --depth 1 origin claude/hand && rm -rf /tmp/srv && mkdir /tmp/srv && git archive FETCH_HEAD xhelm.py xsay.py xdecide.py xpupil.py | tar x -C /tmp/srv", shell=True, check=True); os.environ.update(XDECIDE_ON="0", XPUPIL_ON="0", XHELM_ON="0")
from flask import Flask
mm = types.ModuleType("mm_scanner"); mm.app = Flask("x"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = set(); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; sys.modules.update(mm_scanner=mm, xpaper=xp); sys.path.insert(0, "/tmp/srv"); import xhelm as H
X, I = load(sys.argv[1], MID+2*86400); T = trade(X); E = np.array([e["E"] == 1 for e in I]) & np.isfinite(T["px"]); X = X[E]; I = [e for e, k in zip(I, E) if k]; T = {k: v[E] for k, v in T.items()}; S, V, REM, FL, LV = hand(X, T); F = feats(X, I, T); f = lambda n: F[:, :, fi[n]]; m = np.arange(LIM)[None]; Z = (f("покупки60") >= .55) & (f("ход60") > 0) & (m >= 60); a = first(Z, LV); PW = ["перевес60", "позиции60", "рынок60", "премия60", "оборот60"]; A = np.clip(np.stack([np.nan_to_num(f(n)) for n in PW], 2).astype(float), -5, 5); hs = np.maximum(f("размах")/math.sqrt(24), 1e-4); pred = H.BE[0]+A@np.array(H.BE[1:]); res = (np.clip(f("ход60")/hs, -8, 8)-pred)/H.SD
off = []; agree = np.zeros(5); n5 = 0; D = []; rg = np.random.default_rng(1); ix = rg.choice(len(I), 200, replace=False)
for i in ix:
    e = I[i]; t0 = e["t"]; x = X[i].astype(float); tm = lambda j: t0+60*(j-B0); K = {tm(j): (x[3, j], x[4, j], x[5, j], x[2, j], x[0, j]) for j in range(x.shape[1]) if np.isfinite(x[3, j])}; oi = {tm(j)+60: x[10, j] for j in range(x.shape[1]) if (tm(j)+60) % 300 == 0 and x[10, j] > 0}; pr = {tm(j): 100*x[9, j] for j in range(x.shape[1]) if np.isfinite(x[9, j])}; H.MR.clear()
    for j in range(5, x.shape[1]):
        if (tm(j)+60) % 300 == 0: H.MR[tm(j)+60-300] = x[13, j]-x[13, j-5]
    vr = max(np.nansum(x[4, B0-75:B0]), 1.)/75*60; o = [v for k, v in oi.items() if k <= t0]; g = dict(t=t0, s7=e["s7"], vr=vr, bx=x[0, B0], поз0=o[-1] if o else None, дно=x[0, B0], дно_t=t0); got = -1
    for j in range(B0, B0+LIM):
        t = tm(j)
        if t not in K: continue
        if K[t][3] < g["дно"]*(1-1e-9): g["дно"], g["дно_t"] = K[t][3], t+60
        q = j-B0
        if not LV[i, q]: break
        s = H.signs(g, K, dict(oi=oi, pr=pr), t)
        if s is None: continue
        P, main, w, r = s
        if got < 0 and main and (t+60-t0)//60 > 60: got = q
        if q >= 60 and q % 7 == 0:
            h = [res[i, q] >= 1.5, f("позиции с входа")[i, q] >= .15 and f("ход60")[i, q] >= 0, f("без нового дна")[i, q] >= 2 and f("от входа")[i, q] < .03, f("покупки60")[i, q] >= .535 and f("ход60")[i, q] > 0, f("рынок с входа")[i, q] >= .02]; agree += [bool(p[1]) == bool(z) for p, z in zip(P, h)]; n5 += 1; D.append(w/hs[i, q]-pred[i, q])
    off.append((got, int(a[i])))
off = np.array(off); print("сделок", len(off), "| минута сигнала совпала у %d, обе молчат у %d, разошлись у %d" % (((off[:, 0] == off[:, 1]) & (off[:, 1] >= 0)).sum(), (off < 0).all(1).sum(), (off[:, 0] != off[:, 1]).sum()), "| примеры расхождений", off[off[:, 0] != off[:, 1]][:8].tolist()); print("пять признаков, минут", n5, "совпадают, %:", dict(zip([p[0] for p in P], (100*agree/n5).round(1))), "| ожидаемый ход, средняя разница в обычных ходах %.3f, разброс %.3f" % (np.mean(D), np.std(D)))
