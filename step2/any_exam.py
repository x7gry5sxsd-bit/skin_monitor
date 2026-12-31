"""Малый экзамен. Показ: 30 безымянных графиков. Исходы не печатаю: они лежат запечатанными (base64), в журнале только отпечаток."""
from anylib import *
import base64, hashlib
OUT = "step2/out/any_exam"; EX = f"{OUT}/charts.json"
if os.path.exists(EX): print("экзамен уже создан, не меняю"); sys.exit()
D = make(); I, T, P, Q = D["I"], D["T"], D["P"], D["Q"]; lc, s7 = Q["lc"], Q["s7"]; a0, a1 = (ts(2026, 11, 5)-T0)//3600, (ts(2026, 12, 21)-T0)//3600; k = np.where((T >= a0) & (T < a1) & np.isfinite(D["Y"][24]) & np.isfinite(D["Z"][24]) & (D["Y"][24] != 0))[0]
rg = np.random.default_rng(20261231); used, days, C = set(), collections.Counter(), []
for j in rg.permutation(k):
    d = T[j]//24
    if I[j] in used or days[d] or D["nm"][I[j]] in ("BTC", "ETH"): continue
    used.add(I[j]); days[d] += 1; C.append(j)
    if len(C) == 30: break
CH, KEY = [], []; X, names = D["X"], D["names"]; f = lambda j, n_: float(X[j, names.index(n_)]); u = lambda x, n_=4: None if not np.isfinite(x) else round(float(x), n_)
for q, j in enumerate(C):
    i, t = I[j], T[j]; b = P["c"][i, t]/100; J = range(t-167, t+1); bars = [[u(P[z][i, h]/b, 3) for z in "ohlc"]+[u(P["q"][i, h]/Q["q7"][i, t], 3)] for h in J]; day = []
    for d in range(59, -1, -1): J2 = slice(max(t-24*d-23, 0), t-24*d+1); day.append([u(P["o"][i, J2][0]/b, 3), u(np.nanmax(P["h"][i, J2])/b, 3), u(np.nanmin(P["l"][i, J2])/b, 3), u(P["c"][i, J2][-1]/b, 3), u(np.nanmean(P["q"][i, J2])/Q["q7"][i, t], 3)])
    CH.append(dict(n=q+1, h=bars, d=day)); e = t+25; after = [u(P["c"][i, h]/b, 3) for h in range(t+1, min(t+74, P["c"].shape[1]))]
    KEY.append(dict(n=q+1, coin=D["nm"][i], t=time.strftime("%Y-%m-%d %H:%M", time.gmtime(T0+(t+1)*3600)), y24=u(D["Y"][24][j]), z24=u(D["Z"][24][j]), y72=u(D["Y"][72][j]), after=after, j=int(j), i=int(i), T=int(t)))
    n = lambda x: "%+.1f" % f(j, x); print("\n#%d | обычный ход суток %.1f%% | ходы (в обычных): 24ч %s, 72ч %s, 7д %s, 30д %s | место 7д %.0f%%, 30д %.0f%% | оборот сутки к неделе %+.2f (лог) | до уровня сверху %s, снизу %s, касаний %s | сжатие %.2f" % (q+1, 100*D["w"][j], n("ход 24ч"), n("ход 72ч"), n("ход 7д"), n("ход 30д"), 100*f(j, "место 7д"), 100*f(j, "место 30д"), f(j, "оборот сутки/неделя"), n("до верхнего уровня"), n("до нижнего уровня"), n("касаний рядом"), f(j, "сжатие сутки/неделя")))
    print("   люди: вошли за сутки %.0f%%; в убытке лонгов %.0f%%, шортов %.0f%%; толпа %+.2f (сутки %+.2f), крупные %+.2f; покупки 24ч %+.1f%%; ОИ 24ч %+.0f%%, 7д %+.0f%%; премия %s б.п.; фандинг %+.3f%% | рынок 24ч %+.1f%%, 7д %+.1f%%; BTC 24ч %s, 7д %s" % (100*f(j, "вошли за сутки"), 100*f(j, "лонги в убытке"), 100*f(j, "шорты в убытке"), f(j, "толпа"), f(j, "толпа за сутки"), f(j, "крупные"), 100*f(j, "покупки 24ч"), 100*f(j, "ОИ 24ч"), 100*f(j, "ОИ 7д"), n("премия 24ч"), 100*f(j, "фандинг сутки"), 100*f(j, "рынок 24ч"), 100*f(j, "рынок 7д"), n("BTC 24ч"), n("BTC 7д")))
    print("   дни (закрытие, 14 последних):", " ".join("%.1f" % x[3] for x in day[-14:])); 
    for a in range(0, 72, 12): z = bars[96+a:96+a+12]; print("   час %+d…%+d: откр %.2f макс %.2f мин %.2f закр %.2f об %.2f" % (a-72, a-60, z[0][0], max(x[1] for x in z), min(x[2] for x in z), z[-1][3], sum(x[4] or 0 for x in z)/12))
os.makedirs(OUT, exist_ok=True); s = json.dumps(KEY, ensure_ascii=False).encode(); json.dump(CH, open(EX, "w")); open(f"{OUT}/sealed.b64", "wb").write(base64.b64encode(s)); print("\nотпечаток исходов sha256", hashlib.sha256(s).hexdigest())
