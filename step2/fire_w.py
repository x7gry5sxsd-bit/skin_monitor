"""Костёр: мир на одной сетке — 15-минутные цены Binance для монет Кореи, часы всех монет (оборот, покупки, фандинг, размах, рынок), 12.2021–12.2026. Открытый архив"""
import io, zipfile, threading
from two_lib import *
from concurrent.futures import ThreadPoolExecutor
T0 = ts(2021, 12, 15); T1 = ts(2027, 1, 1); N = (T1-T0)//900; NH = N//4; D0 = ts(2026, 12, 1); A = "https://data.binance.vision/data/futures/um/"; TL = threading.local()
fetch(53086705350, "scan-*", "m15"); ZZ = load(); fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "y20"); z = np.load(glob.glob("y20/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); ZZ["y20"] = z
for k, z in ZZ.items(): print(k, day(z["T0"]), day(z["T0"]+3600*z["ok"].shape[1]), len(z["names"]), list(z.keys()), flush=True)
def zg(u):
    if not hasattr(TL, "s"): TL.s = requests.Session()
    for a in range(4):
        try:
            r = TL.s.get(u, timeout=60)
            if r.status_code == 404: return None
            if r.status_code == 200: x = zipfile.ZipFile(io.BytesIO(r.content)); return x.read(x.namelist()[0]).decode()
        except Exception: pass
        time.sleep(1+2*a)
al = [p.split("/")[-2] for p in __import__("re").findall(r"<Prefix>([^<]+)</Prefix>", requests.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params={"prefix": "data/futures/um/daily/klines/", "delimiter": "/"}, timeout=60).text)[1:]]
m = al[-1] if al else ""; more = []
while True:
    t = requests.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params={"prefix": "data/futures/um/daily/klines/", "delimiter": "/", "marker": f"data/futures/um/daily/klines/{m}/"}, timeout=60).text; x = [p.split("/")[-2] for p in __import__("re").findall(r"<Prefix>([^<]+)</Prefix>", t)[1:]]
    if not x: break
    al += x; m = x[-1]
