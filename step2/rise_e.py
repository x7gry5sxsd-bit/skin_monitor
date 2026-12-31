from rise_a import *
rng=np.random.default_rng(11); LG=math.log
# 1. способы пережить вынос, на дорогах цены (час в час), 2023–28.12.2026, оба слоя
Z=[e for e in sel(.09,f=lambda e:"C" in e and len(e["C"])>=25)]+[e for e in sel(.09,L="1",f=lambda e:"C" in e and len(e["C"])>=25)]
def g(a,k): v=a[k] if k<len(a) else None; return v
def P(e,k): return (g(e["P"],k) or 0)
def meth(e):
    C,H=e["C"],e["H"]; o={}; c24=C[24]; 
    if c24 is None: return None
    F=P(e,24); b=-(c24-F)-.004; o["как есть"]=b; o["половинная ставка"]=b/2
    hit=next((k for k in range(1,25) if (H[k] or -1)>=.25),None); o["половина сразу, половина после +25%"]=.5*b+(.5*(1.25-(1+c24))/1.25-.002 if hit else 0)
    o["вход через 4 ч"]=(-((1+(g(C,28) if g(C,28) is not None else c24))/(1+C[4])-1)+P(e,28)-P(e,4)-.004) if C[4] is not None else None
    k=next((k for k in range(1,13) if C[k] is not None and C[k-1] is not None and C[k]<C[k-1]),None); j=k+24 if k else None
    o["вход после первого часа вниз"]=(-((1+(g(C,j) if g(C,j) is not None else c24))/(1+C[k])-1)-.004) if k else 0.0
    o["половину закрыть через 6 ч"]=.5*b+.5*(-(C[6]-P(e,6))-.004); 
    for w in(.4,.6): s=any((H[k] or -1)>=w for k in range(1,25)); o["стоп %d%%"%(100*w)]=-(w+.02)-.004 if s else b
    a=0.;r=0.;k=1;ent=0.;pos=True
    while k<=24:
        if pos and (H[k] or -1)>=(1+ent)*1.25-1: r+=-.27-.004; pos=False; back=k+4
        elif not pos and k>=back and k<20 and C[k] is not None: pos=True; ent=C[k]
        k+=1
    if pos: r+=-((1+c24)/(1+ent)-1)-.004
    o["стоп 25% и вернуться через 4 ч"]=r; o["с защитой средним рынком"]=b+(e["M24"] or 0)-.004; o["с защитой BTC+ETH"]=b+(e["be"] or 0)-.004; o["выйти, если через 4 ч цена выше входа"]=(-(C[4]-P(e,4))-.004) if C[4] and C[4]>0 else b
    return o
M=[(e,meth(e)) for e in Z]; M=[x for x in M if x[1]]; print("случаев",len(M),"(оба слоя оборота, час в час)")
def path(r,f,wk):                                                         # рост счёта за год, худшая двадцатая
    D=collections.defaultdict(list); [D[w].append(x) for w,x in zip(wk,r)]; k=list(D); G=np.array([np.prod([max(1+f*x,.001) for x in D[w]]) for w in k]); n=min(52,len(k)); s=np.log(G)[rng.integers(0,len(k),(4000,n))].sum(1); return np.exp(np.median(s)),np.exp(np.quantile(s,.05))
