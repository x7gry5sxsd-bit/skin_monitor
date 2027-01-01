"""Сводка связей: золото на настоящих и перемешанных"""
from two_lib import *
fetch(int(sys.argv[1]), "scan-*", "pr/a"); fetch(int(sys.argv[2]), "scan-*", "pr/b"); TFS = [int(x) for x in sys.argv[3].split(",")]; SHS = (0, -1, -2); ST = ("низ", "середина", "верх"); KEEP = []
def ld(tf, sh, m):
    T, A = [], []
    for e in ("y22", "old", "new"): z = np.load(glob.glob(f"pr/**/pair_{e}_{tf}_{sh}.npz", recursive=True)[0]); T.append(z["T_"+m].astype(np.float32)); A.append(z["A_"+m]); nm, hp, nr = z["NM"], z["HP"], int(z["nr"])
    return np.concatenate(T, 1), np.concatenate(A, 1), nm, hp, nr
for tf in TFS:
    for m, lab in (("s", "ВМЕСТЕ"), ("o", "ПОРЯДОК: первый был сутки назад, второй сейчас")):
        C = {}
        for sh in SHS:
            T, A, nm, hp, nr = ld(tf, sh, m); n = np.isfinite(T).sum(1); c = np.nansum(T, 1)/np.sqrt(np.maximum(n, 1)); s = (n >= 4) & (np.abs(np.nansum(np.sign(T), 1)) == n); C[sh] = (c, s, n)
            if sh == 0: A0 = A
        c, s, n = C[0]; K = len(nm); ppl = np.arange(K) >= nr; print("\n=== свеча %d ч, %s: столбцов %d (семей %d, людей %d) ===" % (tf, lab, K, nr, K-nr))
        for j in range(3):
            f = lambda sh, q: int((C[sh][1][j] & (np.abs(C[sh][0][j]) >= q)).sum()); b = [np.abs(np.where(C[x][1][j], C[x][0][j], 0)).max() for x in SHS]; thr = max(b[1:]); print("%s: клеток %d | один знак все годы и |t|≥4: %d (перемешанные %d/%d), ≥5: %d (%d/%d); лучшее %.1f (%.1f/%.1f); выше лучшего перемешанного: %d" % (WN[j], (n[j] >= 4).sum(), *[f(x, 4) for x in SHS], *[f(x, 5) for x in SHS], *b, (np.where(s[j], np.abs(c[j]), 0) > thr).sum()))
            G = np.where(s[j], np.abs(c[j]), 0); seen = collections.Counter(); sh_ = 0
            for ix in np.argsort(-G, axis=None)[:4000]:
                p, q, k, h = np.unravel_index(ix, G.shape); g = G[p, q, k, h]
                if g < 3.5 or sh_ >= 16: break
                if seen[p] >= 2 or seen[q] >= 2: continue
                seen[p] += 1; seen[q] += 1; sh_ += 1; y = A0[j][:, p, q, k, h]; ty = "линия и люди" if ppl[p] != ppl[q] else "люди" if ppl[p] else "линии"
                # что дают по отдельности
                one = (lambda a, st: 100*np.nanmean(A0[j][:, a, a, st*4, h])) if m == "s" else (lambda a, st: np.nan); KEEP.append((tf, m, j, str(nm[p]), str(nm[q]), int(k), int(hp[h]), float(c[j][p, q, k, h]), bool(g > thr)))
                print("  %s %s [%s] + %s [%s] %d ч: t %+.1f | %s | порознь %+.2f и %+.2f | %s" % ("*" if g > thr else " ", str(nm[p])[:40], ST[k//3], str(nm[q])[:40], ST[k % 3], hp[h], c[j][p, q, k, h], " ".join("%+.2f" % (100*v) if np.isfinite(v) else "—" for v in y), one(p, k//3), one(q, k % 3), ty))
os.makedirs("give", exist_ok=True); json.dump(KEEP, open("give/pairs.json", "w"), ensure_ascii=False); print("конец")
