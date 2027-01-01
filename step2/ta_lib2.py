"""Каталог индикаторов: TA-Lib целиком, чего нет в нём — из pandas-ta-classic (MIT) и finta (LGPL), плюс свои. Автоматически: масштаб, подсматривание, повторы."""
import inspect, subprocess, sys, warnings; warnings.simplefilter("ignore")
if "--noinst" not in sys.argv: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "TA-Lib", "pandas-ta-classic", "finta", "pandas"], check=True)
import numpy as np, math, pandas as pd, talib
from talib import abstract
ONLY = None                                                                            # если задано — считать только эти функции
need = lambda p: ONLY is None or any(n == p or n.startswith(p+".") for n in ONLY)
SKIP = {"Math Operators", "Math Transform"}; NOFN = {"MAVP": "нужен ряд периодов", "ACCBANDS": ""}
PTA = "bias brar cfo inertia lrsi pgo po psl qqe rsx rvgi slope td_seq trixh vwmacd squeeze_pro fwma hilo hwma jma pwma rainbow sinwma swma ttm_trend decreasing increasing decay pmax amat aberration hvol hwc pdist thermo entropy zscore tos_stdevall mad stderr quantile aobv eom pvol pvr vfi vosc wad cdl_z cdl_inside ebsw dsp msw smc_sweep dpo ichimoku long_run short_run mmar".split()
FIN = "APZ BASP CFI DYMI EBBP EVSTC EVWMA EV_MACD FVE IFT_RSI MOBO MSD PZO SWI TMF VAMA VBM VZO WOBV WTO".split()
def own(o, h, l, c, v, tb):
    """свои и забытые: формула в имени"""
    s = pd.Series; C, H, L, V = s(c), s(h), s(l), s(v); r = np.log(C).diff(); q = V*C; O = {}
    for n in (24, 72, 168): vw = q.rolling(n).sum()/V.rolling(n).sum(); O[f"свой VWAP {n}: цена к средней цене сделок"] = np.log(C/vw)
    O["свой Хёрст: размах 64 к 16"] = np.log(r.rolling(64).sum().abs().rolling(64).mean()/r.rolling(16).sum().abs().rolling(64).mean()); O["свой Амихуд: ход на доллар"] = np.log((r.abs()/(q+1)).rolling(24).mean()); O["свой Паркинсон к закрытиям"] = np.log((np.log(H/L)**2).rolling(24).mean()/(4*math.log(2))/(r**2).rolling(24).mean())
    O["свой хвост: верхние тени минус нижние 24"] = (((H-np.maximum(s(o), C))-(np.minimum(s(o), C)-L))/(H-L+1e-12)).rolling(24).mean(); O["своя автокорреляция 1 за 72"] = r.rolling(72).corr(r.shift(1)); O["своя асимметрия хода 72"] = (r.clip(lower=0)**2).rolling(72).sum()/(r**2).rolling(72).sum(); O["свой оборот на росте минус на падении 48"] = (q*np.sign(r)).rolling(48).sum()/q.rolling(48).sum(); O["своя круглая цена: до круглого числа"] = s(np.abs(np.log10(np.maximum(c, 1e-12))*2 % 1-.5)); O["свой спор: ход вверх без покупок 24"] = (np.log(C/C.shift(24))/(r.rolling(168).std()*5))-20*(s(tb).rolling(24).mean()-.5); O["своё терпение: часов с прошлого максимума 168"] = s(talib.MAXINDEX(h, 168)).rsub(np.arange(len(c))).astype(float); O["своё сжатие: размах 12 к 168"] = np.log(r.rolling(12).std()/r.rolling(168).std()); O["своя доля трёх сильнейших ходов 72"] = (r**2).rolling(72).max()/(r**2).rolling(72).sum(); return {k: np.asarray(x, float) for k, x in O.items()}
