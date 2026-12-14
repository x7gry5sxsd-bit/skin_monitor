"""ПС на истории v2 (13.12, исправлено время contract_stats): гипотезы психологии xpsy, которые считаются без новостей — ПС3/ПС3з (ловушки толпы), ПС6/ПС6з
(поглощение), ПС8в/ПС8н (проколы суток), ПС10 (истощение). ТЕ ЖЕ функции xpsy.candle_feats / crowd_feats / detect, что на сервере
(формулы предрегистрированы 12.12 до данных). Gate перпы (120 самых ликвидных сейчас — ошибка выжившего записывается), 1 ч свечи и
contract_stats за ~180 дней. Вход — открытие следующего часа; итог в ожидаемую сторону за 4/24/72 ч, сверх BTC, минус 0,4%.
Пауза 24 ч на монету × гипотезу (как на сервере). Контроль: случайные часы тех же монет, та же сторона. Подбор — первые 60%
времени, проверка — последние 40%. Порог: на проверке плюс, t ≥ 2,5 и лучше контроля (11 кодов × 3 горизонта = 33 проверки)."""
import json, os, random, statistics as st, sys, time, types
import requests

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
class _App:                                                 # заглушка Flask: на серверах GitHub flask не ставится
    def route(self, *a, **k): return lambda f: f
fl = types.ModuleType("flask"); fl.jsonify = lambda *a, **k: None; fl.request = types.SimpleNamespace(args={})
sys.modules.setdefault("flask", fl)
mm = types.ModuleType("mm_scanner"); mm.app = _App(); mm.STATS_TOKEN = "x"
xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
os.environ["XPS_ON"] = "0"
import xpsy                                                 # noqa: E402

GATE = "https://api.gateio.ws/api/v4/futures/usdt"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
DAYS = 180; COST = 0.004; HOR = (4, 24, 72)

def get(path, **p):
    for k in range(4):
        try:
            r = S.get(f"{GATE}/{path}", params=p, timeout=25)
            if r.status_code == 200: return r.json()
        except Exception:
            pass
        time.sleep(1 + k)
    return []

def candles(c, t0, t1):
    out = {}; a = t0
    while a < t1:
        b = min(t1, a + 1900 * 3600)
        for x in get("candlesticks", contract=c, interval="1h", **{"from": a, "to": b}) or []:
            if isinstance(x, dict): out[int(x["t"])] = (float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("sum") or 0))
        a = b + 3600; time.sleep(0.1)
    ts = sorted(out)
    return {"t": ts, "o": [out[t][0] for t in ts], "h": [out[t][1] for t in ts], "l": [out[t][2] for t in ts],
            "c": [out[t][3] for t in ts], "v": [out[t][4] for t in ts]}

def cstats(c, t0, t1):
    out = {}; a = t0
    while a < t1:
        b = min(t1, a + 900 * 3600)
        for x in get("contract_stats", contract=c, interval="1h", limit=1000, **{"from": a, "to": b}) or []:
            if isinstance(x, dict): out[int(x["time"])] = x
        a = b + 3600; time.sleep(0.1)
    return [out[t] for t in sorted(out)]

def fwd(d, i, side, btc, h):
    """Итог в ожидаемую сторону: вход по открытию бара i, выход по открытию бара i+h; сверх BTC; минус издержки."""
    if i + h >= len(d["t"]) or d["t"][i + h] - d["t"][i] != h * 3600: return None
    r = d["o"][i + h] / d["o"][i] - 1
    b = btc.get(d["t"][i]), btc.get(d["t"][i + h])
    if b[0] and b[1]: r = (1 + r) / (b[1] / b[0]) - 1
    return side * r - COST

