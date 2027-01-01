"""Итог каталога с честной пустышкой (чужое будущее) и сам каталог строками. Аргументы: прогон настоящих, прогон пустышек. PREREG_PUPIL.md, раздел 7"""
from two_lib import *
fetch(int(sys.argv[1]), "scan-*", "ca/a"); fetch(int(sys.argv[2]), "scan-*", "ca/b"); subprocess.run([sys.executable, "-m", "pip", "install", "-q", "TA-Lib", "pandas-ta-classic", "finta", "pandas"], check=True)
def yt(z, key, cnt, p=None):
    SU, CN = (z[key], z[cnt]) if p is None else (z[key][p], z[cnt][p]); T = {}
    for y in YS:
        w = z["yw"] == y
        if w.sum() < 20: continue
        with np.errstate(all="ignore"): v = np.where(CN[..., w] > 0, SU[..., w]/np.maximum(CN[..., w], 1), np.nan); n = np.isfinite(v).sum(-1); m = np.nanmean(v, -1); t = m/np.nanstd(v, -1, ddof=1)*np.sqrt(n); t[n < 12] = np.nan; m[n < 12] = np.nan
        T[y] = (t, m)
    return T
def full(tf, p=None):
    sh, d = (0, "a") if p is None else (-1, "b"); Z = {e: np.load(glob.glob(f"ca/{d}/**/scan_{e}_{tf}_{sh}.npz", recursive=True)[0]) for e in ("y22", "old", "new")}; nm = [str(x) for x in Z["new"]["names"]]; nh = Z["new"]["SU"].shape[2]; A = np.full((2, len(nm), 3, nh, 5), np.nan)
    for e, z in Z.items():
        ix = {str(x): k for k, x in enumerate(z["names"])}; k = np.array([ix.get(n, -1) for n in nm]); g = k >= 0
        for y, (t, m) in (yt(z, "SU", "CN") if p is None else yt(z, "SP", "CP", p)).items(): A[0][g, :, :, YS.index(y)] = t[k[g]]; A[1][g, :, :, YS.index(y)] = m[k[g]]
    n = np.isfinite(A[0]).sum(-1); c = np.nansum(A[0], -1)/np.sqrt(np.maximum(n, 1)); s = (n >= 4) & (np.abs(np.nansum(np.sign(A[0]), -1)) == n); return nm, [str(x) for x in Z["new"]["kind"]], [int(h) for h in Z["new"]["HZ"]], A, c, s, n, Z
ALL = {}; ROW = collections.defaultdict(dict); TOT = 0; TH = collections.defaultdict(list)
for tf in (1, 4, 24):
    nm, kind, hz, A, c, s, n, Z = full(tf); NL = [full(tf, p) for p in range(4)]; nh = len(hz); print("\nсвеча %d ч, выходов %d" % (tf, len(nm)))
    for lab, sl in (("деньги", slice(0, nh)), ("покупки толпы", slice(nh, nh+1)), ("сдвиг толпы", slice(nh+1, nh+2)), ("позиции", slice(nh+2, nh+3))):
        for j in range(3):
            f = lambda C, S, q: int((S[:, j, sl] & (np.abs(C[:, j, sl]) >= q)).sum()); b = lambda C, S: np.abs(np.where(S[:, j, sl], C[:, j, sl], 0)).max(); k = int((n[:, j, sl] >= 4).sum()); TOT += k*(lab == "деньги"); nb = [b(x[4], x[5]) for x in NL]; TH[lab, j].append((b(c, s), max(nb))); print("  %-14s %-9s попыток %5d | |t|≥3: %3d (чужое будущее %s) | ≥4: %3d (%s) | лучшее %.1f (%s)" % (lab, WN[j], k, f(c, s, 3), "/".join(str(f(x[4], x[5], 3)) for x in NL), f(c, s, 4), "/".join(str(f(x[4], x[5], 4)) for x in NL), b(c, s), "/".join("%.1f" % x for x in nb)))
    a, b = c[:, 0, :nh], c[:, 2, :nh]; g = np.isfinite(a) & np.isfinite(b); print("  согласны ли миры: связь t хора и t солистов по индикаторам %+.2f; явно противоположных (|t|≥2,5 у обоих и разный знак): %d" % (np.corrcoef(a[g], b[g])[0, 1], ((a*b < 0) & (np.abs(a) >= 2.5) & (np.abs(b) >= 2.5)).sum()))
    for i, x in enumerate(nm):
        for j in (0, 2): h = int(np.nanargmax(np.where(np.isfinite(c[i, j, :nh]), np.abs(c[i, j, :nh]), -1))); ROW[x][tf, j] = (round(float(c[i, j, h]), 1), hz[h], bool(s[i, j, h]), round(100*float(np.nanmean(A[1][i, j, h])), 2))
        ROW[x][tf, "кто"] = (round(float(c[i, 0, nh]), 1), round(float(c[i, 2, nh]), 1), round(float(c[i, 0, nh+1]), 1), round(float(c[i, 2, nh+1]), 1))
    ALL[tf] = (nm, kind, Z)
print("\nвсего попыток про деньги", TOT); [print("  ", k, "настоящее лучшее %.1f, чужое будущее %.1f" % (max(a for a, _ in v), max(b for _, b in v))) for k, v in TH.items()]
# семьи на 4 часах
from scipy.cluster.hierarchy import linkage, fcluster; from scipy.spatial.distance import squareform
nm, kind, Z = ALL[4]; cm = [x for x, q in zip(nm, kind) if q != "событие" and all(x in list(map(str, z["names"])) for z in Z.values())]; F = np.mean([np.abs(z["fam"][np.ix_(k, k)]) for z in Z.values() for k in [[list(map(str, z["names"])).index(n) for n in cm]]], 0); X = 1-np.clip((F+F.T)/2, 0, 1); np.fill_diagonal(X, 0); cl = fcluster(linkage(squareform(X, checks=False), "average"), .2, "distance"); FA = {}
for q in np.unique(cl): g = np.where(cl == q)[0]; r = cm[g[np.argmax(F[np.ix_(g, g)].mean(1))]]; [FA.__setitem__(cm[a], r) for a in g]
sz = collections.Counter(FA.values()); print("семей на 4 ч:", len(sz), "одиночек", sum(v == 1 for v in sz.values()), "; выходов в семьях больше одного:", sum(v for v in sz.values() if v > 1))
import talib; from talib import abstract; import pandas_ta_classic as pt, finta, inspect
def about(x):
    f = x.split(".")[0]
    try:
        if f.startswith("pta "): d = (inspect.getdoc(getattr(pt, f[4:])) or "").strip().split("\n")[0][:80]; return "pandas-ta-classic", d
        if f.startswith("finta "): d = (inspect.getdoc(getattr(finta.TA, f[6:])) or "").strip().replace("\n", " ")[:80]; return "finta", d
        if f.startswith("сво"): return "своя", ""
        i = abstract.Function(f).info; return "TA-Lib", i["display_name"]+(" ("+", ".join(f"{k}={v}" for k, v in i["parameters"].items())+")" if i["parameters"] else "")
    except Exception as e: return "TA-Lib", ""
KD = dict(zip(nm, kind)); print("КАТАЛОГ"); 
for x in nm: l, d = about(x); print("@@"+json.dumps([x, KD[x], FA.get(x, "свечная модель" if KD[x] == "событие" else x), l, d[:110], *[ROW[x].get((tf, j)) for j in (0, 2) for tf in (1, 4, 24)], ROW[x].get((4, "кто"))], ensure_ascii=False))
print("BAD", "; ".join(str(b) for b in ALL[4][2]["new"]["bad"])); print("конец")