def raw(o, h, l, c, v, tb, cdl=True):
    """все функции: {имя.выход: ряд}"""
    O = {}; I = dict(open=o, high=h, low=l, close=c, volume=v)
    for g, F in talib.get_function_groups().items():
        if g in SKIP: continue
        for fn in F:
            if not need(fn) or fn in ("MAVP",) or (g == "Pattern Recognition") != (cdl == 2) and cdl != 1 and (g == "Pattern Recognition"): continue
            try:
                a = abstract.Function(fn); x = a(I); x = [x] if isinstance(x, np.ndarray) else x
                for n, y in zip(a.output_names, x): O[f"{fn}" if len(x) == 1 else f"{fn}.{n}"] = np.asarray(y, float)
            except Exception as e: BAD[fn] = repr(e)[:80]
    df = pd.DataFrame(I); df.index = pd.date_range("2020-01-01", periods=len(c), freq="h")
    import pandas_ta_classic as p, finta
    for fn in (f for f in PTA if need("pta "+f)):
        try:
            f = getattr(p, fn); n = list(inspect.signature(inspect.unwrap(f)).parameters); kw = {k: df[k] for k in ("open", "high", "low", "close", "volume") if k in n or k+"_" in n}; kw = {(k+"_" if k+"_" in n else k): x for k, x in kw.items()}; x = f(**kw)
            if isinstance(x, tuple): x = x[0]
            if x is None: BAD["pta "+fn] = "пусто"; continue
            x = x.to_frame() if isinstance(x, pd.Series) else x
            for k in x.columns: O[f"pta {fn}"+("" if len(x.columns) == 1 else f".{k}")] = np.asarray(pd.to_numeric(x[k], errors="coerce"), float)
        except Exception as e: BAD["pta "+fn] = repr(e)[:80]
    for fn in (f for f in FIN if need("finta "+f)):
        try:
            x = getattr(finta.TA, fn)(df); x = x.to_frame() if isinstance(x, pd.Series) else x
            for k in x.columns: O[f"finta {fn}"+("" if len(x.columns) == 1 else f".{k}")] = np.asarray(x[k], float)
        except Exception as e: BAD["finta "+fn] = repr(e)[:80]
    O.update(own(o, h, l, c, v, tb)); return {k: np.where(np.isfinite(x), x, np.nan) for k, x in O.items() if len(x) == len(c)}
BAD = {}
def probe(o, h, l, c, v, tb):
    """какой у выхода масштаб (цена-уровень, цена-разность, объём, без масштаба) и не смотрит ли он вперёд"""
    n = len(c); A = raw(o, h, l, c, v, tb); P = raw(o*7, h*7, l*7, c*7, v, tb); Q = raw(o, h, l, c, v*7, tb); K, W = {}, {}
    cuts = [n-500, n-377, n-111, n-40]; T = [raw(*(x[:k] for x in (o, h, l, c, v, tb))) for k in cuts]
    for k, x in A.items():
        g = np.isfinite(x); g[:n//2] = False
        if g.sum() < 50: W[k] = "почти всегда пусто"; continue
        m = np.nanstd(x[g])
        if m < 1e-12 and not k.startswith("CDL"): W[k] = "не меняется"; continue
        look = any(k not in t or (np.isfinite(t[k][-1]) != np.isfinite(x[q-1])) or (np.isfinite(x[q-1]) and abs(t[k][-1]-x[q-1]) > 1e-4*max(abs(x[q-1]), m)) for t, q in zip(T, cuts))
        if look: W[k] = "подсматривает вперёд или меняет прошлое"; continue
        f = lambda Y: np.nanmedian(np.abs(Y[k][g]))/max(np.nanmedian(np.abs(x[g])), 1e-300) if k in Y else 1; p, q = f(P), f(Q); lev = np.nanmedian(np.abs(x[g]/c[g]-1))
        K[k] = "событие" if k.startswith("CDL") else ("уровень" if 6.5 < p < 7.5 and lev < .6 else "разность" if 6.5 < p < 7.5 else "объём" if p > 20 or 6.5 < q < 7.5 or (6 < p < 8) else "число")
        if K[k] == "число" and (abs(p-1) > .05 or abs(q-1) > .05): K[k] = "объём"
    return K, W
def norm(x, kind, c):
    with np.errstate(all="ignore"):
        if kind == "уровень": return np.log(c/x)
        if kind == "разность": return x/c
        if kind == "объём": s = pd.Series(x); return np.asarray((s-s.rolling(48).mean())/s.rolling(48).std())
    return x
