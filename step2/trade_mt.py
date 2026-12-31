"""Метроном и приток новичков: часы Gate с 14.07.2026, оборот всего и без робота. trade_mt.py mt i n"""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]
from lib import *
import net as X
i_, n_ = int(sys.argv[2]), int(sys.argv[3]); A = X.A; T0 = ts(2026, 7, 10); T1 = ts(2026, 12, 31); N = (T1-T0)//3600
C = {x["name"][:-5]: x for x in contracts()}; TK = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; L = sorted(C, key=lambda c: -TK.get(c, 0))[:330][i_::n_]; R = {}; print("монет", len(L), flush=True)
def st(c):
    o = {}; a = T0
    while a < T1:
        for x in get(f"{G}/futures/usdt/contract_stats", contract=c+"_USDT", interval="1h", limit=1000, **{"from": a}) or []: o[int(x["time"])] = (float(x.get("open_interest") or 0), float(x.get("lsr_account") or 0))
        a += 1000*3600
    return o
def fd(c): return [(int(x["t"]), float(x["r"])) for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000) or []]
for c in L:
    try:
        k = gcandles(c+"_USDT", "1h", T0, T1); s = st(c); qm = float(C[c]["quanto_multiplier"] or 0) or 1.; Z = np.full((10, N), np.nan)
        for t, v in k.items():
            j = (t-T0)//3600
            if 0 <= j < N: Z[:5, j] = v
        for t, v in s.items():
            j = (t-T0)//3600-1                                                    # снимок в 13:00 закрывает час 12
            if 0 <= j < N and v[0] > 0: Z[5, j] = v[0]*qm; Z[6, j] = v[1]
        Z[7:9] = np.where(np.isfinite(Z[3]), 0, np.nan)
        for m in ("202607", "202608", "202609", "202610", "202611", "202612"):
            b = get(f"{A}/trades/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=2)
            if not b: continue
            O = X.parse_tr(np.frombuffer(gzip.decompress(b), np.uint8)); r = X.metronome(O[:, 0]); h = ((O[:, 0]-T0)//3600).astype(int); g = (h >= 0) & (h < N); v = np.abs(O[:, 2])*O[:, 1]*qm; by = O[:, 2] > 0
            hs = np.bincount(h[g], minlength=N); hm = np.bincount(h[g & r], minlength=N); share = hm/np.maximum(hs, 1); real = share >= .15                                       # до 9–15% — случайные совпадения, не вычитаю
            Z[7] += np.where(real, np.bincount(h[g & r], v[g & r], N), 0); Z[8] += np.bincount(h[g & by], v[g & by], N)-np.where(real, np.bincount(h[g & by & r], v[g & by & r], N), 0); Z[9] = np.where(hs > 0, share, Z[9]); del O
        for t, x in fd(c):
            j = (t+60-T0)//3600-1
            if 0 <= j < N: Z[4+0, j] = Z[4, j]
        R[c] = Z.astype(np.float32); R["f_"+c] = np.array(fd(c), float) if False else np.zeros(1)
    except Exception as e: print(c, repr(e)[:150], flush=True)
os.makedirs("data", exist_ok=True); np.savez_compressed(f"data/mt_{i_}.npz", **R); print("готово", len(R)//2)