for n in M[0][1]:
    r=np.array([m[n] if m[n] is not None else 0. for _,m in M]); gg=[e["h"]//24 for e,_ in M]; f=.1 if n!="половинная ставка" else .1; a,b=path(r,.1,[e["h"]//168 for e,_ in M]); print("  %-40s среднее %+.2f%% (t %.1f) | худший %+.0f%%, один из двадцати хуже %+.0f%% | среднее/разброс %.3f | счёт 100 $ при ставке 10%%: обычно %.0f, худшая двадцатая %.0f"%(n,100*r.mean(),ct(r,gg),100*r.min(),100*np.quantile(r,.05),r.mean()/r.std(),100*a,100*b))
# 2. счёт 100 $
O=json.load(gzip.open("step2/out/q15/ev.json.gz")); B=[]
for off in(0,15,30,45):
    s={};W=collections.defaultdict(list)
    for e in sorted([e for e in O if e["L"]=="5" and e["t"]%3600//60==off and e["b"]<=0 and e["r1"]>=LG(1.09) and e["t"]>=1735689600],key=lambda e:e["t"]):
        if e["t"]-s.get(e["c"],-1e9)>=86400: s[e["c"]]=e["t"]; W[e["t"]//604800].append((e["t"],-e["R"]-.004,max(e["mx"],0)))
    for w in range(1735689600//604800,1798500000//604800+1): B.append(W.get(w,[]))
n=np.array([len(b) for b in B]); s=np.array([sum(x[1] for x in b) for b in B]); print("\nнедель-блоков",len(B),"случаев в год %.0f, среднее %+.2f%%, худший %+.0f%%"%(n.mean()*52.2,100*s.sum()/n.sum(),100*min(x[1] for b in B for x in b)))
def week(b,f):
    q=1.;low=1.;op=[];
    for t,r,mx in b:
        for x in [x for x in op if x[0]<=t]: q+=x[1]*x[2]; op.remove(x); low=min(low,q)
        st_=f*q
        if q<=.02: return 0.,0.
        if sum(x[1] for x in op)+st_<=q+1e-9: op.append((t+90000,st_,r,mx)); low=min(low,q-sum(x[1]*x[3] for x in op[-1:]))
    for x in op: q+=x[1]*x[2]; low=min(low,q)
    return max(q,0.),max(low,0.)
def wt(m):
    lo,hi=-60,60
    for _ in range(80):
        a=(lo+hi)/2; w=np.exp(np.clip(a*s/np.maximum(n,1),-50,50)); w/=w.sum(); lo,hi=(a,hi) if (w*s).sum()/(w*n).sum()<m else (lo,a)
    return w
R={}
for lab,m in(("как 2025–26 (+%.1f%%)"%(100*s.sum()/n.sum()),None),("осторожно: +2,0%",.02),("как закрытая проверка: +1,1%",.011),("честная лотерея: 0",0.)):
    w=np.ones(len(B))/len(B) if m is None else wt(m); print("\n"+lab)
    for f in(.02,.05,.1,.2,.33,.5):
        Y=np.array([week(b,f) for b in B]); k=rng.choice(len(B),(10000,52),p=w); G=np.cumprod(Y[k,0],1); lowp=np.c_[np.ones(10000),G[:,:-1]]*Y[k,1]; end=G[:,-1]; mn=lowp.min(1); end=np.where(mn<=.05,0,end); peak=np.maximum.accumulate(np.c_[np.ones(10000),G],1)[:,:-1]; dd_=(lowp/peak).min(1)
        print("   ставка %2.0f%%: через год обычно %5.0f $, худшая двадцатая %4.0f $, лучшая двадцатая %6.0f $ | в минусе %2.0f%% | терял половину %2.0f%% | счёт обнулён %4.1f%% | самый плохой путь из 10000: %3.0f $ | просадка обычно %.0f%%"%(100*f,100*np.median(end),100*np.quantile(end,.05),100*np.quantile(end,.95),100*(end<1).mean(),100*(mn<.5).mean(),100*(mn<=.05).mean(),100*end.min(),100*(1-np.median(dd_)))); R[f"{lab}|{f}"]=[round(float(v),3) for v in(np.median(end),np.quantile(end,.05),end.min(),(mn<=.05).mean(),(mn<.5).mean())]
print("\nодин случай как DOGE 28.01.2021 (−477…−357%) или AIA 06.11.2025 (−530%): ставка 2% → счёт теряет 11%, 5% → 27%, 10% → 53%, 20% → 106% (обнулён)")
# настоящий порядок: 2025 и 2026, четыре сдвига
for y in(2025,2026):
    print("по-настоящему",y,"100 $ →",{f"{100*f:.0f}%":[round(100*np.prod([week(b,f)[0] for b in B[o*len(B)//4:(o+1)*len(B)//4][(0 if y==2025 else 52):(52 if y==2025 else 200)]])) for o in range(4)] for f in(.02,.05,.1,.2,.33)})
json.dump(R,open("step2/out/rise_acc.json","w"),ensure_ascii=False)
