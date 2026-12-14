"""Тесты раннего обнаружения xwarn: семьи, сверка событий без заглядывания, опережение, контроль, полный цикл."""
import importlib.util, math, os, random, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("warn_test"); mm.STATS_TOKEN = "S"
    xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
    sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
    os.environ["XW_ON"] = "0"
    try:
        spec = importlib.util.spec_from_file_location("xwarn_t", os.path.join(ROOT, "xwarn.py"))
        W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
    finally:
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    W.L.update({"w": [], "loaded": 1}); W.save = lambda: None
    return W, mm


def candles(t_last, n=60, path=None, base=100.0):
    d = {k: [] for k in "tohlcv"}
    for k in range(n):
        t = t_last - (n - 1 - k) * 3600
        c = base * (path[k] if path else 1.0)
        for key, v in zip("tohlcv", (t, c, c * 1.002, c * 0.998, c, 1e5)): d[key].append(v)
    return d


class Families(unittest.TestCase):
    def test_sources(self):
        W, _ = load()
        f = W.families("X", 0, {"up": 0.6, "dn": 0.3}, {"fomo": 90, "panic": 10, "перегруз": "лонги"},
                       [{"dir": -1, "code": "ПС3", "name": "лонги в ловушке"}], None, 3.5)
        fams = [x[0] for x in f]
        self.assertEqual(fams, ["модель", "корея", "толпа", "толпа"])        # 14.12: непроверенные ПС не участвуют
        self.assertEqual(W.side_of(f), -1)
        W.PSY_OK = {"ПС3"}
        f = W.families("X", 0, {"up": 0.6, "dn": 0.3}, {"fomo": 90, "panic": 10, "перегруз": "лонги"},
                       [{"dir": -1, "code": "ПС3", "name": "лонги в ловушке"}], None, 3.5)
        self.assertEqual([x[0] for x in f], ["модель", "корея", "толпа", "толпа", "психология"])
        W.PSY_OK = set()
        self.assertEqual(W.families("X", 0, {"up": 0.2, "dn": 0.1}, None, [], None, None), [])


class Resolve(unittest.TestCase):
    def test_event_lead_and_no_lookahead(self):
        W, _ = load()
        t0 = 1797000000 // 3600 * 3600
        path = [1.0] * 40 + [1.0, 0.99, 0.97, 0.95, 1.12] + [1.12] * 15        # событие вверх на 5-м часу после t0
        d = candles(t0 + 19 * 3600, n=60, path=path)
        w = {"c": "X", "t": t0 - 3000, "t0": t0, "px": 100.0, "side": 1, "семьи": ["модель"], "стадия": "предупреждение"}
        W.resolve(w, d, t0 + 30 * 3600)
        self.assertEqual(w["событие"], "вверх"); self.assertEqual(w["опережение_ч"], 5.0)
        self.assertAlmostEqual(w["против_до_события"], 0.05 + 0.00 + 0.002 * 0.95 * 1.0 / 1.0 - 0.0019, places=2)
        self.assertTrue(w["в_сторону"]); self.assertTrue(w["итог"])
        # тот же путь, но спайк ДО t0 не должен считаться событием
        path2 = [1.0] * 38 + [1.2] + [1.0] * 21
        d2 = candles(t0 + 19 * 3600, n=60, path=path2)
        w2 = {"c": "Y", "t": t0 - 3000, "t0": t0, "px": 100.0, "side": 0, "семьи": ["модель"], "стадия": "предупреждение"}
        W.resolve(w2, d2, t0 + 30 * 3600); self.assertIsNone(w2["событие"])


class Cycle(unittest.TestCase):
    def test_step_creates_warnings_and_control(self):
        W, _ = load()
        now_h = int(time.time()) // 3600 * 3600
        xf = types.ModuleType("xfree"); xf.CACHE = {f"C{k}": candles(now_h - 3600) for k in range(30)}
        xf.L = {"last": [{"coin": "C1", "up": 0.7, "dn": 0.2}]}
        xu = types.ModuleType("xupbit"); xu.L = {"pump_sig": [{"coin": "C2", "t": time.time() - 600, "src": "upbit", "ur1": 9}], "prem": []}
        xc = types.ModuleType("xcompass"); xc.L = {"now": {"C2": {"24h": {"decision": "SHORT"}}}}
        for n, m in (("xfree", xf), ("xupbit", xu), ("xcompass", xc)): sys.modules[n] = m
        try:
            W.step()
        finally:
            for n in ("xfree", "xupbit", "xcompass"): sys.modules.pop(n, None)
        ws = {w["c"]: w for w in W.L["w"] if w["стадия"] != "контроль"}
        self.assertEqual(set(ws), {"C1", "C2"})
        self.assertEqual(ws["C2"]["стадия"], "сигнал"); self.assertEqual(ws["C2"]["side"], -1)
        self.assertEqual(sum(w["стадия"] == "контроль" for w in W.L["w"]), 10)
        self.assertTrue(all(w["t0"] == now_h + 3600 for w in W.L["w"]))
        self.assertIn("предупреждений", W.brief())
        self.assertEqual(W.active_for("C1")["семьи"], ["модель"])


if __name__ == "__main__":
    unittest.main()
