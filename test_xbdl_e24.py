"""Тесты второй сделки «за 24 ч до делистинга» (xbdl v1.6) на заглушках: без сети, базы и ордеров."""
import importlib.util, os, sys, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def load():
    from flask import Flask
    sent = []
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("bdl_test"); mm.STATS_TOKEN = "S"; mm.tg = lambda t: sent.append(t)
    xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
    sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
    os.environ["XBD_ON"] = "0"
    try:
        spec = importlib.util.spec_from_file_location("xbdl_t", os.path.join(ROOT, "xbdl.py"))
        B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    finally:
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    B.L.update({"open": [], "done": [], "seen": [], "loaded": 1, "e24_seeded": 1})
    B.contract = lambda c: {"name": f"{c}_USDT", "in_delisting": False}
    B.bid_ask = lambda c: (1.0, 1.001)
    return B, sent


class E24(unittest.TestCase):
    def test_plan_open_close_at_delisting(self):
        B, sent = load()
        D = B.e24_time("2026-12-22")
        B.e24_plan(["MOVR", "GLMR"], "2026-12-22", D - 14 * 86400, "p1")
        B.e24_plan(["MOVR"], "2026-12-22", D - 14 * 86400, "p2")             # дубль не добавляется
        self.assertEqual(len(B.L["e24"]), 2)
        B.e24_step(D - 86400 - 60); self.assertTrue(all(x["state"] == "ждёт" for x in B.L["e24"]))
        B.e24_step(D - 86400 + 30)
        self.assertTrue(all(x["state"] == "открыт" for x in B.L["e24"]))
        self.assertTrue(any("ЗА 24 Ч ДО ДЕЛИСТИНГА MOVR" in s for s in sent))
        B.last = lambda c: 0.8
        B.e24_step(D - 3600); self.assertTrue(all(x["state"] == "открыт" for x in B.L["e24"]))   # до D не закрываю
        B.e24_step(D + 5)
        x = B.L["e24"][0]
        self.assertEqual(x["state"], "закрыт"); self.assertEqual(x["why"], "делистинг")
        self.assertAlmostEqual(x["итог"], 0.2 - 0.0025 - 0.0015, places=3)

    def test_stop_and_late_and_no_perp(self):
        B, sent = load()
        D = B.e24_time("2026-12-22")
        B.e24_plan(["AAA"], "2026-12-22", D - 3 * 86400, "p")
        B.e24_step(D - 86400 + 10); B.last = lambda c: 1.3
        B.e24_step(D - 80000)
        x = B.L["e24"][0]; self.assertEqual(x["why"], "стоп +25%"); self.assertLess(x["итог"], -0.25)
        B2, _ = load(); D2 = B2.e24_time("2026-12-23")
        B2.e24_plan(["BBB"], "2026-12-23", D2 - 3 * 86400, "p")
        B2.e24_step(D2 - 86400 + 2 * 3600)                                     # сервер поднялся через 2 ч
        self.assertEqual(B2.L["e24"][0]["state"], "пропуск"); self.assertIn("поздно", B2.L["e24"][0]["why"])
        B3, _ = load(); B3.contract = lambda c: {"name": "x", "in_delisting": True}; D3 = B3.e24_time("2026-12-24")
        B3.e24_plan(["CCC"], "2026-12-24", D3 - 3 * 86400, "p"); B3.e24_step(D3 - 86400 + 5)
        self.assertEqual(B3.L["e24"][0]["why"], "Gate уже делистит перп")

    def test_seed_from_earlier_announcements_and_brief(self):
        B, _ = load(); B.L["e24_seeded"] = 0
        import time
        now = time.time()
        B.L["done"] = [{"c": "MOVR", "dday": "2026-12-22", "t": now - 5 * 86400, "pid": "x", "итог": -0.19},
                       {"c": "OKXC", "dday": "2026-12-22", "t": now, "src": "okx"}]
        B.e24_step(now)
        self.assertEqual([x["c"] for x in B.L["e24"]], ["MOVR"])
        self.assertIn("ЗА 24 Ч ДО ДЕЛИСТИНГА", B.brief())

    def test_on_post_schedules(self):
        B, _ = load()
        B.contract = lambda c: None                                             # первая сделка пропущена (нет перпа) — план всё равно есть
        B.on_post("1", "Binance Will Delist AAA, BBB on 2027-01-15", 1797000000)
        self.assertEqual(sorted(x["c"] for x in B.L["e24"]), ["AAA", "BBB"])


if __name__ == "__main__":
    unittest.main()
