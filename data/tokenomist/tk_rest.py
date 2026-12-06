import json, pickle, numpy as np, statistics as st, collections, time
from scipy import stats as sps
R=json.load(open("tok/panel.json")); PW={(r["c"],r["t"]):r for r in R}
def wk(t): 
    m=1765152000  # 2025-12-08 понедельник
    return m+((int(t)-m)//604800)*604800
# 13) корейский памп-шорт: монеты с высокой инфляцией / малой долей / разлоком в ближайшие 7 дней
kr=pickle.load(open("nw/ff1.pkl","rb")); ev=pickle.load(open("tok/ev_rows.pkl","rb"))
thr_i=np.quantile([r["infl"] for r in R],0.8); thr_f=np.quantile([r["float_"] for r in R],0.2)
g=collections.defaultdict(list)
for h,c,pu,pd,pnl in kr:
    w=PW.get((c,wk(h)))
    if not w: g["нет данных Tokenomist"].append(pnl); continue
    g["инфляция верхняя пятая" if w["infl"]>=thr_i else "инфляция ниже"].append(pnl)
    g["доля в обращении нижняя пятая" if w["float_"]<=thr_f else "доля выше"].append(pnl)
    soon=any(e["c"]==c and 0<e["t"]-h<7*86400 and e["ftv"]>=1 for e in ev)
    g["крупный разлок в ближайшие 7 дн." if soon else "без разлока"].append(pnl)
print("13) Корейский памп-шорт (история, 72 ч) по свойствам монеты:")
for k,v in g.items(): print(f"   {k}: n={len(v)}, {np.mean(v)*100:+.2f}%")
# 14) признаки Tokenomist для xfree: добавить к 16 признакам и сравнить Брайер на проверке
d=np.load("nw/fr1.npz",allow_pickle=True); X,Y,TS,CS=d["X"],d["Y"],d["TS"],d["CS"]
names=pickle.load(open("nw/fr1_names.pkl","rb")); keep=[i for i,n in enumerate(names) if n!="age"]
idx=[];F=[]
for i,(c,t) in enumerate(zip(CS,TS)):
    w=PW.get((c,wk(t)))
    if w: idx.append(i); F.append([w["infl"],w["float_"],w["ovh"],np.log1p(w["near30"]),w["full"]])
idx=np.array(idx); F=np.nan_to_num(np.array(F,dtype=np.float32))
Xa=X[idx][:,keep]; Ya=Y[idx]; Ta=TS[idx]
SPL=int(time.mktime(time.strptime("2026-05-01","%Y-%m-%d"))); fit=Ta<SPL-86400; val=Ta>=SPL
from sklearn.linear_model import LogisticRegression
def enc_fit(X): return [np.unique(np.quantile(X[:,j],np.linspace(0.1,0.9,9))) for j in range(X.shape[1])]
def enc(X,E):
    cols=[]
    for j,e in enumerate(E):
        b=np.searchsorted(e,X[:,j],side="right"); oh=np.zeros((len(X),len(e)+1),dtype=np.float32); oh[np.arange(len(X)),b]=1; cols.append(oh)
    return np.hstack(cols)
print(f"14) Признаки Tokenomist в xfree: строк {len(idx)} (подбор {fit.sum()}, проверка {val.sum()})")
for j,tg in ((0,"рост +10%"),(1,"падение −10%")):
    y=Ya[:,j]; cl=y[fit].mean()
    for nm,XX in (("16 признаков",Xa),("16 + Tokenomist",np.hstack([Xa,F]))):
        E=enc_fit(XX[fit]); p=LogisticRegression(C=0.5,max_iter=400).fit(enc(XX[fit],E),y[fit]).predict_proba(enc(XX[val],E))[:,1]
        print(f"   {tg}, {nm}: навык {1-np.mean((p-y[val])**2)/np.mean((cl-y[val])**2):+.4f}")
# направление: среди монет с большим ходом — различают ли признаки вверх/вниз
mv=(Ya[:,0]+Ya[:,1])>0
for k,nm in enumerate(["инфляция","доля в обращении","навес","разлоки 30 дн.","полностью разлочена"]):
    s=sps.spearmanr(F[mv&val][:,k],(Ya[mv&val,0]>Ya[mv&val,1]).astype(int))
    print(f"   направление большого хода (проверка) vs {nm}: ρ={s.correlation:+.3f}")
# 17) пара: лонг нижней пятой составного балла (низкая инфляция, высокая доля, разлочена) против шорта верхней пятой
W=collections.defaultdict(list)
for r in R: W[r["t"]].append(r)
weeks=sorted(W); half=weeks[len(weeks)//2]; ser=[]
for t in weeks:
    xs=W[t]
    if len(xs)<20: continue
    ri=sps.rankdata([r["infl"] for r in xs]); rf=sps.rankdata([-r["float_"] for r in xs]); rn=sps.rankdata([r["near30"] for r in xs])
    sc=ri+rf+rn; o=np.argsort(sc); k=len(xs)//5
    lo=[xs[i] for i in o[:k]]; hi=[xs[i] for i in o[-k:]]
    f=lambda r:(r["fund"] if r["fund"] is not None else -0.0035)
    pnl=np.mean([r["ret"] for r in lo])-np.mean([r["ret"] for r in hi])+np.mean([f(r) for r in hi])-np.mean([(r["fund"] if r["fund"] is not None else 0.0035) for r in lo])-0.003*2*0.5
    ser.append((t,pnl))
x=np.array([p for t,p in ser]); a=x[[t<half for t,_ in ser]]; b=x[[t>=half for t,_ in ser]]
tt=x.mean()/(x.std(ddof=1)/len(x)**.5)
print(f"17) Пара (лонг «чистых» / шорт «инфляционных», ребаланс раз в неделю, после издержек): недель {len(x)}, {x.mean()*100:+.2f}%/нед (t={tt:+.2f}, p={2*(1-sps.t.cdf(abs(tt),len(x)-1)):.3f}), половины {a.mean()*100:+.2f}% / {b.mean()*100:+.2f}%")
