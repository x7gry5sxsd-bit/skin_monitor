import asyncio, json, time, subprocess, requests, gzip, io
import websockets
G="wss://fx-ws.gateio.ws/v4/ws/usdt"
async def gate(ch, pl, n=6, sec=12):
    try:
        async with websockets.connect(G, max_size=None) as w:
            await w.send(json.dumps({"time": int(time.time()), "channel": ch, "event": "subscribe", "payload": pl})); t=time.time(); k=0; sz=0
            while time.time()-t < sec:
                try: m = await asyncio.wait_for(w.recv(), 5)
                except asyncio.TimeoutError: break
                k+=1; sz+=len(m)
                if k<=n: print(ch, pl, "|", m[:420])
            print("  >>", ch, pl, "сообщений", k, "за", round(time.time()-t,1), "с, байт", sz)
    except Exception as e: print(ch, repr(e)[:200])
async def ws(u, sub=None, sec=6):
    try:
        async with websockets.connect(u, max_size=None) as w:
            if sub: await w.send(json.dumps(sub))
            t=time.time(); k=0
            while time.time()-t < sec:
                m = await asyncio.wait_for(w.recv(), 5); k+=1
                if k<=3: print(u[:70], "|", str(m)[:300])
            print("  >>", u[:60], "сообщений", k)
    except Exception as e: print(u[:80], repr(e)[:200])
async def main():
    await gate("futures.book_ticker", ["DOGE_USDT","WIF_USDT"], 3); await gate("futures.trades", ["DOGE_USDT"], 3); await gate("futures.order_book", ["DOGE_USDT","5","0"], 6); await gate("futures.obu", ["ob.DOGE_USDT.50"], 4); await gate("futures.order_book_update", ["DOGE_USDT","100ms","20"], 4)
    await ws("wss://data-stream.binance.vision/stream?streams=dogeusdt@trade/dogeusdt@bookTicker"); await ws("wss://fstream.binance.com/stream?streams=dogeusdt@trade/dogeusdt@bookTicker"); await ws("wss://ws.okx.com:8443/ws/v5/public", {"op":"subscribe","args":[{"channel":"bbo-tbt","instId":"DOGE-USDT-SWAP"},{"channel":"trades","instId":"DOGE-USDT-SWAP"}]}); await ws("wss://stream.bybit.com/v5/public/linear", {"op":"subscribe","args":["orderbook.1.DOGEUSDT","publicTrade.DOGEUSDT"]}); await ws("wss://api.upbit.com/websocket/v1", [{"ticket":"x"},{"type":"trade","codes":["KRW-DOGE"]}])
asyncio.run(main())
for ex, ty, d, c in (("gate-io-futures","book_snapshot_5","2026/12/01","DOGE_USDT"),("gate-io-futures","trades","2026/12/01","DOGE_USDT"),("gate-io-futures","book_snapshot_5","2026/06/01","ENA_USDT"),("binance","trades","2026/12/01","DOGEUSDT"),("binance","quotes","2026/12/01","DOGEUSDT"),("binance-futures","trades","2026/12/01","DOGEUSDT"),("okex-swap","trades","2026/12/01","DOGE-USDT-SWAP"),("okex-swap","quotes","2026/12/01","DOGE-USDT-SWAP")):
    u=f"https://datasets.tardis.dev/v1/{ex}/{ty}/{d}/{c}.csv.gz"; r=requests.get(u, stream=True, timeout=60); print(ex, ty, d, c, r.status_code, r.headers.get("content-length"))
    if r.status_code==200: b=r.raw.read(200000); print("   ", gzip.GzipFile(fileobj=io.BytesIO(b)).read(700).decode()[:600].replace("\n"," // "))
r=requests.get("https://api.gateio.ws/api/v4/futures/usdt/order_book?contract=DOGE_USDT&limit=5"); print(r.elapsed, r.text[:200]); print(subprocess.run("nproc; free -g | head -2; pip list 2>/dev/null | grep -iE 'scikit|numpy|pandas|websockets'", shell=True, capture_output=True, text=True).stdout)
