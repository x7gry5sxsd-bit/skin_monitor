"""Загадка ветра: ответы. Правила — PREREG_WIND.md. wind_fit_<часть>.py"""
import sys; _p = sys.path[:]; sys.path = [x for x in _p if x and 'step2' not in x]; import sklearn; from sklearn.ensemble import HistGradientBoostingClassifier as HC, HistGradientBoostingRegressor as HR; from sklearn.isotonic import IsotonicRegression as IR; from sklearn.metrics import roc_auc_score as AUC; sys.path = _p
from lib import *
import glob; PART = os.path.basename(sys.argv[0])[:-3].split("_")[-1]; D = {}
for f in sorted(glob.glob("data/**/w*.npz", recursive=True)): D[os.path.basename(f)[1:8]] = np.load(f)
print(PART, "месяцы", list(D)); Z0 = next(iter(D.values())); A = [str(a) for a in Z0["A"]]; NC = A.index("QQQ"); DL = Z0["DL"]; EO = Z0["EO"]; N = [str(n) for n in Z0["N"]]
SP = {"учёба": ["2026-05", "2026-06", "2026-07", "2026-08"], "подгонка": ["2026-09"], "проверка": ["2026-10", "2026-11", "2026-12"], "апрель": ["2026-04"]}
def t_(v, g):
    v, g = np.asarray(v, float), np.asarray(g); u, k = np.unique(g, return_inverse=True); n = len(v)
    if len(u) < 6: return float("nan")
    m = v.mean(); d = np.bincount(k, v-m); se = math.sqrt((d**2).sum()*len(u)/(len(u)-1))/n; return m/se if se > 0 else float("nan")
