"""«ЖИВАЯ СДЕЛКА» НА БУМАГЕ. Входит по ясной причине, следит за причиной каждую секунду, рядом считает ту же сделку без живого выхода. Настоящих сделок не открывает, ключей нет.
Правила — PREREG_DEAL.md. Открытые данные Gate, OKX, спот Binance, Hyperliquid (через службу «Сейчас»)."""
import asyncio, bisect, collections, glob, io, json, math, os, pickle, signal, subprocess, sys, threading, time, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
G = "https://api.gateio.ws/api/v4/futures/usdt"; S = requests.Session(); S.headers["User-Agent"] = "skin_monitor paper research"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=24, pool_maxsize=24))
BR, ST = "claude/deal-live", "claude/deal-state"; SEC = int(os.environ.get("SEC", "19800")); PART = os.environ.get("PART", "p0"); STATE = "state/deal2.pkl"; EX = ThreadPoolExecutor(16); LOCK = threading.RLock(); NOTE = collections.Counter()
START, END = 1798739700, 1801699200                                                # начало уточняется при пуске … 04.02.2027 00:00 UTC
FEE, STAKE, HOLD, VMIN, NMAX, CAPS = 5e-4, 10., 86400, 1e6, 220, {1: 8, 2: 5, 5: 5}
W_ = {1: "новички, вниз", 2: "шорты платят, вниз", 5: "разгорается, вверх", 6: "взлёт без покупателей, вниз", 7: "взлёт с покупателями, вниз (для сравнения)"}
WHY = {1: "за сутки вошли {new:.0f}% всех позиций, монету качает на {s:.0f}% в день: у вчерашних покупателей кончаются новые покупатели", 2: "шорты платят {pr:.2f}% в сутки, лишь бы держать ставку на падение: такие монеты чаще отстают от рынка", 5: "новые люди приходят всё быстрее (в {acc:.1f} раза), цена у максимума за двое суток, а толпа в шорте", 6: "за час +{r:.0f}%, а покупают по рынку только {sh:.0f}%: цену подняли, но за ней никто не бежит", 7: "за час +{r:.0f}%, покупают {sh:.0f}%: взлёт с покупателями, беру для сравнения"}
FN = ("новая волна людей", "толпа встала рядом с нами", "против нас бьют по рынку", "свежие деньги против нас", "рынок повернул", "причина отработала"); FL = ("волна новых людей кончилась",)+FN[1:]
f = lambda x: float(x or 0)
def js(u, tries=2, **q):
    for i in range(tries):
        try:
            r = S.get(u if u[:4] == "http" else f"{G}/{u}", params=q, timeout=12)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
            if r.status_code == 429: time.sleep(1.5)
        except Exception: pass
        time.sleep(.5*(i+1))
    NOTE["нет ответа "+(u.split("/")[2] if u[:4] == "http" else "Gate")] += 1; return None
