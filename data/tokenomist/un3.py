import json, statistics as st
from scipy import stats as sps
rows=json.load(open("tok/un_rows.json"))
out=[]; ntest=0
for gname,gk in (("фонды+команда","size_ft"),("экосистема","size_eco"),("все получатели","size_all")):
    for sname,lo,hi in (("<50%",0,0.5),("50–200%",0.5,2),(">200%",2,1e18),("≥100%",1,1e18)):
        sel=[r for r in rows if lo<=r[gk]<hi]
        for w in ("-3д→0","-1д→0","+1ч→+24ч","+1ч→+72ч","-3д→+24ч"):
            x=sorted([(r["t"],r["W"][w]) for r in sel if w in r["W"]]); n=len(x)
            if n<20: continue
            ntest+=1; a=[v for t,v in x[:n//2]]; b=[v for t,v in x[n//2:]]; al=[v for t,v in x]
            t_=st.mean(al)/(st.stdev(al)/n**.5); p=2*(1-sps.t.cdf(abs(t_),n-1))
            out.append((p,gname,sname,w,n,st.mean(a)*100,st.mean(b)*100,st.mean(al)*100,t_))
out.sort()
print("проверок:",ntest)
for p,g,s,w,n,a,b,al,t in out[:12]:
    print(f"  {g} {s} {w}: n={n}, подбор {a:+.2f}% / проверка {b:+.2f}%, всё {al:+.2f}% (t={t:+.2f}, p={p:.4f}){' ✅ p<0,001' if p<0.001 and a>0 and b>0 else ''}")
json.dump(out,open("tok/un_grid.json","w"))