cat = lambda ms, k: np.concatenate([D[m][k] for m in ms if m in D])
HOL = {"2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"}; iso = lambda d: time.strftime("%Y-%m-%d", time.gmtime(int(d)*86400)); ets = lambda d: 14400 if "2026-03-08" <= iso(d) < "2026-11-01" else 18000
def sess(t):
    d = (t//86400).astype(int); ud = np.unique(d); wk = {x: (time.gmtime(int(x)*86400).tm_wday, iso(x) in HOL, ets(x)) for x in ud}; s = t % 86400; o = np.empty(len(t), "U9")
    W = np.array([wk[x] for x in d]); h = s/3600; ny = (s-W[:, 2])/3600; o[:] = "ночь"; o[h < 7] = "Азия"; o[(h >= 7) & (h < 13)] = "Европа"; o[(ny >= 9.5) & (ny < 16) & (W[:, 1] == 0)] = "США"; o[W[:, 0] >= 5] = "выходные"; return o
CPI = "01-13 02-13 03-11 04-10 05-12 06-10 07-14 08-12 09-11 10-14 11-10 12-10".split(); NFP = "01-09 02-11 03-06 04-03 05-08 06-05 07-02 08-07 09-04 10-02 11-06 12-04".split(); FED = "01-28 03-18 04-29 06-17 07-29 09-16 10-28 12-09".split()
if PART == "who":
    print("\n=== КТО РАНЬШЕ: порыв → ответ BTC, ETH, монет; сотые доли процента, по ходу порыва")
    for per in ("учёба", "проверка", "апрель"):
        ev, rs = cat(SP[per], "ev"), cat(SP[per], "rs"); g = ev[:, 0]//86400; ss = sess(ev[:, 0]); print(f"\n— {per}: порывов {len(ev)}")
        for i in [0]+list(range(NC, len(A))):
            w = ev[:, 1] == i
            if w.sum() < 60: continue
            sh = rs[w]; own = np.nanmean(sh[:, i], 0)*1e4; alt = np.nanmean(sh[:, 2:NC], 1); ix = lambda x: list(DL).index(x); o = []
            for lab, v in (("BTC", sh[:, 0]), ("ETH", sh[:, 1]), ("монеты", alt)):
                if i == 0 and lab == "BTC": continue
                k = np.isfinite(v[:, ix(60)]) & np.isfinite(v[:, ix(-10)]); v = v[k]; gg = g[w][k]; a = v.mean(0)*1e4; o.append(f"{lab}: до порыва −60…−1 с {a[ix(-60)]:+.2f} (t {t_(v[:, ix(-60)], gg):.1f}), за −1 с {a[ix(-1)]:+.2f}; 0,1 с {a[ix(.1)]:+.2f}; 1 с {a[ix(1)]:+.2f}; 2 с {a[ix(2)]:+.2f}; 5 с {a[ix(5)]:+.2f}; 30 с {a[ix(30)]:+.2f}; 60 с {a[ix(60)]:+.2f} (t {t_(v[:, ix(60)], gg):.1f}); 5 мин {a[ix(300)]:+.2f} (t {t_(v[:, ix(300)], gg):.1f}); 15 мин {a[ix(900)]:+.2f} | после 2 с: до 60 с {(v[:, ix(60)]-v[:, ix(2)]).mean()*1e4:+.2f} (t {t_(v[:, ix(60)]-v[:, ix(2)], gg):.1f}), до 5 мин {(v[:, ix(300)]-v[:, ix(2)]).mean()*1e4:+.2f} (t {t_(v[:, ix(300)]-v[:, ix(2)], gg):.1f}), до 15 мин {(v[:, ix(900)]-v[:, ix(2)]).mean()*1e4:+.2f} (t {t_(v[:, ix(900)]-v[:, ix(2)], gg):.1f})")
            print(f"{A[i]} (n {w.sum()}, дней {len(set(g[w]))}, сам {own[ix(.1)]:.1f} → 60 с {own[ix(60)]:.1f}):\n   "+"\n   ".join(o), flush=True)
        if per != "апрель":
            print("  обратно: порыв BTC → ответ ветров:"); w = ev[:, 1] == 0
            for i in range(NC, len(A)):
                v = rs[w][:, i]; k = np.isfinite(v).all(1); v = v[k]
                if len(v) > 100: a = v.mean(0)*1e4; print(f"   {A[i]}: до {a[0]:+.2f}, 0,1 с {a[6]:+.2f}, 1 с {a[9]:+.2f}, 5 с {a[12]:+.2f}, 60 с {a[16]:+.2f} (t {t_(v[:, 16], g[w][k]):.1f})")
            print("  крупные порывы (верхняя десятая по силе), BTC и монеты:")
            for i in range(NC, len(A)):
                w = np.where(ev[:, 1] == i)[0]
                if len(w) < 300: continue
                w = w[ev[w, 3] >= np.quantile(ev[w, 3], .9)]; b = rs[w][:, 0]; m = np.nanmean(rs[w][:, 2:NC], 1); print(f"   {A[i]} n {len(w)}, порыв от {1e4*ev[w, 3].min():.0f}: BTC 0,1 с {1e4*np.nanmean(b[:, 6]):+.1f}, 2 с {1e4*np.nanmean(b[:, 10]):+.1f}, 60 с {1e4*np.nanmean(b[:, 16]):+.1f}, 15 мин {1e4*np.nanmean(b[:, 20]):+.1f}; монеты 1 с {1e4*np.nanmean(m[:, 9]):+.1f}, 2 с {1e4*np.nanmean(m[:, 10]):+.1f}, 60 с {1e4*np.nanmean(m[:, 16]):+.1f}, 15 мин {1e4*np.nanmean(m[:, 20]):+.1f}, после 2 с до 60 с {1e4*np.nanmean(m[:, 16]-m[:, 10]):+.2f} (t {t_(np.nan_to_num(m[:, 16]-m[:, 10]), g[w]):.1f})")
    print("\n=== ЧАСЫ: порывы по времени и доля ответа BTC за 60 с, успевшая за 0,1 / 1 / 2 / 5 с (все ветры, где ответ есть)"); ev, rs = cat(SP["проверка"], "ev"), cat(SP["проверка"], "rs"); ss = sess(ev[:, 0]); g = ev[:, 0]//86400
    for s in ("Азия", "Европа", "США", "ночь", "выходные"):
        o = []
        for lab, ii in (("индексы", (NC, NC+1)), ("чипы", (NC+2, NC+3, NC+5)), ("крипто-акции", (NC+6, NC+7, NC+8)), ("золото", (NC+10,)), ("нефть", (NC+12,))):
            w = (ss == s) & np.isin(ev[:, 1], ii); b = rs[w][:, 0]
            if w.sum() < 80: continue
            a = np.nanmean(b, 0)*1e4; o.append(f"{lab} n {w.sum()}: 60 с {a[16]:+.2f} (t {t_(np.nan_to_num(b[:, 16]), g[w]):.1f}), доля "+"/".join(f"{100*a[k]/a[16]:.0f}" for k in (6, 9, 10, 12))+"%")
        print(f"  {s}:", " | ".join(o))
if PART == "open":
    E, dy = np.concatenate([D[m]["et"] for m in D]), np.concatenate([D[m]["day"] for m in D]); wd = np.array([time.gmtime(int(d)*86400).tm_wday for d in dy]); md = np.array([iso(d)[5:] for d in dy]); hol = np.array([iso(d) in HOL for d in dy]); ix = lambda x: list(EO).index(x); old = np.array([iso(d)[:7] in SP["проверка"] for d in dy])
    T_ = {"08:30, день инфляции или занятости": (0, np.isin(md, CPI+NFP)), "08:30, обычный будний": (0, (wd < 5) & ~hol & ~np.isin(md, CPI+NFP)), "09:30, открытие США": (1, (wd < 5) & ~hol), "09:30, выходной (пустышка)": (1, wd >= 5), "10:00 будний": (2, (wd < 5) & ~hol), "14:00, решение ФРС": (3, np.isin(md, FED)), "14:00, обычный будний": (3, (wd < 5) & ~hol & ~np.isin(md, FED)), "16:00, закрытие": (4, (wd < 5) & ~hol)}
    def tt(v): v = v[np.isfinite(v)]; return v.mean()/(v.std(ddof=1)/math.sqrt(len(v))) if len(v) > 5 and v.std() > 0 else float("nan")
    for n, (q, w) in T_.items():
        e = E[w, q]; b = e[:, 0]; al = np.nanmean(e[:, 2:NC], 1); qq = e[:, NC]; x = e[:, NC+10]; print(f"\n{n}: дней {w.sum()} | средний ход по модулю BTC за 1/5/60 с: "+"/".join(f"{1e4*np.nanmean(np.abs(b[:, ix(k)])):.1f}" for k in (1, 5, 60))+f", QQQ "+"/".join(f"{1e4*np.nanmean(np.abs(qq[:, ix(k)])):.1f}" for k in (1, 5, 60))+f", золото "+"/".join(f"{1e4*np.nanmean(np.abs(x[:, ix(k)])):.1f}" for k in (1, 5, 60))+f", монеты "+"/".join(f"{1e4*np.nanmean(np.abs(al[:, ix(k)])):.1f}" for k in (1, 5, 60)))
        for lab, sg in (("QQQ за 5 мин ДО", -qq[:, ix(-300)]*-1), ("BTC за 5 мин ДО", b[:, ix(-300)]), ("BTC первые 5 с", b[:, ix(5)]), ("QQQ первые 5 с", qq[:, ix(5)]), ("BTC первые 60 с", b[:, ix(60)])):
            pre = "ДО" in lab; s = np.sign(-sg if pre else sg); s = np.where(np.isfinite(sg), s, 0); o = []            # E[-300] = цена за 5 минут до минус цена удара: ход ДО равен ей с обратным знаком
            k0 = 0 if pre else 5 if "5 с" in lab else 60
            for h in (60, 300, 900):
                if h <= k0: continue
                a0 = 1 if pre else k0+(1 if k0 == 5 else 0); a0 = {0: 1, 5: 5, 60: 60}[k0]; a0 = 2 if pre else (10 if k0 == 5 else 120 if h > 120 else 60); v = (al[:, ix(h)]-al[:, ix(a0)])*s; v = v[s != 0]; v = v[np.isfinite(v)]; vb = (b[:, ix(h)]-b[:, ix(a0)])*s; vb = vb[(s != 0) & np.isfinite(vb)]; o.append(f"{h//60} мин: монеты туда же {100*np.mean(v > 0):.0f}% ход {1e4*v.mean():+.1f} (t {tt(v):.1f}), BTC {100*np.mean(vb > 0):.0f}% {1e4*vb.mean():+.1f} (t {tt(vb):.1f})")
            print(f"   {lab} → ", " | ".join(o))
        z5 = np.abs(b[:, ix(5)]); big = z5 >= np.nanmedian(z5)
        for lab, m_ in (("сильный первый миг", big), ("слабый первый миг", ~big)): v = ((al[:, ix(900)]-al[:, ix(10)])*np.sign(b[:, ix(5)]))[m_]; v = v[np.isfinite(v)]; print(f"   {lab}: монеты за 15 минут туда же {100*np.mean(v > 0):.0f}%, ход {1e4*v.mean():+.1f} (t {tt(v):.1f}), n {len(v)}")
if PART == "order":
    print("\n=== КОГО НАКРЫВАЕТ ПОСЛЕДНИМ: за сколько секунд доходит половина связи с BTC (сдвиги 0…30 с)")
    M = {}
    for m in D: L = D[m]["lag"]; k = D[m]["live"]; c = np.nanmean(np.where(L[:, 1, 0] == 0, np.nan, L[:, 1, 0]), 0); M[m] = c
    ms = list(M); P = np.stack([M[m][:NC, 5:] for m in ms]); tot = P[:, :, :].sum(2); fr = 1-P[:, :, 0]/np.where(tot > .01, tot, np.nan); la = (np.clip(P, 0, None)*np.arange(31)).sum(2)/np.clip(P, 0, None).sum(2)
    from scipy.stats import spearmanr as SR
    print("доля связи, пришедшей позже первой секунды, по месяцам, порядок держится (ранговая связь соседних месяцев):", [f"{SR(fr[i], fr[i+1], nan_policy='omit')[0]:.2f}" for i in range(len(ms)-1)]); f = np.nanmean(fr, 0); o = np.argsort(f); print("первые:", " ".join(f"{A[i]} {100*f[i]:.0f}%" for i in o[:10]), "| последние:", " ".join(f"{A[i]} {100*f[i]:.0f}%" for i in o[::-1][:12] if np.isfinite(f[i])))
    print("средняя связь по сдвигам 0…10 с, монеты к BTC:", np.nanmean(P[-3:, 2:], (0, 1))[:11].round(4)); json.dump({A[i]: round(float(f[i]), 3) for i in range(NC) if np.isfinite(f[i])}, open("step2/out/"+os.path.basename(sys.argv[0])[:-3]+"/slow.json", "w"))
    for q, n in ((1, "QQQ"), (2, "SOXL"), (3, "XAU")):
        for w, s in ((0, "США"), (1, "остальное")): L = np.concatenate([D[m]["lag"][:, w, q] for m in SP["проверка"] if m in D]); L = L[np.abs(L).sum((1, 2)) > 0]; b = L[:, 0]; a = L[:, 2:NC].mean(1); print(f"  {n} → BTC, {s}: сдвиги −5…−1 (BTC раньше) {b[:, :5].mean(0).round(4)} | 0 с {b[:, 5].mean():.4f} | +1…+5 (ветер раньше) {b[:, 6:11].mean(0).round(4)} | монеты 0 с {a[:, 5].mean():.4f}, +1…+5 {a[:, 6:11].mean(0).round(4)} | дней {len(L)}, t(+1 против −1) {((b[:, 6]-b[:, 4]).mean()/((b[:, 6]-b[:, 4]).std()/math.sqrt(len(b)))):.1f}")
if PART == "back":
    print("\n=== ВЕТЕР ЗА СПИНОЙ: рывки монет")
    for per in ("учёба", "проверка", "апрель"):
        s = cat(SP[per], "st"); g = s[:, 0]//86400; y1, y5, y15, mx = s[:, 9], s[:, 10], s[:, 11], s[:, 12]; print(f"— {per}: рывков {len(s)}, дальше туда же 1/5/15 мин: "+"/".join(f"{100*np.mean(y[y != 0] > 0):.1f}%" for y in (y1, y5, y15)))
        for lab, w in (("ветер туда же (≥1 за минуту)", s[:, 5] >= 1), ("ветер против (≤−1)", s[:, 5] <= -1), ("штиль (|ветер| < 0,2)", np.abs(s[:, 5]) < .2), ("BTC туда же ≥1, ветер ≥1", (s[:, 7] >= 1) & (s[:, 5] >= 1)), ("BTC туда же ≥1, ветер штиль", (s[:, 7] >= 1) & (np.abs(s[:, 5]) < .2)), ("BTC стоит, ветер ≥1", (np.abs(s[:, 7]) < .5) & (s[:, 5] >= 1)), ("ветер 10 минут туда же ≥1", s[:, 6] >= 1)):
            if w.sum() < 100: continue
            print(f"   {lab}: n {w.sum()} | "+" | ".join(f"{h} мин: туда же {100*np.mean(y[w][y[w] != 0] > 0):.1f}% (t к остальным {t_((y[w] > 0)-np.mean(y[~w] > 0), g[w]):.1f}), ход {1e4*y[w].mean():+.1f} (t {t_(y[w], g[w]):.1f})" for h, y in ((1, y1), (5, y5), (15, y15))))
        L = mx/s[:, 4]; top = L >= np.quantile(L, .95); print(f"   самые длинные 5% продолжений против остальных: ветер за минуту {s[top, 5].mean():+.2f} против {s[~top, 5].mean():+.2f}, BTC {s[top, 7].mean():+.2f} против {s[~top, 7].mean():+.2f}, доля в часы США {100*s[top, 13].mean():.0f}% против {100*s[~top, 13].mean():.0f}%, сила рывка {(s[top, 3]/s[top, 4]).mean():.1f} против {(s[~top, 3]/s[~top, 4]).mean():.1f}, часы:", dict(zip(*[x.tolist() for x in np.unique(sess(s[top, 0]), return_counts=True)])), "остальные", dict(zip(*[x.tolist() for x in np.unique(sess(s[~top, 0]), return_counts=True)])))
if PART == "side":
    own = [i for i, n in enumerate(N) if n[0] == "С"]; al = list(range(len(N))); wd = [i for i, n in enumerate(N) if n[0] == "В"]; clf = lambda: HC(max_iter=200, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=1500, l2_regularization=20, random_state=1); br = lambda p, y: (p-y)**2; YC = {1: 2, 5: 6, 15: 7}; B = {}
    for per in SP: B[per] = dict(X=cat(SP[per], "X"), Y=cat(SP[per], "Y").astype(float), K=cat(SP[per], "K")); B[per]["g"] = B[per]["K"][:, 0]//86400; B[per]["s"] = sess(B[per]["K"][:, 0])
    print({k: (len(v["X"]), len(set(v["g"]))) for k, v in B.items()}, flush=True); tr, ca, te, ap = (B[k] for k in SP)
    def fit(c, h, X=None, Xc=None):
        y = tr["Y"][:, YC[h]]; k = y != 0; m = clf().fit((tr["X"] if X is None else X)[k][:, c], y[k] > 0); y2 = ca["Y"][:, YC[h]]; k2 = y2 != 0; i = IR(out_of_bounds="clip", y_min=.05, y_max=.95).fit(m.predict_proba((ca["X"] if Xc is None else Xc)[k2][:, c])[:, 1], y2[k2] > 0); return lambda x: i.predict(m.predict_proba(x[:, c])[:, 1])
    def rep(p, b, h, w=None, q0=None):
        y = b["Y"][:, YC[h]]; k = y != 0
        if w is not None: k = k & w
        P, yy, g = p[k], y[k] > 0, b["g"][k]; c = np.maximum(P, 1-P); s = np.where(P >= .5, 1, -1); hit = (P >= .5) == yy; o = f"n {k.sum()} верно {100*hit.mean():.2f}% AUC {AUC(yy, P):.4f} выигрыш {100*(1-br(P, yy).mean()/.25):+.3f}% t {t_(.25-br(P, yy), g):.1f}"
        for x in (.1, .03, .01, .003): th = q0[x] if q0 else np.quantile(c, 1-x); u = c >= th; o += f" | {100*x:g}% ({u.sum()}): {100*c[u].mean():.0f}→{100*hit[u].mean():.1f} ход {1e4*(s*y[k])[u].mean():+.1f} (t {t_((s*y[k])[u], g[u]):.1f})" if u.sum() > 30 else ""
        return o
    def shuf(b, seed):
        """пустышка: ветер из другого дня, то же время суток"""
        X = b["X"].copy(); t = b["K"][:, 0]; ut, inv = np.unique(t, return_inverse=True); first = np.unique(inv, return_index=True)[1]; rg = np.random.default_rng(seed); o = np.argsort(ut % 86400); r = np.empty(len(ut), int); 
        for a in range(0, len(o), 60): q = o[a:a+60]; r[q] = rg.permutation(q)
        mk = [i for i in wd if not N[i].startswith(("В ветер", "В не дошло 5", "В не дошло 30", "В не дошло 120", "В не дошло 600"))]; X[:, mk] = b["X"][first[r]][:, mk][inv]
        rows = {}; key = t*100+b["K"][:, 1]; so = np.argsort(key); tgt = ut[r][inv]*100+b["K"][:, 1]; pos = np.clip(np.searchsorted(key[so], tgt), 0, len(so)-1); j = so[pos]; ok = key[j] == tgt; pc = [i for i in wd if i not in mk]; X[:, pc] = np.where(ok[:, None], b["X"][j][:, pc], np.nan); return X
    PR = {}
    for h in (1, 5, 15):
        print(f"\n=== СТОРОНА, {h} мин (вход через 2 с)"); 
        for n, c in (("своё", own), ("ветер один", wd), ("своё + ветер", al)):
            f = fit(c, h); q = f(ca["X"]); cc = np.maximum(q, 1-q); q0 = {x: np.quantile(cc, 1-x) for x in (.1, .03, .01, .003)}
            for bn in ("проверка", "апрель"): PR[n, h, bn] = f(B[bn]["X"]); print(f"  {n}, {bn}: {rep(PR[n, h, bn], B[bn], h, None, q0)}", flush=True)
            if n != "ветер один" and h == 1:
                p = PR[n, h, "проверка"]; c_ = np.maximum(p, 1-p); s = np.where(p >= .5, 1, -1); print("     вход через 0/1/2/5/10/30 с, ход ясных 3% и 1%:", " ".join(f"{e}с {1e4*(s*te['Y'][:, j])[c_ >= np.quantile(c_, .97)].mean():+.2f}/{1e4*(s*te['Y'][:, j])[c_ >= np.quantile(c_, .99)].mean():+.2f}" for j, e in enumerate((0, 1, 2, 5, 10, 30))))
        for bn in ("проверка", "апрель"): b = B[bn]; y = b["Y"][:, YC[h]]; k = y != 0; yy = y[k] > 0; print(f"  ветер добавляет к своему, {bn}: t {t_(br(PR['своё', h, bn][k], yy)-br(PR['своё + ветер', h, bn][k], yy), b['g'][k]):.1f}")
        f = fit(al, h, shuf(tr, 1), shuf(ca, 2)); p = f(shuf(te, 3)); y = te["Y"][:, YC[h]]; k = y != 0; yy = y[k] > 0; print(f"  ПУСТЫШКА (ветер другого дня) добавляет: t {t_(br(PR['своё', h, 'проверка'][k], yy)-br(p[k], yy), te['g'][k]):.1f}", flush=True)
        for s in ("Азия", "Европа", "США", "ночь", "выходные"): w = te["s"] == s; y = te["Y"][:, YC[h]]; k = (y != 0) & w; yy = y[k] > 0; print(f"     {s}: {rep(PR['своё + ветер', h, 'проверка'], te, h, w)} || ветер добавляет t {t_(br(PR['своё', h, 'проверка'][k], yy)-br(PR['своё + ветер', h, 'проверка'][k], yy), te['g'][k]):.1f}")
        st = te["X"][:, N.index("С буря")]
        for lab, w in (("монета штормит", st >= math.log(1.5)), ("монета спокойна", st < 0)): y = te["Y"][:, YC[h]]; k = (y != 0) & w; yy = y[k] > 0; print(f"     {lab}: {rep(PR['своё + ветер', h, 'проверка'], te, h, w)} || ветер добавляет t {t_(br(PR['своё', h, 'проверка'][k], yy)-br(PR['своё + ветер', h, 'проверка'][k], yy), te['g'][k]):.1f}")
    # медленные монеты
    try: L = np.concatenate([D[m]["lag"][:, 1, 0, :NC, 5:] for m in SP["учёба"]]); L = np.nanmean(np.where(L == 0, np.nan, L), 0); fr = 1-L[:, 0]/L.sum(1); slow = np.argsort(np.where(np.isfinite(fr) & (L.sum(1) > .05), fr, -9))[::-1][:10]; w = np.isin(te["K"][:, 1], slow); print("\nдесять самых медленных (по учёбе):", [A[i] for i in slow]); [print(f"  {h} мин: {rep(PR['своё + ветер', h, 'проверка'], te, h, w)}") for h in (1, 5, 15)]
    except Exception as e: print("медленные:", repr(e)[:200])
    # что важнее
    m = clf(); y = tr["Y"][:, 2]; k = y != 0; m.fit(tr["X"][k], y[k] > 0); rg = np.random.default_rng(0); ii = rg.permutation(len(te["X"]))[:120000]; x = te["X"][ii]; y = te["Y"][ii, 2] > 0; e = br(m.predict_proba(x)[:, 1], y).mean(); imp = []
    for i in range(len(N)): v = x[:, i].copy(); x[:, i] = rg.permutation(v); imp.append((br(m.predict_proba(x)[:, 1], y).mean()-e, N[i])); x[:, i] = v
    print("\nважнее всего на 1 минуту:", " | ".join(f"{n} {1e5*v:.1f}" for v, n in sorted(imp, reverse=True)[:14]))
