"""С3. Сила против её цены: недельные стреддлы Deribit по настоящим сделкам. BTC, ETH."""
from lib import *
import calendar
H_ = "https://history.deribit.com/api/v2/public"; MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(); NOW = ts(2026, 12, 25)
def kl(sy):
    o = {}
    for y in range(2020, 2027):
        for m in range(1, 13):
            if ts(y, m, 1) >= ts(2026, 12, 1): 
                for d in range(1, 31):
                    b = get(f"https://data.binance.vision/data/spot/daily/klines/{sy}/1h/{sy}-1h-{y}-{m:02d}-{d:02d}.zip", raw=True, tries=2) if y == 2026 and m == 12 else None
                    if b: z = zipfile.ZipFile(io.BytesIO(b)); [o.__setitem__(int(l.split(",")[0]), float(l.split(",")[1])) for l in z.read(z.namelist()[0]).decode().splitlines() if l[0].isdigit()]
                continue
            b = get(f"https://data.binance.vision/data/spot/monthly/klines/{sy}/1h/{sy}-1h-{y}-{m:02d}.zip", raw=True, tries=3)
            if b: z = zipfile.ZipFile(io.BytesIO(b)); [o.__setitem__(int(l.split(",")[0]), float(l.split(",")[1])) for l in z.read(z.namelist()[0]).decode().splitlines() if l[0].isdigit()]
    return {(k//1000 if k < 10**14 else k//10**6): v for k, v in o.items()}
def trades(a):
    n, t0, t1 = a; out_ = []; s = t0
    for _ in range(5):
        r = get(f"{H_}/get_last_trades_by_instrument_and_time", instrument_name=n, start_timestamp=s*1000, end_timestamp=t1*1000, count=1000, include_old="true", sorting="asc", tries=4)
        z = (r or {}).get("result", {}); out_ += z.get("trades", [])
        if not z.get("has_more") or not z.get("trades"): break
        s = z["trades"][-1]["timestamp"]//1000+1
    return out_
R = []
for cur, step in (("BTC", (500, 1000)), ("ETH", (25, 50))):
    K = kl(cur+"USDT"); T = sorted(K); lr = {t: math.log(K[t]/K[t-3600]) for t in T if t-3600 in K}; print(cur, "часов", len(K), day(T[0]), day(T[-1]), flush=True)
    rv = lambda a, b: math.sqrt(sum(lr.get(q, 0)**2 for q in range(a, b, 3600))/max((b-a)/86400, 1)*365)
    fr = [t for t in range(ts(2021, 1, 1), NOW, 86400) if (t//86400+3) % 7 == 4-0 and time.gmtime(t).tm_wday == 4] or [t for t in range(ts(2021, 1, 1), NOW, 86400) if time.gmtime(t).tm_wday == 4]
    def week(d):
        t = d+8*3600; e = t+7*86400
        if t not in K or e not in K: return None
        S0, S1 = K[t], K[e]; g = time.gmtime(e); ex = f"{g.tm_mday}{MON[g.tm_mon-1]}{str(g.tm_year)[2:]}"; ks = sorted({round(S0/s)*s+j*s for s in step for j in (-2, -1, 0, 1, 2)}, key=lambda k: abs(k/S0-1)); ks = [k for k in ks if abs(k/S0-1) <= .03][:9]; q = {}
        for k in ks:
            for ty in "CP":
                for x in trades((f"{cur}-{ex}-{int(k)}-{ty}", t, t+6*3600)): q.setdefault((ty, x["direction"]), []).append((abs(k/S0-1), k, x["price"]*x["index_price"], x["amount"], x.get("iv") or 0, x["index_price"]))
        o = dict(cur=cur, t=t, S0=S0, S1=S1, rv7=rv(t-7*86400, t), rv1=rv(t-86400, t), rv30=rv(t-30*86400, t), rvf=rv(t+3600, e))
        for side, dr in (("продажа", "sell"), ("покупка", "buy")):
            tot = 0; iv = []; ok = True
            for ty in "CP":
                z = sorted(q.get((ty, dr), []))
                if not z: ok = False; break
                near = [x for x in z if x[0] <= z[0][0]+.006][:40]; w = sum(x[3] for x in near); pay = lambda k: max(S1-k, 0) if ty == "C" else max(k-S1, 0); prem = sum((x[2]-pay(x[1]))*x[3] for x in near)/w; pv = sum(x[2]*x[3] for x in near)/w; fee = min(.0003*S0, .125*pv)+.00015*S0; tot += (prem-fee if dr == "sell" else -prem-fee)/S0; iv.append(sum(x[4]*x[3] for x in near)/w)
            if ok: o[side] = tot; o["iv_"+side] = sum(iv)/2/100
        return o
    z = [x for x in pmap(week, fr, 6) if x]; R += z; print(cur, "пятниц", len(z), "с обеими сторонами", sum("продажа" in x and "покупка" in x for x in z), flush=True)
json.dump(R, open("step2/out/edge_opt/rows.json", "w"), ensure_ascii=False); print("готово")
