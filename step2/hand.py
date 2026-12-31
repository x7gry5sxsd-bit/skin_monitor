"""Почерк роботов в сделках Gate. hand.py i n. Правила — PREREG_HAND.md."""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import pandas as pd; sys.path = _p                     # step2/six.py заслоняет пакет six
from lib import *
import zlib
A = "https://download.gatedata.org/futures_usdt/trades"; FEE = .001; HZ = (60, 300, 600, 900); MONTHS = ("202607", "202609")
opened = lambda c: zlib.crc32(c.encode()) % 2 == 0
def orders(b, q):
    x = pd.read_csv(io.BytesIO(gzip.decompress(b)), header=None).iloc[:, :4].values.astype(float); x = x[np.argsort(x[:, 0], kind="stable")]; t, p, s = x[:, 0], x[:, 2], x[:, 3]; return merge(t, p, s, q)
def merge(t, p, s, q):
    k = np.r_[True, (np.diff(t) > 5e-4) | (np.sign(s[1:]) != np.sign(s[:-1]))]; i = np.where(k)[0]; e = np.r_[i[1:], len(t)]-1; sz = np.add.reduceat(np.abs(s), i); return t[i], p[e], np.sign(s[i]), sz, sz*q*p[e]
def metro(t, sd, sz, need=8, lo=1., hi=180., cv=.35):
    """→ (номер заявки, где узнан; повторов всего в серии; номер последней; медиана промежутка; разброс)"""
    o = np.lexsort((t, sz, sd)); T, S, Z = t[o], sd[o], sz[o]; g = np.diff(T); same = (S[1:] == S[:-1]) & (Z[1:] == Z[:-1]); R = []; n = len(T)
    if n < need+2: return R
    m = need-1; c1, c2, cs = np.r_[0, np.cumsum(g)], np.r_[0, np.cumsum(g*g)], np.r_[0, np.cumsum(same)]; j = np.arange(m, n); a = (c1[j]-c1[j-m])/m; v = np.sqrt(np.maximum((c2[j]-c2[j-m])/m-a*a, 0)); good = (cs[j]-cs[j-m] == m) & (a >= lo) & (a <= hi) & (v <= cv*a); J = j[good]; last = -1
    for x in J:
        if x <= last: continue
        gm = a[x-m]; e = x
        while e+1 < n and same[e] and g[e] <= 3*gm: e += 1
        R.append((int(o[x]), int(e-x), int(o[e]), float(gm), float(v[x-m]/gm))); last = e
    return R
