"""Константы: 14 кандидатов, клетки «месяц × мир», 2020–2026. PREREG_MOMENT.md, раздел 1"""
import sys; RID = 53086705350
from two_lib import *
import zlib; fetch(RID, "scan-*", "m15"); ZZ = load(); fetch(int(open("step2/RUN_Y20").read()), "y20_hour", "y20"); z = np.load(glob.glob("y20/**/hour_y20.npz", recursive=True)[0]); z = {k: z[k] for k in z.files}; z["names"] = np.array([str(x) for x in z["names"]]); z["T0"] = int(z["T0"]); z["ok"] &= ~np.array([n in STB for n in z["names"]])[:, None]; ZZ["y20"] = z
V = collections.defaultdict(list)                                                     # (константа) → [(год, месяц, мир, половина, значение, вес)]
def put(k, ym, w, hf, v, n=1):
    if np.isfinite(v): V[k].append((ym[0], ym[1], w, hf, float(v), n))
def corr(a, b): g = np.isfinite(a) & np.isfinite(b); return np.corrcoef(a[g], b[g])[0, 1] if g.sum() > 200 else np.nan
HV = collections.defaultdict(list); DEC = collections.defaultdict(list)
for Y in (2020, 2021)+YS:
    m = np.load(glob.glob(f"m15/**/m15_{Y}.npz", recursive=True)[0]); nm = [str(x) for x in m["names"]]; X = m["X"]; T0 = int(m["T0"]); z = next(z for z in ZZ.values() if z["T0"] <= T0+86400*40 and T0+86400*300 < z["T0"]+z["ok"].shape[1]*3600); ix = {n: i for i, n in enumerate(z["names"])}; iz = np.array([ix[n] for n in nm]); D = worlds(z)[0]; n = X.shape[2]; hz = (T0-z["T0"])//3600; hf = np.array([zlib.crc32(x.encode()) % 2 for x in nm]); h, l, c = (np.log(X[i].astype(float)) for i in range(3)); r = np.diff(c, axis=1, prepend=np.nan); ppl = "lsr" in z; yrn = z["ok"].shape[1]
    for M in range(1, 13):
        t0 = (calendar_ := __import__("calendar")).timegm((Y, M, 1, 0, 0, 0)); a = (t0-T0)//900; b = ((calendar_.timegm((Y+(M == 12), M % 12+1, 1, 0, 0, 0)))-T0)//900; H0 = hz+a//4; H1 = min(hz+b//4, yrn-1)
        if H0 < 740 or H1-H0 < 400: continue
        hm = (H0+H1)//2; w = np.where(z["ok"][iz, hm], wof(at(D, H0))[iz], -1)
        for j in range(3):
            for q in (0, 1):
                g = np.where((w == j) & (hf == q) & (np.isfinite(c[:, a:b]).mean(1) > .95))[0]
                if len(g) < 5: continue
                R = r[g, a:b]; A_ = np.abs(R); ym = (Y, M); nd = (b-a)//96; rv = np.sqrt(np.nansum(R[:, :nd*96].reshape(len(g), nd*24, 4)**2, 2)); rn = rv/np.nanmean(rv, 1, keepdims=True)                     # размах по часам к среднему монеты
                put("1 буря тянет бурю: связь размаха часа и следующего", ym, j, q, corr(np.log(rn[:, :-1]+.02).ravel(), np.log(rn[:, 1:]+.02).ravel()))
                S = np.argwhere((rn[:, 24:-26] >= 3) & (rn[:, 23:-27] < 2))
                if len(S) > 15: p = np.array([np.nanmean([rn[i, t+24+k] for i, t in S]) for k in (0, 1, 2, 4, 8, 16)]); x = (p-1)/(p[0]-1); put("2 буря стихает: часов до половины силы", ym, j, q, float(np.interp(-.5, -x, (0, 1, 2, 4, 8, 16))) if x[-1] < .5 else 16.); DEC[j].append(x)
                up, dn = [], []                                                         # 6 страх быстрее: 15-минутные шаги до +4% и −4%; 13 рывок; 14 возврат половины
                ba, fa, hl, hn = 0, 0, 0, 0
                for i in g:
                    C = c[i, a:b]; s = np.nanstd(r[i, a:b])
                    for t in range(0, b-a-200, 48):
                        f = C[t:t+192]-C[t]; u, d = np.argmax(f >= 6*s), np.argmax(f <= -6*s)
                        if (f[u] >= 6*s) and (not f[d] <= -6*s or u < d): up.append(u)
                        elif f[d] <= -6*s: dn.append(d)
                    k = np.where(np.abs(r[i, a+2:b-20]) >= 4*s)[0]+a+2
                    for t in k: x = np.sign(r[i, t])*(c[i, t+5]-c[i, t+1]); ba += x < 0; fa += x > 0; hl += x; hn += 1
                if len(up) > 30 and len(dn) > 30: put("6 страх быстрее: во сколько раз дольше рост на тот же ход", ym, j, q, math.log(np.mean(up)/np.mean(dn)))
                if ba+fa > 30: put("13 рывок чаще назад: доля возвратов за час минус половина", ym, j, q, ba/(ba+fa)-.5); put("13б и денег в возврате нет: средний ход против рывка, % за час", ym, j, q, -100*hl/hn)
                # 7 рынок общий у падений: связь с рынком на падениях минус на ростах
                mk = np.nanmean(r[(w >= 0), a:b], 0); rh = np.nansum(R[:, :nd*96].reshape(len(g), nd*24, 4), 2); mh = np.nansum(mk[:nd*96].reshape(nd*24, 4), 1); sg = np.nanstd(rh, 1, keepdims=True); lo, hi = rh < -2.5*sg, rh > 2.5*sg
                if lo.sum() > 20 and hi.sum() > 20: M_ = np.broadcast_to(mh, rh.shape); put("7 падают вместе, растут порознь: доля рынка в падении минус в росте", ym, j, q, np.mean(np.clip(M_[lo]/rh[lo], -1, 1))-np.mean(np.clip(M_[hi]/rh[hi], -1, 1)))
                put("5 ходят вместе: доля рынка в ходе монеты", ym, j, q, np.nanmean([corr(x, mh)**2 for x in rh]))
                hv = np.nanmean(rn[:, :nd*24].reshape(len(g), nd, 24), (0, 1)); HV[j, q].append((Y, M, hv)) 
                ha, hb = H0, H0+nd*24; Q = z["q"][iz[g], ha:hb].astype(float); ok = Q > 0; rm = rv[:, :Q.shape[1]]; x = np.log(np.where(ok, Q, np.nan)/np.nanmean(np.where(ok, Q, np.nan), 1, keepdims=True)); y = np.log(rm/np.nanmean(rm, 1, keepdims=True)+.02); f = np.isfinite(x) & np.isfinite(y); put("9 усилие и результат: степень размаха от оборота", ym, j, q, np.polyfit(x[f], y[f], 1)[0] if f.sum() > 500 else np.nan)
                # 3 громкая сдача: оборот часа крайней точки месяца-волны к соседним суткам
                L_ = []
                for a1, i in enumerate(g):
                    for t in range(36, nd*24-36, 24):
                        C = c[i, a+(t-24)*4:a+(t+24)*4]
                        if not np.isfinite(C).all(): continue
                        for sgn in (1, -1):
                            e = int(np.argmax(sgn*C))//4+t-24
                            if t-12 <= e < t+12 and ok[a1, e-8:e+9].all(): L_.append(math.log(Q[a1, e]/np.median(np.r_[Q[a1, e-8:e-1], Q[a1, e+2:e+9]])))
                if len(L_) > 30: put("3 громкая сдача: оборот часа крайней точки к соседям", ym, j, q, np.mean(L_))
                ret = z["H"][iz[g], 3, ha:hb].astype(float); ret = np.log(ret); d4 = ret[:, 4:]-ret[:, :-4]; sd = np.nanstd(d4, 1, keepdims=True)
                if ppl and "lsr" in z:
                    ls = np.log(z["lsr"][iz[g], ha:hb].astype(float)); oi = np.log(np.where(z["oi"][iz[g], ha:hb] > 0, z["oi"][iz[g], ha:hb], np.nan).astype(float)); put("4 толпа против цены: связь хода и сдвига лонгов к шортам", ym, j, q, corr(d4.ravel(), (ls[:, 4:]-ls[:, :-4]).ravel())); do = oi[:, 4:]-oi[:, :-4]; u, v = d4 > 2*sd, d4 < -2*sd
                    if u.sum() > 50 and v.sum() > 50: put("10 волна вниз сжигает позиции: сдвиг на росте минус на падении", ym, j, q, np.nanmean(np.clip(do[u], -.5, .5))-np.nanmean(np.clip(do[v], -.5, .5)))
                cf = z["cf"][iz[g], ha:hb+1].astype(float); fr = np.diff(cf, axis=1); k = np.argwhere(np.abs(fr[:, 2:-3]) >= .003)
                if len(k) >= 8: put("8 выплата фандинга: ход за час выплаты к выплате", ym, j, q, np.median([-(ret[i, t+2]-ret[i, t+1])/-fr[i, t+2] if False else (ret[i, t+3]-ret[i, t+1])/-fr[i, t+2] for i, t in k if np.isfinite(ret[i, t+3]-ret[i, t+1])] or [np.nan]))
                # 12 круглые: разворот у круглого числа чаще, чем рядом
                px = X[0, g][:, a:b]; T = []
                for i in range(len(g)):
                    for t in range(48, b-a-48, 96):
                        u = px[i, t-48:t+48]
                        if not np.isfinite(u).all(): continue
                        v = float(u.max()); f = (v/10**math.floor(math.log10(v))*2) % 1; T.append(int(f > .94 or f < .02)-int(.72 < f <= .80))
                if len(T) > 100: put("12 круглые держат: лишняя доля вершин под круглым", ym, j, q, np.mean(T))
                half = []
                for i in range(len(g)):
                    C = c[g[i], a:b]; s1 = np.nanstd(rh[i])
                    for t in range(48, b-a-97, 24):
                        R_ = C[t]-C[t-48]
                        if abs(R_) >= 5*s1: f = np.sign(R_)*(C[t+1:t+97]-C[t]); half.append(int(np.nanmin(f) <= -.5*abs(R_))-int(np.nanmax(f) >= .5*abs(R_)))
                if len(half) > 20: put("14 половина волны притягивает: вниз на половину чаще, чем дальше", ym, j, q, np.mean(half))
    print(Y, "клеток", sum(map(len, V.values())), flush=True)
