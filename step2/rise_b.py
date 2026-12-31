from rise_a import *
rng=np.random.default_rng(3); old=lambda e:not e["dec"]
S9=sel(.09,f=old); S6=sel(.06,.09,f=old); S69=sel(.06,f=old); B9=sel(.09,99,1,f=old); B6=sel(.06,99,1,f=old)
x=lambda Z:np.array([-e["R24"]-.004 for e in Z]); d=lambda Z:np.array([e["h"]//24 for e in Z])
def diff(a,b,drop=0):
    A,B=x(a),x(b); ga,gb=d(a),d(b)
    if drop: k=np.argsort(B)[drop:]; B=B[k]; gb=gb[k]
    D=collections.defaultdict(lambda:[0,0]); 
    r=[]; ua=np.unique(np.concatenate([ga,gb]))
    ia={u:np.where(ga==u)[0] for u in ua}; ib={u:np.where(gb==u)[0] for u in ua}
    sa=np.array([[A[ia[u]].sum(),len(ia[u]),B[ib[u]].sum(),len(ib[u])] for u in ua])
    for _ in range(4000): k=rng.integers(0,len(ua),len(ua)); v=sa[k].sum(0); r.append(v[0]/v[1]-v[2]/v[3])
    r=np.array(r); return "разность %+.2f п.п., границы 95%%: %+.2f…%+.2f, доля перетасовок ≤0: %.3f"%(100*(A.mean()-B.mean()),*(100*np.quantile(r,[.025,.975])),(r<=0).mean())
print("+9 против 6–9:",diff(S9,S6)); print("   без одного худшего у 6–9:",diff(S9,S6,1)); print("   без трёх худших:",diff(S9,S6,3)); print("+9 без против с покупателями:",diff(S9,B9)); print("6–9 без против с:",diff(S6,sel(.06,.09,1,f=old)))
print("все от +6% без покупателей",st(S69))
print("\nлиния: итог = a + b·ход часа (от 3% до 50%), без покупателей")
Z=sel(.03,f=old); X=np.clip([math.expm1(e["r1"]) for e in Z],0,.5); y=x(Z); Xc=X-X.mean(); b=(Xc*(y-y.mean())).sum()/(Xc**2).sum(); u=(y-y.mean()-b*Xc)*Xc; D=collections.defaultdict(float)
for a,g in zip(u,d(Z)): D[g]+=a
print("  наклон %.2f (t %.1f), n %d; на 6%% обещает %+.1f, на 9%% %+.1f, на 15%% %+.1f, на 30%% %+.1f"%(b,b/(math.sqrt(sum(v*v for v in D.values()))/(Xc**2).sum()),len(Z),*(100*(y.mean()+b*(q-X.mean())) for q in(.06,.09,.15,.3))))
print("\nчестная лотерея той же формы")
P=x(sel(.06,f=old)); P2=x(B6); pool=np.concatenate([P,P2]); 
def tilt(v):
    lo,hi=-30,30
    for _ in range(80):
        a=(lo+hi)/2; w=np.exp(a*v); w/=w.sum(); lo,hi=(a,hi) if (w*v).sum()<0 else (lo,a)
    return w
def lot(v,w,Zs,N=10000):
    c=collections.Counter(d(Zs)); m=np.array(list(c.values())); n=m.sum(); r=np.array([rng.choice(v,n,p=w).mean() for _ in range(N)]); return r
w=tilt(pool); r=lot(pool,w,S9); m=x(S9).mean(); print("  среднее находки %+.2f; лотерея: 95%% ниже %+.2f, 99%% ниже %+.2f, лучшая из 10000 %+.2f; находка лучше %.2f%%"%(100*m,*(100*np.quantile(r,[.95,.99])),100*r.max(),100*(r<m).mean()))
# группировка: связь случаев одних суток
D=collections.defaultdict(list); [D[e["h"]//24].append(-e["R24"]-.004) for e in sel(.06,f=old)+B6]; blocks=[np.array(v) for v in D.values()]; mb=np.array([v.mean() for v in blocks]); sz=np.array([len(v) for v in blocks])
lo,hi=-30,30
for _ in range(80):
    a=(lo+hi)/2; ww=np.exp(a*mb); ww/=ww.sum(); mm=(ww*mb*sz).sum()/(ww*sz).sum(); lo,hi=(a,hi) if mm<0 else (lo,a)
r=[]
for _ in range(10000):
    k=rng.choice(len(blocks),len(set(d(S9))),p=ww); r.append(sum(blocks[j].sum() for j in k)/sz[k].sum())
r=np.array(r); print("  сутками: 95%% ниже %+.2f, 99%% ниже %+.2f; находка лучше %.2f%%"%(*(100*np.quantile(r,[.95,.99])),100*(r<m).mean()))
L=np.sort(-pool)[::-1]; k=int(.05*len(L)); al=1/np.mean(np.log(L[:k]/L[k])); print("  хвост убытков: показатель Хилла %.2f (худшие 5%%, от −%.0f%%)"%(al,100*L[k]))
for nm,Zz in(("+9 без",S9),("6–9 без",S6),("+9 с",B9)):
    v=-x(Zz); u=.3; t=v[v>u]; al=1/np.mean(np.log(t/u)) if len(t)>3 else float('nan'); body=v[v<=u].mean()*(1-len(t)/len(v)); cap=10.; tm=u*al/(al-1)*(1-(u/cap)**(al-1)) if al>1.01 else float('nan'); print("  %s: убытков хуже −30%%: %.1f%% (%d), показатель %.2f; среднее с продлённым хвостом до −1000%%: %+.2f (по факту %+.2f)"%(nm,100*len(t)/len(v),len(t),al,-100*(body+len(t)/len(v)*tm),-100*v.mean()))
s=x(S9).sum(); print("  запас: сумма %.1f ставок; катастроф −130%% до нуля: %.0f, −357%%: %.1f, −460%%: %.1f; сейчас случаев %d"%(s,s/1.3,s/3.57,s/4.6,len(S9)))
print("\nпо обороту монеты, +9 без покупателей (все времена, с декабрём)")
for a,b in((1,2),(2,3.5),(3.5,5),(5,7),(7,10),(10,20),(20,50),(50,150),(150,1e6)):
    Lx="1" if b<=5 else "5"; print("  %g–%g млн"%(a,b),st(sel(.09,L=Lx,f=lambda e:a*1e6<=e["q"]<b*1e6)))
print("то же с покупателями")
for a,b in((1,2),(2,5),(5,10),(10,20),(20,50),(50,1e6)):
    Lx="1" if b<=5 else "5"; print("  %g–%g млн"%(a,b),st(sel(.09,99,1,L=Lx,f=lambda e:a*1e6<=e["q"]<b*1e6)))
print("\nВСЕ убытки ≤ −40% в долларах")
for lab,Lx,bb in(("без покупателей, от 5 млн","5",-1),("без покупателей, 1–5 млн","1",-1)):
    print(lab)
    for e in sorted([e for e in sel(.06,L=Lx,buy=bb) if e["R24"]+.004>=.4],key=lambda e:-e["R24"]): print("  %-10s %s ход часа %+.0f%% покупок %.1f%% итог %+.0f%% оборот %.0f млн возраст %.0f д, 7 сут %+.0f%%, ОИ 24ч %+.0f%%, размах %.0f%%"%(e["c"],time.strftime("%Y-%m-%d %H:00",time.gmtime(e["h"]*3600)),100*math.expm1(e["r1"]),100*(e["b"]+.5),-100*e["R24"]-.4,e["q"]/1e6,e["age"],100*math.expm1(e["д168"] or 0),100*math.expm1(e["o24"] or 0),100*e["s7"]))
