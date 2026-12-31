"""К. Копия команды: простая модель повторяет её 90 ответов вслепую, потом отвечает на годы, которых команда не видела."""
from edgelib import *
import base64
nm, P, W, Q, G2, cf = base(); lc, ok, s7, q7 = Q["lc"], Q["ok"], Q["s7"], Q["q7"]; N = lc.shape[1]; FNM = ["ход 24ч", "ход 72ч", "ход 7д", "ход 30д", "место 7д", "место 30д", "размах", "оборот сутки/неделя", "лонги в убытке", "шорты в убытке", "вошли за сутки", "толпа", "премия"]
def fx(I, T):
    o = []
    for i, t in zip(I, T):
        d = lambda h: (lc[i, t]-lc[i, t-h])/s7[i, t]/math.sqrt(h/24); hl = lambda h: (lc[i, t]-np.log(np.nanmin(P["l"][i, t-h+1:t+1])))/max(np.log(np.nanmax(P["h"][i, t-h+1:t+1])/np.nanmin(P["l"][i, t-h+1:t+1])), 1e-6)
        o.append([d(24), d(72), d(168), d(719), hl(168), hl(719), np.log(s7[i, t]), np.log(np.nanmean(P["q"][i, t-23:t+1])/q7[i, t]), W[i, 0, t], W[i, 1, t], W[i, 7, t], np.log(P["lsr"][i, t]) if P["lsr"][i, t] > 0 else np.nan, 1e4*np.nanmean(P["prem"][i, t-23:t+1])])
    return np.array(o, float)
FI = "step2/out/edge_team_new/copy.json"
if ERA == "new":
    s = open("step2/st_blind.py").read(); a = s.index("a0, a1 = "); b = s.index("mk = np.array") ; code = s[a:s.index("; ANS =")]; exec(code.replace("; rng", "\nrng"))
    A1_ = {int(k): v for k, v in json.load(open("step2/BLIND_ANSWERS.json"))["прогнозы"].items()}; one = [(i, t, A1_[k+1]) for k, (i, t, _) in enumerate(C)]; KEY = json.loads(base64.b64decode(open("step2/out/any_exam/sealed.b64").read())); A2_ = {x["n"]: x["команда"] for x in json.load(open("step2/ANY_ANSWERS.json"))["ответы"]}; one += [(nm.index(k["coin"]), k["T"], A2_[k["n"]]) for k in KEY]
    z = [x for x in one if x[2] in ("вверх", "вниз")]; X = fx([x[0] for x in z], [x[1] for x in z]); y = np.array([x[2] == "вверх" for x in z]); yy = np.array([lc[x[0], x[1]+25]-lc[x[0], x[1]+1] for x in z]); mu, sd = np.nanmedian(X, 0), np.nanstd(X, 0); f = lambda X: np.clip(np.nan_to_num((X-mu)/sd), -3, 3)
    from sklearn.linear_model import LogisticRegression as LR
    m = LR(C=.3).fit(f(X), y); hold = np.mean([LR(C=.3).fit(np.delete(f(X), j, 0), np.delete(y, j)).predict(f(X)[j:j+1])[0] == y[j] for j in range(len(y))]); print("ответов команды", len(z), "вверх", y.sum(), "верно %.0f%%" % (100*np.mean((yy > 0) == y))); print("копия повторяет команду на отложенных ответах: %.0f%%" % (100*hold)); print("что тянет команду «вверх»:", sorted(zip([round(float(v), 2) for v in m.coef_[0]], FNM), key=lambda q: -abs(q[0])))
    json.dump(dict(mu=mu.tolist(), sd=sd.tolist(), w=m.coef_[0].tolist(), b=float(m.intercept_[0])), open(FI, "w"))
M = json.load(open(FI)); mu, sd = np.array(M["mu"]), np.array(M["sd"]); rows_ = []; T_ = [t for t in range(1500, N-26) if (t+1) % 24 == 0]
for t in T_:
    k = np.where(ok[:, t] & (np.abs(lc[:, t]-lc[:, t-24]) <= 2*s7[:, t]) & np.isfinite(lc[:, t-719]))[0]
    if len(k) < 40: continue
    p = 1/(1+np.exp(-(M["b"]+np.clip(np.nan_to_num((fx(k, [t]*len(k))-mu)/sd), -3, 3)@np.array(M["w"])))); y = lc[k, t+25]-lc[k, t+1]; me = np.nanmedian(y); rows_ += [(t, a, b, b-me) for a, b in zip(p, y) if np.isfinite(b) and b != 0]
R = np.array(rows_); yr = np.array([time.gmtime(T0+int(t)*3600).tm_year for t in R[:, 0]])
for y_ in sorted(set(yr)):
    for lab, k in (("все", yr == y_), ("где копия уверена (30%)", (yr == y_) & (abs(R[:, 1]-.5) >= np.quantile(abs(R[:, 1]-.5), .7)))):
        a = ((R[k, 1] > .5) == (R[k, 2] > 0)).astype(float); b = ((R[k, 1] > .5) == (R[k, 3] > 0)).astype(float); g = (R[k, 0]//24).tolist(); print("%d, %s: вверх/вниз верно %.1f%% (t %.1f), против рынка %.1f%% (t %.1f), n %d, говорит «вверх» %.0f%%" % (y_, lab, 100*a.mean(), ct(a-.5, g), 100*b.mean(), ct(b-.5, g), k.sum(), 100*(R[k, 1] > .5).mean()))
