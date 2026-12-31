"""СЛУЖБА ПРОГНОЗОВ. Каждую минуту смотрит рынок Gate, пишет прогнозы на 1, 5, 15 минут, 1 час, 4 часа и сутки ДО исхода и сама их сверяет.
Открытые данные Gate и OKX, без ключей и сделок. Правила: PREREG.md. Ветка claude/forecast-live. Признаки — front.py, та же функция, на которой училась общая картина."""
import collections, json, math, os, pickle, random, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import front as Q
G, OK = "https://api.gateio.ws/api/v4/futures/usdt", "https://www.okx.com/api/v5"; BR = "claude/forecast-live"; HZ = Q.HZ; KEEP = Q.BACK + 1500; NMAX, VMIN = 150, 5e5
SEC = int(os.environ.get("SEC", "19800")); PART = os.environ.get("GITHUB_RUN_ID", "0") + "-" + os.environ.get("PART", "0"); STATE = "state/state.pkl"; START = 1798675200; END = 1800489600
BASE = {1: (.211, .216), 5: (.225, .233), 15: (.234, .241), 60: (.239, .250), 240: (.241, .272), 1440: (.238, .317)}          # как часто монета доходит до одного обычного хода вверх и вниз: проверка, октябрь–декабрь 2026
QQ = np.linspace(0, 1, 201)
NAME = {1: "1 минуту", 5: "5 минут", 15: "15 минут", 60: "1 час", 240: "4 часа", 1440: "сутки"}
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor research"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16)); EX = ThreadPoolExecutor(12); NOTE = collections.Counter()
lg = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4))); sg = lambda x: 1 / (1 + np.exp(-x))
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0
def js(u, tries=2, **p):
    for k in range(tries):
        try:
            r = S.get(u, params=p, timeout=10)
            if r.status_code == 200: return r.json()
            if r.status_code == 429: time.sleep(1.5)
        except Exception: time.sleep(.3)
    NOTE["нет ответа " + u.split("/")[2]] += 1

