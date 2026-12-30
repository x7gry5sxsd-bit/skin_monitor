"""Живая минута. Публичные потоки Gate, OKX, Binance спот; без ключей и сделок. Прогноз печатается в журнал ДО исхода, через минуту — сверка. Правила — PREREG.md."""
import asyncio, json, math, os, subprocess, sys, time, collections, numpy as np, requests, websockets
from feat import RAW, WARM, NAMES, feats
SEC = int(os.environ.get("SEC", "19200")); RUN = os.environ.get("GITHUB_RUN_ID", "0") + "-" + os.environ.get("PART", "0"); BR = "claude/minute-run"; W = 3000; LIVE = "minute/live"
THIN = "JASMY GALA CHZ APE MASK GMT BLUR SUSHI CRV LDO ORDI BOME PNUT NEIRO TURBO MEME IO ZK STRK W".split()
BASE = "BTC ETH SOL DOGE XRP SUI ADA LINK AVAX LTC BNB PEPE WIF ENA TRUMP AAVE WLD ARB FARTCOIN PENGU ONDO TAO INJ TIA".split(); GO = "https://api.gateio.ws/api/v4/futures/usdt"
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
tk = {x["contract"][:-5]: x for x in requests.get(GO + "/tickers", timeout=30).json() if x["contract"].endswith("_USDT")}
okx = {x["instId"].split("-")[0] for x in requests.get("https://www.okx.com/api/v5/public/instruments?instType=SWAP", timeout=30).json()["data"] if x["instId"].endswith("-USDT-SWAP") and x.get("ctType") == "linear"}
bn = {x["baseAsset"] for x in requests.get("https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT", timeout=60).json()["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING"}
hot = sorted((c for c, x in tk.items() if c not in BASE and float(x.get("volume_24h_quote") or 0) >= 3e6 and (c in okx or c in bn)), key=lambda c: -abs(float(tk[c].get("change_percentage") or 0)))[:16]
CO = [c for c in BASE + THIN if c in tk]; CO += [c for c in hot if c not in CO]; print("монеты", len(CO), CO, "| горячие", hot, flush=True)
N = SEC + 200; D = {c: {k: np.full(N, np.nan) if k in ("bid", "ask", "bs", "as", "b5", "a5", "op", "np") else np.zeros(N) for k in RAW} for c in CO}; CUR = {c: {} for c in CO}; T0 = None; lag = collections.deque(maxlen=2000); cnt = collections.Counter()
def idx(): return int(time.time()) - T0
def add(c, k, v):
    i = idx()
    if c in D and 0 <= i < N: D[c][k][i] += v
async def loop(name, url, subs, on):
    while True:
        try:
            async with websockets.connect(url, max_size=None, ping_interval=15, ping_timeout=20) as w:
                for s in subs: await w.send(json.dumps(s)); await asyncio.sleep(.02)
                while True: m = await asyncio.wait_for(w.recv(), 60); cnt[name] += 1; on(json.loads(m))
        except Exception as e: cnt[name + "_обрыв"] += 1; print("обрыв", name, repr(e)[:120], flush=True); await asyncio.sleep(2)
def on_gate(m):
    ch, r = m.get("channel"), m.get("result")
    if ch == "futures.order_book" and m.get("event") == "all" and r.get("asks") and r.get("bids"):
        a, b = r["asks"], r["bids"]; CUR.setdefault(r["contract"][:-5], {}).update(bid=float(b[0]["p"]), ask=float(a[0]["p"]), bs=float(b[0]["s"]), b5=sum(float(x["s"]) for x in b[:5]), a5=sum(float(x["s"]) for x in a[:5]), **{"as": float(a[0]["s"])}); lag.append(time.time() * 1000 - r["t"])
    elif ch == "futures.trades" and m.get("event") == "update":
        for x in r: s = float(x["size"]); add(x["contract"][:-5], "gb" if s > 0 else "gs", abs(s) * float(x["price"]))
def on_okx(m):
    if m.get("data") and m["arg"]["channel"] == "trades":
        for x in m["data"]:
            c = x["instId"].split("-")[0]; p = float(x["px"]); add(c, "ob" if x["side"] == "buy" else "os", p * float(x["sz"])); i = idx()
            if c in D and 0 <= i < N: D[c]["op"][i] = p
def on_bn(m):
    x = m.get("data") or {}
    if x.get("e") == "trade":
        c = x["s"][:-4]; p = float(x["p"]); add(c, "ns" if x["m"] else "nb", p * float(x["q"])); i = idx()
        if c in D and 0 <= i < N: D[c]["np"][i] = p
MODEL, FC, ST = None, [], {"w": [1, 0, 0, 0, 0, 0], "сверено": {}, "conf_b": []}
def TH2(): return MODEL["th"]["деревья|0.005|все"]
def predict(X):
    """МИНУТА-2 → (P вниз, P стоит, P вверх). Те же добавочные признаки, что в train2.add()."""
    j = {n: i for i, n in enumerate(NAMES)}; g = lambda n: X[:, j[n]]; sp = np.maximum(g("спред"), .02); go, gb = g("okx_разрыв") / sp, g("bn_разрыв") / sp
    Z = np.column_stack([X, np.clip(go, -20, 20), np.clip(gb, -20, 20), np.clip(np.nanmean(np.column_stack([np.nan_to_num(go), np.nan_to_num(gb)]), 1), -20, 20), g("okx_ход5") - g("ход5"), g("bn_ход5") - g("ход5"), g("btc_ход5") / 10, g("ход60") * g("оборот60")])
    m, u = MODEL["move"].predict_proba(Z)[:, 1], MODEL["side"].predict_proba(Z)[:, 1]; return np.column_stack([m * (1 - u), 1 - m, m * u])
def load_model():
    global MODEL
    if MODEL: return
    sh(f"git fetch -q origin {BR}"); r = subprocess.run(f"git show origin/{BR}:minute/model2.joblib > /tmp/m.joblib", shell=True)
    if r.returncode == 0 and os.path.getsize("/tmp/m.joblib") > 1000:
        import joblib; MODEL = joblib.load("/tmp/m.joblib"); print("МОДЕЛЬ-2 загружена, порог 0,5%%: %.3f" % TH2(), flush=True)
def corr(x): return np.array([0, x[0], np.clip(x[NAMES.index("okx_разрыв")] if np.isfinite(x[17]) else 0, -3, 3) / 3, np.clip(x[10], -3, 3) / 3, x[12], 1.0])
def note(who, ok, mv, base):
    s = ST["сверено"].setdefault(who, {"n": 0, "верно": 0, "стоит": 0, "как_шло": 0, "назад": 0, "перекос": 0, "ход_бп": 0.0}); s["n"] += 1; s["верно"] += ok; s["стоит"] += mv == 0; s["как_шло"] += base[0]; s["назад"] += base[1]; s["перекос"] += base[2]; s["ход_бп"] += base[3]
FEAT, DONE = [], []
def save():
    os.makedirs(LIVE, exist_ok=True); json.dump({**ST, "conf_b": ST["conf_b"][-5000:], "t": int(time.time())}, open(f"{LIVE}/state.json", "w"), ensure_ascii=False)
    day = time.strftime("%Y-%m-%d", time.gmtime()); new = DONE[:]; DONE.clear()
    with open(f"{LIVE}/{day}_{RUN}.jsonl", "a") as f: f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in new)
    if FEAT: np.savez_compressed(f"/tmp/feat_{RUN}.npz", X=np.array([x[3] for x in FEAT], np.float16), T=np.array([x[0] for x in FEAT]), C=np.array([x[1] for x in FEAT]), Y=np.array([x[4] for x in FEAT], np.float32), P=np.array([x[2] for x in FEAT], np.float32))
