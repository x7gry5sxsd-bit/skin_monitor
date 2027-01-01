"""Итог каталога: сколько золота, сколько его на перемешанных, семьи. PREREG_PUPIL.md"""
from two_lib import *
RID = int(sys.argv[1]); fetch(RID, "scan-*", "sc"); Y5 = YS; WJ = ("хор", "подпевают", "солисты"); OUT = {}
def loadtf(tf, sh):
    """→ имена, t по годам [K, мир, срок, год], средние"""
    P = {e: np.load(f) for e in ("y22", "old", "new") for f in glob.glob(f"sc/**/scan_{e}_{tf}_{sh}.npz", recursive=True)}; nm = [str(x) for x in P["new"]["names"]]; nh = P["new"]["SU"].shape[2]; T = np.full((len(nm), 3, nh, 5), np.nan); A = T.copy()
    for e, z in P.items():
        ix = {str(x): k for k, x in enumerate(z["names"])}; k = np.array([ix.get(n, -1) for n in nm]); SU, CN = z["SU"], z["CN"]
        for a, y in enumerate(Y5):
            w = z["yw"] == y
            if w.sum() < 20: continue
            with np.errstate(all="ignore"): v = np.where(CN[..., w] > 0, SU[..., w]/np.maximum(CN[..., w], 1), np.nan); n = np.isfinite(v).sum(-1); m = np.nanmean(v, -1); t = m/np.nanstd(v, -1, ddof=1)*np.sqrt(n); t[n < 12] = np.nan; m[n < 12] = np.nan
            g = k >= 0; T[g, :, :, a] = t[k[g]]; A[g, :, :, a] = m[k[g]]
    return nm, [str(x) for x in P["new"]["kind"]], [int(h) for h in P["new"]["HZ"]], T, A, P["new"]["fam"], P["new"]["bad"]
def comb(T): n = np.isfinite(T).sum(-1); return np.nansum(T, -1)/np.sqrt(np.maximum(n, 1)), np.where(n >= 4, (np.nansum(np.sign(T), -1) == np.sign(np.nansum(T, -1))*n) & (n >= 4), False)
if __name__ == "__main__":
    os.makedirs("give", exist_ok=True); tot = 0; G = []; PL = collections.defaultdict(list); LAB = lambda h: [f"{x} ч" for x in h]+["люди: покупки 24 ч", "люди: толпа 24 ч", "люди: позиции 24 ч"]
    for tf in (1, 4, 24):
        nm, kind, hz, T, A, fam, bad = loadtf(tf, 0); C, S = comb(T); lb = LAB(hz); np.savez(f"give/real_{tf}.npz", nm=nm, kind=kind, T=T, A=A, C=C, S=S, lb=lb)
        print(f"\n=== СВЕЧА {tf} ч: выходов {len(nm)}, из них свечных моделей {sum(k == 'событие' for k in kind)} ===")
        R = {s: loadtf(tf, s) for s in (1, 2)}; RC = {s: comb(R[s][3]) for s in R}
        for a, grp in (("деньги", range(len(hz))), ("люди", range(len(hz), len(lb)))):
            for j in range(3):
                c = C[:, j][:, list(grp)]; s_ = S[:, j][:, list(grp)]; n = np.isfinite(c).sum(); rc = [np.abs(np.where(RC[s][1][:, j][:, list(grp)], RC[s][0][:, j][:, list(grp)], 0)) for s in R]; mx = max(x.max() for x in rc); cnt = lambda q, x: int((x >= q).sum()); x = np.abs(np.where(s_, c, 0)); tot += n if a == "деньги" else 0
                print("  %s, %s: попыток %d | один знак все годы и |t|≥3: %d (на перемешанных %s), ≥4: %d (%s), ≥5: %d (%s); лучшее %.1f, на перемешанных %.1f" % (a, WJ[j], n, cnt(3, x), "/".join(str(cnt(3, r)) for r in rc), cnt(4, x), "/".join(str(cnt(4, r)) for r in rc), cnt(5, x), "/".join(str(cnt(5, r)) for r in rc), x.max(), mx)); PL[a, j].append(mx)
                for k, h in zip(*np.where(x >= 2.5)): G.append((a, tf, j, lb[list(grp)[h]], nm[k], c[k, h], A[k, j, list(grp)[h]], x[k, h] > mx))
    print("\nвсего попыток про деньги:", tot); thr = {k: max(v) for k, v in PL.items()}; print("пороги с перемешанных:", {f"{a}, {WJ[j]}": round(v, 1) for (a, j), v in thr.items()})
    for a in ("деньги", "люди"):
        for j in range(3):
            L = sorted([g for g in G if g[0] == a and g[2] == j], key=lambda g: -abs(g[5])); print(f"\n{a.upper()}, {WJ[j]}: кандидатов {len(L)}, выше лучшего перемешанного {sum(abs(g[5]) > thr[a, j] for g in L)}")
            for g in L[:45 if a == "деньги" else 18]: print("   %s%2d ч %-44s %-20s t %+.1f | по годам %s%s" % ("* " if abs(g[5]) > thr[a, j] else "  ", g[1], g[4][:44], g[3], g[5], " ".join("%+.2f" % v if np.isfinite(v) else "—" for v in g[6]*(100 if "ч" in g[3] and "люди" not in g[3] or "позиции" in g[3] or "толпа" in g[3] else 1)), ""))
    for tf in (1, 4, 24):
        nm, kind, hz, T, A, fam, bad = loadtf(tf, 0); k = np.array([x != "событие" for x in kind]); F = np.abs(fam[np.ix_(k, k)]); from scipy.cluster.hierarchy import linkage, fcluster; from scipy.spatial.distance import squareform; X = 1-np.clip((F+F.T)/2, 0, 1); np.fill_diagonal(X, 0); cl = fcluster(linkage(squareform(X, checks=False), "average"), .2, "distance"); n2 = [n for n, q in zip(nm, k) if q]; fm = collections.defaultdict(list); [fm[c].append(n) for n, c in zip(n2, cl)]; print(f"\nСЕМЬИ на свече {tf} ч: выходов {len(n2)}, семей {len(fm)}, одиночек {sum(len(v) == 1 for v in fm.values())}"); [print("   ", len(v), ":", ", ".join(v[:14])[:330]) for v in sorted(fm.values(), key=lambda v: -len(v))[:14 if tf == 4 else 4]]; json.dump({str(a): v for a, v in fm.items()}, open(f"give/fam_{tf}.json", "w"), ensure_ascii=False)
        if tf == 4: print("НЕ ПОПАЛИ:", "; ".join(str(b) for b in bad)[:6000])
    print("конец")
