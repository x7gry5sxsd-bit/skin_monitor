"""Синоптик, часть 4: «сказал 75 — сбылось ли 75?» и тейк раньше стопа среди дошедших. Прогнозы из sky_b late, новых моделей нет. Аргументы: запуск_sky_b запуск_sky_ev"""
import sys, pickle
from fire_lib import *
from scipy.stats import rankdata
fetch(int(sys.argv[1]), "sky_b", "p"); fetch(int(sys.argv[2]), "sky_ev", "ev"); d = pickle.load(open(glob.glob("p/**/sky_pred_late.pkl", recursive=True)[0], "rb")); z = np.load(glob.glob("ev/**/sky.npz", recursive=True)[0]); Y = z["Y"].astype(float); T = np.asarray(d["T"]); I = d["I"]
def auc(p, y): r = rankdata(p); k = y.sum(); return (r[y > 0].sum()-k*(k+1)/2)/max(k*(len(y)-k), 1)
for nm in ("взлёт", "костёр загорелся"):
    g = d["SETS"][nm]; y = Y[g]; t = T[g]; E = np.array([bool(i.get("E")) for i, a in zip(I, g) if a])
    for N, j in ((4, 0), (16, 1), (96, 2)):
        P = d["PRED"][nm, N, "шорт (тейк/стоп/время)"]; cod = y[:, 4, j]
        for hn, h in (("поиск", t < CUT), ("проверка", t >= CUT)):
            for en, e in (("все", np.ones(len(t), bool)),)+((("сделки Е", E),) if nm == "взлёт" else ()):
                f = h & e & (cod != 0) & np.isfinite(P["простая"][:, 0]) & np.isfinite(P["блуждание"][:, 0]); w = (cod[f] == 1).astype(float); o = []
                for k in ("простая", "деревья", "блуждание"): p = P[k][f]; c = p[:, 0]/(p[:, 0]+p[:, 1]); o.append("%s: различает %.2f, говорит %.0f" % (k, auc(c, w), 100*c.mean()))
                p = P["простая"][f]; c = p[:, 0]/(p[:, 0]+p[:, 1]); B = np.array_split(np.argsort(c), 5); pa = P["среднее"][f]; ca = pa[:, 0]/(pa[:, 0]+pa[:, 1]); L = lambda q: -(w*np.log(np.clip(q, .01, .99))+(1-w)*np.log(np.clip(1-q, .01, .99))); m = tt(L(ca)-L(c), t[f]); m2 = tt(L(np.full(len(w), .714))-L(c), t[f])
                print(nm, "N", N, hn, en, "| дошли", f.sum(), "тейк первым %.0f из 100" % (100*w.mean()), "|", "; ".join(o), "| сказал→сбылось", " ".join("%.0f→%.0f" % (100*c[b].mean(), 100*w[b].mean()) for b in B), "| против среднего %+.4f (t %.1f), против 71: %+.4f (t %.1f)" % (*m, *m2))
R = json.load(open("step2/out/sky_b/late.json"))
for s in ("взлёт", "костёр загорелся", "обвал"):
    for N in (4, 16, 96):
        for q in ("ход (вниз/стоит/вверх)", "лонг (тейк/стоп/время)", "шорт (тейк/стоп/время)", "пробой верха суток", "пробой низа 4ч"):
            k = f"{s}|{N}|{q}|простая"
            if k in R: print("корзины |", k, "| t %.1f, средний разрыв %.1f п. |" % (R[k]["t"], 100*R[k]["gap"]), " ".join("%.0f→%.0f" % (100*a, 100*b) for a, b, _ in R[k]["корзины"]))
# размах: сказал 20% — ходила ли на 20%
for nm in ("взлёт", "костёр загорелся"):
    g = d["SETS"][nm]; y = Y[g]; t = T[g]; v = np.exp(d["PRED"][nm, 96, "размах"]["простая"]); f = np.isfinite(v) & (t >= CUT); B = np.array_split(np.where(f)[0][np.argsort(v[f])], 5); print("размах за сутки,", nm, "сказал→вышло (середина):", " ".join("%.0f%%→%.0f%%" % (100*np.median(v[b]), 100*np.median(y[b, 5, 2])) for b in B), "| внутри ±половины прогноза: %.0f из 100" % (100*np.mean(np.abs(y[f, 5, 2]/v[f]-1) < .5)))
