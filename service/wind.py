"""ВЕТЕР: что движется снаружи, куда и до каких монет ещё не дошло. Индексы, чипы, крипто-акции, металлы и нефть — те же контракты Gate, часы общие с монетами.
Признаки повторяют step2/wind_get.py (ветка claude/step2-causes): на них училась модель. Правила: PREREG_NOW.md, раздел «Ветер»."""
import collections, json, math, os, pickle, time
import numpy as np
WIND = ["QQQ", "SPY", "SOXL", "NVDA", "TSLA", "MU", "MSTR", "COIN", "CRCL", "EWY", "XAU", "XAG", "CL", "EUR"]; K4 = (5, 30, 120, 600)
RU = {"QQQ": "Nasdaq", "SPY": "S&P 500", "SOXL": "чипы (SOXL)", "NVDA": "Nvidia", "TSLA": "Tesla", "MU": "Micron", "MSTR": "Strategy", "COIN": "Coinbase", "CRCL": "Circle", "EWY": "Корея (EWY)", "XAU": "золото", "XAG": "серебро", "CL": "нефть", "EUR": "евро"}
def ny(t):
    """смещение Нью-Йорка от UTC в секундах: второе воскресенье марта — первое воскресенье ноября"""
    y = time.gmtime(t).tm_year; import calendar; sun = lambda m, n: [d for d in range(1, 32 if m == 3 else 31) if calendar.weekday(y, m, d) == 6][n - 1]; a, b = calendar.timegm((y, 3, sun(3, 2), 7, 0, 0)), calendar.timegm((y, 11, sun(11, 1), 6, 0, 0)); return 14400 if a <= t < b else 18000
