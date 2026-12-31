"""«ТИХИЙ СКАЛЬП» НА БУМАГЕ. Ставит бумажные лимитные заявки по живому стакану Gate, смотрит на погоду и снимает их перед бурей. Настоящих заявок не ставит, ключей нет.
Исполнение как на истории (PREREG_CALM.md): заявка доходит и снимается за 0,3 с, стоит в конце очереди, исполняется, только если сделка прошла хуже её цены или до неё дошла очередь."""
import asyncio, collections, glob, json, math, os, pickle, signal, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import netwx as W
G = "https://api.gateio.ws/api/v4/futures/usdt"; S = requests.Session(); S.headers["User-Agent"] = "skin_monitor paper research"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=24, pool_maxsize=24))
MK, TK, LAT = 2e-4, 5e-4, .3; BR, ST = "claude/calm-live", "claude/calm-state"; SEC = int(os.environ.get("SEC", "19800")); PART = os.environ.get("PART", "p0"); STATE = "state/calm2.pkl"; EX = ThreadPoolExecutor(16); LOCK = threading.RLock(); NOTE = collections.Counter(); INF = 1e18
CF = json.load(open(os.path.join(HERE, "cfg.json"))); NETS = CF["сети"]; UNIT = CF["заявка_$"]; f = lambda x: float(x or 0)
def js(p, tries=3, **q):
    for i in range(tries):
        try:
            r = S.get(f"{G}/{p}", params=q, timeout=15)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
        except Exception: pass
        time.sleep(.6*(i+1))
    NOTE["нет ответа"] += 1; return None
class Ord:
    __slots__ = ("px", "live", "dead", "qa", "arr", "jq")
    def __init__(z, px, live): z.px, z.live, z.dead, z.qa, z.arr, z.jq = px, live, INF, 0., False, False
class Sea:
    """стакан и сделки одной монеты; цены — в шагах"""
    def __init__(z, c, tick, qm, mn, trad): z.c, z.tick, z.qm, z.mn, z.trad = c, tick, qm, mn, trad; z.b = z.a = -1; z.B = z.A = 0.; z.pB = z.pA = 0.; z.pb = z.pa = -1; z.t = 0.; z.mid = collections.deque(maxlen=8); z.al = 0.; z.last = 0.; z.lid = 0; z.W0 = z.WP = None; z.fund = (0, 0.); z.nets = []; z.sg = 0; z.tt = collections.deque(maxlen=240)
    def see(z, now): return z.b > 0 and z.a > z.b and now-z.t < 120
