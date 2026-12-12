"""Тесты протокола research/sc_val.py на синтетических свечах (нужен numpy; без него — пропуск).
Проверяют: нулевые свечи не выкидываются, дыры во времени отсекаются, пары без повторов, нет заглядывания в будущее
(на случайном блуждании навык направления не может быть заметно > 0), а намеренная утечка ловится."""
import os, sys, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)   # тест в корне или в tests/
sys.path.insert(0, os.path.join(ROOT, "research")); sys.path.insert(0, ROOT)
try:
    import numpy as np
except ImportError:                                           # на Render numpy нет — тест только для исследовательской среды
    np = None

if np is not None:
    os.environ.update({"SC_PATHS": "200", "SC_T0": "1768435200", "SC_T1": str(1768435200 + 120 * 86400)})
    import sc_val


def walk(n, seed, t0, zero_every=0):
    rnd = np.random.default_rng(seed)
    r = rnd.normal(0, 0.012, n)
    c = 100 * np.exp(np.cumsum(r)); o = np.concatenate([[100], c[:-1]])
    h = np.maximum(o, c) * np.exp(np.abs(rnd.normal(0, 0.005, n))); l = np.minimum(o, c) * np.exp(-np.abs(rnd.normal(0, 0.005, n)))
    v = np.full(n, 5e4)
    if zero_every:
        k = np.arange(n) % zero_every == 0
        h[k] = o[k]; l[k] = o[k]; c[k] = o[k]; v[k] = 0
        c = c.copy()
    t = t0 + 3600 * np.arange(n)
    return np.column_stack([t, o, h, l, c, v]).astype(float)


@unittest.skipIf(np is None, "numpy нет")
class Protocol(unittest.TestCase):
    T0 = 1768435200 - 40 * 86400

    def test_zero_volume_kept_and_gaps_rejected(self):
        a = walk(2000, 1, self.T0, zero_every=7)
        i = 900
        self.assertIsNotNone(sc_val.one(a, i, 24, "Z"))
        b = np.delete(a, 850, axis=0)                          # дыра в истории
        self.assertIsNone(sc_val.one(b, i, 24, "Z"))
        c = np.delete(a, i + 5, axis=0)                        # дыра в горизонте
        self.assertIsNone(sc_val.one(c, i, 24, "Z"))

    def test_pairs_unique(self):
        D = {f"C{k}": walk(1300, k, self.T0) for k in range(5)}
        p = sc_val.sample_pairs(D, 400)
        self.assertEqual(len(p), len(set(p)))

    def test_no_lookahead_on_random_walk_and_leak_is_caught(self):
        D = {f"C{k}": walk(4400, 100 + k, self.T0) for k in range(12)}
        pairs = sc_val.sample_pairs(D, 900)
        rows = sc_val.build(D, 24, pairs)
        self.assertGreater(len(rows), 300)
        band = 0.02
        f_m = lambda x: sc_val.brier3(x["ewma"]["up"], x["ewma"]["dn"], x["r"], band)
        f_b = lambda x: sc_val.brier3(x["clim"]["up"], x["clim"]["dn"], x["r"], band)
        k, ci = sc_val.skill_ci(rows, f_m, f_b, n_boot=300)
        self.assertLess(ci[0], 0.01)                           # честный протокол: преимущества нет
        # намеренная утечка: «модель» знает знак будущего хода → навык обязан стать большим
        leak = lambda x: sc_val.brier3(0.9 if x["r"] > band else 0.05, 0.9 if x["r"] < -band else 0.05, x["r"], band)
        k2, ci2 = sc_val.skill_ci(rows, leak, f_b, n_boot=300)
        self.assertGreater(ci2[0], 0.3)


if __name__ == "__main__":
    unittest.main()
