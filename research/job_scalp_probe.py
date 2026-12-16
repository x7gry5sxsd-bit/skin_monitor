"""СКАЛЬП-2, шаг 0 (16.12): разведка данных стакана и сделок Gate для честной проверки скальпа. Ничего не считает — только
скачивает начало файлов и записывает формат, размер и доступность, чтобы следующая задача (сама проверка) была написана
точно под данные, а не вслепую.
Источники: (1) архив Gate download.gatedata.org — futures_usdt/{orderbooks,trades}/ГГГГММ/МОНЕТА-ГГГГММ.csv.gz;
(2) Tardis — бесплатные файлы за 1-е число месяца (incremental_book_L2, trades, book_snapshot_25) по фьючерсам Gate.
Читаю только первые ~2 МБ каждого файла (полные файлы гигабайтные)."""
import json, os, time, zlib
import requests

S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
COINS = ["BTC", "ETH", "SOL", "DOGE", "WIF", "TRUMP", "PEPE", "SUI"]
MONTHS = ["202611", "202610", "202606"]

def head(url, nbytes=2_000_000, nlines=25):
    out = {"url": url}
    try:
        r = S.get(url, stream=True, timeout=60)
        out["http"] = r.status_code; out["размер_МБ"] = round(int(r.headers.get("Content-Length") or 0) / 1e6, 1)
        if r.status_code != 200: return out
        d = zlib.decompressobj(16 + zlib.MAX_WBITS); buf = b""; got = 0
        for ch in r.iter_content(65536):
            got += len(ch); buf += d.decompress(ch)
            if got >= nbytes or buf.count(b"\n") > 5000: break
        r.close()
        lines = buf.decode("utf-8", "replace").splitlines()
        out["строки"] = lines[:nlines]; out["строк_в_начале"] = len(lines)
        if len(lines) > 2:
            try:
                ts = [float(x.split(",")[0]) for x in lines[1:200] if x and x[0].isdigit()]
                if len(ts) > 2: out["секунд_в_начале"] = round((max(ts) - min(ts)) / (1000 if ts[0] > 1e12 else 1), 1)
            except Exception: pass
    except Exception as e:
        out["ошибка"] = str(e)[:150]
    return out

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time(); res = {"gate": [], "tardis": []}
    for m in MONTHS:
        for c in COINS[:4] if m != MONTHS[0] else COINS:
            for ty in ("orderbooks", "trades"):
                res["gate"].append(head(f"https://download.gatedata.org/futures_usdt/{ty}/{m}/{c}_USDT-{m}.csv.gz"))
    for d in ("2026/12/01", "2026/11/01"):
        for c in ("BTC_USDT", "SOL_USDT", "WIF_USDT"):
            for ty in ("incremental_book_L2", "trades", "book_snapshot_25", "quotes"):
                res["tardis"].append(head(f"https://datasets.tardis.dev/v1/gate-io-futures/{ty}/{d}/{c}.csv.gz"))
    res["итог"] = {"gate_доступно": sum(1 for x in res["gate"] if x.get("http") == 200), "gate_всего": len(res["gate"]),
                   "tardis_доступно": sum(1 for x in res["tardis"] if x.get("http") == 200), "tardis_всего": len(res["tardis"]),
                   "секунд": round(time.time() - t0)}
    json.dump(res, open(os.path.join(out, "01_probe.json"), "w"), ensure_ascii=False, indent=1)
    print(res["итог"])
