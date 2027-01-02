"""Тесты xsky: случай от входа «Быстрого», паспорт и стакан, костёр и «горит 4 часа», ответ только с причиной, сверка по свечам, Telegram выше порога, общая память без сумм, раздел, обвал. Числа приборов сверены с расчётом отдельно: step2/sky_g.py."""
import json, math, os, sys, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.update({k + "_ON": "0" for k in ("XDECIDE", "XPUPIL", "XSKY")})
NAMES = ("xfast", "xhelm", "xupbit", "xbest", "xmind", "xminute", "xcurio", "xlab")
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("sky"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xfast"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xpupil", "xsky"); old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xsky as K
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return K, mm
def model(th=-1., tp=2.): z = [[0.] * 54]; T = {str(N): dict(лонг=dict(w=z * 3, b=[0., -2., 1.]), шорт=dict(w=z * 3, b=[tp, 0., 1.]), верх=dict(w=z, b=[.5]), низ=dict(w=z, b=[1.]), размах=dict(w=z[0], b=math.log(.2))) for N in (4, 16, 96)}; S = dict(n=9, mu=[0.] * 54, lo=[-1e9] * 54, hi=[1e9] * 54, m=[0.] * 54, s=[1.] * 54, задачи=T, обычно={"96": [.66, .02, .32]}, срок_шорт=.006, срок_разброс=.07, порог=th); return dict(t=1, номер=1, сет={k: S for k in ("взлёт", "костёр", "горит4")}, голоса=[dict(имя="Сейчас: волна, 1 мин", n=90, говорил=.57, сбылось=.56)], память=dict(записей=90), суд_словами="первая модель")
class Resp:
    def __init__(s, d): s.d, s.status_code = d, 200
    def json(s): return s.d
