"""Последний рывок: шаги 1 и 2. Аргумент: early|late. PREREG_PUSH.md, разделы 3, 4, 6"""
import sys; PH = sys.argv[1]
from push_lib import *
SLP = json.load(open("step2/out/push_book/slip.json"))["шорт230"]; X, I = load(53267157368, *((0, MID) if PH == "early" else (MID, 9e12))); g = np.array([e["E"] == 1 and e["c"] != "AVNT" and np.isfinite(x[0, B0]) for e, x in zip(I, X)]); X = X[g]; I = [e for e, a in zip(I, g) if a]; t = np.array([e["t"] for e in I]); F = Film(X, SLP); n = F.n; print(PH, "взлётов", n, DAY(t.min()), DAY(t.max()), "| проскальзывание рыночной %.3f%%, рыночная сторона %.3f%%, лимитная %.3f%%" % (100*SLP, 100*F.mk, 100*F.lm))
B = [F.now(i) for i in range(n)]; b = np.array([a[0] for a in B]); w = np.array([a[2] for a in B]); E = np.array([a[1] for a in B]); old = np.array([e["итог"] for e in I]); print("рука 1:", row("", b, b*0, t)[0], "| прежний расчёт (0,4%% на круг) %+.2f%%" % (100*old.mean()), collections.Counter(w))
print("\nШАГ 1. ПОСЛЕДНИЙ РЫВОК")
up = np.maximum.accumulate(np.where(np.isfinite(F.h[:, :LIM]), F.h[:, :LIM], 0), 1)/F.p[:, None]-1; dn = np.minimum.accumulate(np.where(np.isfinite(F.l[:, :LIM]), F.l[:, :LIM], 9e9), 1)/F.p[:, None]-1; live = np.array([up[i, E[i]] if w[i] != "тейк" else up[i, max(E[i]-1, 0)] for i in range(n)])
for k in (.005, .01, .02, .03, .05):
    j = np.array([F.touch(i, k, LIM) for i in range(n)]); al = (j >= 0) & (j <= E); r = b[al]; q = b[~al]; lv = []
    for i in np.where(al)[0]: a = F.p[i]*(1+k); lv.append([a and -(F.cf[i, min(j[i]+m, LIM-1)]/a-1) for m in (15, 60, 240)]+[max(0, F.h[i, j[i]:E[i]+1].max()/a-1)])
    lv = np.array(lv); print("  +%.1f%%: за 15 мин %2.0f из 100, за час %2.0f, за 4 ч %2.0f, пока жива сделка %2.0f | до уровня минут: середина %.0f, три четверти до %.0f | потом вниз от уровня: через 15 мин %+.2f%%, час %+.2f%%, 4 ч %+.2f%% | ещё выше уровня до конца: середина %.1f%% | итог простой сделки: рванули %+.2f%% (%d), нет %+.2f%% (%d), их доля дохода %.0f%%" % (100*k, *(100*((j >= 0) & (j < L)).mean() for L in (15, 60, 240)), 100*al.mean(), np.median(j[al]), np.quantile(j[al], .75), *(100*lv[:, a].mean() for a in range(3)), 100*np.median(lv[:, 3]), 100*r.mean(), len(r), 100*q.mean() if len(q) else 0, len(q), 100*q.sum()/b.sum()))
print("  самый высокий подъём, пока жива сделка: четверти %s%%" % " / ".join("%.1f" % (100*a) for a in np.quantile(live, (.1, .25, .5, .75, .9))), "| минута высшей точки: середина %.0f" % np.median([np.argmax(np.nan_to_num(F.h[i, :E[i]+1])) for i in range(n)]))
for a, c in ((0, .005), (.005, .01), (.01, .02), (.02, .05), (.05, .10), (.10, .20), (.20, 9)): g = (live >= a) & (live < c); print("     подъём %4.1f…%4.1f%%: %3d взлётов (%2.0f из 100), простая сделка %+.2f%%, доля дохода %+.0f%%, стопов %d" % (100*a, 100*min(c, .3), g.sum(), 100*g.mean(), 100*b[g].mean() if g.any() else 0, 100*b[g].sum()/b.sum(), (w[g] == "стоп").sum()))
print("\nШАГ 2. РУКИ"); A, J = arms(F); R = {}
for k, v in A.items():
    s, mt = row(k, v, b, t, J.get(k)); R[k] = mt; print("  "+s+((" | лонг сам %+.2f%%, худший %+.1f%%" % (100*J[k+"|лонг"].mean(), 100*J[k+"|лонг"].min())) if k+"|лонг" in J else ""))
fp = "step2/out/push_frozen.json"
if PH == "early":
    ch = {}
    for f in ("2", "смесь", "3"): c = {k: v for k, v in R.items() if k.split(" ")[0] == f}; g = {k: v for k, v in c.items() if v[1] >= 1}; ch[f] = max(g or c, key=lambda k: c[k][0]); print("ВЫБОР семьи", f, ":", ch[f], "| с t ≥ 1:", len(g), "| в плюсе к руке 1:", sum(v[0] > 0 for v in c.values()), "из", len(c))
    json.dump(ch, open(fp, "w"), ensure_ascii=False)
ch = json.load(open(fp)); print("\nЗАМОРОЖЕННЫЕ")
for f, k in ch.items():
    if k not in A: continue
    v = A[k]; d = v-b; m, T = R[k]; print("  ", row(k, v, b, t)[0]); print("      по месяцам прибавка:", months(d, t)); print("      счёт 5%%: рука 1 → %.0f, просадка %.0f%%; эта → %.0f, %.0f%%" % (*acct(b, t+86400)[:2], *acct(v, t+86400)[:2])); print("      решение:", dict(прибавка=bool(m >= .002), t=bool(T >= 2), без5=bool(nobest(d, t) > 0), неделя=bool(week(v, t) >= week(b, t))))
F4 = Film(X, 0, .004); A4, _ = arms(F4); b4 = A4["1 сразу"]; print("\nТЕ ЖЕ РУКИ, 0,4% на круг для всех (разницы комиссий нет)"); [print("  ", row(k, A4[k], b4, t)[0]) for k in ["1 сразу", *ch.values()] if k in A4]
if PH == "late":
    print("\nРУКА 3: что делает плохой случай")
    for g_ in (.005, .01):
        for s in (.005, .01, .02, .03, .05): q = [F.ride(i, g_, s, 60) for i in range(n)]; a = np.array([x[1] for x in q]); z = np.array([x[2] for x in q]); sh = np.array([x[0]-x[1] for x in q]); print("   тейк %.1f%%, стоп %.1f%%, час: тейк %2.0f, стоп %2.0f, срок %2.0f из 100; лонг сам %+.2f%%, чтобы выйти в ноль, нужно %2.0f удачных из 100; худший лонг %+.1f%%; шорт после тейка %+.2f%%, после стопа %+.2f%%" % (100*g_, 100*s, *(100*(z == k).mean() for k in ("тейк", "стоп", "срок")), 100*a.mean(), 100*(s+2*F.mk)/(g_-F.mk-F.lm+s+2*F.mk), 100*a.min(), 100*sh[z == "тейк"].mean(), 100*sh[z == "стоп"].mean() if (z == "стоп").any() else 0))
