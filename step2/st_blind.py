"""Слепые случаи. Режим показа: без имён, дат и исходов. Режим вскрытия (step2/BLIND_ANSWERS.json есть в git): сверка."""
from slib import *
nm, P, W, Q = build(); lc, ok, s7, q7 = Q["lc"], Q["ok"], Q["s7"], Q["q7"]; N = lc.shape[1]; a0, a1 = (ts(2026, 11, 5)-T0)//3600, (ts(2026, 12, 28)-T0)//3600; f = fwd(lc, 24)-lc; z = f/s7; good = ok & np.isfinite(f) & np.isfinite(W[:, 0]); strong = (abs(f) >= np.log1p(.06)) & (abs(z) >= 2.5)
rng = np.random.default_rng(20261230); C = []; used = set()
for kind, m in (("вверх", good & strong & (f > 0)), ("вниз", good & strong & (f < 0)), ("ничего", good & (abs(z) < 1))):
    I, T = np.where(m[:, a0:a1]); T = T+a0; n = 0
    for j in rng.permutation(len(I)):
        if I[j] in used: continue
        used.add(I[j]); C.append((I[j], T[j], kind)); n += 1
        if n == 20: break
C = [C[j] for j in rng.permutation(len(C))]; ANS = "step2/BLIND_ANSWERS.json"
if not os.path.exists(ANS):
    mk = np.array([np.nanmedian(np.where(ok[:, t], Q["r1"][:, t], np.nan)) if ok[:, t].sum() > 40 else 0 for t in range(N)])
    print("\nСЛУЧАИ. Строка — 6 часов, от старых к новым. Цена: 100 = 72 ч назад. об — оборот к обычному; ОИ — изменение, %; пок — рыночные покупки, %; толпа — лонгов на 1 шорт (счета); кр — то же у крупных; прем — премия фьючерса, б.п.; рын — медиана рынка, %")
    for k, (i, t, _) in enumerate(C):
        g = lambda h: 100*(math.exp(lc[i, t]-lc[i, t-h])-1) if np.isfinite(lc[i, t-h]) else float("nan"); lo30, hi30 = np.nanmin(P["l"][i, t-719:t+1]), np.nanmax(P["h"][i, t-719:t+1])
        print("\n#%d | суточный размах %.1f%% | ход 7 дн %+.0f%%, 30 дн %+.0f%% | место в диапазоне 30 дн %.0f%% | оборот в сутки %.0f млн" % (k+1, 100*s7[i, t], g(168), g(719), 100*(P["c"][i, t]-lo30)/(hi30-lo30), q7[i, t]*24/1e6)); w = W[i, :, t]
        print("   журнал: лонги вошли %+.1f%% к цене, шорты %+.1f%% | в убытке >5%%: лонгов %.0f%%, шортов %.0f%% | заперты за неделю: лонги %.0f%%, шорты %.0f%% всех позиций | вошли за сутки %.0f%%" % (100*w[4], 100*w[5], 100*w[0], 100*w[1], 100*w[2], 100*w[3], 100*w[7]))
        for b in range(12):
            u, v = t-72+6*b, t-66+6*b; vol = np.nansum(P["q"][i, u+1:v+1]); print("   %6.1f (мин %.1f макс %.1f) об %.1f ОИ %+.1f пок %.0f толпа %.2f кр %.2f прем %+.0f рын %+.1f" % (100*math.exp(lc[i, v]-lc[i, t-72]), 100*np.nanmin(P["l"][i, u+1:v+1])/P["c"][i, t-72], 100*np.nanmax(P["h"][i, u+1:v+1])/P["c"][i, t-72], vol/6/q7[i, t], 100*(P["oi"][i, v]/P["oi"][i, u]-1), 100*np.nansum(P["tb"][i, u+1:v+1])/max(vol, 1), P["lsr"][i, v], P["top"][i, v], 1e4*np.nanmean(P["prem"][i, u+1:v+1]), 100*mk[u+1:v+1].sum()))
else:
    A = json.load(open(ANS)); pr = {int(k): v for k, v in A["прогнозы"].items()}; hit = 0; cm = collections.Counter(); print("\n=== И4. Вскрытие ===")
    for k, (i, t, kind) in enumerate(C): v = pr[k+1]; hit += v == kind; cm[(v, kind)] += 1; print("  #%d %s %s: прогноз %s, было %s (%+.1f%% за 24 ч)" % (k+1, nm[i], time.strftime("%d.%m %H:%M", time.gmtime(T0+t*3600+3600)), v, kind, 100*np.expm1(f[i, t])))
    print("верно %d из %d" % (hit, len(C))); print("таблица прогноз → было:", dict(cm)); st = [(pr[k+1], kind) for k, (i, t, kind) in enumerate(C)]; q = [(a, b) for a, b in st if a != "ничего" and b != "ничего"]; print("сторона, когда назвал и ход был: %d из %d" % (sum(a == b for a, b in q), len(q))); q = [(a != "ничего", b != "ничего") for a, b in st]; print("ход или тишина: %d из %d" % (sum(a == b for a, b in q), len(q)))
    for nmz, fn in (("ход 24 ч продолжится", lambda i, t: np.sign(lc[i, t]-lc[i, t-24])), ("ход 24 ч вернётся", lambda i, t: -np.sign(lc[i, t]-lc[i, t-24])), ("против запертых", lambda i, t: np.sign(W[i, 3, t]-W[i, 2, t])), ("за рынком лонгов: вниз против толпы", lambda i, t: -np.sign(np.log(P["lsr"][i, t])))):
        sc = np.array([P["q"][i, t-5:t+1].mean()/q7[i, t] for i, t, _ in C]); mv = sc >= np.quantile(sc, 1/3); g = ["ничего" if not w else "вверх" if fn(i, t) > 0 else "вниз" for w, (i, t, _) in zip(mv, C)]; print("простое правило «%s» (тихая треть по обороту — «ничего»): %d из %d" % (nmz, sum(a == b for a, (_, _, b) in zip(g, C)), len(C)))
