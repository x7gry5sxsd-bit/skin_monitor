"""Стрелка сделки, часть 5: размер ставки и предел одновременных сделок. PREREG_HELM.md, раздел 9. Сделки варианта Е, простая рука"""
from helm_lib import *
EV = [e for e in json.load(open("step2/out/helm_a/ev.json")) if e["E"]]; t0 = np.array([e["t"] for e in EV]); r = np.array([e["итог"] for e in EV]); t1 = t0+60*np.array([e["мин"] for e in EV]); s7 = np.array([e["s7"] for e in EV]); early = t0 < MID; ref = np.median(s7[early]); print("сделок", len(EV), "обычный размах", round(100*ref, 1), "%")
def run(g, w, cap=None, lim=None):
    """очередь сделок: ставка w_i от счёта на входе; cap — предел числа, lim — предел суммы ставок → итог по выходам"""
    a = pk = 100.; dd = 0; op = []; wk, M, D = (collections.defaultdict(float) for _ in range(3)); n = mx = 0; ex = 0.; ix = np.where(g)[0]; Q = sorted([(t0[i], 1, i) for i in ix]+[(t1[i], 0, i) for i in ix]); S = {}; mxw = 0
    for t, k, i in Q:
        if k:
            if cap and len(S) >= cap or lim and sum(S.values())/a+w[i] > lim+1e-9: continue
            S[i] = a*w[i]; n += 1; mx = max(mx, len(S)); mxw = max(mxw, sum(S.values())/a)
        elif i in S: d = S.pop(i)*r[i]; f = d/a; a += d; wk[t//604800] += f; M[DAY(t)[:7]] += f; D[DAY(t)] += f; pk = max(pk, a); dd = min(dd, a/pk-1)
    v = np.array([wk.get(q, 0.) for q in range(int(t0[g].min()//604800), int(t1[g].max()//604800)+1)]); mo = (t1[g].max()-t0[g].min())/86400/30.4; return dict(n=n, мес=n/mo, счёт=a, просадка=100*dd, ровность=v.mean()/v.std()*math.sqrt(52), месяц=100*min(M.values()), день=100*min(D.values()), в_месяц=100*sum(M.values())/mo, минус=sum(x < 0 for x in M.values())/len(M), сразу=mx, груз=100*mxw, t=v.mean()/v.std()*math.sqrt(len(v)))
def show(nm, z): print("  %-34s сделок %d (%.0f в месяц) | счёт %.0f, в месяц %+.2f%% | ровность %.2f | просадка %.1f%%, худший месяц %.1f%%, худший день %.1f%%, месяцев в минусе %.0f%% | сразу до %d, груз до %.0f%%" % (nm, z["n"], z["мес"], z["счёт"], z["в_месяц"], z["ровность"], z["просадка"], z["месяц"], z["день"], 100*z["минус"], z["сразу"], z["груз"]))
for lab, g in (("РАННЯЯ", early), ("ПОЗДНЯЯ", ~early)):
    print("\n"+lab); one = np.full(len(r), .05); inv = .05*np.clip(ref/s7, .5, 2); inv2 = inv*one[g].mean()/inv[g].mean(); show("одинаковая ставка 5%", run(g, one)); show("обратно размаху, средняя 5%", run(g, inv2)); show("прямо размаху (наоборот)", run(g, .05*np.clip(s7/ref, .5, 2)/np.clip(s7[g]/ref, .5, 2).mean()))
    for st in (.05, .1):
        for c in (1, 2, 3, 5, 6, 8, 12, None): show("ставка %.0f%%, сразу %s" % (100*st, c or "без предела"), run(g, np.full(len(r), st), cap=c))
print("\nразмах и итог сделки, ранняя | поздняя: "+" | ".join(" ".join("%.0f–%.0f%%: %+.2f" % (100*a, 100*b, 100*r[g][(s7[g] >= a) & (s7[g] <= b)].mean()) for a, b in zip(q[:-1], q[1:])) for g in (early, ~early) for q in [np.quantile(s7[g], np.arange(5)/4)]))
q = np.sort(r); print("что стоят стопы: %d сделок из %d, вместе %.0f%% ставки; тейки %.0f%%; срок %.0f%%; издержки %.0f%%" % (sum(e["чем"] == "стоп" for e in EV), len(EV), 100*sum(e["итог"] for e in EV if e["чем"] == "стоп"), 100*sum(e["итог"] for e in EV if e["чем"] == "тейк"), 100*sum(e["итог"] for e in EV if e["чем"] == "время"), 40*len(EV)/100))
