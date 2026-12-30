from lib import *
src = open("step2/entry.py").read(); exec(src[src.index('A = "https'):src.index("rows = []")])
T0 = min(e[2] for e in json.load(open("step2/out/mind2/events.json")))-3*86400; T1 = int(time.time()); EA = json.load(open("step2/out/mind2/events.json"))
def fr(c):
    o = {}; a = T0
    while a < T1:
        for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000, **{"from": a, "to": min(T1, a+30*86400)}) or []: o[int(x["t"])//60*60] = float(x["r"])
        a += 30*86400
    return c, sorted(o.items())
FR = dict(pmap(fr, sorted({e[1] for e in EA}), 8))
def pays(c, a, b): f = FR.get(c) or []; return [(t, r) for t, r in f if a < t <= b] if f and f[0][0] <= a else None
R = []
for e in E:
    c, t = e[1], e[2]+3600; P = pays(c, t, t+72*3600); p0, pE = px(c, t), px(c, t+72*3600)
    if P is None or not P or not p0 or not pE: continue
    w = [(px(c, u), px(c, u+300)) for u, _ in P]
    if any(None in q for q in w): continue
    R.append((t//604800, math.log(pE/p0), sum(math.log(b/a) for a, b in w), sum(r for _, r in P), 5*len(P)/(72*60), e[0]))
A_ = np.array([r[:5] for r in R], float); g = A_[:, 0]; print("событий с минутками и выплатами", len(R))
def show(nm, k): a = A_[k]; print("%s: n %d, ход монеты за 72 ч %+.2f%%, из него в 5 минут после выплат %+.2f%% (это %.0f%% падения при %.1f%% времени), остальное время %+.2f%% (t %.2f), фандинг шорта %+.2f%%" % (nm, len(a), 100*a[:, 1].mean(), 100*a[:, 2].mean(), 100*a[:, 2].mean()/a[:, 1].mean(), 100*a[:, 4].mean(), 100*(a[:, 1]-a[:, 2]).mean(), ct(a[:, 1]-a[:, 2], a[:, 0]), 100*a[:, 3].mean()))
show("все", np.ones(len(A_), bool)); [show(c, np.array([r[5] == c for r in R])) for c in ("переплата_2", "переплата_3", "переплата_5", "памп_корея")]; show("фандинг ≥ −1% за 72 ч", A_[:, 3] >= -.01); show("−1…−5%", (A_[:, 3] < -.01) & (A_[:, 3] >= -.05)); show("дороже 5%", A_[:, 3] < -.05)
print("\nсверх фандинга:"); MSQ = json.load(open("step2/out/quiet/result.json"))
for c in ("переплата_2", "переплата_3", "переплата_5", "памп_корея", None):
    z = []
    for e in EA:
        if c and e[0] != c: continue
        P = pays(e[1], e[2]+3600, e[2]+73*3600)
        if P is not None: z.append((e[2]//604800, e[4], sum(r for _, r in P), e[5]))
    a = np.array(z); n = a[:, 1]+a[:, 2]; m = len(a)//2; o = np.argsort(a[:, 0], kind="stable"); print("  %-12s n %d: хуже рынка %.0f%% (ход %+.2f%%); сверх фандинга %.0f%% (%+.2f%%, t %.2f, медиана %+.2f%%, половины %+.2f/%+.2f); фандинг %+.2f%%" % (c or "все", len(a), 100*(a[:, 1] > 0).mean(), 100*a[:, 1].mean(), 100*(n > 0).mean(), 100*n.mean(), ct(n, a[:, 0]), 100*np.median(n), 100*n[o[:m]].mean(), 100*n[o[m:]].mean(), 100*a[:, 2].mean()))
