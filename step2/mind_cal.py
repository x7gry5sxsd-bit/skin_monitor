import re
from lib import *
src = open("step2/kr.py").read(); exec(src[src.index("T1 = "):src.index('print("\\nК1')])      # те же ряды, медианы рынка, переплата, что в расчёте К1
z0 = np.where(np.isfinite(lr), lr, 0.0); c1, c2 = np.cumsum(z0, 1), np.cumsum(z0*z0, 1)
def sd(n):
    a = np.full_like(C, np.nan); a[:, n:] = np.sqrt(np.maximum((c2[:, n:]-c2[:, :-n])/n - ((c1[:, n:]-c1[:, :-n])/n)**2, 0)*24); return np.maximum(a, 1e-5)
S1, S7, S30 = sd(24), sd(168), sd(720)
full = np.zeros_like(C, bool); fc = np.cumsum(np.isfinite(C), 1); full[:, 720:] = (fc[:, 720:]-fc[:, :-720]) >= 700
hrs = np.arange(744, N-168, 24); cut = hrs[int(.6*len(hrs))]
def panel(h):
    f = MED[h][0]; r = []
    for t in hrs:
        k = np.where(liq[:, t] & full[:, t] & np.isfinite(f[:, t]))[0]
        for i in k: r.append((t, S1[i, t], S7[i, t], S30[i, t], math.log1p(f[i, t])))
    return np.array(r)
