"""Правило страницы целиком: у скольких монет из ста есть ответ и как часто он верен. Правило уже выбрано, это его описание по годам."""
from anylin import *
D = make(); R = rankm(D); I, T = D["I"], D["T"]; LJ = json.load(open("step2/out/any_two/lin.json")); TB = json.load(open("step2/out/any_two/table.json"))
def answer(R):
    n = len(R); best = np.zeros(n); H = np.zeros(n, int); S_ = np.zeros(n, int); Dl = np.zeros(n, bool)
    for h in (24, 72, 168):
        p = lp(LJ, h, R); u = abs(p-.5); q = LJ[str(h)]["th"]
        for s in (-1, 1):
            for lv, k in (("высокая", u >= q[2]), ("средняя", (u >= q[1]) & (u < q[2]))):
                x = TB.get(f"{h}|{s:+d}|{lv}")
                if not x or not x["сторона"]: continue
                z = k & ((p > .5) == (s > 0)) & (x["рынок"]+(100 if x["в_долларах"] else 0) > best); best[z] = x["рынок"]+(100 if x["в_долларах"] else 0); H[z] = h; S_[z] = s; Dl[z] = x["в_долларах"]
    return H, S_, Dl
if __name__ == "__main__" or True:
    H, S_, Dl = answer(R); per = {"2022": T >= 0} if ERA == "y22" else {"2023": T < 8760, "2024": T >= 8760} if ERA == "old" else {"2026": T >= 8760}
    for y_, k in per.items():
        print("\n%s: графиков %d; ответ есть у %.1f из 100; «вниз» в долларах у %.1f из 100" % (y_, k.sum(), 100*(H[k] > 0).mean(), 100*Dl[k].mean()))
        for h in (24, 72, 168):
            for s in (-1, 1):
                c = k & (H == h) & (S_ == s); 
                if c.sum() < 50: continue
                P_ = np.where(S_ > 0, .9, .1); print("   %d ч %s: %.1f из 100, против рынка %s; в долларах %.1f%% (t против 50 %.1f) | %s" % (h, "слабее" if s < 0 else "сильнее", 100*c.sum()/k.sum(), sho(acc(P_, D["Z"][h], T, h, c)), 100*np.nanmean((np.sign(D["Y"][h]) == s)[c]), ct((np.sign(D["Y"][h]) == s)[c & np.isfinite(D["Y"][h])]-.5, T[c & np.isfinite(D["Y"][h])]//BLK[h]), money(P_, D, h, c)))
        hit = np.zeros(len(T)); hd = np.zeros(len(T)); f = np.zeros(len(T), bool)
        for h in (24, 72, 168): c = H == h; hit[c] = (np.sign(D["Z"][h]) == S_)[c]; hd[c] = (np.sign(D["Y"][h]) == S_)[c]; f |= c & np.isfinite(D["Z"][h])
        c = k & f; print("   все ответы вместе: против рынка верно %.1f%% (t %.1f); «вниз» верно %.1f%% (t %.1f), n %d" % (100*hit[c].mean(), ct(hit[c]-.5, T[c]//168), 100*hd[c & Dl].mean(), ct(hd[c & Dl]-.5, T[c & Dl]//168), c.sum()))
        for h in (24, 72, 168):
            Z = D["Z"][h]; z = [t for t in np.unique(T[k])]
