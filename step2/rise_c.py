from rise_a import *
F=dict(ход_часа=lambda e:e["r1"],доля_покупок=lambda e:e["b"],рывок4=lambda e:e["z"],размах=lambda e:e["s7"],оборот_часа=lambda e:math.log(max(e["vh"],.01)),оборот_монеты=lambda e:math.log(e["q"]),ОИ_1ч=lambda e:e["o1"],ОИ_4ч=lambda e:e["o4"],ОИ_24ч=lambda e:e["o24"],новые=lambda e:e["нов"],заперты_шорты=lambda e:e["зш"],боль_шортов=lambda e:e["бш"],фандинг24=lambda e:e["f"],премия=lambda e:e["пр"],толпа=lambda e:e["тол"],рост24=lambda e:e["д24"],рост72=lambda e:e["д72"],рост168=lambda e:e["д168"],возраст=lambda e:math.log(e["age"]),рынок24=lambda e:e["m24"],который_взлёт=lambda e:e["k7"],час_суток=lambda e:e["h"]%24,хвост_свечи=lambda e:e["хв"],покупки_до=lambda e:e["b1"])
def auc(v,y):
    k=np.isfinite(v); v,y=v[k],y[k]
    if y.sum()<5 or (1-y).sum()<5: return float("nan"),0
    o=np.argsort(v,kind="stable"); r=np.empty(len(v)); sv=v[o]; i=0
    while i<len(v):
        j=i
        while j<len(v) and sv[j]==sv[i]: j+=1
        r[o[i:j]]=(i+j-1)/2+1; i=j
    n1=y.sum(); n0=len(y)-n1; a=(r[y==1].sum()-n1*(n1+1)/2)/(n1*n0); se=math.sqrt((n1+n0+1)/(12*n1*n0)); return a,(a-.5)/se
def X(Z): return np.array([[f(e) if f(e) is not None else np.nan for f in F.values()] for e in Z],float)
A=sel(.06,f=lambda e:True); B=sel(.06,L="1"); C=sel(.06,99,1); y1=lambda Z:np.array([int(e["R24"]>=.4) for e in Z]); y2=lambda Z:np.array([int((e["mx"] or 0)>=.4) for e in Z])
S=[e for e in A if 2023<=e["y"]<=2025]; T=[e for e in A if not 2023<=e["y"]<=2025]
print("катастроф ≥40%%: основной слой %d из %d, мелкие %d из %d, с покупателями %d из %d"%(y1(A).sum(),len(A),y1(B).sum(),len(B),y1(C).sum(),len(C))); print("%-16s %s"%("признак","AUC «вынос ≥40%»: поиск 23–25 | 26 и 20–22 | мелкие (закрытый слой) | с покупателями"))
for j,n in enumerate(F): print("%-16s"%n," | ".join("%.2f (%.1f)"%auc(X(Z)[:,j],y2(Z)) for Z in(S,T,B,C)))
# логистика по рангам поиска
def rk(M,ref): 
    o=np.zeros_like(M)
    for j in range(M.shape[1]):
        r=np.sort(ref[:,j][np.isfinite(ref[:,j])]); v=np.searchsorted(r,M[:,j])/max(len(r),1)-.5; o[:,j]=np.where(np.isfinite(M[:,j]),v,0)
    return o
def fit(M,y,l=3.):
    M1=np.c_[np.ones(len(M)),M]; w=np.zeros(M1.shape[1])
    for _ in range(50):
        p=1/(1+np.exp(-M1@w)); H=(M1*(p*(1-p))[:,None]).T@M1+l*np.diag([0]+[1]*(M1.shape[1]-1)); w+=np.linalg.solve(H,M1.T@(y-p)-l*np.r_[0,w[1:]])
    return w
def pr(w,M): return np.c_[np.ones(len(M)),M]@w
for nm,Tr,yy in(("свои",S,y2),("свои+с покупателями",S+[e for e in C if 2023<=e["y"]<=2025],y2)):
    ref=X(Tr); w=fit(rk(ref,ref),yy(Tr)); print("\nвместе, учу на:",nm)
    for lab,Z in(("поиск",S),("26 и 20–22",T),("мелкие",B),("только +9, 26 и 20–22",[e for e in T if e["r1"]>=math.log(1.09)])):
        p=pr(w,rk(X(Z),ref)); a,t=auc(p,yy(Z)); r=np.array([-e["R24"]-.004 for e in Z]); q=np.quantile(p,.8); print("  %-24s AUC %.2f (t %.1f) | все %+.2f%% | без худшей пятой %+.2f%% | худшая пятая %+.2f%%, выносов в ней %.0f%% против %.0f%%"%(lab,a,t,100*r.mean(),100*r[p<q].mean(),100*r[p>=q].mean(),100*yy(Z)[p>=q].mean(),100*yy(Z)[p<q].mean()))
