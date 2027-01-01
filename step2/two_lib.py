"""Два мира: хор и солисты. PREREG_PUPIL.md"""
from hear_lib import *
from scipy.stats import rankdata
M0 = .010; WN = ("хор", "подпевают", "солисты"); YS = (2022, 2023, 2024, 2025, 2026)
def worlds(z):
    """доля хора D на конец каждых 4 часов: D[монета, t//4], t — час закрытия (t%4==3)"""
    c = np.log(z["H"][:, 3].astype(float)); M, N = c.shape; n4 = N//4; C = c[:, 3::4][:, :n4]; r = np.diff(C, axis=1, prepend=np.nan); nm = list(z["names"]); mk = (r[nm.index("BTC")]+r[nm.index("ETH")])/2; g = np.isfinite(r) & np.isfinite(mk); R = np.where(g, r, 0); X = np.where(g, mk, 0); cs = lambda a: np.cumsum(a, 1); W = 180
    def ro(a): b = cs(a); o = np.full(a.shape, np.nan); o[:, W:] = b[:, W:]-b[:, :-W]; return o
    n, sx, sy, xx, yy, xy = ro(g.astype(float)), ro(X), ro(R), ro(X*X), ro(R*R), ro(X*R); vx = xx/n-(sx/n)**2; vy = yy/n-(sy/n)**2; cv = xy/n-sx*sy/n**2; be = cv/np.maximum(vx, 1e-12); se2 = np.maximum(vy-be*cv, 1e-12); D = be**2*M0**2/(be**2*M0**2+se2); D[n < 150] = np.nan; R2 = cv**2/np.maximum(vx*vy, 1e-18); R2[n < 150] = np.nan; return D, be, np.sqrt(se2), R2
def wof(d): return np.where(~np.isfinite(d), -1, np.where(d >= .5, 0, np.where(d < .25, 2, 1)))
def at(D, t): return D[:, min((t+1)//4-1, D.shape[1]-1)]
def yrs(z, N): return np.array([time.gmtime(z["T0"]+t*3600).tm_year for t in range(N)])
def wkt(L):
    """[(неделя, значение)] → среднее, t, n"""
    d = collections.defaultdict(list); [d[a].append(b) for a, b in L if np.isfinite(b)]; m = np.array([np.mean(v) for v in d.values()]); return (m.mean(), m.mean()/max(m.std(ddof=1), 1e-12)*math.sqrt(len(m)), len(L)) if len(m) > 5 else (np.nan, 0., len(L))
def row(B, key, sc=100): 
    v = [wkt(B.get((*key, y), [])) for y in YS]; ts_ = [x[1] for x in v if np.isfinite(x[0])]; T = sum(ts_)/math.sqrt(max(len(ts_), 1)); return " ".join("%+.2f(%.1f)" % (sc*x[0], x[1]) if np.isfinite(x[0]) else "—" for x in v), T, [x[0] for x in v]