class Bars:
    """Минуты всех монет. Столбец j — минута m0+j; последняя закрытая — self.t."""
    def __init__(z, coins, now): z.N = coins; z.ix = {c: i for i, c in enumerate(coins)}; z.m0 = now // 60 - KEEP; z.A = {k: np.full((len(coins), KEEP + 600), np.nan, np.float32) for k in ("c", "h", "l", "q", "mid", "oi", "fr", "ok")}; z.t = KEEP - 1
    def put(z, c, rows):
        i = z.ix[c]
        for x in rows or []:
            j = int(x["t"]) // 60 - z.m0
            if 0 <= j < z.A["c"].shape[1] and f(x["c"]) > 0:
                for k, v in (("c", x["c"]), ("h", x["h"]), ("l", x["l"]), ("q", x.get("sum"))): z.A[k][i, j] = f(v)
    def boot(z, now):
        def one(a):
            c, k = a; e = (now // 60 - 1) * 60 - k * 1999 * 60; return c, js(f"{G}/candlesticks", contract=f"{c}_USDT", interval="1m", **{"from": e - 1998 * 60, "to": e})
        todo = [(c, k) for c in z.N for k in range(5)]
        for n in range(6):                                                                   # биржа притормаживает: повторяю, пока не соберу все куски. Дыра в истории рисует бурю, которой нет
            got = list(EX.map(lambda a: (a, one(a)[1]), todo)); [z.put(a[0], r) for a, r in got if r]; todo = [a for a, r in got if r is None]
            if not todo: break
            time.sleep(4)
        print("кусков истории не хватает:", len(todo), sorted({a[0] for a in todo})[:20], flush=True)
        def oi(c): return c, js(f"{G}/contract_stats", contract=f"{c}_USDT", interval="5m", limit=310)
        for c, r in EX.map(oi, z.N):
            for x in r or []:
                j = int(x["time"]) // 60 - z.m0 + 5
                if 0 <= j < z.A["oi"].shape[1] and f(x.get("open_interest")) > 0: z.A["oi"][z.ix[c], j] = math.log(f(x["open_interest"]))
    def roll(z):
        if z.t + 2 < z.A["c"].shape[1]: return
        for k in z.A: z.A[k][:, :-600] = z.A[k][:, 600:]; z.A[k][:, -600:] = np.nan
        z.m0 += 600; z.t -= 600
    def minute(z, m, T, O):
        """m — номер закрытой минуты"""
        z.roll(); z.t = m - z.m0
        for c, r in EX.map(lambda c: (c, js(f"{G}/candlesticks", contract=f"{c}_USDT", interval="1m", limit=4)), z.N): z.put(c, [x for x in r or [] if int(x["t"]) // 60 <= m])
        for c, i in z.ix.items():
            if c in T: a = T[c]; z.A["mid"][i, z.t] = a[0]; z.A["fr"][i, z.t] = a[2]; z.A["ok"][i, z.t] = O.get(c, np.nan); a[3] > 0 and z.A["oi"].__setitem__((i, z.t), math.log(a[3]))
    def mat(z):
        """матрицы для признаков, кончаются на z.t"""
        a = z.t - Q.BACK - 6; b = z.t + 1; ff = lambda x: x[np.arange(len(x))[:, None], np.maximum.accumulate(np.where(np.isfinite(x), np.arange(x.shape[1]), 0), 1)]; c = z.A["c"][:, a:b]; live = np.isfinite(c); lc = np.log(ff(c)); first = np.where(live.any(1), live.argmax(1), 10 ** 6); lc = np.where(np.isfinite(lc), lc, np.where(live.any(1), lc[np.arange(len(lc)), np.minimum(first, lc.shape[1] - 1)], 0)[:, None])
        with np.errstate(all="ignore"): h, l = np.where(live, np.log(z.A["h"][:, a:b]), lc), np.where(live, np.log(z.A["l"][:, a:b]), lc)
        fr = ff(z.A["fr"][:, a:b]); ok = (first < 200) & live[:, -40:].any(1) & (live[:, -1440:].mean(1) >= .85) & (live.mean(1) >= .85); return dict(lc=lc, lh=h, ll=l, q=np.nan_to_num(z.A["q"][:, a:b]), oi=ff(z.A["oi"][:, a:b]), fr=fr, btc=z.ix["BTC"], eth=z.ix["ETH"], t0=(z.m0 + a) * 60), lc.shape[1] - 1, ok
    def price(z, m, w=1):
        """середина стакана в минуту m, нет — закрытие свечи"""
        j = m - z.m0; x = z.A["mid"][:, j].copy(); y = z.A["c"][:, max(j - 3, 0):j + 1]; k = np.where(np.isfinite(y), np.arange(y.shape[1]), -1).max(1); y = np.where(k >= 0, y[np.arange(len(y)), k], np.nan); return np.where(np.isfinite(x), x, y)

def tick(crypto):
    o = {}
    for x in js(f"{G}/tickers") or []:
        c = x.get("contract", "")[:-5]; b, a = f(x.get("highest_bid")), f(x.get("lowest_ask"))
        if c in crypto and 0 < b < a: o[c] = ((a + b) / 2, a / b - 1, f(x.get("funding_rate")), f(x.get("total_size")), f(x.get("volume_24h_quote")))
    return o
def okx(): return {x["instId"][:-10]: (f(x["bidPx"]) + f(x["askPx"])) / 2 for x in (js(f"{OK}/market/tickers", instType="SWAP") or {}).get("data") or [] if x["instId"].endswith("-USDT-SWAP") and f(x["bidPx"]) > 0}

# ───────────── прогноз ─────────────
class Mind:
    """Общая картина, если файл модели есть; иначе первая простая версия: частоты последних шести суток."""
    def __init__(z):
        z.B = {h: np.zeros((20, 3)) for h in HZ}; z.GAP = {h: np.zeros((6, 2)) for h in (1, 5, 15)}; z.T = {(h, s): np.zeros((20, 3)) for h in HZ for s in (1, -1)}; z.mod = None; z.sim = None; z.simt = 0; z.nb = None; z.nbt = 0
        try: z.mod = pickle.load(open("service/model.pkl", "rb"))
        except Exception as e: NOTE["без модели"] += 1; print("модели нет:", repr(e)[:120])
        z.ver = z.mod["версия"] if z.mod else "простая"
    def simple(z, M, t, ok):
        """частоты: куда шли монеты после такого же хода и как далеко, на минутах последних суток-шести"""
        lc = M["lc"]; o = {}; rng = np.random.default_rng(int(M["t0"] // 3600))
        for h in HZ:
            R, P, U, D = [], [], [], []
            for _ in range(70):
                u = int(rng.integers(1445, t - h)); s = Q.scale(M, u) * math.sqrt(h); r = (lc[:, u + h] - lc[:, u]) / s; p = (lc[:, u] - lc[:, max(u - h, 0)]) / s; R.append(r[ok]); P.append(p[ok]); U.append(((M["lh"][:, u + 1:u + h + 1].max(1) - lc[:, u]) / s)[ok]); D.append(((M["ll"][:, u + 1:u + h + 1].min(1) - lc[:, u]) / s)[ok])
            R, P, U, D = map(np.concatenate, (R, P, U, D)); b = np.digitize(P, (-1.5, -.5, .5, 1.5)); pu = [((R[b == k] > 0).sum() + 150) / ((b == k).sum() - (R[b == k] == 0).sum() + 300) for k in range(5)]; o[h] = dict(pu=pu, z=np.quantile(R, np.linspace(0, 1, 201)), u=np.quantile(U, np.linspace(0, 1, 201)), d=np.quantile(D, np.linspace(0, 1, 201)))
        return o
    def recal(z, h, p):
        """подгонка вероятности на живых исходах: p' = σ(a + b·logit p), начинает с «ничего не менять»"""
        B = z.B[h] if isinstance(h, int) else z.T[h]; n = B[:, 0]
        if n.sum() < 400: return p
        x = lg(B[:, 1] / np.maximum(n, 1)); a, b = 0., 1.
        for _ in range(25):
            q = sg(a + b * x); w = n * q * (1 - q) / 8; e = (B[:, 2] - n * q) / 8                 # /8: соседние монеты и минуты зависимы, верю им в восемь раз меньше
            H = np.array([[w.sum() + 60, (w * x).sum()], [(w * x).sum(), (w * x * x).sum() + 30]]); d = np.linalg.solve(H, [e.sum() - 60 * a, (e * x).sum() - 30 * (b - 1)]); a += d[0]; b += d[1]
        return sg(a + b * lg(p))
    def gap(z, h, g):
        """чужая биржа ушла: как часто Gate шёл в её сторону при таком отрыве, живой счёт"""
        if h not in z.GAP: return np.zeros(len(g))
        k = np.digitize(np.abs(np.nan_to_num(g)), (.0005, .001, .002, .003, .006)); T = z.GAP[h]; q = (T[:, 1] + 25) / (T[:, 0] + 50); return np.where(k > 0, lg(q)[k] * np.sign(np.nan_to_num(g)), 0)
    def see(z, B, gap):
        M, t, ok = B.mat(); now = M["t0"] + t * 60
        if z.nb is None or now - z.nbt > 6 * 3600: z.nb = Q.neighbors(M, t, ok); z.nbt = now
        if z.sim is None or now - z.simt > 3600: z.sim = z.simple(M, t, ok); z.simt = now
        N, X, s1 = Q.feats(M, t, ok, z.nb, full=False); o = {}
        for h in HZ:
            sh = s1 * math.sqrt(h); C = z.sim[h]
            if z.mod: m = z.mod; sc = np.exp(m["sc"][h].predict(X[:, [N.index(n) for n in m["F"]]])) * sh; p = np.interp(m["dir"][h].predict_proba(X[:, [N.index(n) for n in m["R"]]])[:, 1], *m["cal"][h]); a, b = m["usd"][h]; p = sg(a + b * lg(p)); C = m["z"][h]
            else: x = X; sc = sh; p = np.array(C["pu"])[np.digitize((M["lc"][:, t] - M["lc"][:, max(t - h, 0)]) / sh, (-1.5, -.5, .5, 1.5))]
            raw = sg(lg(p) + z.gap(h, gap)); tu, td = 1 - np.interp(sh / sc, C["u"], QQ), np.interp(-sh / sc, C["d"], QQ); o[h] = dict(tu=tu, td=td, Tu=z.recal((h, 1), tu), Td=z.recal((h, -1), td), sh=sh, p=z.recal(h, raw), raw=raw, s=sc, lo=sc * C["z"][20], hi=sc * C["z"][180], C=C)
        return o, ok, N, X, s1
    def why(z, N, X, i, h, up):
        """какой прибор сильнее всего толкает прогноз: подменяю группу обычным значением и смотрю, насколько меняется вероятность"""
        if not z.mod and up is None: return f"размах монеты за час {math.exp(float(X[i, N.index('А 60/сутки')])):.1f} от суточного".replace(".", ",")
        if not z.mod: j = N.index(f"Б ход {h}"); v = X[i, j]; return f"за прошлые {NAME[h]} монета {'выросла' if v > 0 else 'упала'} на {abs(v):.1f} обычного хода; в последние шесть суток после такого чаще шли {'вверх' if up else 'вниз'}".replace(".", ",")
        m = z.mod; F = m["R"] if up is not None else m["F"]; ix = [N.index(n) for n in F]; x = X[i:i + 1, ix].copy(); med = np.nanmedian(X[:, ix], 0); val = (lambda y: lg(m["dir"][h].predict_proba(y)[0, 1]) * (1 if up else -1)) if up is not None else (lambda y: float(m["sc"][h].predict(y)[0])); p0 = val(x); r = []
        for g in sorted({n[0] for n in F}):
            y = x.copy(); k = [a for a, n in enumerate(F) if n[0] == g]; y[0, k] = med[k] if g not in "ЖИ" else np.nan; r.append((p0 - val(y), g))
        r.sort(reverse=True); return "; ".join(say(g, N, X[i], h) for v, g in r[:2] if v > .01) or "приборы почти молчат"
def say(g, N, x, h):
    v = lambda n: float(x[N.index(n)]); w = min(max(h, 15), 1440); n1 = lambda a: f"{a:.1f}".replace(".", ",").replace("-", "−")
    return {"А": f"размах монеты за час {n1(math.exp(v('А 60/сутки')))} от суточного", "Б": f"монета за {NAME[w]} прошла {n1(v(f'Б ход {w}'))} обычного хода", "В": f"оборот за час {n1(math.exp(v('В оборот 60')))} от обычного", "Д": f"открытые позиции за сутки {n1(100 * (math.exp(v('Д позиции 1440')) - 1))}%", "Е": f"фандинг {n1(v('Е ставка') / 10)}%", "Ж": f"рынок: растут {100 * v('Ж доля растущих 60'):.0f}% монет, BTC за час {n1(v('Ж BTC 60'))} обычного хода", "З": f"соседи за час {n1(v('З соседи 60'))} хода, до монеты не дошло {n1(v('З не дошло 60'))}", "И": "время суток"}[g]

# ───────────── запись и сверка ─────────────
class Desk:
    def __init__(z): z.grid = []; z.pub = []; z.done = []; z.new = []; z.st = {h: collections.Counter() for h in HZ}; z.n = 0
    def write(z, B, mind, o, ok, N, X, m, gap, spread, hourly):
        """сетка — все монеты, для честного счёта; наружу — самые ясные вверх и вниз"""
        px = B.price(m); g = ok & np.isfinite(px); sh = o[1]["s"]
        for h in HZ:
            if h >= 60 and not hourly: continue
            z.grid.append(dict(m=m, h=h, N=list(B.N), px=px.astype(np.float32), p=np.where(g, o[h]["p"], np.nan).astype(np.float32), raw=o[h]["raw"].astype(np.float32), lo=o[h]["lo"].astype(np.float32), hi=o[h]["hi"].astype(np.float32), tu=np.where(g, o[h]["tu"], np.nan).astype(np.float32), td=o[h]["td"].astype(np.float32), Tu=o[h]["Tu"].astype(np.float32), Td=o[h]["Td"].astype(np.float32), sh=o[h]["sh"].astype(np.float32), gap=np.nan_to_num(gap).astype(np.float32), mom=X[:, N.index(f"Б ход {h}")].astype(np.float32)))
            p = np.where(g & (spread < .004), o[h]["p"], np.nan); k = 1 if h < 60 else 3
            for up in (1, 0):
                q = np.where(np.isfinite(p), p if up else 1 - p, -1); a = np.argsort(-q)[:k]
                for i in a:
                    if q[i] < .5: continue
                    lo, hi = px[i] * math.exp(o[h]["lo"][i]), px[i] * math.exp(o[h]["hi"][i]); z.n += 1
                    z.pub.append(dict(id=f"{m}-{h}-{B.N[i]}", c=B.N[i], m=int(m), t=int(m * 60 + 60), h=h, вверх=up, p=round(float(q[i]), 3), px=float(f"{px[i]:.6g}"), lo=float(f"{lo:.4g}"), hi=float(f"{hi:.4g}"), отмена=float(f"{(lo if up else hi):.4g}"), слабый=int(q[i] < .55), почему=mind.why(N, X, i, h, up), отрыв=round(float(np.nan_to_num(gap)[i]), 5), версия=mind.ver, вид="сторона"))
            if h < 5 or h > 240: continue                                                     # на сутки касание своё слово не держит: в 2024 обещало 45–64%, сбылось 16–19%
            for up, key in ((1, "Tu"), (0, "Td")):                                                 # касание: дойдёт ли до одного обычного хода
                q = np.where(g & (spread < .004), o[h][key], -1); bs = BASE[h][1 - up]
                for i in np.argsort(-q)[:k]:
                    if q[i] < bs * 1.3: continue
                    e = o[h]["sh"][i]; y = px[i] * math.exp(e if up else -e); z.n += 1; z.pub.append(dict(id=f"{m}-{h}-{B.N[i]}-к{up}", c=B.N[i], m=int(m), t=int(m * 60 + 60), h=h, вверх=up, p=round(float(q[i]), 3), обычно=bs, px=float(f"{px[i]:.6g}"), уровень=float(f"{y:.4g}"), lo=float(f"{px[i] * math.exp(o[h]['lo'][i]):.4g}"), hi=float(f"{px[i] * math.exp(o[h]['hi'][i]):.4g}"), отмена=None, слабый=int(q[i] < 2 * bs or h == 240), почему=mind.why(N, X, i, h, None), версия=mind.ver, вид="касание"))
    def settle(z, B, mind):
        m = B.m0 + B.t; keep = []
        for g in z.grid:
            e = g["m"] + g["h"]
            if e > m: keep.append(g); continue
            if m - e > 3 or g["m"] < B.m0: z.st[g["h"]]["не сверил"] += 1; continue
            now = B.price(e); ix = [B.ix.get(c, -1) for c in g["N"]]; q = np.where(np.array(ix) >= 0, now[ix], np.nan); r = np.log(q / g["px"]); k = np.isfinite(r) & np.isfinite(g["p"]) & (r != 0)
            if k.sum() < 20: continue
            y = r[k] > 0; p = g["p"][k]; raw = g["raw"][k]; C = z.st[g["h"]]; b = np.clip((raw * 20).astype(int), 0, 19); d = .5 ** (g["h"] / 60 / 24 / 7)
            for j in range(20): w = b == j; mind.B[g["h"]][j] += [w.sum(), raw[w].sum(), y[w].sum()]
            if g["h"] in mind.GAP:
                T = mind.GAP[g["h"]]; a = g["gap"][k]; u = np.digitize(np.abs(a), (.0005, .001, .002, .003, .006)); s = (np.sign(a) > 0) == y
                for j in range(1, 6): w = (u == j) & (a != 0); T[j] += [w.sum(), s[w].sum()]
            c = np.maximum(p, 1 - p); hit = (p >= .5) == y; top = c >= np.quantile(c, .95); C.update({"n": int(k.sum()), "верно": int(hit.sum()), "обещал": float(c.sum()), "brier": float(((p - y) ** 2).sum()), "вверх": int(y.sum()), "ясных": int(top.sum()), "ясных верно": int(hit[top].sum()), "ясных обещал": float(c[top].sum()), "внутри": int(((r[k] >= g["lo"][k]) & (r[k] <= g["hi"][k])).sum()), "куда шло": int(((g["mom"][k] > 0) == y).sum()), "рынок": int(((np.median(g["mom"][k]) > 0) == y).sum()), "сеток": 1})
            j0, j1 = g["m"] + 1 - B.m0, e + 1 - B.m0
            if j0 >= 0 and "tu" in g:
                w = [i for i in range(len(ix)) if ix[i] >= 0 and np.isfinite(g["tu"][i])]; I = np.array([ix[i] for i in w])
                with np.errstate(all="ignore"): H_, L_ = np.nanmax(B.A["h"][I, j0:j1], 1) / g["px"][w], np.nanmin(B.A["l"][I, j0:j1], 1) / g["px"][w]
                for sd, raw_, pub_, yy in ((1, g["tu"][w], g["Tu"][w], np.log(H_) >= g["sh"][w]), (-1, g["td"][w], g["Td"][w], np.log(L_) <= -g["sh"][w])):
                    b = np.clip((raw_ * 20).astype(int), 0, 19); bs = BASE[g["h"]][0 if sd > 0 else 1]; T = mind.T[g["h"], sd]
                    for k_ in range(20): u = b == k_; T[k_] += [u.sum(), raw_[u].sum(), yy[u].sum()]
                    cl = pub_ >= 2 * bs; C.update({"к n": len(w), "к обещал": float(pub_.sum()), "к было": int(yy.sum()), "к brier": float(((pub_ - yy) ** 2).sum()), "к простой": float(((bs - yy) ** 2).sum()), "к ясных": int(cl.sum()), "к ясных обещал": float(pub_[cl].sum()), "к ясных было": int(yy[cl].sum())})
        z.grid = keep; keep = []
        for g in z.pub:
            e = g["m"] + g["h"]; i = B.ix.get(g["c"])
            if g.get("вид") == "касание":
                j0, j1 = max(g["m"] + 1 - B.m0, 0), min(B.t, e - B.m0) + 1; hit = False
                if i is not None and j1 > j0:
                    w = B.A["h" if g["вверх"] else "l"][i, j0:j1]; hit = np.isfinite(w).any() and bool(np.nanmax(w) >= g["уровень"] if g["вверх"] else np.nanmin(w) <= g["уровень"])
                if hit: g.update(верно=1, дошло=int(m * 60 + 60))
                elif e > m: keep.append(g); continue
                else: g.update(верно=0 if i is not None else None)
                q = B.price(min(m, e))[i] if i is not None else np.nan; g.update(конец=float(f"{q:.6g}") if np.isfinite(q) else None, ход=round(float(q / g["px"] - 1), 5) if np.isfinite(q) else None); z.done.append(g); z.new.append(g); continue
            if e > m and i is not None:
                j0, j1 = max(g["m"] + 1 - B.m0, 0), B.t + 1; w = B.A["c"][i, j0:j1]
                if not g.get("отменён") and j1 > j0 and np.isfinite(w).any() and (np.nanmin(w) < g["отмена"] if g["вверх"] else np.nanmax(w) > g["отмена"]): g["отменён"] = int(m * 60 + 60)
                keep.append(g); continue
            q = B.price(e)[i] if i is not None and m - e <= 3 and e >= B.m0 else np.nan
            if np.isfinite(q): g.update(конец=float(f"{q:.6g}"), ход=round(float(q / g["px"] - 1), 5), верно=None if q == g["px"] else int((q > g["px"]) == bool(g["вверх"])), внутри=int(g["lo"] <= q <= g["hi"]))
            else: g["верно"] = None; g["почему_нет"] = "не сверил вовремя"
            z.done.append(g); z.new.append(g)
        z.pub = keep; z.done = z.done[-400:]
    def table(z):
        o = []
        for h in HZ:
            C = z.st[h]; n = C["n"]
            if n: o.append({"мин": h, "n": n, "сеток": C["сеток"], "обещал": round(C["обещал"] / n, 4), "верно": round(C["верно"] / n, 4), "ясных": C["ясных"], "ясных обещал": round(C["ясных обещал"] / max(C["ясных"], 1), 4), "ясных верно": round(C["ясных верно"] / max(C["ясных"], 1), 4), "внутри": round(C["внутри"] / n, 4), "brier": round(C["brier"] / n, 5), "частота": round(C["вверх"] / n * (1 - C["вверх"] / n), 5), "куда шло": round(C["куда шло"] / n, 4), "как рынок": round(C["рынок"] / n, 4), "к": None if not C["к n"] else {"n": C["к n"], "обещал": round(C["к обещал"] / C["к n"], 4), "было": round(C["к было"] / C["к n"], 4), "лучше простого": round(1 - C["к brier"] / max(C["к простой"], 1e-9), 4), "ясных": C["к ясных"], "ясных обещал": round(C["к ясных обещал"] / max(C["к ясных"], 1), 4), "ясных было": round(C["к ясных было"] / max(C["к ясных"], 1), 4)}})
        return o
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True).returncode
def save(D, B, mind, now):
    os.makedirs("log", exist_ok=True); os.makedirs("state", exist_ok=True)
    if D.new:
        with open(f"log/{time.strftime('%Y-%m-%d', time.gmtime(now))}_{PART}.jsonl", "a", encoding="utf-8") as fh: fh.writelines(json.dumps(g, ensure_ascii=False) + "\n" for g in D.new)
        D.new.clear()
    cal = {str(h): [[round(a[1] / a[0], 3), round(a[2] / a[0], 3), int(a[0])] for a in mind.B[h] if a[0] >= 50] for h in HZ}; pub = collections.defaultdict(lambda: [0, 0, 0.0])
    now_ = {"t": int(now), "версия": mind.ver, "монет": len(B.N), "начало": START, "решение": END, "сейчас": sorted(D.pub, key=lambda g: (g["h"], -g["p"])), "итоги": D.done[-120:], "таблица": D.table(), "ступени": cal, "отрыв": {str(h): [[int(a), round(float(b / a), 3) if a else None] for a, b in mind.GAP[h]] for h in mind.GAP}, "написано": D.n, "сбои": dict(NOTE)}
    json.dump(now_, open("log/now.json", "w", encoding="utf-8"), ensure_ascii=False); pickle.dump(dict(grid=D.grid, pub=D.pub, done=D.done, st=D.st, n=D.n, B=mind.B, T=mind.T, GAP=mind.GAP, ver=mind.ver), open(STATE, "wb")); sh("git add log; git commit -qm 'служба прогнозов: запись'")
    for _ in range(5):
        if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}") == 0: return
        sh("git rebase --abort"); time.sleep(random.random() * 4 + 1)
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time() + SEC; mind, D = Mind(), Desk()
    try:
        s = pickle.load(open(STATE, "rb")); D.grid, D.pub, D.done, D.st, D.n = s["grid"], s["pub"], s["done"], s["st"], s["n"]
        if s["ver"] == mind.ver: mind.B, mind.T = s["B"], s["T"]
        else: D.st = {h: collections.Counter() for h in HZ}; D.grid = []                         # новая версия — новый счёт с нуля
        mind.GAP = s["GAP"]; print("продолжаю:", len(D.grid), "сеток,", len(D.pub), "прогнозов ждут")
    except Exception as e: print("начинаю с нуля:", repr(e)[:100])
    C = js(f"{G}/contracts", 5) or []; crypto = {x["name"][:-5] for x in C if not x.get("contract_type") and not x.get("in_delisting")}; T = tick(crypto); old = {g["c"] for g in D.pub}; coins = sorted((c for c in T if T[c][4] >= VMIN or c in ("BTC", "ETH") or c in old), key=lambda c: -T[c][4])[:NMAX]; coins = sorted(set(coins) | {"BTC", "ETH"} | (old & set(T))); t0 = time.time(); B = Bars(coins, int(t0)); B.boot(int(t0)); print("монет", len(coins), "минуты за", round(time.time() - t0), "с", flush=True)
    for m in range(int(t0) // 60, int(time.time()) // 60): B.minute(m, {}, {})
    last = int(time.time()) // 60 - 1; when = {}; ts = 0; first = True
    while time.time() < end:
        m = int(time.time()) // 60 - 1
        if m <= last or time.time() % 60 < 2: time.sleep(.5); continue
        last = m; a, b = EX.submit(tick, crypto), EX.submit(okx); T, O = a.result(), b.result(); B.minute(m, T, O); D.settle(B, mind); k = m // 15
        if k not in when: when[k] = k * 15 + random.randrange(2, 14); [when.pop(x) for x in [x for x in when if x < k - 3]]          # случайная минута каждой четверти: сдвиг встроен
        if m == when[k] and len(T) > 40:
            y = np.log(B.A["ok"][:, max(B.t - 30, 0):B.t + 1] / B.A["mid"][:, max(B.t - 30, 0):B.t + 1])
            with np.errstate(all="ignore"):
                import warnings; warnings.simplefilter("ignore"); gap = y[:, -1] - np.nanmedian(y[:, :-1], 1) if y.shape[1] > 10 else np.full(len(B.N), np.nan)
            gap = np.where(np.isfinite(y).sum(1) >= 10, gap, np.nan); spread = np.array([T[c][1] if c in T else 1. for c in B.N]); o, ok, N, X, s1 = mind.see(B, gap); D.write(B, mind, o, ok, N, X, m, gap, spread, k % 4 == 0 or first); first = False; save(D, B, mind, time.time()); ts = time.time(); print(time.strftime("%H:%M:%S", time.gmtime()), "ждут", len(D.pub), "сверено", len(D.done), dict(NOTE), "секунд на круг %.0f" % (time.time() % 60), flush=True)
        elif time.time() - ts > 300: save(D, B, mind, time.time()); ts = time.time()
    save(D, B, mind, time.time())
if __name__ == "__main__": main()
