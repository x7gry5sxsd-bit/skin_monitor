"""Вскрытие экзамена: деньги аналитика против соперников. Решения — step2/exam/decisions.json, записаны до вскрытия."""
from dec_exlib import *
fetch(RUNF, "dec_feat", "data"); fetch(sys.argv[1], "dec_ex", "data"); Z = eras(); KEY = json.load(gzip.open(glob.glob("data/**/key.json.gz", recursive=True)[0])); DC = {x["m"]: x for x in json.load(open("step2/exam/decisions.json"))}; r = np.random.default_rng(1); COST = .004
def go(e, i, h, s, k0, kt, mx): z = Z[e]; H = z["H"][i].astype(float); sg = float(z["s7"][i, h]); v, n = walk(H[0], H[1], H[2], H[3], z["cf"][i].astype(float), h, s, sg, k0, kt, mx); v -= COST; return v, v/((k0 or 2)*sg), n
A = collections.defaultdict(list); RN = []; ex = [np.median([DC[k["m"]][q] for k in KEY if DC.get(k["m"]) and DC[k["m"]]["n"]]) for q in ("k0", "kt", "h")]; print("мои выходы в среднем: отмена %.1f размаха, подтяжка %.1f, срок %.0f ч" % tuple(ex))
for k in KEY:
    d = DC[k["m"]]; z = Z[k["era"]]; nm = [str(x) for x in z["names"]]; I = [nm.index(c) for c in k["coins"]]; b = nm.index("BTC"); h = k["h"]; c = z["H"][:, 3]; bup = c[b, h] > np.nanmean(c[b, max(0, h-1199):h+1]); r30 = [c[i, h]/c[i, h-720] for i in I]; si = I[int(np.argmax(r30))] if bup else I[int(np.argmin(r30))]
    i = I[d["n"]-1] if d["n"] else None; row = [k["m"], day(k["t"]), "узнал" if d.get("known") else ""]
    use = d["n"] and not d.get("known"); p = (d["k0"], d["kt"], d["h"]) if d["n"] else tuple(ex)
    if d["n"]: me = go(k["era"], i, h, d["s"], *p); fl = go(k["era"], i, h, -d["s"], *p)
    si_ = go(k["era"], si, h, 1 if bup else -1, *ex); bt = go(k["era"], b, h, 1, 0, 0, me[2] if d["n"] else int(ex[2]))
    if use: A["аналитик"].append(me[:2]); A["перевёрнутая стрелка"].append(fl[:2]); A["простое правило"].append(si_[:2]); A["держать биткоин те же дни"].append(bt[:2]); RN.append([[go(k["era"], j, h, s, *p)[1] for s in (1, -1)] for j in I])
    print("М%d %s %s | %s %s: %+.1f%%, %+.2f R за %d ч | наоборот %+.2f R | простое: %s %s %+.2f R | биткоин %+.1f%% | %s" % (k["m"], row[1], row[2], k["coins"][d["n"]-1] if d["n"] else "—", ("вверх" if d["s"] > 0 else "вниз") if d["n"] else "", 100*me[0] if d["n"] else 0, me[1] if d["n"] else 0, me[2] if d["n"] else 0, fl[1] if d["n"] else 0, nm[si], "вверх" if bup else "вниз", si_[1], 100*bt[0], d.get("why", "")[:160]))
print(); 
for n, v in A.items(): v = np.array(v); x = v[:, 1]; w, l = x[x > 0], x[x <= 0]; print("%-28s решений %d | средний %+.2f R (t %.2f), в плюсе %.0f%%, выигрыш %.1f, ошибка %.1f | риск 1%% на сделку: %+.1f%% | на сделку %+.2f%%, худшая %+.0f%%" % (n, len(x), x.mean(), x.mean()/x.std(ddof=1)*math.sqrt(len(x)), 100*(x > 0).mean(), w.mean() if len(w) else 0, l.mean() if len(l) else 0, 100*(np.prod(1+.01*x)-1), 100*v[:, 0].mean(), 100*v[:, 0].min()))
RN = [np.array(q) for q in RN]; B = [np.mean([q[r.integers(len(q)), r.integers(2)] for q in RN]) for _ in range(5000)]; m = np.mean([x[1] for x in A["аналитик"]]); print("случайная монета и сторона: в среднем %+.2f R, 5–95%%: %+.2f…%+.2f; аналитик лучше %.0f%% случайных" % (np.mean(B), np.quantile(B, .05), np.quantile(B, .95), 100*np.mean(m > np.array(B))))
S_ = [DC[k["m"]]["s"] for k in KEY if DC[k["m"]]["n"] and not DC[k["m"]].get("known")]; B2 = [np.mean([q[r.integers(len(q)), 0 if s > 0 else 1] for q, s in zip(RN, S_)]) for _ in range(5000)]; print("моя сторона, случайная монета: %+.2f R (выбор монеты добавил %+.2f, лучше %.0f%%)" % (np.mean(B2), m-np.mean(B2), 100*np.mean(m > np.array(B2))))
best = [max(q.max(), 0) for q in RN]; print("идеальный выбор из тех же монет: %+.2f R" % np.mean(best))
