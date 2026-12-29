"""Замораживает список монет для прогноза step2/PREREG_TAX.md. Ничего не торгует."""
import json, time, requests, numpy as np
G = "https://api.gateio.ws/api/v4/futures/usdt"; S = requests.Session()
def get(u, **p):
    for i in range(5):
        try:
            r = S.get(u, params=p, timeout=30)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(1 + i)
now = int(time.time()); C = get(f"{G}/contracts"); T = {x["contract"]: x for x in get(f"{G}/tickers")}
rows = []; skipped = 0
for x in C:
    n = x["name"]
    if not n.endswith("_USDT") or x.get("contract_type") or x.get("in_delisting") or n not in T: continue
    if float(T[n].get("volume_24h_quote") or 0) < 1e6: continue
    k = get(f"{G}/candlesticks", contract=n, interval="1d", **{"from": 1767225600, "to": now}) or []
    k = [c for c in k if float(c.get("sum") or 0) > 0]
    if len(k) < 330: skipped += 1; continue
    q = np.array([float(c["sum"]) for c in k]); m = np.array([(float(c["h"]) + float(c["l"]) + float(c["c"])) / 3 for c in k])
    px = float(T[n]["last"])
    rows.append({"c": n, "px": px, "к_средней_цене_года": round(px / float((q * m).sum() / q.sum()) - 1, 4),
                 "с_начала_года": round(px / float(k[0]["o"]) - 1, 4), "оборот_сутки": round(float(T[n]["volume_24h_quote"])),
                 "фандинг": float(T[n].get("funding_rate") or 0)})
rows.sort(key=lambda r: r["к_средней_цене_года"])
out = {"заморожено_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "t": now, "монет": len(rows), "мало_истории": skipped,
       "проигравшие": rows[:20], "выигравшие_для_справки": rows[-20:], "рынок": rows}
json.dump(out, open("step2/out/tax_freeze/forecast.json", "w"), ensure_ascii=False, indent=1)
print(out["заморожено_utc"], "монет", len(rows), "мало истории", skipped)
for r in rows[:20]: print(r)
print("медиана рынка к средней цене года", np.median([r["к_средней_цене_года"] for r in rows]))