print("\n=== М1: размах ==="); RES = {"размах": {}}
for h in (24, 72, 168):
    A = panel(h); tr, te = A[:, 0] < cut - h, A[:, 0] >= cut; X = np.column_stack([np.ones(len(A)), np.log(A[:, 1:4])]); y = np.log(np.maximum(abs(A[:, 4]), 1e-4)); b = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    for nm, s in (("подобранный", np.exp(X @ b)), ("прошлая неделя", A[:, 2]*math.sqrt(h/24))):
        k = float(np.quantile(abs(A[tr, 4])/s[tr], .8)); ins = abs(A[:, 4]) <= k*s; q = np.quantile(s[te], [1/3, 2/3]); g = np.digitize(s[te], q); I = ins[te]; m = (A[te, 0]//720)
        print("%d ч, %s: k %.3f; внутри на проверке %.1f%% (n %d); по третям %s; по месяцам %s; средняя ширина ±%.1f%%; выше верхней %.1f%%, ниже нижней %.1f%%" % (h, nm, k, 100*I.mean(), te.sum(), [round(100*I[g == j].mean(), 1) for j in range(3)], [round(100*I[m == j].mean()) for j in np.unique(m)], 100*np.median(k*s[te]), 100*(A[te, 4] > k*s[te]).mean(), 100*(A[te, 4] < -k*s[te]).mean()))
        RES["размах"]["%d|%s" % (h, nm)] = {"b": b.tolist(), "k": k, "внутри": float(I.mean())}
print("\n=== М2/М3: вероятность и сила ===")
KV = {k: v for k, v in K.items() if k[1] != "USDT"}; pump = np.zeros_like(C, bool)
for (s, c), v in KV.items():
    r = np.full(N, np.nan); r[1:] = v[1:]/v[:-1]-1; g = np.full(N, np.nan); i = ix[c]; g[1:] = C[i, 1:]/C[i, :-1]-1; pump[i] |= (np.nan_to_num(r) >= .05) & (np.nan_to_num(r)-np.nan_to_num(g) >= .02)
ev = {"переплата 2–3%": events((EX >= .02) & (EX < .03), 72), "переплата 3–5%": events((EX >= .03) & (EX < .05), 72), "переплата ≥5%": events(EX >= .05, 72), "памп": events(pump & liq, 72)}
def se_p(w, g):
    p = np.mean(w); d = collections.defaultdict(float)
    for a, q in zip(np.asarray(w, float)-p, g): d[q] += a
    k = len(d); return math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(w)
def cal(nm, rows):                                            # (время, кластер, ход в сторону причины, σ на срок)
    rows = sorted(rows); m = rows[len(rows)//2][0]; a = [x for x in rows if x[0] < m]; b = [x for x in rows if x[0] >= m]; ka = len({x[1] for x in a})
    p1 = np.mean([x[2] > 0 for x in a]); P = (ka*p1+5)/(ka+10); w = [x[2] > 0 for x in b]; g = [x[1] for x in b]; p2 = np.mean(w); se = max(se_p(w, g), math.sqrt(p2*(1-p2)/max(len(set(g)), 1))/1.5 if 0 < p2 < 1 else .05)
    ra = np.median([x[2]/x[3] for x in a if x[3] > 0]); rb = np.median([x[2]/x[3]/ra for x in b if x[3] > 0]); W = [x[2] > 0 for x in rows]; k = len({x[1] for x in rows}); pa = np.mean(W); PA = (k*pa+5)/(k+10); RA = np.median([x[2]/x[3] for x in rows if x[3] > 0])
    print("%s: первая половина n %d (групп %d) сбылось %.0f%% → обещание %.0f%% | вторая n %d (групп %d) сбылось %.0f%% ± %.0f | М2 %s | сила %.2fσ, на второй половине факт/обещано %.2f, М3 %s | всё вместе: n %d, групп %d, %.0f%% → обещание %.0f%%, сила %.2fσ, средний ход %+.2f%%" % (nm, len(a), ka, 100*p1, 100*P, len(b), len(set(g)), 100*p2, 100*se, "✅" if p2 >= P-2*se and p2-2*se > .5 else "❌", ra, rb, "✅" if .5 <= rb <= 2 else "❌", len(rows), k, 100*pa, 100*PA, RA, 100*np.mean([x[2] for x in rows])))
    RES[nm] = {"n": len(rows), "групп": k, "p": float(pa), "обещание": float(PA), "сила": float(RA), "М2": bool(p2 >= P-2*se and p2-2*se > .5), "М3": bool(.5 <= rb <= 2)}
for nm, E in ev.items():
    for h in (24, 72):
        f, md = MED[h]; cal(f"{nm}, {h} ч", [(int(t), wk(t), md[t]-f[i, t], S7[i, t]*math.sqrt(h/24)) for i, t in E if np.isfinite(f[i, t]) and np.isfinite(md[t]) and S7[i, t] > 1e-4])
D = json.load(open("step2/out/delist_gate/events.json"))
cal("24 ч до делистинга", [(x["D"], x["D"], x["r24"]+x["корзина"], x["сигма"]) for x in D if "r24" in x and x.get("сигма") and x.get("корзина") is not None])
cal("делистинг сразу, 4 ч", [(x["T"], x["T"], x["A60"], x["сигма"]/math.sqrt(6)) for x in D if "A60" in x and x.get("сигма")])
rnd = np.random.default_rng(7); f, md = MED[72]; q = [(i, t) for t in range(744, N-72, 6) for i in rnd.choice(np.where(liq[:, t])[0], 2)]; cal("контроль: случайная монета, 72 ч", [(int(t), wk(t), md[t]-f[i, t], S7[i, t]*math.sqrt(3)) for i, t in q if np.isfinite(f[i, t]) and S7[i, t] > 1e-4 and not np.nan_to_num(EX[i, t]) >= .02])
print("\nвместе: сколько причин активно сразу и помогает ли вторая"); f, md = MED[72]; both, one = [], []; act = np.zeros_like(C, bool)
for i, t in ev["памп"]: act[i, t:t+72] = True
for i, t in ev["переплата 2–3%"]+ev["переплата 3–5%"]+ev["переплата ≥5%"]:
    if np.isfinite(f[i, t]): (both if act[i, t] else one).append((md[t]-f[i, t], wk(t)))
for n, v in (("переплата + памп", both), ("только переплата", one)):
    if len(v) > 15: print("  %s: n %d, сбылось %.0f%%, ход %+.2f%%, t %.2f" % (n, len(v), 100*np.mean([x[0] > 0 for x in v]), 100*np.mean([x[0] for x in v]), ct([x[0] for x in v], [x[1] for x in v])))
out("mind_cal", "result", RES)
