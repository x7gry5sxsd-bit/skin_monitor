"""Слышать людей: часы по монетам, люди, снимок. PREREG_HEAR.md"""
from dec_exlib import *
def load(eras_=("y22", "old", "new")):
    fetch(RUNF, "dec_feat", "data"); Z = {}
    for e in eras_:
        z = np.load(glob.glob(f"data/**/hour_{e}.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}
        for k in ("H", "q", "tb", "cf", "s7", "oi", "lsr", "top", "prem", "W7", "W0", "W1", "infl"): z[k] = z[k].astype(np.float32)
        z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); bad = np.array([n in STB for n in z["names"]]); z["ok"] = z["ok"] & ~bad[:, None]; Z[e] = z
    return Z
def snap(z, h):
    """снимок всеми приборами на закрытии часа h"""
    c = z["H"][:, 3]; a = np.log(c[:, h]); g = lambda w: a-np.log(c[:, h-w]); s = z["s7"][:, h]; mx, mn = np.nanmax(z["H"][:, 1, h-335:h+1], 1), np.nanmin(z["H"][:, 2, h-335:h+1], 1); o = np.log(z["oi"]); L = np.log(z["lsr"]); q = z["q"]
    return np.stack([g(4)/s, g(24)/s, g(168)/s/2.6, (a-np.log(mx))/s, (a-np.log(mn))/s, np.log(s), o[:, h]-o[:, h-24], o[:, h]-o[:, h-168], L[:, h], L[:, h]-L[:, h-24], L[:, h]-L[:, h-72], np.log(z["top"][:, h]), np.arcsinh(z["prem"][:, h]/10), z["W7"][:, h], z["W0"][:, h], z["W1"][:, h], np.log((np.nansum(q[:, h-23:h+1], 1)+1)/(np.nansum(q[:, h-167:h+1], 1)/7+1)), np.nanmean(z["tb"][:, h-23:h+1], 1)], 1)
SN = ("ход 4ч", "ход сутки", "ход неделя", "от максимума 14д", "от минимума 14д", "размах", "позиции сутки", "позиции неделя", "толпа", "толпа сдвиг сутки", "толпа сдвиг 3д", "крупные", "премия", "вошли за сутки", "боль лонгов", "боль шортов", "оборот", "покупки")