def push():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com; git add minute/live"); sh('git commit -qm "минута: живая запись"')
    for _ in range(5):
        if sh(f"git pull -q --rebase origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: return
        time.sleep(3)
async def clock():
    global T0; seen = {}; pend = collections.deque(); t_end = time.time() + SEC; last_push = time.time(); lt = {"A2": {}, "B": {}, "0": {}}
    while time.time() < t_end:
        await asyncio.sleep(max(0, math.ceil(time.time() + .001) - time.time() + .005)); i = idx() - 1                       # секунда i закончилась
        if i < 0: continue
        for c in CO:
            for k, v in CUR[c].items(): D[c][k][i] = v
        mid = lambda c, j: (D[c]["bid"][j] + D[c]["ask"][j]) / 2
        while pend and pend[0][0] + 61 <= i:                                      # сверка
            j, c, x, pr, fs = pend.popleft(); a, b = mid(c, j + 1), mid(c, j + 61)
            if not (a > 0 and b > 0) or not np.isfinite(x[0]): continue
            y = math.log(b / a); sy, mom, im = (int(v > 0) - int(v < 0) for v in (y, float(x[10]), float(x[0]))); FEAT.append((T0 + j, c, pr if pr is not None else (0, 0, 0), x, y))
            if pr is not None and sy:                                             # учёба на каждой сверке, а не только на громких прогнозах
                f = corr(x); f[0] = math.log(max(pr[2], 1e-4) / max(pr[0], 1e-4)); z = 1 / (1 + math.exp(-max(-20, min(20, float(np.dot(ST["w"], f)))))); ST["w"] = [w + .002 * ((sy > 0) - z) * q for w, q in zip(ST["w"], f)]
            for who, s, p in fs:
                note(who, int(sy == s), sy, (int(mom == sy and sy != 0), int(-mom == sy and sy != 0), int(im == sy and sy != 0), 1e4 * s * y)); r = {"t": T0 + j, "c": c, "кто": who, "куда": "вверх" if s > 0 else "вниз", "p": round(p, 3), "ход_бп": round(1e4 * y, 2), "верно": int(sy == s), "как_шло": mom, "перекос": im, "спред_бп": round(1e4 * (D[c]["ask"][j] / D[c]["bid"][j] - 1), 2), "признаки": {n: round(float(x[NAMES.index(n)]), 2) for n in ("перекос1", "перекос5", "оборот60", "okx_разрыв", "bn_разрыв", "ход60", "поток10")}}; DONE.append(r)
                print("СВЕРКА", who, c, r["куда"], "→ %+.1f б.п." % (1e4 * y), "верно" if sy == s else "ОШИБКА" if sy else "стоит", flush=True)
        if i >= WARM and i % 10 == 0:
            a = max(0, i - W + 1); w = {c: {k: v[a:i + 1] for k, v in D[c].items()} for c in CO}; X, cs = [], []
            for c in CO:
                b = w[c]["bid"]
                if np.isfinite(b[:100]).any() and np.isfinite(b[-30:]).any():
                    try: X.append(feats(w[c], [i - a], w["BTC"])[0][0]); cs.append(c)
                    except Exception as e: cnt["ошибка_признаков"] += 1
            if X:
                P = predict(np.array(X)) if MODEL else [None] * len(X)
                for c, x, pr in zip(cs, X, P):
                    fs = []
                    def say(who, s, p):
                        if i - lt[who].get(c, -99) >= 60: lt[who][c] = i; fs.append((who, s, p)); print("ПРОГНОЗ", who, time.strftime("%H:%M:%S", time.gmtime(T0 + i + 1)), c, "ВВЕРХ" if s > 0 else "ВНИЗ", "%.0f%%" % (100 * p), "цена %.8g" % mid(c, i), flush=True)
                    if abs(x[0]) > .9 and x[0] * x[3] > .3 and np.nan_to_num(x[17]) * np.sign(x[0]) > .3: say("0", int(np.sign(x[0])), .5)                       # простое правило: перекос лучших заявок, 5 уровней и OKX в одну сторону
                    if pr is not None:
                        q = max(pr[0], pr[2])
                        if q >= TH2(): say("A2", 1 if pr[2] >= pr[0] else -1, float(q))
                        f = corr(x); f[0] = math.log(max(pr[2], 1e-4) / max(pr[0], 1e-4)); z = 1 / (1 + math.exp(-max(-20, min(20, float(np.dot(ST["w"], f)))))); qb = float((1 - pr[1]) * max(z, 1 - z)); cb = ST["conf_b"]; cb.append(round(qb, 4))
                        if len(cb) > 8000: del cb[:3000]
                        if len(cb) >= 1000 and qb >= (seen.get("thb") or 9): say("B", 1 if z >= .5 else -1, qb)
                    pend.append((i, c, x, None if pr is None else tuple(float(v) for v in pr), fs))
                if i % 60 == 0 and len(ST["conf_b"]) >= 1000: seen["thb"] = float(np.quantile(ST["conf_b"][-5000:], .995))
        if i % 300 == 299: print("пульс", i, dict(cnt), "задержка мс, медиана %.0f, 95%% %.0f" % (np.median(lag or [0]), np.quantile(lag or [0], .95)), {k: (v["n"], round(100 * v["верно"] / v["n"], 1)) for k, v in ST["сверено"].items()}, flush=True)
        if time.time() - last_push > 600: last_push = time.time(); save(); await asyncio.to_thread(push); await asyncio.to_thread(load_model)
    save()
async def main():
    global T0, ST
    try: ST = json.load(open(f"{LIVE}/state.json"))
    except Exception: pass
    load_model(); T0 = int(time.time()) + 1; k = lambda n: [CO[i::n] for i in range(n)]
    ts = [asyncio.create_task(loop("gate", "wss://fx-ws.gateio.ws/v4/ws/usdt", [{"time": int(time.time()), "channel": "futures.order_book", "event": "subscribe", "payload": [c + "_USDT", "5", "0"]} for c in g] + [{"time": int(time.time()), "channel": "futures.trades", "event": "subscribe", "payload": [c + "_USDT" for c in g]}], on_gate)) for g in k(3)]
    ts.append(asyncio.create_task(loop("okx", "wss://ws.okx.com:443/ws/v5/public", [{"op": "subscribe", "args": [{"channel": "trades", "instId": c + "-USDT-SWAP"} for c in CO if c in okx]}], on_okx))); ts.append(asyncio.create_task(loop("binance", "wss://data-stream.binance.vision/stream?streams=" + "/".join(c.lower() + "usdt@trade" for c in CO if c in bn), [], on_bn)))
    await clock()
    for t in ts: t.cancel()
if __name__ != "__main__": raise SystemExit
asyncio.run(main()); push(); print("итог", {k: v for k, v in ST["сверено"].items()}, dict(cnt), flush=True)