class Wind:
    def __init__(z, js, G, f): z.js, z.G, z.f = js, G, f; z.S = None; z.g = z.b = None; z.at = 0; z.names = []; z.mods = {}; z.last = {}
    def fit(z, B, now, names):
        """чувствительность монет к BTC и к каждому ветру: пятиминутки прошлых шести-семи дней, как на истории"""
        n = 1700; e = now // 300 * 300; g = e - n * 300 + 300 * np.arange(n); W = np.full((len(WIND), n), np.nan)
        for i, c in enumerate(WIND):
            if c not in names: continue
            for x in z.js(f"{z.G}/candlesticks", contract=f"{c}_USDT", interval="5m", **{"from": int(g[0]), "to": int(g[-1])}) or []:
                j = (int(x["t"]) - g[0]) // 300
                if 0 <= j < n and z.f(x["c"]) > 0: W[i, j] = math.log(z.f(x["c"]))
        ff = lambda a: (lambda ix: a[np.arange(len(a))[:, None], ix])(np.maximum.accumulate(np.where(np.isfinite(a), np.arange(a.shape[1]), 0), 1)); W = ff(W); live = np.isfinite(W).mean(1) > .9
        S = np.array([np.sqrt(max(np.nanmean(np.diff(w[-289:]) ** 2) / 5, 1e-8)) if ok else np.nan for w, ok in zip(W, live)])
        j = (g + 240) // 60 - B.m0; k = (j >= 0) & (j <= B.t); C = np.log(ff(B.A["c"][:, :B.t + 1].astype(float)))[:, j[k]]; rc = np.nan_to_num(np.clip(np.diff(C, axis=1), -.06, .06)); rw = np.nan_to_num(np.clip(np.diff(W[:, k], axis=1), -.06, .06)); q = rc[B.ix["BTC"]]; z.b = (rc @ q) / (q @ q + 1e-12); s = rw.std(1) + 1e-12; ok = live & (rw.std(1) > 1e-6); Z = rw / s[:, None] * ok[:, None]; A = Z @ Z.T + .1 * Z.shape[1] * np.eye(len(WIND)); z.g = np.linalg.solve(A, Z @ rc.T).T / s * ok; z.S = S; z.live = live; z.at = now; return z
    def feats(z, D, W, s, Sm, ix):
        """D — секунды монет, W — секунды ветров (одно начало отсчёта), s — последняя закрытая секунда, Sm — обычный ход монет за минуту"""
        P, Q = D.A["p"], W.A["p"]; o = np.ones(len(ix)); F = {}; b, e = D.ix["BTC"], D.ix["ETH"]; s1 = Sm / math.sqrt(60); w1 = z.S / math.sqrt(60); t = D.t0 + s; mk = np.ones(len(P), bool); mk[[b, e]] = False; nn = lambda x: np.where(np.isfinite(x), x, 0); dw = {}
        for k in K4:
            q = math.sqrt(k); d = nn(P[:, s] - P[:, s - k]); w = nn(Q[:, s] - Q[:, s - k]); w = np.where(z.live, w, 0); dw[k] = w; rc = d[ix]; We = z.g @ w; F[f"С монета {k}"] = rc / (s1[ix] * q); F[f"С BTC {k}"] = o * d[b] / (s1[b] * q); F[f"С ETH {k}"] = o * d[e] / (s1[e] * q); F[f"С рынок {k}"] = o * d[mk].mean() / (s1[b] * q); F[f"С не дошло BTC {k}"] = (z.b[ix] * d[b] - rc) / (s1[ix] * q); F[f"В ветер {k}"] = We[ix] / (s1[ix] * q); F[f"В не дошло {k}"] = (We[ix] - rc) / (s1[ix] * q); F[f"В не дошло до BTC {k}"] = o * (We[b] - d[b]) / (s1[b] * q)
            for n, a in (("QQQ", 0), ("SOXL", 2), ("MSTR", 6), ("XAU", 10), ("CL", 12), ("EUR", 13)): F[f"В {n} {k}"] = o * w[a] / (w1[a] * q) if z.live[a] else o * np.nan
        fl = lambda A, a, k: (A["b"][a, s - k + 1:s + 1].sum(-1) - A["s"][a, s - k + 1:s + 1].sum(-1)) / (A["b"][a, s - k + 1:s + 1].sum(-1) + A["s"][a, s - k + 1:s + 1].sum(-1) + 1)
        for k in (5, 30, 300): F[f"С поток BTC {k}"] = o * fl(D.A, b, k); F[f"С поток монеты {k}"] = fl(D.A, ix, k); F[f"В поток QQQ {k}"] = o * fl(W.A, 0, k); F[f"В поток SOXL {k}"] = o * fl(W.A, 2, k); F[f"В поток MSTR {k}"] = o * fl(W.A, 6, k)
        rv = lambda X, S: np.sqrt(np.nanmean(np.diff(X[..., s - 600:s + 1:10], axis=-1) ** 2, -1) * 6) / S
        F["С буря"] = np.log(rv(P[ix], Sm[ix]) + 1e-3); F["С буря BTC"] = o * np.log(rv(P[b], Sm[b]) + 1e-3); F["В буря QQQ"] = o * np.log(rv(Q[0], z.S[0]) + 1e-3); F["В буря XAU"] = o * np.log(rv(Q[10], z.S[10]) + 1e-3); F["С бета"] = z.b[ix]; F["С S"] = np.log(Sm[ix]); F["С час Нью-Йорка"] = o * (((t - ny(t)) % 86400) / 3600); F["С выходной"] = o * (time.gmtime(t).tm_wday >= 5); return F, dw
    def why(z, i, dw, D, s, up):
        """простая фраза: кто дул и сколько дошло"""
        n1 = lambda a: f"{a if abs(a) >= .005 else 0:+.2f}%".replace("+0.00", "0.00").replace(".", ",").replace("-", "−"); best = max(((abs(z.g[i, a] * dw[k][a]) / math.sqrt(k), a, k) for k in (30, 120, 600) for a in range(len(WIND)) if z.live[a]), default=(0, 0, 30)); v, a, k = best; b = D.ix["BTC"]; t = {30: "за полминуты", 120: "за 2 минуты", 600: "за 10 минут"}[k]; m = D.A["p"][i, s] - D.A["p"][i, s - k]; q = D.A["p"][b, s] - D.A["p"][b, s - k]
        return f"{t} {RU[WIND[a]]} {n1(100 * dw[k][a])}, биткоин {n1(100 * q)}, а монета {n1(100 * m)}"
    def wave(z, i, D, s, F, j):
        """почему говорит «волна»: что уже случилось вокруг и чего ещё нет у монеты"""
        n1 = lambda a: f"{100 * a if abs(a) >= 5e-5 else 0:+.2f}%".replace("+0.00", "0.00").replace(".", ",").replace("-", "−"); P = D.A["p"]; b = D.ix["BTC"]; m = lambda a, k: float(P[a, s] - P[a, s - k]); k = max((5, 30, 120), key=lambda k: abs(F[f"С не дошло BTC {k}"][j])); t = {5: "за 5 секунд", 30: "за полминуты", 120: "за 2 минуты"}[k]; f = float(F["С поток монеты 30"][j]); fl = "" if abs(f) < .4 else f"; по рынку её {'покупают' if f > 0 else 'продают'}"
        return f"{t} биткоин {n1(m(b, k))}, монета {n1(m(i, k))}{fl}"
