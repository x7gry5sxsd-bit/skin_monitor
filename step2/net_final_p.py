"""Закрытое время и страшные дни: один выбранный набор, разрезы, счёт на 100 $."""
import sys; sys.path = [p for p in sys.path if not p.rstrip("/").endswith("step2")]+["step2"]; import pickle, glob
from lib import *
P = sorted({os.path.basename(f): pickle.load(open(f, "rb")) for f in sorted(glob.glob("data/**/*.pkl", recursive=True))}.items()); TRD = {}; T = []
for f, p in P:
    for m in p["M"]: TRD[(m[0], m[1])] = (m[8], m[2], m[3], m[7])
    for nm, c, d, U, r in p["TR"]: T.append((nm, c, d, U, r, f[0] == "b"))
FIN = json.load(open("step2/NETFIN_M")); print("набор", FIN["q"], "монето-дней", len(TRD), "монет", len({k[0] for k in TRD}))
def g(nm, tr, bad): return [t for t in T if t[0] == nm and t[5] == bad and TRD[(t[1], t[2])][0] == tr]
def st(L, days=None):
    if not L: return None
    d = np.concatenate([np.full(len(t[4]), t[2]) for t in L]); p = np.concatenate([t[4][:, 3]*t[3] for t in L]).astype(float); v = np.concatenate([t[4][:, 7] for t in L]).astype(float); k = np.concatenate([t[4][:, 4] for t in L]); D = np.array(sorted(days if days is not None else set(d))); s = np.array([p[d == x].sum() for x in D]); w = np.array([v[d == x].sum() for x in D]); m = p.sum()/v.sum(); e = s-m*w; b = 1e4*p/np.maximum(v, 1e-9); wst = int(np.argmin(p)); return dict(n=len(p)/len(D), m=1e4*m, t=m/(math.sqrt((e**2).sum())/v.sum()+1e-15), пл=(s > 0).mean(), худ=s.min(), сум=s.sum()/len(D), рын=(k > 0).mean(), верх=(p > 0).mean(), мин=b[wst], минд=p.min(), D=D, s=s, об=v.sum()/len(D))
def sh(nm, a): print(f"  {nm}: "+("нет сделок" if a is None else f"{a['n']:.0f} сделок в день, на $ {a['m']:+.2f} б.п. (t {a['t']:.1f}), дней в плюсе {a['пл']:.0%}, в среднем {a['сум']:+.3f} $/день, худший день {a['худ']:+.2f} $, по рынку {a['рын']:.0%}, сделок в плюсе {a['верх']:.0%}, худшая сделка {a['минд']:+.2f} $ ({a['мин']:.0f} б.п.), оборот {a['об']:.0f} $/день"), flush=True)
if FIN.get("метроном"):
    Q = [t for t in T if t[0] == "доля метронома"]; a = np.array([t[4][0] for t in Q], float); print(f"метроном на акциях в закрытое время: сделок {a[:, 1].sum()/a[:, 0].sum():.0%}, объёма {a[:, 4].sum()/a[:, 3].sum():.0%}; по месяцам", {m: (round(sum(t[4][0][1] for t in Q if day(t[2])[:7] == m)/sum(t[4][0][0] for t in Q if day(t[2])[:7] == m), 2)) for m in sorted({day(t[2])[:7] for t in Q})}); T = [t for t in T if t[0] != "доля метронома"]
VN = list(dict.fromkeys(t[0] for t in T)); AD = {tr: sorted({k[1] for k, v in TRD.items() if v[0] == tr and any(t[2] == k[1] and not t[5] for t in T[:0]) or v[0] == tr}) for tr in (0, 1)}; BD = {t[2] for t in T if t[5]}
for tr, lab in ((1, "АКЦИИ И МЕТАЛЛЫ"), (0, "КРИПТА")):
    dd = [d for d in AD[tr] if d not in BD or tr]; print(f"\n=== {lab}, закрытое время: дней {len(dd)}, с {day(min(dd)) if dd else ''} по {day(max(dd)) if dd else ''}")
    for nm in VN: sh(nm, st(g(nm, tr, False), dd))
    if tr == 0: print("— страшные сутки, по одной"); L = g("главный", 0, True)+g("главный", 1, True); [sh(day(d), st([t for t in L if t[2] == d])) for d in sorted(BD)]; sh("все страшные, главный", st(L)); sh("все страшные, без погоды", st(g("без погоды", 0, True))); sh("все страшные, прогноз", st(g("прогноз", 0, True))); sh("все страшные, идеал", st(g("идеал", 0, True)))
