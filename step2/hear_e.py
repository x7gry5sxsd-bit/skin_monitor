"""Вскрытие: экзамен мышления, «второй испуг» на закрытом времени. PREREG_HEAR.md"""
from hear_c import *
fetch(int(sys.argv[1]), "hear_d", "data"); KEY = {x["n"]: x for x in json.load(open(glob.glob("data/**/hkey.json", recursive=True)[0]))}; AN = {x["n"]: x for x in json.load(open("step2/exam/hear_answers.json"))}; Z = load(("y22", "old", "new")); z = Z["new"]; c, r, s, do, ok = prep_(z); CM = np.cumsum(np.nan_to_num(np.nanmean(np.where(ok, r, np.nan), 0))); Q = []
print("ЭКЗАМЕН МЫШЛЕНИЯ, 01.11–26.12.2026, модель знает до конца октября 2026")
for n in range(1, 37):
    k, a = KEY[n], AN[n]; i, t = k["i"], k["t"]; f = np.expm1(c[i, t+73]-c[i, t+1]); m = CM[t+73]-CM[t+1]; mon = a["s"]*f-a["s"]*(z["cf"][i, t+74]-z["cf"][i, t+2])-.004; r1 = c[i, t]-c[i, t-24]; rel = f-m; Q.append((n, k["sh"], a["s"], a["conf"], rel, mon, np.sign(r1), f, s[i, t])); print("%2d %-10s %s %s ув.%d | против рынка %+.1f%%, сам %+.1f%%, деньги %+.1f%% | %s%s" % (n, z["names"][i], time.strftime("%d.%m %H:00", time.gmtime(z["T0"]+(t+1)*3600)), "вверх" if a["s"] > 0 else "вниз ", a["conf"], 100*rel, 100*f, 100*mon, a["feel"], "  [перемешан]" if k["sh"] else ""))
Q = np.array(Q, float)
for lab, g in (("настоящие", Q[:, 1] == 0), ("перемешанные", Q[:, 1] == 1), ("настоящие, уверенность 2", (Q[:, 1] == 0) & (Q[:, 3] == 2))):
    q = Q[g]; h = np.sign(q[:, 4]) == q[:, 2]; x = q[:, 2]*q[:, 4]; fl = -q[:, 2]*q[:, 7]-.004; mo = q[:, 6]*q[:, 7]-.004; rv = -q[:, 6]*q[:, 7]-.004; b = np.sort(q[:, 5])[:-1]; print("%s (%d): верно %d, против рынка в среднем %+.2f%% (t %.1f), деньги %+.2f%% (без лучшей %+.2f%%), перевёрнутая %+.2f%%, вчерашний ход продолжится %+.2f%%, вернётся %+.2f%%; верно: продолжится %d, вернётся %d" % (lab, len(q), h.sum(), 100*x.mean(), x.mean()/x.std(ddof=1)*math.sqrt(len(x)), 100*q[:, 5].mean(), 100*b.mean(), 100*fl.mean(), 100*mo.mean(), 100*rv.mean(), (np.sign(q[:, 4]) == q[:, 6]).sum(), (np.sign(q[:, 4]) == -q[:, 6]).sum()))
fetch(RUND, "dec_day", "data"); z_ = np.load(glob.glob("data/**/day.npz", recursive=True)[0]); ib = [str(x) for x in z_["names"]].index("BTC"); bc = z_["c"][ib].astype(float); WEA = bc > rollm(bc[None], 50)[0]; rg = np.random.default_rng(1)
def ep(r, s, do, ok):
    ev = first24(ok & (r <= -2.5*s/math.sqrt(24)) & (do <= -.03)); n = ok.sum(0); sh = ev.sum(0)/np.maximum(n, 1); T = []; la = -99
    for t in np.where((sh > .15) & (n >= 40))[0]:
        if t-la >= 24: T.append(int(t))
        la = t
    return T
