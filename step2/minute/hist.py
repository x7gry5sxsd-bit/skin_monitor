"""История минуты: один день Tardis (1-е число месяца) → признаки и исходы по всем монетам. Запуск: hist.py ГГГГ-ММ"""
import sys, io, os, time, numpy as np, pandas as pd, requests
from concurrent.futures import ProcessPoolExecutor
from feat import RAW, WARM, feats, ffill
ym = sys.argv[1]; day = ym + "-01"; T0 = int(pd.Timestamp(day, tz="UTC").timestamp()); N = 86400
SET = sys.argv[2] if len(sys.argv) > 2 else "liq"
COINS = "BTC ETH SOL DOGE XRP SUI ADA LINK AVAX LTC BNB PEPE WIF ENA TRUMP AAVE WLD ARB FARTCOIN PENGU ONDO TAO INJ TIA".split()
if SET == "thin": COINS = "BTC JASMY GALA CHZ APE MASK GMT BLUR SUSHI CRV LDO ORDI BOME PNUT NEIRO TURBO MEME IO ZK STRK W".split()
def dl(ex, ty, s):
    for k in range(4):
        try:
            r = requests.get(f"https://datasets.tardis.dev/v1/{ex}/{ty}/{day.replace('-', '/')}/{s}.csv.gz", timeout=180)
            if r.status_code == 200: return r.content
            if r.status_code in (400, 401, 404): return None
        except Exception: pass
        time.sleep(5 * (k + 1))
def rd(b, c): return pd.read_csv(io.BytesIO(b), compression="gzip", usecols=c)
def trades(ex, s):
    b = dl(ex, "trades", s); e = np.full(N, np.nan)
    if not b: return e, np.zeros(N), np.zeros(N)
    d = rd(b, ["local_timestamp", "side", "price", "amount"]); k = (d.local_timestamp.values // 1_000_000 - T0).astype(int); m = (k >= 0) & (k < N); k, d = k[m], d[m]; p = e.copy(); p[k] = d.price.values
    a = d.amount.values * d.price.values; u = (d.side == "buy").values; return p, np.bincount(k[u], a[u], N), np.bincount(k[~u], a[~u], N)
def one(c):
    try:
        b = dl("gate-io-futures", "book_snapshot_5", c + "_USDT")
        if not b: return c, None
        cols = ["local_timestamp"] + [f"{s}[{j}].{f}" for s in ("asks", "bids") for j in range(5) for f in ("price", "amount") if f == "amount" or j == 0]; d = rd(b, cols); k = (d.local_timestamp.values // 1_000_000 - T0).astype(int)
        m = (k >= 0) & (k < N); d, k = d[m], k[m]; D = {q: np.full(N, np.nan) for q in RAW}
        for q, col in (("bid", "bids[0].price"), ("ask", "asks[0].price"), ("bs", "bids[0].amount"), ("as", "asks[0].amount")): D[q][k] = d[col].values
        D["b5"][k] = d[[f"bids[{j}].amount" for j in range(5)]].sum(axis=1).values; D["a5"][k] = d[[f"asks[{j}].amount" for j in range(5)]].sum(axis=1).values
        for ex, s, (p, x, y) in (("gate-io-futures", c + "_USDT", (None, "gb", "gs")), ("okex-swap", c + "-USDT-SWAP", ("op", "ob", "os")), ("binance", c + "USDT", ("np", "nb", "ns"))):
            P, D[x], D[y] = trades(ex, s)
            if p: D[p] = P
        return c, D
    except Exception as e: print(c, repr(e)[:200], flush=True); return c, None
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: R = {c: D for c, D in ex.map(one, COINS) if D is not None}
    X, Y, M, C = [], [], [], []; B = R.get("BTC")
    for c, D in R.items():
        if SET == "thin" and c == "BTC": continue
        first = np.argmax(np.isfinite(D["bid"])); i = np.arange(max(WARM, first + WARM), N - 65, 15)
        if len(i) < 500 or np.isfinite(D["bid"]).mean() < .05: print(c, "мало стакана"); continue
        x, mid = feats(D, i, B); lm = np.log(mid); y = lm[i + 61] - lm[i + 1]; X.append(x); Y.append(y); M.append(np.column_stack([T0 + i, lm[i] - lm[i - 60], ((ffill(D["ask"]) - ffill(D["bid"])) / mid)[i]])); C += [c] * len(i)
        print(c, len(i), "верно по перекосу %.3f" % ((np.sign(x[:, 0]) == np.sign(y))[(abs(x[:, 0]) > .8)].mean()), "стоит %.2f" % (y == 0).mean(), flush=True)
    os.makedirs("out", exist_ok=True); np.savez_compressed(f"out/{ym}{'_thin' if SET == 'thin' else ''}.npz", X=np.vstack(X).astype(np.float16), Y=np.concatenate(Y).astype(np.float32), M=np.vstack(M), C=np.array(C)); print("монет", len(R), "строк", len(C))