MAIN = "главный, без метронома" if FIN.get("метроном") else "меня перебивают" if FIN.get("перебивают") else "главный"; L = g(MAIN, 1, False); a = st(L, AD[1]); print("\n=== АКЦИИ: по монетам (главный)")
R = []
for c in sorted({t[1] for t in L}): x = st([t for t in L if t[1] == c], sorted({k[1] for k in TRD if k[0] == c})); inf = [TRD[k] for k in TRD if k[0] == c]; R.append((-x["сум"], c, x, np.mean([i[1] for i in inf]), np.mean([i[3] for i in inf])/1e6))
for _, c, x, w, o in sorted(R): print(f"  {c}: ширина {w:.1f}, оборот {o:.2f} млн $ | {x['n']:.0f}/день, {x['m']:+.1f} б.п. (t {x['t']:.1f}), дней+ {x['пл']:.0%} из {len(x['D'])}, худший день {x['худ']:+.2f} $, худшая {x['минд']:+.2f} $")
print("до робота (по 14.07) и при нём (с 20.07):"); [sh(f"{nm_}, {lb}", st([t for t in g(nm_, 1, False) if lo_ <= day(t[2]) <= hi_], [d for d in AD[1] if lo_ <= day(d) <= hi_])) for nm_ in dict.fromkeys(t[0] for t in T) for lb, lo_, hi_ in (("до", "2026-06-01", "2026-07-14"), ("при нём", "2026-07-20", "2026-07-31"))]
print("по месяцам:"); [sh(m, st([t for t in L if day(t[2])[:7] == m], [d for d in AD[1] if day(d)[:7] == m])) for m in sorted({day(d)[:7] for d in AD[1]})]
print("по ширине в миг входа:"); 
def flt(L, f): return [(t[0], t[1], t[2], t[3], t[4][f(t[4], t)], t[5]) for t in L if f(t[4], t).any()]
for x, y in ((0, 6), (6, 10), (10, 20), (20, 50), (50, 9999)): sh(f"{x}–{y} б.п.", st(flt(L, lambda r, t: (r[:, 5] >= x) & (r[:, 5] < y))))
print("по часам Нью-Йорка:"); ny = lambda t: t-4*3600 if t < ts(2026, 11, 1, 6) else t-5*3600
def hr(lo, hi, wk): return lambda r, t: np.array([(lo <= (ny(t[2]+x/10) % 86400)/3600 < hi) and ((time.gmtime(ny(t[2]+x/10)).tm_wday < 5) == wk) for x in r[:, 0].astype(float)])
for nm, f in (("биржа США открыта 9:30–16:00", hr(9.5, 16, True)), ("вечер и утро 4:00–9:30 и 16–20", lambda r, t: hr(4, 9.5, True)(r, t) | hr(16, 20, True)(r, t)), ("ночь 20:00–4:00", lambda r, t: hr(20, 24, True)(r, t) | hr(0, 4, True)(r, t)), ("выходные", hr(0, 24, False))): sh(nm, st(flt(L, f)))
print("\n=== ОТБОР ПО СЕБЕ, акции: монета после 5 своих дней и 30 сделок в плюсе"); B = collections.defaultdict(lambda: [0, 0, 0.]); K = []
for d in AD[1]:
    for t in [t for t in L if t[2] == d]:
        b = B[t[1]]
        if b[0] >= 5 and b[1] >= 30 and b[2] > 0: K.append(t)
    for t in [t for t in L if t[2] == d]: b = B[t[1]]; b[0] += 1; b[1] += len(t[4]); b[2] += float((t[4][:, 3]*t[3]).sum())
sh("отобранные", st(K, AD[1][5:]))
print("\n=== СЧЁТ НА 100 $: заявка u $, вместе не больше 100 $, без плеча; сделки по порядку")
def acct(L, u, cap=100., days=None):
    E = sorted((t[2]*10+r[0], t[2]*10+r[1], r[3]*t[3]/r[7], min(r[7]/t[3], 1.)*u) for t in L for r in t[4].astype(float)); bal = 0.; op = []; day_ = collections.defaultdict(float); n = 0
    for a, b, p, v in E:
        op = [x for x in op if x[0] > a]
        if sum(x[1] for x in op)+v > cap: continue
        op.append((b, v)); day_[int(b//864000*86400)] += p*v; n += 1
    D = days; s = np.array([day_.get(d, 0.) for d in D]); return s, n
for nm in dict.fromkeys((MAIN, "главный", "в очередь", "прогноз", "главный, без метронома", "без погоды, без метронома", "в очередь, без метронома")):
    if not g(nm, 1, False): continue
    for u in (10., 25.): s, n = acct(g(nm, 1, False), u, days=AD[1]); c = np.cumsum(s); k = 30; w = [s[i:i+k].sum() for i in range(0, max(len(s)-k+1, 1))]; print(f"  {nm}, заявка {u:.0f} $: сделок {n/len(s):.0f}/день, всего {s.sum():+.2f} $ за {len(s)} дн; за 30 дней подряд: середина {np.median(w):+.2f} $, худшие {min(w):+.2f} $, лучшие {max(w):+.2f} $; худший день {s.min():+.2f} $, провал {(c-np.maximum.accumulate(np.maximum(c, 0))).min():+.2f} $")
json.dump(dict(дни=[[day(d), round(float(x), 4)] for d, x in zip(a["D"], a["s"])]), open("step2/out/net_final_p/days.json", "w")) if a else None
