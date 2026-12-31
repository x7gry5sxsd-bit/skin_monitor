"""Итоги учёбы сетей: средний рыбак, наборы, зрение, отбор монет по себе."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]; import pickle
from lib import *
import netrun as N; CFG = N.LAD if os.environ.get('LAD') else N.CFG; N.CFG = CFG
P = [pickle.load(open(f, "rb")) for f in sorted(glob.glob("data/**/*.pkl", recursive=True))] if (glob := __import__("glob")) else 0; P = [p for p in P if p["Z"] is not None]; M = [tuple(m) for p in P for m in p["M"]]; Z = np.concatenate([p["Z"] for p in P]).astype(float); F = np.concatenate([p["F"] for p in P]).astype(float); C = np.array([m[0] for m in M]); D = np.array([m[1] for m in M]); Q = np.array([m[2:] for m in M], float); SP, W0, WP, V, NT, TO, TR, TK_ = Q.T;
QM = {x["name"][:-5]: float(x["quanto_multiplier"] or 0) for x in get(f"{G}/futures/usdt/contracts")}
if os.environ.get("FIXQM", "1") == "1":                                                  # в первом прогоне исполненная доля заявки записана без множителя контракта: восстанавливаю по монете; больше целой заявки быть не может
    mx = np.array([Z[i][:, 8].sum()/max(Z[i][:, 0].sum(), 1) for i in range(len(Z))]); k = np.array([QM.get(c, 0) for c in C])
    bad = set()
    for c in set(C):
        w = C == c; r = np.nanmax(Z[w][:, :, 8]/np.maximum(Z[w][:, :, 0], 1))
        if r > 0 and not .3 <= r*k[w][0] <= 1.05: bad.add(c); k[w] = 10.**math.floor(-math.log10(max(r, 1e-12))+.02)      # размер контракта с тех пор менялся или монета снята
    print("множитель восстановлен по данным у", len(bad), "монет")
    Z[:, :, 8] *= k[:, None]; print("доля заявки, что исполняется: середина", np.round(np.median(Z[:, :, 8].sum(1)/np.maximum(Z[:, :, 0].sum(1), 1)), 2), "больше целой:", (Z[:, :, 8] > 1.02*Z[:, :, 0]).mean())
ST = D < ts(2026, 6, 1); TU = ~ST; print("монето-дней", len(M), "монет", len(set(C)), "дней учёбы", len(set(D[ST])), "выбора", len(set(D[TU])))
def tt(x, d): u, i = np.unique(d, return_inverse=True); s = np.bincount(i, x); return s, u
print("\n=== СРЕДНИЙ РЫБАК: все чужие лимитные заявки, взвешено по $, сотые доли процента; остаток = ширина − ход против − комиссия 2 (вход)")
def fish(w, nm, hrs=slice(None)):
    if not w.any(): return
    f = F[w][:, hrs].sum((0, 1)); a = f.sum(0); r = [(f[k, 2:]/f[k, 1]).round(2) for k in (0, 1)]; al = (a[2:]/a[1]); g = F[w][:, hrs].sum((1, 2)); u, i = np.unique(D[w], return_inverse=True); dd = np.stack([np.bincount(i, g[:, j]) for j in range(6)]); q = (dd[2]-dd[4])/dd[1]-2; print(f"  {nm}: монето-дней {w.sum()}, $ {a[1]/1e9:.2f} млрд, пробоев {f[1,1]/a[1]:.0%} | всего ширина {al[0]:.2f}, против 10/60/300 с {al[1]:.2f}/{al[2]:.2f}/{al[3]:.2f}, остаток {al[0]-al[2]-2:+.2f} (t {q.mean()/(q.std()/math.sqrt(len(q))):.1f}) | уровень устоял {r[0]} пробит {r[1]}", flush=True)
for a, b in ((4, 6), (6, 10), (10, 15), (15, 25), (25, 60), (60, 999)): fish((SP >= a) & (SP < b) & (TR == 0), f"крипта, ширина {a}–{b}")
for a, b in ((4, 6), (6, 10), (10, 25), (25, 999)): fish((SP >= a) & (SP < b) & (TR == 1), f"акции и металлы, ширина {a}–{b}")
RT = SP/np.maximum(WP, 1)
for a, b in ((0, .15), (.15, .3), (.3, .6), (.6, 1.2), (1.2, 99)): fish((RT >= a) & (RT < b), f"ширина к размаху {a}–{b}")
ONE = SP < 1.3*TK_
for k, w in (("ширина в один шаг цены", ONE), ("шаг мелкий (< 0,3 ширины)", TK_ < .3*SP)): fish(w & (SP >= 5), k)
wd = np.array([time.gmtime(d).tm_wday for d in D])
for k, w in (("будни", wd < 5), ("выходные", wd >= 5)): fish(w & (SP >= 5) & (TR == 0), "крипта "+k); fish(w & (SP >= 5) & (TR == 1), "акции "+k)
for h in range(0, 24, 3): fish((SP >= 5) & (TR == 0), f"крипта, часы {h}–{h+3} UTC", slice(h, h+3))
print("\n=== НАБОРЫ. n сделок в день, итог на сделку б.п., t по дням, дней в плюсе, худший день (сумма б.п. / число монет)")
nm = lambda q: f"{['в очередь', 'на шаг лучше', 'поодаль 0,5', 'поодаль 1'][q[0]]}, погода {['нет', 'обычная', 'прогноз', 'идеал'][q[1]]} {q[2]}, срок {q[3]//600} мин, тревога {q[4]}, сторона {q[5]}"
def stat(z, d):
    """z: монето-дни × (n, сумма…)"""
    u, i = np.unique(d, return_inverse=True); n = np.bincount(i, z[:, 0]); s = np.bincount(i, z[:, 1]); v = np.bincount(i, z[:, 8]); N_ = n.sum()
    if N_ < 50: return None
    m = s.sum()/v.sum(); e = s-m*v; return dict(n=N_/len(u), m=m, t=m/(math.sqrt((e**2).sum())/v.sum()+1e-9), пл=(s > 0).mean(), худ=s.min(), сум=s.sum()/len(u), рын=z[:, 4].sum()/N_, верх=z[:, 7].sum()/N_, мин=z[:, 3].min())
def show(i, w, tag=""): a = stat(Z[w][:, i], D[w]); a and print(f"  {tag}{nm(N.CFG[i])}: {a['n']:.0f}/день, {a['m']:+.2f} (t {a['t']:.1f}), дней в плюсе {a['пл']:.0%}, худший день {a['худ']:.0f}, в день {a['сум']:+.0f}, рынком {a['рын']:.0%}, в плюсе {a['верх']:.0%}, худшая {a['мин']:.0f}", flush=True)
SI = [stat(Z[ST][:, i], D[ST]) for i in range(len(N.CFG))]
for md in range(4):
    for wx, tg in ((None, "без идеала"), (3, "идеал")):
        ix = [i for i, q in enumerate(N.CFG) if q[0] == md and SI[i] and SI[i]["n"] >= 20 and ((q[1] == 3) == (wx == 3))]; ix = sorted(ix, key=lambda i: -SI[i]["t"])[:5]; print(f"— вид {md}, {tg}, лучшие по учёбе:")
        for i in ix: show(i, ST, "учёба: "); show(i, TU, "   выбор: ")
print("\n=== ЗРЕНИЕ: те же сети, прогноз против обычного размаха (разница на сделку, t по дням, учёба)")
for md in (0, 1):
    for k in N.KAP:
        r = []
        for wx in (1, 2, 3):
            ix = [i for i, q in enumerate(N.CFG) if q[0] == md and q[1] == wx and q[2] == k and q[3] == 3000 and q[4] == 1 and q[5] == 1]; a = stat(Z[ST][:, ix[0]], D[ST]); r.append(f"{['', 'обычный', 'прогноз', 'идеал'][wx]} {a['m']:+.2f} (n {a['n']:.0f}, t {a['t']:.1f})" if a else "мало")
        print(f"  вид {md}, порог {k}: "+" | ".join(r))
print("\n=== ОТБОР ПО СЕБЕ: монета берётся, если в прошлые дни (от 5 дней, от 30 сделок) набор на ней был в плюсе; только прошлое")
u = np.unique(D); ci = {c: i for i, c in enumerate(sorted(set(C)))}; c_ = np.array([ci[c] for c in C]); d_ = np.searchsorted(u, D); n = np.zeros((len(ci), len(u), len(N.CFG))); s = n.copy(); e = np.zeros((len(ci), len(u), 1)); n[c_, d_] = Z[:, :, 8]; s[c_, d_] = Z[:, :, 1]; e[c_, d_] = 1; cn, cs, ce = [np.concatenate([np.zeros((len(ci), 1, a.shape[2])), np.cumsum(a, 1)[:, :-1]], 1) for a in (n, s, e)]; res = {}
for th in (0., 1., 3.):
    ok = (ce >= 5) & (cn >= 30) & (cs > th*np.maximum(cn, 1)); n_ = (n*ok).sum(0); s_ = (s*ok).sum(0); a = np.searchsorted(u, ts(2026, 2, 1)); b = np.searchsorted(u, ts(2026, 6, 1)); R = []
    for i, q in enumerate(N.CFG):
        x, y = n_[a:b, i], s_[a:b, i]
        if x.sum() < 300: continue
        m = y.sum()/x.sum(); R.append((m/(math.sqrt(((y-m*x)**2).sum())/x.sum()+1e-9), i, m))
    for q0 in (0, 1):
        print(f"— порог отбора {th}, {'идеал' if q0 else 'кандидаты'}")
        for t, i, m in sorted([r for r in R if (N.CFG[r[1]][1] == 3) == bool(q0)], reverse=True)[:8]: x, y = n_[b:, i], s_[b:, i]; m2 = y.sum()/max(x.sum(), 1); print(f"   {nm(N.CFG[i])}: учёба {m:+.2f} (t {t:.1f}, {n_[a:b, i].mean():.0f}/день, монет {ok[:, a:b, i].sum(0).mean():.0f}) → выбор {m2:+.2f} (t {m2/(math.sqrt(((y-m2*x)**2).sum())/max(x.sum(),1)+1e-9):.1f}, {x.mean():.0f}/день, дней в плюсе {(y > 0).mean():.0%}, худший {y.min():.0f})", flush=True)
print("\n=== ПО МОНЕТАМ: лучший набор без идеала, учёба → выбор")
for md in range(4):
    ix = [i for i, q in enumerate(N.CFG) if q[0] == md and q[1] != 3 and SI[i] and SI[i]["n"] >= 20]; i = max(ix, key=lambda i: SI[i]["t"]); r = []
    for c in set(C): w = (C == c); a, b = Z[w & ST][:, i].sum(0), Z[w & TU][:, i].sum(0); a[0] >= 50 and b[0] >= 20 and r.append((c, a[1]/a[8], b[1]/b[8], int(a[0]), SP[w].mean()))
    x = np.array([[q[1], q[2]] for q in r]); print(f"  {nm(N.CFG[i])}: монет {len(r)}, в плюсе учёба {np.mean(x[:,0]>0):.0%}, выбор {np.mean(x[:,1]>0):.0%}, связь учёбы и выбора {np.corrcoef(np.argsort(np.argsort(x[:,0])), np.argsort(np.argsort(x[:,1])))[0,1]:.2f}; лучшие {[(q[0], round(q[1],1), round(q[2],1), q[3], round(q[4],1)) for q in sorted(r, key=lambda q: -q[1])[:10]]}")

print("\n=== ГДЕ ОСТАЁТСЯ: разрезы наборов «в очередь» и «на шаг лучше», срок 30 мин, учёба → выбор (на $ заявки, t по дням)")
for md in (0, 1):
    for q in ((0, 0.), (1, .6), (2, .6), (1, 1.2), (2, 1.2)):
        i = N.CFG.index((md, q[0], q[1], 18000, 0, 0))
        for lab, w in (("крипта 5–10", (TR == 0) & (SP < 10)), ("крипта 10–25", (TR == 0) & (SP >= 10) & (SP < 25)), ("крипта 25+", (TR == 0) & (SP >= 25)), ("акции 5–25", (TR == 1) & (SP < 25)), ("акции 25+", (TR == 1) & (SP >= 25)), ("один шаг", ONE), ("токены акций снятые (…X)", np.array([c.endswith("X") and c[:-1] in ("ORCL", "AAPL", "AMZN", "COIN", "CRCL", "NVDA", "TSLA", "GOOGL", "META", "MSTR", "HOOD", "QQQ", "SPY", "MCD") for c in C]))):
            a, b = stat(Z[w & ST][:, i], D[w & ST]), stat(Z[w & TU][:, i], D[w & TU]); print(f"  {nm(N.CFG[i])}, {lab}: "+" → ".join(f"{x['m']:+.2f} (t {x['t']:.1f}, {x['n']:.0f}/день)" if x else "мало" for x in (a, b)), flush=True)
