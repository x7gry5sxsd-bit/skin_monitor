"""SC-v2: повторная проверка сценарного движка (research/sc_val.py v2, протокол аудита 12.12) на свечах Gate 1 ч,
15.01–25.11.2026 — тот же период, что в первой проверке. Данные собираются заново из API Gate (g1h.pkl в репозиторий не попал).
Ограничение: только перпы, которые торгуются сейчас (снятые за период Gate API не отдаёт) — это записывается в итог."""
import json, os, sys, time
import numpy as np, requests

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
T0, T1 = 1768435200 - 31 * 86400, 1795564800 + 4 * 86400
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"

def candles(c):
    out = []; a = T0
    while a < T1:
        b = min(T1, a + 1900 * 3600)
        for k in range(3):
            try:
                r = S.get(f"{GATE}/candlesticks", params={"contract": c, "interval": "1h", "from": a, "to": b}, timeout=25)
                d = r.json() if r.status_code == 200 else []
                break
            except Exception:
                d = []; time.sleep(2)
        out += [(int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0)) for x in d if isinstance(x, dict)]
        a = b + 3600; time.sleep(0.12)
    out = sorted(set(out))
    return np.array(out, dtype=float) if len(out) > 1200 else None

def main(out):
    os.makedirs(out, exist_ok=True)
    cs = [x["name"] for x in S.get(f"{GATE}/contracts", timeout=30).json() if x.get("name", "").endswith("_USDT")]
    D = {}; t = time.time()
    for c in cs:
        if time.time() - t > 2.5 * 3600: break
        a = candles(c)
        if a is not None: D[c] = a
    os.environ.setdefault("SC_PAIRS", "16000")
    import sc_val
    sc_val.T0, sc_val.T1 = 1768435200, 1795564800
    res = sc_val.main(D)
    info = {"контрактов_сейчас": len(cs), "с_историей_>1200ч": len(D), "сек_загрузка": int(time.time() - t),
            "ограничение": "только перпы, торгуемые сейчас (ошибка выжившего); первая проверка — g1h.pkl неизвестного состава"}
    for H in (24, 72):
        rows = res.get(H) or []
        info[f"прогнозов_{H}ч"] = len(rows)
        r = res.get(f"res{H}") or {}
        info[f"итог_{H}ч"] = {" | ".join(str(x) for x in k): v for k, v in r.items()}
    json.dump(info, open(f"{out}/sc_v2.json", "w"), ensure_ascii=False, indent=1, default=str)
