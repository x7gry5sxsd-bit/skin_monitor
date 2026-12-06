exec(open("/home/claude/research/xm_lib.py").read().split("A={}")[0])
import json, datetime as dt, glob, pickle, collections
from scipy import stats as sps
EV=json.load(open("tok/events.json")); EM=json.load(open("tok/emission.json")); AL=json.load(open("tok/alloc.json"))
FT={"Private Investors","Public Investors","Founder / Team"}
CS={}
for f in glob.glob("cs/*_USDT.json"):
    c=f.split("/")[-1][:-10]; CS[c]={x["time"]:x for x in json.load(open(f))}
iso=lambda s: int(dt.datetime.fromisoformat(s.replace("Z","+00:00")).timestamp())
NOW=iso("2026-12-06T00:00:00Z")
# разлоки аллокаций после даты до «сейчас» — чтобы понять, был ли разлок первым (до него у аллокации 0 разлочено)
after=collections.defaultdict(float)
for k,v in EM.items():
    c=k.split(":",1)[1]
    for r in (v.get("data") or []):
        t=iso(r["startDate"])
        if t>=NOW: continue
        for a in r.get("allocations") or []: after[(c,a["allocationName"],t)]+=float(a.get("unlockAmount") or 0)
cumafter=collections.defaultdict(list)
for (c,n,t),x in after.items(): cumafter[(c,n)].append((t,x))
alloc_now={}
for k,v in AL.items():
    c=k.split(":",1)[1]
    for a in ((v.get("data") or {}).get("allocations") or []): alloc_now[(c,a["allocationName"])]=(float(a.get("allocationUnlockedAmount") or 0),float(a.get("allocationAmount") or 0))
def win(c,th,a,b):
    p=P[c]; ta,tb=th+a*3600,th+b*3600; ja,jb=np.searchsorted(p["t"],ta),np.searchsorted(p["t"],tb)
    if ja<len(p["t"]) and jb<len(p["t"]) and p["t"][ja]==ta and p["t"][jb]==tb and p["o"][ja]>0:
        return p["o"][jb]/p["o"][ja]-1-(mret(ta,tb) or 0)
    return None
rows=[]
for k,v in EV.items():
    c=k.split(":",1)[1]
    if c not in P: continue
    for e in v.get("data") or []:
        tu=iso(e["unlockDate"])
        if tu>NOW-11*86400: continue
        br=(e.get("cliffUnlocks") or {}).get("allocationBreakdown") or []
        if {b.get("unlockPrecision") for b in br}&{"month","quarter","year"}: continue
        th=tu//3600*3600; p=P[c]; i0=np.searchsorted(p["t"],th-72*3600)
        if i0>=len(p["t"]) or i0<24: continue
        v24=float(np.nansum(p["v"][i0-24:i0]))
        if v24<3e5: continue
        pr=p["o"][i0]; ftv=sum(float(b.get("cliffAmount") or 0) for b in br if b.get("standardAllocationName") in FT)*pr/v24
        first=False
        for b in br:
            if b.get("standardAllocationName") not in FT: continue
            un,am=alloc_now.get((c,b["allocationName"]),(None,None))
            if un is None or am<=0: continue
            later=sum(x for t,x in cumafter[(c,b["allocationName"])] if t>=tu//86400*86400)
            if (un-later)/am<0.01: first=True
        x=CS.get(c,{}); o0=float((x.get(th-72*3600) or {}).get("open_interest_usd") or 0); o1=float((x.get(th) or {}).get("open_interest_usd") or 0)
        fr=[float(x[t].get("last_funding_rate") or 0) for t in range(th-72*3600,th,3600) if t in x]
        rows.append(dict(c=c,t=tu,ftv=ftv,first=first,pre=win(c,th,-72,0),post24=win(c,th,1,25),reb3=win(c,th,72,72+168),reb7=win(c,th,168,168+168),
                         doi=(o1/o0-1) if o0 else None,fund=np.mean(fr) if fr else None,young=(tu-p["t"][0])<200*86400))
print("событий:",len(rows))
def rep(name,x,side=1,cost=0.003+0.0015):
    x=[side*v-cost for v in x if v is not None]
    if len(x)<8: print(f"{name}: n={len(x)} — мало"); return
    t=st.mean(x)/(st.stdev(x)/len(x)**.5); h=len(x)//2
    print(f"{name}: n={len(x)}, {st.mean(x)*100:+.2f}% (t={t:+.2f}, p={2*(1-sps.t.cdf(abs(t),len(x)-1)):.3f}), половины {st.mean(x[:h])*100:+.2f}% / {st.mean(x[h:])*100:+.2f}%")
rows.sort(key=lambda r:r["t"])
big=[r for r in rows if r["ftv"]>=1]
rep("8а) Первый разлок фондов/команды, шорт −3д→разлок",[r["pre"] for r in big if r["first"]],-1)
rep("8б) Повторные разлоки фондов/команды, шорт −3д→разлок",[r["pre"] for r in big if not r["first"]],-1)
rep("9а) Отскок: лонг через 3 дня после крупного разлока на 7 дней",[r["reb3"] for r in big],1,0.003+0.0035)
rep("9б) Отскок: лонг через 7 дней после на 7 дней",[r["reb7"] for r in big],1,0.003+0.0035)
sq=[r for r in rows if r["doi"] is not None and r["fund"] is not None and r["doi"]>=0.10 and r["fund"]<0]
rep("10) OI +10% за 3 дня и фандинг < 0 → лонг в момент разлока на 24 ч",[r["post24"] for r in sq],1,0.003+0.0005)
rep("10-контроль) все разлоки с данными OI: лонг +1ч→+24ч",[r["post24"] for r in rows if r["doi"] is not None],1,0.003+0.0005)
rep("11) Молодые монеты (<200 дней на Gate), крупный разлок: шорт −3д→разлок",[r["pre"] for r in big if r["young"]],-1)
rep("15) Лонг за 3 дня до крупного разлока (то, от чего защищаемся)",[r["pre"] for r in big],1)
pickle.dump(rows,open("tok/ev_rows.pkl","wb"))
# 16) корейский памп по монете за 14 дней до крупного разлока
kr=pickle.load(open("nw/ff1.pkl","rb"))
m=[]
for r in big:
    if any(k[1]==r["c"] and 0<r["t"]-k[0]<14*86400 for k in kr): m.append(r["pre"])
rep("16) Корейский памп за 14 дней до крупного разлока: шорт −3д→разлок",m,-1)
