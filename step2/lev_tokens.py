from lib import *
import re
sp = {x["currency_pair"]: x for x in get(f"{G}/spot/tickers")}; fu = {x["contract"]: x for x in get(f"{G}/futures/usdt/tickers")}; L = {"3L": 6, "3S": 12, "5L": 20, "5S": 30}
B = collections.defaultdict(dict)
for p, x in sp.items():
    m = re.fullmatch(r"(.+?)(3L|3S|5L|5S)_USDT", p)
    if m and m[1] + "_USDT" in fu: B[m[1]][m[2]] = float(x.get("quote_volume") or 0)
R = []
for c, d in B.items():
    vf = float(fu[c + "_USDT"].get("volume_24h_quote") or 0); vt = sum(d.values()); flow = sum(L[k]*.10*10*v for k, v in d.items())
    R.append((c, vt, vf, flow / vf if vf else 0, d))
R.sort(key=lambda r: -r[3]); s = np.array([r[3] for r in R]); print("монет с плечевыми токенами", len(R), "| суточный оборот всех токенов $%.2f млн" % (sum(r[1] for r in R)/1e6))
print("поток при ходе 10%% и самом щедром размере фонда к обороту фьючерса: медиана %.3f%%, 90-й процентиль %.3f%%, доля монет ≥ 0,5%%: %.0f%%" % (100*np.median(s), 100*np.quantile(s, .9), 100*(s >= .005).mean()))
for r in R[:15]: print("  %s: токены $%.0f тыс., фьючерс $%.1f млн, поток/оборот %.2f%%" % (r[0], r[1]/1e3, r[2]/1e6, 100*r[3]), {k: round(v) for k, v in r[4].items()})
cur = get(f"{G}/spot/currencies/BTC3L"); print("что Gate отдаёт о токене:", json.dumps(cur, ensure_ascii=False)[:400])
