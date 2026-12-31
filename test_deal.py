import sys, math, time, unittest, numpy as np
sys.path.insert(0, "service"); import deal as D
class EXs:
    def submit(s, f, *a): return None
    def map(s, f, xs): return [f(x) for x in xs]
class T(unittest.TestCase):
    def setUp(s):
        D.EX = EXs(); D.SE.clear(); D.B = D.Book(); s.now = 1798740295.
        for c in ("BTC", "AAA"): z = D.Coin(c, 1.); D.SE[c] = z; s.fill(z, 100.)
    def fill(s, z, p, ls=1.0):
        t5 = int(s.now//300)
        for k in range(0, 400): z.B[t5-k] = [1000., 500., 1e6, ls, p, t5-k]
        for m in range(400): z.mp[int(s.now//60)-m] = math.log(p)
        z.oi = 1e6/p; z.last = p; z.bid, z.ask = p-.05, p+.05; z.t = s.now; z.nxt = 0; z.s7 = .1; z.vol = 5e6; z.age = 720; z.W = np.full(8, .5)
    def px(s, z, p, dt):
        s.now += dt; z.bid, z.ask = p-.05, p+.05; z.last = p; z.t = s.now; z.mp[int(s.now//60)] = math.log(p); t5 = int(s.now//300); z.B.setdefault(t5, [1000., 500., z.oi*p, 1., p, t5]); D.SE["BTC"].t = s.now
    def enter(s, w=1): return D.enter(D.SE["AAA"], w, s.now, dict(new=50, s=10, pr=.1, acc=2, r=10, sh=40))
    def test_short_hold(s):
        g = s.enter(); z = D.SE["AAA"]; s.assertEqual(g["px"], 99.95); s.px(z, 90., 60); D.track(s.now); v = D.value(g, z.ask); s.assertAlmostEqual(v["держать"], 1-90.05/99.95-.001, 5); s.assertEqual(v["держать"], v["живая"]) if not g["флаги"] else None
    def test_long_price(s): g = s.enter(5); s.assertEqual((g["s"], g["px"]), (1, 100.05))
    def test_cooldown(s): s.assertIsNotNone(s.enter()); s.assertIsNone(s.enter())
    def test_stop(s):
        g = s.enter(); z = D.SE["AAA"]; s.px(z, 130., 60); D.track(s.now); a = g["стоп"]; s.assertLess(a, -.25); s.px(z, 80., 60); D.track(s.now); v = D.value(g, z.ask); s.assertEqual(v["стоп"], round(a, 5)); s.assertGreater(v["держать"], .19)
    def test_flags_two_exit(s):
        g = s.enter(); z = D.SE["AAA"]; s.px(z, 101., 1); D.track(s.now); s.assertEqual(g["сек"]["w"], 1.)
        for k in range(12): z.B[int(s.now//300)-k][1] = 900.                                    # против нас бьют по рынку
        s.px(z, 101., 1); D.track(s.now); s.assertEqual(g["сек"]["w"], .5); s.assertIn("против нас бьют", g["горит"][0])
        z.oi *= 1.05; s.px(z, 102., 1); D.track(s.now); s.assertEqual(g["сек"]["w"], 0.); w = D.value(g, z.ask)["живая"]; s.px(z, 150., 1); D.track(s.now); s.assertEqual(D.value(g, z.ask)["живая"], w); want = .5*(1-101.05/99.95)+.5*(1-102.05/99.95)-.001; s.assertAlmostEqual(w, want, 5)
    def test_initial_flag_ignored(s):
        z = D.SE["AAA"]
        for k in range(14): z.B[int(s.now//300)-k][1] = 900.
        g = s.enter(); s.assertTrue(g["было"][2]); s.px(z, 100., 1); D.track(s.now); s.assertEqual(g["сек"]["w"], 1.)
    def test_minute_variant_later(s):
        g = s.enter(); z = D.SE["AAA"]
        for k in range(12): z.B[int(s.now//300)-k][1] = 900.
        s.px(z, 101., 2); D.track(s.now); s.assertEqual((g["сек"]["w"], g["мин"]["w"]), (.5, 1.)); s.px(z, 103., 60); D.track(s.now); s.assertEqual(g["мин"]["w"], .5)
    def test_funding(s):
        z = D.SE["AAA"]; z.fr = .001; z.nxt = int(s.now)+30; g = s.enter(); s.px(z, 100., 10); D.track(s.now); s.px(z, 100., 40); D.track(s.now); s.assertAlmostEqual(g["f"], -.001); D.track(s.now); s.assertAlmostEqual(g["f"], -.001)
    def test_finish_and_score(s):
        g = s.enter(); z = D.SE["AAA"]; s.px(z, 95., 86400); D.track(s.now); s.assertEqual(len(D.B.open), 0); q = D.score(); s.assertEqual(q["1"]["держать"]["n"], 1); s.assertAlmostEqual(q["все"]["держать"]["сумма"], 1-95.05/99.95-.001, 4); s.assertEqual(g["итог"]["держать"], D.B.done[0]["итог"]["держать"]); import json; json.dumps(D.dump())
    def test_rise(s):
        z = D.SE["AAA"]; D.js = lambda *a, **k: None; z.bid, z.ask = 111.9, 112.; z.t = s.now
        for k in range(12): z.B[int(s.now//300)-k][1] = 400.
        z.s7 = .03; D.rise(s.now); g = list(D.B.open.values())[0]; s.assertEqual(g["w"], 6); s.assertIn("40%", g["почему"])
    def test_inflow(s): z = D.SE["AAA"]; s.assertAlmostEqual(z.infl(s.now, 12), .1*1000/1e6, 6)
unittest.main()
