"""ДИНАМИЧНАЯ СТРЕЛКА. Смотрит бурю как кино: 30 минут до неё и 30 после, минута за минутой, и каждую минуту пересматривает шанс «вверх раньше, чем вниз».
Открытые потоки Gate, без ключей и сделок. Правила: PREREG_LIVE.md. Мозг: service/brain.npz и brain.json (обучен на истории бурь, step2/PREREG_MOVIE.md). Органы чувств — копия службы «Куда» (where.py), сама она не тронута."""
import asyncio, collections, io, json, math, os, pickle, signal, sys, threading, time, zipfile
import numpy as np
import where as W
W.BR, W.ST, W.STATE = "claude/movie-live", "claude/movie-state", "state/movie1.pkl"; HERE = os.path.dirname(os.path.abspath(__file__)); NOTE = W.NOTE
PRE, POST, EARS, LIM, COST, STAKE = 30, 30, 2280, 240, .004, .05                                   # минут до и после; секунд тишины перед первым кино; срок, минут; издержки; доля счёта
PR = (0, 1, 2, 3, 5, 7, 10, 15, 20, 30)                                                          # минуты, на которых меряю, сколько осталось
CHN = ("ход", "размах", "оборот", "покупки", "сделки", "рынок", "биткоин", "растут", "премия", "премия_ход", "позиции", "лонги", "где закрылась", "от бури")
GRP = {"цена": (0, 1, 12, 13), "покупки и продажи": (3,), "оборот": (2, 4), "позиции и толпа": (10, 11), "рынок и биткоин": (5, 6, 7), "премия к индексу": (8, 9)}
SGR = {"что за монета": (1, 2, 3), "прошлые сутки монеты": (4, 5, 6, 7, 8, 9), "позиции и толпа": (10, 11, 12), "фандинг": (13, 14), "час суток": (15, 16), "рынок за сутки": (17,), "ситуация": (0,)+tuple(range(18, 26))}
sig = lambda x: 1/(1+np.exp(-np.clip(x, -30, 30))); silu = lambda x: x*sig(x); lgt = lambda p: math.log(max(p, 1e-6)/max(1-p, 1e-6))

# ───────────── мозг: деревья на накопленном кадре говорят вслух, сеть с памятью слушает и пишет рядом ─────────────
class Mind:
    """прямой проход обученных моделей на numpy. Деревья: сколько хода в пользу «вверх» осталось с этой минуты. Сеть: шанс верха, память хранится в каждом фильме"""
    def __init__(z, d=HERE):
        z.J = json.load(open(os.path.join(d, "brain.json"), encoding="utf-8")); a = np.load(os.path.join(d, "brain.npz")); z.N = [{k.split("|", 1)[1]: a[k].astype(np.float64) for k in a.files if k.startswith(f"{n}|")} for n in range(z.J["сетей"])]; z.MED, z.SM, z.SD, z.CM, z.CD = (a[k].astype(np.float64) for k in ("MED", "SM", "SD", "CM", "CD")); z.W = z.J["граница"]; z.k = z.J["границы"].index(z.W); z.th = z.J["порог"]; z.K = z.J["специалистов"]; z.T = {k: a["t_"+k] for k in ("root", "feat", "thr", "left", "right", "val", "nan", "leaf")}; z.b0 = z.J["основа"]; z.USE = [i for i, n in enumerate(CHN) if n != "от бури"]
    def full(z, S): S = np.asarray(S, float); return np.where(np.isfinite(S), S, z.MED)
    def fix(z, S): return np.clip((z.full(S)-z.SM)/z.SD, -6, 6)
    def eye(z, X): return np.clip((np.nan_to_num(np.asarray(X, float), posinf=0., neginf=0.)-z.CM)/z.CD, -8, 8)
    def snap(z, X, S, m):
        """накопленный кадр минуты m, как на истории. X: варианты × кадры × каналы, S: варианты × кто"""
        C = np.nan_to_num(np.asarray(X, np.float16).astype(np.float32), posinf=0, neginf=0).transpose(0, 2, 1); q = 31+m; o = [C[:, 13, q-1], C[:, 13, 30], C[:, 13, 26:q].max(1)-C[:, 13, q-1], C[:, 13, q-1]-C[:, 13, 26:q].min(1)]
        for a, b in ((q-1, q), (q-3, q), (q-5, q), (31, q) if m else (30, 31), (26, 31), (1, 26)): o += list(C[:, z.USE, a:b].mean(2).T)
        return np.column_stack(o+[np.asarray(S, np.float32), np.full(len(C), m, np.float32)]).astype(np.float64)
    def wood(z, A):
        T = z.T; i = np.repeat(T["root"][None], len(A), 0); r = np.arange(len(A))[:, None]
        for _ in range(64):
            if T["leaf"][i].all(): break
            v = A[r, T["feat"][i]]; go = np.where(np.isnan(v), T["nan"][i], v <= T["thr"][i]); i = np.where(T["leaf"][i], i, np.where(go, T["left"][i], T["right"][i]))
        return z.b0+T["val"][i].sum(1)
    def step(z, w, x, e, h):
        i = silu(np.concatenate([x, e], 1)@w["i.weight"].T+w["i.bias"]); a = i@w["g.weight_ih_l0"].T+w["g.bias_ih_l0"]; b = h@w["g.weight_hh_l0"].T+w["g.bias_hh_l0"]; n = h.shape[1]; r, u = sig(a[:, :n]+b[:, :n]), sig(a[:, n:2*n]+b[:, n:2*n]); c = np.tanh(a[:, 2*n:]+r*b[:, 2*n:]); return (1-u)*c+u*h
    def say(z, w, h, e):
        o = np.concatenate([h, e], 1); y = (o@w["ex.weight"].T+w["ex.bias"]).reshape(len(o), z.K, -1); g = o@w["ga.weight"].T+w["ga.bias"]; g = np.exp(g-g.max(1, keepdims=True)); g /= g.sum(1, keepdims=True); l = (g[:, :, None]*y).sum(1)[:, 3*z.k:3*z.k+3]; p = np.exp(l-l.max(1, keepdims=True)); return p/p.sum(1, keepdims=True), g
    def run(z, X, s, H=None):
        """X: варианты × кадры × каналы (ещё не виденные), s: варианты × кто; H: память сетей → вероятности (верх, низ, никуда), новая память, кого слушали"""
        P, Q, G = [], [], []; n_ = len(X)
        for n, w in enumerate(z.N):
            e = silu(silu(s@w["s.0.weight"].T+w["s.0.bias"])@w["s.2.weight"].T+w["s.2.bias"]); h = np.zeros((n_, w["g.weight_hh_l0"].shape[1])) if H is None else np.repeat(H[n], n_, 0)
            for t in range(X.shape[1]): h = z.step(w, X[:, t], e, h)
            p, g = z.say(w, h, e); P.append(p); Q.append(h[:1]); G.append(g[0])
        return np.mean(P, 0), Q, np.mean(G, 0)