print("\nВТОРОЙ ИСПУГ: рынок поровну, вверх, 24 часа, после 0,4% и фандинга"); ALL = []
for e, z in Z.items():
    c, r, s, do, ok = prep_(z); M, N = c.shape; T = ep(r, s, do, ok); cf = z["cf"]; q30 = np.nan_to_num(z["q"]); w_ = lambda t: bool(WEA[(z["T0"]+(t+1)*3600)//86400-T0//86400-1])
    def ret(t, lag_=1, w=24, big=False):
        g = ok[:, t] & np.isfinite(c[:, t+lag_]) & np.isfinite(c[:, t+lag_+w])
        if big: k = np.where(g)[0]; k = k[np.argsort(-q30[k, t-167:t+1].sum(1))[:10]]
        else: k = np.where(g)[0]
        return np.mean(np.expm1(c[k, t+lag_+w]-c[k, t+lag_])-(cf[k, t+lag_+w+1]-cf[k, t+lag_+1]))-.004
    T = [t for t in T if 800 < t < N-110]; yr = lambda t: time.gmtime(z["T0"]+t*3600).tm_year; rc = [int(t) for t in rg.choice(np.arange(800, N-110), 3000, replace=False) if ok[:, t].sum() >= 40]
    for y in sorted({yr(t) for t in T}):
        sec = [t for t in T if yr(t) == y and w_(t) and any(24 <= t-x <= 336 for x in T)]; fi = [t for t in T if yr(t) == y and w_(t) and not any(24 <= t-x <= 336 for x in T)]; bad = [t for t in T if yr(t) == y and not w_(t)]; rn = np.array([ret(t) for t in rc if yr(t) == y and w_(t)])
        if not sec: print(y, "нет случаев"); continue
        x = np.array([ret(t) for t in sec]); ALL += [(y, t, v, rn.mean()) for t, v in zip(sec, x)]; g = lambda L: "%+.2f%% (n %d)" % (100*np.mean(L), len(L)) if len(L) else "нет"
        print("%d: случаев %d, среднее %+.2f%%, в плюсе %d; случайный час %+.2f%%, t разницы %.1f; без лучшей %+.2f%%; худшая %+.1f%%; перевёрнутая %+.2f%% | первая сдача %s, плохая погода %s | 10 крупнейших %s | вход через 2–6 ч: %s | 72 ч %s" % (y, len(x), 100*x.mean(), (x > 0).sum(), 100*rn.mean(), (x.mean()-rn.mean())/(x.std(ddof=1)/math.sqrt(len(x))) if len(x) > 2 else 0, 100*np.sort(x)[:-1].mean() if len(x) > 1 else 0, 100*x.min(), 100*(-x.mean()-.008), g([ret(t) for t in fi]), g([ret(t) for t in bad]), g([ret(t, big=True) for t in sec]), " ".join("%+.2f" % (100*np.mean([ret(t, l) for t in sec])) for l in range(2, 7)), g([ret(t, w=72) for t in sec])))
        if y >= 2025: print("    даты:", ", ".join("%s %+.1f%%" % (time.strftime("%d.%m %H", time.gmtime(z["T0"]+(t+1)*3600)), 100*v) for t, v in zip(sec, x)))
    if e == "new":
        tr = np.mean([v for y, t, v, _ in ALL if y >= 2025]); S_ = []
        for _ in range(200):
            p = rg.permutation(np.arange(700, N)); r2, d2, o2 = r.copy(), do.copy(), ok; r2[:, 700:], d2[:, 700:] = r[:, p], do[:, p]; T2 = [t for t in ep(r2, s, d2, o2) if 800 < t < N-110]; k = [t for t in T2 if w_(t) and any(24 <= t-x <= 336 for x in T2)]; m2 = np.nan_to_num(np.nanmean(np.where(ok, r2, np.nan), 0)); C = np.cumsum(m2); S_.append(np.mean([C[t+25]-C[t+1]-.004 for t in k]) if k else 0)
        print("перемешанный рынок 2025–26: в среднем %+.2f%%, 5–95%%: %+.2f…%+.2f; настоящий %+.2f%% выше %.0f%%" % (100*np.mean(S_), 100*np.quantile(S_, .05), 100*np.quantile(S_, .95), 100*tr, 100*np.mean(tr > np.array(S_))))
A = np.array(ALL); q = A[A[:, 0] >= 2025]; d = q[:, 2]-q[:, 3]; print("ЗАКРЫТОЕ ВМЕСТЕ: случаев %d, среднее %+.2f%%, лучше случайного часа на %+.2f п.п. (t %.1f), без лучшей %+.2f%%" % (len(q), 100*q[:, 2].mean(), 100*d.mean(), d.mean()/d.std(ddof=1)*math.sqrt(len(d)), 100*np.sort(q[:, 2])[:-1].mean())); print("конец")
