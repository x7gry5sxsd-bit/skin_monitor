"""ДНЕВНИК ЛЮДЕЙ. Случайные кошельки Hyperliquid: вход, убыток, цена ликвидации, доливки, выход. Только открытые данные через их API, в пределах лимитов. Без ключей и сделок.
Адреса нигде не пишу: в записи только коды (HMAC с солью, соль лежит в кэше задачи). Правила — PREREG_PEOPLE.md"""
import asyncio, collections, gzip, hashlib, hmac, json, os, pickle, secrets, signal, subprocess, sys, threading, time
import requests
H = "https://api.hyperliquid.xyz/info"; WS = "wss://api.hyperliquid.xyz/ws"; BR, ST = "claude/people-live", "claude/people-state"; SEC = int(os.environ.get("SEC", "19800")); PART = os.environ.get("PART", "p0"); STATE = "state/people.pkl"
NMAX, SHARE, BUDGET, GONE = 1500, .02, 700, 14*86400                                          # людей, доля новых, вес запросов в минуту (лимит площадки 1200), дней тишины
S = requests.Session(); NOTE = collections.Counter(); LOCK = threading.RLock(); f = lambda x: float(x or 0); SPENT = collections.deque()
def ask(w, **q):
    """запрос с учётом веса: не больше BUDGET в минуту"""
    while True:
        now = time.time()
        while SPENT and SPENT[0][0] < now-60: SPENT.popleft()
        if sum(x[1] for x in SPENT)+w <= BUDGET: SPENT.append((now, w)); break
        time.sleep(.2)
    try:
        r = S.post(H, json=q, timeout=15)
        if r.status_code == 200: return r.json()
        NOTE[f"ответ {r.status_code}"] += 1
        if r.status_code == 429: time.sleep(20)
    except Exception as e: NOTE[type(e).__name__] += 1
    return None
def bucket(x): return "до 1 тыс." if x < 1e3 else "1–10 тыс." if x < 1e4 else "10–100 тыс." if x < 1e5 else "больше 100 тыс."
class Book:
    """P: адрес → {код, t0, seen, poll, pos: {монета: эпизод}}; адреса живут только в памяти и кэше"""
    def __init__(z): z.salt = secrets.token_bytes(32); z.P = {}; z.done = []; z.n = collections.Counter(); z.mid = {}; z.start = int(time.time()); z.hours = collections.Counter(); z.seen = collections.OrderedDict(); z.total = 0
    def code(z, a): return hmac.new(z.salt, a.lower().encode(), hashlib.sha256).hexdigest()[:10]
    def u(z, a): return int(hmac.new(z.salt, b"u"+a.lower().encode(), hashlib.sha256).hexdigest()[:8], 16)/2**32
    def meet(z, a, t):
        """человек сам нажал кнопку (взял по рынку): берём в дневник случайную долю, не глядя на успех"""
        p = z.P.get(a)
        if p: p["seen"] = t; p["dirty"] = 1; return
        if len(z.P) < NMAX and z.u(a) < SHARE: z.P[a] = dict(code=z.code(a), t0=t, seen=t, poll=0, dirty=1, pos={}, first=1)
    def read(z, a, d, now):
        """снимок счёта → события. Позиции, открытые до знакомства, помечаю «раньше»: их вход во времени не знаю"""
        p = z.P[a]; cur = {}
        for x in d.get("assetPositions") or []:
            y = x["position"]; q = f(y["szi"])
            if q: cur[y["coin"]] = dict(q=q, e=f(y["entryPx"]), liq=f(y.get("liquidationPx")) or None, v=abs(f(y.get("positionValue"))), lev=f((y.get("leverage") or {}).get("value")), cross=(y.get("leverage") or {}).get("type") == "cross")
        for c, g in list(p["pos"].items()):
            n = cur.get(c)
            if n is None or n["q"]*g["q"] < 0: z.close(a, c, g, now, "перевернулся" if n else None)
        for c, n in cur.items():
            g = p["pos"].get(c); m = z.mid.get(c) or n["e"]
            if g is None: p["pos"][c] = dict(t=now if not p["first"] else None, s=1 if n["q"] > 0 else -1, q=n["q"], q0=abs(n["q"]), e0=n["e"], e=n["e"], liq=n["liq"], lev=n["lev"], cross=n["cross"], v=bucket(n["v"]), lo=0., hi=0., add_loss=0, add_win=0, cut=0, uw=0., last=now, seen=now, mn=m); z.n["вошли"] += not p["first"]; continue
            r = g["s"]*(m/g["e"]-1)
            if abs(n["q"]) > abs(g["q"])*1.02: g["add_loss" if r < 0 else "add_win"] += 1
            elif abs(n["q"]) < abs(g["q"])*.98: g["cut"] += 1
            g.update(q=n["q"], e=n["e"], liq=n["liq"], seen=now)
        p["poll"] = now; p["dirty"] = 0; p["first"] = 0
    def close(z, a, c, g, now, why=None):
        p = z.P[a]; m = z.mid.get(c) or g["e"]; r = g["s"]*(m/g["e"]-1); liq = bool(g["liq"] and (g["s"]*(m-g["liq"]) <= .004*m or g["lo"] <= g["s"]*(g["liq"]/g["e"]-1)*.985))
        z.done.append(dict(код=p["code"], монета=c, сторона=g["s"], вошёл=g["t"], вышел=int(now), вход=g["e"], выход=m, ход=round(r, 5), худшее=round(g["lo"], 5), лучшее=round(g["hi"], 5), ликв=g["liq"], плечо=g["lev"], размер=g["v"], доливал_в_минусе=g["add_loss"], доливал_в_плюсе=g["add_win"], убавлял=g["cut"], часов_в_минусе=round(g["uw"]/3600, 3), почему=why or ("ликвидация" if liq else "сам"), минут_между_взглядами=round((now-g["seen"])/60, 1)))
        z.n["вышли"] += 1; z.n["ликвидации"] += liq and not why; z.total += 1; p["pos"].pop(c, None)
    def marks(z, M, now):
        """каждые 15 секунд: цена всем открытым позициям"""
        z.mid = {k: f(v) for k, v in M.items() if not k.startswith("@")}
        for p in z.P.values():
            for c, g in p["pos"].items():
                m = z.mid.get(c)
                if not m: continue
                r = g["s"]*(m/g["e"]-1); g["lo"] = min(g["lo"], r); g["hi"] = max(g["hi"], r); g["uw"] += min(now-g["last"], 120) if r < 0 else 0; g["last"] = now
                if g["liq"] and g["s"]*(m-g["liq"]) <= 0: p["dirty"] = 1
