"""Люди Hyperliquid: честная повторяемость (с незакрытыми сделками), линии в минуту входа, терпение в размахах, можно ли идти следом. Кошельки кодами. PREREG_PUPIL.md"""
from two_lib import *
import requests; subprocess.run([sys.executable, "-m", "pip", "install", "-q", "TA-Lib"], check=True); import talib
RID = int(sys.argv[1]); fetch(RID, "ppl_hist", "p"); S = requests.Session(); CO = collections.Counter(); W_ = []; 
for l in gzip.open(glob.glob("p/**/fills.jsonl.gz", recursive=True)[0], "rt"): w, F = json.loads(l); F.sort(key=lambda x: x[1]); W_.append((w, F)); CO.update(x[0] for x in F)
Tend = max(F[-1][1] for _, F in W_)/1e3; K = {}
def can(c):
    for _ in range(4):
        try:
            r = S.post("https://api.hyperliquid.xyz/info", json=dict(type="candleSnapshot", req=dict(coin=c, interval="15m", startTime=int((Tend-36*86400)*1000), endTime=int(Tend*1000)+900000)), timeout=40)
            if r.status_code == 200: return r.json()
            time.sleep(15)
        except Exception: time.sleep(3)
CO = dict(CO.most_common(170)); tc = time.time()
for c in CO:
    d = can(c); time.sleep(4.6)
    if d and len(d) > 300: t0 = int(Tend//900*900-36*86400); n = 36*96+2; a = np.full((4, n), np.nan); [a.__setitem__((slice(None), (x["t"]//1000-t0)//900), (float(x["h"]), float(x["l"]), float(x["c"]), float(x["v"]))) for x in d if 0 <= (x["t"]//1000-t0)//900 < n]; i = np.maximum.accumulate(np.where(np.isfinite(a[2]), np.arange(n), 0)); a = a[:, i]; g = np.argmax(np.isfinite(a[2])); K[c] = (a[2], np.concatenate([np.full(g, np.nan), talib.RSI(a[2][g:], 14)]), a)
print("свечи за %.0f с" % (time.time()-tc)); print("монет со свечами", len(K), "из", len(CO), flush=True); T0 = int(Tend//900*900-36*86400); bar = lambda t: int((t-T0)//900); EP = []
for w, F in W_:
    O = {}
    for c, t, px, sz, d, pnl, sp, cr, lq, fee in F:
        q = sz if d in ("Open Long", "Close Short", "Short > Long", "Buy") or d.startswith("Liquidated") and "Short" in d else -sz; g = O.get(c); t /= 1e3
        if abs(sp) < 1e-12 or (g is None and sp*q < 0 and abs(q) > abs(sp)*1.0001): O[c] = dict(t=t, s=1 if q+sp > 0 else -1, cost=abs(q+sp)*px, q=abs(q+sp), mx=abs(q+sp), e0=px, adl=0, pnl=0., fee=fee, n=1); continue
        if g is None: continue
        g["fee"] += fee; g["n"] += 1; e = g["cost"]/max(g["q"], 1e-18)
        if q*g["s"] > 0: g["adl"] += g["s"]*(px/e-1) < 0; g["cost"] += sz*px; g["q"] += sz; g["mx"] = max(g["mx"], g["q"])
        else:
            g["pnl"] += pnl; k = min(sz, g["q"]); g["cost"] -= k*e; g["q"] -= k
            if g["q"] <= g["mx"]*1e-6: EP.append([w, c, g["t"], t, g["s"], (g["pnl"]-g["fee"])/max(g["mx"]*g["e0"], 1e-9), lq, g["adl"], 1, g["n"]]); O.pop(c)
    for c, g in O.items():                                                                 # незакрытые: по цене сейчас
        if c in K: e = g["cost"]/max(g["q"], 1e-18); EP.append([w, c, g["t"], Tend, g["s"], (g["pnl"]-g["fee"]+g["s"]*g["q"]*(K[c][0][-1]-e))/max(g["mx"]*g["e0"], 1e-9), 0, g["adl"], 0, g["n"]])
by = collections.defaultdict(list); [by[x[0]].append(x) for x in EP]; bot = {w for w, v in by.items() if np.median([x[3]-x[2] for x in v]) < 180 or len(v)/max(1, (max(x[3] for x in v)-min(x[2] for x in v))/86400) > 60}; HU = {w: sorted(v, key=lambda x: x[2]) for w, v in by.items() if w not in bot}; print("людей", len(HU), "похожи на роботов", len(bot), "; эпизодов закрытых", sum(x[8] for v in HU.values() for x in v), "незакрытых", sum(1-x[8] for v in HU.values() for x in v), flush=True)
a = [x[5] for v in HU.values() for x in v if x[8]]; b = [x[5] for v in HU.values() for x in v if not x[8]]; cl = lambda x: np.clip(x, -1, 1); print("закрытые: в плюсе %.0f%%, в среднем %+.2f%%; незакрытые: в плюсе %.0f%%, в среднем %+.2f%%" % (100*np.mean(np.array(a) > 0), 100*cl(a).mean(), 100*np.mean(np.array(b) > 0), 100*cl(b).mean()))
Z = load(("new",))["new"]; d = worlds(Z)[0][:, -1]; WD = {}
for n, x in zip(Z["names"], d): WD[str(n).replace("1000", "k")] = int(wof(np.array([x]))[0]); WD[str(n)] = WD[str(n).replace("1000", "k")]
WD["BTC"] = WD["ETH"] = 0; rg = np.random.default_rng(7)
def rnd(x):
    """та же монета, сторона и срок, случайный вход в те же ±7 суток"""
    if x[1] not in K: return np.nan
    c = K[x[1]][0]; h = max(1, int((x[3]-x[2])//900)); a = bar(x[2]); r = []
    for _ in range(8):
        k = a+rg.integers(-672, 673)
        if 0 <= k < len(c)-h and np.isfinite(c[k]): r.append(x[4]*(c[k+h]/c[k]-1))
    return np.mean(r) if r else np.nan
def rep(f, lab):
    A, B, AR, BR = [], [], [], []
    for w, v in HU.items():
        v = [x for x in v if f(x)]
        if len(v) < 20: continue
        h = len(v)//2; A.append(np.mean(cl([x[5] for x in v[:h]])*1.)); y = v[h:]; B.append(np.mean(cl([x[5] for x in y]))); AR.append(np.nanmean([rnd(x) for x in v[:h][:60]])); BR.append(np.nanmean([rnd(x) for x in y[:60]]))
    if len(A) < 30: print("  ", lab, "мало", len(A)); return
    A, B, AR, BR = map(np.array, (A, B, AR, BR)); co = lambda p, q: np.corrcoef(rankdata(p), rankdata(q))[0, 1]; s = [co(A, rg.permutation(B)) for _ in range(1000)]; t = A >= np.quantile(A, .8); g = np.isfinite(AR) & np.isfinite(BR); E1, E2 = (A-AR)[g], (B-BR)[g]; t2 = E1 >= np.quantile(E1, .8); print("   %-10s людей %d, связь половин %+.2f (случайно 95%%: %.2f); лучшие 20%% потом %+.2f%% (в плюсе %d из %d), худшие %+.2f%%; сверх случайного входа: связь %+.2f, лучшие потом %+.2f%%" % (lab, len(A), co(A, B), np.quantile(s, .95), 100*B[t].mean(), (B[t] > 0).sum(), t.sum(), 100*B[A <= np.quantile(A, .2)].mean(), co(E1, E2), 100*E2[t2].mean()))
print("ПОВТОРЯЮТСЯ ЛИ УДАЧИ, вместе с незакрытыми:"); rep(lambda x: 1, "все"); [rep(lambda x, j=j: WD.get(x[1]) == j, WN[j]) for j in range(3)]; rep(lambda x: x[3]-x[2] > 3600, "дольше часа")
# умелые по прошлому, проверка вперёд: одна дата
for back in (14, 7):
    TC = Tend-back*86400; SK = {}
    for w, v in HU.items():
        p = [x for x in v if x[2] < TC]
        if len(p) < 15: continue
        r = []
        for x in p:
            if x[3] <= TC: r.append(x[5])
            elif x[1] in K: c = K[x[1]][0]; r.append(x[4]*(c[bar(TC)]/max(c[max(bar(x[2]), 0)], 1e-12)-1))
        SK[w] = np.mean(cl(r))*math.sqrt(len(r))/max(np.std(cl(r)), 1e-4)
    ws = sorted(SK, key=SK.get); q = len(ws)//5; print("умелые по делам раньше чем %d суток назад: людей %d" % (back, len(ws)))
    for lab, G in (("лучшие 20%", ws[-q:]), ("середина", ws[2*q:3*q]), ("худшие 20%", ws[:q])):
        own, fol, FE, dl = [], [], [], []
        for w in G:
            for x in HU[w]:
                if x[2] < TC or x[1] not in K: continue
                c, rs, A_ = K[x[1]]; a = bar(x[2]); e = bar(x[3]); own.append((w, x[5])); 
                if e+1 < len(c) and a+1 < e+1 and np.isfinite(c[a+1]): fol.append((w, x[4]*(c[min(e+1, len(c)-1)]/c[a+1]-1)))
                if a > 100 and np.isfinite(rs[a-1]): FE.append((rs[a-1] if x[4] > 0 else 100-rs[a-1], x[4]*(c[a-1]/c[a-17]-1), x[4]*(c[a-1]/c[a-97]-1), x[4], WD.get(x[1], -1), (x[3]-x[2])/3600))
        pw = lambda L: np.array([np.mean(cl([b for a, b in L if a == w])) for w in {a for a, _ in L}]); o, f = pw(own), pw(fol); FE = np.array(FE); print("   %s: сами %+.2f%% на человека (t %.1f, в плюсе %d из %d), на сделку %+.2f%%; идти следом через 15 минут до издержек %+.2f%% на человека, %+.2f%% на сделку (n %d) | RSI в сторону сделки %.0f, ход 4 ч до входа %+.2f%%, сутки %+.2f%%, лонгов %.0f%%, солистов %.0f%%, держат %.1f ч" % (lab, 100*o.mean(), o.mean()/o.std(ddof=1)*math.sqrt(len(o)), (o > 0).sum(), len(o), 100*cl([b for _, b in own]).mean(), 100*f.mean(), 100*cl([b for _, b in fol]).mean(), len(fol), np.median(FE[:, 0]), 100*np.median(FE[:, 1]), 100*np.median(FE[:, 2]), 100*np.mean(FE[:, 3] > 0), 100*np.mean(FE[:, 4] == 2), np.median(FE[:, 5])))
# вид входа: по RSI и ходу до входа, все люди
FE = []
for w, v in HU.items():
    for x in v:
        if x[1] in K:
            c, rs, A_ = K[x[1]]; a = bar(x[2]); 
            if a > 100 and np.isfinite(rs[a-1]): vol = np.nanstd(np.diff(np.log(c[a-97:a])))*math.sqrt(96); FE.append((rs[a-1], c[a-1]/c[a-17]-1, x[4], x[5], rnd(x) if len(FE) % 4 == 0 else np.nan, WD.get(x[1], -1), hash(w), x[7] > 0, vol, x[8], (x[3]-x[2])/3600, x[6]))
FE = np.array(FE, float); print("ВИДЫ ВХОДА (все люди), после их комиссий; t по людям")
for j in (0, 1, 2):
    for lab, g in (("лонг при RSI<30", (FE[:, 2] > 0) & (FE[:, 0] < 30)), ("лонг при RSI>70", (FE[:, 2] > 0) & (FE[:, 0] > 70)), ("лонг при 30–70", (FE[:, 2] > 0) & (FE[:, 0] >= 30) & (FE[:, 0] <= 70)), ("шорт при RSI>70", (FE[:, 2] < 0) & (FE[:, 0] > 70)), ("шорт при RSI<30", (FE[:, 2] < 0) & (FE[:, 0] < 30)), ("шорт при 30–70", (FE[:, 2] < 0) & (FE[:, 0] >= 30) & (FE[:, 0] <= 70)), ("доливали в минусе", FE[:, 7] > 0)):
        g = g & (FE[:, 5] == j); u, iv = np.unique(FE[g, 6], return_inverse=True); m = np.bincount(iv, cl(FE[g, 3]))/np.bincount(iv); print("   %-9s %-18s n %6d, людей %4d: %+.2f%% на сделку, %+.2f%% на человека (t %+.1f); случайный вход %+.2f%%" % (WN[j], lab, g.sum(), len(u), 100*cl(FE[g, 3]).mean(), 100*m.mean(), m.mean()/m.std(ddof=1)*math.sqrt(len(m)), 100*np.nanmean(FE[g, 4])))
# терпение в размахах монеты
g = (FE[:, 9] > 0) & (FE[:, 3] < 0) & np.isfinite(FE[:, 8]) & (FE[:, 8] > 0); x = -FE[g, 3]/FE[g, 8]; print("ТЕРПЕНИЕ: убыток закрытия в суточных размахах монеты 10/25/50/75/90%%: %s; в процентах: %s" % (" ".join("%.2f" % v for v in np.quantile(x, (.1, .25, .5, .75, .9))), " ".join("%.2f" % v for v in np.quantile(-100*FE[g, 3], (.1, .25, .5, .75, .9)))))
pr = lambda v: (lambda P: 1-np.mean([np.var(v[FE[g, 6] == w], ddof=1) for w in P])/np.var(v[np.isin(FE[g, 6], P)]))([w for w, n in collections.Counter(FE[g, 6]).items() if n >= 8]); print("   человек объясняет разброса: в процентах %.0f%%, в размахах %.0f%%, во времени %.0f%%" % (100*pr(np.log(-FE[g, 3]+1e-4)), 100*pr(np.log(x+1e-3)), 100*pr(np.log(FE[g, 10]+.02)))); print("конец")