# ───────────── кадр: то же, что на истории, только из живых секунд ─────────────
def deaf(F, a):
    """минуты пересменки, которых не слышал: оборот из свечей биржи, покупки и продажи поровну"""
    for i, c in enumerate(F.N):
        M = F.mb.get(c) or {}; K, Q = float(F.A["k"][i].sum()), float((F.A["b"][i]+F.A["s"][i]).sum())
        for t in list(M)[-15:]:
            j = F.j(t)
            if j+60 > a and 0 <= j and j+60 <= F.last+1 and M[t][3] > 0: u = slice(max(j, a), j+60); n = u.stop-u.start; v = M[t][3]*n/60; F.A["b"][i, u] = F.A["s"][i, u] = v/2/n; F.A["k"][i, u] = v*K/Q/n if Q else 1.
        o = F.A["oi"][i, a:F.last+1]; o[~np.isfinite(o)] = F.A["oi"][i, a-1] if a > 0 else np.nan
def world(F, now):
    """рынок за сутки и связь каждой монеты с рынком"""
    t1 = int(now)//60*60; n = 1446; C = np.full((len(F.N), n), np.nan)
    for i, c in enumerate(F.N):
        for t, v in list((F.mb.get(c) or {}).items()):
            k = n-1-(t1-60-t)//60
            if 0 <= k < n: C[i, k] = math.log(v[0])
    with np.errstate(all="ignore"): r = np.diff(C, axis=1); inc = np.nan_to_num(np.nanmean(np.clip(r, -.05, .05), 0)); mk = np.concatenate([[0.], np.cumsum(inc)]); c5, m5 = np.clip(np.diff(C[:, ::-5][:, ::-1], axis=1), -.1, .1), np.diff(mk[::-5][::-1]); g = np.isfinite(c5); m = np.where(g, m5, 0.); a = np.where(g, c5, 0.); k = np.maximum(g.sum(1), 1); cr = (a*m).sum(1)/k/np.sqrt((a*a).sum(1)/k*(m*m).sum(1)/k+1e-18); F.cr = {c: float(x) if y > 100 else None for c, x, y in zip(F.N, cr, k)}; F.mk24 = 100*float(mk[-1]-mk[-1441])