base = {k: np.mean([x[2] for x in v], 0) for k, v in HV.items()}
for (j, q), v in HV.items():
    for Y, M, x in v: o = np.mean([y for (a, b), u in HV.items() for yy, mm, y in u if yy != Y], 0); put("11 день и ночь: связь часов месяца с часами других лет", (Y, M), j, q, np.corrcoef(x, o)[0, 1])
print("\n%-72s %7s %7s %9s | по годам 2020…2026 | хор, подпевают, солисты | половины | клеток" % ("константа", "размер", "знак", "худший год"))
for k in sorted(V, key=lambda s: int("".join(c for c in s[:2] if c.isdigit()))):
    x = V[k]; v = np.array([a[4] for a in x]); s = np.sign(np.median(v)); y = {yy: np.median([a[4] for a in x if a[0] == yy]) for yy in sorted({a[0] for a in x})}; hh = {(yy, q): np.median([a[4] for a in x if a[0] == yy and a[3] == q] or [np.nan]) for yy in y for q in (0, 1)}; ok = (np.sign(v) == s).mean(); wy = min(s*u for u in y.values()); law = ok >= .95 and all(s*u > 0 for u in hh.values() if np.isfinite(u)) and wy >= abs(np.median(v))/3
    print("%-72s %+7.3f %6.0f%% %+9.3f | %s | %s | %+.3f %+.3f | %d  %s" % (k, np.median(v), 100*ok, s*wy, " ".join("%+.2f" % u for u in y.values()), " ".join("%+.2f" % np.median([a[4] for a in x if a[2] == j] or [np.nan]) for j in range(3)), *[np.median([a[4] for a in x if a[3] == q]) for q in (0, 1)], len(x), "ЗАКОН" if law else "погода"))
print("\nсила бури через 0, 1, 2, 4, 8, 16 часов (1 — в час начала):"); [print("  ", WN[j], " ".join("%.2f" % q for q in np.median(DEC[j], 0))) for j in DEC]; print("размах по часам UTC к среднему, все годы:", " ".join("%d:%.2f" % (i, x) for i, x in enumerate(np.mean(list(base.values()), 0)))); print("конец")
