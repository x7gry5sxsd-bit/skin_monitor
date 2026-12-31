import json,gzip,math,time,collections,numpy as np,sys
sys.path.insert(0,"step2")
def ct(x,g):
    x=np.asarray(x,float);d=collections.defaultdict(float);m=x.mean();k=len(set(g))
    if k<4: return float("nan")
    for a,b in zip(x-m,g): d[b]+=a
    return m/(math.sqrt(sum(v*v for v in d.values())*k/(k-1))/len(x))
E=[]
for a in("20","22","old","new"): E+=json.load(gzip.open(f"step2/out/rev_{a}/ev.json.gz"))
DEC=time.mktime((2026,12,1,0,0,0,0,0,0))//3600; DEC=1796083200//3600
for e in E: g=time.gmtime(e["h"]*3600); e["y"]=g.tm_year; e["ym"]=time.strftime("%y-%m",g); e["dec"]=e["h"]>=DEC
def dd(L):
    s={};o=[]
    for e in sorted(L,key=lambda e:e["h"]):
        if e["h"]-s.get(e["c"],-99)>=24: s[e["c"]]=e["h"]; o.append(e)
    return o
def sel(lo,hi=99,buy=-1,L="5",f=None,sg=1): return dd([e for e in E if e["L"]==L and e["b"] is not None and e["R24"] is not None and sg*e["r1"]>=math.log(1+lo) and sg*e["r1"]<math.log(1+hi) and (e["b"]<=0 if buy<0 else e["b"]>0) and (f is None or f(e))])
def st(Z,s=-1):
    if len(Z)<8: return "n %d мало"%len(Z)
    r=np.array([s*e["R24"]-.004 for e in Z]); h=np.array([s*(e["R24"]-(e["M24"] or 0)) for e in Z])-.008; g=[e["h"]//24 for e in Z]; q=np.sort(r); k=max(1,len(r)//100)
    return "n %4d | в долларах %+.2f (t %.1f) | с защитой %+.2f (t %.1f) | медиана %+.1f | без 1%% краёв %+.2f | верно %.0f%% | ≤−40%%: %d, ≤−100%%: %d, худший %+.0f%% | вынос ≥40%%: %.0f%%"%(len(r),100*r.mean(),ct(r,g),100*h.mean(),ct(h,g),100*np.median(r),100*q[k:-k].mean(),100*(r>-.004).mean(),(r<=-.4).sum(),(r<=-1).sum(),100*r.min(),100*np.mean([(e["mx"] or 0)>=.4 for e in Z]))
if __name__=="__main__":
    old=lambda e:not e["dec"]
    print("ДО декабря, оборот от 5 млн")
    for lo,hi in((.03,.04),(.04,.05),(.05,.06),(.06,.07),(.07,.08),(.08,.09),(.09,.10),(.10,.12),(.12,.15),(.15,.20),(.20,.30),(.30,9)):
        for b in(-1,1): print("%2.0f–%2.0f%% %s"%(lo*100,hi*100,"без " if b<0 else "с   "),st(sel(lo,hi,b,f=old)))
    print("\nПРОВЕРКА: декабрь"); 
    for lo,hi in((.06,.09),(.09,.15),(.15,9),(.09,9)): print(lo,"без",st(sel(lo,hi,f=lambda e:e["dec"]))); print(lo,"с  ",st(sel(lo,hi,1,f=lambda e:e["dec"])))
    print("\nПРОВЕРКА: оборот 1–5 млн")
    for lo,hi in((.06,.09),(.09,.15),(.15,9),(.09,9)): print(lo,"без",st(sel(lo,hi,L="1"))); print(lo,"с  ",st(sel(lo,hi,1,L="1")))
    for n,f in(("2020–22",lambda e:e["y"]<=2022),("2023–25",lambda e:2023<=e["y"]<=2025),("2026",lambda e:e["y"]==2026)): print("  мелкие +9 без",n,st(sel(.09,9,L="1",f=f)))
