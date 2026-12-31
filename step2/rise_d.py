from rise_a import *
O=json.load(gzip.open("step2/out/q15/ev.json.gz")); print(len(O), min(o["t"] for o in O), "позже 1.12:", sum(o["t"]>=1796083200 for o in O))
for o in O: o["h"]=o["t"]//3600; o["R24"]=o["R"]; o["M24"]=o["M"]; o["off"]=o["t"]%3600//60; o["c4"]=o["c"]
def dq(L):
    s={};r=[]
    for e in sorted(L,key=lambda e:e["t"]):
        if e["t"]-s.get(e["c"],-1e9)>=86400: s[e["c"]]=e["t"]; r.append(e)
    return r
LG=math.log
def q(lo,hi,L,off=None,buy=-1,f=None): return dq([e for e in O if e["L"]==L and LG(1+lo)<=e["r1"]<LG(1+hi) and (e["b"]<=0 if buy<0 else e["b"]>0) and (off is None or e["off"] in off) and (f is None or f(e))])
for L in("5","1"):
    print("\nслой",L)
    for off in((0,),(15,),(30,),(45,)):
        for lo,hi in((.06,.09),(.09,9)): print("  :%02d  %g+"%(off[0],lo*100),st(q(lo,hi,L,off)))
    # новые случаи: старое правило не видело (±24 ч)
    old=collections.defaultdict(list); [old[e["c"]].append(e["t"]) for e in O if e["off"]==0 and e["L"]==L and e["b"]<=0 and e["r1"]>=LG(1.09)]
    nw=lambda e:all(abs(e["t"]-t)>86400 for t in old[e["c"]])
    for lo,hi in((.06,.09),(.09,9),(.09,.15),(.15,9)): print("  НОВЫЕ :15 :30 :45 %g+"%(lo*100),st(q(lo,hi,L,(15,30,45),f=nw)))
    print("  НОВЫЕ с покупателями +9",st(q(.09,9,L,(15,30,45),1,f=lambda e:True)))
    print("  первая четверть часа, где сработало (все четыре сдвига), +9:",st(q(.09,9,L)))
    for a,b in((2020,2022),(2023,2024),(2025,2025),(2026,2026)): print("   ",a,b,"новые",st(q(.09,9,L,(15,30,45),f=lambda e:nw(e) and a<=time.gmtime(e["t"]).tm_year<=b)))
print("\nпо доле покупок, +9, слой 5, все сдвиги")
for a,b in((-.5,-.05),(-.05,-.03),(-.03,-.02),(-.02,-.01),(-.01,0),(0,.01),(.01,.02),(.02,.03),(.03,.05),(.05,.5)): print("  %g…%g"%(50+a*100,50+b*100),st(dq([e for e in O if e["L"]=="5" and e["r1"]>=LG(1.09) and a<e["b"]<=b])))
print("\nдекабрь, все сдвиги, до 30.12:"); 
for L in("5","1"): 
    Z=q(.09,9,L,f=lambda e:e["t"]>=1796083200); print(L,st(Z)); print("   ",[(e["c"],time.strftime("%d.%m %H:%M",time.gmtime(e["t"])),round(-100*e["R24"],1)) for e in Z])
print("\n=== ПРОВЕРКА ПО ЗАПИСИ: А+Б+В(новые) ===")
W=json.load(gzip.open("step2/out/rev_new/ev.json.gz")); 
A_=q(.09,9,"5",(0,),f=lambda e:e["t"]>=1796083200); B_=q(.09,9,"1",(0,),f=lambda e:e["t"]<1796083200); V_=[e for e in q(.09,9,"5",(15,30,45),f=lambda e:True) ]
old=collections.defaultdict(list); [old[e["c"]].append(e["t"]) for e in O if e["off"]==0 and e["L"]=="5" and e["b"]<=0 and e["r1"]>=LG(1.09)]
V_=q(.09,9,"5",(15,30,45),f=lambda e:all(abs(e["t"]-t)>86400 for t in old[e["c"]]))
print("А",st(A_)); print("Б",st(B_)); print("В",st(V_)); print("вместе",st(A_+B_+V_)); print("А+Б+В и мелкие со сдвигом (не по записи)",st(A_+B_+V_+[e for e in q(.09,9,"1",(15,30,45))]))
# лестница по доле покупок, наклон
Z=dq([e for e in O if e["L"]=="5" and e["r1"]>=LG(1.09)]); b=np.clip([e["b"] for e in Z],-.05,.05); y=np.array([-e["R24"]-.004 for e in Z]); yc=np.clip(y,-1,1); 
for lab,Y in(("сырой",y),("обрезан ±100%",yc)):
    bc=b-b.mean(); B0=(bc*(Y-Y.mean())).sum()/(bc**2).sum(); u=(Y-Y.mean()-B0*bc)*bc; D=collections.defaultdict(float)
    for a,g in zip(u,[e["t"]//86400 for e in Z]): D[g]+=a
    print("наклон по доле покупок,",lab,"на 1 п.п. покупок %+.2f%% (t %.1f), случаев %d"%(B0,B0/(math.sqrt(sum(v*v for v in D.values()))/(bc**2).sum()),len(Z)))
for lo,hi in((.06,.09),(.09,.15),(.15,9),(.09,9)): print("все сдвиги, первое срабатывание, %g+"%(100*lo),st(q(lo,hi,"5"))); print("    2025–26",st(q(lo,hi,"5",f=lambda e:e["t"]>=1735689600))); print("    авг–дек 26",st(q(lo,hi,"5",f=lambda e:e["t"]>=1785542400)))
print("катастрофы ≤ −100%, все сдвиги, без покупателей +6, слой 5 и 1")
s=set()
for e in sorted([e for e in O if e["b"]<=0 and e["R24"]>=.996],key=lambda e:-e["R24"]):
    k=(e["c"],e["t"]//86400)
    if k in s: continue
    s.add(k); print("  ",e["c"],time.strftime("%Y-%m-%d %H:%M",time.gmtime(e["t"])),"слой",e["L"],"час %+.0f%%"%(100*math.expm1(e["r1"])),"покупок %.1f"%(50+100*e["b"]),"итог %+.0f%%"%(-100*e["R24"]-.4))
