"""Тесты xage: свежесть, таяние истории, состояния, доход. Без сети."""
import unittest
import xage as A

D = 86400; NOW = A.BORN + D


class Age(unittest.TestCase):
    def test_fresh(self): self.assertEqual(A.fresh(NOW, NOW), 1); self.assertAlmostEqual(A.fresh(NOW + 30 * D, NOW), .5); self.assertEqual(A.fresh(NOW, NOW + 9 * D), 1)
    def test_history_melts_without_live(self):
        self.assertAlmostEqual(A.prob(.7, 30, [], A.BORN), .7); self.assertAlmostEqual(A.prob(.7, 30, [], A.BORN + 180 * D), .6); self.assertLess(A.prob(.7, 30, [], A.BORN + 720 * D), .52)
    def test_live_keeps_and_kills(self):
        t = A.BORN + 60 * D; good = [(t - k * D, .7) for k in range(60)]; bad = [(t - k * D, .4) for k in range(60)]; self.assertGreater(A.prob(.7, 30, good, t), .67); self.assertLess(A.prob(.7, 30, bad, t), .53)
    def test_recent_outweighs_old(self):
        t = A.BORN + 90 * D; up = [(t - k * D, 1.0 if k < 20 else .0) for k in range(60)]; dn = [(t - k * D, .0 if k < 20 else 1.0) for k in range(60)]; self.assertGreater(A.mean(up, t)[0], .33 + .05); self.assertLess(A.mean(dn, t)[0], .67 - .05)
    def test_states(self):
        g = lambda v, n=24: [(NOW - k * D, x + (.05 if k % 2 else -.05)) for k, x in enumerate([v] * n)]
        self.assertEqual(A.state(.6, g(.9, 5), NOW), "мало живых сверок"); self.assertEqual(A.state(.6, g(.8), NOW), "крепнет"); self.assertEqual(A.state(.6, g(.55), NOW), "стареет"); self.assertEqual(A.state(.6, g(.6), NOW), "держится"); self.assertEqual(A.state(.6, g(.45), NOW), "погасла"); self.assertEqual(A.state(.6, [], NOW), "мало живых сверок")
    def test_income(self):
        v = lambda m, n: [(NOW - k * D, m + (.01 if k % 2 else -.01)) for k in range(n)]
        self.assertIn("пока неизвестно: 0 из 10", A.income([], NOW)); self.assertIn("3 из 10", A.income(v(.05, 3), NOW)); self.assertIn("остаётся: +5,0%", A.income(v(.05, 20), NOW)); self.assertIn("не остаётся: −2,0%", A.income(v(-.02, 20), NOW)); self.assertIn("не доказан", A.income(v(.001, 20), NOW))


if __name__ == "__main__": unittest.main()
