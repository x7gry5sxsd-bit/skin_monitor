import random, unittest, live as V
class T(unittest.TestCase):
    def mk(s, n=400, lead=0.0, jump=0.0):
        M = V.Market(); t = 1.8e9
        for i in range(n): t = 1.8e9 + 3 * i; j = jump if i >= n - 5 else 0; l = lead if i == n - 1 else 0; p = 10 * (1 + j); M.add(t, {"A": (p * .9995, p * 1.0005, 1e6), "B": (1, 1.001, 1e6)}, {"A": (p * (1 + l), 1e7), "B": (1.0005, 1e7)}, {})
        return M, t
    def test_quiet(s): M, t = s.mk(); s.assertEqual(list(V.gaps(M, t)) + list(V.bursts(M, t)), [])
    def test_gap(s): M, t = s.mk(lead=.012); g = list(V.gaps(M, t)); s.assertEqual([(x["c"], x["s"], x["г"]) for x in g], [("A", 1, "отставание 1%")])
    def test_burst(s): M, t = s.mk(jump=.03); g = list(V.bursts(M, t)); s.assertEqual([(x["c"], x["s"]) for x in g], [("A", -1)])
    def test_task(s):
        M, t = s.mk(); M.bn = {'A': 6000.0}; L = [dict(time=(t - 20) * 1e3, user="0x1234567", hash="h", action=dict(twap=dict(a=0, b=True, s="60000", m=30)), error=None)]; seen = set(); g = list(V.tasks(M, t, ["A"], seen, L)); s.assertEqual((g[0]["s"], g[0]["г"]), (1, "обязан от 20%")); s.assertEqual(list(V.tasks(M, t, ["A"], seen, L)), []); s.assertEqual(list(V.tasks(M, t + 999, ["A"], set(), L)), [])
    def test_money(s):
        M, t = s.mk(lead=.012); m = V.Mind(); last = {}; g = V.new(next(V.gaps(M, t)), M, m, t, last); s.assertEqual(g["вслух"], 0); s.assertIsNone(V.new(next(V.gaps(M, t)), M, m, t + 5, last)); P = [g]; V.follow(P, M, t + 1); s.assertNotIn("вход", g); V.follow(P, M, t + 3); s.assertEqual(g["вход"][:2], [10 * .9995, 10 * 1.0005])
        M.q["A"] = (10.1, 10.11, 1e6); s.assertEqual(V.follow(P, M, t + 62), []); V.follow(P, M, t + 64); s.assertAlmostEqual(g["и"]["1"][0], 10.1 / 10.005 - 1 - .001, 4)
        V.follow(P, M, t + 500); s.assertIsNone(g["и"]["5"]); s.assertEqual(len(V.follow(P, M, t + 1300)), 1)
    def test_voice_speaks_only_after_live_income(s):
        m = V.Mind(); f = lambda v, n: [m.learn(dict(г="отставание 1%", t=1.8e9 + 3600 * i, c=f"C{i}", и={str(h): [v + random.gauss(0, .001), v, 0] for h in V.HZ})) for i in range(n)]; s.assertFalse(m.best("отставание 1%", 1.8e9)[2]); f(.01, 20); s.assertFalse(m.best("отставание 1%", 1.8e9 + 1e5)[2]); f(.01, 40); s.assertTrue(m.best("отставание 1%", 1.8e9 + 2e5)[2]); f(-.03, 200); s.assertFalse(m.best("отставание 1%", 1.8e9 + 8e5)[2])
    def test_verdict(s):
        D = [dict(t=1.8e9 + i * 900, c=f"C{i % 50}", г="вынос", h=5, вслух=1, и={"5": [.004 + random.gauss(0, .002), .005, -.002]}) for i in range(400)]; s.assertEqual(V.verdict(D, 1.8e9)["итог"], "работает"); [g["и"].__setitem__("5", [-.001, 0, -.001]) for g in D]; s.assertEqual(V.verdict(D, 1.8e9)["итог"], "не работает"); s.assertEqual(V.verdict([], 1.8e9)["итог"], "идёт"); s.assertEqual(V.verdict([], V.END)["итог"], "не работает"); s.assertTrue(V.table(D))
unittest.main()
