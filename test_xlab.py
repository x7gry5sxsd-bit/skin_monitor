"""Тесты лаборатории xlab: перебор без гипотез с замороженной границей 70/30, находка подтверждается на закрытой части
один раз, пары событий, поправка Бонферрони; перекос опционов Deribit из списка опционов."""
import importlib.util, json, math, os, random, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def load(rows):
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("lab_test"); mm.STATS_TOKEN = "S"; mm.DB_URL = "x"
    xp = types.ModuleType("xpaper")
    def q(sql, params=None, fetch=False):
        if "FROM base_ev" in sql: return rows
        return [] if fetch else None
    xp.q = q
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
    sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
    os.environ["XLB_ON"] = "0"
    try:
        spec = importlib.util.spec_from_file_location("xlab_t", os.path.join(ROOT, "xlab.py"))
        X = importlib.util.module_from_spec(spec); spec.loader.exec_module(X)
    finally:
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    X.L.update({"loaded": 1}); X.save = lambda: None; X.ON = True; X.counts = lambda: {}
    return X, mm


def events(seed=1, planted=True, n_days=40):
    rnd = random.Random(seed); rows = []; t0 = (int(time.time()) - (n_days + 9) * 86400) // 86400 * 86400
    for d in range(n_days):
        for k in range(30):
            t = t0 + d * 86400 + rnd.randrange(86400)
            kind = rnd.choice(["a", "b", "c", "d"]); sym = f"S{rnd.randrange(40)}"
            m = {}
            for h, sd in (("1h", 0.01), ("4h", 0.02), ("24h", 0.05), ("7d", 0.1)):
                v = rnd.gauss(0, sd)
                if planted and kind == "a" and h == "24h": v -= 0.04                 # заложенный эффект: «a» → падение за сутки
                m[h] = [1 + v, 1.0, t]
            rows.append((t, kind, "x", sym, "gate", 1.0, 1.0, json.dumps(m)))
    return rows


class Search(unittest.TestCase):
    def test_planted_found_and_confirmed_once(self):
        X, mm = load(events())
        X.run_search()
        found = [(f["единица"], f["горизонт"]) for f in X.L["search"]["находки"]]
        self.assertIn(("a/x", "24h"), found)
        self.assertTrue(all(abs(f["поиск"]["t"]) >= X.L["search"]["порог_t"] for f in X.L["search"]["находки"]))
        fin = {(f["единица"], f["горизонт"]): f["вердикт"] for f in X.L["final"]}
        self.assertEqual(fin[("a/x", "24h")], X.WAIT)                  # (v1.1) горизонт ещё не созрел — не смотрим
        self.assertFalse(X.L["final_done"])
        X.L["freeze_t"] -= 3 * 86400                                   # прошло 3 дня: отметки 24 ч созрели
        X.run_search()
        fin = {(f["единица"], f["горизонт"]): f["вердикт"] for f in X.L["final"]}
        self.assertEqual(fin[("a/x", "24h")], "✅ подтвердилась")
        cut, ft = X.L["cut"], X.L["final_t"]
        X.run_search()                                             # второй раз граница и итог не меняются
        self.assertEqual(X.L["cut"], cut); self.assertEqual(X.L["final_t"], ft)
        self.assertIn("подтвердилась", X.brief())
        self.assertEqual(mm.app.test_client().get("/lab?t=S").status_code, 200)

    def test_reset_empty_v1_final(self):
        X, _ = load(events())
        X.run_search(); X.L["freeze_t"] -= 3 * 86400
        f0 = {"единица": "a/x", "горизонт": "24h", "поиск": {"ход_%": -4.0, "t": -9.0}}
        X.L.update({"finds": None, "final_done": True, "final": [dict(f0, закрытые_30=None, вердикт="нет данных в закрытой части")]})
        X.run_search()
        self.assertTrue(X.L.get("reset_v11"))
        self.assertEqual(X.L["final"][0]["вердикт"], "✅ подтвердилась")
        self.assertEqual(len(X.L["finds"]), 1)                         # находки — те же, что были заморожены в v1

    def test_noise_finds_nothing(self):
        X, _ = load(events(seed=2, planted=False))
        X.run_search()
        self.assertEqual(X.L["search"]["находки"], [])
        self.assertFalse(X.L.get("final_done"))
        self.assertIn("Находок выше порога нет", X.brief())

    def test_pairs_built(self):
        X, _ = load([])
        ev = [{"t": 100, "sym": "A", "u": "x/1", "k": "x", "day": 0, "r": {"24h": 0.1}, "c": 0.0},
              {"t": 200, "sym": "A", "u": "y/1", "k": "y", "day": 0, "r": {"24h": 0.2}, "c": 0.0},
              {"t": 200 + 80000, "sym": "A", "u": "z/1", "k": "z", "day": 1, "r": {"24h": 0.3}, "c": 0.0}]
        U = X.units(ev, ev)
        self.assertIn("x/1 → y/1", U); self.assertIn("x/1 → z/1", U)
        self.assertIn("y/1 → z/1", U)
        ev.append({"t": 100 + 90000, "sym": "A", "u": "w/1", "k": "w", "day": 1, "r": {"24h": 0.3}, "c": 0.0})
        self.assertNotIn("x/1 → w/1", X.units(ev, ev))                       # дальше 24 ч — не пара


class GitHub(unittest.TestCase):
    def test_week_rows(self):
        X, _ = load([]); X.L["gh_repos"] = {"AAA": "o/r"}; X.L["gh_repos_t"] = time.time(); got = []
        X.put = lambda rows: got.extend(rows)
        class R:
            status_code = 200
            def json(self): return [{"week": 1797000000 + 604800 * k, "total": 10 + k} for k in range(3)]
        X.S.get = lambda *a, **k: R(); X.time = types.SimpleNamespace(sleep=lambda s: None, time=time.time, gmtime=time.gmtime)
        X.collect_week(time.time())
        self.assertEqual(len(got), 3); self.assertEqual(got[0][:2], ("github", "AAA")); self.assertEqual(got[2][3], 12)


class Deribit(unittest.TestCase):
    def test_skew(self):
        X, _ = load([])
        now = time.time(); ex = time.strftime("%d%b%y", time.gmtime(now + 20 * 86400)).upper()
        res = [{"instrument_name": f"BTC-{ex}-{k}-{c}", "mark_iv": iv, "underlying_price": 100000}
               for k, c, iv in ((90000, "P", 55.0), (110000, "C", 45.0), (100000, "C", 48.0), (100000, "P", 49.0))]
        class R:
            def json(self): return {"result": res}
        X.S.get = lambda *a, **k: R()
        sk, atm, days = X.deribit_skew("BTC", now)
        self.assertAlmostEqual(sk, 10.0); self.assertAlmostEqual(atm, 48.0); self.assertTrue(19 <= days <= 21)


if __name__ == "__main__":
    unittest.main()
