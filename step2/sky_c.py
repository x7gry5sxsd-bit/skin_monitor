"""Синоптик, часть 3: какие взлёты пропустить. Сделки 12/30, итог по минутам; прогноз строго на прошлом. Аргументы: early|late запуск_случаев. PREREG_FIRE.md, 2.6"""
import sys
src = open("step2/sky_b.py").read(); exec(src[:src.index("QQ = quarters")]); QQ = quarters(__import__("calendar").timegm((2021, 1, 1, 0, 0, 0)), END)
g = S_ == "взлёт"; X, Y, t = X0[g], Y0[g], T_[g]; I = [i for i, a in zip(I0, g) if a]; E = np.array([bool(i["E"]) and i.get("итог") is not None for i in I]); R = np.array([i["итог"] if e else np.nan for i, e in zip(I, E)], float); W = np.array([i.get("чем") or "" for i in I]); more = np.array([[i["r1"], i["sh"], i["z"], i["w"]] for i in I], float); X = np.concatenate([X, more], 1); FN2 = FN+["час взлёта", "покупки взлёта", "z", "мир"]; sh = Y[:, 3, 2]; cod = np.where(Y[:, 4, 2] == 1, 0, np.where(Y[:, 4, 2] == -1, 1, 2)); tv = np.where(cod == 2, sh, np.nan)
print("половина", part, "| взлётов", len(t), "сделок 12/30", int(E.sum()), "средний итог %+.2f%%" % (100*np.nanmean(R)))
SC = {}
for k in ("простая", "деревья"):
    P = wf(X, cod, t, 96, k, 3, QQ); SC["вероятности, "+k] = P[:, 0]*(.12-COST)+P[:, 1]*(-.30-COST)+P[:, 2]*np.nanmean(tv[t < CUT-172800]); SC["шанс стопа, "+k] = -P[:, 1]; SC["итог прямо, "+k] = wf(X, np.clip(sh, -.35, .2), t, 96, k, 0, QQ)
s2 = S_ == "взлёт"; lv = np.log(np.maximum(Y[:, 5, 2], 1e-5)); sg = wf(X, lv, t, 96, "простая", 0, QQ); SC["размах (прогноз)"] = -sg
RV = {"рост за сутки": -X[:, fi["ход24ч"]]*np.exp(X[:, fi["размах"]]), "размах монеты": -X[:, fi["размах"]], "молодые": X[:, fi["возраст"]], "взлетала за месяц": -X[:, fi["взлётов за месяц"]], "час взлёта": -more[:, 0]}
show = E & (t >= CUT if part == "late" else t >= QQ[3][0]); base_ok = np.isfinite(SC["вероятности, простая"]); show &= base_ok; rg = np.random.default_rng(5); mon = lambda a: (a.max()-a.min())/86400/30.4
def skip(s, q):
    """брать, если оценка выше q-квантили оценок прошлых сделок (не меньше 60, закрытых за сутки до входа)"""
    keep = np.zeros(len(t), bool); ii = np.where(E & np.isfinite(s))[0]
    for j in np.where(show)[0]:
        p = s[ii[t[ii]+172800 < t[j]]][-400:]; keep[j] = len(p) < 60 or not np.isfinite(s[j]) or s[j] > np.quantile(p, q)
    return keep[show]
r, tt_, w = R[show], t[show], W[show]; M = mon(tt_); st0 = (w == "стоп").sum(); print("сделок для спора", len(r), "за %.1f мес.; как есть %s; стопов %d, тейков %d; стопы съели %.0f из 100 $ тейков" % (M, line("", r, tt_), st0, (w == "тейк").sum(), -100*r[w == "стоп"].sum()/r[w == "тейк"].sum())); OUT = {}
print("  правило | пропущено | стопов снято | на сделку | разница (t) | сумма за месяц было → стало | лучше случайных пропусков | стопы из 100 $ тейков")
for nm, s in list(SC.items())+[("соперник: "+k, v) for k, v in RV.items()]:
    a = auc(-s[show & np.isfinite(s)], (W[show & np.isfinite(s)] == "стоп").astype(float)); print("  ·", nm, "различает стоп %.2f, связь с итогом %.3f" % (a, spearmanr(s[show], R[show], nan_policy="omit")[0]))
    for q in (.2, .33, .5):
        k = skip(s, q); n = k.sum(); d = np.array([r[rg.permutation(len(r))[:n]].mean() for _ in range(2000)]); m = r[k].mean(); dd = np.where(k, r*(len(r)/n-1), -r); T = tt(dd, tt_)[1]; OUT[f"{nm}|{q}"] = o = dict(скип=float(1-k.mean()), стоп=float(1-(w[k] == "стоп").sum()/st0), м=float(m), t=float(T), сум0=float(r.sum()/M), сум=float(r[k].sum()/M), случ=float((d < m).mean()), съели=float(-r[k & (w == "стоп")].sum()/r[k & (w == "тейк")].sum())); print("      %2.0f%% | %2.0f%% | %2.0f%% | %+.2f%% | t %+.1f | %+.1f → %+.1f%% | %2.0f из 100 | %.0f" % (100*q, 100*o["скип"], 100*o["стоп"], 100*m, T, 100*o["сум0"], 100*o["сум"], 100*o["случ"], 100*o["съели"]), "| без 5 дней", line("", r[k], tt_[k]).split("без 5 лучших дней ")[1])
c = {k: v for k, v in OUT.items() if not k.startswith("соперник")}; b = max(c, key=lambda k: c[k]["м"]); print("\nлучшее на этой половине среди моделей:", b, c[b]); b2 = max((k for k in OUT if k.startswith("соперник")), key=lambda k: OUT[k]["м"]); print("лучший соперник:", b2, OUT[b2])
os.makedirs("step2/out/sky_c", exist_ok=True); json.dump(OUT, open(f"step2/out/sky_c/{part}.json", "w"), ensure_ascii=False)
acc = lambda v, tx: "счёт 100 → %.0f, просадка %.0f%%, худший месяц %.1f%%" % acct(v, tx+86400)
print("как есть:", acc(r, tt_)); fp = "step2/out/sky_c/chosen.txt"
if part == "late" and os.path.exists(fp): nm, q = open(fp).read().strip().split("|"); k = skip(SC[nm] if nm in SC else RV[nm.replace("соперник: ", "")], float(q)); print("ЗАМОРОЖЕННЫЙ ВЫБОР", nm, q, OUT[f"{nm}|{float(q)}"], acc(r[k], tt_[k])); mm = collections.defaultdict(lambda: [[], []]); [(mm[DAY(a)[:7]][0].append(b), mm[DAY(a)[:7]][1].append(b) if c_ else 0) for a, b, c_ in zip(tt_, r, k)]; print("по месяцам, все → взятые:", " ".join("%s:%+.1f→%s" % (a[2:], 100*np.mean(v[0]), "%+.1f" % (100*np.mean(v[1])) if v[1] else "—") for a, v in sorted(mm.items())))
else: print("модель, лучшая:", acc(r[skip(SC[b.split("|")[0]], float(b.split("|")[1]))], tt_[skip(SC[b.split("|")[0]], float(b.split("|")[1]))]))
