from slib import *
nm, P, W, Q = build(); lc, ok, s7 = Q["lc"], Q["ok"], Q["s7"]; N = lc.shape[1]; f24, m24 = market(lc, ok, 24); f72, m72 = market(lc, ok, 72); x24, x72 = f24-m24, f72-m72
from numpy.lib.stride_tricks import sliding_window_view as sw
c, hi, lo = P["c"], P["h"], P["l"]; mn, mx = np.full_like(c, np.nan), np.full_like(c, np.nan); mn[:, 72:] = np.nanmin(sw(np.where(np.isfinite(lo), lo, np.inf), 72, 1), -1)[:, :-1]; mx[:, 72:] = np.nanmax(sw(np.where(np.isfinite(hi), hi, -np.inf), 72, 1), -1)[:, :-1]
r72 = lc-lag(lc, 72); print("\n=== И1. Одинаковый график, разные люди ===")
for nmz, br, tr, sg, dep in (("пробой вниз, заперты лонги", c < mn, W[:, 2], -1, np.log(mn/c)), ("пробой вверх, заперты шорты", c > mx, W[:, 3], 1, np.log(c/mx))):
    E = []
    for i in range(len(nm)):
        last = -99
        for t in np.where(br[i] & ok[i] & np.isfinite(tr[i]) & np.isfinite(x24[i]))[0]:
            if t-last >= 48: E.append((i, t))
            last = t
    E = np.array(E); i, t = E.T; y = 100*sg*x24[i, t]; y3 = 100*sg*x72[i, t]; v = tr[i, t]; F = np.column_stack([dep[i, t]/s7[i, t], sg*r72[i, t]/s7[i, t], s7[i, t]]); a = t < SPLIT; print(nmz, "событий", len(E), "подбор", a.sum(), "проверка", (~a).sum())
    st = np.zeros(len(E), int)
    for j in range(3): e = np.quantile(F[a, j], [1/3, 2/3]); st = st*3+np.searchsorted(e, F[:, j])
    ter = np.full(len(E), -1)
    for s in range(27):
        k = (st == s) & a
        if k.sum() < 15: continue
        e = np.quantile(v[k], [1/3, 2/3]); ter[st == s] = np.searchsorted(e, v[st == s])
    for lab, k in (("подбор 2025", a), ("проверка 2026", ~a), ("  первая половина 2026", ~a & (t < SPLIT+4350)), ("  вторая половина 2026", ~a & (t >= SPLIT+4350))):
        for hh, yy in (("24 ч", y), ("72 ч", y3)):
            u = k & (ter >= 0) & np.isfinite(yy); dm = yy-np.array([yy[u & (st == s)].mean() if (u & (st == s)).any() else 0 for s in range(27)])[st]; w = u & (ter != 1); b, tv = slope_t(dm[w], (ter[w] == 2).astype(float), t[w]//24)
            print("   %s, %s: все %+.2f%% (n %d) | заперты многие %+.2f, немногие %+.2f | разность внутри одинаковых графиков %+.2f п.п., t %.2f" % (lab, hh, yy[u].mean(), u.sum(), yy[u & (ter == 2)].mean(), yy[u & (ter == 0)].mean(), b, tv))
print("\n=== И2. Боль без события, раз в сутки ==="); g0 = np.arange(23, N-73, 24)
for nmz, z in (("боль лонгов − боль шортов", W[:, 0]-W[:, 1]), ("заперты лонги − шорты", W[:, 2]-W[:, 3]), ("средний вход лонгов к цене", W[:, 4]), ("перевес нетерпеливых лонгов", W[:, 6]), ("для сравнения: ход 24 ч", lc-lag(lc, 24)), ("для сравнения: ход 7 дней", lc-lag(lc, 168))):
    for hh, x in (("24", x24), ("72", x72)):
        o = {}
        for lab, G_ in (("2025", g0[g0 < SPLIT]), ("2026", g0[g0 >= SPLIT])):
            r = []
            for t in G_:
                k = ok[:, t] & np.isfinite(z[:, t]) & np.isfinite(x[:, t])
                if k.sum() >= 40: r.append(np.corrcoef(rankdata(z[k, t]), rankdata(x[k, t]))[0, 1])
            r = np.array(r)[::1 if hh == "24" else 3]; o[lab] = "%+.4f (t %.2f, дней %d)" % (r.mean(), tt(r), len(r))
        print("  ", nmz, hh, "ч:", o)
print("\n=== И6. Рой ==="); r1, q7 = Q["r1"], Q["q7"]; med = np.array([np.median(s7[ok[:, t], t]) if ok[:, t].sum() > 40 else np.nan for t in range(N)]); r6 = abs(lc-lag(lc, 6)); sm = ok & (s7 <= med) & (P["q"] >= 3*lag(q7, 1)) & (r6 <= s7/2); up = np.expm1(np.nan_to_num(r1)); E = []
for i in range(len(nm)):
    last = -99
    for t in np.where(sm[i])[0]:
        if t-last >= 24 and t < N-25: E.append((i, t))
        last = t
E = np.array(E); i, t = E.T; nx = np.stack([up[a, b+1:b+25] for a, b in E]); ex = (nx >= .06).any(1); dn = (nx <= -.06).any(1); any_ = ex | dn; first = np.array([z[np.where(abs(z) >= .06)[0][0]] > 0 if (abs(z) >= .06).any() else False for z in nx]); print("роёв", len(E), "взрыв вверх %.2f%%, вниз %.2f%%" % (100*ex.mean(), 100*dn.mean()))
loi = np.log(P["oi"]); d6 = loi-lag(loi, 6); ls = np.log(P["lsr"]); def_ = {"рост ОИ за 6 ч": d6[i, t], "заперта одна сторона": np.maximum(W[i, 2, t], W[i, 3, t]), "сдвиг толпы за 6 ч": abs(ls-lag(ls, 6))[i, t], "для сравнения: оборот к обычному": P["q"][i, t]/q7[i, t], "для сравнения: размах недели": s7[i, t], "вошли за сутки": W[i, 7, t]}
def auc(v, y): r = rankdata(v); n1 = y.sum(); n0 = len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else np.nan
for k, v in def_.items():
    u = np.isfinite(v); b, tv = slope_t(rankdata(v[u])/u.sum(), any_[u].astype(float), t[u]//24); h = t < SPLIT; q = np.quantile(v[u], [.9]); print("   %s: AUC %.3f (2025 %.3f, 2026 %.3f), t %.2f; взрыв у верхних 10%%: %.1f%%, у остальных %.1f%%" % (k, auc(v[u], any_[u]), auc(v[u & h], any_[u & h]), auc(v[u & ~h], any_[u & ~h]), tv, 100*any_[u & (v >= q[0])].mean(), 100*any_[u & (v < q[0])].mean()))
k = any_ & np.isfinite(W[i, 2, t]); s = W[i, 3, t]-W[i, 2, t]; z = k & (abs(s) > 0); print("   сторона взрыва против запертых: верно %.0f%% из %d; просто «вверх»: %.0f%%" % (100*((s[z] > 0) == first[z]).mean(), z.sum(), 100*first[z].mean()))
print("\n=== Проверка журнала на прочность ==="); k = ok & np.isfinite(W[:, 4]); print("   лонги в среднем вошли на %+.2f%% к цене, шорты %+.2f%%; боль лонгов %.0f%%, шортов %.0f%%; вошли за сутки %.0f%%" % (100*np.median(W[:, 4][k]), 100*np.median(W[:, 5][k]), 100*np.mean(W[:, 0][k]), 100*np.mean(W[:, 1][k]), 100*np.mean(W[:, 7][k])))
