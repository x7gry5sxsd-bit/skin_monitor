"""Тесты решений владельца 16.12: «окно» автошорта при XSL_MODE=live идёт только на бумаге; листинговый шорт крупной
монеты (топ по капитализации) не открывается — ни новый, ни добор на втором листинге; ручные закрытия — «владельцем»."""
import importlib.util, os, sys, threading, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def load(name, env):
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask(name + "_t"); mm.STATS_TOKEN = "S"; mm.DB_URL = "x"
    mm.sent = []; mm.tg = lambda t, *a, **k: mm.sent.append(t)
    xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
    api = types.ModuleType("xexec_api"); api.S = types.SimpleNamespace(get=lambda *a, **k: None)
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper", "xexec_api")}
    sys.modules.update({"mm_scanner": mm, "xpaper": xp, "xexec_api": api})
    os.environ.update(env)
    th = threading.Thread
    threading.Thread = lambda *a, **k: types.SimpleNamespace(start=lambda: None)   # без фоновых циклов
    try:
        spec = importlib.util.spec_from_file_location(name + "_t", os.path.join(ROOT, name + ".py"))
        M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
    finally:
        threading.Thread = th
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    return M


class WindowPaperOnly(unittest.TestCase):
    def setUp(self):
        self.X = load("xshortlive", {"XSL_MODE": "live", "XSL_KINDS": "окно,аллокатор"})
        X = self.X
        X.L.update({"loaded": 1, "pos": {}, "cool": {}, "done": [], "warned": {}, "trk": {}, "skips": [], "seen": {}})
        X.save = lambda: None; X.trk_start = lambda p: None
        X.size = lambda coin, px, fair=None, margin=None: (10, 1.0, 5, 0.0001, 0.005)

    def test_window_opens_on_paper_even_in_live(self):
        X = self.X
        self.assertTrue(X.LIVE)
        self.assertFalse(X.live_kind("окно")); self.assertTrue(X.live_kind("аллокатор"))
        X.gt_open = lambda *a: self.fail("живой ордер для «окна»")
        X.gt_mode_ok = lambda: self.fail("живая проверка Gate для «окна»")
        e = {"coin": "AAA", "kind": "окно", "t": time.time(), "px": 1.0}
        X.open_pos(e, time.time(), {"AAA": {"last": 1.0, "fair": 1.0}})
        self.assertEqual(X.L["pos"]["AAA"]["mode"], "paper")
        X.finish(X.L["pos"]["AAA"], "стоп", 1.07, None, time.time())     # бумажный стоп не включает живые паузы «окна»
        self.assertNotIn("окно", X.L.get("koff") or {})
        self.assertIsNone(X.pause_reason("окно"))
        self.assertIn("только бумага: окно", X.setup_line())

    def test_owner_close_label(self):
        p = {"n": 1, "cs": 1, "px": 1.0, "lev": 5, "tp": 0.98, "sl": 1.07}
        self.assertEqual(self.X.classify(p, 1.01, 0.5), "закрыта владельцем на Gate")


class BigCapListing(unittest.TestCase):
    def setUp(self):
        self.U = load("xupbit", {"XUP_MODE": "live"})
        U = self.U
        U.L.update({"loaded": 1, "pos": {}, "recent": {}})
        class R:
            def json(self): return [{"symbol": s} for s in ["btc", "eth", "usdt", "bnb"] + [f"c{i}" for i in range(46)]]
        U.requests = types.SimpleNamespace(get=lambda *a, **k: R())

    def test_big_cap_listing_skipped(self):
        U = self.U
        e = {"coin": "BNB", "src": "upbit", "late_h": 0.5}
        with self.assertRaises(U.Skip) as cm:
            U.try_open(e, {"last": 600.0, "fair": 600.0, "fund": 0.0, "chg": 0.0}, time.time())
        self.assertIn("крупная монета", str(cm.exception))

    def test_big_cap_second_listing_no_add(self):
        U = self.U
        U.L["pos"]["BNB"] = {"kind": "listing", "src": "upbit", "mode": "live"}
        with self.assertRaises(U.Skip) as cm:
            U.try_open({"coin": "BNB", "src": "bithumb", "late_h": 0.5}, {"last": 600.0}, time.time())
        self.assertIn("крупная монета", str(cm.exception))
        self.assertNotIn("add_at", U.L["pos"]["BNB"])

    def test_fallback_when_coingecko_down(self):
        U = self.U
        U.requests = types.SimpleNamespace(get=lambda *a, **k: (_ for _ in ()).throw(OSError("нет сети")))
        U.L.pop("big", None); U.L.pop("big_t", None)
        self.assertIn("BNB", U.big_caps()); self.assertIn("нет сети", U.L["big_err"])


if __name__ == "__main__":
    unittest.main()