class Net:
    """одна бумажная сеть: монета × набор правил"""
    def __init__(z, sea, k): z.s, z.k, z.cf = sea, k, NETS[k]; z.o = {1: [], -1: []}; z.inv = 0.; z.reset(); z.tk = INF
    def reset(z): z.cost = z.fee = z.fnd = z.q0 = 0.; z.tin = 0.; z.sp = 0.; z.w = None; z.px0 = 0.; z.ff = 0
    def unit(z): s = z.s; p = s.b*s.tick*s.qm; return max(round(UNIT/(p*s.mn)), 1)*s.mn if p > 0 else 0.
    def drop(z): z.o = {1: [], -1: []}
    def trade(z, now, p, q):
        """сделка: p — шаг цены, q > 0 купили по рынку"""
        d = -1 if q > 0 else 1; v = abs(q); s = z.s
        for o in z.o[d]:
            if not o.arr or o.dead <= now: continue
            u = z.unit(); rem = abs(z.inv) if z.inv*d < 0 else u-abs(z.inv)
            if rem <= 0: continue
            x = 0.
            thr = (p < o.px) if d > 0 else (p > o.px)
            if thr and not o.jq: x = min(rem, v)
            elif p == o.px or thr:
                o.qa -= v
                if o.qa < 0: x = min(rem, -o.qa); o.qa = 0.
            if x > 0: z.fill(now, d, x, o.px, 0)
            if z.inv == 0 and z.tin == 0: break
    def fill(z, now, d, x, px, how):
        s = z.s; pr = px*s.tick; fee = TK if how else MK
        if z.inv == 0: z.reset(); z.tin = now; z.px0 = pr; z.sp = 1e4*(s.a-s.b)/((s.a+s.b)/2) if s.a > s.b > 0 else 0.; z.w = s.WP; z.w0 = s.W0
        if z.inv*d >= 0: z.q0 += x
        z.inv += d*x; z.cost += d*x*pr*s.qm; z.fee += fee*x*pr*s.qm
        if abs(z.inv) < 1e-9:
            usd = z.q0*z.px0*s.qm; net = -z.cost-z.fee-z.fnd; SEA.done(dict(k=z.k, c=s.c, t=int(z.tin), T=int(now), s=-d, вход=float(f"{z.px0:.7g}"), выход=float(f"{pr:.7g}"), usd=round(usd, 3), итог=round(net, 6), бп=round(1e4*net/usd, 2), комиссия=round(z.fee, 6), фандинг=round(z.fnd, 6), рынком=int(how), ширина=round(z.sp, 1), размах=round(z.w or 0, 1))); z.inv = 0.; z.tk = INF; z.reset(); z.drop()
    def step(z, now, alarm):
        s = z.s; cf = z.cf; see = s.see(now)
        for d in (1, -1): z.o[d] = [o for o in z.o[d] if o.dead > now]
        if not see: return
        for d in (1, -1):
            best, sz, osz = (s.b, s.B, s.pB if s.pb == s.b else INF) if d > 0 else (s.a, s.A, s.pA if s.pa == s.a else INF)
            for o in list(z.o[d]):
                if not o.arr and o.live <= now:
                    if (o.px >= s.a) if d > 0 else (o.px <= s.b): z.o[d].remove(o); continue
                    o.arr = True; o.qa = sz if o.px == best else (0. if (o.px-best)*d > 0 else INF)
                    if cf.get("перебивают") and (o.px-best)*d > 0: o.jq = True; o.qa = sz
                elif o.arr and not o.jq: o.qa = min(o.qa, osz) if o.px == best else (0. if (o.px-best)*d > 0 else o.qa)      # отмены впереди засчитываю с опозданием на полсекунды: иначе одна сделка сократила бы очередь дважды
        if z.inv and s.fund[0] and z.tin < s.fund[0] <= now and z.ff != s.fund[0]: z.ff = s.fund[0]; z.fnd += z.inv*(s.a+s.b)/2*s.tick*s.qm*s.fund[1]
        if z.inv and z.tk == INF and now-z.tin >= cf["срок"]: z.tk = now+LAT
        if z.inv and now >= z.tk:
            d = -1 if z.inv > 0 else 1; p = s.b if z.inv > 0 else s.a; sz = s.B if z.inv > 0 else s.A; over = max(abs(z.inv)/max(sz, 1e-9)-1, 0.); z.fill(now, d, abs(z.inv), p+d*min(over, .05*p), 1); return
        sp = s.a-s.b; bps = 1e4*sp/((s.a+s.b)/2); w = {0: 0., 1: s.W0, 2: s.WP}[cf["погода"]]; D = 0
        op = w is not None and now > s.al_until(cf, alarm) and STOP[0] > now+30 and z.ok()
        if cf.get("глубина"): op = op and (not cf.get("тише") or s.WP <= cf["тише"]*s.W0); D = int((w or 0)*cf["глубина"]*1e-4*s.b)
        else: op = op and bps >= cf.get("ширина", 5.) and bps >= cf["порог"]*(w or 0)
        z.open = bool(op)
        for d in (1, -1):
            O = z.o[d]
            if len(O) > 1: continue
            cur = O[0] if O else None; best, oth = (s.b, s.a) if d > 0 else (s.a, s.b); want = (z.inv*d < 0) if z.inv else (op and not (cf["сторона"] and s.sg*d < 0))
            if z.tk != INF: want = False
            tgt = best+d if cf["вид"] == 1 and sp >= 2 else best
            if cur and cf["вид"] == 1 and cur.arr and (cur.px-best)*d >= 0 and cur.px == best and (s.B if d > 0 else s.A) == 0: tgt = cur.px
            if D and not z.inv: tgt = best-d*D; tgt = cur.px if cur and abs(cur.px-tgt) <= D/2 else tgt
            if cur and want and cur.px == tgt: continue
            if cur: cur.dead = min(cur.dead, now+LAT)
            if want: O.append(Ord(tgt, now+LAT))
    def ok(z): return z.s.c in SEA.allow[z.k] if z.k in SEA.allow else True
