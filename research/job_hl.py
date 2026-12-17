"""СБОР ВПЕРЁД №10 (17.12): список лучших кошельков Hyperliquid для бота (xfwd раз в час смотрит их позиции).

Таблица лидеров Hyperliquid большая (десятки МБ) — на сервере бота (512 МБ) её не читаем: здесь, на GitHub, раз в сутки
выбираю кошельки и кладу короткий список в research-results/fwd/hl_top.json.
Выбор (записан заранее, без заглядывания вперёд — позиции смотрятся ПОСЛЕ даты выбора): счёт ≥ $100 тыс., прибыль за месяц > 0
и за всё время > 0; 150 лучших по прибыли за месяц. Отдельно — 50 худших за месяц со счётом ≥ $100 тыс. (для сравнения «умные
против проигрывающих»). Дата выбора пишется: проверка будет только на позициях после неё.
"""
import json, os, time
import requests

URL = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"

def perf(row, win):
    for w, d in row.get("windowPerformances") or []:
        if w == win:
            try: return float(d.get("pnl") or 0)
            except Exception: return 0.0
    return 0.0

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time()
    r = requests.get(URL, timeout=120, headers={"User-Agent": "Mozilla/5.0"})
    rows = (r.json() or {}).get("leaderboardRows") or []
    print("строк в таблице лидеров:", len(rows), f"{len(r.content) / 1e6:.1f} МБ")
    big = [x for x in rows if float(x.get("accountValue") or 0) >= 1e5]
    good = sorted([x for x in big if perf(x, "month") > 0 and perf(x, "allTime") > 0], key=lambda x: -perf(x, "month"))[:150]
    bad = sorted([x for x in big if perf(x, "month") < 0], key=lambda x: perf(x, "month"))[:50]
    def pack(x):
        return {"a": x["ethAddress"], "acc": round(float(x.get("accountValue") or 0)), "m": round(perf(x, "month")), "all": round(perf(x, "allTime"))}
    res = {"t": int(time.time()), "выбор": time.strftime("%d.%m.%Y %H:%M UTC", time.gmtime()), "строк": len(rows), "крупных": len(big),
           "лучшие": [pack(x) for x in good], "худшие": [pack(x) for x in bad], "секунд": round(time.time() - t0)}
    json.dump(res, open(os.path.join(out, "hl_top.json"), "w"), ensure_ascii=False, indent=0)
    print("лучших:", len(good), "худших:", len(bad))
