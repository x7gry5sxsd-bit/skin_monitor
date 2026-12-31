"""Все листинги KRW 2020–2026: Upbit, Bithumb. Только события и первый час в Корее, цен после — не смотрю."""
from lib import *
KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}; A0 = ts(2020, 1, 1); A1 = ts(2026, 12, 20)
O = json.load(gzip.open("step2/out/dl_text/text.json.gz", "rt")); FS = {}
for s in O["bn_fut_symbols"]:
    if s.endswith("USDT"): b = s[:-4]; b = b.replace("1000000", "", 1) if b.startswith("1000000") else b.replace("1000", "", 1) if b.startswith("1000") else b; FS[b] = s[:-4]
def tt_(x): return int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())
iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t))
def first(a):
    s, c = a; to = None; lo = None
    while True:
        p = dict(market=f"KRW-{c}", count=200); time.sleep(.13)
        if to: p["to"] = to
        d = get(f"{KR[s]}/candles/days", **p)
        if not isinstance(d, list) or not d: break
        m = min(tt_(x) for x in d); lo = m if lo is None else min(lo, m)
        if len(d) < 200 or m < A0-86400: break
        to = iso(m)
    if lo is None or lo < A0 or lo >= A1: return None
    t0 = lo; k = None
    for u, n, sp in (("5", 200, 86400), ("60", 48, 2*86400)):
        h = get(f"{KR[s]}/candles/minutes/{u}", market=f"KRW-{c}", count=n, to=iso(lo+sp)); time.sleep(.13); k = sorted(tt_(x) for x in h or [] if tt_(x) >= lo)
        if k and (u == "60" or k[0] > lo or len(k) < 200): t0 = k[0]; break
    H = get(f"{KR[s]}/candles/minutes/60", market=f"KRW-{c}", count=200, to=iso(t0+8*86400)) or []; time.sleep(.13); H = sorted((tt_(x), float(x["trade_price"]), float(x["candle_acc_trade_price"])) for x in H if tt_(x) >= t0-3600)
    U = get(f"{KR[s]}/candles/minutes/60", market="KRW-USDT", count=1, to=iso(t0+7200)); U = U or get("https://api.upbit.com/v1/candles/minutes/60", market="KRW-BTC", count=1, to=iso(t0+7200)); time.sleep(.13)
    return dict(s=s, c=c, f=FS[c], t=t0, H=H, usdt=(U[0]["market"], float(U[0]["trade_price"])) if U else None)
E = []
for s in KR: ms = sorted({m["market"][4:] for m in get(f"{KR[s]}/market/all") or [] if m["market"].startswith("KRW-")}); r = [x for x in pmap(first, [(s, c) for c in ms if c in FS], 3) if x]; E += r; print(s, "рынков", len(ms), "листингов", len(r), dict(sorted(collections.Counter(time.strftime("%Y", time.gmtime(x["t"])) for x in r).items())), flush=True)
E.sort(key=lambda x: x["t"]); json.dump(E, gzip.open("step2/out/edge_ev/events.json.gz", "wt"))
