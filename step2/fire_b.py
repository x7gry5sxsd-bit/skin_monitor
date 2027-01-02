"""Костёр, шаг 1: горит — вверх? погас — вниз? Две половины, два мира. Аргументы: early|late запуск_Кореи запуск_мира. PREREG_FIRE.md"""
import sys; part, RK, RW = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
from fire_lib import *
G, kc, ix = grid(RK, RW); T = lambda t: G["T0"]+(t+1)*900; N = G["W"].shape[2]; MOM = ("загорелся", "горит 2ч", "горит 4ч", "растёт", "падает, горит", "погас"); HZ = (("1 ч", 4), ("4 ч", 16), ("24 ч", 96)); OUT = {}
LS = G["LS"].astype(float); rg = np.random.default_rng(7)
def crowd(i, t):
    h = (t+1)//4-1; v = LS[G["bix"][i], max(0, h-168):h+1]; v = v[np.isfinite(v)]; return float(v[-1] >= np.median(v)) if len(v) > 48 else np.nan
def share(s, i, t): k = float(G[s]["V4"][i, t]/G[s]["fx"][t]); return k/max(k+float(G["Q"][G["bix"][i], (t+1)//4-1]), 1.)
for s in ("upbit", "bithumb"):
    EV, base = fires(G, s); EV = [e for e in EV if kc[e[0]] != "AVNT" and e[1]+200 < N]; y = collections.Counter(DAY(T(t))[:4] for _, t in EV); print("\n########", s, "костров", len(EV), dict(y), "монет", len({i for i, _ in EV}), "| на Binance по умершим там фьючерсам:", sum(not np.isfinite(G["W"][i, 2, -2000:]).any() for i, _ in EV))
    EV = [e for e in EV if (T(e[1]) < CUT-2*86400 if part == "early" else T(e[1]) >= CUT)]; R = []
    for i, t in EV:
        v = life(G, s, i, t, base); m = moments(v); k1, w1 = float(G[s]["k1"][i, t]), float(G[s]["w1"][i, t]); R.append(dict(i=i, t=t, w="одна Корея" if k1-w1 >= .02 else "весь мир", k1=k1, w1=w1, v=v, m=m, mult=float(v[0]), pr=float(G[s]["pr"][i, t]), cr=crowd(i, t)))
    for w in ("одна Корея", "весь мир"): q = [e for e in R if e["w"] == w]; print("  %s: %d костров; за час Корея %+.1f%%, мир %+.1f%%, оборот ×%.0f, переплата %+.1f%%; горел 2 часа подряд %.0f из 100, 4 часа %.0f; погас через %.1f ч (медиана)" % (w, len(q), *(100*np.median([e[k] for e in q]) for k in ("k1", "w1")), np.median([e["mult"] for e in q]), 100*np.nanmedian([e["pr"] for e in q]), 100*np.mean([e["m"]["горит 2ч"] >= 0 for e in q]), 100*np.mean([e["m"]["горит 4ч"] >= 0 for e in q]), np.median([e["m"]["погас"] for e in q if e["m"]["погас"] >= 0])/4))
    def cell(q, mo, H, side): L = [(e, e["t"]+e["m"][mo]) for e in q if e["m"][mo] >= 0]; return np.array([hold(G, e["i"], a, a+H, side) for e, a in L]), np.array([T(a) for e, a in L]), L
    print("\n  ДЕНЬГИ после 0,4% и фандинга. Л — лонг, Ш — шорт"); TAB = []
    for w in ("одна Корея", "весь мир"):
        q = [e for e in R if e["w"] == w]
        for mo in MOM:
            for hn, H in HZ:
                xl, t_, L = cell(q, mo, H, 1); xs, _, _ = cell(q, mo, H, -1); ex = np.array([a+COST-mkt(G, e["t"]+e["m"][mo], 1) for a, (e, _) in zip(xl, L)]) if H == 96 else None; ml, tl = tt(xl, t_); ms, ts_ = tt(xs, t_); TAB.append((s, w, mo, hn, len(xl), ml, tl, ms, ts_)); print("  %-10s %-14s %-4s n %4d | Л %+6.2f%% (t %+.1f) | Ш %+6.2f%% (t %+.1f)%s" % (w, mo, hn, np.isfinite(xl).sum(), 100*ml, tl, 100*ms, ts_, " | сверх рынка %+.2f%% (t %+.1f)" % (100*tt(ex, t_)[0], tt(ex, t_)[1]) if ex is not None else ""))
    RULES = {}
    for w in ("одна Корея", "весь мир"):
        q = [e for e in R if e["w"] == w]; A = [(e, e["t"], e["t"]+(e["m"]["погас"] if e["m"]["погас"] >= 0 else 96)) for e in q]; RULES["Л пока горит · "+w] = [(e["i"], a, b, hold(G, e["i"], a, b, 1)) for e, a, b in A]
        B = [(e, e["t"]+e["m"]["погас"]) for e in q if e["m"]["погас"] >= 0]; r = [(e["i"], a, *barrier(G, e["i"], a, -1, .12, .30)) for e, a in B]; RULES["Ш погас 12/30 · "+w] = [(i, a, a+k, x) for i, a, x, k, _ in r]; print("   чем кончается шорт «погас», %s:" % w, collections.Counter(c for *_, c in r))
        r0 = [(e["i"], e["t"], *barrier(G, e["i"], e["t"], -1, .12, .30)) for e in q]; print("   для сравнения шорт сразу 12/30, %s: %s" % (w, line("", [x[2] for x in r0], [T(x[1]) for x in r0])))
    print("\n  ПРАВИЛА")
    HIT = collections.defaultdict(list); [HIT[i].append(t) for i, t in fires(G, s)[0]]
    def rnd(tr, side, kind, D=300):
        o = np.zeros(D); c = np.zeros(D)
        for i, a, b, x in tr:
            if not np.isfinite(x): continue
            d = rg.integers(-45, 46, D*3)*96+a; d = d[(d > 1000) & (d < N-200)]; h = np.array(HIT[i]); d = d[np.abs(d[:, None]-h[None]).min(1) > 96][:D]
            for j, u in enumerate(d):
                v = hold(G, i, u, u+b-a, side) if kind == "h" else barrier(G, i, u, side, .12, .30)[0]
                if np.isfinite(v): o[j] += v; c[j] += 1
        return o/np.maximum(c, 1)
    for nm, tr in RULES.items():
        x = np.array([q[3] for q in tr]); t_ = np.array([T(q[1]) for q in tr]); d = rnd(tr, 1 if nm[0] == "Л" else -1, "h" if nm[0] == "Л" else "b"); m_ = np.nanmean(x); print("  %-32s %s | случайные моменты %+.2f%%, лучше %.0f из 100" % (nm, line(nm, x, t_), 100*d.mean(), 100*(d < m_).mean())); mk = np.array([mkt(G, q[1]) for q in tr])
        print("      рынок за эти сутки: " + "; ".join("%s n %d %+.2f%% (t %+.1f)" % (a, g.sum(), 100*np.nanmean(x[g]) if g.any() else 0, tt(x[g], t_[g])[1]) for a, g in (("≤−3%", mk <= -.03), ("−3…0", (mk > -.03) & (mk <= 0)), ("0…+3", (mk > 0) & (mk < .03)), ("≥+3%", mk >= .03)))); M = collections.defaultdict(list); [M[DAY(a)[:7]].append(b) for a, b in zip(t_, x) if np.isfinite(b)]; print("      по месяцам:", " ".join("%s:%+.1f(%d)" % (k[2:], 100*np.mean(v), len(v)) for k, v in sorted(M.items()))); OUT[s+"|"+nm] = dict(n=len(x), m=float(m_), t=float(tt(x, t_)[1]))
    print("\n  ПРИБОРЫ: сутки после момента, лонг до издержек сверх рынка не считаю — деньги лонга")
    for w in ("одна Корея", "весь мир"):
        for mo in MOM:
            q = [e for e in R if e["w"] == w and e["m"][mo] >= 0]
            if len(q) < 40: continue
            x = np.array([hold(G, e["i"], e["t"]+e["m"][mo], e["t"]+e["m"][mo]+96, 1) for e in q]); t_ = np.array([T(e["t"]) for e in q]); pr = np.array([float(G[s]["pr"][e["i"], e["t"]+e["m"][mo]]) for e in q]); cr = np.array([crowd(e["i"], e["t"]+e["m"][mo]) for e in q]); mu = np.array([e["mult"] for e in q]); sh = np.array([share(s, e["i"], e["t"]+e["m"][mo]) for e in q]); f = lambda g: "%+.2f%% (%d, t %+.1f)" % (100*np.nanmean(x[g]), g.sum(), tt(x[g], t_[g])[1]) if g.sum() > 9 else "мало"
            print("  %-10s %-14s переплата ≥1%%: %s, ниже: %s | толпа выше обычного: %s, ниже: %s | оборот ×20+: %s, меньше: %s | денег Кореи ≥ половины: %s, меньше: %s" % (w, mo, f(pr >= .01), f(pr < .01), f(cr == 1), f(cr == 0), f(mu >= 20), f(mu < 20), f(sh >= .5), f(sh < .5)))
    OUT[s+"|таблица"] = TAB
os.makedirs("step2/out/fire_b", exist_ok=True); json.dump(OUT, open(f"step2/out/fire_b/{part}.json", "w"), ensure_ascii=False, default=float)
