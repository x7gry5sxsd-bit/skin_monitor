"""Этап 2: один выбранный набор и разрезы. NETFIN: {"q": [...], "лестница": 0/1, "только": "трад"|"всё", ...}"""
import numpy as np
PREV = {}
def fwd(x, k):
    """было ли событие в ближайшие k шагов"""
    c = np.concatenate([[0], np.cumsum(x)]); i = np.arange(len(x)); return c[np.minimum(i+k+1, len(x))]-c[i] > 0
def day(FIN, g, c, d, U, QM, px, TR, N, X):
    if FIN.get("только") == "трад" and not g["trad"]: return
    q = tuple(FIN["q"]); go = N.run4 if FIN.get("лестница") else N.run; W0, WP = g["WW"][1], g["WW"][2]; rat = WP/np.maximum(W0, .1); oth = PREV.get("r", rat); PREV["r"] = rat; lm = g["lm"]; st = np.zeros(X.DS, bool); st[:-100] = np.abs(lm[100:]-lm[:-100])*1e4 >= np.repeat(np.maximum(W0, 5), 600)[:-100]
    def w(k): return q[:1]+(k,)+((0.,) if k == 0 else q[2:3])+q[3:]
    al1 = q[:4]+(1,)+q[5:]; V = {"главный": (q, {}), "без погоды": (w(0), {}), "обычный размах": (w(1), {}), "прогноз": (w(2), {}), "идеал": (w(3), {}), "погода чужой монеты": (w(2), dict(W_=W0*oth)), "погода получасом раньше": (w(2), dict(W_=np.concatenate([WP[:30], WP[:-30]]))), "задержка 0,1 с": (q, dict(LAT=1)), "задержка 1 с": (q, dict(LAT=10)), "в очередь": ((0,)+q[1:], {}), "без тревоги": (q[:4]+(0,)+q[5:], {})}
    if FIN.get("перебивают"): V = {"меня перебивают": (q, dict(jump=True)), "меня перебивают, без погоды": (w(0), dict(jump=True)), "меня перебивают, прогноз": (w(2), dict(jump=True))}
    for u in (() if FIN.get("перебивают") else (200, 1000, 5000)): V[f"заявка {u} $"] = (q, dict(U=u))
    for s in (() if FIN.get("перебивают") else (0, 1, 5, 30, 60)): V[f"идеальная тревога за {s} с"] = (al1, dict(AL=fwd(st, s*10)))
    if not FIN.get("перебивают"): V["та же тревога на час позже"] = (al1, dict(AL=np.roll(fwd(st, 50), 36000)))
    if FIN.get("метроном"):                                                               # убираю сделки робота-метронома: они не исполняют мои заявки
        k = ~g["rb"]; h = dict(g, tt=g["tt"][k], tp=g["tp"][k], tq=g["tq"][k]); usd = np.abs(g["tq"])*QM*px; TR.append(("доля метронома", c, d, U, np.array([[len(k), (~k).sum(), 0, usd.sum(), usd[~k].sum(), 0, 0, 1]], np.float32)))
        for nm, z, kw in (("главный", q, {}), ("прогноз", w(2), {}), ("без погоды", w(0), {}), ("в очередь", (0,)+q[1:], {}), ("меня перебивают", q, dict(jump=True)), ("идеал", w(3), {})):
            for tag, gg in ((", без метронома", h), ("", g)):
                r, qt = N.run(gg, z, U, QM, **kw)
                if len(r): TR.append((nm+tag, c, d, U, r[:, :8].astype(np.float32)))
        return
    if not g["trad"]: V = {k: V[k] for k in ("главный", "без погоды", "прогноз", "идеал", "в очередь", "меня перебивают") if k in V}      # крипта: только чтобы показать каток
    for nm, (z, kw) in V.items():
        if FIN.get("лестница") and nm == "в очередь": continue
        kw = dict(kw); U_ = max(round(kw.pop("U", 50)/(QM*px)), 1)*QM*px if "U" in kw else U; r, qt = go(g, z, U_, QM, **kw)
        if len(r): TR.append((nm, c, d, U_, r[:, [0, 1, 2, 3, 4, 5, 6, 7]].astype(np.float32)))