B = Book(); GO = [True]
def view(now):
    """что показать: без адресов, только счёт"""
    O = [(p, c, g) for p in B.P.values() for c, g in p["pos"].items()]; R = [g["s"]*((B.mid.get(c) or g["e"])/g["e"]-1) for _, c, g in O]; D = B.done[-3000:]; N = [x for x in D if x["вошёл"]]
    o = dict(t=int(now), начало=B.start, людей=len(B.P), с_позицией=sum(bool(p["pos"]) for p in B.P.values()), исчезли=sum(now-p["seen"] > GONE and not p["pos"] for p in B.P.values()), позиций=len(O), лонгов=sum(g["s"] > 0 for *_, g in O), в_минусе=sum(r < 0 for r in R), закрытых=B.total, с_известным_входом=len(N), события=dict(B.n), сбои=dict(NOTE))
    if len(N) >= 30: o["последние"] = dict(случаев=len(N), в_плюсе=round(sum(x["ход"] > 0 for x in N)/len(N), 3), средний_ход=round(sum(x["ход"] for x in N)/len(N), 5), доливали_в_минусе=round(sum(x["доливал_в_минусе"] > 0 for x in N)/len(N), 3), ликвидаций=sum(x["почему"] == "ликвидация" for x in N))
    near = collections.Counter(); [near.update([c]) for _, c, g in O if g["liq"] and B.mid.get(c) and abs(g["liq"]/B.mid[c]-1) < .03]; o["близко_к_ликвидации_3%"] = near.most_common(12); return o
async def feed(end):
    import websockets
    coins = []
    while not coins and GO[0]:
        d = ask(20, type="meta"); coins = [x["name"] for x in (d or {}).get("universe", []) if not x.get("isDelisted")]
        if not coins: await asyncio.sleep(10)
    print("монет", len(coins), flush=True)
    while time.time() < end and GO[0]:
        try:
            async with websockets.connect(WS, ping_interval=20, max_size=2**24) as w:
                for c in coins: await w.send(json.dumps({"method": "subscribe", "subscription": {"type": "trades", "coin": c}})); await asyncio.sleep(.04)
                while time.time() < end and GO[0]:
                    m = json.loads(await asyncio.wait_for(w.recv(), 60))
                    if m.get("channel") != "trades": continue
                    with LOCK:
                        for x in m["data"]:
                            b, s_ = x.get("users") or (None, None); a = b if x["side"] == "B" else s_; B.n["сделок в ленте"] += 1
                            if a: B.meet(a, x["time"]/1000)
                            o = s_ if x["side"] == "B" else b
                            if o in B.P: B.P[o]["seen"] = x["time"]/1000; B.P[o]["dirty"] = 1
        except Exception as e: NOTE["лента "+type(e).__name__] += 1; await asyncio.sleep(5)
