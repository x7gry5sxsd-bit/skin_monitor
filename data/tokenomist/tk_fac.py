import json, numpy as np, statistics as st, collections, random
from scipy import stats as sps
R=json.load(open("tok/panel.json"))
W=collections.defaultdict(list)
for r in R: W[r["t"]].append(r)
weeks=sorted(W); half=weeks[len(weeks)//2]
def fcost(r): return (r["fund"] if r["fund"] is not None else -0.0035)          # шорт получает фандинг при плюсе
def run(key,sign,name,q=5,minn=15):
    ser=[]; ics=[]; prev=set(); spreads=[]; q1s=[]
    for t in weeks:
        xs=[r for r in W[t] if r.get(key) is not None and not (isinstance(r[key],float) and np.isnan(r[key]))]
        if len(xs)<minn: continue
        xs.sort(key=lambda r:sign*r[key]); k=max(1,len(xs)//q)
        top=xs[-k:]; bot=xs[:k]                               # top = «шортить»
        cur={r["c"] for r in top}; to=len(cur-prev)/max(1,len(cur)); prev=cur
        pnl=-st.mean(r["ex"] for r in top)+st.mean(fcost(r) for r in top)-to*0.003*1.5
        ser.append((t,pnl,r["reg"] if (r:=top[0]) else None)); spreads.append(st.mean(r["ex"] for r in bot)-st.mean(r["ex"] for r in top))
        rho=sps.spearmanr([sign*r[key] for r in xs],[r["ex"] for r in xs]).correlation; ics.append(-rho)
    x=np.array([p for t,p,_ in ser]); a=x[[t<half for t,_,_ in ser]]; b=x[[t>=half for t,_,_ in ser]]
    t_=x.mean()/(x.std(ddof=1)/len(x)**.5); p=2*(1-sps.t.cdf(abs(t_),len(x)-1))
    rng=np.random.default_rng(1); bs=[rng.choice(x,len(x)).mean() for _ in range(2000)]; lo,hi=np.percentile(bs,[2.5,97.5])
    print(f"{name}: недель {len(x)}, шорт верхней пятой сверх рынка после издержек {x.mean()*100:+.2f}%/нед [{lo*100:+.2f}; {hi*100:+.2f}] (t={t_:+.2f}, p={p:.3f}) | половины {a.mean()*100:+.2f}% / {b.mean()*100:+.2f}% | спред Q1−Q5 {np.mean(spreads)*100:+.2f}% | IC {np.mean(ics):+.3f}")
    return dict(name=name,n=len(x),m=x.mean(),p=p,a=a.mean(),b=b.mean(),lo=lo,hi=hi,ic=float(np.mean(ics)),spread=float(np.mean(spreads)))
out=[]
out.append(run("infl",1,"1) Инфляция: выпуск недели / обращение [ГЛАВНАЯ]"))
out.append(run("infl_to",1,"1б) Выпуск недели / оборот Gate"))
out.append(run("float_",-1,"2) Малая доля в обращении"))
out.append(run("fdv",1,"2б) Полная/текущая капитализация"))
out.append(run("ovh",1,"3) Навес инсайдеров (заблокировано у фондов и команды)"))
out.append(run("near30",1,"4) Разлоки на 30 дней / суточный оборот"))
out.append(run("near90",1,"4б) Разлоки на 90 дней / суточный оборот"))
out.append(run("dchg",1,"6) Рост выпуска (4 нед. вперёд / 4 нед. назад)"))
json.dump(out,open("tok/fac.json","w"))
# 5) полностью разлоченные → лонг против рынка
for reg in (None,"рост"):
    xs=[r for r in R if r["full"]==1 and (reg is None or r["reg"]==reg)]; ys=[r for r in R if r["full"]==0 and (reg is None or r["reg"]==reg)]
    if len(xs)>10:
        wk=collections.defaultdict(list)
        for r in xs: wk[r["t"]].append(r["ex"])
        s=np.array([np.mean(v) for t,v in sorted(wk.items())])-0.0035*0  # лонг платит фандинг
        s=s-0.0035
        tt=s.mean()/(s.std(ddof=1)/len(s)**.5) if len(s)>2 else 0
        h=len(s)//2
        print(f"5) Полностью разлоченные → лонг сверх рынка{' (рост)' if reg else ''}: монето-недель {len(xs)}, недель {len(s)}, {s.mean()*100:+.2f}%/нед (t={tt:+.2f}), половины {s[:h].mean()*100:+.2f}% / {s[h:].mean()*100:+.2f}%; остальные монеты {np.mean([r['ex'] for r in ys])*100:+.2f}%")
# 7) кто получает: в верхней пятой по инфляции — доля фондов+команды выше/ниже медианы
a=[];b=[]
for t in weeks:
    xs=sorted([r for r in W[t]],key=lambda r:r["infl"]); k=max(1,len(xs)//5); top=[r for r in xs[-k:] if not np.isnan(r["ftshare"])]
    a+= [r["ex"] for r in top if r["ftshare"]>=0.5]; b+=[r["ex"] for r in top if r["ftshare"]<0.5]
print(f"7) В верхней пятой по инфляции: выпуск в основном фондам/команде — сверх рынка {np.mean(a)*100:+.2f}% (n={len(a)}); сообществу/экосистеме {np.mean(b)*100:+.2f}% (n={len(b)}); t разницы {sps.ttest_ind(a,b,equal_var=False).statistic:+.2f}")
# 12) весь рынок: сумма выпуска недели / оборот против хода корзины
wkv=[];wkr=[]
for t in weeks:
    xs=W[t]; wkv.append(sum(r["infl_to"] for r in xs)/len(xs)); wkr.append(np.mean([r["ret"] for r in xs]))
rho=sps.spearmanr(wkv,wkr); h=len(weeks)//2
print(f"12) Весь рынок: выпуск/оборот недели против дохода корзины: ρ={rho.correlation:+.3f} (p={rho.pvalue:.3f}), половины ρ {sps.spearmanr(wkv[:h],wkr[:h]).correlation:+.3f} / {sps.spearmanr(wkv[h:],wkr[h:]).correlation:+.3f}")
# по режимам для главной
for reg in ("рост","боковик","падение"):
    xs=[r for r in R if r["reg"]==reg]
    if not xs: continue
    wk=collections.defaultdict(list)
    for r in xs: wk[r["t"]].append(r)
    s=[]
    for t,v in wk.items():
        if len(v)<15: continue
        v.sort(key=lambda r:r["infl"]); k=len(v)//5; s.append(-np.mean([r["ex"] for r in v[-k:]]))
    if s: print(f"   главная в режиме «{reg}»: недель {len(s)}, шорт верхней пятой {np.mean(s)*100:+.2f}%/нед до издержек")
