"""Решения владельца 18.12: ограничение перекоса (только правило 16.12), B-AIR на бумаге, короткий список вперёд,
t по дням и перевёрнутые голоса в ядре."""
import os, sys, time, types, unittest, importlib.util

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from test_xcore import load
from test_xreg import load_reg

NOW = 1797600000


class Skew(unittest.TestCase):
    def setUp(self):
        X, self.mm = load("xcore", {"XCO_ON": "0"})
        self.R = load_reg(self.mm)
        self.st = {"fng": 8, "cap": 829.0, "sh": 1064.0, "lo": 0.0}
        self.exp0 = self.R.exposure
        self.R.fng_now = lambda: self.st["fng"]
        self.R.capital = lambda: self.st["cap"]
        self.R.exposure = lambda: (self.st["sh"], self.st["lo"])
        self.R.L.clear()

    def test_blocks_only_when_fear_below_15_and_skew_over_100(self):
        w = self.R.short_block(NOW)
        self.assertIsNotNone(w); self.assertIn("128%", w); self.assertIn("< 15", w)
        self.st["fng"] = 15; self.assertIsNone(self.R.short_block(NOW))          # страх 15 — правило не действует
        self.st["fng"] = 8; self.st["sh"] = 800.0; self.assertIsNone(self.R.short_block(NOW))   # перекос 96% — можно
        self.st["sh"] = 1064.0; self.st["lo"] = 300.0; self.assertIsNone(self.R.short_block(NOW))  # лонги уменьшают перекос

    def test_no_data_never_blocks(self):
        self.st["fng"] = None; self.assertIsNone(self.R.short_block(NOW))
        self.st["fng"] = 8; self.st["cap"] = None; self.assertIsNone(self.R.short_block(NOW))
        self.R.SKEW_ON = False; self.st["cap"] = 829.0; self.assertIsNone(self.R.short_block(NOW))

    def test_text(self):
        t = self.R.skew_text(NOW)
        self.assertIn("НЕ ОТКРЫВАЮТСЯ", t); self.assertIn("Открытые не трогаются", t)

    def test_exposure_counts_bdl_and_relay(self):
        R = self.R; R.exposure = self.exp0
        fake = {"xupbit": {"pos": {"A": {"mode": "live", "n": 10, "cs": 1, "px": 10}, "B": {"mode": "paper", "n": 99, "cs": 1, "px": 10}}},
                "xshortlive": {"pos": {}},
                "xbdl": {"open": [{"live_n": 5, "cs": 2, "px": 3}, {"live_n": 5, "cs": 2, "px": 3, "итог": 0.1}, {"cs": 1, "px": 1}]},
                "xrelay": {"live": [{"side": -1, "n": 1, "cs": 1, "px": 7}, {"side": 1, "n": 2, "cs": 1, "px": 5}]}}
        R.mL = lambda n: fake.get(n, {})
        sh, lo = R.exposure()
        self.assertEqual(sh, 100 + 30 + 7); self.assertEqual(lo, 10)

    def test_modules_call_guard(self):
        """Каждый модуль живых шортов спрашивает xreg.short_block перед новым шортом."""
        for fn, marker in (("xupbit.py", "raise Skip(why)"), ("xshortlive.py", "raise Skip(why)"), ("xbdl.py", 'p["live_err"] = why'),
                           ("xrelay.py", "живой вход ШОРТ пропущен")):
            src = open(os.path.join(ROOT, fn)).read()
            self.assertIn("def skew_block()", src, fn); self.assertIn(marker, src, fn)
        up = open(os.path.join(ROOT, "xupbit.py")).read()
        self.assertEqual(up.count("why = skew_block()"), 2)                     # вход и добор
        # помощник возвращает ответ xreg
        fake = types.ModuleType("xreg"); fake.short_block = lambda: "перекос"
        sys.modules["xreg"] = fake
        try:
            src = open(os.path.join(ROOT, "xrelay.py")).read()
            i = src.index("def skew_block():"); j = src.index("    except Exception: return None\n", i) + 35
            ns = {}; exec(src[i:j], ns)
            self.assertEqual(ns["skew_block"](), "перекос")
            fake.short_block = lambda: (_ for _ in ()).throw(RuntimeError("x"))
            self.assertIsNone(ns["skew_block"]())                                # сбой xreg — не мешает
        finally:
            sys.modules.pop("xreg", None)


