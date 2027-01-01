"""Экзамен на прошлом: моменты, досье, деньги. PREREG_DECIDE.md"""
from dec_lib import *
import re
RUNF, RUNN, RUND = 53062459799, 53062631955, 53062356991; ERAS = ("y22", "old", "new"); SEED = 20270101
def eras():
    Z = {}
    for e in ERAS:
        z = np.load(glob.glob(f"data/**/hour_{e}.npz", recursive=True)[0]); Z[e] = {k: z[k] for k in z.files}
    return Z
def moments(Z, n=30):
    r = np.random.default_rng(SEED); mo = [("y22", 2022, m) for m in range(3, 12)]+[("old", y, m) for y in (2023, 2024) for m in range(1, 13) if (y, m) >= (2023, 3) and (y, m) <= (2024, 11)]+[("new", y, m) for y in (2025, 2026) for m in range(1, 13) if (y, m) >= (2025, 3) and (y, m) <= (2026, 11)]; L = []
    for i in r.permutation(len(mo)):
        e, y, m = mo[i]; t = ts(y, m, int(r.integers(1, 29)), int(r.integers(0, 24)))
        if m == 11 and y in (2024, 2026): t = ts(y, m, int(r.integers(1, 27 if y == 2024 else 25)), int(r.integers(0, 24)))
        if all(abs(t-x[1]) >= 25*86400 for x in L): L.append((e, t))
        if len(L) == n: break
    return L
def pick(z, h, r):
    """12 монет по правилу: 3 сильных, 2 слабых, 2 с притоком, дорогие лонги, дорогие шорты, 3 случайных"""
    H = z["H"]; c = H[:, 3]; i0 = np.where(z["ok"][:, h] & np.isfinite(c[:, h]) & np.isfinite(c[:, h-720]) & np.isfinite(z["W7"][:, h]) & np.isfinite(z["prem"][:, h]))[0]; i0 = np.array([i for i in i0 if str(z["names"][i]) not in STB | {"BTC"}]); r30 = np.log(c[i0, h]/c[i0, h-720]); S_ = []
    def add(o, k):
        for i in o:
            if i not in S_ and k > 0: S_.append(i); k -= 1
    add(i0[np.argsort(-r30)], 3); add(i0[np.argsort(r30)], 2); add(i0[np.argsort(-z["W7"][i0, h].astype(float))], 2); add(i0[np.argsort(-z["prem"][i0, h])], 1); add(i0[np.argsort(z["prem"][i0, h])], 1); add(r.permutation(i0), 3); return r.permutation(S_), i0
@njit(cache=False)
def walk(o, h, l, c, cf, t, d, s, k0, kt, mx):
    """вход по открытию часа t+1, отмена k0·s, подтяжка kt·s от лучшего закрытия (0 — нет), не дольше mx часов; → доход до издержек, часов"""
    a = t+1; N = len(c); e = o[a]; st = e*(1-d*k0*s) if k0 > 0 else (0. if d > 0 else 1e18); best = e; last = e; j = a
    while j < min(N, a+mx):
        if np.isfinite(c[j]):
            if (d > 0 and l[j] <= st) or (d < 0 and h[j] >= st):
                x = min(st, o[j])*.995 if d > 0 else max(st, o[j])*1.005; return d*(x/e-1)-d*(cf[j]-cf[a]), j-a
            last = c[j]
            if d*(c[j]-best) > 0: best = c[j]
            if kt > 0:
                n = best*(1-d*kt*s)
                if d*(n-st) > 0: st = n
        j += 1
    return d*(last/e-1)-d*(cf[min(j, N)]-cf[a]), j-a
