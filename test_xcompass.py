"""Тесты главного моделиста xcompass без сети и базы (заглушки mm_scanner/xpaper). Ничего не торгует."""
import math, os, random, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)   # тест в корне или в tests/
sys.path.insert(0, ROOT)
os.environ["XCP_ON"] = "0"                                 # не запускать фоновый поток

from flask import Flask

mm = types.ModuleType("mm_scanner"); mm.app = Flask("test_xcompass"); mm.STATS_TOKEN = "S"
xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
sys.modules.setdefault("mm_scanner", mm); sys.modules.setdefault("xpaper", xp)
import xcompass as X


def candles(n=730, seed=1, t_end=None, vol=0.012):
    rnd = random.Random(seed); t_end = t_end or (int(time.time()) // 3600 * 3600 - 3600)
    d = {k: [] for k in "tohlcv"}; p = 100.0
    for k in range(n):
        o = p; c = o * math.exp(rnd.gauss(0, vol)); h = max(o, c) * math.exp(abs(rnd.gauss(0, vol / 2))); l = min(o, c) * math.exp(-abs(rnd.gauss(0, vol / 2)))
        for key, v in zip("tohlcv", (t_end - (n - 1 - k) * 3600, o, h, l, c, 1e5)): d[key].append(v)
        p = c
    return d


def set_module(name, **attrs):
    m = types.ModuleType(name)
    for k, v in attrs.items(): setattr(m, k, v)
    sys.modules[name] = m
    return m


class Base(unittest.TestCase):
    def setUp(self):
        for n in ("xupbit", "xbdl", "xtrend", "xmodel", "xnews", "xregime", "xfree"): sys.modules.pop(n, None)
        X.L.clear(); X.L.update({"calls": [], "now": {}, "fc": [], "view": {}, "loaded": 1})


class Analysts(Base):
    def test_korea_fresh_is_verified_old_is_argument(self):
        now = time.time()
        set_module("xupbit", L={"pump_sig": [{"coin": "AAA", "t": now - 3600, "state": "шорт"}]})
        a = X.analysts("AAA", now, {})
        self.assertEqual(a[0]["status"], "проверено")
        set_module("xupbit", L={"pump_sig": [{"coin": "AAA", "t": now - 10 * 3600, "state": "шорт"}]})
        a = X.analysts("AAA", now, {})
        self.assertEqual(a[0]["status"], "довод")

    def test_delisting_verified_only_24h(self):
        set_module("xbdl", L={"open": [{"c": "BBB"}]})
        a = X.analysts("BBB", time.time(), {})
        self.assertEqual(a[0]["h"], (24,))


class Tilt(Base):
    def test_delisting_does_not_continue_past_24h(self):
        d, hrs = X.tilt_drift([], 1.0, ("m", -0.07, 24), 72)
        self.assertEqual(hrs, 24)
        self.assertAlmostEqual(math.expm1(d * hrs), -0.07, places=9)

    def test_korea_target_per_horizon(self):
        rnd = random.Random(2)
        import xscen
        B = xscen.demean([(abs(rnd.gauss(0, .01)), -abs(rnd.gauss(0, .01)), rnd.gauss(0, .012)) for _ in range(720)])
        d24, h24 = X.tilt_drift(B, 1.0, ("p", {24: 0.60, 72: 0.69}, 0.05), 24)
        d72, h72 = X.tilt_drift(B, 1.0, ("p", {24: 0.60, 72: 0.69}, 0.05), 72)
        self.assertEqual((h24, h72), (24, 72))
        self.assertLess(d24, 0); self.assertLess(d72, 0)
        self.assertLess(abs(d72 * 72), abs(d24 * 24) * 3)          # 72 ч — не линейное продолжение 24 ч


class Forecast(Base):
    def test_shape_probabilities_and_validation_label(self):
        d = candles()
        res = X.forecast("CCC", d, time.time(), {}, {})
        self.assertEqual(set(res), {"24h", "72h"})
        for H, v in res.items():
            p = v["probabilities"]
            self.assertAlmostEqual(p["up"] + p["down"] + p["sideways"], 1.0, places=2)
            self.assertTrue(all(0 <= x <= 1 for x in p.values()))
            self.assertEqual(v["decision"], "NO TRADE")             # без проверенного аналитика направления нет
            self.assertIn("engine_validation", v)
        self.assertIn("НЕ проверялся", res["72h"]["engine_validation"])

    def test_short_history_skipped(self):
        self.assertIsNone(X.forecast("DDD", candles(n=500), time.time(), {}, {}))

    def test_delisting_gives_no_72h_short(self):
        now = time.time()
        set_module("xbdl", L={"open": [{"c": "EEE"}]})
        res = X.forecast("EEE", candles(seed=3), now, {}, {})
        self.assertEqual(res["72h"]["decision"], "NO TRADE")
        self.assertNotEqual(res["24h"]["reason"], "")

    def test_trend_long_a16(self):
        """A16: тренд даёт LONG на 72 ч по P(доходность > 0) и ожиданию после издержек; при дорогом фандинге — честный отказ."""
        now = time.time()
        set_module("xtrend", L={"state": {"BTC": {"выше_средней": True, "доходность_30д_%": 12.0}}})
        res = X.forecast("BTC", candles(seed=6), now, {"BTC": (100.0, 0.0001)}, {})
        self.assertEqual(res["72h"]["decision"], "LONG"); self.assertEqual(res["72h"]["decision_kind"], "тренд")
        self.assertAlmostEqual(res["72h"]["expected_value_after_costs"], 0.0149 - X.COST - 0.0001 * 9, places=4)
        self.assertEqual(res["24h"]["decision"], "NO TRADE")                  # на 24 ч тренд не проверялся
        res = X.forecast("BTC", candles(seed=6), now, {"BTC": (100.0, 0.002)}, {})   # фандинг 0,2%/8 ч съедает ход
        self.assertEqual(res["72h"]["decision"], "NO TRADE"); self.assertIn("не окупается", res["72h"]["reason"])

    def test_trend_verification_holds_to_end(self):
        d = candles(seed=7); t0 = d["t"][-100]
        X.L["fc"] = [{"c": "BTC", "t": t0 - 600, "t0": t0, "H": 72, "dec": "LONG", "kind": "тренд", "p": [0.3, 0.3], "pc": [0.3, 0.3]}]
        set_module("xfree", CACHE={"BTC": d})
        X.verify(time.time())
        i = d["t"].index(t0); r = d["o"][i + 72] / d["o"][i] - 1
        self.assertAlmostEqual(X.L["fc"][0]["trade"], round(r - X.COST, 4), places=4)
        self.assertEqual(X.trend_stats()["n"], 1)

    def test_coins_get_different_paths(self):
        now = time.time(); d = candles(seed=4)
        a = X.forecast("AAA", d, now, {}, {}); b = X.forecast("ZZZ", d, now, {}, {})
        self.assertNotEqual(a["24h"]["quantiles"], b["24h"]["quantiles"])


class Realized(Base):
    def test_rejects_missing_start_hour(self):
        d = candles(n=100)
        t0 = d["t"][10] + 1800                                       # не начало часа из кеша
        self.assertIsNone(X.realized(d, t0, 24, 0.05, 0.03, 1))
        self.assertIsNotNone(X.realized(d, d["t"][10], 24, 0.05, 0.03, 1))


class Isolation(Base):
    def test_step_does_not_touch_global_random(self):
        cache = {"AAA": candles(seed=5), "BBB": candles(seed=6)}
        set_module("xfree", CACHE=cache, L={"last": []})
        X.tickers = lambda: {}
        random.seed(12345); expected = [random.random() for _ in range(3)]
        random.seed(12345); X.step(); got = [random.random() for _ in range(3)]
        self.assertEqual(expected, got)
        self.assertGreater(len(X.L["view"]), 0)


if __name__ == "__main__":
    unittest.main()
