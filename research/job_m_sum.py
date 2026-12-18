"""КАРТА-1: сводка ночной проверки (запускается последней, после всех заданий job_m_*).

Порог — Бонферрони на ВСЕ проверки журнала: «проверок_всего» из dir/registry.json (поиск направления, включая охоту,
«Базар», скальп) + объявленные в планах числа проверок всех заданий карты (включая упавшие — порог от этого только строже).
Закрытые 30% показываются только у проверок, прошедших поиск; у остальных выбрасываются (смотрим один раз).
"""
import json, os, time, glob
from statistics import NormalDist
import requests

DIR_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/dir/registry.json"
JOBS = {"m_air": [1], "m_xs": [2, 3, 4, 9], "m_cbp": [5], "m_usdt": [6], "m_opt": [7, 15], "m_soc": [8], "m_mac": [17, 18]}
# (17.12, 21:50) v2 для m_air, m_cbp, m_usdt, m_opt и NQ/DXY в m_mac: первый прогон упёрся в историю Gate (часовая ~1 год) —
# новые id, проверки первого прогона остаются в счёте (порог только строже). (18.12) m_opt v3: RR/BF — граница по своему ряду, +4.
PLANNED = {"m_air": 3 + 3, "m_xs": 8, "m_cbp": 8 + 8, "m_usdt": 6 + 6, "m_opt": 6 + 6 + 4, "m_soc": 4, "m_mac": 6 + 3}
NAMES = {1: "Раздачи Binance новых токенов → шорт", 2: "Межмонетный разворот/моментум (портфель)", 3: "«Лотерейные» монеты (портфель)",
         4: "Скачки внутри дня (портфель)", 5: "Премия Coinbase", 6: "Корейская премия на USDT", 7: "Опционы Deribit: перекос улыбки",
         8: "Внимание в соцсетях (Santiment)", 9: "Трендовый фактор CTREND (портфель)", 10: "Hyperliquid: позиции лучших кошельков",
         11: "Инсайдеры перед листингом", 12: "Гамма дилеров опционов", 13: "Памп-каналы Telegram", 14: "Ребалансы индексов и ETF",
         15: "Срочная структура фьючерсов (базис)", 16: "Очередь выхода из стейкинга ETH", 17: "Nasdaq и доллар → BTC",
         18: "Календарь (начало месяца, понедельник)"}
NOT_TESTED = {10: "копит данные: сбор вперёд в боте с 17.12 (истории позиций нет)",
              11: "уже было: E7 «утечка перед анонсами Binance» ❌ — не повторяю",
              12: "копит данные: сбор вперёд в боте с 17.12 (истории открытого интереса по страйкам нет); экспирации — M9 ❌",
              13: "не проверено: нет списка открытых памп-каналов с историей — источника нет",
              14: "не проверено: ребалансов CoinDesk 20 / Bitwise — единицы, машиночитаемой истории нет",
              16: "копит данные: сбор вперёд в боте с 17.12 (истории очереди бесплатно нет)"}
MIN_N, MIN_NC = 20, 10

def verdict(t, thr):
    s, c = t.get("поиск"), t.get("закрытые")
    ok = bool(s and s["n"] >= MIN_N and s["мера_%"] > 0 and s["t"] >= thr and s["итог_%"] > 0
              and all((x or 0) > 0 for x in s.get("половины_%") or [0]))
    if ok:
        okc = bool(c and c["n"] >= MIN_NC and c["мера_%"] > 0 and c["t"] >= 2 and c["итог_%"] > 0)
        v = "✅ прошло" if okc else ("⏳ прошло поиск, закрытых мало" if (c and c["n"] < MIN_NC) or not c else "❌ не подтвердилось на закрытых 30%")
    else:
        c = None
        if not s or s["n"] < MIN_N: v = f"❌ мало случаев ({s['n'] if s else 0})"
        elif s["t"] >= 2 and s["мера_%"] > 0 and s["итог_%"] > 0: v = "кандидат: на поиске t ≥ 2, но ниже порога"
        else: v = f"❌ провалено на поиске (t {s['t']}, итог {s['итог_%']:+.2f}%)"
    flag = None
    if s and (s["t"] > 8 or abs(s["итог_%"]) > 5):
        flag = "⚠️ слишком хорошо/плохо — перепроверить вручную"
    return v, c, flag

