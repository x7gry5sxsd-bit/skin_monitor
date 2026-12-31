"""Тихие воды: фьючерсы на акции и металлы против крипты, все наборы; отбор по себе; каких монет касается."""
import os, sys; src = open("step2/net_sum.py").read(); exec(src.split('print("\\n=== СРЕДНИЙ РЫБАК')[0]); exec("def stat("+src.split("def stat(")[1].split("def show(")[0]); exec(src[src.index("nm = lambda q"):].split("\n")[0]) if not os.environ.get("LAD") else None
if os.environ.get("LAD"): nm = lambda q: f"заранее на {q[5]} шаг, погода {['нет', 'обычная', 'прогноз', 'идеал'][q[1]]} {q[2]}, срок {q[3]//600} мин, тревога {q[4]}"
nc = lambda w: len(set(C[w])); f = lambda a: f"{a['m']:+.2f} (t {a['t']:.1f}, {a['n']:.0f}/день, дней+ {a['пл']:.0%}, худший день {a['худ']:.0f}, худшая {a['мин']:.0f})" if a else "мало"
cut = {"акции и металлы, все": TR == 1, "акции и металлы, ширина 10+": (TR == 1) & (SP >= 10), "крипта, все": TR == 0, "крипта, ширина 25+": (TR == 0) & (SP >= 25)}
for lab, w in cut.items():
    print(f"\n=== {lab}: монето-дней учёба {(w & ST).sum()} (монет {nc(w & ST)}), выбор {(w & TU).sum()} (монет {nc(w & TU)})"); R = []
    for i, q in enumerate(CFG):
        a, b = stat(Z[w & ST][:, i], D[w & ST]), stat(Z[w & TU][:, i], D[w & TU])
        if a and b: R.append((b["t"], i, a, b))
    for idl in (0, 1):
        for t, i, a, b in sorted([r for r in R if (CFG[r[1]][1] == 3) == bool(idl)], key=lambda r: -r[0])[:12 if not idl else 4]: print(f"  {nm(CFG[i])}: учёба {f(a)} → выбор {f(b)}")
print("\n=== ОТБОР ПО СЕБЕ внутри разрезов, порог 1 б.п., от 4 дней и 20 сделок в прошлом")
u = np.unique(D); ci = {c: i for i, c in enumerate(sorted(set(C)))}; c_ = np.array([ci[c] for c in C]); d_ = np.searchsorted(u, D); B = np.searchsorted(u, ts(2026, 6, 1)); A0 = np.searchsorted(u, ts(2026, 2, 1))
for lab, w in list(cut.items())[:1]+list(cut.items())[2:]+[("всё", TR >= 0)]:
    v = np.zeros((len(ci), len(u), len(CFG))); s = v.copy(); n = v.copy(); e = np.zeros((len(ci), len(u), 1)); v[c_[w], d_[w]] = Z[w][:, :, 8]; s[c_[w], d_[w]] = Z[w][:, :, 1]; n[c_[w], d_[w]] = Z[w][:, :, 0]; e[c_[w], d_[w]] = 1; cv, cs, cn, ce = [np.concatenate([np.zeros((len(ci), 1, a.shape[2])), np.cumsum(a, 1)[:, :-1]], 1) for a in (v, s, n, e)]; ok = (ce >= 4) & (cn >= 20) & (cs > 1.*np.maximum(cv, 1e-9)); vv, ss, nn = (v*ok).sum(0), (s*ok).sum(0), (n*ok).sum(0); R = []
    def g(a, b, i): x, y = vv[a:b, i], ss[a:b, i]; m = y.sum()/max(x.sum(), 1e-9); return dict(m=m, t=m/(math.sqrt(((y-m*x)**2).sum())/max(x.sum(), 1e-9)+1e-9), n=nn[a:b, i].mean(), пл=(y > 0).mean(), худ=y.min(), мин=0)
    for i, q in enumerate(CFG):
        if q[1] != 3 and nn[B:, i].sum() >= 100: R.append((g(B, len(u), i)["t"], i))
    print("—", lab)
    for t, i in sorted(R, reverse=True)[:8]: print(f"  {nm(CFG[i])}: учёба {f(g(A0, B, i))} → выбор {f(g(B, len(u), i))}, монет в день {ok[:, B:, i].sum(0).mean():.0f}")
