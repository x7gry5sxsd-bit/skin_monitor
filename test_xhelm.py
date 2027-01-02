"""Тесты xhelm: признаки против расчёта руками, две руки, стрелка гаснет и выходит по следующей минуте, стоп и тейк, срок, предел шести, пропущенные минуты, вход из трёх модулей, сообщения, путь к цели, страница, защита. Без сети."""
import math, os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.update({k + "_ON": "0" for k in ("XDECIDE", "XPUPIL", "XHELM")})
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("helm"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdecide"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xpupil", "xhelm")
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper", "xfast", "xupbit", "xbdl")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xhelm as H
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return H, mm
class Helm(unittest.TestCase):
    def setUp(s):
        s.H, s.mm = load(); H = s.H; s.T = H.START + 600; s.P = {}; s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out); s.pay = lambda c, a, b: .0; s.buy = lambda t: .48; s.oi = lambda t: 1e6; s.px = lambda t: 1.; s.net = []
        def get(u, **p):
            s.net.append(u); n = u.rsplit("/", 1)[-1]
            if n == "exchangeInfo": return {"symbols": [dict(symbol=x + "USDT", baseAsset=x, quoteAsset="USDT", contractType="PERPETUAL", status="TRADING", underlyingType="COIN") for x in ("AAA", "BBB", "CCC")]}
            iv = {"1m": 60, "5m": 300, "1h": 3600}.get(p.get("interval"), 60)
            if n in ("klines", "premiumIndexKlines"):
                e = p["endTime"] // 1000; a = p["startTime"] // 1000 if "startTime" in p else e - iv * p["limit"]; sy = p["symbol"]; f = s.px if sy == "AAAUSDT" else lambda t: 1.
                if n[0] == "p": return [[t * 1000, 0, 0, 0, -.001] + [0] * 7 for t in range(-(-a // iv) * iv, e + 1, iv)]
                return [[t * 1000, f(t), max(f(t), f(t + iv)), min(f(t), f(t + iv)), f(t + iv), 0, 0, 6e4, 0, 0, 6e4 * s.buy(t), 0] for t in range(-(-a // iv) * iv, e + 1, iv)]
            if n == "openInterestHist": return [{"timestamp": t * 1000, "sumOpenInterest": s.oi(t)} for t in range(p["startTime"] // 300000 * 300, p["endTime"] // 1000 + 1, 300)]
            if n == "candlesticks": return [dict(t=t, o=s.px(t), h=max(s.px(t), s.px(t + 60)), l=min(s.px(t), s.px(t + 60)), c=s.px(t + 60), sum=6e4) for t in range(-(-p["from"] // iv) * iv, p["to"] + 1, iv)]
            if n == "contract_stats": return [dict(time=t, lsr_taker=.9, open_interest=s.oi(t), long_liq_usd=100, short_liq_usd=250) for t in range(p["from"], p["from"] + 7200, 300)]
            return []
        H.U.get = get; s.G = {c: (1., 1.001, 1e7) for c in ("AAA", "BBB", "CCC", "DDD")}; s.keep = {k: sys.modules.get(k) for k in ("xfast", "xupbit", "xbdl")}; s.F, s.K, s.B = (types.ModuleType(k) for k in ("xfast", "xupbit", "xbdl")); s.F.L = {"log": []}; s.K.L = {"ev": []}; s.B.L = {"e24": []}; sys.modules.update(xfast=s.F, xupbit=s.K, xbdl=s.B)
    def tearDown(s): [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in s.keep.items()]
    def rise(s, c="AAA", t=None, tg=77): t = t or s.T; s.F.L["log"].append(dict(id=f"{c}-Е-{t}", в="Е", c=c, t=t, px=1., час=.14, покупки=.47, tg=tg))
    def go(s, m): return s.H.step(s.T + 60 * m + 5, s.G, s.post, s.pay)
    def test_simple_take(s):
        s.px = lambda t: 1. if t < s.T + 1800 else 1 - .004 * (t - s.T - 1800) / 60; s.rise(); [s.go(m) for m in range(1, 90)]; g = s.H.L["done"][0]; s.assertEqual(g["простая"]["почему"], "тейк"); s.assertAlmostEqual(g["простая"]["итог"], .116, 4); s.assertEqual(g["стрелка"]["итог"], g["простая"]["итог"]); s.assertAlmostEqual(s.H.L["счёт"]["простая"], 1005.8, 2); s.assertEqual(s.out, [])
    def test_arrow_exits_next_minute(s):
        s.buy = lambda t: .48 if t < s.T + 5400 else .70; s.px = lambda t: 1.0 if t < s.T + 5400 else 1 + .001 * (t - s.T - 5400) / 60; s.rise(); [s.go(m) for m in range(1, 130)]; g = s.H.L["open"][0]; s.assertIn("стрелка", g); t = g["смена"][0]; s.assertEqual(g["стрелка"]["t"], t); s.assertAlmostEqual(g["стрелка"]["px"], s.px(t), 9); s.assertGreater(t, s.T + 5400); s.assertNotIn("простая", g); W = sum(s.buy(x) for x in range(t - 3600, t, 60)) / 60; s.assertGreaterEqual(W, .55 - 1e-9); s.assertLess(W, .555)
        s.assertEqual(len(s.out), 1); x, r = s.out[0]; s.assertEqual(r, 77); [s.assertIn(w, x) for w in ("AAA: стрелка", "Бумага", "покупок 55 из 100", "Простое правило держит", "UTC+8")]; s.assertNotIn("Проверено", x)
    def test_young_trade_is_not_judged(s): s.buy = lambda t: .9; s.px = lambda t: 1 + 1e-5 * max(t - s.T, 0) / 60; s.rise(); s.go(59); s.assertEqual(s.H.L["open"][0]["ответ"], "держать"); s.go(63); s.assertEqual(s.H.L["open"][0]["смена"][3], 61)
    def test_gap_same_as_live(s):
        s.buy = lambda t: .48 if t < s.T + 5400 else .70; s.px = lambda t: 1.0 if t < s.T + 5400 else 1 + .004 * (t - s.T - 5400) / 60; s.rise(); [s.go(m) for m in range(1, 200)]; a = s.H.L["done"][0]; s.tearDown(); s.setUp(); s.buy = lambda t: .48 if t < s.T + 5400 else .70; s.px = lambda t: 1.0 if t < s.T + 5400 else 1 + .004 * (t - s.T - 5400) / 60; s.rise(); s.go(900); b = s.H.L["done"][0]; s.assertEqual(a["простая"]["почему"], "стоп"); s.assertEqual((a["простая"]["итог"], a["стрелка"]["итог"], a["смена"][0]), (b["простая"]["итог"], b["стрелка"]["итог"], b["смена"][0])); s.assertLessEqual(a["простая"]["итог"], -.304 + 1e-9); s.assertEqual(s.out, []); s.assertAlmostEqual(b["переворот"], b["простая"]["px"] / b["стрелка"]["px"] - 1.004, 4)
    def test_signs_by_hand(s):
        H = s.H; s.px = lambda t: 1.; s.oi = lambda t: 1e6 * (1.2 if t >= s.T + 3600 else 1); s.rise(); s.go(200); g = s.H.L["open"][0]; P = {a: (b, c) for a, b, c in g["знаки"]}; s.assertTrue(P["Набились шорты"][0]); s.assertIn("+20%", P["Набились шорты"][1]); s.assertTrue(P["Нет нового дна"][0]); s.assertFalse(P["Рынок тянет вверх"][0]); s.assertFalse(P["Покупатели вернулись"][0]); s.assertEqual(g["ответ"], "держать"); s.assertIn("абились шорты", g["отчего"]); s.assertEqual(g["ликв"], [1200, 3000])
        K = H.kl("AAAUSDT", s.T, s.T + 3600); x = {"oi": {s.T // 300 * 300 + 300 * i: 1e6 for i in range(13)}, "pr": {}}; H.MR.clear(); g = dict(t=s.T, s7=.1, vr=3.6e6, bx=1., поз0=1e6, дно_t=s.T); K.update({t: (1.02, *v[1:]) for t, v in K.items() if t >= s.T + 3540 - 60}); K[s.T - 60] = (1., 1, 1, 1, 1); P, main, w, r = H.signs(g, K, x, s.T + 3540); hs = .1 / math.sqrt(24); q, b = 3.6e6, 3.6e6 * .48; f = H.BE[0] + H.BE[1] * (2 * b - q) / 3.6e6 + H.BE[5] * math.log(1.01); s.assertAlmostEqual(w, f * hs, 6); s.assertAlmostEqual(r, math.log(1.02), 9); s.assertEqual(P[0][1], (r / hs - f) / H.SD >= 1.5)
    def test_three_causes_and_cap(s):
        T = s.T; s.K.L["ev"] = [dict(coin="BBB", src="upbit", t_seen=T + 60, px=1., late_h=1.), dict(coin="BBB", src="bithumb", t_seen=T + 120, px=1., late_h=1.), dict(coin="DDD", src="upbit", t_seen=T - 9e5, px=1., late_h=1.)]; s.B.L["e24"] = [dict(c="CCC", state="открыт", px=1., t_in=T + 180, D=T + 86400)]; s.rise(); s.go(1); s.go(5); s.assertEqual([g["вид"] for g in s.H.L["open"]], ["взлёт", "листинг", "снятие"]); s.assertEqual(s.H.L["мимо"][0]["почему"], "эта монета уже открыта"); s.assertEqual([x[0].split()[1] for x in s.out], ["BBB", "CCC"]); s.assertIn("+28%", s.out[0][0]); s.assertAlmostEqual(s.H.L["open"][1]["стоп"], 1.28)
        for i in range(5): s.G[f"X{i}"] = (1., 1., 1e7); s.rise(f"X{i}", T + 400 + i)
        s.go(8); s.assertEqual(len(s.H.L["open"]), 6); s.assertEqual([x["почему"] for x in s.H.L["мимо"]][1:], ["занято 6 из 6"] * 2); s.go(9); s.assertEqual(len(s.H.L["мимо"]), 3)
    def test_listing_time_exit(s): s.K.L["ev"] = [dict(coin="BBB", src="upbit", t_seen=s.T, px=1., late_h=1.)]; s.px = lambda t: 1 - .1 * min(1, max(0, (t - s.T) / 6e5)); s.go(1); s.go(7 * 1440 + 3); g = s.H.L["done"][0]; s.assertEqual(g["простая"]["почему"], "срок"); s.assertAlmostEqual(g["простая"]["итог"], .096, 2); s.assertEqual(g["ставка"], {"простая": 50., "стрелка": 50.})
    def test_no_binance_symbol(s): s.K.L["ev"] = [dict(coin="DDD", src="upbit", t_seen=s.T, px=1., late_h=1.)]; s.go(1); s.go(70); g = s.H.L["open"][0]; s.assertIsNone(g["sy"]); s.assertEqual(len(g["знаки"]), 5); s.assertIn("48 из 100", g["знаки"][3][2])
    def test_binance_closed_keeps_simple_hand(s):
        s.rise(); old = s.H.U.get
        def get(u, **p):
            if "fapi" in u and "exchangeInfo" not in u: raise s.H.U.Closed("Binance не отдаёт данные отсюда (код 451)")
            return old(u, **p)
        s.H.U.get = get; s.px = lambda t: 1 - .002 * max(0, t - s.T) / 60; s.go(20); s.assertEqual(s.H.L["open"][0]["до"], s.T); s.go(90); g = s.H.L["done"][0]; s.assertEqual(g["простая"]["почему"], "тейк"); s.assertEqual(g["стрелка"]["итог"], g["простая"]["итог"])
    def test_page(s):
        c = s.mm.app.test_client(); s.assertEqual(c.get("/account").status_code, 403); s.assertEqual(c.get("/account/log").status_code, 403); H = s.H; H.time = types.SimpleNamespace(time=lambda: s.T + 200 * 60, strftime=__import__("time").strftime, gmtime=__import__("time").gmtime); t = c.get("/account?t=S").get_data(True); [s.assertIn(w, t) for w in ("Первый взгляд ещё не прошёл", "0 $ из 500 $", "228 $", "455 $", "4 552 $", "Потерь ещё не было")]
        s.buy = lambda t: .48 if t < s.T + 5400 else .70; s.px = lambda t: 1.0 if t < s.T + 5400 else 1 + .004 * (t - s.T - 5400) / 60; s.rise("<b>"); s.G["<b>"] = (1, 1, 1e7); s.rise(); [s.go(m) for m in (1, 80, 150)]; t = c.get("/account?t=S").get_data(True); [s.assertIn(w, t) for w in ("AAA: 🟠 выйти", "Сила без результата", "горит", "Занято 2 из 6", "Стрелка вышла")]; s.assertNotIn("<b>:", t); s.go(199); t = c.get("/account?t=S").get_data(True); [s.assertIn(w, t) for w in ("Стопы", "−30,4%", "на минуте", "Если бы на сигнале переворачивались")]; s.assertIn("/account?t=S", s.mm.app.test_request_context("/?t=S").__enter__() and H.section(s.T))
if __name__ == "__main__": unittest.main()