SY = sorted({s for s in al if s.endswith("USDT")}); print("символов архива", len(SY), "месячный декабрь:", zg(A+"monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2026-12.zip") is not None, "фандинг декабря:", zg(A+"monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-12.zip") is not None, flush=True)
DEC = [time.strftime("%Y-%m-%d", time.gmtime(D0+86400*i)) for i in range(31)]
def dec(s):
    X = np.full((6, 2976), np.nan, np.float64); b = zg(A+f"monthly/klines/{s}/15m/{s}-15m-2026-12.zip"); L = [b] if b else [zg(A+f"daily/klines/{s}/15m/{s}-15m-{d}.zip") for d in DEC if 1]
    for b in L:
        for l in (b or "").split("\n"):
            if l[:1].isdigit():
                p = l.split(","); t = float(p[0]); t = t/(1e3 if t < 1e14 else 1e6); i = int(t-D0)//900
                if 0 <= i < 2976: X[:, i] = (float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7]), float(p[10]))
    E = np.full((4, 744), np.nan)
    for k, d in enumerate(DEC):
        b = zg(A+f"daily/metrics/{s}/{s}-metrics-{d}.zip")
        for l in (b or "").split("\n")[1:]:
            p = l.split(",")
            try: hh, mm = p[0].split(" ")[1].split(":")[:2]
            except Exception: continue
            if mm == "55":
                for q, a in enumerate((2, 6, 5)):
                    try: E[q, k*24+int(hh)] = float(p[a])
                    except Exception: pass
        b = zg(A+f"daily/premiumIndexKlines/{s}/1h/{s}-1h-{d}.zip")
        for l in (b or "").split("\n"):
            if l[:1].isdigit(): p = l.split(","); t = float(p[0]); t = t/(1e3 if t < 1e14 else 1e6); E[3, int(t-D0)//3600] = float(p[4])*1e4
    f = zg(A+f"monthly/fundingRate/{s}/{s}-fundingRate-2026-12.zip"); return s, X, [(float(l.split(",")[0])/1e3, float(l.split(",")[2])) for l in (f or "").split("\n") if l[:1].isdigit()], E
live = [s for s in SY if zg(A+f"daily/klines/{s}/15m/{s}-15m-2026-12-02.zip") or zg(A+f"daily/klines/{s}/15m/{s}-15m-2026-12-28.zip")] if 0 else None
with ThreadPoolExecutor(32) as p: ls = [s for s, b in zip(SY, p.map(lambda s: any(zg(A+f"daily/klines/{s}/15m/{s}-15m-2026-12-{d}.zip") is not None for d in ("02", "15", "29")), SY)) if b]
print("живы в декабре", len(ls), flush=True)
with ThreadPoolExecutor(24) as p: DD = {r[0]: r for r in p.map(dec, ls)}
print("декабрь снят", len(DD), "с фандингом", sum(bool(r[2]) for r in DD.values()), flush=True)
bn = lambda s: s[:-4]; names = sorted({str(x) for z in ZZ.values() for x in z["names"]} | {bn(s) for s in DD}); ix = {n: i for i, n in enumerate(names)}; M = len(names)
HC = np.full((M, 4, NH), np.nan, np.float32); Q = np.zeros((M, NH), np.float32); TB = np.full((M, NH), np.nan, np.float32); CF = np.zeros((M, NH+1)); OI, LS, PR, TP = (np.full((M, NH), np.nan, np.float32) for _ in range(4))
for k, z in sorted(ZZ.items(), key=lambda a: a[1]["T0"]):                           # поздняя эра перекрывает раннюю там, где обе есть
    n = z["ok"].shape[1]; h0 = (z["T0"]-T0)//3600; a, b = max(0, h0), min(NH, h0+n)
    if b <= a: continue
    fr = np.diff(z["cf"].astype(float), axis=1); 
    if fr.shape[1] < n: fr = np.concatenate([fr, np.zeros((len(fr), n-fr.shape[1]))], 1)
    for j, nm in enumerate(z["names"]):
        i = ix[str(nm)]; s = slice(a-h0, b-h0); g = np.isfinite(z["H"][j, 3, s]); w = np.arange(a, b)[g]; HC[i][:, w] = z["H"][j][:, s][:, g]; Q[i, w] = z["q"][j, s][g]; TB[i, w] = z["tb"][j, s][g]
        if "lsr" in z:
            for P_, kk in ((OI, "oi"), (LS, "lsr"), (PR, "prem"), (TP, "top")): P_[i, w] = z[kk][j, s][g]
        CF[i, a+1:b+1] = np.where(np.abs(fr[j, s]) > 0, fr[j, s], CF[i, a+1:b+1])
hd = (D0-T0)//3600
for s, (_, X, F, E) in DD.items():
    i = ix[bn(s)]; OI[i, hd:hd+744], LS[i, hd:hd+744], TP[i, hd:hd+744], PR[i, hd:hd+744] = E; Y = X.reshape(6, 744, 4); g = np.isfinite(Y[3]).any(1); HC[i][:, hd:hd+744] = np.stack([Y[0, :, 0], np.nanmax(Y[1], 1), np.nanmin(Y[2], 1), Y[3, :, -1]]); Q[i, hd:hd+744] = np.nansum(Y[4], 1); TB[i, hd:hd+744] = np.nansum(Y[5], 1)/np.maximum(np.nansum(Y[4], 1), 1)
    for t, r in F:
        h = int(round((t-T0)/3600))
        if hd <= h <= NH: CF[i, h] += r
CF = np.cumsum(CF, 1); c = np.log(HC[:, 3].astype(float)); r = np.diff(c, axis=1, prepend=np.nan); cs = np.cumsum(np.nan_to_num(r)**2, 1); S7 = np.full((M, NH), np.nan, np.float32); S7[:, 168:] = np.sqrt((cs[:, 168:]-cs[:, :-168])/7); cq = np.cumsum(Q.astype(float), 1); Q7 = np.zeros((M, NH), np.float32); Q7[:, 168:] = (cq[:, 168:]-cq[:, :-168])/7; STB = {"USDC", "BUSD", "TUSD", "FDUSD", "USDP", "EUR", "GBP", "AEUR", "USD1", "BTCDOM", "DEFI", "BTCST", "FOOTBALL", "BLUEBIRD"}
OK = np.isfinite(c) & (Q7 >= 3e6) & np.isfinite(S7) & (np.cumsum(np.isfinite(c), 1) >= 336); OK[[i for i, n in enumerate(names) if n in STB]] = False
MK = np.full((3, NH), np.nan, np.float32); R1 = np.clip(r, -.3, .3)
for h in range(200, NH):
    g = OK[:, h-1] & np.isfinite(R1[:, h]); 
    if g.sum() >= 20: MK[0, h] = R1[g, h].mean()
    for k, d in ((1, 24), (2, 24)):
        pass
def fwd(d):
    o = np.full(NH, np.nan, np.float32)
    for h in range(200, NH-d):
        v = c[OK[:, h], h+d]-c[OK[:, h], h]; v = v[np.isfinite(v)]
        if len(v) >= 20: o[h] = np.expm1(np.clip(v, -.7, .7)).mean()
    return o
MK[1] = fwd(24); MK[2] = fwd(4); kn = set()
for s in ("upbit", "bithumb"): kn |= {m["market"][4:] for m in get({"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}[s]+"/market/all") or [] if m["market"].startswith("KRW-")}
mp = {k: n for k in kn for n in (k, "1000"+k, "1000000"+k, "1M"+k) if n in ix}; kc = sorted(mp); print("монет Кореи", len(kn), "есть на Binance", len(kc), "нет:", sorted(kn-set(kc))[:60], flush=True); W = np.full((len(kc), 3, N), np.nan, np.float32); jx = collections.defaultdict(list); [jx[mp[k]].append(i) for i, k in enumerate(kc)]
for Y in (2021, 2022, 2023, 2024, 2025, 2026):
    m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); nm = [str(x) for x in m["names"]]; X = m["X"]; a = (int(m["T0"])-T0)//900
    for j, n in enumerate(nm):
        for i in jx.get(n, []): u = np.arange(X.shape[2])+a; g = (u >= 0) & (u < N) & np.isfinite(X[2, j]); W[i][:, u[g]] = X[:, j][:, g]
d15 = (D0-T0)//900
for k, i in ((k, i) for i, k in enumerate(kc)):
    r = DD.get(mp[k]+"USDT")
    if r is not None: W[i][:, d15:d15+2976] = r[1][1:4]
print("заполнено 15-минуток по годам", {y: round(float(np.isfinite(W[:, 2, (ts(y, 1, 1)-T0)//900:(ts(y+1, 1, 1)-T0)//900]).mean()), 2) for y in range(2022, 2027)}, "в декабре", round(float(np.isfinite(W[:, 2, d15:]).mean()), 2)); print("сверка часа и 15 минут: медиана |разницы|", float(np.nanmedian(np.abs(W[:, 2, 3::4]/HC[[ix[mp[k]] for k in kc], 3][:, :N//4]-1))))
os.makedirs("give", exist_ok=True); np.savez_compressed("give/w15.npz", T0=T0, kc=np.array(kc), bn=np.array([mp[k] for k in kc]), W=W, bix=np.array([ix[mp[k]] for k in kc])); np.savez_compressed("give/wh.npz", T0=T0, names=np.array(names), HC=HC, Q=Q, TB=TB.astype(np.float16), CF=CF.astype(np.float32), S7=S7, Q7=Q7, OK=OK, MK=MK, OI=OI, LS=LS.astype(np.float16), TP=TP.astype(np.float16), PR=PR.astype(np.float32))
for nm_, P_ in (("позиции", OI), ("толпа", LS), ("премия", PR)): print(nm_, "медиана ноябрь", float(np.nanmedian(P_[:, hd-720:hd])), "декабрь", float(np.nanmedian(P_[:, hd:])), "полнота", round(float(np.isfinite(P_[:, hd:]).mean()/max(np.isfinite(HC[:, 3, hd:]).mean(), 1e-9)), 2))
g = np.isfinite(MK[1]); print("рынок за сутки вперёд: +3%% и больше в %.0f из 100 часов; конец" % (100*(MK[1][g] >= .03).mean()))