class Air(unittest.TestCase):
    def setUp(self):
        X, mm = load("xcore", {"XCO_ON": "0"})
        self.R = load_reg(mm); self.R.L.clear()

    def test_kind_and_ticker(self):
        R = self.R
        self.assertEqual(R.air_kind("Introducing Plasma (XPL) on Binance HODLer Airdrops! Users..."), "HODLer")
        self.assertEqual(R.air_kind("Introducing Lista (LISTA) on Binance Launchpool!"), "Launchpool")
        self.assertIsNone(R.air_kind("Binance HODLer Airdrops results for XPL are completed"))
        self.assertIsNone(R.air_kind("Binance Will Delist ABC (ABC)"))
        self.assertEqual(R.air_ticker("Introducing Plasma (XPL) on Binance HODLer (BNB) Airdrops", {"XPL", "BNB"}), "XPL")
        self.assertIsNone(R.air_ticker("Introducing Plasma (XPL) on Binance", {"BTC"}))

    def test_paper_flow(self):
        R = self.R; t = NOW - 15 * 86400
        R.air_add("binance", t, "Introducing Plasma (XPL) on Binance HODLer Airdrops!", {"XPL"}, NOW)
        R.air_add("binance", t + 10, "Introducing Plasma (XPL) on Binance HODLer Airdrops!", {"XPL"}, NOW)   # повтор
        R.air_add("okx", t, "Introducing Plasma (XPL) on Binance HODLer Airdrops!", {"XPL"}, NOW)           # не Binance
        self.assertEqual(len(R.L["air"]), 1)
        p = R.L["air"][0]; self.assertEqual(p["t0"] % 3600, 0); self.assertGreaterEqual(p["t0"], t + 3600)
        px = {p["t0"]: 1.0, p["t0"] + 3 * 86400: 0.9, p["t0"] + 7 * 86400: 0.8, p["t0"] + 14 * 86400: 0.7}
        R.gate_open_at = lambda c, ts: px.get(ts)
        R.gate_funding = lambda c, a, b: 0.001
        R.air_step(NOW); R.air_step(NOW)
        self.assertAlmostEqual(p["итог_14д"], 0.3 - 0.004 + 0.001, places=4)
        self.assertAlmostEqual(p["итог_3д"], 0.1 - 0.004 + 0.001, places=4)
        self.assertIn("закрыто 1", R.air_text(NOW))
        lv = R.live_of("xreg:air"); self.assertEqual(lv["n"], 1)

    def test_registry_and_shortlist(self):
        R = self.R
        ids = {s["id"]: s for s in R.CAT}
        self.assertEqual(ids["B-AIR"]["st"], "доказан")
        self.assertEqual(len(R.SHORTLIST), 10)
        txt = "\n".join(R.shortlist_text(NOW))
        self.assertIn("t ≥ 2.81", txt); self.assertIn("S6.", txt); self.assertIn("B-AIR", txt)


class CoreInv(unittest.TestCase):
    def test_tday_and_inverse_votes(self):
        X, mm = load("xcore", {"XCO_ON": "0"})
        self.assertIsNone(X.tday({"1": [0.01, 1], "2": [0.02, 1]}))           # < 3 дней — нет
        t = X.tday({"1": [0.01, 1], "2": [0.03, 1], "3": [0.02, 1], "4": [0.025, 1]})
        self.assertTrue(t and t > 3)
        X.L.update({"snap": [], "vcool": {}, "vs": {}})
        F = {"AAA": {"голоса": [{"code": "паника", "dir": 1, "st": "довод"}, {"code": "компас", "dir": -1, "st": "довод"}]}}
        X.record_votes(X.INV_FROM - 3600, F)
        self.assertNotIn("паника_обр:-1", X.L["snap"][-1]["c"]["AAA"])         # до записи правила — нет
        X.L["vcool"] = {}
        X.record_votes(X.INV_FROM + 60, F)
        self.assertIn("паника_обр:-1", X.L["snap"][-1]["c"]["AAA"])
        self.assertIn("паника:1", X.L["snap"][-1]["c"]["AAA"])
        X.L["vs"] = {"паника_обр|24": {"n": 1, "sx": 0.0, "sr": 0.0, "np": 0, "d": {}}, "паника|24": {"n": 1, "sx": 0.0, "sr": 0.0, "np": 0, "d": {}}}
        X.L["wsnap"] = {}; X.snap_weights(NOW)
        self.assertNotIn("паника_обр", list(X.L["wsnap"].values())[0])


if __name__ == "__main__":
    unittest.main()
