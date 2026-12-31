"""Вскрытие малого экзамена: ответы команды уже в git (ANY_ANSWERS.json)."""
from anylib import *
import base64, hashlib, gzip as gz
A = json.load(open("step2/ANY_ANSWERS.json")); s = base64.b64decode(open("step2/out/any_exam/sealed.b64").read()); assert hashlib.sha256(s).hexdigest() == A["отпечаток_исходов"]; KEY = json.loads(s); B = pickle.load(gz.open("step2/out/any_new/model.pkl.gz", "rb")); D = make(); X = np.column_stack([D["X"], B["pc"].transform((D["SH"]-B["mu"])/B["sd"]).astype(np.float32)]); br = brain(D); J = [k["j"] for k in KEY]
assert all(D["nm"][D["I"][j]] == k["coin"] and D["T"][j] == k["T"] for j, k in zip(J, KEY)); R = []; rg = np.random.default_rng(30)
P = {(a, h): B["MD"][a, h].predict_proba(X[J])[:, 1] for a in ("вверх/вниз", "против рынка") for h in HZ}
for q, (j, k, a) in enumerate(zip(J, KEY, A["ответы"])):
    p, z = P["вверх/вниз", 24][q], P["против рынка", 24][q]; mv = X[j, B["names"].index("ход 24ч")]; w = lambda v: "вверх" if v > 0 else "вниз"
    best = max(HZ, key=lambda h: abs(P["вверх/вниз", h][q]-.5)); R.append(dict(n=k["n"], монета=k["coin"], время=k["t"], ход=k["y24"], против_рынка=k["z24"], итог=w(k["y24"]), система=w(p-.5), система_p=round(float(max(p, 1-p)), 3), система_рынок=round(float(z), 3), система_55=w(p-.5) if max(p, 1-p) >= .55 else "не знаю", мозг={-1: "вниз", 1: "вверх", 0: "не знаю"}[int(br[j])], правило=w(mv), монетка=w(rg.random()-.5), команда=a["команда"], математик=a["математик"], психолог=a["психолог"], трейдер=a["трейдер"], уверенность=a["уверенность"], почему=a["почему"], свой_срок=best, свой_срок_p=round(float(P["вверх/вниз", best][q]), 3), после=k["after"]))
from scipy.stats import binomtest
print("вверх было", sum(r["итог"] == "вверх" for r in R), "из 30")
for who in ("команда", "математик", "психолог", "трейдер", "система", "система_55", "мозг", "правило", "монетка"):
    v = [r for r in R if r[who] != "не знаю"]; n = sum(r[who] == r["итог"] for r in v); m = sum((r[who] == "вверх") == (r["против_рынка"] > 0) for r in v); print("  %-11s ответил на %d, верно %d%s; против рынка верно %d" % (who, len(v), n, " (%.0f%%, случайно не хуже — %.0f%%)" % (100*n/len(v), 100*binomtest(n, len(v), .5, "greater").pvalue) if v else "", m))
v = [r for r in R if r["уверенность"] == 2]; print("  команда, где уверена: верно %d из %d" % (sum(r["команда"] == r["итог"] for r in v), len(v)))
for r in R: print("  #%d %s %s: ход %+.1f%%, против рынка %+.1f%% | команда %s, система %s (%.0f%%), мозг %s, правило %s" % (r["n"], r["монета"], r["время"], 100*(math.exp(r["ход"])-1), 100*r["против_рынка"], r["команда"], r["система"], 100*r["система_p"], r["мозг"], r["правило"]))
json.dump(R, open("step2/out/any_reveal/reveal.json", "w"), ensure_ascii=False)
