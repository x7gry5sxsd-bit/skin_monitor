"""Костёр, разведка: отдаёт ли Upbit и Bithumb свечи снятых монет, глубина, скорость. Цен не смотрю."""
from lib import *
KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}
for s, u in KR.items():
    al = get(f"{u}/market/all", isDetails="true") or []; k = [m["market"][4:] for m in al if m["market"].startswith("KRW-")]; print(s, "KRW рынков", len(k), "пример", al[0])
    for c in ("BTC", "AVNT", "LUNA", "HIFI", "XEM", "BTG", "STMX", "AERGO", "SRM", "GLM", "STRAX", "MED", "BLUR", "OM", "MANTRA", "SBD", "FTT", "WEMIX", "PCI", "HUNT", "REP", "NKN", "CTC", "TT", "MFT", "WAVES", "AHT", "GAL", "MATIC", "RNDR", "EOS"):
        r = S.get(f"{u}/candles/minutes/60", params=dict(market=f"KRW-{c}", count=3), timeout=20); q = S.get(f"{u}/candles/minutes/60", params=dict(market=f"KRW-{c}", count=3, to="2025-03-01T00:00:00Z" if s == "upbit" else "2025-03-01 00:00:00"), timeout=20)
        f = lambda r: (r.status_code, (lambda d: [x["candle_date_time_utc"] for x in d][:1] if isinstance(d, list) else str(d)[:80])(r.json()) if r.status_code == 200 else r.text[:70]); print("  ", c, c in k, f(r), f(q)); time.sleep(.25)
    r = S.get(f"{u}/candles/minutes/60", params=dict(market="KRW-BTC", count=3, to="2022-03-01T00:00:00Z" if s == "upbit" else "2022-03-01 00:00:00"), timeout=20); print(s, "глубина 2022:", r.text[:400]); print({a: b for a, b in r.headers.items() if "rem" in a.lower()})
t = time.time(); n = 0
for i in range(60): r = S.get(KR["upbit"]+"/candles/minutes/60", params=dict(market="KRW-XRP", count=200), timeout=20); n += r.status_code == 200
print("60 запросов upbit за %.1f с, ок %d" % (time.time()-t, n)); t = time.time(); n = 0
for i in range(60): r = S.get(KR["bithumb"]+"/candles/minutes/60", params=dict(market="KRW-XRP", count=200), timeout=20); n += r.status_code == 200
print("60 запросов bithumb за %.1f с, ок %d" % (time.time()-t, n))
