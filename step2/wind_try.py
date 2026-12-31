"""Выбор монет по марту 2026 и пробный прогон на трёх днях."""
from lib import *
import subprocess, random
V = "https://data.binance.vision/data/futures/um"; O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); tf = {x["name"][:-5] for x in get(f"{G}/futures/usdt/contracts") or [] if x.get("contract_type")}; NON = {"TQQQ", "AMC", "HK0700", "HK0992", "HK1810", "HK0625", "LYTE", "STXX", "COPPER", "NATGAS", "FLEX", "BBX", "CRWD", "FWDI", "BNC", "ANTHROPIC", "BTCDOM", "USDC", "PAXG", "XAUT"}
if not os.path.exists("step2/wind_coins.json"):
    sy = sorted(s for s in O["bn_fut_symbols"] if s.endswith("USDT") and s[:-4] not in tf and s[:-4] not in NON)
    def v(s):
        b = get(f"{V}/monthly/klines/{s}/1d/{s}-1d-2026-03.zip", raw=True, tries=2); e = get(f"{V}/daily/klines/{s}/1d/{s}-1d-2026-12-28.zip", raw=True, tries=2)
        if not b or not e: return None
        f = zipfile.ZipFile(io.BytesIO(b)); x = [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines() if l[0].isdigit()]; return sum(float(r[7]) for r in x)/len(x) if len(x) > 27 else None
    q = {s[:-4]: a for s, a in zip(sy, pmap(v, sy, 16)) if a}; ok = sorted(c for c in q if q[c] >= 5e6 and c not in ("BTC", "ETH")); big = sorted(ok, key=lambda c: -q[c])[:6]; rest = [c for c in ok if c not in big]; random.Random(7).shuffle(rest); C = big+rest[:34]; json.dump(C, open("step2/wind_coins.json", "w")); json.dump(C, open("step2/out/wind_try/coins.json", "w")); print(len(q), len(ok), C)
r = subprocess.run([sys.executable, "-u", "step2/wind_get.py", "2026-10"], env=dict(os.environ, ND="3"), capture_output=True, text=True); print(r.stdout[-3000:], r.stderr[-1500:])
z = np.load("data/w2026-10.npz"); A = list(z["A"]); print({k: z[k].shape for k in z.files}); X, N = z["X"], z["N"]; print(" | ".join(f"{n} {np.nanstd(X[:, i]):.2f} {np.isnan(X[:, i]).mean():.2f}" for i, n in enumerate(N))); print("Y", np.abs(z["Y"]).mean(0).round(5)); ev, rs = z["ev"], z["rs"]
for i in sorted(set(ev[:, 1].astype(int))): w = ev[:, 1] == i; print(A[i], w.sum(), "сам:", (1e4*np.nanmean(rs[w][:, i], 0)).round(1), "BTC:", (1e4*np.nanmean(rs[w][:, 0], 0)).round(1))
print("бета к BTC", z["b"][0].round(2)); print("ветры → BTC", dict(zip(A[-14:], z["g"][0][0].round(3))))
