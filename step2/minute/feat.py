"""Признаки минуты. ОДНА функция и для истории, и для живой записи: иначе модель учится на одном, а работает на другом."""
import numpy as np
RAW = ("bid", "ask", "bs", "as", "b5", "a5", "gb", "gs", "op", "ob", "os", "np", "nb", "ns")      # посекундно: стакан Gate, сделки Gate, OKX (своп), Binance (спот)
NAMES = ["перекос1", "перекос1_10с", "перекос1_60с", "перекос5", "перекос5_60с", "микроцена", "спред", "стоит", "ход5", "ход15", "ход60", "ход300", "поток10", "поток60", "поток300", "оборот60", "оборот10",
         "okx_разрыв", "okx_ход5", "okx_ход15", "okx_ход60", "okx_поток10", "okx_поток60", "okx_оборот60", "bn_разрыв", "bn_ход5", "bn_ход15", "bn_ход60", "bn_поток10", "bn_поток60", "bn_оборот60",
         "btc_ход5", "btc_ход15", "btc_ход60", "btc_разрыв", "размах5к30"]
WARM = 1860
def ffill(a):
    k = np.where(np.isfinite(a), np.arange(len(a)), 0); np.maximum.accumulate(k, out=k); return a[k]
def cs(a): return np.concatenate([[0.0], np.cumsum(np.nan_to_num(a))])
def feats(D, i, B=None):
    """D — словарь посекундных рядов одной монеты, i — номера секунд решения (≥ WARM), B — такой же словарь BTC. → (len(i), 36)"""
    i = np.asarray(i); bid, ask = ffill(D["bid"]), ffill(D["ask"]); mid = (bid + ask) / 2; lm = np.log(mid); bs, as_, b5, a5 = (ffill(D[k]) for k in ("bs", "as", "b5", "a5"))
    s = lambda c, n: c[i + 1] - c[i + 1 - n]                                     # сумма последних n секунд, секунда i включена
    r = lambda x, n: x[i] - x[i - n]
    q60 = np.zeros(len(lm)); q60[60:] = (lm[60:] - lm[:-60]) ** 2; c60 = cs(q60); sg = np.maximum(np.sqrt(s(c60, 1800) / 1800), 1e-4); sg5 = np.maximum(np.sqrt(s(c60, 300) / 300), 2e-5)
    i1, i5 = (bs - as_) / (bs + as_ + 1e-12), (b5 - a5) / (b5 + a5 + 1e-12); c1, c5 = cs(i1), cs(i5); sp = (ask - bid) / mid; st = np.zeros(len(lm)); st[1:] = lm[1:] == lm[:-1]
    o = [i1[i], s(c1, 10) / 10, s(c1, 60) / 60, i5[i], s(c5, 60) / 60, (i1 * sp / 2)[i] / sg, sp[i] / sg, s(cs(st), 1800) / 1800, r(lm, 5) / sg, r(lm, 15) / sg, r(lm, 60) / sg, r(lm, 300) / sg]
    def flow(b, a, long=False):
        cb, ca = cs(b), cs(a); f = lambda n: (s(cb, n) - s(ca, n)) / (s(cb, n) + s(ca, n) + 1e-12); v = lambda n: s(cb, n) + s(ca, n); base = v(1800) / 1800
        w = lambda n: np.log((v(n) / n + .05 * base + 1e-12) / (base * 1.05 + 1e-12)); return ([f(10), f(60), f(300), w(60), w(10)] if long else [f(10), f(60), w(60)])
    o += flow(D["gb"], D["gs"], True)
    def other(p, b, a):
        if not np.isfinite(p).any(): return [np.full(len(i), np.nan)] * 7
        lp = np.log(ffill(p)); g = lp - lm; g = np.where(np.isfinite(g), g, 0); return [(g[i] - s(cs(g), 600) / 600) / sg, r(lp, 5) / sg, r(lp, 15) / sg, r(lp, 60) / sg] + flow(b, a)
    o += other(D["op"], D["ob"], D["os"]) + other(D["np"], D["nb"], D["ns"])
    if B is not None and np.isfinite(B["op"]).any():
        bm = np.log((ffill(B["bid"]) + ffill(B["ask"])) / 2); bo = np.log(ffill(B["op"])); g = np.nan_to_num(bo - bm); o += [r(bo, 5) / 5e-4, r(bo, 15) / 5e-4, r(bo, 60) / 5e-4, (g[i] - s(cs(g), 600) / 600) / 5e-4]
    else: o += [np.full(len(i), np.nan)] * 4
    o.append(np.log(sg5 / sg)); X = np.column_stack(o).astype(np.float32); return np.clip(X, -50, 50), mid
