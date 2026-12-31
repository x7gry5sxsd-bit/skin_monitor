"""От знания к заработку: общее. Правила — PREREG_EDGE.md."""
from anylib import *
LJ = json.load(open("step2/out/any_two/lin.json")); LN = LJ["признаки"]
def prep():
    nm, P, W, Q, G2, cf = base()
    for n_ in NON+["BTCDOM", "USDC"]:
        if n_ in nm: Q["ok"][nm.index(n_)] = False
    lc = Q["lc"]; Q["s24"] = np.sqrt(np.maximum(roll(Q["r1"]**2, 24, "mean"), 1e-9)*24); Q["s30"] = np.sqrt(np.maximum(roll(Q["r1"]**2, 720, "mean"), 1e-9)*24); Q["loi"] = np.log(P["oi"]); return nm, P, W, Q, G2, cf
def cross(P, W, Q, t):
    """14 признаков бота у всех годных монет часа t → индексы и ранги −0,5…0,5"""
    lc, ok = Q["lc"], Q["ok"]; k = np.where(ok[:, t] & np.isfinite(lc[:, t-720]))[0]
    if len(k) < 30: return k, None, None
    v24 = np.nansum(P["q"][k, t-23:t+1], 1); hi, lo = np.nanmax(P["h"][k, t-719:t+1], 1), np.nanmin(P["l"][k, t-719:t+1], 1); d = lambda h: lc[k, t]-lc[k, t-h]
    F = [Q["s7"][k, t], W[k, 7, t], Q["loi"][k, t]+lc[k, t]-np.log(np.maximum(v24, 1)), W[k, 2, t], W[k, 3, t], W[k, 0, t], W[k, 1, t], P["lsr"][k, t], d(24), d(168), d(720), Q["loi"][k, t]-Q["loi"][k, t-24], (lc[k, t]-np.log(lo))/np.maximum(np.log(hi/lo), 1e-6), Q["s24"][k, t]/Q["s7"][k, t]]
    R = np.zeros((len(k), 14))
    for j, v in enumerate(F):
        z = np.isfinite(v)
        if z.sum() >= 30: R[z, j] = rankdata(v[z])/z.sum()-.5
    return k, R, F
lean = lambda R, h: 1/(1+np.exp(-(LJ[str(h)]["b"]+R@np.array(LJ[str(h)]["w"]))))
def day_t(x, t, blk=24): x = np.asarray(x, float); k = np.isfinite(x); return ct(x[k], (np.asarray(t)[k]//blk).tolist()) if k.sum() > 30 else float("nan")
