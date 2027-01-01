"""Что видно у людей Hyperliquid уже сейчас: случайные кошельки из живой ленты, их последние сделки. Адреса не печатаю и не сохраняю, только коды."""
import subprocess, sys; subprocess.run([sys.executable, "-m", "pip", "install", "-q", "websockets"])
import asyncio, collections, gzip, hashlib, hmac, json, os, random, secrets, time, requests, websockets
H = "https://api.hyperliquid.xyz/info"; S = requests.Session(); SALT = secrets.token_bytes(32); code = lambda a: hmac.new(SALT, a.lower().encode(), hashlib.sha256).hexdigest()[:10]; SP = collections.deque(); N = int(sys.argv[1]); f = float
def ask(w, **q):
    while True:
        now = time.time()
        while SP and SP[0][0] < now-60: SP.popleft()
        if sum(x[1] for x in SP)+w <= 1050: break
        time.sleep(.5)
    SP.append((time.time(), w))
    for _ in range(3):
        try:
            r = S.post(H, json=q, timeout=30)
            if r.status_code == 200: return r.json()
            time.sleep(15 if r.status_code == 429 else 2)
        except Exception: time.sleep(3)
coins = [x["name"] for x in ask(20, type="meta")["universe"] if not x.get("isDelisted")]; W = collections.Counter()
async def go(sec):
    async with websockets.connect("wss://api.hyperliquid.xyz/ws", ping_interval=20, max_size=2**24) as w:
        for c in coins: await w.send(json.dumps({"method": "subscribe", "subscription": {"type": "trades", "coin": c}}))
        end = time.time()+sec
        while time.time() < end:
            m = json.loads(await asyncio.wait_for(w.recv(), 60))
            if m.get("channel") == "trades":
                for x in m["data"]:
                    u = x.get("users")
                    if u: W[u[0] if x["side"] == "B" else u[1]] += 1
asyncio.run(go(1500)); print("монет", len(coins), "за 25 минут брали по рынку кошельков:", len(W), flush=True); L = sorted(W); random.Random(1).shuffle(L); L = L[:N]; n = 0; rows = 0
os.makedirs("give", exist_ok=True)
with gzip.open("give/fills.jsonl.gz", "wt") as h:
    for k, a in enumerate(L):
        d = ask(120, type="userFills", user=a, aggregateByTime=True)
        if not d: continue
        d = [x for x in d if not x["coin"].startswith("@") and "/" not in x["coin"] and ":" not in x["coin"]]
        if not d: continue
        n += 1; rows += len(d); h.write(json.dumps([code(a), [[x["coin"], x["time"], f(x["px"]), f(x["sz"]), x["dir"], f(x["closedPnl"]), f(x["startPosition"]), int(x["crossed"]), int("liquidation" in x and bool(x["liquidation"])), f(x["fee"])] for x in d]])+"\n")
        if k % 100 == 0: print(k, n, rows, flush=True)
print("кошельков с историей", n, "сделок", rows, "конец")
