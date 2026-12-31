"""Второй круг: редкая подпись на Binance и отставание Gate. hand2.py i n | hand2.py sum. Правила — PREREG_HAND.md."""
import sys; ARG = sys.argv[1:]
from hand import *
V = "https://data.binance.vision/data/futures/um/daily/aggTrades"
def bn(s, d):
    b = get(f"{V}/{s}/{s}-aggTrades-{d}.zip", raw=True, tries=3)
    if not b or len(b) > 80e6: return None
    f = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(f.open(f.namelist()[0]), header=None, usecols=[1, 2, 5, 6], low_memory=False)
    if not str(x.iloc[0, 1]).replace(".", "").isdigit(): x = x.iloc[1:]
    t = x[5].astype(np.int64).values/1e3; p = x[1].astype(float).values; q = x[2].astype(float).values; s_ = np.where(x[6].astype(str).str.lower().values == "true", -1., 1.); o = np.argsort(t, kind="stable"); t, p, q, s_ = t[o], p[o], q[o], s_[o]; return merge(t, p, s_*q, 1.)
def rare(t, sd, key, need=5, win=600):
    """серия редкого ключа: до неё за сутки ≤ 1 раза, 5-й повтор за 10 минут, навстречу ≤ 1 → (номер, ещё повторов, медиана шага, разброс шага)"""
    ix = pd.Series(np.arange(len(t))).groupby(key).indices; R = []
    for k, a in ix.items():
        if len(a) < need: continue
        T = t[a]; S_ = sd[a]
        for s in (1, -1):
            b = a[S_ == s]
            if len(b) < need: continue
            u = t[b]; j = np.where(u[need-1:]-u[:-need+1] <= win)[0]
            if not len(j): continue
            j = j[0]+need-1; bef = np.sum(T < u[j-need+1]); op = np.sum((S_ == -s) & (T <= u[j]) & (T >= u[j]-win))
            if bef <= 1 and op <= 1: g = np.diff(u[j-need+1:j+1]); R.append((b[j], int(np.sum((u > u[j]) & (u <= u[j]+3600))), float(np.median(g)), float(np.std(g)/max(np.mean(g), 1e-9))))
    return R
