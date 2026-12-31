"""Живая сделка: правило А, стоп, пустышки, сроки. Закрытое время печатается только при TRADE_OPEN."""
from tradelib import *
OPEN = os.path.exists("step2/TRADE_OPEN"); r = np.random.default_rng(5); FN = ["Ф1 новая волна", "Ф2 толпа рядом", "Ф3 бьют против", "Ф4 деньги против", "Ф5 рынок", "Ф6 отработала"]
def cut(D, k):
    o = Tr(); o.__dict__.update({a: (b[k] if isinstance(b, np.ndarray) and len(b) == D.n else b) for a, b in D.__dict__.items()}); o.mk = {a: b[k] for a, b in D.mk.items()}; o.A = None; o.E = [e for e, z in zip(D.E, k) if z]; o.c = [e for e, z in zip(D.c, k) if z]; o.n = int(k.sum()); return o
for era in ("new", "old", "y22") if OPEN else ("new",):
    for wv in (1, 2, 3, 4, 5):
        D0 = load(era, (wv,)); print("\n=== ПРИЧИНА %d: %s, эпоха %s, сделок %d, с данными о позициях %.0f%% ===" % (wv, NAMES[wv], era, D0.n, 100*D0.has.mean()), flush=True)
        for part in dict.fromkeys(D0.era):
            if part in ("закрытое 2026", "декабрь 2026", "2023–2024", "2022") and not OPEN: continue
            D = cut(D0, (D0.era == part) & D0.has)
            if D.n < 40: continue
            g = D.day; F = flags(D); h0 = pnl(D, hold(D)); w = rule_a(F); a = pnl(D, w); print("--", part); print(line("без выхода, 24 ч", h0, g)); print(line("правило А (половина/выход)", a, g, h0)); wo = rule_a(F, False); print(line("правило А, только выход", pnl(D, wo), g, h0))
            for s in (.10, .15, .25, .40): v, hit, _ = stop(D, s); print(line("стоп %.0f%% (сработал в %.0f%%)" % (100*s, 100*hit.mean()), v, g, h0))
            q5 = np.searchsorted(np.quantile(D.s7, [.2, .4, .6, .8]), D.s7); out_ = (w[:, -2] == 0); ko = np.where(out_, (w == 0).argmax(1), 288); print("   вышли раньше срока %.0f%%, половиной %.0f%%, медиана часа выхода %.1f" % (100*out_.mean(), 100*(w[:, -2] == .5).mean(), np.median(ko[out_])/12 if out_.any() else -1)); B = []
            P = path(D); T = np.clip(5*np.arange(K)+1, 0, 1445); T[0] = 0; dX = np.diff(P[:, T], axis=1)-fund(D)[:, 1:]
            for _ in range(300):
                j = np.arange(D.n)
                for q in range(5): u = np.where(q5 == q)[0]; j[u] = r.permutation(u)
                B.append((w[j][:, :K-1]*dX).sum(1).mean()-COST)
            B = np.array(B); print("   чужой флаг: в среднем %+.2f%%, 5–95%%: %+.2f…%+.2f; свой лучше чужого в %.0f%% перестановок" % (100*B.mean(), 100*np.quantile(B, .05), 100*np.quantile(B, .95), 100*(a.mean() > B).mean()))
            end = P[:, 1440]; print("   остаток хода после флага до конца срока (плюс — нам), и то же у «той же цены без флага»:")
            mv = np.stack([P[:, 5*k] for k in range(K)], 1)/D.s7[:, None]; anyf = np.maximum.accumulate(F.any(2), 1); vt = np.searchsorted(np.quantile(D.s7, [1/3, 2/3]), D.s7)
            hk = np.arange(1, 24); rows = [(i, 12*h) for h in hk for i in np.where(~anyf[:, 12*h])[0]]; ri, rk = np.array(rows).T; edges = np.quantile(mv[ri, rk], np.linspace(0, 1, 9)[1:-1]); cell = lambda i, k: (np.minimum(k//36, 7)*8+np.searchsorted(edges, mv[i, k]))*3+vt[i]; rem = lambda i, k, l=1: (end[i]-P[i, np.minimum(5*k+l, 1440)])/(1+D.d[i]*P[i, np.minimum(5*k+l, 1440)])
            cr = cell(ri, rk); rr = rem(ri, rk); sm, ct_ = np.bincount(cr, rr, 200), np.bincount(cr, minlength=200); bad = D.d*np.expm1(D.cl[:, :1440]).T; up = (-bad).max(0) >= .25
            for f in list(range(6))+[6]:
                Z = F[:, :, f] if f < 6 else (w == 0); hit = Z[:, 1:288].any(1); i = np.where(hit)[0]
                if len(i) < 25: print("     %-18s мало (%d)" % ((FN+["ВЫХОД"])[f], len(i))); continue
                k = Z[i, 1:288].argmax(1)+1; x = rem(i, k); cc = cell(i, k); okc = ct_[cc] >= 10; y = x[okc]-sm[cc[okc]]/ct_[cc[okc]]; print("     %-18s горел в %.0f%% сделок, медиана часа %.1f, цена к мигу флага %+.1f%% | остаток %+.2f%% (t %.2f) | против той же цены %+.2f п.п. (t %.2f) | взлетевшие %+.1f%% (%d), остальные %+.2f%% (%d) | взлетит потом: %.1f%% против %.1f%% всех" % ((FN+["ВЫХОД"])[f], 100*hit.mean(), np.median(k)/12, 100*np.median(P[i, 5*k]), 100*x.mean(), ct(x, g[i]), 100*y.mean(), ct(y, g[i][okc]), 100*x[up[i]].mean() if up[i].any() else 0, up[i].sum(), 100*x[~up[i]].mean(), (~up[i]).sum(), 100*up[i].mean(), 100*up.mean()))
            print("   опоздание флага, мин:", "; ".join("%d: %+.2f%%" % (l, 100*pnl(D, w, l).mean()) for l in (0, 1, 5, 15, 60) if l < 5 or True) if True else "")
            print("   срок: " + "; ".join("%d ч: %+.2f%% (t %.1f), А %+.2f%%" % (h, 100*(x := pnl(D, hold(D), end=12*h)).mean(), ct(x, g), 100*pnl(D, w, end=12*h).mean()) for h in (1, 4, 8, 12, 24)), flush=True)