def main(out):
    os.makedirs(out, exist_ok=True); t_start = time.time()
    now = int(time.time()) // 3600 * 3600; t0 = now - DAYS * 86400
    tk = get("tickers")
    coins = [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
             if x["contract"].endswith("_USDT") and x["contract"] not in ("BTC_USDT",)][:120]
    b = candles("BTC_USDT", t0 - 10 * 86400, now)
    btc = dict(zip(b["t"], b["o"]))
    res = []; ctrl = []; rnd = random.Random(5); done = 0; offs = {}
    for c in coins:
        if time.time() - t_start > 4.8 * 3600: break
        d = candles(c, t0 - 10 * 86400, now)
        rows = cstats(c, t0 - 10 * 86400, now)
        if len(d["t"]) < 24 * 30 or len(rows) < 24 * 20: continue
        # v2 (13.12): время строки contract_stats → момент, который она описывает (по mark_price к закрытию свечи).
        # v1 считала строку time=T состоянием в T, а по всем монетам это состояние в T+1 ч → заглядывание на час вперёд.
        cl = {t + 3600: x for t, x in zip(d["t"], d["c"])}; best = None
        for off in (-3600, 0, 3600, 7200):
            er = sorted(abs(float(x["mark_price"]) / cl[int(x["time"]) + off] - 1) for x in rows
                        if x.get("mark_price") and float(x["mark_price"]) > 0 and int(x["time"]) + off in cl)
            if len(er) > 100 and (best is None or er[len(er) // 2] < best[1]): best = (off, er[len(er) // 2])
        if not best or best[1] > 0.003: continue
        offs[c] = best
        rows = [dict(x, time=int(x["time"]) + best[0]) for x in rows]
        done += 1
        ri = 0; cool = {}
        for i in range(24 * 9, len(d["t"]) - 1):
            th = d["t"][i] + 3600                                      # «сейчас» — конец закрытой свечи i
            if d["t"][i] < t0: continue
            sl = {k: d[k][i - 24 * 9 + 1:i + 1] for k in ("t", "o", "h", "l", "c", "v")}
            k = xpsy.candle_feats(sl, th)
            if not k: continue
            while ri < len(rows) and int(rows[ri]["time"]) <= th: ri += 1
            cr = xpsy.crowd_feats(rows[max(0, ri - 170):ri], th)
            x = {"candle": k, "news": None, "crowd": cr, "fund": None, "closes": list(sl["c"][-60:])}
            for code, vals in xpsy.detect(c, x, th):
                if th - cool.get(code, 0) < 86400: continue
                cool[code] = th
                side = xpsy.HYP[code][1]
                res.append({"code": code, "c": c, "t": th, **{f"r{h}": fwd(d, i + 1, side, btc, h) for h in HOR}})
            if rnd.random() < 0.02:                                     # контроль: случайные часы, обе стороны
                for side in (1, -1):
                    ctrl.append({"side": side, "t": th, "c": c, **{f"r{h}": fwd(d, i + 1, side, btc, h) for h in HOR}})
    cut = t0 + int(DAYS * 0.6) * 86400
    def stat(xs):
        xs = [x for x in xs if x is not None]
        if len(xs) < 5: return None
        m = st.mean(xs); sd = st.stdev(xs)
        return {"n": len(xs), "ср_%": round(m * 100, 2), "t": round(m / (sd / len(xs) ** 0.5), 2) if sd > 0 else None,
                "в_плюсе_%": round(sum(x > 0 for x in xs) / len(xs) * 100)}
    def nonover(rows, h, key):
        """Только неперекрывающиеся окна горизонта h по каждой монете (иначе t завышен: 72 ч при паузе 24 ч)."""
        out, last = [], {}
        for r in sorted(rows, key=lambda r: r["t"]):
            k = r.get(key)
            if r["t"] - last.get(k, -10 ** 12) >= h * 3600:
                out.append(r); last[k] = r["t"]
        return out
    summ = {}
    for code in sorted({r["code"] for r in res}):
        side = xpsy.HYP[code][1]; g0 = [r for r in res if r["code"] == code]
        cc0 = [r for r in ctrl if r["side"] == side]
        summ[f"{code} {xpsy.HYP[code][0]} ({'лонг' if side > 0 else 'шорт'})"] = {
            f"{h}ч": (lambda g, cc: {"подбор": stat([r[f"r{h}"] for r in g if r["t"] < cut]), "проверка": stat([r[f"r{h}"] for r in g if r["t"] >= cut]),
                                     "контроль_проверка": stat([r[f"r{h}"] for r in cc if r["t"] >= cut])})(nonover(g0, h, "c"), nonover(cc0, h, "c"))
            for h in HOR}
    passed = []
    for k, v in summ.items():
        for h, x in v.items():
            p, cc = x["проверка"], x["контроль_проверка"]
            if p and (x["подбор"] or {}).get("ср_%", -1) > 0 and p["ср_%"] > 0 and (p["t"] or 0) >= 2.5 and (not cc or p["ср_%"] > cc["ср_%"]):
                passed.append(f"{k} {h}")
    json.dump({"монет": done, "дней": DAYS, "граница_подбор_проверка": time.strftime("%Y-%m-%d", time.gmtime(cut)),
               "событий": len(res), "прошли": passed, "сдвиги_статистики": offs, "версия": "v2: время contract_stats исправлено", "итог": summ, "сек": int(time.time() - t_start),
               "ограничение": "только перпы, торгуемые сейчас; новостные ПС1/ПС2/ПС4 здесь не проверяются (нет истории ленты)"},
              open(f"{out}/01_summary.json", "w"), ensure_ascii=False, indent=1)
