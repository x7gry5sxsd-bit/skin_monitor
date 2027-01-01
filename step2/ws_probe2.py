"""Потоки Gate: какие каналы отвечают без ключа и с какой задержкой"""
import subprocess, sys; subprocess.run([sys.executable, "-m", "pip", "install", "-q", "websockets"]); import asyncio, json, time, collections, statistics, requests, websockets
G = "https://api.gateio.ws/api/v4/futures/usdt"; T = [x for x in requests.get(G+"/tickers").json() if float(x.get("volume_24h_quote") or 0) >= 1e6]; C = sorted((x["contract"] for x in T), key=lambda c: c); print("монет от 1 млн", len(C)); o = []
for _ in range(7): a = time.time(); r = requests.get("https://api.gateio.ws/api/v4/spot/time").json(); b = time.time(); o.append((b-a, r["server_time"]/1e3-(a+b)/2))
off = min(o)[1]; print("часы: сдвиг %.3f с, круг %.0f мс" % (off, 1e3*min(o)[0]))
CH = {"futures.trades": C, "futures.tickers": C, "futures.book_ticker": C, "futures.public_liquidates": ["!all"], "futures.public_liquidates ": C, "futures.contract_stats": None, "futures.order_book": None}
async def main():
    N = collections.Counter(); Lg = collections.defaultdict(list); E = {}; gap = {}; last = {}
    async with websockets.connect("wss://fx-ws.gateio.ws/v4/ws/usdt", ping_interval=15, max_size=None, open_timeout=20, max_queue=None) as w:
        for ch, p in CH.items():
            if ch == "futures.contract_stats": L = [[c, "1m"] for c in C[:40]]
            elif ch == "futures.order_book": L = [[c, "20", "0"] for c in C[:20]]
            else: L = [p[k:k+30] for k in range(0, len(p), 30)]
            for x in L: await w.send(json.dumps({"time": int(time.time()), "channel": ch.strip(), "event": "subscribe", "payload": x}))
        t0 = time.time()
        while time.time()-t0 < 240:
            m = json.loads(await asyncio.wait_for(w.recv(), 30)); n = time.time()+off; ch = m.get("channel")
            if m.get("event") == "subscribe":
                if m.get("error"): print("отказ", ch, m["error"])
                continue
            R = m.get("result"); R = R if isinstance(R, list) else [R]; N[ch] += len(R)
            if ch not in E: E[ch] = 1; print(ch, json.dumps(R[0])[:700])
            for x in R:
                t = x.get("create_time_ms") or x.get("time_ms") or x.get("t")
                if t and ch in ("futures.trades", "futures.public_liquidates", "futures.book_ticker"): Lg[ch].append(n-float(t)/1e3)
                if ch == "futures.tickers":
                    k = (x["contract"], x.get("total_size"))
                    if last.get(x["contract"]) not in (None, x.get("total_size")): gap.setdefault(x["contract"], []).append(n)
                    last[x["contract"]] = x.get("total_size")
    print("сообщений за 4 минуты", dict(N))
    for c, v in Lg.items(): v.sort(); print(c, "задержка до нас: медиана %.3f с, 90%% %.3f с, 99%% %.3f с, n %d" % (v[len(v)//2], v[int(.9*len(v))], v[int(.99*len(v))], len(v)))
    d = [b-a for v in gap.values() for a, b in zip(v, v[1:])]; print("позиции в тикере меняются: монет", len(gap), "промежуток медиана %.1f с" % statistics.median(d) if d else "нет")
asyncio.run(main()); print("конец")