def main(out):
    os.makedirs(out, exist_ok=True); root = os.path.dirname(out)
    try: dr = requests.get(DIR_URL, timeout=30).json()
    except Exception: dr = {}
    base = int(dr.get("проверок_всего") or 748)
    N = base + sum(PLANNED.values()); thr = round(NormalDist().inv_cdf(1 - 0.025 / N), 2)
    tests, jobs = [], {}
    for j in JOBS:
        p = os.path.join(root, j, "result.json")
        if not os.path.exists(p):
            jobs[j] = "нет результата (задание упало или не успело)"; continue
        r = json.load(open(p))
        if not r.get("tests"):
            jobs[j] = "без проверок: " + str((r.get("данные") or {}).get("ошибка") or "?"); continue
        jobs[j] = f"ок, проверок {len(r['tests'])}"
        for t in r["tests"]:
            v, c, flag = verdict(t, thr)
            t = dict(t); t["закрытые"] = c; t["вердикт"] = v; t["флаг"] = flag; t["задание"] = j
            tests.append(t)
    by = {}
    for n in range(1, 19):
        tt = [t for t in tests if t["№"] == n]
        if n in NOT_TESTED and not tt:
            st = "копит данные" if NOT_TESTED[n].startswith("копит") else ("уже было" if NOT_TESTED[n].startswith("уже") else "не проверено")
            by[n] = {"название": NAMES[n], "итог": st, "почему": NOT_TESTED[n], "проверки": []}; continue
        if not tt:
            jb = [j for j, ns in JOBS.items() if n in ns]
            by[n] = {"название": NAMES[n], "итог": "ошибка", "почему": "; ".join(jobs.get(j, "?") for j in jb), "проверки": []}; continue
        vs = [t["вердикт"] for t in tt]
        st = ("прошло" if any(v.startswith("✅") for v in vs) else "ждёт закрытых" if any(v.startswith("⏳") for v in vs)
              else "кандидат" if any(v.startswith("кандидат") for v in vs) else "провалено")
        best = max(tt, key=lambda t: (t.get("поиск") or {}).get("t", -99))
        by[n] = {"название": NAMES[n], "итог": st, "лучшая": best["id"], "проверки": [t["id"] for t in tt]}
    reg = {"t": int(time.time()), "порог_t": thr, "проверок_всего": N, "из_них_журнал_до_карты": base, "карта": sum(PLANNED.values()),
           "задания": jobs, "направления": by, "проверки": tests}
    json.dump(reg, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False, indent=1)
    lines = [f"КАРТА-1 — итог ночи ({time.strftime('%d.%m %H:%M', time.gmtime(time.time() + 3 * 3600))} МСК). Порог t {thr} "
             f"(Бонферрони на {N} проверок: {base} журнала + {sum(PLANNED.values())} карты)."]
    for n in range(1, 19):
        b = by[n]; lines.append(f"№{n} {b['название']}: {b['итог']}" + (f" — {b['почему']}" if b.get("почему") else ""))
        for t in [t for t in tests if t["№"] == n]:
            s = t.get("поиск") or {}
            lines.append(f"   {t['id']}: {t['вердикт']}; поиск n {s.get('n')}, мера {s.get('мера_%')}%, t {s.get('t')}, итог {s.get('итог_%')}%"
                         + (f"; закрытые n {t['закрытые']['n']}, итог {t['закрытые']['итог_%']}%, t {t['закрытые']['t']}" if t.get("закрытые") else "")
                         + (f" {t['флаг']}" if t.get("флаг") else ""))
    open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines))
    print("\n".join(lines))

if __name__ == "__main__":
    main("out/map")
