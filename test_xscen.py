"""Тесты сценарного движка xscen. Запуск: python3 -m unittest discover -s tests -v"""
import math, os, random, sys, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)   # тест в корне или в tests/
sys.path.insert(0, ROOT)
import xscen


def flat(n=200):
    return [(0.0, 0.0, 0.0)] * n


class Bars(unittest.TestCase):
    def test_skips_broken(self):
        B = xscen.bars([1, 0, 1], [1.1, 1, 1.2], [0.9, 1, 0.8], [1.05, 1, -1])
        self.assertEqual(len(B), 1)
        self.assertAlmostEqual(B[0][2], math.log(1.05))

    def test_demean(self):
        B = xscen.demean([(0.02, -0.01, 0.01), (0.03, -0.02, 0.03)])
        self.assertAlmostEqual(sum(b[2] for b in B), 0.0)


class FirstTouch(unittest.TestCase):
    """Порядок касаний: свеча с обоими касаниями → стоп; иначе что раньше по времени."""

    def run1(self, B, side, tp=0.05, sl=0.03, H=None):
        B = B * 10                                     # движок требует ≥ 24 свечей; блок всегда стартует с кратного места
        H = H or 6
        res = []
        for seed in range(20):
            _, tc = xscen.simulate(B, 1, H, 1.0, 0.0, {"x": (tp, sl, side)}, seed=seed)
            res.append(tc["x"][0])
        return res

    def test_both_in_one_bar_long_is_stop(self):
        B = [(math.log(1.10), math.log(0.90), 0.0)] * 6
        self.assertTrue(all(abs(x + 0.03) < 1e-12 for x in self.run1(B, 1)))

    def test_both_in_one_bar_short_is_stop(self):
        B = [(math.log(1.10), math.log(0.90), 0.0)] * 6
        self.assertTrue(all(abs(x + 0.03) < 1e-12 for x in self.run1(B, -1)))

    def test_take_before_stop_across_bars(self):
        # каждая свеча: +6% вверх по максимуму, минимум не задет, закрытие 0 → лонг берёт тейк в первой же свече
        B = [(math.log(1.06), 0.0, 0.0)] * 6
        self.assertTrue(all(abs(x - 0.05) < 1e-12 for x in self.run1(B, 1)))

    def test_no_touch_returns_end_return_times_side(self):
        B = [(0.001, -0.001, 0.0)] * 6
        for side in (1, -1):
            self.assertTrue(all(abs(x) < 1e-12 for x in self.run1(B, side)))


class Drift(unittest.TestCase):
    def test_drift_whole_path(self):
        e, _ = xscen.simulate(flat(), 5, 72, 1.0, 0.001, seed=1)
        self.assertTrue(all(abs(x - 0.072) < 1e-9 for x in e))

    def test_drift_hours_stops_after_measured_horizon(self):
        e, _ = xscen.simulate(flat(), 5, 72, 1.0, 0.001, seed=1, drift_hours=24)
        self.assertTrue(all(abs(x - 0.024) < 1e-9 for x in e))

    def test_backward_compatible_default(self):
        rnd = random.Random(3)
        B = [(abs(rnd.gauss(0, .01)), -abs(rnd.gauss(0, .01)), rnd.gauss(0, .01)) for _ in range(300)]
        a = xscen.simulate(B, 50, 24, 1.2, 0.0005, {"L": (0.05, 0.03, 1)}, seed=9)
        b = xscen.simulate(B, 50, 24, 1.2, 0.0005, {"L": (0.05, 0.03, 1)}, seed=9, drift_hours=None)
        self.assertEqual(a, b)

    def test_calibrate_drift_hits_target(self):
        rnd = random.Random(5)
        B = xscen.demean([(abs(rnd.gauss(0, .01)), -abs(rnd.gauss(0, .01)), rnd.gauss(0, .012)) for _ in range(720)])
        d = xscen.calibrate_drift(B, 24, 1.0, 0.6, 0.05, side=-1, n=2000, seed=2)
        e, _ = xscen.simulate(B, 2000, 24, 1.0, 0.0, seed=2)
        p = sum(1 for x in e if math.expm1(x + d * 24) <= -0.05) / len(e)
        self.assertAlmostEqual(p, 0.6, delta=0.01)


class Summary(unittest.TestCase):
    def test_probabilities_consistent(self):
        rnd = random.Random(1)
        B = xscen.demean([(abs(rnd.gauss(0, .01)), -abs(rnd.gauss(0, .01)), rnd.gauss(0, .01)) for _ in range(720)])
        e, tc = xscen.simulate(B, 1000, 24, 1.0, 0.0, {"L": (0.05, 0.03, 1)}, seed=4)
        s = xscen.summarize(e, 0.02)
        self.assertAlmostEqual(s["up"] + s["down"] + s["sideways"], 1.0, places=6)
        self.assertLessEqual(s["q05"], s["q25"]); self.assertLessEqual(s["q25"], s["median"]); self.assertLessEqual(s["median"], s["q75"])
        t = xscen.trade_stats(tc["L"], 0.05, 0.03, 0.0025)
        self.assertLessEqual(t["p_tp"] + t["p_sl"], 1.0)


if __name__ == "__main__":
    unittest.main()
