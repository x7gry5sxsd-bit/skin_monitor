"""ЛАБ-1б (14.12): одна дополнительная проверка, зафиксированная ДО взгляда на закрытую часть.
На поиске (до 13.11.2024) Л2 «после всплеска просмотров Википедии монета отстаёт» оказалась НАОБОРОТ: шорт пары терял
3,8–11% (t −2,2…−2,4). Новая гипотеза из поиска: всплеск внимания = продолжение. Вариант выбран по поиску заранее:
просмотры ≥ ×3 к медиане 30 дн → ЛОНГ монеты сверх BTC 14 дн, издержки 0,4%. Проверяется ОДИН раз на закрытой части
(с 13.11.2024). Порог t ≥ 2,6. Устойчивость: медиана, доля в плюсе, без 3 лучших сделок, без мемкоинов."""
import json, os, time
import job_lab as J

CUT = J.ts("2024-11-13")
MEMES = {"DOGE", "SHIB", "PEPE", "BONK", "FLOKI", "TRUMP"}

def main(out):
    os.makedirs(out, exist_ok=True)
    btc = J.daily("BTC"); tr = []
    for c, a in J.WIKI.items():
        if c == "BTC": continue
        v = J.wiki(a); px = J.daily(c) if v else {}
        if len(v) < 200 or len(px) < 200: continue
        ds = sorted(v); busy = 0
        for i in range(30, len(ds)):
            d = ds[i]
            if d < busy: continue
            base = sorted(v[x] for x in ds[i - 30:i])[15]
            if base < 300 or v[d] < 3 * base: continue
            e = d + J.DAY
            r, rb = J.ret_close(px, e, e + 14 * J.DAY), J.ret_close(btc, e, e + 14 * J.DAY)
            if r is None or rb is None: continue
            tr.append({"r": (r - rb) - 0.004, "k": e // (7 * J.DAY), "t": e, "c": c}); busy = e + 14 * J.DAY
        time.sleep(0.1)
    srch = [x for x in tr if x["t"] < CUT]; chk = [x for x in tr if x["t"] >= CUT]
    rs = sorted(x["r"] for x in chk)
    res = {"гипотеза": "всплеск просмотров Википедии ≥ ×3 → лонг монеты сверх BTC 14 дн (продолжение внимания)",
           "поиск_для_сверки": J.stats(srch), "ПРОВЕРКА_закрытой_части_один_раз": J.stats(chk),
           "медиана_проверки_%": round(100 * rs[len(rs) // 2], 2) if rs else None,
           "без_3_лучших": J.stats(sorted(chk, key=lambda x: x["r"])[:-3]) if len(chk) > 8 else None,
           "без_мемкоинов": J.stats([x for x in chk if x["c"] not in MEMES]),
           "сделки_проверки": [{"c": x["c"], "дата": time.strftime("%Y-%m-%d", time.gmtime(x["t"])), "r_%": round(100 * x["r"], 1)} for x in chk]}
    s = res["ПРОВЕРКА_закрытой_части_один_раз"]
    res["вердикт"] = ("✅ прошла" if s and s["ср_%"] > 0 and s["t"] >= J.T_PASS else "⏳ знак тот же, t < 2,6" if s and s["ср_%"] > 0 else "❌ не прошла")
    json.dump(res, open(f"{out}/01_summary.json", "w"), ensure_ascii=False, indent=1)