def poller(end):
    while time.time() < end and GO[0]:
        now = time.time()
        with LOCK: L = sorted(((now-p["poll"])*(6 if p["dirty"] else 1)*(1 if p["pos"] or p["dirty"] else .2), a) for a, p in B.P.items() if now-p["poll"] > (60 if p["dirty"] else 300 if p["pos"] else 3600 if now-p["seen"] < GONE else 86400))[::-1][:60]
        if not L: time.sleep(2); continue
        for _, a in L:
            if not GO[0]: return
            d = ask(2, type="clearinghouseState", user=a)
            if d is not None:
                with LOCK: B.read(a, d, time.time())
def marker(end):
    while time.time() < end and GO[0]:
        d = ask(2, type="allMids")
        if d:
            with LOCK: B.marks(d, time.time())
        time.sleep(15)
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
def post(o):
    sh("mkdir -p /tmp/st"); open("/tmp/st/people.json", "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False)); t = sh("rm -f /tmp/st/ix; GIT_INDEX_FILE=/tmp/st/ix git update-index --add --cacheinfo 100644,$(git hash-object -w /tmp/st/people.json),people.json && GIT_INDEX_FILE=/tmp/st/ix git write-tree").stdout.strip(); c = sh(f"git commit-tree {t} -m 'дневник людей'").stdout.strip(); r = sh(f"git push -q -f origin {c}:refs/heads/{ST}"); NOTE["запись не ушла"] += r.returncode != 0
def save(k0=[0]):
    with LOCK: x = pickle.dumps(dict(salt=B.salt, P=B.P, n=B.n, start=B.start, total=B.total, done=B.done[-3000:]))
    os.makedirs("state", exist_ok=True); open(STATE+".n", "wb").write(x); os.replace(STATE+".n", STATE)
def log(X):
    if not X: return
    os.makedirs("log", exist_ok=True); n = f"log/{time.strftime('%Y-%m-%d_%H%M', time.gmtime())}.jsonl.gz"
    with gzip.open(n, "wt", encoding="utf-8") as h: h.writelines(json.dumps(x, ensure_ascii=False)+"\n" for x in X)
    sh("git add log; git commit -qm 'дневник людей: журнал'")
    for _ in range(4):
        if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
        sh("git rebase --abort"); time.sleep(3)
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); end = time.time()+SEC
    try:
        x = pickle.load(open(STATE, "rb")); B.salt, B.P, B.n, B.start, B.total, B.done = x["salt"], x["P"], x["n"], x["start"], x["total"], x["done"]; print("продолжаю:", len(B.P), "человек,", B.total, "закрытых")
        for p in B.P.values(): p["dirty"] = 1
    except Exception as e: print("с нуля:", repr(e)[:80])
    wrote = B.total
    def bye(*a): GO[0] = False
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye)
    for fn in (poller, marker): threading.Thread(target=fn, args=(end,), daemon=True).start()
    threading.Thread(target=lambda: asyncio.run(feed(end)), daemon=True).start(); tp = tl = time.time()
    while time.time() < end and GO[0]:
        time.sleep(1); now = time.time()
        if now-tp > 300:
            tp = now
            with LOCK: o = view(now)
            post(o); save(); print(time.strftime("%H:%M", time.gmtime()), {k: o[k] for k in ("людей", "позиций", "в_минусе", "закрытых")}, dict(NOTE), flush=True)
        if now-tl > 3600:
            tl = now
            with LOCK: X = B.done[len(B.done)-(B.total-wrote):] if B.total > wrote else []; wrote = B.total
            log(X)
    GO[0] = False; time.sleep(2)
    with LOCK: X = B.done[len(B.done)-(B.total-wrote):] if B.total > wrote else []; o = view(time.time())
    save(); log(X); post(o)
if __name__ == "__main__": main()
