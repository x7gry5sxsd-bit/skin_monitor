"""Взлёт по секундам: фьючерс и спот Binance, Gate, ОИ, стакан. rise_tick.py i n. Правила — PREREG_RISE.md, разделы 3 и 4."""
from lib import *
import pandas as pd
i_, n_ = int(sys.argv[1]), int(sys.argv[2]); V = "https://data.binance.vision/data"; GA = "https://download.gatedata.org/futures_usdt/trades"
def evs():
    E = []
    for a in ("old", "new"): E += [x for x in json.load(gzip.open(f"step2/out/rev_{a}/ev.json.gz")) if x["b"] is not None and x["r1"] >= math.log(1.06)]
    o = []
    for lab, f in (("А без покупателей, +9%", lambda x: x["b"] <= 0 and x["r1"] >= math.log(1.09) and x["L"] == "5"), ("Б с покупателями, +9%", lambda x: x["b"] > 0 and x["r1"] >= math.log(1.09) and x["L"] == "5"), ("В без покупателей, 6–9%", lambda x: x["b"] <= 0 and x["r1"] < math.log(1.09) and x["L"] == "5"), ("Г мелкие без покупателей, +9%", lambda x: x["b"] <= 0 and x["r1"] >= math.log(1.09) and x["L"] == "1")):
        L = {}; k = []
        for x in sorted((x for x in E if f(x)), key=lambda x: x["h"]):
            if x["h"]-L.get(x["c"], -99) >= 24: L[x["c"]] = x["h"]; k.append((lab, x["c"], x["h"]))
        r = np.random.default_rng(7); k = k if len(k) <= 620 else [k[j] for j in sorted(r.choice(len(k), 620, replace=False))]; o += k
    return o
def zf(u, **k):
    b = get(u, raw=True, tries=4)
    if not b: return None
    f = zipfile.ZipFile(io.BytesIO(b)); return f.open(f.namelist()[0])
def agg(kind, s, d):
    f = zf(f"{V}/{kind}/daily/aggTrades/{s}/{s}-aggTrades-{d}.zip")
    if f is None: return None
    x = pd.read_csv(f, header=None, usecols=[1, 2, 5, 6], low_memory=False)
    if not str(x.iloc[0, 0]).replace(".", "").replace("e-", "").isdigit(): x = x.iloc[1:]
    t = x[5].astype(np.int64).values; t = t/1e6 if t[0] > 1e14 else t/1e3; return t, x[1].astype(float).values, x[2].astype(float).values, ~x[6].astype(str).str.lower().eq("true").values
def cut(a, h0, h1): 
    if a is None: return None
    k = (a[0] >= h0) & (a[0] < h1); return tuple(z[k] for z in a) if k.sum() > 30 else None
def grid(a, h0, n):
    """цена каждой секунды, покупки и продажи по рынку в деньгах"""
    s = (a[0]-h0).astype(int); p = np.full(n, np.nan); p[s] = a[1]; m = np.isfinite(p); ix = np.where(m, np.arange(n), 0); np.maximum.accumulate(ix, out=ix); p = p[ix]; p[~np.isfinite(p)] = a[1][0]; v = a[1]*a[2]; return np.log(p), np.bincount(s, v*a[3], n), np.bincount(s, v*~a[3], n)
def lead(x, y):
    """ходы за 1 с: на сколько секунд x раньше y (плюс — x ведёт), и перевес связи «x раньше» над «y раньше»"""
    dx, dy = np.diff(x), np.diff(y); 
    if dx.std() == 0 or dy.std() == 0: return None, None
    c = {}
    for k in range(-10, 11): a, b = (dx[:len(dx)-k], dy[k:]) if k >= 0 else (dx[-k:], dy[:len(dy)+k]); c[k] = float(np.corrcoef(a, b)[0, 1])
    return max(c, key=c.get), round(sum(c[k]-c[-k] for k in range(1, 6)), 3)