def main():
    i_, n_ = int(ARG[0]), int(ARG[1]); CO = sorted((x["name"][:-5], float(x["quanto_multiplier"])) for x in contracts() if float(x.get("quanto_multiplier") or 0) > 0); EV, ST, GP = [], [], []; os.makedirs("data", exist_ok=True); t0 = time.time()
    for c, q in CO[i_::n_]:
        for m in MONTHS:
            b = get(f"{A}/{m}/{c}_USDT-{m}.csv.gz", raw=True, tries=3)
            if not b or len(b) > 60e6 or len(b) < 1e5: continue
            try:
                z = Day(*orders(b, q)); days = (z.t[-1]-z.t[0])/86400
                if z.nt.sum()/max(days, 1) < 3e5: continue
                rng = np.random.default_rng(zlib.crc32((c+m).encode())); ds = sorted(rng.choice(np.arange(2, 30), 4, replace=False))
                for d in ds:
                    D = f"{m[:4]}-{m[4:]}-{d:02d}"; r = next((r for s in (c+"USDT", "1000"+c+"USDT") for r in [bn(s, D)] if r is not None), None)
                    if r is None: break
                    t, p, sd, sz, nt = r; k = 1. if abs(math.log(p[0]/z.last(t[0]))) < .3 else z.last(t[0])/p[0]; p = p*k; Y = Day(t, p, sd, sz, nt); h = (t//3600).astype(int)*2+(sd > 0); o1 = np.lexsort((t, h)); o2 = np.lexsort((rng.random(len(h)), h)); sh, sn = sz.copy(), nt.copy(); sh[o1] = sz[o2]; sn[o1] = nt[o2]; st = dict(c=c, d=D, n=len(t), q=float(nt.sum()))
                    for a, key in (("Р", np.round(sz, 8)), ("Р_0", np.round(sh, 8)), ("$", np.where(nt > 50, np.round(np.log(np.maximum(nt, 1))/.002), -np.arange(len(nt))-1.)), ("$_0", np.where(sn > 50, np.round(np.log(np.maximum(sn, 1))/.002), -np.arange(len(nt))-1.))):
                        R = rare(t, sd, key); R = [x for x in R if t[0]+7200 < t[x[0]] < t[-1]-1000]; st[a] = len(R); st[a+"_ост"] = sum(x[1] for x in R); st[a+"_ровно"] = sum(x[3] <= .35 for x in R)
                        if not R: continue
                        i = np.array([x[0] for x in R]); x_, s = t[i], sd[i]; base = np.maximum(Y.flow(x_, 7200)[0]/120, 1e-9); val = nt if a[0] == "Р" else nt; pace = val[i]*5/np.maximum(np.array([t[j]-np.sort(t[(sd == sd[j]) & (np.round(sz, 8) == np.round(sz[j], 8)) & (t <= t[j])])[-5:][0] if a == "Р" else 600. for j in i]), 10)*60; N, _ = z.out(x_, s); lp = Y.last(x_); W = np.array([s*(Y.last(x_+w)/lp-1) for w in HZ]).T; v = Y.vol(x_)
                        for j in range(len(R)): EV.append([c, D, a, int(x_[j]), int(s[j]), round(float(pace[j]/base[j]), 3), R[j][1], round(R[j][2], 1), round(R[j][3], 2), round(float(v[j]), 5), round(float(val[i[j]]), 1)]+[None if not np.isfinite(y) else round(float(y), 5) for y in (*W[j], *N[j])])
                    ST.append(st); u = np.arange(math.ceil(t[0])+1800, t[-1]-1000, 1.); g = np.log(Y.last(u)/z.last(u)); g10 = g[::10]; md = pd.Series(g10).rolling(90, min_periods=60).median().shift(1).values; e = g-np.repeat(md, 10)[:len(g)]; vv = z.vol(u)
                    for th in (.003, .005, .01, .02):
                        k = np.where(np.abs(e) >= th)[0]; keep = []; l = -1e9
                        for j in k:
                            if u[j]-l >= 300: keep.append(j); l = u[j]
                        if not keep: continue
                        j = np.array(keep); s = np.sign(e[j]); N2, W2 = z.out(u[j], s); N10, _ = z.out(u[j]+8, s); al = u[j]-z.t[z.at(u[j])]; W3 = np.array([s*(Y.last(u[j]+w)/Y.last(u[j])-1) for w in HZ]).T
                        for a in range(len(j)): GP.append([c, D, th, int(u[j[a]]), int(s[a]), round(float(abs(e[j[a]])), 5), round(float(al[a]), 1), round(float(vv[j[a]]), 5)]+[None if not np.isfinite(y) else round(float(y), 5) for y in (*N2[a], *N10[a], *W2[a], *W3[a])])
            except Exception as ex: print(c, m, repr(ex)[:200], flush=True)
        print(c, round(time.time()-t0), len(EV), len(GP), flush=True)
    json.dump(dict(ev=EV, st=ST, gp=GP), gzip.open(f"data/g{i_}.json.gz", "wt"), ensure_ascii=False)
def total():
    import glob
    EV, ST, GP = [], [], []
    for f in glob.glob("data/**/g*.json.gz", recursive=True): d = json.load(gzip.open(f)); EV += d["ev"]; ST += d["st"]; GP += d["gp"]
    H = (1, 5, 10, 15); E = pd.DataFrame(EV, columns=["c", "d", "a", "t", "s", "темп", "ост", "шаг", "ровно", "σ", "сумма"]+[f"w{h}" for h in H]+[f"n{h}" for h in H]).astype({f"{x}{h}": float for x in "wn" for h in H}); g = lambda k: sum(s.get(k) or 0 for s in ST); print("монето-дней Binance", len(ST), "монет", len({s["c"] for s in ST}), "заявок %.0f млн" % (g("n")/1e6))
    for a, n in (("Р", "редкий размер"), ("$", "одинаковая сумма")): print("  %-18s в день на монету: настоящих %.2f, перемешанных %.2f, в %.1f раза | ещё повторов за час %.1f против %.1f | ровный шаг у %.0f%% против %.0f%%" % (n, g(a)/len(ST), g(a+"_0")/len(ST), g(a)/max(g(a+"_0"), 1), g(a+"_ост")/max(g(a), 1), g(a+"_0_ост")/max(g(a+"_0"), 1), 100*g(a+"_ровно")/max(g(a), 1), 100*g(a+"_0_ровно")/max(g(a+"_0"), 1)))
    for D_ in (E,): D_["o"] = D_.c.map(opened); D_["g"] = D_.c+D_.d
    clean = lambda Z, k: Z[k].where(Z[k].abs() < .5).dropna()
    def ln(Z, k):
        v = clean(Z, k); return "мало" if len(v) < 30 else "%+.3f (%.1f)" % (100*v.mean(), ct(v.values, Z.g[v.index].tolist()))
    parts = lambda Z: (("июль", Z[Z.o & Z.d.str.startswith("2026-07")]), ("сентябрь", Z[Z.o & Z.d.str.startswith("2026-09")]), ("закрытые", Z[~Z.o]))
    print("\nПОЧЕРК: ход Binance в сторону робота, % | деньги на Gate")
    for a in ("Р", "Р_0", "$", "$_0"):
        for lab, k in (("все", E.σ > 0), ("прыгучие", E.σ >= .006), ("темп ≥ 5% оборота", E.темп >= .05), ("темп ≥ 20%", E.темп >= .2), ("ровный шаг", E.ровно <= .35), ("заявка ≥ 500 $", E.сумма >= 500), ("покупки", E.s > 0), ("продажи", E.s < 0)):
            Z = E[(E.a == a) & k]
            if len(Z) < 30: continue
            print("  %-4s %-18s n %6d монет %3d | %s | деньги %s | верно 10м %.1f%%" % (a, lab, len(Z), Z.c.nunique(), " ".join(f"{h}м {ln(Z, f'w{h}')}" for h in H), " ".join(ln(Z, f"n{h}") for h in H), 100*(Z.w10 > 0).sum()/max((Z.w10 != 0).sum(), 1)))
        if a in "Р$":
            for lab, Z in parts(E[(E.a == a)]): print("      ", lab, len(Z), " ".join(f"{h}м {ln(Z, f'w{h}')}" for h in H), "| деньги", " ".join(ln(Z, f"n{h}") for h in H))
            for lo, hi in ((0, 1), (1, 5), (5, 20), (20, 1e9)): Z = E[(E.a == a) & (E.ост >= lo) & (E.ост < hi)]; print("       осталось", lo, "+", len(Z), " ".join(f"{h}м {ln(Z, f'w{h}')}" for h in H))
    G_ = pd.DataFrame(GP, columns=["c", "d", "th", "t", "s", "gap", "возраст", "σ"]+[f"{x}{h}" for x in ("n", "m", "w", "b") for h in H]).astype({f"{x}{h}": float for x in "nmwb" for h in H}); G_["o"] = G_.c.map(opened); G_["g"] = G_.c+G_.d; print("\nОТСТАВАНИЕ Gate: сырой ход Gate | Binance дальше | деньги (вход 2 с) | деньги (вход 10 с), 1/5/10/15 мин")
    for th in (.003, .005, .01, .02):
        for lab, f in (("все", lambda Z: Z.gap > 0), ("Gate торговался ≤5 с назад", lambda Z: Z.возраст <= 5), ("Gate молчал >30 с", lambda Z: Z.возраст > 30)):
            Z = G_[(G_.th == th) & f(G_)]
            if len(Z) < 30: continue
            print("  ≥%.1f%% %-27s n %6d монет %3d | %s | %s | %s | %s" % (100*th, lab, len(Z), Z.c.nunique(), *(" ".join(ln(Z, f"{x}{h}") for h in H) for x in "wbnm")))
        for lab, Z in parts(G_[G_.th == th]):
            for h in H:
                v = clean(Z, f"n{h}")
                if len(v) < 30: continue
                cc = Z.c[v.index]; s = v.groupby(cc).sum(); best = s.idxmax(); srt = np.sort(v.values); print("       %-9s %2d мин n %5d монет %3d деньги %+.3f (t %.1f) верно %.0f%% | без лучшей монеты %+.3f, без лучшего 1%% %+.3f" % (lab, h, len(v), cc.nunique(), 100*v.mean(), ct(v.values, Z.g[v.index].tolist()), 100*(v > 0).mean(), 100*v[cc != best].mean(), 100*srt[:-max(1, len(srt)//100)].mean()))
total() if ARG[0] == "sum" else main()
