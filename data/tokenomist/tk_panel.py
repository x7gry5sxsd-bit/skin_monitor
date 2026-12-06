"""Панель монето-недель (понедельник 00:00 UTC) по данным Tokenomist (выпуск по дням, распределение) и перпам Gate.
Все признаки — по графику на дату решения (Pro без Point in Time: график мог правиться задним числом — оговорка)."""
exec(open("/home/claude/research/xm_lib.py").read().split("A={}")[0])
import json, datetime as dt, glob
EM=json.load(open("tok/emission.json")); AL=json.load(open("tok/alloc.json"))
FT={"Private Investors","Public Investors","Founder / Team"}
D0=int(dt.datetime(2025,12,6,tzinfo=dt.timezone.utc).timestamp()); NOW_D=int(dt.datetime(2026,12,6,tzinfo=dt.timezone.utc).timestamp())
FUND={}
for f in glob.glob("cs/*_USDT.json"):
    c=f.split("/")[-1][:-10]; FUND[c]={x["time"]:float(x.get("last_funding_rate") or 0) for x in json.load(open(f))}
C={}
for k,v in EM.items():
    c=k.split(":",1)[1]
    if c not in P or "data" not in v or not v["data"]: continue
    a=(AL.get("al:"+c) or {}).get("data") or {}
    S=sum(float(a.get(x) or 0) for x in ("totalUnlockedAmount","totalLockedAmount","totalUntrackedAmount","totalTBDLockedAmount"))
    if S<=0: continue
    n=len(v["data"]); e=np.zeros(n); eft=np.zeros(n); cum=np.zeros(n); px=np.zeros(n)
    for i,r in enumerate(v["data"]):
        e[i]=float(r.get("unlockAmount") or 0); cum[i]=float(r.get("totalCumulativeUnlockedAmount") or 0); px[i]=float(r.get("referencePrice") or 0)
        eft[i]=sum(float(x.get("unlockAmount") or 0) for x in r.get("allocations") or [] if x.get("standardAllocationName") in FT)
    lock_ft_now=sum(float(x.get("allocationLockedAmount") or 0) for x in a.get("allocations") or [] if x.get("standardAllocationName") in FT)
    d_now=(NOW_D-D0)//86400
    lock_ft=np.array([lock_ft_now+eft[d:d_now].sum() for d in range(n)])
    C[c]=dict(e=e,eft=eft,cum=cum,S=S,lock_ft=lock_ft,first=int(dt.datetime.fromisoformat(v["data"][0]["startDate"].replace("Z","+00:00")).timestamp()))
print("монет с выпуском:",len(C))
mon=[]; t=int(dt.datetime(2025,12,8,tzinfo=dt.timezone.utc).timestamp())
while t+7*86400<=int(dt.datetime(2026,12,4,tzinfo=dt.timezone.utc).timestamp()): mon.append(t); t+=7*86400
rows=[]
for c,z in C.items():
    p=P[c]; tix={int(x):i for i,x in enumerate(p["t"])}
    for t in mon:
        d=(t-z["first"])//86400
        if d<28 or d+30>=len(z["e"]): continue
        i0,i1=tix.get(t),tix.get(t+7*86400)
        if i0 is None or i1 is None or i0<168: continue
        v24=float(np.nansum(p["v"][i0-24:i0])); v7=float(np.nansum(p["v"][i0-168:i0]))
        if v24<3e5 or p["o"][i0]<=0: continue
        pr=p["o"][i0]; cum=z["cum"][d] or 1
        nw=z["e"][d:d+7].sum(); pw=z["e"][d-7:d].sum(); n4=z["e"][d:d+28].sum(); p4=z["e"][d-28:d].sum()
        r=p["o"][i1]/pr-1; m=mret(t,t+7*86400) or 0
        fs=FUND.get(c); fu=None
        if fs:
            hs=[fs.get(x) for x in range(t,t+7*86400,3600)]
            if sum(h is not None for h in hs)>=100: fu=sum(h for h in hs if h is not None)/8
        rows.append(dict(c=c,t=t,ret=r,ex=r-m,fund=fu,
            infl=nw/cum, infl_to=nw*pr/max(v7,1), float_=cum/z["S"], fdv=z["S"]/cum, ovh=z["lock_ft"][d]/z["S"],
            near30=z["e"][d:d+30].sum()*pr/max(v24,1), near90=z["e"][d:d+90].sum()*pr/max(v24,1),
            full=float(z["e"][d:min(len(z["e"]),d+365)].sum()/max(z["S"],1)<0.001), dchg=(n4+1e-9)/(p4+1e-9),
            ftshare=(z["eft"][d:d+7].sum()/nw) if nw>0 else np.nan, reg=regime(t-3600), age=(t-z["first"])/86400))
json.dump(rows,open("tok/panel.json","w")); print("монето-недель:",len(rows),"недель:",len(mon),"монет:",len({r['c'] for r in rows}))