class Sky(unittest.TestCase):
    def setUp(s):
        s.K, s.mm = load(); K = s.K; s.q = 1799200800 // 900 * 900; s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out); s.px = lambda c, t: 1 + .002 * math.sin(t / 5000 + len(c)); s.kv = lambda t: 1e8; s.kp = lambda t: 1400 * s.px("AAA", t); s.day = 0.; s.calls = []; s.hist = 800
        C = [f"C{i:02d}" for i in range(50)] + ["AAA", "BTC"]; s.G = {c: (1., 1.001, 1e7) for c in C}
        def get(u, **p):
            n = u.rsplit("/", 1)[-1]; s.calls.append(n); c = str(p.get("symbol", "")).replace("USDT", "")
            if n == "exchangeInfo": return {"symbols": [dict(symbol=x + "USDT", baseAsset=x, quoteAsset="USDT", contractType="PERPETUAL", status="TRADING", underlyingType="COIN") for x in C]}
            if n == "24hr": return [dict(symbol=x + "USDT", quoteVolume="9e6") for x in C]
            if n == "price": return [dict(symbol=x + "USDT", price=s.px(x, s.now)) for x in C]
            iv = {"15m": 900, "1h": 3600, "1d": 86400}.get(p.get("interval"), 900)
            if n in ("klines", "premiumIndexKlines"):
                e = (p["endTime"] + 1) // 1000 if "endTime" in p else s.q; e = e // iv * iv; m = min(p["limit"], s.hist if iv == 900 else 800); d = s.day if iv == 3600 and p["limit"] == 170 else 0.
                return [[t * 1000, 1, s.px(c, t + iv) * 1.004, s.px(c, t + iv) * .996, s.px(c, t + iv) * (1 + d * max(0, (t - e + 24 * 3600) / 86400)), 0, 0, 2e5 * iv / 900, 0, 0, 9e4 * iv / 900, 0] for t in range(e - iv * m, e, iv)]
            if n == "openInterestHist": return [{"sumOpenInterest": 1e6}] * 170
            if n in ("globalLongShortAccountRatio", "topLongShortPositionRatio"): return [{"longShortRatio": 1.5}] * p["limit"]
            if n == "fundingRate": return [{"fundingRate": "0.0001"}] * 3
            if n == "candlesticks": return [dict(t=t, h=s.px("AAA", t + 900) * 1.001, l=s.px("AAA", t + 900) * .999, c=s.px("AAA", t + 900)) for t in range(p["from"], p["to"] + 1, 900)]
            if n == "order_book": return {"bids": [dict(p="0.999", s=100), dict(p="0.99", s=5000)], "asks": [dict(p="1.001", s=100)]}
            if "contracts" in u: return {"quanto_multiplier": "1"}
            return []
        def web(u, params=None, timeout=0):
            p = params or {}
            if u.endswith("ticker/all") or u.endswith("/ticker"): return Resp([{"market": "KRW-" + c, "trade_price": 1400 * s.px(c, s.now) if c != "AAA" else s.kp(s.now), "acc_trade_price": sum(s.kv(t) for t in range(s.q - 86400, s.now // 900 * 900, 900)) if c == "AAA" else 1e9} for c in ("BTC", "AAA", "C01", "C02")] if "upbit" in u else [])
            if "/candles/" in u:
                iv = 60 * int(u.rsplit("/", 1)[-1]); e = s.K.calendar.timegm(time.strptime(p["to"], "%Y-%m-%dT%H:%M:%SZ")); return Resp([{"candle_date_time_utc": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)), "trade_price": s.kp(t + iv), "candle_acc_trade_price": sum(s.kv(x) for x in range(t, t + iv, 900))} for t in range((e - 1) // iv * iv, (e - 1) // iv * iv - iv * p["count"], -iv)])
            if "market/all" in u: return Resp([])
            return Resp({"data": []} if "bithumb" not in u else [])
        K.U.get = get; K.U.S = types.SimpleNamespace(get=web); K.time = types.SimpleNamespace(time=lambda: s.now, sleep=lambda x: None, strftime=time.strftime, gmtime=time.gmtime, strptime=time.strptime); s.now = s.q + 8; K.MODEL.update(model()); K.CACHE["мод_t"] = 9e12; s.keep = {k: sys.modules.get(k) for k in NAMES}; [sys.modules.pop(k, None) for k in NAMES]; s.F = types.ModuleType("xfast"); s.F.L = {"log": []}; sys.modules["xfast"] = s.F
    def tearDown(s): [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in s.keep.items()]
    def go(s, t): s.now = int(t); return s.K.step(s.now, s.G, s.post)
    def rise(s, c="AAA"): s.F.L["log"].append(dict(id=f"{c}-Е-1", в="Е", c=c, t=s.q + 4, px=1., час=.14, покупки=.47, tg=77))
    def test_surge_case(s):
        s.rise(); s.go(s.q + 30); g = s.K.L["случаи"][0]; s.assertEqual((g["сит"], g["ответ"], g["t"]), ("взлёт", "вниз", s.q)); s.assertEqual(len(g["x"]), 54); p = g["p"]["96"]; s.assertAlmostEqual(sum(p["шорт"]), 1, 3); s.assertAlmostEqual(p["размах"], .2, 3)
        P = g["паспорт"]; s.assertTrue(all(P[k] for k in ("знаем", "не_учёл", "причина", "видно", "похож", "ошибка"))); s.assertLessEqual(P["ставить"], .05); s.assertEqual(P["гости"], {"мировые события": None, "следы до новостей": None})
        b = s.K.L["стаканы"][0]; s.assertAlmostEqual(b["50"], .001, 4); s.assertGreater(b["1000"], b["230"]); s.assertGreaterEqual(b["230"], b["50"]); x, r = s.out[0]; s.assertEqual(r, 77); s.assertIn("Бумага", x); s.assertNotIn("Проверено", x); n = len(s.out); s.go(s.q + 50); s.assertEqual((len(s.K.L["случаи"]), len(s.out)), (1, n))
    def test_below_threshold_is_silent(s): s.K.MODEL.update(model(th=.9)); s.rise(); s.go(s.q + 30); s.assertEqual(s.K.L["случаи"][0]["громко"], 0); s.assertEqual(s.out, [])
    def test_no_model_or_young_coin(s):
        s.K.MODEL.clear(); s.rise(); s.go(s.q + 30); s.assertEqual(s.K.L["случаи"], []); s.assertIn("AAA-Е-1", s.K.L["пропуск"]); s.K.MODEL.update(model()); s.K.L["пропуск"] = {}; s.hist = 300; s.go(s.q + 60); s.assertEqual(s.K.L["случаи"], [])
    def fire(s, world=0.):
        """оборот Upbit ×20 с часа до q, цена там +9%, мир +world"""
        a = s.q - 3600; s.kv = lambda t: 2e9 if t >= a else 1e8; k = lambda t: max(0, min(1, (t - a) / 3600)); w = lambda c, t: 1 + .002 * math.sin(t / 5000 + len(c)); s.px = lambda c, t: w(c, t) * (1 + world * k(t) * (c == "AAA")); s.kp = lambda t: 1400 * (1 + .09 * k(t))
        for j in range(-4, 1): s.go(s.q + 900 * j + 8)
    def test_fire_waits_then_short(s):
        s.fire(); g = s.K.L["случаи"]; s.assertEqual([(x["сит"], x["ответ"]) for x in g], [("костёр", "ждём")]); s.assertEqual(s.out, []); s.assertTrue(g[0]["одна"]); s.assertIsNone(g[0]["паспорт"]["не_учёл"]); s.assertEqual(g[0]["паспорт"]["ставить"], 0)
        for j in range(1, 18): s.go(s.q + 900 * j + 8)
        h = s.K.L["случаи"][-1]; s.assertEqual((h["сит"], h["ответ"], h["t"]), ("горит4", "вниз", s.q + 14400)); s.assertEqual(h["паспорт"]["причина"], "Корея"); x, r = s.out[0]; s.assertIsNone(r); [s.assertIn(w, x) for w in ("AAA ВНИЗ", "Бумага", "гипотеза", "UTC+8", "Стоп")]; s.assertEqual([b["вид"] for b in s.K.L["стаканы"]], ["Корея"]); s.assertEqual(s.K.L["огонь"], {})
        t = h["t"]; s.px = lambda c, u: (.85 if c == "AAA" and u > t + 7200 else 1.); s.go(t + 86400 + 100); f = h["факт"]["96"]; s.assertEqual((f["шорт"], f["лонг"]), (1, 0)); s.assertAlmostEqual(f["итог"], .116 + (f["фандинг"] or 0), 5); y, r = s.out[-1]; s.assertEqual(r, 1); s.assertIn("взяли", y); s.assertIn("Бумага", y)
    def test_world_together_waits(s):
        s.fire(world=.085); s.assertFalse(s.K.L["случаи"][0]["одна"]); [s.go(s.q + 900 * j + 8) for j in range(1, 18)]; s.assertEqual({g["ответ"] for g in s.K.L["случаи"]}, {"ждём"}); s.assertEqual(s.out, [])
    def test_fire_goes_out(s): s.fire(); e = s.q + 3600; f = s.kv; s.kv = lambda t: f(t) if t < e else 1e8; [s.go(s.q + 900 * j + 8) for j in range(1, 18)]; s.assertEqual([g["сит"] for g in s.K.L["случаи"]], ["костёр"]); s.assertEqual(s.K.L["огонь"], {})
    def test_outcome_stop_first(s):
        g = dict(t=0, px=1., верх=1.02, низ=.98); K = [(900 * i, 1.0, 1.0, 1.0) for i in range(96)]; K[3] = (2700, 1.35, .80, 1.); o = s.K.outcome(g, 96, K); s.assertEqual((o["шорт"], o["лонг"], o["верх"], o["низ"]), (-1, 1, 1, 1)); s.assertEqual(o["конец"], 3600); s.assertIsNone(s.K.outcome(g, 96, K[:50]))
    def test_memory_has_no_money(s):
        s.F.L["log"] = [dict(id="AAA-Е-1", в="Е", c="AAA", t=1, px=1., счёт=101, факт=dict(t=9, итог=.1, почему="тейк"))]; H = types.ModuleType("xhelm"); H.L = dict(open=[], done=[dict(id="a", вид="взлёт", c="BBB", t=1, ставка={"простая": 50}, простая={"t": 5, "итог": .1, "$": 5., "почему": "тейк"}, стрелка={"t": 4, "итог": .05, "$": 2.5, "почему": "стрелка погасла"})]); sys.modules["xhelm"] = H; U = types.ModuleType("xupbit"); U.L = dict(done=[dict(coin="ZZZ", mode="live", pnl=5)], fev=[dict(src="upbit", coin="CCC", flag="взлёт оборота", t=1, r={"24ч": 1.5})]); sys.modules["xupbit"] = U
        r = s.mm.app.test_client().get("/sky/memory"); t = r.get_data(True); d = json.loads(t); s.assertEqual(r.status_code, 200); s.assertEqual(sorted({x["м"] for x in d["записи"]}), ["Быстрый", "Метки Кореи", "Счёт"]); [s.assertNotIn(w, t) for w in ("$", "ZZZ", "pnl", "счёт\":", "ставка")]
    def test_crash(s): s.day = -.12; s.go(s.q + 30); s.assertEqual(len(s.K.L["обвалы"]), 1); s.go(s.q + 3600 + 30); s.assertEqual(len(s.K.L["обвалы"]), 1)
    def test_section(s):
        with s.mm.app.test_request_context("/?t=S"): s.assertIn("молчу", s.K.section(s.now)); s.rise(); s.go(s.q + 30); s.K.L["метки"] = {"взлёт оборота": {"1h": [57, .0032, 3.6]}}; h = s.K.section(s.now)
        [s.assertIn(w, h) for w in ("AAA 🔻 вниз", "Тейк, стоп, срок", "Размах", "Новый максимум", "Обычно ниже", "Паспорт", "Рынок не учёл", "Сколько теряем на входе", "Кому верить", "Бумага")]; s.assertNotIn("Проверено", h); s.assertNotIn("None", h)
if __name__ == "__main__": unittest.main()
