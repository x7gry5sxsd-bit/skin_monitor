import subprocess, sys, time, math, numpy as np, traceback
sys.path.insert(0, "step2"); from lib import *
import torch; torch.set_num_threads(4)
T1 = int(time.time())//86400*86400; tk = sorted(((float(x.get("volume_24h_quote") or 0), x["contract"]) for x in get(f"{G}/futures/usdt/tickers") if x["contract"].endswith("_USDT")), reverse=True); ok = {x["name"] for x in contracts()}; cs = [c for _, c in tk if c in ok][:75]; T0 = ts(2026, 8, 1)
def ld(c):
    k = gcandles(c, "1h", T0, T1); N = (T1-T0)//3600; a = np.full((5, N), np.nan)
    for t, v in k.items():
        i = (t-T0)//3600
        if 0 <= i < N: a[:, i] = v
    return c, a
D = {c: a for c, a in pmap(ld, cs, 8) if np.isfinite(a[3]).mean() > .97}; D = dict(list(D.items())[:60]); N = (T1-T0)//3600; print("монет", len(D), day(T0), day(T1))
def ff(a):
    k = np.where(np.isfinite(a), np.arange(len(a)), 0); np.maximum.accumulate(k, out=k); return a[k]
D = {c: np.vstack([ff(r) for r in a]) for c, a in D.items()}; days = range(31*24, N-24, 24); S_ = [(c, t) for t in days for c in D]; act = np.array([math.log(D[c][3, t+23]/D[c][3, t-1]) for c, t in S_]); sig = np.array([np.std(np.diff(np.log(D[c][3, t-169:t])))*math.sqrt(24) for c, t in S_]); dd = np.array([t for _, t in S_])
from scipy.stats import spearmanr
def judge(nm, med, wid, k=None):
    k = np.ones(len(dd), bool) if k is None else k; ic, sz, s0 = [], [], []
    for q in np.unique(dd[k]):
        m = k & (dd == q) & np.isfinite(med)
        if m.sum() < 15: continue
        ic.append(spearmanr(med[m], act[m])[0]); sz.append(spearmanr(wid[m], abs(act[m]))[0]); s0.append(spearmanr(sig[m], abs(act[m]))[0])
    t = lambda v: np.nanmean(v)/(np.nanstd(v, ddof=1)/math.sqrt(len(v))); ic, sz, s0 = map(np.array, (ic, sz, s0)); h = len(ic)//2; m = k & np.isfinite(med)
    print("%s: прогнозов %d, дней %d | СТОРОНА: связь %.3f (t %.2f), половины %.3f / %.3f, знак верен в %.1f%%, средняя ошибка к «без изменений» %.3f | РАЗМАХ: связь %.3f, у простого размаха %.3f, разница %.3f (t %.2f)" % (nm, m.sum(), len(ic), np.nanmean(ic), t(ic), np.nanmean(ic[:h]), np.nanmean(ic[h:]), 100*(np.sign(med[m]) == np.sign(act[m])).mean(), np.abs(med[m]-act[m]).mean()/np.abs(act[m]).mean(), np.nanmean(sz), np.nanmean(s0), np.nanmean(sz-s0), t(sz-s0)), flush=True)
mom = np.array([math.log(D[c][3, t-1]/D[c][3, t-25]) for c, t in S_]); judge("для сравнения: ход прошлых суток", mom, sig)
try:
    from chronos import BaseChronosPipeline
    P = BaseChronosPipeline.from_pretrained("amazon/chronos-bolt-small", device_map="cpu", torch_dtype=torch.float32); med, wid = np.zeros(len(S_)), np.zeros(len(S_)); t9 = time.time()
    for i in range(0, len(S_), 128):
        X = torch.tensor(np.array([np.log(D[c][3, t-400:t]/D[c][3, t-1]) for c, t in S_[i:i+128]]), dtype=torch.float32); q, _ = P.predict_quantiles(X, prediction_length=24, quantile_levels=[.1, .5, .9]); q = q.numpy()[:, -1]; med[i:i+128] = q[:, 1]; wid[i:i+128] = q[:, 2]-q[:, 0]
    print("Chronos, с:", round(time.time()-t9)); judge("Chronos-Bolt small", med, wid)
except Exception: traceback.print_exc(file=sys.stdout)
try:
    sys.path.insert(0, "Kronos"); from model import Kronos, KronosTokenizer, KronosPredictor
    import pandas as pd
    K = KronosPredictor(Kronos.from_pretrained("NeoQuasar/Kronos-small"), KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base"), device="cpu", max_context=512); med, wid = np.full(len(S_), np.nan), np.full(len(S_), np.nan); t9 = time.time(); order = np.random.default_rng(0).permutation(np.unique(dd)); L_ = list(D)[:40]
    for q in order:
        if time.time()-t9 > 9000: break
        idx = [j for j in np.where(dd == q)[0] if S_[j][0] in L_]; dfs, x, y = [], [], []
        for j in idx:
            c, t = S_[j]; a = D[c][:, t-400:t]; dfs.append(pd.DataFrame({"open": a[0], "high": a[1], "low": a[2], "close": a[3], "volume": a[4]/a[3], "amount": a[4]})); x.append(pd.Series(pd.to_datetime([T0+u*3600 for u in range(t-400, t)], unit="s"))); y.append(pd.Series(pd.to_datetime([T0+u*3600 for u in range(t, t+24)], unit="s")))
        z = [K.predict_batch(df_list=dfs, x_timestamp_list=x, y_timestamp_list=y, pred_len=24, T=1.0, top_p=.9, sample_count=1, verbose=False) for _ in range(5)]
        v = np.array([[math.log(max(float(p["close"].iloc[-1]), 1e-12)/D[S_[j][0]][3, S_[j][1]-1]) for p, j in zip(r, idx)] for r in z]); med[idx] = v.mean(0); wid[idx] = v.std(0); print("Kronos день", day(T0+int(q)*3600), round(time.time()-t9), "с", flush=True)
    judge("Kronos-small (5 путей)", med, wid, np.isfinite(med))
except Exception: traceback.print_exc(file=sys.stdout)