def share(b, s): return None if b.sum()+s.sum() <= 0 else round(float(b.sum()/(b.sum()+s.sum())-.5), 4)
def one(e):
    lab, c, h = e; h0 = h*3600; d = day(h0); s = c+"USDT"; o = dict(кто=lab, c=c, h=h); A = agg("futures/um", s, d); f = cut(A, h0, h0+3600)
    if f is None: return None
    p, b, q = grid(f, h0, 3600); top = int(p.argmax()); lo = int(p[:top+1].argmin()); o.update(ход=p[-1]-p[0], верх=top/60, низ=lo/60, нога=p[top]-p[lo], откат=p[-1]-p[top], b=share(b, q), b_нога=share(b[lo:top+1], q[lo:top+1]), b_после=share(b[top:], q[top:]) if top < 3570 else None, об_нога=float((b+q)[lo:top+1].sum()/(b+q).sum()))
    P = p[::5]; B = np.add.reduceat(b, np.arange(0, 3600, 5)); Q = np.add.reduceat(q, np.arange(0, 3600, 5)); r = np.diff(np.concatenate([[p[0]], p[4::5]])); k = np.arange(720); L = (k*5 >= lo) & (k*5 <= top); D = B-Q; tot = r[L].sum()
    if tot > 0: o.update(рост_когда_продают=float(r[L & (D < 0)].sum()/tot), время_когда_продают=float((D[L] < 0).mean()))
    sz = f[1]*f[2]; bu = f[3]; o.update(сделок=len(sz), ср_покупка=float(sz[bu].mean()) if bu.any() else None, ср_продажа=float(sz[~bu].mean()) if (~bu).any() else None, мед_покупка=float(np.median(sz[bu])) if bu.any() else None, мед_продажа=float(np.median(sz[~bu])) if (~bu).any() else None, доля_покупок_штук=float(bu.mean())); w = np.quantile(sz, .99); o["крупные_b"] = share(sz*bu*(sz >= w), sz*~bu*(sz >= w)); o["мелкие_b"] = share(sz*bu*(sz <= np.median(sz)), sz*~bu*(sz <= np.median(sz)))
    u, n = np.unique(np.round(f[2], 8), return_counts=True); o["робот_размер"] = float(n.max()/len(sz)); pre = cut(A, h0-10800, h0); o["b_до"] = share(pre[1]*pre[2]*pre[3], pre[1]*pre[2]*~pre[3]) if pre else None
    aft = cut(A, h0+3600, h0+5400); o["b_30м_после"] = share(aft[1]*aft[2]*aft[3], aft[1]*aft[2]*~aft[3]) if aft else None
    sp = cut(agg("spot", s, d), h0, h0+3600); o["об"] = float(sz.sum())
    if sp:
        p2, b2, q2 = grid(sp, h0, 3600); l, a = lead(p2, p); o.update(спот_b=share(b2, q2), спот_b_нога=share(b2[lo:top+1], q2[lo:top+1]), спот_об=float((sp[1]*sp[2]).sum()), спот_раньше=l, спот_перевес=a, базис_нога=float((p-p2)[lo:top+1].mean()), базис_начало=float((p-p2)[:60].mean()), базис_конец=float((p-p2)[-60:].mean()), спот_верх=int(p2.argmax())/60)
    if h0 >= ts(2025, 1, 1):
        m = d[:4]+d[5:7]; g0 = c if get(f"{G}/futures/usdt/contracts/{c}_USDT") else c.replace("1000000", "").replace("1000", "").replace("1M", ""); g = get(f"{GA}/{m}/{g0}_USDT-{m}.csv.gz", raw=True, tries=2)
        if g:
            x = pd.read_csv(io.BytesIO(gzip.decompress(g)), header=None); t = x[0].astype(float).values; t = t/1e3 if t[0] > 1e11 else t; col = 3 if x.shape[1] > 3 else 2; ga = cut((t, x[2].astype(float).values, np.abs(x[col].astype(float).values), x[col].astype(float).values > 0), h0, h0+3600)
            if ga:
                p3, b3, q3 = grid(ga, h0, 3600); l, a = lead(p3, p); o.update(gate_b=share(b3, q3), gate_b_нога=share(b3[lo:top+1], q3[lo:top+1]), gate_раньше=l, gate_перевес=a, gate_верх=int(p3.argmax())/60, gate_сделок=len(ga[0]), gate_к_binance=float((p3-p)[lo:top+1].mean()))
                if sp: l, a = lead(p2, p3); o.update(спот_gate_раньше=l, спот_gate_перевес=a)
    z = zf(f"{V}/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip")
    if z is not None:
        x = pd.read_csv(z); t = pd.to_datetime(x["create_time"]).astype("datetime64[s]").astype(np.int64).values; v = x["sum_open_interest"].astype(float).values; at = lambda u: float(v[np.abs(t-u).argmin()]) if np.abs(t-u).min() <= 400 else None; a0, a1, a2, a3 = at(h0), at(h0+lo), at(h0+top), at(h0+3600)
        if all((a0, a1, a2, a3)): o.update(ои_час=a3/a0-1, ои_нога=a2/a1-1, ои_после=a3/a2-1)
    z = zf(f"{V}/futures/um/daily/bookDepth/{s}/{s}-bookDepth-{d}.zip")
    if z is not None:
        x = pd.read_csv(z); t = pd.to_datetime(x["timestamp"]).astype("datetime64[s]").astype(np.int64).values; x["t"] = t; w = x.pivot_table(index="t", columns="percentage", values="notional"); T = w.index.values; cs = {k: w[k].values for k in w.columns}; bid = next((cs[k] for k in (-1, -1.0) if k in cs), None); ask = next((cs[k] for k in (1, 1.0) if k in cs), None); b5, a5 = cs.get(-5), cs.get(5)
        if bid is not None and ask is not None:
            md = lambda v, u0, u1: float(np.nanmedian(v[(T >= u0) & (T < u1)])) if ((T >= u0) & (T < u1)).any() else None; pr = (h0-10800, h0); lg_ = (h0+lo, h0+max(top, lo+60)); en = (h0+3000, h0+3600)
            for nm_, (u0, u1) in (("до", pr), ("нога", lg_), ("конец", en)): o.update({f"снизу1_{nm_}": md(bid, u0, u1), f"сверху1_{nm_}": md(ask, u0, u1), f"снизу5_{nm_}": md(b5, u0, u1) if b5 is not None else None, f"сверху5_{nm_}": md(a5, u0, u1) if a5 is not None else None})
    o["мин"] = [round(float(x), 4) for x in p[59::60]-p[0]]; o["мин_b"] = [share(b[k*60:k*60+60], q[k*60:k*60+60]) for k in range(60)]
    return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in o.items()}
if __name__ == "__main__":
    E = evs(); print("всего", len(E), collections.Counter(x[0] for x in E), flush=True); R = []; t = time.time()
    for k, r in enumerate(pmap(one, E[i_::n_], 3)):
        if r: R.append(r)
    print("готово", len(R), round(time.time()-t)); os.makedirs("step2/out/rtick", exist_ok=True); json.dump(R, gzip.open(f"step2/out/rtick/p{i_}.json.gz", "wt"), ensure_ascii=False)