def _al(s, cf, alarm): return max(s.al, alarm if not s.trad else 0.)+60 if cf["тревога"] else 0.
Sea.al_until = _al
class Book:
    """счёт и журнал"""
    def __init__(z): z.R = collections.deque(maxlen=4000); z.new = []; z.day = {}; z.tot = {}; z.allow = {}; z.coin = {}
    def add(z, g):
        d = time.strftime("%Y-%m-%d", time.gmtime(g["T"]+10800)); usd = g["usd"]
        for A in (z.tot.setdefault(g["k"], z.zero()), z.day.setdefault(g["k"], {}).setdefault(d, z.zero()), z.coin.setdefault(g["k"], {}).setdefault(g["c"], z.zero())):
            A["n"] += 1; A["итог"] += g["итог"]; A["$"] += usd; A["плюс"] += g["итог"] > 0; A["рынком"] += g["рынком"]; A["комиссия"] += g["комиссия"]
            if g["бп"] < A["худшая"]: A["худшая"] = g["бп"]; A["худ_монета"] = g["c"]
            if g["итог"] < A.get("худшая_$", 0.): A["худшая_$"] = g["итог"]
    def zero(z): return {"n": 0, "итог": 0., "$": 0., "плюс": 0, "рынком": 0, "комиссия": 0., "худшая": 0., "худ_монета": "", "худшая_$": 0.}
    def done(z, g): g["id"] = f"{g['k']}-{g['c']}-{g['t']}-{g['T']}"; z.R.append(g); z.new.append(g); z.add(g)
SEA = Book(); STOP = [INF]; SE = {}; BT = collections.deque(maxlen=12); ALB = [0.]
def tickn(x, tick): return round(f(x)/tick)
async def feed(names, end):
    import websockets
    cs = [c+"_USDT" for c in names]
    while time.time() < end:
        try:
            async with websockets.connect("wss://fx-ws.gateio.ws/v4/ws/usdt", ping_interval=15, max_size=None, open_timeout=20, max_queue=None) as w:
                t = int(time.time())
                for ch in ("futures.trades", "futures.book_ticker"):
                    for k in range(0, len(cs), 30): await w.send(json.dumps({"time": t, "channel": ch, "event": "subscribe", "payload": cs[k:k+30]}))
                await asyncio.sleep(1); EX.submit(fillgap)
                while time.time() < end:
                    m = json.loads(await asyncio.wait_for(w.recv(), 40))
                    if m.get("event") != "update": continue
                    r = m["result"]
                    with LOCK:
                        if m["channel"] == "futures.book_ticker":
                            s = SE.get(r["s"][:-5])
                            if s: s.b = tickn(r["b"], s.tick) if f(r["b"]) else -1; s.a = tickn(r["a"], s.tick) if f(r["a"]) else -1; s.B, s.A = f(r["B"]), f(r["A"]); s.t = time.time(); LAG.append(time.time()-r["t"]/1e3)
                        elif m["channel"] == "futures.trades":
                            for x in r: ontrade(x)
        except Exception as e: NOTE["лента оборвалась"] += 1; print("лента:", repr(e)[:120], flush=True); await asyncio.sleep(2)
LAG = collections.deque(maxlen=3000)
def ontrade(x):
    s = SE.get(x["contract"][:-5]); i = int(x["id"])
    if not s or i <= s.lid: return
    s.lid = i; p = tickn(x["price"], s.tick); q = f(x["size"]); s.tt.append(f(x.get("create_time_ms")) / 1e3 if f(x.get("create_time_ms")) > 1e11 else f(x.get("create_time_ms") or x["create_time"])); s.last = time.time(); GOT[0] += 1; now = time.time()
    for n in s.nets: n.trade(now, p, q)
GOT = [0]
def fillgap():
    """после обрыва ленты досчитываю пропущенные сделки по монетам, где стоят заявки"""
    with LOCK: L = [s for s in SE.values() if s.lid and any(n.inv or n.o[1] or n.o[-1] for n in s.nets)]
    for s in L:
        r = js("trades", contract=s.c+"_USDT", limit=1000)
        with LOCK:
            for x in sorted(r or [], key=lambda x: int(x["id"])): ontrade(x)