def shares(F, now):
    """раз в сутки: во сколько раз оборот монеты на Binance больше, чем на Gate (история снята на Binance; открытый архив, вчерашний день)"""
    def one(c):
        v = None
        for back in (1, 2):
            d = time.strftime("%Y-%m-%d", time.gmtime(now-86400*back))
            for p in ("", "1000", "1000000"):
                try:
                    r = W.S.get(f"https://data.binance.vision/data/futures/um/daily/klines/{p}{c}USDT/1d/{p}{c}USDT-1d-{d}.zip", timeout=15)
                    if r.status_code == 200: z = zipfile.ZipFile(io.BytesIO(r.content)); v = float(z.read(z.namelist()[0]).decode().strip().split("\n")[-1].split(",")[7]), back; break
                except Exception as e: NOTE["архив "+type(e).__name__] += 1
            if v: break
        x = W.js("candlesticks", contract=c+"_USDT", interval="1d", limit=4) or []; o = {int(q["t"])//86400: W.f(q.get("sum")) for q in x}; g = o.get(int(now)//86400-v[1]) if v else None; return c, v[0]/g if v and g else None
    K = dict(W.EX.map(one, F.N)); ok = sorted(x for x in K.values() if x); md = ok[len(ok)//2] if ok else 8.; F.sh = {c: x or md for c, x in K.items()}; F.sh_n = len(ok); C = {x["name"][:-5]: x for x in W.js("contracts") or [] if x["name"].endswith("_USDT")}; F.fd = {c: (int(W.f(C[c].get("funding_next_apply"))), int(W.f(C[c].get("funding_interval")) or 28800)) for c in F.N if c in C}
def at5(F, i, t, n):
    """позиции (n=0) или лонги к шортам (n=1) на последней пятиминутной отметке к моменту t — так же грубо, как на истории"""
    k = int(t)//300*300; a = F.j(k)-1
    if n == 0 and 0 <= a <= F.last and np.isfinite(F.A["oi"][i, a]): return float(F.A["oi"][i, a])
    M = F.st.get(F.N[i]) or {}; q = [u for u in M if u <= k]; u = max(q) if q else None; return float(M[u][n]) if u is not None and k-u < 1500 and M[u][n] > 0 else np.nan
def shoot(F, x, e):
    """кадр минуты, которая закончилась на секунде e (номер в ленте)"""
    i = x["i"]; P = F.A["p"]; a = e-60; p = P[i]; w = p[a:e]; w = w[np.isfinite(w)]; z = np.zeros(len(CHN)); c1, c0 = p[e-1], p[a-1]; s1 = x["sg"]/math.sqrt(5)
    if not len(w) or not np.isfinite(c1+c0): return z
    b, s, k = (float(F.A[n][i, a:e].sum()) for n in ("b", "s", "k")); q = b+s; hi, lo = float(w.max()), float(w.min()); r = P[:, e-1]-P[:, a-1]; r5 = P[:, e-1]-P[:, e-301]; g = np.isfinite(r); bt = F.i.get("BTC"); t = F.t0+e; ix = F.A["ix"][i]; pm, p0 = c1-ix[e-1], c0-ix[a-1]
    z[0] = np.clip((c1-c0)/s1, -25, 25); z[1] = np.clip((hi-lo)/s1, 0, 40); z[2] = math.log((q+.02*x["qa"])/x["qa"]); z[3] = b/q-.5 if q > 0 else 0.; z[4] = math.log((k+.02*x["na"])/x["na"])-z[2]; z[5] = np.clip(1e3*np.clip(r[g], -.05, .05).mean(), -20, 20) if g.any() else 0.; z[6] = np.clip(1e3*r[bt], -20, 20) if bt is not None and np.isfinite(r[bt]) else 0.; g5 = np.isfinite(r5); z[7] = float((r5[g5] > 0).mean())-.5 if g5.any() else 0.; z[8] = np.clip(100*pm, -5, 5) if np.isfinite(pm) else np.nan; z[9] = np.clip(1e3*(pm-p0), -20, 20) if np.isfinite(pm+p0) else np.nan; o, l = at5(F, i, t, 0), at5(F, i, t, 1); z[10] = np.clip(100*math.log(o/x["oi0"]), -30, 30) if o > 0 and x["oi0"] > 0 else np.nan; z[11] = np.clip(10*math.log(l/x["ls0"]), -10, 10) if l > 0 and x["ls0"] > 0 else np.nan; z[12] = (c1-lo)/(hi-lo)-.5 if hi > lo else 0.; z[13] = np.clip((c1-x["c5"])/x["sg"], -40, 40); return z
def who(F, x, V, now):
    """то, что не меняется: кто монета, какая ситуация, что было до бури"""
    n = lambda k: V[k] if V.get(k) is not None else np.nan; sg, c = x["sg"], x["c"]; M = F.mb.get(c) or {}; v24 = sum(v[3] for v in list(M.values())[-1440:])*getattr(F, "sh", {}).get(c, 8.); fd = getattr(F, "fd", {}).get(c); nf = fd[0] if fd else 0
    while fd and fd[1] > 0 and nf <= now: nf += fd[1]
    h = (now % 86400)/86400*2*math.pi; cr = getattr(F, "cr", {}).get(c); lp = lambda k: 100*n(k)
    return [x["d"], math.log(sg), math.log(v24+1), cr if cr is not None else np.nan, n("ход15до")/sg, n("ход60до")/sg, n("ход240до")/sg, n("ход1440до")/sg, n("верх1440")/sg, n("низ1440")/sg, n("лонги/шорты"), lp("поз60"), lp("поз1440"), 1e4*n("фандинг"), (nf-now)/3600 if nf else 4., math.sin(h), math.cos(h), getattr(F, "mk24", np.nan)]+[1. if k == x["ситуация"] else 0. for k in range(8)]

# ───────────── думать каждую минуту ─────────────
class Brain:
    def __init__(z, M): z.M = M; z.P = []; z.pas = collections.deque(maxlen=12000); z.T = []; z.R = []; z.done = collections.deque(maxlen=6000); z.rul = collections.deque(maxlen=6000); z.acc = dict.fromkeys(("стрелка", "случайная", "обратная", "правило"), 100.); z.n = 0; z.start = int(time.time()); z.H = []; z.mem = {"старое": 0., "3": 0., "14": 0., "все": 0.}; z.fit = {}; z.use = "старое"; z.nights = 0; z.day = None; z.line = None; z.reel = []; z.turn = collections.deque(maxlen=3000)
def feats(x, lo): S = x["S"]; return np.array([1., lo, (S[17] if np.isfinite(S[17]) else 0.)/5, S[15], S[16], x["d"]], float)
TH0 = np.array([0., 1., 0., 0., 0., 0.])
def chance(B, x, e):
    """ожидаемый ход → честный шанс верха: поправка истории, затем поправка живых дней (если её выбрал следующий день)"""
    a, b = B.M.J["поправка"]; lo = a+b*e/B.M.W; th = B.fit.get(B.use); return (float(sig(th@feats(x, lo))) if th is not None else float(sig(lo))), float(lo)
def think(F, B, x, now, X):
    """новые кадры X → пересмотреть шанс; что сдвинуло: убираю по одной группе и смотрю, насколько шанс был бы другим"""
    M = B.M; x["X"] += [np.asarray(v, np.float32) for v in X]; m = len(x["X"])-PRE-1; A = np.stack(x["X"]); old = x["P"][-1][1] if x["P"] else .5; S = M.full(x["S"]); VX, VS, NM = [A], [S], []
    if m == 0:                                                                                    # первая мысль: что в ней от монеты, дня и самой бури
        for n, k in SGR.items(): s = S.copy(); s[list(k)] = M.MED[list(k)]; VX.append(A); VS.append(s); NM.append(n)
    for n, k in GRP.items():
        Z = A.copy()
        if m == 0: Z[:, list(k)] = M.CM[list(k)]
        else: Z[-1, list(k)] = A[-2, list(k)]                                                     # как будто за эту минуту здесь ничего не изменилось
        VX.append(Z); VS.append(S); NM.append(n)
    E = M.wood(M.snap(np.stack(VX), np.stack(VS), m)); c, lo = chance(B, x, E[0]); D = collections.defaultdict(float)
    for n, v in zip(NM, E[1:]): D[n] += c-chance(B, x, v)[0]
    if M.N: p_, x["h"], g = M.run(M.eye(np.stack(X))[None], x["s_"][None], x.get("h")); net = float(p_[0][0]/max(p_[0][0]+p_[0][1], 1e-9)); x["спец"] = int(np.argmax(g))
    else: net = None
    sgn = c-old; top = sorted(D.items(), key=lambda kv: -kv[1]*(1 if sgn >= 0 else -1))[0]; edge = float(E[0])+(lgt(c)-lo)/max(M.J["поправка"][1], 1e-6)*M.W; s = (1 if edge > 0 else -1) if abs(edge) >= M.th else 0; i = x["i"]; lp = float(F.cur[0][i]); x["P"].append([m, round(c, 4), round(edge, 5), s, top[0], round(float(top[1]), 4), round(lp, 6), None if net is None else round(net, 4)])
    if m in PR: x["q"].append(dict(m=m, t=now, lp=lp, e=round(edge, 5), c=round(c, 4), lo=round(lo, 4), s=s, n=None if net is None else round(net, 4), L=None, S=None))
    for g_ in B.T:                                                                               # стрелка перевернулась, а сделка ещё идёт: пишу, что было бы при выходе
        if g_["id"] == x["id"] and "px" in g_ and "переворот" not in g_ and s == -g_["s"]: q = float(F.bid[i] if g_["s"] > 0 else F.ask[i]); g_["переворот"] = [int(now), m, round(g_["s"]*(q/g_["px"]-1)-COST, 5)]; B.turn.append(g_["id"])
    if s and not x["вошёл"] and not any(g_["c"] == x["c"] for g_ in B.T): x["вошёл"] = 1; B.T.append(deal(F, x, s, c if s > 0 else 1-c, m, now, "стрелка"))
    if m == 15:
        a = lp-x["x0"]
        if abs(a) >= .01 and not any(g_["c"] == x["c"] for g_ in B.R): B.R.append(deal(F, x, 1 if a > 0 else -1, None, m, now, "правило"))
def deal(F, x, s, p, m, now, k): M = MIND[0]; return dict(id=x["id"], c=x["c"], t=x["t"], d=x["d"], s=s, p=p, голос=k, минута=m, ситуация=x["ситуация"], после=now+1., срок=LIM, тейк_=M.W, стоп_=M.W, край=float(F.cur[0][x["i"]]))
MIND = [None]
def wake(F, B, i, r5, ms, seen, now):
    """буря: собрать 30 минут до неё и кадр самой бури, дать первый шанс"""
    c = F.N[i]; d = 1 if r5 > 0 else -1; e = F.last+1; B.n += 1; x = dict(id=f"{c}-{int(now)}", c=c, i=i, t=int(now), d=d, ход=round(r5, 4), ситуация=0, s=0, p=None, мс=None)
    if now-F.tr0 < EARS or e-60*(PRE+1)-301 < 0: NOTE["рано: ещё не слышал получаса"] += 1; return x
    V = W.passport(F, i, now); sg = V["размах5"]; c5 = F.A["p"][i, e-301]
    if sg is None or not np.isfinite(c5): NOTE["нет прошлого"] += 1; return x
    M = F.mb.get(c) or {}; qa = sum(v[3] for v in list(M.values())[-1445:-5])/1440+1; a = max(F.j(F.tr0), 0); K, Q = float(F.A["k"][i, a:e-300].sum()), float((F.A["b"][i, a:e-300]+F.A["s"][i, a:e-300]).sum()); x.update(ситуация=W.situation(V, d), sg=max(sg, 3e-4), qa=qa, na=qa*K/Q+1e-3 if K and Q else 1., oi0=at5(F, i, now-300, 0), ls0=at5(F, i, now-300, 1), c5=float(c5), x0=float(F.cur[0][i]), e0=F.t0+e, X=[], P=[], q=[], вошёл=0, видел=F.t0+e); x["S"] = np.array(who(F, x, V, now), float); x["s_"] = B.M.fix(x["S"]); think(F, B, x, now, [shoot(F, x, e-60*k) for k in range(PRE, -1, -1)]); x["мс"] = round(1e3*(time.time()+F.off-ms/1e3)) if ms else None; B.P.append(x); q = x["P"][-1]; x["s"], x["p"] = q[3], q[1]; return x
def minute(F, B, now):
    """каждую секунду: у кого закончилась минута — новый кадр"""
    for x in B.P:
        m = len(x["X"])-PRE
        if x.get("X") is not None and m <= POST and not x.get("стоп"):
            e = x["e0"]+60*m-F.t0
            if F.last+1 >= e:
                if e < 361 or F.last+1-e > 420 or x["i"] is None: x["стоп"] = 1; NOTE["кино оборвалось"] += 1; continue
                think(F, B, x, now, [shoot(F, x, e)])
def track(F, B, now):
    """раз в минуту: какую границу цена задела первой от каждой меренной минуты"""
    u, dn = math.log(1+B.M.W), math.log(1-B.M.W); o = []
    for x in B.P:
        i, a, b = x["i"], x["видел"]-F.t0, F.last+1; seg = F.A["p"][i, max(a, 0):b] if i is not None else np.zeros(0); base = x["видел"] if a >= 0 else F.t0; x["видел"] = F.t0+b
        for q in x["q"]:
            if q["L"] is not None: continue
            k0 = max(int(q["t"])+1-base, 0); w = seg[k0:]-q["lp"]; iu = np.argmax(w >= u) if (w >= u).any() else 10**9; id_ = np.argmax(w <= dn) if (w <= dn).any() else 10**9; j = min(iu, id_)
            if j < 10**9: r = float(np.exp(w[j])-1); q["L"], q["S"] = (B.M.W, -r) if iu < id_ else (r, B.M.W); q["мин"] = round((base+k0+int(j)-q["t"])/60, 1)
            elif now >= q["t"]+60*LIM: r = float(np.exp(F.cur[0][i]-q["lp"])-1) if i is not None and np.isfinite(F.cur[0][i]) else 0.; q["L"], q["S"], q["мин"] = r, -r, LIM
        if now >= x["t"]+60*(POST+1) and all(q["L"] is not None for q in x["q"]): o.append(x)
    for x in o:
        B.P.remove(x); B.reel.append(x); B.pas.append({k: x[k] for k in ("id", "c", "t", "d", "ход", "ситуация", "q", "P")})
        for q in x["q"]:
            if q["m"] in (0, 5, 15, 30): B.H.append((x["t"], q["m"], *[float(v) for v in feats(x, q["lo"])[1:]], 1. if q["L"] > q["S"] else 0.))
    return o

# ───────────── сделки на бумаге ─────────────
def follow(F, B, now):
    for T, Z in ((B.T, B.done), (B.R, B.rul)):
        for g in [g for g in T if "px" not in g and now >= g["после"]]:
            W.enter(F, B, g, now)
            if "px" not in g: T.remove(g)
        for g in list(T):
            if "px" not in g: continue
            i = F.i.get(g["c"]); s = g["s"]; r = g.get("случ")
            if r and r[2] is None:
                e = W.out(F, r[0], s, r[1], g["тейк_"], g["стоп_"], None, now, g["T"])
                if e: r[2] = round(s*(e[0]/r[1]-1)-COST, 5)
            if i is None:
                if now > g["T"]+600: T.remove(g)
                continue
            q = float(F.bid[i] if s > 0 else F.ask[i]); g["сейчас"] = q; g["худшее"] = round(min(g["худшее"], s*(q/g["px"]-1)), 5); e = W.out(F, g["c"], s, g["px"], g["тейк_"], g["стоп_"], None, now, g["T"])
            if e:
                fu = abs(g["ставка"])*(1 if s*g["ставка"] > 0 else -1)*(now-g["t1"])/28800; raw = s*(e[0]/g["px"]-1); g.update(выход=e[0], почему=e[1], t2=int(now), итог=round(raw-COST-fu, 5), обратная=round(-raw-COST+fu, 5), верно=int(raw > 0)); T.remove(g); z = {k: v for k, v in g.items() if k not in ("после", "край")}; Z.append(z)
                if T is B.T: B.acc["стрелка"] *= 1+STAKE*g["итог"]; B.acc["обратная"] *= 1+STAKE*g["обратная"]
                else: B.acc["правило"] *= 1+STAKE*g["итог"]
    for g in B.done:                                                                             # случайная монета доживает до своей границы сама
        r = g.get("случ")
        if r and r[2] is None:
            e = W.out(F, r[0], g["s"], r[1], g["тейк_"], g["стоп_"], None, now, g["T"])
            if e or now > g["T"]+600: r[2] = round(g["s"]*(e[0]/r[1]-1)-COST, 5) if e else 0.
        if r and r[2] is not None and "случайная" not in g: g["случайная"] = r[2]; B.acc["случайная"] *= 1+STAKE*r[2]

# ───────────── ночь: сколько помнить, решает следующий день ─────────────
def ridge(R, days, now, lam=40.):
    """поправка к слову сети на последних днях; чем меньше опыта, тем ближе к старому мозгу. Четверть часа — один случай"""
    R = [r for r in R if r[0] >= now-86400*days]
    if len({r[0]//900 for r in R}) < 60: return None
    A = np.array([(1., *r[2:7]) for r in R]); y = np.array([r[7] for r in R]); n = collections.Counter(r[0]//900 for r in R); w = np.array([1/n[r[0]//900] for r in R]); t = TH0.copy()
    for _ in range(25): p = sig(A@t); g = A.T@(w*(p-y))+lam*(t-TH0); H = (A*(w*p*(1-p)+1e-9)[:, None]).T@A+lam*np.eye(6); d = np.linalg.solve(H, g); t = t-d
    return t
def loss(R, th):
    A = np.array([(1., *r[2:7]) for r in R]); y = np.array([r[7] for r in R]); n = collections.Counter(r[0]//900 for r in R); w = np.array([1/n[r[0]//900] for r in R]); p = np.clip(sig(A@(TH0 if th is None else th)), 1e-4, 1-1e-4); return float((-w*(y*np.log(p)+(1-y)*np.log(1-p))).sum()/w.sum())
def night(B, now):
    day = int(now)//86400
    if B.day is None: B.day = day
    if day == B.day or now % 86400 < 300: return None
    B.day = day; R = [r for r in B.H if r[0] >= now-86400-300]; E = [g for g in B.done if g["t2"] >= now-86400]
    if len({r[0]//900 for r in R}) >= 20:
        for k in B.mem: B.mem[k] += loss(R, B.fit.get(k))-loss(R, None)
        B.nights += 1
    for k, n in (("3", 3), ("14", 14), ("все", 9999)): B.fit[k] = ridge(B.H, n, now)
    B.use = min(B.mem, key=B.mem.get) if B.nights >= 5 else "старое"; B.H = B.H[-120000:]; K = [c for c in curve(B, now-86400) if c["четвертей"]]; b = max(K, key=lambda c: c["верно"]) if K else None
    B.line = dict(день=time.strftime("%Y-%m-%d", time.gmtime(now-3600)), фильмов=sum(x["t"] >= now-86400 for x in B.pas), сделок=len(E), верно=sum(g["верно"] for g in E), итог=round(sum(g["итог"] for g in E)/len(E), 5) if E else None, минута=b and [b["m"], b["верно"], b["четвертей"]], помнит=B.use, ночей=B.nights); return B.line

# ───────────── счёт и запись ─────────────
def curve(B, since=0, loud=False, net=False):
    """кривая «минута, верных из ста, остаток»: четверть часа — один случай"""
    Q = collections.defaultdict(lambda: collections.defaultdict(list)); o = []
    for x in B.pas:
        if x["t"] >= since:
            for q in x["q"]:
                if q["L"] is not None and (not loud or q["s"]) and (not net or q.get("n") is not None): r = q["L"] if (q["n"] > .5 if net else q["e"] > 0) else q["S"]; Q[q["m"]][x["t"]//900].append((r > 0, r))
    for m in PR: v = [(np.mean([a[0] for a in y]), np.mean([a[1] for a in y])) for y in Q[m].values()]; o.append(dict(m=m, четвертей=len(v), бурь=sum(map(len, Q[m].values())), верно=round(float(np.mean([a[0] for a in v])), 3) if v else None, остаток=round(float(np.mean([a[1] for a in v]))-COST, 5) if v else None))
    return o
def honest(B):
    """говорит — сбылось"""
    o = []
    for lo, hi in ((.5, .52), (.52, .55), (.55, .6), (.6, .7), (.7, 1.01)):
        v = collections.defaultdict(list); [v[x["t"]//900].append((max(q["c"], 1-q["c"]), (q["L"] > q["S"]) == (q["c"] > .5))) for x in B.pas for q in x["q"] if q["L"] is not None and lo <= max(q["c"], 1-q["c"]) < hi]
        if v: o.append([round(float(np.mean([a[0] for y in v.values() for a in y])), 3), round(float(np.mean([np.mean([a[1] for a in y]) for y in v.values()])), 3), len(v)])
    return o
def exam(L, key="итог"):
    q = collections.defaultdict(list); [q[g["t"]//900].append(g) for g in L]; D = collections.defaultdict(list); [D[a//96].append(float(np.mean([g["итог"] for g in v]))) for a, v in q.items()]; m = [x for v in D.values() for x in v]; n = len(m); a = sum(m)/n if n else 0.; se = math.sqrt(sum(sum(x-a for x in v)**2 for v in D.values()))/n if n else 0.; t = a/se if se > 0 else 0.; w = [float(np.mean([g["верно"] for g in v])) for v in q.values()]; rw = [g["случайная"] for g in L if g.get("случайная") is not None]; pr = [g["p"] for g in L if g.get("p")]; r = sum(rw)/len(rw) if rw else None
    return dict(сделок=len(L), четвертей=n, суток=len(D), верно=round(sum(w)/n, 3) if n else None, обещал=round(sum(pr)/len(pr), 3) if pr else None, остаток=round(a, 5), t=round(t, 1), случайная=round(r, 5) if r is not None else None, доказан=bool(n >= 200 and len(D) >= 7 and a > 0 and t >= 2.5 and r is not None and a > r and sum(w)/n > .5+.5/math.sqrt(n)))
def view(F, B, now):
    Q = lambda c: F.cur[0][F.i[c]] if c in F.i else np.nan; o = []; OP = {g["id"]: g for g in B.T if "px" in g}
    for x in sorted((x for x in B.P if x.get("P")), key=lambda x: (-(x["id"] in OP), -(now-x["t"] < 1900), -abs(x["P"][-1][1]-.5)))[:24]:
        q = x["P"][-1]; g = OP.get(x["id"]); k = W.WHO.get((x["ситуация"], x["d"]), "—"); z = float(Q(x["c"]))
        o.append(dict(id=x["id"], c=x["c"], t=x["t"], d=x["d"], ход=x["ход"], ситуация=W.SN[x["ситуация"]], кто=k, минута=q[0], идёт=now-x["t"] < 60*(POST+1), s=q[3], шанс=q[1], был=x["P"][-2][1] if len(x["P"]) > 1 else None, сдвинуло=[q[4], q[5]], после=round(z-x["x0"], 4) if np.isfinite(z) else None, путь=[a[1] for a in x["P"]], сделка={k_: g[k_] for k_ in ("s", "p", "минута", "px", "тейк", "стоп", "T", "t1", "сейчас", "худшее", "переворот") if k_ in g} if g else None))
    pub = lambda g: {k: v for k, v in g.items() if k in ("id", "c", "t", "t1", "t2", "d", "s", "p", "минута", "px", "тейк", "стоп", "T", "выход", "почему", "итог", "случайная", "обратная", "верно", "худшее", "переворот", "сейчас")}; L = list(B.done); tv = [g["переворот"][2]-g["итог"] for g in L if "переворот" in g]
    return dict(t=int(now), начало=B.start, монет=len(F.N), фильмов=B.n, досмотрено=len(B.pas), сутки=sum(x["t"] > now-86400 for x in list(B.pas)+B.P), граница=B.M.W, порог=B.M.th, стрелки=o, открытые=[pub(g) for g in B.T if "px" in g][::-1][:30], закрытые=[pub(g) for g in L[-40:]][::-1], экзамен=exam(L), правило=exam(list(B.rul)), счета={k: round(v, 3) for k, v in B.acc.items()}, кривая=curve(B), кривая_громких=curve(B, 0, True), кривая_сети=curve(B, 0, False, True), честность=honest(B), переворот=[len(tv), round(float(np.mean(tv)), 5) if tv else None], память=dict(помнит=B.use, ночей=B.nights, счёт={k: round(v/max(B.nights, 1), 5) for k, v in B.mem.items()}), день=B.line, история=B.M.J.get("история"), сбои=dict(NOTE), пульс=F.got, проверка=health(B), услышал=F.heard, свечи=F.cand, доля_binance=getattr(F, "sh_n", None))
def health(B):
    """органы чувств целы? доля пустых и средний кадр против истории (в ветке записи, на страницу не идёт)"""
    X = [x for x in B.P if x.get("X")][-120:]
    if len(X) < 5: return {}
    A = np.concatenate([np.stack(x["X"]) for x in X]); S = np.stack([x["S"] for x in X]); M = B.M; o = {n: [round(float(np.isnan(A[:, i]).mean()), 2), round(float(np.nanmean((A[:, i]-M.CM[i])/M.CD[i])), 2), round(float(np.nanstd(A[:, i])/M.CD[i]), 2)] if np.isfinite(A[:, i]).any() else [1., None, None] for i, n in enumerate(CHN)}; o.update({n: [round(float(np.isnan(S[:, i]).mean()), 2), round(float(np.nanmean((S[:, i]-M.SM[i])/M.SD[i])), 2)] if np.isfinite(S[:, i]).any() else [1., None] for i, n in enumerate(M.J["кто"])}); return o
def post(o): W.sh("mkdir -p /tmp/st"); open("/tmp/st/movie.json", "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False, default=float).replace("NaN", "null")); t = W.sh("rm -f /tmp/st/ix; GIT_INDEX_FILE=/tmp/st/ix git update-index --add --cacheinfo 100644,$(git hash-object -w /tmp/st/movie.json),movie.json && GIT_INDEX_FILE=/tmp/st/ix git write-tree").stdout.strip(); c = W.sh(f"git commit-tree {t} -m 'стрелка'").stdout.strip(); NOTE["запись не ушла"] += W.sh(f"git push -q -f origin {c}:refs/heads/{W.ST}").returncode != 0
def save(F, B): os.makedirs("state", exist_ok=True); d = {k: v for k, v in B.__dict__.items() if k != "M"}; pickle.dump(dict(B=d, N=F.N, t0=F.t0, A=F.A, last=F.last, tr0=F.tr0, sh=getattr(F, "sh", None), fd=getattr(F, "fd", None), sh_n=getattr(F, "sh_n", 0), sh_t=getattr(F, "sh_t", 0)), open(W.STATE+".n", "wb")); os.replace(W.STATE+".n", W.STATE)
def journal(B, D):
    """кино каждой бури — в ветку: на нём мозг будет расти"""
    R, B.reel = B.reel, []
    if not R and not D: return
    os.makedirs("log", exist_ok=True); n = f"{time.strftime('%Y-%m-%d_%H%M', time.gmtime())}_{os.environ.get('GITHUB_RUN_ID', '0')}"
    if R: z = lambda x: np.concatenate([np.stack(x["X"]), np.full((PRE+POST+1-len(x["X"]), len(CHN)), np.nan, np.float32)]); np.savez_compressed(f"log/{n}_kino.npz", X=np.stack([z(x) for x in R]).astype(np.float16), S=np.stack([x["S"] for x in R]).astype(np.float32), id=np.array([x["id"] for x in R]), путь=np.array([json.dumps(x["P"], ensure_ascii=False) for x in R]), исход=np.array([json.dumps(x["q"]) for x in R]), CHN=np.array(CHN))
    if D: open(f"log/{n}_deal.jsonl", "a", encoding="utf-8").writelines(json.dumps(x, ensure_ascii=False, default=float)+"\n" for x in D)
    W.sh("git add log; git commit -qm 'стрелка: кино бурь'")
    for _ in range(4):
        if W.sh(f"git pull -q --rebase -X theirs origin {W.BR} && git push -q origin HEAD:{W.BR}").returncode == 0: return
        W.sh("git rebase --abort"); time.sleep(3)
async def live(F, B, end):
    L = asyncio.get_running_loop(); m = int(time.time())//60; n5 = m//5; tp = tj = time.time(); nd = B.done[-1]["t2"] if B.done else 0; busy = set(); GO = W.GO
    def bg(k, fn, *a):
        if k not in busy: busy.add(k); L.run_in_executor(W.EX2, lambda: (run_(fn, *a), busy.discard(k)))
    while time.time() < end and GO[0]:
        await asyncio.sleep(max(.05, 1.02-time.time() % 1)); now = time.time(); F.tick()
        try:
            follow(F, B, now); minute(F, B, now)
            if int(now)//60 != m:
                m = int(now)//60; W.minute(F, now); track(F, B, now); night(B, now)
                if m//5 != n5: n5 = m//5; bg("позиции", W.stats, F); bg("свечи", W.candles_match, F); bg("мир", world, F, now)
                if now-tp > 55: tp = now; o = view(F, B, now); bg("запись", post, o)
                if m % 5 == 0: save(F, B)
                if m % 15 == 0: print(time.strftime("%H:%M", time.gmtime()), "фильмов", B.n, "идёт", len(B.P), "досмотрено", len(B.pas), "сделок открыто", len(B.T), "закрыто", len(B.done), "сообщений", F.got, dict(NOTE), flush=True)
                if now-getattr(F, "sh_t", 0) > 86400: F.sh_t = now; bg("доли", shares, F, now)
                if now-tj > 3600: tj = now; D = [g for g in B.done if g["t2"] > nd]; nd = max([nd]+[g["t2"] for g in D]); bg("журнал", journal, B, D); save(F, B); F.off = await L.run_in_executor(W.EX2, W.clock)
            if now-F.seen > 90: NOTE["тишина в потоке"] += 1; F.seen = now
        except Exception as e: NOTE["секунда "+type(e).__name__] += 1; print("секунда:", repr(e)[:300], flush=True)
    GO[0] = 0; D = [g for g in B.done if g["t2"] > nd]; journal(B, D); save(F, B); post(view(F, B, time.time()))
FREE = (W.stats, world, shares)
def run_(fn, *a):
    try:
        if fn in FREE: return fn(*a)
        with W.GL: fn(*a)
    except Exception as e: NOTE["фон "+type(e).__name__] += 1; print("фон:", repr(e)[:200], flush=True)
def main():
    W.sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time()+W.SEC; M = MIND[0] = Mind(); B = Brain(M); old = None
    signal.signal(signal.SIGTERM, lambda *a: W.GO.__setitem__(0, 0)); signal.signal(signal.SIGINT, lambda *a: W.GO.__setitem__(0, 0))
    try: old = pickle.load(open(W.STATE, "rb")); B.__dict__.update(old["B"]); print("продолжаю: фильмов", B.n, "сделок", len(B.done))
    except Exception as e: print("с нуля:", repr(e)[:80])
    N, mult = W.universe(); N = sorted(set(N) | {g["c"] for g in B.T+B.R if g["c"] in mult} | {x["c"] for x in B.P if x["c"] in mult}); F = W.Feed(N, mult); F.off = W.clock(); print("монет", len(N), "часы", round(F.off, 3), flush=True)
    if old:
        k = F.t0-old["t0"]
        for c in N:
            if c in old["N"] and 0 <= k < W.CAP:
                a, b = F.i[c], old["N"].index(c)
                for n in W.Feed.KEYS: v = old["A"][n][b, k:]; v = v[:max(old["last"]+1-k, 0)]; F.A[n][a, :len(v)] = v
        gap = F.j()+k-old["last"]
        if 0 <= k < W.CAP and gap < 600: F.born, F.tr0 = 0, old.get("tr0", F.tr0)
        F.sh, F.fd, F.sh_n, F.sh_t = old.get("sh") or {}, old.get("fd") or {}, old.get("sh_n", 0), old.get("sh_t", 0)
        for x in B.P: x["i"] = F.i.get(x["c"])
        B.P = [x for x in B.P if x["i"] is not None]
    W.backfill(F); F.last = F.j()-1; world(F, time.time())
    if old and F.born == 0: deaf(F, old["last"]+1-k)
    if time.time()-getattr(F, "sh_t", 0) > 86400 or not getattr(F, "sh", None): shares(F, time.time()); F.sh_t = time.time()
    print("готов за", round(time.time()-end+W.SEC), "с; долей Binance", getattr(F, "sh_n", 0), flush=True); W.wake = wake
    async def go(): t = asyncio.create_task(W.listen(F, B)); await live(F, B, end); t.cancel()
    asyncio.run(go())
if __name__ == "__main__": main()