# затухание
print("\nЗАТУХАНИЕ, +9 без покупателей"); S9=sel(.09)
for lab,f in(("2020–22",lambda e:e["y"]<=2022),("2023–24",lambda e:2023<=e["y"]<=2024),("2025",lambda e:e["y"]==2025),("янв–июл 26",lambda e:"26-01"<=e["ym"]<="26-07"),("авг–ноя 26",lambda e:"26-08"<=e["ym"]<="26-11"),("дек 26",lambda e:e["ym"]=="26-12")):
    Z=[e for e in S9 if f(e)]; g=[e["h"]//24 for e in Z]; m=lambda k:np.array([-(e[k] if e[k] is not None else np.nan) for e in Z]); r=m("R24"); print("  %-11s n %3d | 1 ч %+.2f | 4 ч %+.2f | 24 ч %+.2f (t %.1f) медиана %+.1f верно %.0f%% | 48 ч %+.2f | 72 ч %+.2f | вынос %.0f%% | размах монет %.0f%% | рынок 24ч после %+.2f"%(lab,len(Z),100*np.nanmean(m("R1")),100*np.nanmean(m("R4")),100*r.mean(),ct(r,g),100*np.median(r),100*(r>0).mean(),100*np.nanmean(m("R48")),100*np.nanmean(m("R72")),100*np.mean([(e["mx"] or 0)>=.4 for e in Z]),100*np.median([e["s7"] for e in Z]),100*np.nanmean([e["M24"] if e["M24"] is not None else np.nan for e in Z])))
rng=np.random.default_rng(5); D=collections.defaultdict(list); [D[e["h"]//24].append(-e["R24"]-.004) for e in S9 if e["ym"]>="25-01" and not e["dec"]]; k=list(D); n4=np.mean([v for q in k if "26-08"<=time.strftime("%y-%m",time.gmtime(q*86400))<="26-11" for v in D[q]]); L=[]
days=[np.array(D[q]) for q in k]; ls=sum(1 for q in k if "26-08"<=time.strftime("%y-%m",time.gmtime(q*86400))<="26-11")
for _ in range(5000):
    o=rng.permutation(len(days)); s=np.array([days[j].sum() for j in o]); c=np.array([len(days[j]) for j in o]); cs,cc=np.r_[0,np.cumsum(s)],np.r_[0,np.cumsum(c)]; m=(cs[ls:]-cs[:-ls])/(cc[ls:]-cc[:-ls]); L.append((m[-1],m[::7].min()))
L=np.array(L); print("  авг–ноя 26: %+.2f; случайно последний такой отрезок хуже в %.1f%% перестановок, хотя бы один такой отрезок за 2025–26 — в %.0f%%"%(100*n4,100*(L[:,0]<=n4).mean(),100*(L[:,1]<=n4).mean()))
print("  с покупателями, авг–ноя:",st(sel(.09,99,1,f=lambda e:"26-08"<=e["ym"]<="26-11"))); print("  мелкие без, авг–ноя:",st(sel(.09,L="1",f=lambda e:"26-08"<=e["ym"]<="26-11"))); print("  мелкие без, до августа 26:",st(sel(.09,L="1",f=lambda e:e["ym"]<"26-08")))
# честное ожидание: гладкая поверхность
Z=[e for e in E if e["b"] is not None and e["R24"] is not None and e["r1"]>=math.log(1.05) and not e["dec"]]; Z=dd(Z)
def G(Z): r=np.array([min(math.expm1(e["r1"]),.4) for e in Z]); q=np.log(np.array([e["q"] for e in Z])/5e6); q=np.clip(q,-1.6,3.4); b=np.clip(np.array([e["b"] for e in Z]),-.06,.06)/.02; return np.c_[np.ones(len(Z)),r,b,b*r*5,np.minimum(q,1.),np.minimum(q,1)*b]
y=np.array([-e["R24"]-.004 for e in Z]); M=G(Z); w=np.linalg.solve(M.T@M+np.eye(6)*1.,M.T@y); 
for lab,Q in(("вся находка +9",sel(.09,f=lambda e:not e["dec"])),("9–15",sel(.09,.15,f=lambda e:not e["dec"])),("от 15",sel(.15,f=lambda e:not e["dec"])),("6–9",sel(.06,.09)),("мелкие +9",sel(.09,L="1"))): print("гладкая поверхность обещает",lab,"%+.2f%%"%(100*(G(Q)@w).mean()),"факт %+.2f%%"%(100*np.mean([-e["R24"]-.004 for e in Q])))