class Wx:
    """погода по минутным свечам"""
    def __init__(z, names): z.N = names; z.mod = pickle.load(open(os.path.join(HERE, "wx.pkl"), "rb"))["mod"]; z.C = {}
    def pull(z, c, n):
        r = js("candlesticks", contract=c+"_USDT", interval="1m", limit=n) or []; d = z.C.setdefault(c, {}); [d.__setitem__(int(x["t"]), (f(x["o"]), f(x["h"]), f(x["l"]), f(x["c"]), f(x["v"]))) for x in r if f(x["c"]) > 0]
        for t in [t for t in d if t < time.time()-1700*60]: del d[t]
    def base(z, c, m):
        """m — последняя закрытая минута"""
        d = z.C.get(c) or {}; t = np.arange(m-1560*60, m+1, 60); O = np.array([d.get(int(x), (np.nan,)*5) for x in t]); ok = np.isfinite(O[:, 3])
        if ok.sum() < 300: return None
        j = np.maximum.accumulate(np.where(ok, np.arange(len(t)), -1)); k = np.argmax(ok); j = np.where(j < 0, k, j); cl = O[j, 3]; O[~ok, :4] = cl[~ok][:, None]; O[~ok, 4] = 0; return W.base(O)
    def minute(z, m, first=False):
        list(EX.map(lambda c: z.pull(c, 1600 if first or len(z.C.get(c) or {}) < 200 else 4), z.N)); B = z.base("BTC", m)
        if B is None: return
        X, cs = [], []
        for c in z.N:
            R = z.base(c, m)
            if R is None: continue
            X.append(W.feats({k: v[-1:] for k, v in R.items()}, {k: v[-1:] for k, v in B.items()}, np.array([m+60]), int(SE[c].trad))[0]); cs.append((c, float(R["W0"][-1])))
        p = np.expm1(z.mod.predict(np.stack(X)))
        with LOCK:
            for (c, w0), q in zip(cs, p): SE[c].W0, SE[c].WP = w0, float(q)
            z.b0 = float(B["W0"][-1])
def funding(names):
    for x in js("contracts") or []:
        c = x["name"][:-5]
        if c in SE:
            with LOCK: SE[c].fund = (int(x["funding_next_apply"]), f(x["funding_rate"])) if int(x["funding_next_apply"]) > time.time() or not SE[c].fund[0] else SE[c].fund
def pick():
    """какие монеты: обычная ширина от порога и оборот от 0,3 млн $; список — раз в часть, по живому рынку"""
    C = {x["name"][:-5]: x for x in js("contracts") or [] if x["name"].endswith("_USDT") and not x.get("in_delisting") and x.get("status") == "trading"}; A = collections.defaultdict(list); V = {}
    for _ in range(8):
        for x in js("tickers") or []:
            b, a = f(x.get("highest_bid")), f(x.get("lowest_ask")); c = x["contract"][:-5]
            if b and a > b: A[c].append(2e4*(a-b)/(a+b)); V[c] = f(x.get("volume_24h_quote"))
        time.sleep(4)
    L = sorted((c for c in C if c in A and V[c] >= (CF["оборот_акций_млн"] if C[c].get("contract_type") else CF["оборот_млн"])*1e6 and np.median(A[c]) >= CF["ширина_от"] and f(C[c]["quanto_multiplier"])*f(C[c]["last_price"])*f(C[c].get("order_size_min") or 1) <= UNIT*1.3), key=lambda c: -V[c]); tr = [c for c in L if C[c].get("contract_type")][:CF["акций"]]; return C, tr+[c for c in L if not C[c].get("contract_type")][:CF["монет"]]
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
class Post:
    def __init__(z): z.busy = threading.Lock(); sh(f"rm -rf /tmp/st && git clone -q --depth 1 --branch {BR} $(git remote get-url origin) /tmp/st && cd /tmp/st && git config --local --add http.https://github.com/.extraheader \"$(cd {os.getcwd()} && git config --get-regexp 'http.*extraheader' | head -1 | cut -d' ' -f2-)\" && git config user.name research-bot && git config user.email research-bot@users.noreply.github.com && git checkout -q --orphan st && git rm -rfq .")
    def live(z, d):
        if not z.busy.acquire(False): return
        def go():
            try:
                json.dump(d, open("/tmp/st/calm.json", "w", encoding="utf-8"), ensure_ascii=False); r = sh(f"cd /tmp/st && git add calm.json && (git commit -q --amend -m calm || git commit -q -m calm) && git push -q -f origin HEAD:{ST}")
                if r.returncode: NOTE["запись не ушла"] += 1; print("push:", r.stderr[-200:], flush=True)
            finally: z.busy.release()
        EX.submit(go)
    def log(z, X):
        if not X: return
        os.makedirs("log", exist_ok=True)
        with open(f"log/{time.strftime('%Y-%m-%d', time.gmtime())}_{PART}.jsonl", "a", encoding="utf-8") as h: h.writelines(json.dumps(g, ensure_ascii=False)+"\n" for g in X)
        sh("git add log; git commit -qm 'тихий скальп: журнал'")
        for _ in range(4):
            if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
            sh("git rebase --abort"); time.sleep(3)
