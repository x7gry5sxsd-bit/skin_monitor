"""Тесты сбора вперёд xfwd: гамма дилеров, нулевая гамма, макс. боль, улыбка, поток опционов, свод Hyperliquid,
расписание снимков (раз в час / сутки, повтор после ошибки не чаще 10 мин), текст для /map и сводки; карта поиска в xreg."""
import importlib.util, json, os, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from test_xcore import load
from test_xreg import load_reg

NOW = 1797000000          # фиксированное время

def opt_rows(S0=100000.0, now=NOW):
    """Сводка Deribit: 2 экспирации (25 и 60 дн), страйки 70–130% цены; коллы с ОИ выше над ценой, путы — ниже."""
    import datetime as dt
    out = []
    MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
    for days in (25, 60):
        E = dt.datetime.utcfromtimestamp(now + days * 86400)
        for k in range(70, 131, 2):
            K = int(S0 * k / 100)
            for cp in ("C", "P"):
                oi = (300 if k >= 100 else 50) if cp == "C" else (300 if k <= 100 else 50)
                iv = 50 + (8 if (cp == "P" and k < 100) else 0) + (2 if (cp == "C" and k > 100) else 0)
                out.append({"instrument_name": f"BTC-{E.day}{MON[E.month - 1]}{E.year % 100:02d}-{K}-{cp}", "mark_iv": iv, "open_interest": oi})
    return out


