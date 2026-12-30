"""Тексты объявлений о сроках. Цен не смотрю."""
from lib import *
import re
src = open("step2/dl_probe.py").read(); exec(src[src.index("def tg("):src.index("CH = [")])
O = {}
P = tg("binance_announcements", ts(2024, 6, 1), 700); print("telegram Binance", len(P), day(P[0][0]), day(P[-1][0]), flush=True); O["bn_tg"] = P
O["okx_tg"] = tg("OKXAnnouncements", ts(2025, 1, 1), 350); print("telegram OKX", len(O["okx_tg"]), flush=True)
L = json.load(gzip.open("step2/out/dl_api/ann.json.gz", "rt")); B = L["binance|cms161"]
def det(x):
    r = get("https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query", articleCode=x[2], tries=3); d = (r or {}).get("data") or {}; t = d.get("body") or ""; q = []
    def walk(n):
        if isinstance(n, dict):
            if n.get("node") == "text": q.append(n.get("text", ""))
            for v in n.get("child") or []: walk(v)
    try: walk(json.loads(t))
    except Exception: q = [re.sub(r"<[^>]+>", " ", t)]
    return [x[0], x[1], " ".join(q)[:9000]]
O["bn_cms"] = [x for x in pmap(det, B, 3) if x]; print("тексты Binance", len(O["bn_cms"]), "непустых", sum(len(x[2]) > 100 for x in O["bn_cms"]))
def ku(x):
    if "Futures" in x[1] or "Earn" in x[1] or "Bot" in x[1]: return None
    r = S.get(x[2], timeout=30); return [x[0], x[1], re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", r.text, flags=re.S))[:15000], r.status_code]
O["ku"] = [x for x in pmap(ku, L["kucoin|delistings"], 2) if x]; print("KuCoin тексты", len(O["ku"]))
r = S.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params={"delimiter": "/", "prefix": "data/futures/um/monthly/klines/"}, timeout=40); sy = re.findall(r"<Prefix>data/futures/um/monthly/klines/([^/]+)/</Prefix>", r.text)
while "<IsTruncated>true" in r.text: r = S.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params={"delimiter": "/", "prefix": "data/futures/um/monthly/klines/", "marker": f"data/futures/um/monthly/klines/{sy[-1]}/"}, timeout=40); sy += re.findall(r"<Prefix>data/futures/um/monthly/klines/([^/]+)/</Prefix>", r.text)
O["bn_fut_symbols"] = sy; print("фьючерсов Binance за всё время", len(sy))
live = {x["name"][:-5] for x in contracts()}; cand = sorted(({re.sub(r"^1000+|^1M", "", s[:-4]) for s in sy if s.endswith("USDT")} | set(re.findall(r"\b([A-Z0-9]{2,12})USDT", " ".join(x[1] for x in L["kucoin|delistings"]+B)))) - live); print("кандидатов в снятые с Gate", len(cand))
MO = [f"{y}{m:02d}" for y in (2025, 2026) for m in range(1, 13)][3:-1]
def last(c):
    hit = [m for m in MO if S.head(f"https://download.gatedata.org/futures_usdt/candlesticks_1h/{m}/{c}_USDT-{m}.csv.gz", timeout=30).status_code == 200]
    if not hit: return None
    b = get(f"https://download.gatedata.org/futures_usdt/candlesticks_1h/{hit[-1]}/{c}_USDT-{hit[-1]}.csv.gz", raw=True, tries=3); k = [l.split(",") for l in gzip.decompress(b).decode().splitlines() if l]; t = [int(float(p[0])) for p in k if float(p[1]) > 0]; return [c, hit[0], hit[-1], max(t) if t else None, len(t)]
O["gate_gone"] = [x for x in pmap(last, cand, 12) if x]; print("снятых фьючерсов Gate с архивом", len(O["gate_gone"]), collections.Counter(x[2] for x in O["gate_gone"]))
json.dump(O, gzip.open("step2/out/dl_text/text.json.gz", "wt"), ensure_ascii=False)
