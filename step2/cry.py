"""Крик хора: одна сделка на эпизод. PREREG_PUPIL.md, раздел 8. Аргументы: номер прогона m15, test|y20"""
import sys; RID = int(sys.argv[1]); MODE = sys.argv[2]
from two_lib import *
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "TA-Lib"], check=True); import talib; from multiprocessing import Pool
fetch(RID, "scan-*", "m15"); YY = (2020, 2021) if MODE == "y20" else YS; HO = (4, 12, 24, 48, 72); PER = (14, 21, 28); SH = (.3, .5, .7); BK = WN+("биткоин",); VAR = ("первый крик", "конец крика", "второй крик")
if MODE == "y20": fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "data"); z = np.load(glob.glob("data/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); z["ok"] &= ~np.array([n in STB for n in z["names"]])[:, None]; ZZ = {"y20": z}
else: ZZ = load()
def rsi(a): 
    c = a; g = np.where(np.isfinite(c))[0]; o = np.full((3, len(c)), np.nan, np.float32); f = np.full(len(c), np.nan)
    if len(g) < 500: return o, f
    a0, b = g[0], g[-1]+1; x = c[a0:b].astype(float); k = np.maximum.accumulate(np.where(np.isfinite(x), np.arange(len(x)), 0)); x = x[k]; f[a0:b] = x; f[b:] = x[-1]
    for i, n in enumerate(PER): o[i, a0:b] = talib.RSI(x, n)
    return o, f
P = collections.defaultdict(list); TT = []
for Y in YY:
    m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); nm = [str(x) for x in m["names"]]; X = m["X"][2]; T0 = int(m["T0"]); z = next(z for z in ZZ.values() if z["T0"] <= T0+86400*40 and T0+86400*300 < z["T0"]+z["ok"].shape[1]*3600); ix = {n: i for i, n in enumerate(z["names"])}; iz = np.array([ix[n] for n in nm]); D = worlds(z)[0]; n = X.shape[1]; hz = (T0-z["T0"])//3600; NZ = z["ok"].shape[1]
    with Pool(4) as p: Q = p.map(rsi, list(X), 8)
    R = np.stack([q[0] for q in Q]).transpose(1, 0, 2); C = np.log(np.stack([q[1] for q in Q])); h = np.minimum(hz+(np.arange(n)+1)//4-1, NZ-1); u, iv = np.unique(h, return_inverse=True); W = np.full((len(nm), len(u)), -1, np.int8)
    for a, t in enumerate(u):
        if t >= 740: W[:, a] = np.where(z["ok"][iz, t], wof(at(D, t))[iz], -1)
    W = W[:, iv]; live = h < NZ-1; cf = z["cf"][iz].astype(float)
    for s, f in (("dn", lambda r: r < 30), ("up", lambda r: r > 70)):
        for i, per in enumerate(PER):
            g = (W == 0) & np.isfinite(R[i]); k = g.sum(0); P["br", s, per].append(np.where(k >= 5, (f(R[i]) & g).sum(0)/np.maximum(k, 1), np.nan)); bt = R[i][nm.index("BTC")]; P["bt", s, per].append(np.where(np.isfinite(bt), f(bt)*1., np.nan))
    r4 = C-np.concatenate([np.full((len(nm), 16), np.nan), C[:, :-16]], 1); mk = np.nanmean(np.where(W >= 0, r4, np.nan), 0); P["mk", "dn"].append(mk); P["mk", "up"].append(-mk)
    for H_ in HO:
        q = H_*4; e = np.full((len(nm), n), np.nan); e[:, :n-1-q] = np.expm1(C[:, 1+q:]-C[:, 1:n-q]); F = np.full_like(e, 0); h1 = np.minimum(h+H_, NZ-1); F = cf[:, h1]-cf[:, h]
        for b in range(4): v = np.where(W == b, e, np.nan) if b < 3 else e[[nm.index("BTC")]]; w = np.where(W == b, F, np.nan) if b < 3 else F[[nm.index("BTC")]]; c_ = np.isfinite(v).sum(0); P["r", b, H_].append(np.where((c_ >= (5 if b < 3 else 1)) & live, np.nanmean(v, 0), np.nan)); P["f", b, H_].append(np.nanmean(w, 0))
    TT.append(T0+900*np.arange(n)); print(Y, "монет", len(nm), flush=True)
P = {k: np.concatenate(v) for k, v in P.items()}; TT = np.concatenate(TT); N = len(TT); YR = np.array([time.gmtime(t).tm_year for t in TT[::96]]).repeat(96)[:N]
@njit
def epi(br, th, hold, var):
    """моменты входа: 0 первый крик, 1 конец крика, 2 второй крик за 12 часов; пока держим — новых нет"""
    o = []; free = 0; on = False; last = -10**9
    for t in range(1, len(br)):
        x = br[t]
        if not np.isfinite(x): continue
        st = x >= th
        if st and not on:
            if t >= free and ((var == 0) or (var == 2 and t-last <= 48)): o.append(t); free = t+hold
            on = True
        elif not st and on:
            if var == 1 and t >= free: o.append(t); free = t+hold
            on = False; last = t
    return np.array(o, np.int64)
def ev(br, th, H_, b, var, sd): k = epi(br, th, H_*4, var); x = sd*(P["r", b, H_][k]-P["f", b, H_][k])-.004; g = np.isfinite(x); return k[g], x[g]
def tt(x): return x.mean()/max(x.std(ddof=1), 1e-9)*math.sqrt(len(x)) if len(x) > 9 else 0.
def rep(k, x, lab):
    if len(x) < 5: print("  %-60s мало" % lab); return
    o = [("%+.2f(%d)" % (100*x[YR[k] == y].mean(), (YR[k] == y).sum()) if (YR[k] == y).any() else "—") for y in YY]; mo = collections.defaultdict(float); [mo.__setitem__(time.strftime("%Y-%m", time.gmtime(TT[a])), mo[time.strftime("%Y-%m", time.gmtime(TT[a]))]+v) for a, v in zip(k, x)]; c = np.cumsum(x); dd = (c-np.maximum.accumulate(np.maximum(c, 0))).min(); wm = min(mo, key=mo.get); print("  %-60s %+.2f%% (t %+.1f) n %d, плюс %d%% | %s | без лучшей %+.2f, в месяц %.1f, худшая %+.1f%%, худший месяц %s %+.1f%%, просадка %+.0f%%, сумма %+.0f%%" % (lab, 100*x.mean(), tt(x), len(x), 100*(x > 0).mean(), " ".join(o), 100*(x.sum()-x.max())/(len(x)-1), len(x)/(N/96/30.4), 100*x.min(), wm, 100*mo[wm], 100*dd, 100*x.sum()))
print("\nГЛАВНОЕ ПРАВИЛО, после 0,4% и фандинга:"); M_ = ev(P["br", "dn", 14], .5, 24, 1, 0, 1); rep(*M_, "хор кричит (RSI 14, 50%) → подпевают, 24 ч")
al = P["r", 1, 24]-P["f", 1, 24]; print("  держать ту же корзину всегда: %+.2f%% за сутки; за всё время биткоин: %+.0f%%" % (100*np.nanmean(al), 100*np.expm1(np.nansum(P["r", 3, 24][::96]))))
print("  по годам держать всегда, % за сутки:", " ".join("%+.2f" % (100*np.nanmean(al[YR == y])) for y in YY)); print("СОСЕДИ:")
for per in PER: rep(*ev(P["br", "dn", per], .5, 24, 1, 0, 1), f"RSI {per}")
for th in SH: rep(*ev(P["br", "dn", 14], th, 24, 1, 0, 1), f"доля {int(100*th)}%")
for H_ in HO: rep(*ev(P["br", "dn", 14], .5, H_, 1, 0, 1), f"держать {H_} ч")
for b in range(4): rep(*ev(P["br", "dn", 14], .5, 24, b, 0, 1), f"корзина {BK[b]}")
for v in range(3): rep(*ev(P["br", "dn", 14], .5, 24, 1, v, 1), VAR[v])
for b in range(4): rep(*ev(P["br", "up", 14], .5, 24, b, 0, -1), f"зеркало: хор в восторге → продажа, {BK[b]}"); rep(*ev(P["br", "up", 14], .5, 24, b, 0, 1), f"хор в восторге → покупка по ходу, {BK[b]}")
rep(*ev(P["br", "dn", 14], .5, 24, 1, 0, -1), "обратная стрелка"); print("СОПЕРНИКИ:"); rep(*ev(P["bt", "dn", 14], .5, 24, 1, 0, 1), "RSI одного биткоина ниже 30"); [rep(*ev(-P["mk", "dn"], q, 24, 1, 0, 1), f"рынок упал на {int(100*q)}% за 4 часа") for q in (.03, .05)]
if MODE != "y20":
    from itertools import product; GR = [(s, sd, per, th, H_, b, v) for s, sd in (("dn", 1), ("up", -1)) for per, th, H_, b, v in product(PER, SH, HO, range(4), range(3))]; V = {(H_, b): P["r", b, H_]-P["f", b, H_] for H_ in HO for b in range(4)}
    def grid(sh):
        o = []; BR = {(s, per): np.roll(P["br", s, per], sh) for s in ("dn", "up") for per in PER}; EC = {}
        for s, sd, per, th, H_, b, v in GR:
            q = (s, per, th, H_, v)
            if q not in EC: EC[q] = epi(BR[s, per], th, H_*4, v)
            k = EC[q]; x = sd*V[H_, b][k]-.004; g = np.isfinite(x); x = x[g]
            if len(x) < 30: o.append((0, 0, False)); continue
            y = YR[k[g]]; o.append((tt(x), x.mean(), all((y == a).any() and x[y == a].mean() > 0 for a in YY)))
        return o
    G0 = grid(0); t = np.array([g[0] for g in G0]); print("\nПЕРЕБОР: проверок", len(GR), "; t≥3:", (t >= 3).sum(), "; плюс во все пять лет:", sum(g[2] for g in G0), "; лучшее t %.1f" % t.max()); [print("  %s RSI %d доля %d%% держать %d ч, %s, %s: t %+.1f, %+.2f%% %s" % ("покупка" if g[1] > 0 else "продажа", g[2], 100*g[3], g[4], BK[g[5]], VAR[g[6]], G0[i][0], 100*G0[i][1], "все годы" if G0[i][2] else "")) for i in np.argsort(-t)[:14] for g in [GR[i]]]
    rg = np.random.default_rng(3); sh = rg.integers(2880, N-2880, 300)
    with Pool(4) as p: S = p.map(grid, [int(x) for x in sh], 5)
    mx = np.array([max(a[0] for a in s) for s in S]); im = GR.index(("dn", 1, 14, .5, 24, 1, 0)); mt = np.array([s[im][0] for s in S]); al_ = np.array([sum(a[2] for a in s) for s in S]); t3 = np.array([sum(a[0] >= 3 for a in s) for s in S]); print("ПУСТЫШКА, 300 сдвигов: лучшее t медиана %.1f, 95%% %.1f; доля сдвигов, где лучшее не хуже настоящего: %.1f%%; главное правило: доля не хуже %.1f%%; «плюс все годы» в среднем %.0f, t≥3 в среднем %.1f" % (np.median(mx), np.quantile(mx, .95), 100*np.mean(mx >= t.max()), 100*np.mean(mt >= G0[im][0]), al_.mean(), t3.mean()))
os.makedirs("give", exist_ok=True); json.dump([[int(TT[a]), float(v)] for a, v in zip(*M_)], open(f"give/cry_{MODE}.json", "w")); print("конец")