class Coin:
    def __init__(z, c, qm): z.c, z.qm = c, qm; z.bid = z.ask = z.last = z.oi = z.vol = z.fr = 0.; z.t = 0.; z.mp = {}; z.B = {}; z.s7 = None; z.W = None; z.sc = None; z.nxt = 0; z.age = 0; z.h = {}; z.iv = 8; z.ws = {}
    def mid(z): return math.log((z.bid+z.ask)/2) if z.ask > z.bid > 0 else None
    def ret(z, now, m):
        """ход за m минут"""
        a = int(now//60)-m; p = next((z.mp[a-k] for k in range(0, 4) if a-k in z.mp), None); q = z.mid(); return None if p is None or q is None else q-p
    def bins(z, now, n):
        """последние n пятиминуток скользящим окном: [(доля окна, оборот, покупки, приток)] до этой секунды"""
        t5 = int(now//300); fr = (now-t5*300)/300; o = []
        for k in range(n+1):
            b = z.B.get(t5-k)
            if b is None: continue
            o.append((1. if 0 < k < n else (1. if k == 0 else 1-fr), b))
        return o
    def flow(z, now, n): x = z.bins(now, n); q = sum(w*b[0] for w, b in x); return q, sum(w*b[1] for w, b in x)
    def infl(z, now, n):
        """приток за n пятиминуток на одну пятиминутку: доля позиций, открытых заново"""
        s = 0.
        for w, b in z.bins(now, n):
            p = z.B.get(b[5]-1); oi, po = b[2], p[2] if p else None
            if not oi: continue
            s += w*(min(.5, .1*b[0]/oi)+(max(math.log((oi/max(b[4], 1e-12))/(po/max(p[4], 1e-12))), 0.) if po else 0.))
        return s/n
    def doi(z, now, n):
        b = z.B.get(int(now//300)-n); p = z.last or 0
        return math.log((z.oi*z.qm)/(b[2]/b[4])) if b and b[2] and b[4] and z.oi else 0.
SE = {}
def poll():
    """одним запросом: лучшая цена, позиции и фандинг всех монет"""
    x = js("tickers", 1); now = time.time()
    if not x: return False
    m = int(now//60); t5 = int(now//300)
    with LOCK:
        for r in x:
            c = SE.get(r["contract"][:-5])
            if c is None: continue
            c.bid, c.ask, c.last, c.vol, c.fr = f(r.get("highest_bid")), f(r.get("lowest_ask")), f(r.get("last")), f(r.get("volume_24h_quote")), f(r.get("funding_rate")); c.oi = f(r.get("total_size")) or c.oi; c.t = now; q = c.mid()
            if q is not None: c.mp[m] = q
            b = c.B.setdefault(t5, [0., 0., 0., None, c.last, t5]); b[2] = c.oi*c.qm*c.last; b[4] = c.last
            if len(c.mp) > 420: [c.mp.pop(k) for k in sorted(c.mp)[:60]]
            if len(c.B) > 700: [c.B.pop(k) for k in sorted(c.B)[:60]]
    return True
async def feed(end):
    import websockets
    while time.time() < end:
        try:
            async with websockets.connect("wss://fx-ws.gateio.ws/v4/ws/usdt", ping_interval=15, max_size=None, open_timeout=20, max_queue=None) as w:
                cs = [c+"_USDT" for c in SE]; NOTE["лента подключена"] += 1; UP[0] = time.time()
                for k in range(0, len(cs), 30): await w.send(json.dumps({"time": int(time.time()), "channel": "futures.trades", "event": "subscribe", "payload": cs[k:k+30]}))
                while time.time() < end:
                    m = json.loads(await asyncio.wait_for(w.recv(), 40))
                    if m.get("event") != "update" or m.get("channel") != "futures.trades": continue
                    with LOCK:
                        for x in m["result"]:
                            c = SE.get(x["contract"][:-5]); q = f(x["size"]); p = f(x["price"])
                            if c is None or not q: continue
                            t5 = int(f(x.get("create_time") or time.time())//300); b = c.B.setdefault(t5, [0., 0., c.oi*c.qm*p, None, p, t5]); v = abs(q)*c.qm*p; b[0] += v; b[1] += v if q > 0 else 0.; GOT[0] += 1
        except Exception as e: NOTE["лента оборвалась"] += 1; print("лента:", repr(e)[:120], flush=True); await asyncio.sleep(2)
UP, GOT = [0.], [0]
def past(c, n=320):
    """пятиминутки монеты из архива биржи: закрытые пишу поверх своих"""
    a = js("candlesticks", contract=c.c+"_USDT", interval="5m", limit=n) or []; b = {int(x["time"]): x for x in js("contract_stats", contract=c.c+"_USDT", interval="5m", limit=n) or []}; cur = int(time.time()//300)
    with LOCK:
        for x in a:
            t5 = int(x["t"])//300; y = b.get(int(x["t"]))
            if t5 >= cur or f(x["c"]) <= 0: continue
            k = f(y.get("lsr_taker")) if y else 0.; q = f(x.get("sum")); o = c.B.get(t5); sh = k/(1+k) if k > 0 else (o[1]/o[0] if o and o[0] > 0 else .5); c.B[t5] = [q, q*sh, f(y.get("open_interest_usd")) if y else (o[2] if o else 0.), f(y.get("lsr_account")) or None if y else None, f(x["c"]), t5]
    return len(a)
def lsr(c, now):
    for k in range(0, 8):
        b = c.B.get(int(now//300)-k)
        if b and b[3]: return b[3]
    return None
def minutes(c):
    for x in js("candlesticks", contract=c.c+"_USDT", interval="1m", limit=300) or []:
        if f(x["c"]) > 0: c.mp.setdefault(int(x["t"])//60, math.log(f(x["c"])))
def hourly(c, h):
    """часы монеты за 30 дней → журнал входов"""
    import ledger as Le
    fr = max(c.h)-7200 if c.h and max(c.h) > h-40*3600 else h-745*3600; q = {"contract": c.c+"_USDT", "interval": "1h"}; a = {}
    for x in js("candlesticks", **q, **{"from": fr, "to": h}) or []: a[int(x["t"])] = (f(x["o"]), f(x["h"]), f(x["l"]), f(x["c"]), f(x.get("sum")))
    for x in js("contract_stats", **q, limit=1000, **{"from": fr}) or []:
        t = int(x["time"])
        if t in a and t < h: k = f(x.get("lsr_taker")); c.h[t] = a[t]+(f(x.get("open_interest_usd")), k/(1+k) if k > 0 else np.nan, f(x.get("lsr_account")))
    [c.h.pop(t) for t in list(c.h) if t < h-745*3600]; T = np.arange(h-744*3600, h, 3600); R = np.array([c.h.get(int(t), (np.nan,)*8) for t in T], float); cl = R[:, 3]; c.age = int(np.isfinite(cl).sum())
    if c.age < 400 or not np.isfinite(cl[-1]): c.W = None; return
    oi = np.where(R[:, 5] > 0, R[:, 5]/cl, np.nan); p = R[:, :4].mean(1); c.W = Le.ledger(p, cl, R[:, 4], R[:, 6], oi)[:, -1]; I = Le.ledger2(p, cl, R[:, 4], R[:, 6], oi)[0]; l = np.log(cl); r = np.diff(l[-169:]); c.s7 = math.sqrt(max(np.nanmean(r**2), 1e-9)*24); c.acc = math.log((np.nanmean(I[-6:])+1e-5)/(np.nanmean(I[-24:-6])+1e-5)); c.hi48 = float(np.nanmax(R[-48:, 1])); c.cl = float(cl[-1]); c.q24 = float(np.nansum(R[-24:, 4])); c.ls = float(R[-1, 7]) if R[-1, 7] > 0 else np.nan; c.r24 = float(l[-1]-l[-25]); c.hh = h
class Book:
    def __init__(z): z.open = {}; z.done = collections.deque(maxlen=3000); z.new = []; z.last = {}; z.tg = {}; z.mk4 = 0.; z.crowd = None; z.lab = []
B = Book()
def cost(c, s, how):
    """цена, которую реально возьмём: вход шорта и выход лонга — по покупателю"""
    return c.bid if (s < 0) == (how == "вход") else c.ask
def enter(c, w, now, info):
    s = 1 if w == 5 else -1; k = (c.c, 6 if w == 7 else w)
    if now-B.last.get(k, 0) < 86400 or c.mid() is None or now-c.t > 20: return None
    for _ in range(3):
        if sum(1 for b in list(c.B.values()) if b[2] and b[3]) >= 250: break
        past(c); time.sleep(.2)
    if sum(1 for b in list(c.B.values()) if b[2] and b[3]) < 250 or not lsr(c, now): NOTE["не вошёл: нет истории позиций"] += 1; return None
    with LOCK:
        px = cost(c, s, "вход"); b6, b24 = c.infl(now, 72), c.infl(now, 288); B.last[k] = now; F = flags(c, s, now, dict(b6=b6, b24=b24, l0=lsr(c, now) or 0))
        g = dict(id=f"{w}-{c.c}-{int(now)}", w=w, c=c.c, s=s, t=round(now, 1), px=px, спред=round(1e4*(c.ask-c.bid)/c.bid, 1), почему=WHY[w].format(**info), b6=b6, b24=b24, l0=lsr(c, now) or 0, было=[bool(x[0]) for x in F], сек=dict(w=1., got=0., f=0., log=[]), мин=dict(w=1., got=0., f=0.), стоп=None, f=0., nf=c.nxt, худ=0., луч=0., флаги=[], размах=round(c.s7 or 0, 4), кругом=dict(толпа=B.crowd, вошли=round(100*float(c.W[7])) if c.W is not None else None), тг=False, m=int(now//60), **{k_: v for k_, v in info.items() if k_ in ("r", "sh", "источник", "gate", "okx", "спот")})
        day = time.strftime("%Y-%m-%d", time.gmtime(now+10800)); n = B.tg.get(day, 0); hr = time.gmtime(now+10800).tm_hour
        if n < 2 and (w == 6 or (hr >= 10 and w in (1, 5, 2) and n == 0) or (hr >= 15 and w in (5, 1) and n == 1)): B.tg[day] = n+1; g["тг"] = True
        B.open[g["id"]] = g
    EX.submit(around, g); return g
def flags(c, s, now, g):
    """шесть флагов этой секунды: (горит, слова)"""
    i1, i3 = c.infl(now, 12), c.infl(now, 36); q, b = c.flow(now, 12); sh = b/q if q > 0 else .5; l = lsr(c, now); dl = s*(math.log(l)-math.log(g["l0"])) if l and g["l0"] else 0.; r = c.ret(now, 60) or 0.; o = c.doi(now, 12); bt = SE["BTC"].ret(now, 60) or 0.; k1, k3 = i1/max(g["b6"], 1e-6), i3/max(g["b6"] if s > 0 else g["b24"], 1e-6); ag = sh if s < 0 else 1-sh
    return [(k1 >= 2, f"приток людей за час в {k1:.1f} раза к обычному") if s < 0 else (k3 <= .5, f"приток за 3 часа {k3:.1f} от обычного"), (dl >= .1, f"толпа сдвинулась в нашу сторону на {100*dl:.0f}%"), (ag >= .54 and q > 0, f"против нас {100*ag:.0f}% рыночных сделок за час"), (o >= .03 and s*r < 0, f"позиций за час {100*o:+.0f}%, цена {100*r:+.1f}%"), (s*bt <= -.01, f"биткоин за час {100*bt:+.1f}%"), (s < 0 and k3 <= .5, f"приток за 3 часа {k3:.1f} от обычного")]
def around(g):
    """что говорят остальные службы в этот миг: пишу рядом, решения не меняю"""
    try:
        c = g["c"]; o = {}; r = js("https://data-api.binance.vision/api/v3/klines", 1, symbol=c+"USDT", interval="1m", limit=60)
        if r: q = sum(f(x[7]) for x in r); o["покупок на споте Binance за час"] = round(100*sum(f(x[10]) for x in r)/q) if q else None
        n = js("https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/claude/now-state/now.json", 1) or {}; o["буря в 15 мин"] = next((round(100*x["p"]) for x in n.get("сейчас") or [] if x["c"] == c and x["г"] == "буря" and x["h"] == 15), None)
        for k, v in (n.get("громко") or {}).items():
            a = next((x[-1] for x in v if x[:-1] == c), None)
            if a: o[k] = a
        x = next((y for y in (n.get("ветер") or {}).get("дует") or [] if y.get("код") == "QQQ"), None); o["Nasdaq за 10 минут"] = round(100*x["десять"], 2) if x and x.get("десять") is not None else None
        with LOCK: g["кругом"].update({k: v for k, v in o.items() if v is not None})
    except Exception as e: NOTE["приборы не ответили"] += 1
def res(px0, px, s): return s*(px/px0-1)
def close_part(g, A, w, px): A["got"] += (A["w"]-w)*res(g["px"], px, g["s"]); A["w"] = w
def track(now):
    for g in list(B.open.values()):
        c = SE.get(g["c"])
        if c is None or c.mid() is None or now-c.t > 60:
            if now-g["t"] > HOLD+1800: g["итог"] = None; finish(g, now, None)
            continue
        s = g["s"]; px = cost(c, s, "выход"); r = res(g["px"], px, s); g["худ"], g["луч"] = min(g["худ"], r), max(g["луч"], r); g["сейчас"] = px
        if g["nf"] and now >= g["nf"] > g["t"]:
            x = s*g.get("fr", c.fr); g["f"] += x; g["сек"]["f"] += x*g["сек"]["w"]; g["мин"]["f"] += x*g["мин"]["w"]; g["nf"] = 0
        if not g["nf"] and c.nxt > now: g["nf"] = c.nxt
        g["fr"] = c.fr
        if g["стоп"] is None and r <= -.25: g["стоп"] = r-g["f"]-2*FEE
        F = flags(c, s, now, g); on = []
        for i, (z, tx) in enumerate(F):
            if not z: g["было"][i] = False
            if z and not g["было"][i]: on.append(i)
        n5 = sum(i < 5 for i in on); want = 0. if n5 >= 2 or 5 in on else .5 if n5 == 1 else 1.; NM = FN if s < 0 else FL; g["горит"] = [f"{NM[i]}: {F[i][1]}" for i in on]; g["приборы"] = [x[1] for x in F[:5]]
        if want < g["сек"]["w"]:
            A = g["сек"]; old = A["w"]; close_part(g, A, want, px); ev = dict(t=int(now), доля=want, px=px, почему="; ".join(g["горит"]), ход=round(r, 5)); A["log"].append(ev); g["флаги"].append(ev); EX.submit(around, dict(g, кругом=ev))
        m = int(now//60)
        if m > g["m"]:
            g["m"] = m
            if want < g["мин"]["w"]: close_part(g, g["мин"], want, px)
        if now-g["t"] >= HOLD: finish(g, now, px)
def value(g, px):
    r = res(g["px"], px, g["s"]); o = {"держать": r-g["f"]-2*FEE, "стоп": g["стоп"] if g["стоп"] is not None else r-g["f"]-2*FEE}
    for k in ("сек", "мин"): A = g[k]; o["живая" if k == "сек" else "раз в минуту"] = A["got"]+A["w"]*r-A["f"]-2*FEE
    return {k: round(v, 5) for k, v in o.items()}
def finish(g, now, px):
    g["T"] = int(now); g["выход"] = px; g["итог"] = value(g, px) if px else None; B.open.pop(g["id"], None)
    if px: B.done.append(g); B.new.append(g)
def rise(now):
    """взлёт за 60 минут — проверяю каждую секунду по всем монетам"""
    for c in list(SE.values()):
        if c.s7 is None or c.vol < VMIN or c.age < 700 or now-B.last.get((c.c, 6), 0) < 86400 or c.c in ("BTC", "ETH"): continue
        r = c.ret(now, 60)
        if r is None or r < math.log(1.09): continue
        r4 = c.ret(now, 240)
        if r4 is None or r4-B.mk4 < 5*c.s7*math.sqrt(4/24): continue
        if len(c.B) < 13 or not all(c.B.get(int(now//300)-k, (0, 0, 0, None))[3] for k in range(2, 12)): past(c, 40)
        q, b = c.flow(now, 12); gs = b/q if q else .5; ok = js("https://www.okx.com/api/v5/rubik/stat/taker-volume-contract", 1, instId=c.c+"-USDT-SWAP", period="5m", limit=12); x = (ok or {}).get("data") or []; a_, b_ = sum(f(y[1]) for y in x), sum(f(y[2]) for y in x); os_ = b_/(a_+b_) if len(x) >= 10 and a_+b_ > 0 else None; sh = os_ if os_ is not None else gs
        enter(c, 6 if sh <= .5 else 7, now, dict(r=100*math.expm1(r), sh=100*sh, источник="OKX" if os_ is not None else "Gate", gate=round(100*gs), okx=round(100*os_) if os_ is not None else None))
def scan(now):
    """раз в час: кто главный участник монеты"""
    from scipy.stats import rankdata
    h = int(now//3600)*3600; list(EX.map(lambda c: safe(hourly, c, h), list(SE.values()))); L = [c for c in SE.values() if c.W is not None and c.s7 and c.q24 >= VMIN and np.isfinite(c.W[7]) and getattr(c, "hh", 0) == h]; n = len(L)
    if n < 60: NOTE["мало монет для рангов"] += 1; print("монет для рангов", n, flush=True); return
    sc = rankdata(rankdata([c.W[7] for c in L])/n+rankdata([c.s7 for c in L])/n)/n; B.crowd = round(float(np.nanmedian([c.ls for c in L])), 3); now = time.time(); pr = np.array([c.fr*24/c.iv for c in L]); order = np.argsort(pr); low = set(order[:max(int(.05*n), 1)].tolist()); new = [i for i in range(n) if sc[i] > .9]; lt = np.nanquantile([L[i].ls for i in new], 1/3)
    for i in range(n): L[i].sc = float(sc[i])
    C = {1: [(sc[i], L[i]) for i in new], 2: [(-pr[i], L[i]) for i in low if pr[i] < 0 and sc[i] <= .9], 5: [(L[i].acc, L[i]) for i in new if L[i].acc > 0 and L[i].cl >= .97*L[i].hi48 and L[i].ls <= lt]}
    for w, x in C.items():
        for v, c in sorted(x, key=lambda y: -y[0]):
            if sum(g["w"] == w for g in B.open.values()) >= CAPS[w]: break
            enter(c, w, time.time(), dict(new=100*float(c.W[7]), s=100*c.s7, pr=abs(100*c.fr*24/c.iv), acc=math.exp(c.acc)))
    print(time.strftime("%H:%M", time.gmtime()), "монет", n, "новичков", len(new), "открыто", len(B.open), "толпа", B.crowd, flush=True)
def safe(fn, *a):
    try: return fn(*a)
    except Exception as e: NOTE["сбой "+fn.__name__] += 1; print("сбой", fn.__name__, getattr(a[0], "c", ""), repr(e)[:140], flush=True) if NOTE["сбой "+fn.__name__] < 6 else None
def label():
    """на следующий день: сколько покупали на фьючерсе Binance — из его открытого архива"""
    now = time.time()
    for g in list(B.done)+list(B.open.values()):
        d = int(g["t"]//86400)
        if g["w"] not in (6, 7) or "binance" in g or now < (d+1)*86400+9*3600 or now > (d+6)*86400: continue
        try:
            q = b = 0.; t1 = g["t"]//60*60; t0 = t1-3600
            for e in {int(t0//86400), int(t1//86400)}:
                D = time.strftime("%Y-%m-%d", time.gmtime(e*86400)); r = S.get(f"https://data.binance.vision/data/futures/um/daily/klines/{g['c']}USDT/1m/{g['c']}USDT-1m-{D}.zip", timeout=20)
                if r.status_code != 200: continue
                z = zipfile.ZipFile(io.BytesIO(r.content))
                for l in z.read(z.namelist()[0]).decode().splitlines():
                    p = l.split(",")
                    if p[0].isdigit() and t0 <= int(p[0])/1e3 < t1: q += float(p[7]); b += float(p[10])
            g["binance"] = round(100*b/q, 1) if q else None; B.lab.append(dict(id=g["id"], binance=g["binance"]))
        except Exception: NOTE["архив Binance не ответил"] += 1
def refresh():
    """контракты: время выплаты; открытым сделкам — свежие закрытые пятиминутки"""
    for x in js("contracts") or []:
        c = SE.get(x["name"][:-5])
        if c: c.nxt = int(x["funding_next_apply"]); c.iv = max(f(x.get("funding_interval"))/3600, 1.)
def score():
    o = {}
    for g in B.done:
        w = g["w"]
        if w in (6, 7) and g.get("binance") is not None: w = 6 if g["binance"] <= 50 else 7
        for k in (str(w), "все"):
            if k == "все" and w == 7: continue
            a = o.setdefault(k, {})
            for v, x in g["итог"].items():
                q = a.setdefault(v, dict(n=0, сумма=0., плюс=0, худший=0., дни={})); q["n"] += 1; q["сумма"] = round(q["сумма"]+x, 5); q["плюс"] += x > 0; q["худший"] = min(q["худший"], x); d = time.strftime("%Y-%m-%d", time.gmtime(g["t"]+10800)); e = q["дни"].setdefault(d, [0, 0.]); e[0] += 1; e[1] = round(e[1]+x, 5)
    return o
def lite(g, now=None):
    o = {k: g[k] for k in ("id", "w", "c", "s", "t", "px", "почему", "флаги", "горит", "приборы", "кругом", "худ", "луч", "спред", "тг", "источник", "gate", "okx", "binance", "итог", "T", "выход", "сейчас", "размах") if k in g}; o["причина"] = W_[g["w"]]; o["доля"] = g["сек"]["w"]
    if now and g.get("сейчас"): o["счёт"] = value(g, g["сейчас"]); o["осталось_ч"] = round((HOLD-(now-g["t"]))/3600, 1)
    return o
def dump():
    now = time.time()
    with LOCK: b = SE["BTC"]; return dict(t=int(now), версия="живая сделка 1.1", начало=START, решение=END, ставка=STAKE, монет=len(SE), круг=round(LOOP[0], 2), сделок_в_ленте=GOT[0], открытые=sorted((lite(g, now) for g in B.open.values()), key=lambda g: (g["w"] not in (6, 7), -g["t"])), закрытые=[lite(g) for g in list(B.done)[-80:]][::-1], счёт=score(), причины=W_, толпа=B.crowd, биткоин_час=round(100*(b.ret(now, 60) or 0), 2), сбои=dict(NOTE))
LOOP = [1.]
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
class Post:
    def __init__(z): z.busy = threading.Lock(); sh(f"rm -rf /tmp/st && git clone -q --depth 1 --branch {BR} $(git remote get-url origin) /tmp/st && cd /tmp/st && git config --local --add http.https://github.com/.extraheader \"$(cd {os.getcwd()} && git config --get-regexp 'http.*extraheader' | head -1 | cut -d' ' -f2-)\" && git config user.name research-bot && git config user.email research-bot@users.noreply.github.com && git checkout -q --orphan st && git rm -rfq .")
    def live(z, d):
        if not z.busy.acquire(False): return
        def go():
            try:
                json.dump(d, open("/tmp/st/deal.json", "w", encoding="utf-8"), ensure_ascii=False); r = sh(f"cd /tmp/st && git add deal.json && (git commit -q --amend -m deal || git commit -q -m deal) && git push -q -f origin HEAD:{ST}")
                if r.returncode: NOTE["запись не ушла"] += 1; print("push:", r.stderr[-200:], flush=True)
            finally: z.busy.release()
        EX.submit(go)
    def log(z, X):
        if not X: return
        os.makedirs("log", exist_ok=True)
        with open(f"log/{time.strftime('%Y-%m-%d', time.gmtime())}_{PART}.jsonl", "a", encoding="utf-8") as h: h.writelines(json.dumps(g, ensure_ascii=False)+"\n" for g in X)
        sh("git add log; git commit -qm 'живая сделка: журнал'")
        for _ in range(4):
            if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
            sh("git rebase --abort"); time.sleep(3)
def universe(hold=()):
    C = {x["name"][:-5]: x for x in js("contracts", 4) or [] if x["name"].endswith("_USDT") and not x.get("contract_type") and not x.get("in_delisting") and x.get("status") == "trading"}; V = {x["contract"][:-5]: f(x.get("volume_24h_quote")) for x in js("tickers", 4) or []}; L = sorted((c for c in C if V.get(c, 0) >= .7*VMIN), key=lambda c: -V[c])[:NMAX]
    for c in dict.fromkeys(["BTC", "ETH"]+L+[c for c in hold if c in C]):
        if c not in SE: SE[c] = Coin(c, f(C[c]["quanto_multiplier"]) or 1.); SE[c].nxt = int(C[c]["funding_next_apply"]); SE[c].iv = max(f(C[c].get("funding_interval"))/3600, 1.)
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = min(time.time()+SEC, END+HOLD); old = {}
    try: old = pickle.load(open(STATE, "rb"))
    except Exception as e: print("с нуля:", repr(e)[:80])
    lab, seen = {}, set()
    for n in sorted(glob.glob("log/*.jsonl")):
        for l in open(n, encoding="utf-8"):
            try: g = json.loads(l)
            except Exception: continue
            if "итог" not in g: lab[g["id"]] = g["binance"]
            elif g["id"] not in seen: seen.add(g["id"]); B.done.append(g)
    for g in old.get("new", []):
        if g["id"] not in seen: seen.add(g["id"]); B.done.append(g); B.new.append(g)
    B.open = {k: g for k, g in old.get("open", {}).items() if k not in seen}; B.last = old.get("last", {}); B.tg = old.get("tg", {})
    for g in B.done:
        if g["id"] in lab: g["binance"] = lab[g["id"]]
    universe([g["c"] for g in B.open.values()]); print("монет", len(SE), "из журнала", len(seen), "открытых", len(B.open), flush=True); poll(); list(EX.map(lambda c: safe(minutes, c), list(SE.values()))); list(EX.map(lambda c: safe(past, c), [SE[c] for c in {g["c"] for g in B.open.values()} if c in SE])); post = Post(); go = [True]
    def bye(*a): go[0] = False
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye); threading.Thread(target=lambda: asyncio.run(feed(end)), daemon=True).start()
    def save():
        os.makedirs("state", exist_ok=True)
        with LOCK: x = pickle.dumps(dict(open=B.open, new=list(B.new), last=B.last, tg=B.tg))
        open(STATE+".n", "wb").write(x); os.replace(STATE+".n", STATE)
    hh = 0; m5 = int(time.time()//300); tp = tl = 0.; tl = time.time(); job = None; tr = 0.
    while time.time() < end and go[0]:
        t0 = time.time(); ok = poll(); now = time.time()
        r4 = [x for x in (c.ret(now, 240) for c in SE.values()) if x is not None]; B.mk4 = float(np.median(r4)) if len(r4) > 40 else 0.
        with LOCK: safe(track, now)
        if now < END: safe(rise, now)
        if job and job.done(): job = None
        h = int(now//3600)
        if h != hh and now % 3600 > 25 and job is None: hh = h; job = EX.submit(lambda: (safe(scan, time.time()) if time.time() < END else None, safe(refresh), safe(label)))
        k5 = int(now//300)
        if k5 != m5 and now % 300 > 12: m5 = k5; [EX.submit(safe, past, SE[c], 4) for c in {g["c"] for g in B.open.values()} if c in SE]
        if now-tr > 600: tr = now; EX.submit(safe, refresh)
        if now-tp >= 20: tp = now; post.live(dump()); save()
        if now-tl >= 1200:
            tl = now
            with LOCK: X, B.new = B.new+B.lab, []; B.lab = []
            save(); EX.submit(post.log, X); print(time.strftime("%H:%M:%S", time.gmtime()), "открыто", len(B.open), "закрыто", len(B.done), "круг", round(LOOP[0], 2), dict(NOTE), flush=True)
        dt = time.time()-t0; time.sleep(max(.05, 1-dt)); LOOP[0] = .95*LOOP[0]+.05*(time.time()-t0)
    print("останавливаюсь, сохраняю", flush=True); time.sleep(1)
    with LOCK: X, B.new = B.new+B.lab, []; B.lab = []
    save(); post.log(X); post.live(dump()); time.sleep(6)
if __name__ == "__main__": main()
