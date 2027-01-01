"""Что видно у людей уже сейчас: порог терпения, повторяются ли удачи, хор и солисты. Кошельки кодами."""
from two_lib import *
RID = int(sys.argv[1]); fetch(RID, "ppl_hist", "p"); EP = []; n = 0; span = []
for l in gzip.open(glob.glob("p/**/fills.jsonl.gz", recursive=True)[0], "rt"):
    w, F = json.loads(l); n += 1; F.sort(key=lambda x: x[1]); O = {}; span.append((F[-1][1]-F[0][1])/86400e3)
    for c, t, px, sz, d, pnl, sp, cr, lq, fee in F:
        q = sz if d in ("Open Long", "Close Short", "Short > Long", "Buy") or d.startswith("Liquidated") and "Short" in d else -sz; g = O.get(c)
        if abs(sp) < 1e-12 or (g is None and sp*q < 0 and abs(q) > abs(sp)*1.0001): O[c] = dict(t=t, s=1 if q+sp > 0 else -1, cost=abs(q+sp)*px, q=abs(q+sp), mx=abs(q+sp), e0=px, add=0, adl=0, n=1, pnl=0., fee=fee, cr=cr); continue
        if g is None: continue                                                             # начала не видно
        g["n"] += 1; g["fee"] += fee; e = g["cost"]/max(g["q"], 1e-18)
        if q*g["s"] > 0: g["adl" if g["s"]*(px/e-1) < 0 else "add"] += 1; g["cost"] += sz*px; g["q"] += sz; g["mx"] = max(g["mx"], g["q"])
        else:
            g["pnl"] += pnl; k = min(sz, g["q"]); g["cost"] -= k*e; g["q"] -= k; g["lastr"] = g["s"]*(px/e-1)
            if g["q"] <= g["mx"]*1e-6: EP.append((w, c, t, g["t"], g["s"], g["pnl"]/max(g["mx"]*g["e0"], 1e-9), (t-g["t"])/3600e3, g["adl"], g["add"], lq, g["mx"]*g["e0"], g["fee"]/max(g["mx"]*g["e0"], 1e-9), g["cr"], g["n"])); O.pop(c)
E = np.array([(hash(x[0]), *x[2:]) for x in EP], float); W = np.array([x[0] for x in EP]); C = np.array([x[1] for x in EP]); R = E[:, 4]; H = E[:, 5]; net = R-E[:, 10]; print("кошельков", n, "эпизодов с видимым началом и концом", len(EP), "людей с ними", len(set(W)), "; история на кошелёк: медиана %.0f суток" % np.median(span))
mt = collections.Counter(W); bots = {w for w in mt if np.median(H[W == w]) < .05 or mt[w]/max(1, (E[W == w, 1].max()-E[W == w, 2].min())/86400e3) > 60}; hum = ~np.isin(W, list(bots)); print("похожи на роботов (больше 60 сделок в сутки или держат меньше 3 минут):", len(bots), "; дальше без них: эпизодов", hum.sum(), "людей", len(set(W[hum])))
q = lambda x, p=(.1, .25, .5, .75, .9): " ".join("%.2f" % v for v in np.quantile(x, p))
L = hum & (R < 0); G = hum & (R > 0); print("в плюсе %.0f%%; выигрыш медиана %+.2f%%, проигрыш %+.2f%%; средний после комиссий %+.3f%% (по людям %+.3f%%); ликвидаций %d (%.1f%%)" % (100*np.mean(R[hum] > 0), 100*np.median(R[G]), 100*np.median(R[L]), 100*net[hum].mean(), 100*np.mean([net[W == w].mean() for w in set(W[hum])]), E[hum, 8].sum(), 100*E[hum, 8].mean()))
print("держат часов: выигрыши", q(H[G]), "| проигрыши", q(H[L])); print("убыток закрытия, %:", q(-100*R[L])); print("доливали в минусе: %.0f%% эпизодов; итог с доливкой %+.2f%%, без %+.2f%%; ликвидаций с доливкой %.1f%%, без %.1f%%" % (100*np.mean(E[hum, 6] > 0), 100*net[hum & (E[:, 6] > 0)].mean(), 100*net[hum & (E[:, 6] == 0)].mean(), 100*E[hum & (E[:, 6] > 0), 8].mean(), 100*E[hum & (E[:, 6] == 0), 8].mean()))
# общий порог: доля разброса убытка закрытия, которую объясняет сам человек
P = [w for w in set(W[L]) if (L & (W == w)).sum() >= 8]; lg = lambda w: np.log(-R[L & (W == w)]+1e-4); v = [lg(w) for w in P]
if len(P) > 15:
    al = np.concatenate(v); wi = np.mean([x.var(ddof=1) for x in v]); m = np.array([np.median(-100*R[L & (W == w)]) for w in P]); print("порог терпения у %d людей с 8+ проигрышами: свой у каждого, медианы от %.2f%% до %.2f%% (10–90%%); человек объясняет %.0f%% разброса" % (len(P), *np.quantile(m, (.1, .9)), 100*(1-wi/al.var())))
    hh = np.array([np.median(H[L & (W == w)]) for w in P]); print("   часов до сдачи по людям 10/50/90%:", q(hh, (.1, .5, .9))); cl = np.round(-100*R[L], 1); k = collections.Counter(cl); print("   самые частые убытки закрытия, %:", k.most_common(8))
