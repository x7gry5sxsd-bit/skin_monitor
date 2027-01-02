"""Синоптик: живой код сервера (ветка claude/sky, xsky) против расчёта на истории: приборы, вероятности, исходы, костёр. Аргументы: запуск_Кореи запуск_мира запуск_sky_base"""
import sys, types, subprocess; A3 = sys.argv[3]
src = open("step2/sky_base.py").read(); exec(src[:src.index('print("случаев", collections.Counter')])
subprocess.run("pip install -q flask; git fetch -q --depth 1 origin claude/sky && rm -rf /tmp/srv && mkdir /tmp/srv && git archive FETCH_HEAD xsky.py xsay.py xdecide.py xpupil.py research/sky_night.py | tar x -C /tmp/srv; git fetch -q --depth 1 origin claude/sky-state && git show FETCH_HEAD:sky.json > /tmp/sky.json", shell=True, check=True); os.environ.update(XDECIDE_ON="0", XPUPIL_ON="0", XSKY_ON="0")
from flask import Flask
mm = types.ModuleType("mm_scanner"); mm.app = Flask("x"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = set(); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; sys.modules.update(mm_scanner=mm, xpaper=xp); sys.path[:0] = ["/tmp/srv", "/tmp/srv/research"]; import xsky as K, sky_night as NT
mod = json.load(open("/tmp/sky.json")); S.sort(key=lambda a: a[2]); rg = np.random.default_rng(4); pick = sorted(rg.choice(len(S), 400, replace=False)); D_, PD, OU, n = [], [], [], 0; nz = lambda v: None if v is None or not np.isfinite(v) else float(v)
for k in pick:
    sit, c, t, q = S[k]
    for Y_ in [y for y in M15 if y < time.gmtime(t).tm_year-1]: del M15[Y_]
    B = bars(c, t, 672, 97); x = feat(c, t, B, 672); y = outc(c, t, B, 672) if x is not None else None; h = hours(c, t)
    if y is None or time.gmtime(t).tm_year < 2022: continue
    src_ = 1 if t-HT0 >= 3600*721 else 0; cm, lb, up, m = RM[src_]; H_ = (t-(HT0 if src_ else int(Z20["T0"])))//3600-1; d = lambda a, j: float(a[H_]-a[H_-j]); mk_ = [d(cm, 1), d(cm, 4), d(cm, 24), d(cm, 168), d(lb, 1), d(lb, 24), d(lb, 168), float(up[H_]), float(np.std(m[H_-167:H_+1])*math.sqrt(24))]
    hh = dict(C=[nz(v) for v in h["C"]], Q=[nz(v) or 0. for v in h["Q"]], B=[(nz(v) or 0.)*(nz(u) or 0.) for v, u in zip(h["TB"], h["Q"])], OI=[nz(v) for v in h["OI"]], LS=[nz(v) for v in h["LS"]], TP=nz(h["TP"][-1]), PR=nz(h["PR"][-1]), F=nz(h["F"][-1]-h["F"][-25]), age=h["age"]); z = K.feats([tuple(nz(v) for v in b) for b in B[:, :673].T], hh, mk_, korea(c, t), t)
    if z is None: D_.append([9.]*54); continue
    a = np.array([np.nan if v is None else v for v in z], float); b = np.array(x, float); D_.append(np.where(np.isfinite(a) | np.isfinite(b), np.abs(a-b)/np.maximum(np.abs(b), .05), 0)); n += 1
    p = K.predict(sit, z, mod); w = NT.out(mod["сет"][sit], b[None]); PD.append([abs(p["p"]["96"]["шорт"][i]-w["96"]["шорт"][0, i]) for i in range(3)]+[abs(p["p"]["96"]["верх"]-w["96"]["верх"][0]), abs(p["p"]["96"]["размах"]/w["96"]["размах"][0]-1)])
    g = dict(t=t, px=float(B[2, 672]), верх=float(np.nanmax(B[0, 577:673])/B[2, 672]), низ=float(np.nanmin(B[1, 657:673])/B[2, 672])); C_ = [(t+900*j, float(B[0, 673+j]), float(B[1, 673+j]), float(B[2, 673+j])) for j in range(96) if np.isfinite(B[2, 673+j])]
    for j, N in enumerate((4, 16, 96)): u = K.outcome(g, N, C_); OU.append([u["лонг"] == y[2, j], u["шорт"] == y[4, j], abs(u["размах"]-y[5, j]) < 2e-3, u["верх"] == y[6, j], u["низ"] == y[7, j], abs(u["ход"]-y[0, j]) < 1e-3]) if u else None
D_ = np.array(D_, float); bad = {FN[i]: round(float((D_[:, i] > .01).mean()), 3) for i in range(54) if (D_[:, i] > .01).mean() > 0}; print("случаев", n, "из", len(pick), "| приборы, которые разошлись больше чем на 1%, доля случаев:", bad); print("вероятности: наибольшая разница", np.nanmax(np.array(PD), 0).round(4)); print("исходы совпали (лонг, шорт, размах, верх, низ, ход):", np.array(OU).mean(0).round(4))
# костёр: тот же обычный час, «загорелся», «горит 4 часа» на настоящих свечах Upbit
U_ = G["upbit"]; C0, V0 = U_["C"], U_["V"]; now_i = {}
def kc_(src, c, unit, cnt, to):
    i = ix[c]; e = (to-HT0)//900; o = {}
    if unit == 15:
        for j in range(e-cnt, e):
            if j >= 0 and U_["raw"][i, j]: o[HT0+j*900] = (float(C0[i, j]), float(V0[i, j]))
    else:
        eh = e//4+(1 if e % 4 else 0)
        for j in range(eh-cnt, eh): s = slice(4*j, min(4*j+4, e)); o[HT0+j*3600] = (float(C0[i, 4*j]), float(V0[i, s].sum()))
    return o
K.kcandles = kc_; E, base = KF["upbit"]; rb, hit, four = [], [], []
for i, t in [E[j] for j in rg.choice(len(E), 400, replace=False)]:
    if t+200 >= C0.shape[1]: continue
    T_ = HT0+(t+1)*900; b = K.usual("upbit", kc[i], T_); rb.append(b/max(float(base[i, t]), 1e-9)); v = K.heat("upbit", kc[i], T_, T_+16*900, b); hit.append(v[0] >= 5); four.append((all(x >= 5 for x in v[1:]), moments(life(G, "upbit", i, t, base))["горит 4ч"] >= 0))
print("обычный час живой/расчёт: середина %.3f, края 5–95: %.3f…%.3f | «загорелся» подтверждён у %.1f из 100 | «горит 4 часа» совпало у %.1f из 100 (горят %d)" % (np.median(rb), *np.quantile(rb, [.05, .95]), 100*np.mean(hit), 100*np.mean([a == b for a, b in four]), sum(b for _, b in four)))