class Fwd(unittest.TestCase):
    def setUp(self):
        self.F, self.mm = load("xfwd", {"XFW_ON": "0"})
        self.rows = []
        self.F.xpaper.q = lambda sql, params=(), fetch=False: (self.rows.append((sql, params)) or ([] if fetch else None))
        self.F.L.update({"ok": {}, "errs": {}, "err": None, "last": {}, "n": {}, "first": {}, "try": {}})

    def test_gamma_walls_pain_smile(self):
        F = self.F; opts = [o for o in (F.parse_opt(x, NOW) for x in opt_rows()) if o]
        self.assertEqual(len(opts), 2 * 31 * 2)
        g = F.net_gex(opts, 100000.0)
        self.assertTrue(isinstance(g, float))
        # коллы над ценой тяжелее путов под ней на +10% → гамма там положительна, на −10% — отрицательна → нулевая между
        self.assertGreater(F.net_gex(opts, 110000.0), 0); self.assertLess(F.net_gex(opts, 90000.0), 0)
        z = F.zero_gamma(opts, 100000.0)
        self.assertIsNotNone(z); self.assertTrue(90000 < z < 110000)
        cw, pw = F.walls(opts, 100000.0)
        self.assertGreaterEqual(cw, 100000); self.assertLessEqual(pw, 100000)
        mp, E = F.max_pain(opts)
        self.assertTrue(85000 <= mp <= 115000)
        sm = F.smile(opts, 100000.0)
        self.assertIsNotNone(sm); self.assertLess(sm["RR25"], 0)       # путы дороже коллов → перекос отрицательный

    def test_flow(self):
        F = self.F
        import datetime as dt
        E = dt.datetime.utcfromtimestamp(NOW + 30 * 86400); nm = f"BTC-{E.day}{'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()[E.month - 1]}{E.year % 100:02d}"
        tr = [{"instrument_name": f"{nm}-100000-C", "iv": 50, "index_price": 100000, "direction": "buy", "amount": 10, "timestamp": NOW * 1000},
              {"instrument_name": f"{nm}-90000-P", "iv": 55, "index_price": 100000, "direction": "sell", "amount": 5, "timestamp": NOW * 1000}]
        f = F.flow(tr, NOW)
        self.assertGreater(f["чистая_дельта_$"], 0)                      # купили коллы и продали путы → дельта тейкеров вверх
        self.assertEqual(f["call_buy"], 10); self.assertEqual(f["put_sell"], 5)

    def test_hl_agg(self):
        st = {"assetPositions": [{"position": {"coin": "ETH", "szi": "10", "positionValue": "30000", "liquidationPx": "2900"}},
                                 {"position": {"coin": "SOL", "szi": "-100", "positionValue": "15000", "liquidationPx": "300"}}]}
        st2 = {"assetPositions": [{"position": {"coin": "ETH", "szi": "-5", "positionValue": "15000", "liquidationPx": None}}]}
        a = self.F.hl_agg([("good", st), ("good", st2), ("bad", {"assetPositions": []})])
        e = a["good"]["монеты"]["ETH"]
        self.assertEqual(e["нетто_$"], 15000); self.assertEqual(e["лонгов"], 1); self.assertEqual(e["шортов"], 1)
        self.assertEqual(e["ликв5_лонг_$"], 30000)                        # ликвидация 2900 при цене 3000 — в 5%
        self.assertEqual(a["good"]["кошельков"], 2); self.assertEqual(a["bad"]["с_позициями"], 0)
        self.assertEqual(a["good"]["монеты"]["SOL"]["ликв10_$"], 0)       # 300 при 150 — далеко

    def test_schedule_and_text(self):
        F = self.F; calls = []
        F.JOBS = {"opt_BTC": (3600, lambda now: calls.append("o") or {"гамма_$_на_1%": 2.5e6, "нулевая_гамма": 98000, "до_нулевой_%": -2.0,
                                                                         "макс_боль": 100000, "макс_боль_экспирация": "26.12", "улыбка_30д": {"RR25": -3.1}}),
                  "ethq": (86400, lambda now: (_ for _ in ()).throw(RuntimeError("beaconcha.in не отдал очередь")))}
        F.tick(NOW); F.tick(NOW + 60)
        self.assertEqual(calls, ["o"])                                     # раз в час
        self.assertIn("beaconcha", F.L["errs"]["ethq"]); self.assertIn("ethq", F.L["err"])
        n_err = len([r for r in self.rows if "INSERT" in r[0]])
        F.tick(NOW + 300); self.assertEqual(len([r for r in self.rows if "INSERT" in r[0]]), n_err)   # повтор после ошибки — не раньше 10 мин
        F.tick(NOW + 3700); self.assertEqual(calls, ["o", "o"])
        F.L["n"] = {"opt_BTC": 2}; F.L["first"] = {"opt_BTC": NOW}
        txt = " ".join(F.fwd_text(NOW))
        self.assertIn("опционы BTC — 2 снимков", txt); self.assertIn("нулевая гамма 98000", txt); self.assertIn("⚠️", txt)

    def test_export_requires_token(self):
        c = self.mm.app.test_client()
        self.assertEqual(c.get("/fwd").status_code, 403)
        self.mm.STATS_TOKEN = "tok"
        r = c.get("/fwd?t=tok"); self.assertEqual(r.status_code, 200)
        r = c.get("/fwd/export?t=tok&kind=hl&since=0"); self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["rows"], [])


class RegMap(unittest.TestCase):
    def test_map_text(self):
        X, mm = load("xcore", {"XCO_ON": "0"})
        R = load_reg(mm)
        self.assertIn("ещё не", R.map_text()[0])
        R.L["mapr"] = {"t": NOW, "порог_t": 4.0, "проверок_всего": 789,
                       "направления": {"1": {"название": "Раздачи", "итог": "провалено"}, "5": {"название": "Премия Coinbase", "итог": "кандидат"},
                                       "10": {"название": "Hyperliquid", "итог": "копит данные"}},
                       "проверки": [{"id": "CB_plus_1ч", "флаг": "⚠️ слишком хорошо"}]}
        t = "\n".join(R.map_text())
        self.assertIn("порог t 4.0 на 789", t); self.assertIn("Кандидат: №5 Премия Coinbase", t)
        self.assertIn("Копит данные: №10", t); self.assertIn("CB_plus_1ч", t)


if __name__ == "__main__":
    unittest.main()
