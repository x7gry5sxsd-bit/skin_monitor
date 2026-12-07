"""Проверка сценарного движка на истории (правило 07.12 до расчёта). Gate 1 ч, 15.01–25.11.2026.
Выборка: 6000 случайных пар (монета, день) — прогноз в 00:00 UTC по 720 прошлым часам; оборот 24 ч ≥ $300 тыс.
Исходы за 24 ч от открытия часа прогноза: рост > 2% / падение < −2% / боковик; |r| ≥ 5%; лонг тейк 5%/стоп 3% — что раньше.
База: климатология той же монеты по прошлым 720 часам (скользящие 24-часовые окна). Варианты движка: raw / ewma —
выбор на первой половине по времени, итог на второй. 400 путей на прогноз."""
import sys,math,random,pickle,statistics as st
sys.path.insert(0,"/home/claude/skin_monitor"); import xscen
D=pickle.load(open("/home/claude/research/g1h.pkl","rb"))
random.seed(7); T0,T1=1768435200,1795564800
pairs=[]
coins=[c for c in D if len(D[c])>1200]
while len(pairs)<16000:
    c=random.choice(coins); a=D[c]; t=random.randrange(T0,T1)//86400*86400
    pairs.append((t,c))
pairs.sort()
def realized(a,i):
    o=a[i,1]; hit=None
    for j in range(i,i+24):
        if a[j,3]<=o*0.97: hit=0; break
        if a[j,2]>=o*1.05: hit=1; break
    r=a[i+24,1]/o-1
    if hit is None: hit=0 if r<=0 else 0.5   # ни тейк, ни стоп: считаю «тейк не первым» (0); для Брайера берём бинарно
    return r,hit
rows=[]
for t,c in pairs:
    a=D[c]; idx=dict((int(x),k) for k,x in enumerate(a[:,0])) if False else None
    i=int(((a[:,0]>=t)).argmax())
    if a[i,0]!=t or i<730 or i+25>=len(a) or a[i-24:i,5].sum()<3e5: continue
    seg=a[i-720:i]; seg=seg[seg[:,5]>0]
    B=xscen.demean(xscen.bars(seg[:,1],seg[:,2],seg[:,3],seg[:,4]))
    if len(B)<600: continue
    cl=seg[:,4]; w=[cl[k+24]/cl[k]-1 for k in range(0,len(cl)-24)]
    clim={"up":sum(x>0.02 for x in w)/len(w),"dn":sum(x<-0.02 for x in w)/len(w),"big":sum(abs(x)>=0.05 for x in w)/len(w)}
    # климатология тейка первым: по прошлым свечам с теми же правилами
    tp=[]
    for k in range(0,len(seg)-24,6):
        o=seg[k,1];h=0
        for j in range(k,k+24):
            if seg[j,3]<=o*0.97: break
            if seg[j,2]>=o*1.05: h=1;break
        tp.append(h)
    clim["tp"]=sum(tp)/len(tp)
    r,hit=realized(a,i)
    out={"t":t,"c":c,"r":r,"tp":1 if hit==1 else 0,"clim":clim}
    for v in ("raw","ewma"):
        sc=1.0 if v=="raw" else xscen.vol_scale(B)
        e,tc=xscen.simulate(B,400,24,sc,0,{"L":(0.05,0.03,1)},seed=t%1000)
        s=xscen.summarize(e,0.02); ts=xscen.trade_stats(tc["L"],0.05,0.03,0)
        out[v]={"up":s["up"],"dn":s["down"],"big":s["p_up5"]+s["p_dn5"],"tp":ts["p_tp"]}
    rows.append(out)
pickle.dump(rows,open("/home/claude/research/nw/sc_val.pkl","wb"))
print("прогнозов",len(rows))
def brier3(p_up,p_dn,r):
    y=(1 if r>0.02 else 0, 1 if r<-0.02 else 0); ys=1-y[0]-y[1]; ps=1-p_up-p_dn
    return (p_up-y[0])**2+(p_dn-y[1])**2+(ps-ys)**2
