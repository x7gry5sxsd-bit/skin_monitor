"""100 $ на рынке без робота: акции 1 июня – 14 июля; крипта август–октябрь (каждый третий день) и страшные сутки."""
import os, sys; src = open("step2/net_final.py").read().replace('open("step2/NETFIN")', 'open("step2/NETFIN_M")'); exec(src.split("VN = list(")[0].split('if FIN.get("метроном")')[0]); T = [t for t in T if t[0] != "доля метронома"]; exec("def acct("+src.split("def acct(")[1].split("\nfor nm in")[0])
def rep(lab, L, D, mult=1):
    for u in (10., 25., 50.):
        s, n = acct(L, u, days=D)
        if n: o = len(s); r = np.random.default_rng(1); w = np.array([r.choice(s, 30).sum() for _ in range(4000)]); print(f"{lab}, заявка {u:.0f} $: дней {o}, сделок {n/o:.0f}/день, {s.mean():+.3f} $/день, дней+ {(s > 0).mean():.0%}, худший день {s.min():+.2f} $ | месяц из 30 таких дней: середина {np.median(w):+.1f} $, плохой (1 из 20) {np.quantile(w, .05):+.1f} $, хороший {np.quantile(w, .95):+.1f} $", flush=True)
ALL = sorted({k[1] for k in TRD}); BD = {t[2] for t in T if t[5]}
for nm in ("главный", "прогноз", "без погоды", "в очередь", "меня перебивают"):
    d = [x for x in ALL if "2026-06-01" <= day(x) <= "2026-07-14"]; L = [t for t in T if t[0] == nm and TRD[(t[1], t[2])][0] == 1 and t[2] in d]; L and rep("акции до робота, "+nm, L, sorted({x[1] for x in TRD if TRD[x][0] == 1 and x[1] in d}))
    L = [t for t in T if t[0] == nm and TRD[(t[1], t[2])][0] == 0 and not t[5]]; L and rep("крипта авг–окт, "+nm, L, sorted({t[2] for t in L})); L = [t for t in T if t[0] == nm and t[5]]; L and rep("страшные сутки, "+nm, L, sorted(BD))