def metronome(t, tol=.010):
    """доля сделок робота-метронома: до одной из четырёх соседних сделок ровно целое число секунд от 1 до 6. У живых рынков бывает 1–5%, при случайном совпадении до 9%"""
    t = np.sort(np.array(t)); r = np.zeros(len(t), bool)
    for j in range(1, 5): d = t[j:]-t[:-j]; ok = (d > .9) & (d < 6.1) & (np.abs(d-np.round(d)) <= tol); r[j:] |= ok; r[:-j] |= ok
    return float(r.mean())
def dump():
    now = time.time(); rd = lambda A: {k: (round(v, 5) if isinstance(v, float) else v) for k, v in A.items()}; o = {}
    with LOCK:
        for k, cf in NETS.items():
            N = [n for s in SE.values() for n in s.nets if n.k == k]; H = [n for n in N if n.inv]; mt = sum(n.inv*(n.s.b if n.inv > 0 else n.s.a)*n.s.tick*n.s.qm*(1-TK*np.sign(n.inv))-n.cost-n.fee-n.fnd for n in H if n.s.b > 0)
            o[k] = dict(имя=cf["имя"], где=cf.get("где", "все"), правила=cf, всего=rd(SEA.tot.get(k, SEA.zero())), дни={d: rd(a) for d, a in sorted(SEA.day.get(k, {}).items())[-40:]}, сетей=len(N), стоит=sum(bool(n.o[1] or n.o[-1]) and not n.inv for n in N), ждёт_выхода=len(H), вложено=round(sum(abs(n.inv)*n.px0*n.s.qm for n in H), 2), на_руках=round(float(mt), 4), монеты=sorted(([c, a["n"], round(a["итог"], 4), round(a["$"], 1)] for c, a in SEA.coin.get(k, {}).items()), key=lambda x: -x[1])[:60])
        M_ = {q: [(round(metronome(s.tt), 3), s.c) for s in SE.values() if s.trad == q and len(s.tt) >= 60] for q in (True, False)}; ro = {("акции" if q else "крипта"): dict(рынков=len(v), середина=round(float(np.median([x[0] for x in v])), 3), больше_трети=[x[1] for x in sorted(v, reverse=True) if x[0] > .3][:20]) for q, v in M_.items() if v}
        W_ = sorted(((s.WP/max(s.W0, 1), s.c, round(s.WP, 1), round(s.W0, 1), round(2e4*(s.a-s.b)/(s.a+s.b), 1) if s.a > s.b > 0 else None) for s in SE.values() if s.WP and s.nets), key=lambda x: x[0])
        return dict(t=int(now), версия="тихий скальп 1", начало=CF["начало"], решение=CF["решение"], сети=o, монет=len(SE)-1, сделок_в_ленте=GOT[0], задержка_ленты=round(float(np.median(LAG)), 3) if LAG else None, последние=list(SEA.R)[-60:][::-1], метроном=ro, тихо=[x[1:] for x in W_[:8]], бурно=[x[1:] for x in W_[::-1][:8]], тревога_биткоина=round(now-ALB[0]) if ALB[0] else None, заявка=UNIT, сбои=dict(NOTE))
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time()+SEC; C, L = pick(); print("монет", len(L), L[:20], flush=True); old = {}
    try: old = pickle.load(open(STATE, "rb"))
    except Exception as e: print("с нуля:", repr(e)[:80])
    hold = {c for c, k, *_ in old.get("inv", [])}; names = ["BTC"]+[c for c in dict.fromkeys(list(L)+sorted(hold)) if c in C and c != "BTC"]
    for c in names: x = C[c]; SE[c] = Sea(c, f(x["order_price_round"]), f(x["quanto_multiplier"]), f(x.get("order_size_min") or 1), bool(x.get("contract_type")))
    for c in L:
        if c != "BTC": SE[c].nets = [Net(SE[c], k) for k, q in NETS.items() if q.get("где", "все") in ("все", "акции" if SE[c].trad else "крипта")]
    seen = set()
    for n in sorted(glob.glob("log/*.jsonl")):
        for l in open(n, encoding="utf-8"):
            try: g = json.loads(l)
            except Exception: continue
            if g["id"] not in seen: seen.add(g["id"]); SEA.R.append(g); SEA.add(g)
    for g in old.get("new", []):
        if g["id"] not in seen: SEA.R.append(g); SEA.new.append(g); SEA.add(g)
    for c, k, st in old.get("inv", []):
        n = next((n for n in SE[c].nets if n.k == k), None) if c in SE and k in NETS else None
        if c in SE and k in NETS and n is None: n = Net(SE[c], k); SE[c].nets.append(n); n.ok = lambda: False
        if n: [setattr(n, a, v) for a, v in st.items()]
    SEA.allow = allow(); print("из журнала", len(seen), "остатков", len(old.get("inv", [])), flush=True); wx = Wx(names); m = int(time.time())//60*60-60; wx.minute(m, True); funding(names); print("погода есть у", sum(s.WP is not None for s in SE.values()), flush=True)
    threading.Thread(target=lambda: asyncio.run(feed(names, end)), daemon=True).start(); post = Post(); STOP[0] = end-40; last = m; job = None; tp = tl = tf = time.time(); go = True
    def bye(*a): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye); tk = 0
    def save():
        os.makedirs("state", exist_ok=True)
        with LOCK: iv = [(n.s.c, n.k, {a: getattr(n, a) for a in ("inv", "cost", "fee", "fnd", "q0", "tin", "sp", "w", "px0", "ff")}) for s in SE.values() for n in s.nets if n.inv]
        pickle.dump(dict(inv=iv, new=list(SEA.new)), open(STATE+".n", "wb")); os.replace(STATE+".n", STATE)
    while time.time() < end and go:
      try:
        now = time.time(); tk += 1
        with LOCK:
            b = SE["BTC"]
            if b.a > b.b > 0:
                BT.append(math.log((b.a+b.b)/2))
                if len(BT) == BT.maxlen and abs(BT[-1]-BT[-11])*1e4 >= .5*max(getattr(wx, "b0", 9.), 3): ALB[0] = now
                bs = np.sign(BT[-1]-BT[-11]) if len(BT) == BT.maxlen and abs(BT[-1]-BT[-11])*1e4 >= .25*max(getattr(wx, "b0", 9.), 3) else 0
            for s in SE.values():
                if not s.nets: continue
                if s.see(now):
                    x = math.log((s.a+s.b)/2); s.mid.append(x)
                    if len(s.mid) >= 7 and abs(x-s.mid[-7])*1e4 >= .5*max(s.W0 or 10, 5): s.al = now
                    im = s.B/(s.B+s.A+1e-9); s.sg = int(bs) if bs and not s.trad else (1 if im >= .8 else -1 if im <= .2 else 0)
                for n in s.nets: n.step(now, ALB[0])
                s.pb, s.pa, s.pB, s.pA = s.b, s.a, s.B, s.A
        m = int(now)//60*60-60
        if job and job.done():
            if job.exception(): NOTE["погода: сбой"] += 1; print("погода:", repr(job.exception())[:200], flush=True)
            job = None
        if job is None and m > last and now % 60 > 1: last = m; job = EX.submit(wx.minute, m)
        if now-tf > 600: tf = now; EX.submit(funding, names)
        if now-tp >= 20: tp = now; post.live(dump()); save()
        if now-tl >= 1200:
            tl = now
            with LOCK: X, SEA.new = SEA.new, []
            save(); EX.submit(post.log, X); SEA.allow = allow(); print(time.strftime("%H:%M:%S", time.gmtime()), {k: (a["n"], round(a["итог"], 3)) for k, a in SEA.tot.items()}, "лента", GOT[0], dict(NOTE), flush=True)
        time.sleep(max(.02, .5-(time.time()-now)))
      except KeyboardInterrupt: print("останавливают: сохраняю", flush=True); go = False
    with LOCK: X, SEA.new = SEA.new, []
    save(); post.log(X); post.live(dump()); time.sleep(6)
def allow():
    """отбор монет: список с истории и живой счёт самой бумаги"""
    o = {}
    for k, cf in NETS.items():
        q = cf.get("отбор")
        if not q: continue
        A = SEA.coin.get(k, {}); o[k] = {c for c in q["список"] if not (c in A and A[c]["n"] >= q["после"] and A[c]["итог"] < 0)}
    return o
if __name__ == "__main__": main()