def ll(p,y): p=min(max(p,1e-3),1-1e-3); return -(y*math.log(p)+(1-y)*math.log(1-p))
h=len(rows)//2
for name,part in (("подбор (1-я половина)",rows[:h]),("проверка (2-я половина)",rows[h:])):
    print("==",name,len(part))
    for v in ("raw","ewma"):
        b3=st.mean(brier3(x[v]["up"],x[v]["dn"],x["r"]) for x in part); c3=st.mean(brier3(x["clim"]["up"],x["clim"]["dn"],x["r"]) for x in part)
        bb=st.mean((x[v]["big"]-(abs(x["r"])>=0.05))**2 for x in part); cb=st.mean((x["clim"]["big"]-(abs(x["r"])>=0.05))**2 for x in part)
        bt=st.mean((x[v]["tp"]-x["tp"])**2 for x in part); ct=st.mean((x["clim"]["tp"]-x["tp"])**2 for x in part)
        lb=st.mean(ll(x[v]["big"],abs(x["r"])>=0.05) for x in part); lc=st.mean(ll(x["clim"]["big"],abs(x["r"])>=0.05) for x in part)
        print(f"  {v}: направление (3 исхода) Брайер {b3:.4f} против климатологии {c3:.4f} → навык {1-b3/c3:+.3f} | движение ≥5%: Брайер {bb:.4f} против {cb:.4f} → {1-bb/cb:+.3f}, logloss {lb:.4f} против {lc:.4f} | тейк первым: {bt:.4f} против {ct:.4f} → {1-bt/ct:+.3f}")
part=rows[h:]
print("калибровка «движение ≥5%» (ewma, проверка):")
for lo in (0,0.1,0.2,0.3,0.4,0.5,0.6,0.7):
    g=[x for x in part if lo<=x["ewma"]["big"]<lo+0.1]
    if len(g)>=30: print(f"  {lo:.1f}–{lo+0.1:.1f}: n={len(g)} ждали {st.mean(x['ewma']['big'] for x in g)*100:.0f}% сбылось {st.mean(float(abs(x['r'])>=0.05) for x in g)*100:.0f}%")
up=[x for x in part if x["ewma"]["up"]>x["ewma"]["dn"]+0.05]; dn=[x for x in part if x["ewma"]["dn"]>x["ewma"]["up"]+0.05]
print(f"направление по асимметрии движка: «вверх» n={len(up)} рост в {st.mean(float(x['r']>0) for x in up)*100 if up else 0:.0f}%; «вниз» n={len(dn)} падение в {st.mean(float(x['r']<0) for x in dn)*100 if dn else 0:.0f}%; всего рост в {st.mean(float(x['r']>0) for x in part)*100:.0f}%")

# E2 (зарегистрировано 07.12 после первого прогона): смесь движок·w + климатология·(1−w); w выбирается на подборе, итог на проверке
def mix(x,w,k): return w*x["ewma"][k]+(1-w)*x["clim"][k]
fit,test=rows[:h],rows[h:]
for k,ylab in (("big",lambda x:float(abs(x["r"])>=0.05)),("tp",lambda x:float(x["tp"]))):
    best=min((st.mean((mix(x,w,k)-ylab(x))**2 for x in fit),w) for w in (0,0.25,0.5,0.75,1))[1]
    b=st.mean((mix(x,best,k)-ylab(x))**2 for x in test); c=st.mean((x["clim"][k]-ylab(x))**2 for x in test)
    l1=st.mean(ll(mix(x,best,k),ylab(x)) for x in test); l0=st.mean(ll(x["clim"][k],ylab(x)) for x in test)
    print(f"E2 {k}: w={best} → проверка Брайер {b:.4f} против климатологии {c:.4f} (навык {1-b/c:+.3f}), logloss {l1:.4f} против {l0:.4f}")
best=min((st.mean(brier3(mix(x,w,"up"),mix(x,w,"dn"),x["r"]) for x in fit),w) for w in (0,0.25,0.5,0.75,1))[1]
b=st.mean(brier3(mix(x,best,"up"),mix(x,best,"dn"),x["r"]) for x in test); c=st.mean(brier3(x["clim"]["up"],x["clim"]["dn"],x["r"]) for x in test)
print(f"E2 3 исхода: w={best} → проверка {b:.4f} против {c:.4f} (навык {1-b/c:+.3f})")
