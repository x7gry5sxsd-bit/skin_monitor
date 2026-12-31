"""Вселенная монет по прошлому месяцу и модель погоды. Учёба январь–май, проверка июнь–июль и август–октябрь 2026."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]; import pickle, calendar
from lib import *
import net as X, netwx as W, sklearn
from sklearn.ensemble import HistGradientBoostingRegressor as HR
A = X.A; CT = [x for x in get(f"{G}/futures/usdt/contracts") if x["name"].endswith("_USDT")]; TY = {x["name"][:-5]: x.get("contract_type") or "" for x in CT}
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64))
MO = ["202512"]+[f"2026{m:02d}" for m in range(1, 11)]; nx = lambda m: (int(m[:4])+(m[4:] == "12"), int(m[4:])%12+1); T0 = lambda m: ts(int(m[:4]), int(m[4:]), 1); T1 = lambda m: ts(*nx(m), 1)
tail = json.load(open("step2/delist_events.json")) if os.path.exists("step2/delist_events.json") else []; gone = sorted({c for e in tail for c in e["coins"]}-set(TY)); print("сняты с тех пор и тоже в списке:", len(gone)); names = sorted(TY)+gone
ks = ("p60", "p1440", "W0")
def one(a):
    c, m = a; b = get(f"{A}/candlesticks_1m/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
    if not b: return None
    O = W.candles([b], T0(m), T1(m))
    if O is None: return None
    qm = QM.get(c, 0); live = (O[:, 4] > 0).mean(); return c, m, O, live
QM = {x["name"][:-5]: float(x.get("quanto_multiplier") or 0) for x in CT}
def spread(c, m):
    r = []
    for d, h in ((11, 3), (18, 14), (25, 20)):
        b = get(f"{A}/orderbooks/{m}/{c}_USDT-{m}{d:02d}{h:02d}.csv.gz", raw=True, tries=2)
        if not b or len(b) < 3000: continue
        try: g = X.day_book([gzip.decompress(b)]+[None]*23, T0(m)+(d-1)*86400+h*3600)
        except Exception: continue
        if g is None: continue
        v = g["BB"][:36000] >= 0
        if v.sum() < 3000: continue
        mid = (g["BB"][:36000]+g["BA"][:36000])/2+g["lo"]; r.append((float(np.median((1e4*(g["BA"]-g["BB"])[:36000]/mid)[v])), float(1e4/np.median(mid[v]))))
    return [round(float(np.median([q[i] for q in r])), 2) for i in (0, 1)] if r else None
U = {}; XS = {"учёба": [], "июнь–июль": [], "закрытое": []}; rg = np.random.default_rng(3)
for m in MO:
    B = one(("BTC", m)); BR = W.base(B[2]); C = [x for x in pmap(one, [(c, m) for c in names], 32) if x]; y, mm = nx(m); nm = f"{y}{mm:02d}"; q = []
    for c, _, O, live in C: tr = c in TY and TY[c] != ""; vol = float((O[:, 4]*O[:, 3]).sum()*QM.get(c, 0)/((T1(m)-T0(m))/86400))/1e6; q.append((c, vol, live, tr))
    cand = [z for z in q if z[1] >= .3 or (z[0] in gone and z[2] > .5)]; sp = pmap(lambda z: spread(z[0], m), cand, 16); U[nm] = sorted([dict(c=z[0], оборот=round(z[1], 3), живых=round(z[2], 2), трад=z[3], спред=s[0], шаг=s[1]) for z, s in zip(cand, sp) if s], key=lambda d: -d["оборот"]); w = [d for d in U[nm] if d["спред"] >= 4]; print(nm, "контрактов", len(C), "с оборотом", len(cand), "спред ≥ 4 б.п.:", len(w), "из них акции/металлы", sum(d["трад"] for d in w), "пример", [(d["c"], d["оборот"], d["спред"], d["шаг"]) for d in w[:12]], flush=True)
    if m != "202512":
        per = "учёба" if m <= "202605" else "июнь–июль" if m <= "202607" else "закрытое"; ok = {d["c"] for d in U[nm] if d["спред"] >= 3}; pk = [x for x in C if x[0] in ok]
        for c, _, O, live in pk:
            i = np.sort(rg.choice(np.arange(1500, len(O)-6), 700, replace=False)); R = W.base(O); t = T0(m)+60*(i+1); XS[per].append((W.feats({k: v[i] for k, v in R.items()}, {k: BR[k][i] for k in BR}, t, c in TY and TY[c] != ""), W.target(O)[i], R["W0"][i], t))
    json.dump(U, open("step2/out/net_wx/universe.json", "w"), ensure_ascii=False)
Z = {k: [np.concatenate(v) for v in zip(*x)] for k, x in XS.items()}; a = Z["учёба"]; lg = lambda v: np.log(v+1); mod = HR(max_iter=300, learning_rate=.05, max_leaf_nodes=31, min_samples_leaf=400, l2_regularization=5, random_state=1).fit(a[0], lg(a[1]))
for k, z in Z.items():
    y = lg(z[1]); p = mod.predict(z[0]); b = lg(z[2]); g = z[3]//86400; e0, e5, e1 = (y-b-np.mean(y-b))**2, (y-lg(np.expm1(z[0][:, 20]))-np.mean(y-z[0][:, 20]))**2, (y-p)**2; print(f"{k}: n {len(y)}, ошибка против «как за сутки» меньше на {100*(1-e1.mean()/e0.mean()):.0f}% (t {ct(e0-e1, g):.0f}), против последних 5 минут на {100*(1-e1.mean()/e5.mean()):.0f}%, связь {np.corrcoef(y, p)[0,1]:.3f} против {np.corrcoef(y, b)[0,1]:.3f}")
    q = np.quantile(p, np.linspace(0, 1, 11)); print("   десятки прогноза: обещала → вышло (б.п., середина)", [(round(float(np.expm1(np.median(p[(p >= q[i]) & (p <= q[i+1])]))), 1), round(float(np.median(z[1][(p >= q[i]) & (p <= q[i+1])])), 1), round(float(np.quantile(z[1][(p >= q[i]) & (p <= q[i+1])], .99)), 0)) for i in range(10)])
pickle.dump(dict(mod=mod, NM=W.NM, sk=sklearn.__version__), open("step2/out/net_wx/wx.pkl", "wb"))
