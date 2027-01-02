"""Стрелка сделки, часть 4: сколько шортов держать сразу. Дни, когда весь рынок летел вверх, 2020–2026. PREREG_HELM.md, раздел 7"""
import sys
from two_lib import *
ZZ = load(); fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "y20"); z = np.load(glob.glob("y20/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); ZZ["y20"] = z; W = []; DAY = lambda t: time.strftime("%Y-%m-%d %H:00", time.gmtime(t))
for er, z in ZZ.items():
    H = z["H"].astype(float); c = np.log(H[:, 3]); ok = z["ok"]; N = c.shape[1]; r = np.full(N, np.nan)
    for t in range(200, N):
        g = ok[:, t-24] & np.isfinite(c[:, t]) & np.isfinite(c[:, t-24]); r[t] = np.expm1(np.mean(np.clip(c[g, t]-c[g, t-24], -.5, .5))) if g.sum() >= 30 else np.nan
    print(er, DAY(z["T0"]), DAY(z["T0"]+3600*N), "монет", len(c), "средний ход рынка за сутки: верхний 1%% часов от %+.1f%%, максимум %+.1f%%" % (100*np.nanquantile(r, .99), 100*np.nanmax(r)), flush=True); W += [(r[t], er, t) for t in np.argsort(-np.nan_to_num(r, nan=-9))[:4000]]
W.sort(key=lambda a: -a[0]); P = []
for r, er, t in W:
    T = ZZ[er]["T0"]+t*3600
    if all(abs(T-q[0]) > 5*86400 for q in P): P.append((T, r, er, t))
    if len(P) >= 20: break
rg = np.random.default_rng(1); ALL = {}
def basket(z, t, g, sl=.3):
    """шорт в начале суток, стоп 30%: итог сделки на конец суток, без издержек"""
    H = z["H"]; p = H[g, 3, t-24].astype(float); hi = H[g, 1, t-23:t+1].astype(float); e = H[g, 3, t].astype(float); s = np.nanmax(hi, 1) >= p*(1+sl); return np.where(s, -sl, 1-e/p)
print("\nСУТКИ, КОГДА ВЕСЬ РЫНОК ЛЕТЕЛ ВВЕРХ (начало шорта за 24 часа до конца; стоп 30%)")
for T, r, er, t in P:
    z = ZZ[er]; g = np.where(z["ok"][:, t-24] & np.isfinite(z["H"][:, 3, t]) & np.isfinite(z["H"][:, 3, t-24]))[0]; s7 = z["s7"][g, t-24]; j = g[s7 >= np.nanquantile(s7, .8)]; c = np.log(z["H"][:, 3].astype(float)); u = c[g, t-24]-c[g, t-48]; up = g[u >= np.nanquantile(u, .9)]; o = []
    for nm, k in (("все", g), ("прыгучие", j), ("выросли накануне", up)): v = basket(z, t, k); v = v[np.isfinite(v)]; ALL.setdefault(nm, []).append(v); o.append("%s %+.1f%% (стоп у %.0f%%, %d монет)" % (nm, 100*v.mean(), 100*(v <= -.299).mean(), len(v)))
    print("  %s рынок %+.1f%% | шорты: %s" % (DAY(T), 100*r, " | ".join(o)))
print("\nКОРЗИНА ИЗ N ШОРТОВ в такой день (десять худших дней, случайные монеты): средняя потеря и худшая из двадцати, % от вложенного")
for nm in ALL:
    for n in (1, 3, 5, 8, 12, 20): x = np.array([rg.choice(v, n).mean() for v in ALL[nm][:10] for _ in range(2000)]); w = [np.mean(v) for v in ALL[nm][:10]]; print("  %-18s N=%2d: средняя %+.1f%%, худшая из двадцати %+.1f%%, худший день в среднем %+.1f%%" % (nm, n, 100*x.mean(), 100*np.quantile(x, .05), 100*min(w)))
