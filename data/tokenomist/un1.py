"""U (план зафиксирован 06.12, журнал блок U). Разлоки Tokenomist (cliff) × перпы Gate 10.2025–12.2026.
Главная гипотеза: получатель «фонды+команда» (Private/Public Investors, Founder/Team), стоимость их порции ≥100% суточного
оборота Gate на момент входа; шорт с открытия часа за 72 ч до разлока, выход — открытие часа разлока. Издержки: тейкер 0,05%×2,
проскальзывание 0,1%×2; фандинг — фактический Gate (contract_stats, last_funding_rate, считаем раз в 8 ч), где нет — −0,05%/сут.
Подбор/проверка — половины событий по времени. Успех: ≥30 событий на проверке, среднее сверх рынка >0 в обеих половинах, p<0,05.
Чистка (до расчёта): точность даты разлока month/quarter/year — исключить; событие с latestUpdateDate позже входа — отдельный флаг."""
exec(open("/home/claude/research/xm_lib.py").read().split("A={}")[0])
import json, glob, os, math
from scipy import stats as sps
EV=json.load(open("tok/events.json")); MP=json.load(open("tok/map.json"))["map"] if "map" in json.load(open("tok/map.json")) else json.load(open("tok/map.json"))
FUND={}
for f in glob.glob("cs/*_USDT.json"):
    c=f.split("/")[-1][:-10]; FUND[c]={x["time"]:float(x.get("last_funding_rate") or 0) for x in json.load(open(f))}
def iso(s): return int(dt.datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()) if s else None
import datetime as dt
FT={"Private Investors","Public Investors","Founder / Team"}; ECO={"Community","Reserve"}
rows=[]; drop={"нет перпа/данных":0,"неточная дата":0,"будущее":0}
now=time.time()
for k,v in EV.items():
    c=k.split(":",1)[1]
    if c not in P or "data" not in v: continue
    for e in v["data"] or []:
        tu=iso(e.get("unlockDate"))
        if not tu or tu>now-3600: drop["будущее"]+=1; continue
        br=(e.get("cliffUnlocks") or {}).get("allocationBreakdown") or []
        prec={b.get("unlockPrecision") for b in br}
        if prec & {"month","quarter","year"}: drop["неточная дата"]+=1; continue
        grp={"ft":0.0,"eco":0.0,"oth":0.0}
        for b in br:
            g="ft" if b.get("standardAllocationName") in FT else "eco" if b.get("standardAllocationName") in ECO else "oth"
            grp[g]+=float(b.get("cliffAmount") or 0)
        p=P[c]; th=tu//3600*3600; t0=th-72*3600
        i0=np.searchsorted(p["t"],t0); i1=np.searchsorted(p["t"],th)
        if i0>=len(p["t"]) or p["t"][i0]!=t0 or i1>=len(p["t"]) or p["t"][i1]!=th or i0<24: drop["нет перпа/данных"]+=1; continue
        e0=p["o"][i0]; v24=float(np.nansum(p["v"][i0-24:i0]))
        if v24<3e5 or e0<=0: drop["нет перпа/данных"]+=1; continue
        r=p["o"][i1]/e0-1; m=mret(t0,th) or 0
        W={}
        for nm,(a,b_) in {"-3д→0":(-72,0),"-1д→0":(-24,0),"+1ч→+24ч":(1,25),"+1ч→+72ч":(1,73),"-3д→+24ч":(-72,24)}.items():
            ta,tb_=th+a*3600,th+b_*3600; ja,jb=np.searchsorted(p["t"],ta),np.searchsorted(p["t"],tb_)
            if ja<len(p["t"]) and jb<len(p["t"]) and p["t"][ja]==ta and p["t"][jb]==tb_ and p["o"][ja]>0:
                rr=p["o"][jb]/p["o"][ja]-1; mm=mret(ta,tb_) or 0
                fh=[FUND.get(c,{}).get(t) for t in range(ta,tb_,3600)]
                fp=(sum(x for x in fh if x is not None)/8) if sum(x is not None for x in fh)>=0.6*len(fh) else -0.0005*len(fh)/24
                W[nm]=-(rr-mm)-0.003+fp
        fs=FUND.get(c); fund=None
        if fs:
            hrs=[fs.get(t) for t in range(t0,th,3600)]
            if sum(x is not None for x in hrs)>=48: fund=sum(x for x in hrs if x is not None)/8   # шорт получает при плюсе
        fpnl=fund if fund is not None else -0.0005*3
        rows.append(dict(c=c,t=tu,t0=t0,size_ft=grp["ft"]*e0/v24,size_eco=grp["eco"]*e0/v24,size_all=sum(grp.values())*e0/v24,
                         short=-r-0.003+fpnl,ex=-(r-m)-0.003+fpnl,fund_fact=fund is not None,
                         upd_after=(iso(e.get("latestUpdateDate")) or 0)>t0,W=W,src=e.get("dataSource"),grp=max(grp,key=grp.get)))
print("событий с данными:",len(rows),"отсеяно:",drop)
json.dump(rows,open("tok/un_rows.json","w"))
def half_stats(sel,name,key="ex",show=True,thr_p=0.05):
    sel=sorted(sel,key=lambda r:r["t"]); n=len(sel)
    if n<6: print(f"{name}: n={n} — мало"); return None
    a,b=sel[:n//2],sel[n//2:]
    xa=[r[key] for r in a]; xb=[r[key] for r in b]; x=[r[key] for r in sel]
    tb=st.mean(xb)/(st.stdev(xb)/len(xb)**.5) if len(xb)>2 else 0; pb=1-sps.t.cdf(tb,len(xb)-1)
    if show: print(f"{name}: подбор n={len(a)} {st.mean(xa)*100:+.2f}% | проверка n={len(b)} {st.mean(xb)*100:+.2f}% (t={tb:+.2f}, p={pb:.4f}) | всё {st.mean(x)*100:+.2f}%, медиана {st.median(x)*100:+.2f}%, фандинг факт. {sum(r['fund_fact'] for r in sel)}/{n}, график обновлён после входа {sum(r['upd_after'] for r in sel)}")
    return len(b),st.mean(xb),pb,st.mean(xa)
main=[r for r in rows if r["size_ft"]>=1.0]
mm_=sorted(main,key=lambda r:r["t"])
print(f"\nГЛАВНАЯ ГРУППА (фонды+команда ≥100% оборота Gate): всего {len(main)}; подбор {len(main)//2}, проверка {len(main)-len(main)//2}")
