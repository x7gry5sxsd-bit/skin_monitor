"""Тот же час, начатый в :15, :30, :45. q15.py i n → кусок; q15.py merge → слияние. Правила — PREREG_RISE.md, проверка В."""
from lib import *
import glob
V = "https://data.binance.vision/data/futures/um"; T0 = ts(2020, 1, 1); T1 = ts(2026, 12, 31); N = (T1-T0)//900; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64)); W4 = 96+4
NON = ["TQQQ", "AMC", "HK0700", "HK0992", "HK1810", "HK0625", "LYTE", "STXX", "COPPER", "NATGAS", "FLEX", "BBX", "CRWD", "FWDI", "BNC", "ANTHROPIC", "BTCDOM", "USDC"]
def rs(a, w): c = np.concatenate([[0], np.cumsum(np.nan_to_num(a))]); r = np.full(len(a), np.nan); r[w-1:] = c[w:]-c[:-w]; return r
def ff(a): m = np.isfinite(a); ix = np.where(m, np.arange(len(a)), 0); np.maximum.accumulate(ix, out=ix); return a[ix]
def lg(a, k): r = np.full(len(a), np.nan); r[k:] = a[:-k]; return r
if sys.argv[1] != "merge":
    i, n = int(sys.argv[1]), int(sys.argv[2]); O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); tf = {x["name"][:-5] for x in get(f"{G}/futures/usdt/contracts") or [] if x.get("contract_type")}; sy = sorted(s for s in O["bn_fut_symbols"] if s.endswith("USDT") and s[:-4] not in tf and s[:-4] not in NON)[i::n]; KO = collections.defaultdict(list)
    for x in json.load(gzip.open("step2/out/edge_ev/events.json.gz", "rt")): KO[x["f"]].append(x["t"])
    def z(u):
        for k in range(5):
            try:
                r = S.get(u, timeout=40)
                if r.status_code == 200: f = zipfile.ZipFile(io.BytesIO(r.content)); return f.read(f.namelist()[0]).decode().splitlines()
                if r.status_code in (403, 404): return None
            except Exception: pass
            time.sleep(1+k)
    MO = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13)][:-1]; DD = [f"2026-12-{d:02d}" for d in range(1, 31)]; SR, NR, SM, NM = (np.zeros(N, np.float64) for _ in range(4)); C = []
    for s in sy:
        A = {k: np.full(N, np.nan) for k in "ohlcqb"}
        with ThreadPoolExecutor(24) as ex:
            for x in ex.map(lambda a: z(f"{V}/{a[0]}/klines/{s}/15m/{s}-15m-{a[1]}.zip"), [("monthly", m) for m in MO]+[("daily", d) for d in DD]):
                for l in x or []:
                    p = l.split(",")
                    if not p[0].isdigit(): continue
                    j = (int(p[0])//1000-T0)//900
                    if 0 <= j < N:
                        for a, b in zip("ohlcqb", (1, 2, 3, 4, 7, 10)): A[a][j] = float(p[b])
        fin = np.isfinite(A["c"])
        if fin.sum() < 96*45: continue
        lc = np.log(ff(A["c"])); r1 = lc-lg(lc, 4); s7 = np.sqrt(np.maximum(rs(r1**2, 672)/672, 1e-9)*24); q1 = rs(A["q"], 4); b1 = rs(A["b"], 4)/np.maximum(q1, 1)-.5; q24 = rs(A["q"], 672)/7; age = np.cumsum(fin); lst = np.where(fin)[0][-1]; ex_ = np.zeros(N, bool)
        for t in KO.get(s[:-4], []): j = (t-T0)//900; ex_[max(0, j-672):max(0, j+672)] = True
        if N-1-lst >= 192: ex_[max(0, lst-1344):] = True
        base = fin & (age >= 2880) & ~ex_ & np.isfinite(r1); ok5 = base & (q24 >= 5e6); ok1 = base & (q24 >= 1e6) & (q24 < 5e6)
        o1 = lg(A["o"], 3); h1 = np.full(N, np.nan); l1 = np.full(N, np.nan); H = np.nan_to_num(A["h"], nan=-1); Lw = np.nan_to_num(A["l"], nan=1e18); h1[3:] = np.max([H[k:N-3+k] for k in range(4)], 0); l1[3:] = np.min([Lw[k:N-3+k] for k in range(4)], 0); p4 = np.log(np.maximum((o1+h1+l1+A["c"])/4, 1e-12)); ent = np.full(N, np.nan); ent[:-4] = p4[4:]; R = np.full(N, np.nan); R[:-100] = np.expm1(lc[100:]-ent[:-100])      # вход — следующий час, выход — закрытие через 24 ч после него
        k = ok5; SR[k] += np.clip(r1[k], -.5, .5); NR[k] += 1; k = ok5 & np.isfinite(R); SM[k] += R[k]; NM[k] += 1
        r4 = [lg(r1, 4*k) if k else r1 for k in range(4)]; sg = lg(s7, 16)*math.sqrt(4/24); I = np.where((ok5 | ok1) & (r1 >= math.log(1.06)) & (sum(r4) >= 3.2*sg) & np.isfinite(R))[0]
        if len(I):
            f = {}
            for m in sorted({time.strftime("%Y-%m", time.gmtime(T0+j*900+k*86400)) for j in I for k in (0, 1, 2)}):
                for l in z(f"{V}/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip") or []:
                    p = l.split(",")
                    if p[0].isdigit(): f[int(p[0])//1000] = float(p[2])
            if any(T0+j*900 > ts(2026, 11, 29) for j in I):
                c = s[:-4]; c = c if get(f"{G}/futures/usdt/contracts/{c}_USDT") else c.replace("1000000", "").replace("1000", "").replace("1M", "")
                for x in get(f"{G}/futures/usdt/funding_rate", contract=f"{c}_USDT", limit=1000, **{"from": ts(2026, 12, 1), "to": ts(2026, 12, 31)}) or []: f[int(x["t"])] = float(x["r"])
            fk = np.array(sorted(f)); fv = np.array([f[k] for k in fk])
        for j in I:
            t = T0+(j+1)*900; fu = fv[(fk > t+3600) & (fk <= t+90000)].sum() if len(fk) else 0.; hi = A["h"][j+5:j+101]; C.append([s[:-4], int(t), "5" if ok5[j] else "1", round(float(r1[j]), 4), round(float(b1[j]), 4), [round(float(a[j]), 4) for a in r4], round(float(sg[j]), 5), round(float(R[j]), 4), round(float(fu), 5), round(float(np.nanmax(hi)/math.exp(ent[j])-1), 4), int(j)])
        print(s, len(I), flush=True)
    os.makedirs("data", exist_ok=True); np.savez_compressed(f"data/q{i}.npz", SR=SR, NR=NR, SM=SM, NM=NM); json.dump(C, open(f"data/q{i}.json", "w"))
else:
    A = collections.defaultdict(float); C = []
    for f in glob.glob("data/**/q*.npz", recursive=True):
        z = np.load(f)
        for k in z.files: A[k] = A[k]+z[k]
    for f in glob.glob("data/**/q*.json", recursive=True): C += json.load(open(f))
    mk = np.where(A["NR"] >= 20, A["SR"]/np.maximum(A["NR"], 1), 0); M = np.where(A["NM"] >= 20, A["SM"]/np.maximum(A["NM"], 1), np.nan); o = []
    for c, t, L, r, b, r4, sg, R, fu, mx, j in C:
        zz = (sum(r4)-sum(mk[j-4*k] for k in range(4)))/sg
        if zz >= 5: o.append(dict(c=c, t=t, L=L, r1=r, b=b, z=round(zz, 2), R=round(R-fu, 4), M=None if not np.isfinite(M[j]) else round(float(M[j]), 4), mx=mx))
    print("кандидатов", len(C), "событий", len(o)); os.makedirs("step2/out/q15", exist_ok=True); json.dump(o, gzip.open("step2/out/q15/ev.json.gz", "wt"), ensure_ascii=False)
