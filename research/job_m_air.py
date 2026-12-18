"""КАРТА-1 №1 (17.12): раздачи Binance новых токенов (HODLer Airdrops, Launchpool, Megadrop) → шорт перпа Gate 3 / 7 / 14 дней.

Почему: получатели бесплатных монет хотят (а фермеры — обязаны по своей модели) продать; новые токены с малым обращением
и большой будущей эмиссией. Отличие от журнала: листинги СТАРЫХ монет на Binance уже были (H8, E5, E6, E7) — здесь только
НОВЫЕ токены из раздач. OKX-раздачи (F04) копятся в охоте и событий почти нет.

ПРЕДРЕГИСТРАЦИЯ (до данных):
  Событие — пост в Telegram-канале Binance (время поста), где в первых 400 знаках «HODLer Airdrops», «Launchpool» или
  «Megadrop» и слова «introducing / will list / will launch». Тикер — первый «(ТИКЕР)» в тексте, у которого есть перп Gate.
  Монета — один раз (первый пост). Вход — открытие первой часовой свечи перпа Gate, начавшейся не раньше чем через 1 ч после
  поста; если перпа нет в течение 72 ч — событие пропускается. Выход — открытие свечи через 3 / 7 / 14 дней. Без стопа.
  Мера — ход в нашу сторону (шорт) СВЕРХ BTC. Итог — шорт после 0,4% издержек на круг и фактического фандинга Gate
  (шорт получает положительную ставку и платит отрицательную). t по неделям. 3 проверки (по сроку), все типы раздач вместе.
v2 (17.12, 21:50): первый прогон (air_*) упал по данным, а не по идее — часовая история Gate хранится ~1 год, поэтому 82 из 95
  раздач «без перпа» и на поиске 5 случаев. v2 (новые id air2_*, +3 проверки в поправку): вход — открытие первой 4-часовой свечи
  перпа Gate, начавшейся не раньше чем через 1 ч после поста (4-ч история ~4 года); выход — открытие 4-ч свечи через 3/7/14 дн.
  Остальное без изменений. Вердикты air_* остаются в журнале («мало случаев»).
"""
import re, time, datetime as dt
import mapkit as K
import job_hunt as JH

COST = 0.004
HS = {"air2_3d": 3, "air2_7d": 7, "air2_14d": 14}
PLAN = {"№": [1], "проверок": 3, "что": "v2: раздачи Binance новых токенов → шорт 3/7/14 дн по 4-ч свечам Gate, сверх BTC, после издержек и фандинга"}
SINCE = int(dt.datetime(2023, 1, 1, tzinfo=dt.timezone.utc).timestamp())

def kind(body):
    T = body[:400].lower()
    if not re.search(r"introduc|will list|will launch|launches|is live", T): return None
    if re.search(r"result|complet|conclud|ended|distribution of|reminder", T): return None
    if "hodler airdrop" in T: return "HODLer"
    if "launchpool" in T: return "Launchpool"
    if "megadrop" in T: return "Megadrop"
    return None

def main(out):
    t_start = time.time()
    JH.HIST_FROM = SINCE
    posts = JH.upbit_tg("binance_announcements", "binance") or []
    K.log("постов Binance:", len(posts), "самый старый:", time.strftime("%d.%m.%Y", time.gmtime(min((p[0] for p in posts), default=0))))
    gc = {x["name"][:-5] for x in K.contracts()}
    ev, seen, kinds = [], set(), {}
    for t, _, body in sorted(posts):
        k = kind(body)
        if not k: continue
        kinds[k] = kinds.get(k, 0) + 1
        tick = None
        for x in re.findall(r"\(([A-Z0-9]{2,12})\)", body[:600]):
            if x in gc and x not in JH.STOP: tick = x; break
        if not tick or tick in seen: continue
        seen.add(tick); ev.append((t, tick, k, body[:120].replace("\n", " ")))
    K.log("постов о раздачах по типам:", kinds, "событий с перпом Gate:", len(ev))
    now = time.time()
    btc = K.fut_candles("BTC_USDT", "4h", SINCE - 86400, now)
    rows = {h: [] for h in HS}; detail = []
    for t, tick, k, title in ev:
        e = -(-(int(t) + 3600) // 14400) * 14400                     # первая 4-ч свеча, начавшаяся ≥ 1 ч после поста
        c = K.fut_candles(f"{tick}_USDT", "4h", e - 14400, e + 15 * 86400 + 14400)
        first = min((x for x in c if x >= e), default=None)
        if first is None or first - e > 72 * 3600:
            detail.append({"монета": tick, "тип": k, "пост": time.strftime("%d.%m.%Y %H:%M", time.gmtime(t)), "пропуск": "перпа Gate нет 72 ч"}); continue
        p0 = c[first][0]; b0 = (btc.get(first) or (None,))[0]
        F = K.funding(f"{tick}_USDT", first, first + 15 * 86400)
        d = {"монета": tick, "тип": k, "пост": time.strftime("%d.%m.%Y %H:%M", time.gmtime(t)), "вход": time.strftime("%d.%m %H:%M", time.gmtime(first))}
        for hid, D in HS.items():
            x = first + D * 86400
            if x + 14400 > now or x not in c or not b0 or x not in btc: continue
            r = c[x][0] / p0 - 1; rb = btc[x][0] / b0 - 1
            fu = K.fund_sum(F, first, x)
            rows[hid].append((first, -(r - rb), -r - COST + fu)); d[hid] = round(-100 * r, 1)
        detail.append(d)
    allt = sorted(r[0] for h in rows for r in rows[h])
    if not allt:
        K.save(out, "m_air", PLAN, [], {"ошибка": "нет событий", "события": detail}); return
    cut = allt[0] + K.CUT * (allt[-1] - allt[0])
    tests = [K.test(hid, 1, f"Раздача Binance → шорт {HS[hid]} дн", rows[hid], cut, period=7 * 86400, side="шорт")
             for hid in HS]
    K.save(out, "m_air", PLAN, tests, {"событий": len(ev), "по_типам": kinds, "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)),
                                       "события": detail[-200:], "секунд": round(time.time() - t_start)})

if __name__ == "__main__":
    main("out/m_air")