class Day:
    """месяц одной монеты: цены «купить» и «продать» на любой момент"""
    def __init__(z, t, p, sd, sz, nt):
        z.t, z.p, z.sd, z.sz, z.nt = t, p, sd, sz, nt; b = sd > 0; z.tb, z.pb, z.ts, z.ps = t[b], p[b], t[~b], p[~b]; z.cn = np.r_[0, np.cumsum(nt)]; z.cb = np.r_[0, np.cumsum(nt*b)]; z.cc = np.arange(len(t)+1)
        m0 = int(t[0]//60); n = int(t[-1]//60)-m0+2; mp = np.full(n, np.nan); mp[(t//60).astype(int)-m0] = p; ix = np.where(np.isfinite(mp), np.arange(n), 0); np.maximum.accumulate(ix, out=ix); z.m0 = m0; z.lm = np.log(mp[ix]); r = np.r_[0, np.diff(z.lm)]; c = np.r_[0, np.cumsum(r*r)]; z.v60 = np.full(n, np.nan); z.v60[60:] = np.sqrt((c[61:]-c[1:-60])/60*10) if n > 61 else np.nan      # размах 10 минут по прошлому часу
    def at(z, x): return np.maximum(np.searchsorted(z.t, x, "right")-1, 0)
    def last(z, x): return z.p[z.at(x)]
    def buy(z, x): i = np.searchsorted(z.tb, x); ok = i < len(z.tb); i = np.minimum(i, len(z.tb)-1); return np.where(ok & (z.tb[i]-x < 120), z.pb[i], np.nan)
    def sell(z, x): i = np.searchsorted(z.ts, x); ok = i < len(z.ts); i = np.minimum(i, len(z.ts)-1); return np.where(ok & (z.ts[i]-x < 120), z.ps[i], np.nan)
    def vol(z, x): return z.v60[np.clip((np.asarray(x)//60).astype(int)-z.m0, 0, len(z.v60)-1)]
    def flow(z, x, w): j = np.searchsorted(z.t, x, "right"); i = np.searchsorted(z.t, x-w, "right"); n = z.cn[j]-z.cn[i]; b = z.cb[j]-z.cb[i]; return n, 2*b/np.maximum(n, 1e-9)-1, j-i
    def out(z, x, s):
        """чистый доход и сырой ход в сторону s на каждом сроке"""
        x = np.asarray(x, float); s = np.asarray(s, float); en = np.where(s > 0, np.maximum(z.buy(x+2), z.last(x+2)), np.minimum(z.sell(x+2), z.last(x+2))); N, W = [], []
        for h in HZ: ex = np.where(s > 0, np.minimum(z.sell(x+2+h), z.last(x+2+h)), np.maximum(z.buy(x+2+h), z.last(x+2+h))); N.append(s*(ex/en-1)-FEE); W.append(s*(z.last(x+h)/z.last(x)-1))
        return np.array(N).T, np.array(W).T
def thin(x, s, gap=900):
    """один случай одного вида не чаще раза в 15 минут"""
    o = np.argsort(x, kind="stable"); k = []; l = -1e18
    for i in o:
        if x[i]-l >= gap: k.append(i); l = x[i]
    return np.array(k, int)
def detect(z, sz=None):
    """→ {знак: (время, сторона, сила, осталось)}"""
    t, sd, nt = z.t, z.sd, z.nt; sz = z.sz if sz is None else sz; M = metro(t, sd, sz); O = {}; H = 21600; f = lambda x: np.array(x, float)
    base = lambda x: np.maximum(z.flow(x, H)[0]/360, 1e-9)                                     # обычный оборот минуты за 6 часов
    if M:
        i = np.array([m[0] for m in M]); g = f([m[3] for m in M]); lf = f([m[1] for m in M]); e = np.array([m[2] for m in M]); pace = nt[i]/g*60; O["М"] = (t[i], sd[i], pace/base(t[i]), lf, g, nt[i])
        k = lf+8 >= 16; O["Т"] = (t[e][k]+4*g[k], -sd[i][k], (pace/base(t[i]))[k], lf[k], g[k], nt[i][k])
        a, b = t[i], t[e]+g; D = [(max(a[x], a[y]), sd[i][x] if pace[x] > pace[y] else sd[i][y], abs(pace[x]-pace[y])) for x in range(len(M)) for y in range(max(0, x-40), x) if sd[i][x] != sd[i][y] and max(a[x], a[y]) < min(b[x], b[y])]
        if D: D = np.array(D); O["Д"] = (D[:, 0], D[:, 1], D[:, 2]/base(D[:, 0]), D[:, 0]*0, D[:, 0]*0, D[:, 0]*0)
    o = np.lexsort((t, sz, sd)); T, S, Z = t[o], sd[o], sz[o]; j = np.arange(9, len(T)); ok = (S[j] == S[j-9]) & (Z[j] == Z[j-9]) & (T[j]-T[j-9] <= 300)
    if ok.any():
        J = j[ok]; J = J[np.r_[True, (np.diff(J) > 1) | (np.diff(T[J]) > 600)]]; key = pd.Series(np.arange(len(t))).groupby([sd, sz]).indices; R = []
        for x in J:
            c, s_, z_ = T[x], S[x], Z[x]; own = t[key[(s_, z_)]]; a, b = np.searchsorted(own, [c-H, c-300]); op = key.get((-s_, z_)); m = 0 if op is None else np.diff(np.searchsorted(t[op], [c-300, c+1e-6]))[0]
            if (b-a)/((H-300)/300) <= 1. and m <= 2: R.append((c, s_, nt[o[x]]*10/5, np.searchsorted(own, c+900)-np.searchsorted(own, c, "right")))
        if R: R = np.array(R); O["П"] = (R[:, 0], R[:, 1], R[:, 2]/base(R[:, 0]), R[:, 3], R[:, 0]*0, R[:, 0]*0)
    b0 = t[0]//30; n = int(t[-1]//30-b0)+1; q = np.bincount((t//30-b0).astype(int), nt*sd, n); w = np.bincount((t//30-b0).astype(int), nt, n); sg = np.sign(q); cs = lambda a: np.r_[0, np.cumsum(a)]; c, c2, c3 = cs(sg), cs(q), cs(w); x = np.arange(10, n+1); r = np.abs(c[x]-c[x-10]) == 10; im = (c2[x]-c2[x-10])/np.maximum(c3[x]-c3[x-10], 1e-9); h = x[r & (np.abs(im) >= .2)]
    if len(h): h = h[np.r_[True, np.diff(h) > 1]]; u = (h+b0)*30.; O["К"] = (u, sg[h-1], np.abs(c2[h]-c2[h-10])/5/base(u), h*0., h*0., h*0.)
    u = np.arange(t[0]//30*30+3600, t[-1], 30.); v, im, _ = z.flow(u, 300); bs = base(u); r = np.log(z.last(u)/z.last(u-300)); k = (np.abs(im) >= .4) & (v >= 10*bs) & (r*np.sign(im) <= 0); O["А"] = (u[k], -np.sign(im[k]), v[k]/bs[k]/5, u[k]*0, u[k]*0, u[k]*0)
    u = np.arange(t[0]//10*10+3600, t[-1], 10.); v, im, _ = z.flow(u, 60); bs = base(u); r = z.last(u)/z.last(u-60)-1; k = (np.abs(im) >= .6) & (v >= 8*bs) & (r*np.sign(im) >= .01); O["В"] = (u[k], -np.sign(im[k]), v[k]/bs[k], u[k]*0, u[k]*0, u[k]*0); return O
FN = ["σ", "сп"]+[f"х{w}" for w in (10, 30, 60, 180, 300, 900, 3600)]+[f"п{w}" for w in (10, 60, 300, 900, 3600)]+[f"о{w}" for w in (10, 60, 300)]+["шт60", "шт300", "ср300", "молчит"]+[f"{a}{b}" for a in "МПКАВ" for b in "+-"]+["Мост", "btc1", "btc5", "btc15", "час", "верх", "низ"]
def rows(z, D, btc, rng):
    u = np.arange(z.t[0]//60*60+7200, z.t[-1]-1000, 60.)+rng.uniform(0, 60); s = z.vol(u); u = u[np.isfinite(s) & (s >= .006)]
    if len(u) < 5: return None
    if len(u) > 1500: u = np.sort(rng.choice(u, 1500, replace=False))
    s = z.vol(u); L = np.log(z.last(u)); F = [s, np.clip(np.log(z.pb[np.clip(np.searchsorted(z.tb, u, "right")-1, 0, None)]/z.ps[np.clip(np.searchsorted(z.ts, u, "right")-1, 0, None)])/s, -3, 3)]+[(L-np.log(z.last(u-w)))/(s*math.sqrt(w/600)) for w in (10, 30, 60, 180, 300, 900, 3600)]; n36, _, c36 = z.flow(u, 3600); fl = {w: z.flow(u, w) for w in (10, 60, 300, 900, 3600)}; F += [fl[w][1] for w in (10, 60, 300, 900, 3600)]+[np.log((fl[w][0]*3600/w+.05*n36+1)/(n36*1.05+1)) for w in (10, 60, 300)]+[np.log((fl[w][2]*3600/w+1)/(c36+1)) for w in (60, 300)]+[np.log((fl[300][0]/np.maximum(fl[300][2], 1)+1)/(n36/np.maximum(c36, 1)+1)), np.log1p(u-z.t[z.at(u)])]
    left = np.zeros(len(u))
    for a in "МПКАВ":
        for sg in (1, -1):
            v = np.zeros(len(u)); d = D.get(a)
            if d is not None and len(d[0]):
                k = d[1] == sg; tt, st = d[0][k], d[2][k]; o = np.argsort(tt); tt, st = tt[o], st[o]
                if len(tt): c = np.r_[0, np.cumsum(np.minimum(st, 5))]; v = c[np.searchsorted(tt, u, "right")]-c[np.searchsorted(tt, u-600, "right")]
            F.append(np.log1p(v))
    F.append(left); b = lambda w: np.interp(u-60, btc[0], btc[1])-np.interp(u-60-w, btc[0], btc[1]); F += [b(60)/5e-4, b(300)/1e-3, b(900)/2e-3, (u//3600) % 24]; i = np.clip((u//60).astype(int)-z.m0, 60, len(z.lm)-1); w = np.stack([z.lm[i-k] for k in range(1, 61)]); F += [(w.max(0)-L)/s, (L-w.min(0))/s]; up, raw = z.out(u, np.ones(len(u))); dn, _ = z.out(u, -np.ones(len(u))); return np.c_[u, np.array(F).T, up, dn, raw].astype(np.float32), u
def btc_(m):
    b = get(f"https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{m[:4]}-{m[4:]}.zip", raw=True); f = zipfile.ZipFile(io.BytesIO(b)); x = [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines()]; x = [(int(l[0])/1e3+60, math.log(float(l[4]))) for l in x if l[0].isdigit()]; return np.array(x).T
if __name__ == "__main__":
    i_, n_ = int(sys.argv[1]), int(sys.argv[2]); CO = sorted((x["name"][:-5], float(x["quanto_multiplier"])) for x in contracts() if float(x.get("quanto_multiplier") or 0) > 0); BT = {m: btc_(m) for m in MONTHS}; EV, ST, RW, C_ = [], [], [], []; os.makedirs("data", exist_ok=True); t0 = time.time()
    for c, q in CO[i_::n_]:
        for m in MONTHS:
            b = get(f"{A}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
            if not b or len(b) > 60e6 or len(b) < 1e5: continue
            try:
                z = Day(*orders(b, q)); days = (z.t[-1]-z.t[0])/86400
                if z.nt.sum()/max(days, 1) < 3e5: continue
                rng = np.random.default_rng(zlib.crc32((c+m).encode())); D = detect(z); h = (z.t//3600).astype(int)*2+(z.sd > 0); o1 = np.lexsort((z.t, h)); o2 = np.lexsort((rng.random(len(h)), h)); sh = z.sz.copy(); sh[o1] = z.sz[o2]; Z0 = Day(z.t, z.p, z.sd, z.sz, z.nt); D0 = detect(Z0, sh); st = {"c": c, "m": m, "дней": days, "оборот": z.nt.sum()/days, "заявок": len(z.t)}
                for nm, DD in (("", D), ("_0", D0)):
                    for a, d in DD.items():
                        if a not in "МПТД" and nm: continue
                        st[a+nm] = len(d[0]); 
                        if a in "МП": st[a+nm+"_ост"] = float(np.sum(d[3])); st[a+nm+"_ост2"] = float(np.sum(d[3] >= 8)); st[a+nm+"_день"] = float(np.sum(d[2]))
                        if len(d[0]) == 0: continue
                        k = thin(d[0], d[1]); k = k[(d[0][k] > z.t[0]+7200) & (d[0][k] < z.t[-1]-1000)]
                        if len(k) > 400: k = np.sort(rng.choice(k, 400, replace=False))
                        if not len(k): continue
                        N, W = z.out(d[0][k], d[1][k]); v = z.vol(d[0][k]); r5 = d[1][k]*(z.last(d[0][k])/z.last(d[0][k]-300)-1)
                        for x in range(len(k)): EV.append([c, m, a+nm, int(d[0][k[x]]), int(d[1][k[x]]), round(float(d[2][k[x]]), 3), int(d[3][k[x]]), round(float(d[4][k[x]]), 1), round(float(v[x]), 5), round(float(r5[x]), 5)]+[None if not np.isfinite(y) else round(float(y), 5) for y in (*N[x], *W[x])])
                if D.get("М"): g = D["М"][4]; st["шаг"] = np.bincount(np.clip(np.round(g).astype(int), 0, 180), minlength=181).tolist()
                ST.append(st); r = rows(z, D, BT[m], rng)
                if r: RW.append(r[0]); C_ += [c+"|"+m]*len(r[0])
            except Exception as e: print(c, m, repr(e)[:200], flush=True)
        print(c, round(time.time()-t0), len(EV), sum(len(x) for x in RW), flush=True)
    json.dump(dict(ev=EV, st=ST), gzip.open(f"data/h{i_}.json.gz", "wt"), ensure_ascii=False); np.savez_compressed(f"data/h{i_}.npz", X=np.concatenate(RW), c=np.array(C_), f=np.array(FN))
