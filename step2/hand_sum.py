"""Почерк: сводка и модель. Правила — PREREG_HAND.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import pandas as pd; from sklearn.ensemble import HistGradientBoostingRegressor as HR; sys.path = _p
from lib import *
import glob, zlib, pickle
EV, ST = [], []
for f in glob.glob("data/**/h*.json.gz", recursive=True): d = json.load(gzip.open(f)); EV += d["ev"]; ST += d["st"]
op = lambda c: zlib.crc32(c.encode()) % 2 == 0; print("монет", len({s["c"] for s in ST}), "монето-дней %.0f" % sum(s["дней"] for s in ST), "заявок %.0f млн" % (sum(s["заявок"] for s in ST)/1e6), "событий", len(EV)); dn = sum(s["дней"] for s in ST)
print("\n=== ЕСТЬ ЛИ ПОЧЕРК: настоящие против перемешанных, на монету в день")
g = lambda k: sum(s.get(k) or 0 for s in ST)
for a, n in (("М", "метроном"), ("П", "попугай"), ("Т", "тишина после 16+"), ("Д", "двое навстречу")): x, y = g(a), g(a+"_0"); print("  %-18s настоящих %.2f, перемешанных %.2f, в %.1f раза" % (n, x/dn, y/dn, x/max(y, 1)), ("| ещё повторов после узнавания в среднем %.1f против %.1f, ещё ≥8: %.0f%% против %.0f%%" % (g(a+"_ост")/max(x, 1), g(a+"_0_ост")/max(y, 1), 100*g(a+"_ост2")/max(x, 1), 100*g(a+"_0_ост2")/max(y, 1))) if a in "МП" else "")
sh = np.sum([s["шаг"] for s in ST if "шаг" in s], 0); nb = lambda i: (sh[max(i-2, 1)]+sh[min(i+2, 180)])/2; print("  любимый шаг метронома, с:", [(int(i), int(sh[i]), round(float(sh[i]/max(nb(i), 1)), 1)) for i in np.argsort(-sh)[:12]], "| круглые", {i: (int(sh[i]), round(float(sh[i]/max(nb(i), 1)), 1)) for i in (5, 10, 15, 20, 30, 60, 120)})
z = [s for s in ST if s.get("М")]; r = sorted(z, key=lambda s: -s["М"]/s["дней"])[:10]; print("  где их больше всего:", [(s["c"], round(s["М"]/s["дней"], 1)) for s in r]); q = np.array([s["оборот"] for s in ST]); m = np.array([(s.get("М") or 0)/s["дней"] for s in ST]); print("  по обороту монеты:", {f"до {b/1e6:g} млн": round(float(m[(q > a) & (q <= b)].mean()), 2) for a, b in ((0, 1e6), (1e6, 5e6), (5e6, 2e7), (2e7, 1e11)) if ((q > a) & (q <= b)).any()})
E_ = pd.DataFrame(EV, columns=["c", "m", "a", "t", "s", "сила", "ост", "шаг", "σ", "r5"]+[f"n{h}" for h in (1, 5, 10, 15)]+[f"w{h}" for h in (1, 5, 10, 15)]).astype({f"{x}{h}": float for x in "nw" for h in (1, 5, 10, 15)}); E_["o"] = E_.c.map(op); E_["g"] = E_.c+(E_.t//86400).astype(str); S1 = E_[E_.o & (E_.m == "202607")]; S2 = E_[E_.o & (E_.m == "202609")]; S3 = E_[~E_.o]
def ln(Z, k):
    v = Z[k].dropna(); 
    if len(v) < 30: return "мало"
    return "%+.3f (t %.1f)" % (100*v.mean(), ct(v.values, Z.g[v.index].tolist()))
NM = {"М": "метроном", "П": "попугай", "К": "поток", "Т": "тишина→назад", "Д": "двое: сильный", "А": "впитывание", "В": "вынос→назад"}
print("\n=== СЫРОЙ ХОД в сторону знака, % (до издержек), все монеты и месяцы")
for a in NM:
    for nm, k in (("все", E_.σ > 0), ("прыгучие", E_.σ >= .006)): Z = E_[(E_.a == a) & k]; Z0 = E_[(E_.a == a+"_0") & k]; print("  %-15s %-9s n %6d |" % (NM[a], nm, len(Z)), " ".join(f"{h}м {ln(Z, f'w{h}')}" for h in (1, 5, 10, 15)), "| верно 10м %.1f%%" % (100*(Z.w10 > 0).sum()/max((Z.w10 != 0).sum(), 1)), ("| перемешанные 10м "+ln(Z0, "w10")) if len(Z0) > 30 else "")
print("\n=== ДЕНЬГИ после издержек, %: поиск июль | проверка сентябрь | закрытые монеты"); C = []
for a in NM:
    for nm, f in (("все", lambda Z: Z.σ > 0), ("прыгучие", lambda Z: Z.σ >= .006)):
        for h in (1, 5, 10, 15):
            z = [Z[(Z.a == a) & f(Z)] for Z in (S1, S2, S3)]; print("  %-15s %-9s %2d мин |" % (NM[a], nm, h), " | ".join("%s n %d" % (ln(x, f"n{h}"), len(x)) for x in z)); v = z[0][f"n{h}"].dropna()
            if len(v) >= 100 and v.mean() > 0 and ct(v.values, z[0].g[v.index].tolist()) >= 2.5: C.append((a, nm, h))
print("кандидаты:", C)
print("\n=== СИЛА: метроном по доле оборота (темп к обычной минуте)")
for a in "МПК":
    for lo, hi in ((0, .05), (.05, .2), (.2, .5), (.5, 1), (1, 3), (3, 1e9)): Z = E_[(E_.a == a) & (E_.сила >= lo) & (E_.сила < hi)]; Z.shape[0] >= 30 and print("  %-9s темп %g–%g n %6d |" % (NM[a], lo, hi, len(Z)), " ".join(f"{h}м {ln(Z, f'w{h}')}" for h in (1, 5, 10, 15)), "| деньги 10м", ln(Z, "n10"))
Z = E_[E_.a == "М"]; print("  покупает / продаёт:", {s: " ".join(ln(Z[Z.s == s], f"w{h}") for h in (1, 5, 15)) for s in (1, -1)}); 
for lo, hi, n in ((0, 1, "сразу кончился"), (1, 8, "ещё 1–7"), (8, 24, "ещё 8–23"), (24, 1e9, "ещё 24+")): X = Z[(Z.ост >= lo) & (Z.ост < hi)]; print("  если бы знали остаток: %-15s n %6d" % (n, len(X)), " ".join(f"{h}м {ln(X, f'w{h}')}" for h in (1, 5, 10, 15)))
# модель
Xs, Cs = [], []
for f in sorted(glob.glob("data/**/h*.npz", recursive=True)): d = np.load(f); Xs.append(d["X"]); Cs.append(d["c"]); FN = list(d["f"])
X = np.concatenate(Xs); Cc = np.concatenate(Cs); n = len(FN); co = np.array([x.split("|")[0] for x in Cc]); mo = np.array([x.split("|")[1] for x in Cc]); T = X[:, 0].astype(np.float64); F = X[:, 1:1+n]; up, dn_, raw = X[:, 1+n:5+n], X[:, 5+n:9+n], X[:, 9+n:13+n]; oo = np.array([op(c) for c in co]); gr = np.char.add(co, (T//86400).astype(int).astype(str)); print("\n=== МОДЕЛЬ: моментов", len(X), "монет", len(set(co)), "размах 10 мин, медиана %.2f%%" % (100*np.median(F[:, 0])))
tr = oo & (mo == "202607"); d0 = np.median(T[tr]); A, B = tr & (T < d0-3600), tr & (T >= d0+3600); te, cl = oo & (mo == "202609"), ~oo; OUT = {}
for j, h in enumerate((1, 5, 10, 15)):
    ok = np.isfinite(raw[:, j]) & np.isfinite(up[:, j]) & np.isfinite(dn_[:, j]); y = np.clip(raw[:, j]/F[:, 0], -5, 5); mk = lambda k: HR(max_iter=250, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=300, l2_regularization=5, random_state=1).fit(F[k & ok], y[k & ok]); m1 = mk(A); m2 = mk(tr); pB = m1.predict(F)*F[:, 0]; p2 = m2.predict(F)*F[:, 0]
    def rep(lab, p, k, th):
        q = k & ok & (np.abs(p) >= th); 
        if q.sum() < 50: return print("     ", lab, "мало", q.sum())
        s = np.sign(p[q]); w = s*raw[q, j]; nt = np.where(s > 0, up[q, j], dn_[q, j]); u = np.array(co[q]); cc = collections.Counter(u); best = max(cc, key=lambda c: nt[u == c].sum()); srt = np.sort(nt); print("      %-22s n %6d монет %3d | обещал %.2f%% | верно %.1f%% | сырой ход %+.3f%% | после издержек %+.3f%% (t %.1f) | без лучшей монеты %+.3f | без лучшего 1%% %+.3f" % (lab, q.sum(), len(cc), 100*np.abs(p[q]).mean(), 100*(w > 0).sum()/max((w != 0).sum(), 1), 100*w.mean(), 100*nt.mean(), ct(nt, gr[q].tolist()), 100*nt[u != best].mean(), 100*srt[:-max(1, len(srt)//100)].mean())); return nt.mean()
    print("  срок", h, "мин, связь прогноза с исходом: июль-2 %.3f, сентябрь %.3f, закрытые %.3f" % tuple(np.corrcoef(p[k & ok]/F[k & ok, 0], y[k & ok])[0, 1] for p, k in ((pB, B), (p2, te), (p2, cl))))
    for z in (.1, .03, .01, .003): th = np.quantile(np.abs(pB[B & ok]), 1-z); print("    лучшие %.1f%%, порог %.2f%%" % (100*z, 100*th)); rep("июль, 2-я половина", pB, B, th); rep("сентябрь", p2, te, th); rep("закрытые монеты", p2, cl, th)
    OUT[h] = m2
    if h in (5, 15):
        rng = np.random.default_rng(0); k = np.where(te & ok)[0]; k = rng.choice(k, min(60000, len(k)), replace=False); b0 = np.corrcoef(m2.predict(F[k]), y[k])[0, 1]; imp = []
        for f in range(n): G_ = F[k].copy(); G_[:, f] = rng.permutation(G_[:, f]); imp.append(b0-np.corrcoef(m2.predict(G_), y[k])[0, 1])
        print("    что важно:", [(FN[f], round(float(imp[f]), 4)) for f in np.argsort(imp)[::-1][:12]]); print("    голоса роботов:", {FN[f]: round(float(imp[f]), 4) for f in range(n) if FN[f][0] in "МПКАВ" and FN[f][-1] in "+-"})
pickle.dump((FN, OUT), gzip.open("step2/out/hand_sum/model.pkl.gz", "wb"))