# повторяются ли удачи: первая половина сделок против второй
def rep(mask, lab):
    A, B = [], []; rg = np.random.default_rng(1); SH = []
    for w in set(W[mask]):
        k = np.where(mask & (W == w))[0]; k = k[np.argsort(E[k, 1])]
        if len(k) < 20: continue
        x = np.clip(net[k], -.2, .2); A.append(x[:len(k)//2].mean()); B.append(x[len(k)//2:].mean())
    if len(A) < 20: print("  ", lab, ": мало людей", len(A)); return
    A, B = np.array(A), np.array(B); c = np.corrcoef(rankdata(A), rankdata(B))[0, 1]; sh = [np.corrcoef(rankdata(A), rankdata(rg.permutation(B)))[0, 1] for _ in range(2000)]; t = A >= np.quantile(A, .8); print("   %s: людей %d, связь половин %+.2f (случайно 95%%: %.2f); лучшие 20%% первой половины во второй: %+.2f%% на сделку (в плюсе %d из %d), худшие 20%%: %+.2f%%, все %+.2f%%" % (lab, len(A), c, np.quantile(sh, .95), 100*B[t].mean(), (B[t] > 0).sum(), t.sum(), 100*B[A <= np.quantile(A, .2)].mean(), 100*B.mean()))
Z = load(("new",)); z = Z["new"]; D = worlds(z)[0]; d = D[:, -1]; wd = {str(n).replace("1000", "k"): WN[wof(np.array([x]))[0]] if np.isfinite(x) else "?" for n, x in zip(z["names"], d)}; wd["BTC"] = wd["ETH"] = "хор"; wc = np.array([wd.get(c, "?") for c in C])
print("повторяются ли удачи:"); rep(hum, "все"); [rep(hum & (wc == x), x) for x in WN]
for x in WN+("?",): g = hum & (wc == x); print("   %s: эпизодов %d, в плюсе %.0f%%, после комиссий %+.2f%% на сделку, держат %.1f ч, лонгов %.0f%%" % (x, g.sum(), 100*np.mean(R[g] > 0) if g.any() else 0, 100*np.clip(net[g], -1, 1).mean() if g.any() else 0, np.median(H[g]) if g.any() else 0, 100*np.mean(E[g, 3] > 0) if g.any() else 0))
g = hum & (E[:, 11] == 1); g2 = hum & (E[:, 11] == 0); print("вошли по рынку %+.3f%%, вошли заявкой %+.3f%% (после комиссий, n %d / %d)" % (100*net[g].mean(), 100*net[g2].mean(), g.sum(), g2.sum()))
os.makedirs("give", exist_ok=True); json.dump([[x[0], x[1], int(x[3]), int(x[2]), x[4], round(x[5], 5), round(x[11], 6), round(x[6], 3), x[7], x[8], x[9]] for x in EP], gzip.open("give/ep.json.gz", "wt")); print("конец")
