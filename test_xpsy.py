"""Тесты xpsy (психология рынка) без сети и базы. Проверяют формулы предрегистрации ПС, индексы, полный цикл и связь с xcompass."""
import math, os, random, sys, threading, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)   # тест в корне или в tests/
sys.path.insert(0, ROOT)
os.environ["XPS_ON"] = "0"; os.environ["XCP_ON"] = "0"; os.environ["XPS_GAP"] = "0"

from flask import Flask
mm = types.ModuleType("mm_scanner"); mm.app = Flask("test_xpsy"); mm.STATS_TOKEN = "S"
xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
sys.modules.setdefault("mm_scanner", mm); sys.modules.setdefault("xpaper", xp)
import xpsy as P

NOW_H = 1797000000 // 3600 * 3600


def series(n=400, seed=1, drift=0.0, vol=0.01, v=1e5, end=None):
    rnd = random.Random(seed); end = end or NOW_H - 3600
    d = {k: [] for k in "tohlcv"}; p = 100.0
    for k in range(n):
        o = p; c = o * math.exp(drift + rnd.gauss(0, vol))
        h = max(o, c) * (1 + abs(rnd.gauss(0, vol / 3))); l = min(o, c) * (1 - abs(rnd.gauss(0, vol / 3)))
        for key, x in zip("tohlcv", (end - (n - 1 - k) * 3600, o, h, l, c, v)): d[key].append(x)
        p = c
    return d


def set_last(d, o=None, h=None, l=None, c=None, v=None):
    for key, x in (("o", o), ("h", h), ("l", l), ("c", c), ("v", v)):
        if x is not None: d[key][-1] = x


def crow(n=170, lsr_last=1.0, lsr_hist=1.0, oi_now=1.06e6, oi_before=1e6, taker=1.0, end=NOW_H - 3600):
    """14.12: строка time=T — час [T, T+1 ч); последний закрытый час к NOW_H — T = NOW_H − 1 ч."""
    rows = []
    for k in range(n):
        t = end - (n - 1 - k) * 3600
        rows.append({"time": t, "lsr_account": lsr_hist + 0.001 * (k % 7), "open_interest_usd": oi_before,
                     "lsr_taker": 1.0, "long_liq_usd": 0, "short_liq_usd": 0})
    rows[-1].update(lsr_account=lsr_last, open_interest_usd=oi_now, lsr_taker=taker)
    rows.append({"time": end + 3600, "lsr_account": 99, "open_interest_usd": 1, "lsr_taker": 9})   # текущий незакрытый час — должен отсечься
    return rows


def feats(d, news=None, crowd=None, fund=0.0):
    k = P.candle_feats(d, NOW_H)
    return {"candle": k, "news": news, "crowd": crowd, "fund": fund, "closes": list(d["c"][-60:])}


class Candles(unittest.TestCase):
    def test_stale_is_none(self):
        self.assertIsNone(P.candle_feats(series(end=NOW_H - 4 * 3600), NOW_H))

    def test_sweep_high_and_return(self):
        d = series(seed=2); hi = max(d["h"][-25:-1])
        set_last(d, o=hi * 0.99, h=hi * 1.02, l=hi * 0.98, c=hi * 0.985, v=2e5)
        k = P.candle_feats(d, NOW_H)
        self.assertTrue(k["sweep_hi"]); self.assertFalse(k["sweep_lo"])
        codes = [c for c, _ in P.detect("X", feats(d), NOW_H)]
        self.assertIn("ПС8в", codes)

    def test_exhaustion_streak(self):
        d = series(seed=3)
        p = d["c"][-9]
        for j in range(8, 0, -1):
            i = -j; o = p; c = p * 1.008
            d["o"][i], d["c"][i], d["h"][i], d["l"][i] = o, c, c * 1.001, o * 0.999
            d["v"][i] = 3e5 if j > 4 else 1e5
            p = c
        k = P.candle_feats(d, NOW_H)
        self.assertGreaterEqual(k["streak"], 8)
        self.assertIn("ПС10", [c for c, _ in P.detect("X", feats(d), NOW_H)])


class Crowd(unittest.TestCase):
    def test_future_rows_dropped_and_percentile(self):
        f = P.crowd_feats(crow(lsr_last=2.0), NOW_H)
        self.assertEqual(f["lsr"], 2.0); self.assertGreaterEqual(f["lsr_pct"], 0.99)
        self.assertAlmostEqual(f["oi6"], 0.06, places=6)

    def test_trapped_longs_and_shorts(self):
        d = series(seed=4, vol=0.0005)
        hi = P.crowd_feats(crow(lsr_last=3.0), NOW_H)
        lo = P.crowd_feats(crow(lsr_last=0.2), NOW_H)
        self.assertIn("ПС3", [c for c, _ in P.detect("X", feats(d, crowd=hi), NOW_H)])
        self.assertIn("ПС3з", [c for c, _ in P.detect("X", feats(d, crowd=lo), NOW_H)])
        flat = P.crowd_feats(crow(lsr_last=3.0, oi_now=1e6), NOW_H)          # ОИ не растёт → нет ловушки
        self.assertNotIn("ПС3", [c for c, _ in P.detect("X", feats(d, crowd=flat), NOW_H)])

    def test_absorption(self):
        d = series(seed=5); set_last(d, c=d["o"][-1] * 1.001, v=3e5)
        cr = P.crowd_feats(crow(taker=0.5, oi_now=1e6), NOW_H)
        self.assertIn("ПС6", [c for c, _ in P.detect("X", feats(d, crowd=cr), NOW_H)])
        d2 = series(seed=5); set_last(d2, c=d2["o"][-1] * 0.98, v=3e5)          # цена упала — не поглощение
        self.assertNotIn("ПС6", [c for c, _ in P.detect("X", feats(d2, crowd=cr), NOW_H)])


class News(unittest.TestCase):
    def mk(self, age_h, d, coin="X", s=1.5):
        return {"seen": NOW_H - age_h * 3600, "dir": d, "strength": s, "coins": [coin]}

    def test_attention_needs_history(self):
        nf = P.news_feats([self.mk(1, 1), self.mk(2, 1)], NOW_H)
        self.assertIsNone(nf["X"]["attention"])
        nf = P.news_feats([self.mk(1, 1)] * 6 + [self.mk(24 * k + 5, 0) for k in range(1, 5)], NOW_H)
        self.assertGreater(nf["X"]["attention"], 3)

    def test_good_news_no_rise_and_bad_news_no_fall(self):
        d = series(seed=6, vol=0.0005); set_last(d, v=4e5)
        good = P.news_feats([self.mk(2, 1), self.mk(2.5, 1)], NOW_H + 300)["X"]
        self.assertIn("ПС1", [c for c, _ in P.detect("X", feats(d, news=good), NOW_H + 300)])
        bad = P.news_feats([self.mk(5, -1), self.mk(5.5, -1)], NOW_H + 300)["X"]
        self.assertIn("ПС2", [c for c, _ in P.detect("X", feats(d, news=bad), NOW_H + 300)])
        d2 = series(seed=6, vol=0.0005)
        for j in range(1, 6): d2["c"][-j] = d2["c"][-j] * 0.95                  # после плохой новости упало на 5%
        self.assertNotIn("ПС2", [c for c, _ in P.detect("X", feats(d2, news=bad), NOW_H + 300)])

    def test_chase(self):
        d = series(seed=7, drift=0.007, vol=0.002)
        nf = P.news_feats([self.mk(1, 1)] * 6 + [self.mk(24 * k + 5, 0) for k in range(1, 5)], NOW_H)["X"]
        self.assertIn("ПС4", [c for c, _ in P.detect("X", feats(d, news=nf, fund=0.0005), NOW_H)])
        self.assertNotIn("ПС4", [c for c, _ in P.detect("X", feats(d, news=nf, fund=-0.0005), NOW_H)])


class Indices(unittest.TestCase):
    def test_ranges(self):
        F = {f"C{k}": feats(series(seed=10 + k, drift=0.001 * (k - 5))) for k in range(10)}
        ix = P.indices(F)
        for c, v in ix.items():
            self.assertTrue(0 <= v["fomo"] <= 100 and 0 <= v["panic"] <= 100)
        self.assertGreater(ix["C9"]["fomo"], ix["C0"]["fomo"])
        self.assertGreater(ix["C0"]["panic"], ix["C9"]["panic"])

    def test_world_index(self):
        v, parts = P.world_index({"fng": 7, "доля_растущих": 0.3, "тон_новостей_24ч": -8})
        self.assertLess(v, 0); self.assertTrue(all(-100 <= x <= 100 for x in parts.values()))
        self.assertIsNone(P.world_index({"fng": 50})[0])


class Cycle(unittest.TestCase):
    def setUp(self):
        self.ev = []
        xb = types.ModuleType("xbase"); xb.ST = {"loaded": 1, "fng": {"v": 7}, "dv": {"BTC": {"dvol": 67.8}}, "cnt": {}}
        xb.LOCK = threading.RLock()
        xb.add_event = lambda eid, t, kind, sub, sym, info=None, src="gate", now=None: self.ev.append((eid, kind, sub, sym, info)) or True
        sys.modules["xbase"] = xb
        d = series(seed=2); hi = max(d["h"][-25:-1]); set_last(d, o=hi * 0.99, h=hi * 1.02, l=hi * 0.98, c=hi * 0.985, v=2e5)
        xf = types.ModuleType("xfree"); xf.CACHE = {"AAA": d, "BBB": series(seed=8), "CCC": series(seed=9)}; sys.modules["xfree"] = xf
        P.tickers = lambda: {"AAA": (5e6, 0.0001), "BBB": (4e6, -0.0001), "CCC": (1e6, 0.0)}
        P.cstats = lambda c: crow(end=int(time.time()) // 3600 * 3600)
        P.L.clear(); P.L.update({"world": [], "flags": [], "cool": {}, "view": {}, "loaded": 1})

    def tearDown(self):
        for n in ("xbase", "xfree"): sys.modules.pop(n, None)

    def test_step_pushes_events_with_side_and_cooldown(self):
        now_h = int(time.time()) // 3600 * 3600
        for c in ("AAA", "BBB", "CCC"):                       # сдвинуть свечи к текущему часу
            d = sys.modules["xfree"].CACHE[c]; sh = (now_h - 3600) - d["t"][-1]
            d["t"] = [t + sh for t in d["t"]]
        P.step()
        self.assertIsNone(P.L.get("err"))
        self.assertEqual(set(P.L["view"]), {"AAA", "BBB", "CCC"})
        psy = [e for e in self.ev if e[2].startswith("ПС8в")]
        self.assertEqual(len(psy), 1)
        self.assertEqual(psy[0][1], "psy"); self.assertEqual(psy[0][4]["ожидание"], "шорт")
        n = len(self.ev); P.L["t_run"] = 0; P.step()
        self.assertEqual(len([e for e in self.ev if e[2].startswith("ПС8в")]), 1)  # сутки не повторяется
        self.assertIsNotNone(P.L["world"][-1]["эмоция_рынка"])
        self.assertIn("ЭМОЦИЯ РЫНКА", P.brief())

    def test_no_xbase_no_crash(self):
        sys.modules.pop("xbase", None)
        now_h = int(time.time()) // 3600 * 3600
        for c in ("AAA", "BBB", "CCC"):
            d = sys.modules["xfree"].CACHE[c]; sh = (now_h - 3600) - d["t"][-1]; d["t"] = [t + sh for t in d["t"]]
        P.step()
        self.assertTrue(all(not f["base"] for f in P.L["flags"]))


class CompassLink(unittest.TestCase):
    def test_psychology_is_argument_only(self):
        os.environ["XCP_ON"] = "0"
        import xcompass as X
        now = time.time()
        sys.modules["xpsy"] = P
        P.L.clear(); P.L.update({"view": {"QQQ": {"fomo": 95, "panic": 5, "перегруз": "лонги", "толпа_к_неделе": 0.97}},
                                 "flags": [{"t": int(now), "c": "QQQ", "code": "ПС3", "dir": -1, "v": {"x": 1}}]})
        d = {k: [] for k in "tohlcv"}; rnd = random.Random(1); p = 100.0; t_end = int(now) // 3600 * 3600 - 3600
        for k in range(730):
            o = p; c = o * math.exp(rnd.gauss(0, .01))
            for key, v in zip("tohlcv", (t_end - (729 - k) * 3600, o, max(o, c) * 1.002, min(o, c) * 0.998, c, 1e5)): d[key].append(v)
            p = c
        res = X.forecast("QQQ", d, now, {}, {})
        for H, v in res.items():
            self.assertEqual(v["decision"], "NO TRADE")                       # довод не делает сделку
            self.assertEqual(v["psychology"]["fomo"], 95)
            self.assertTrue(any("психология/ПС3" in s for s in v["counter_evidence"]))
        sys.modules.pop("xpsy", None)


if __name__ == "__main__":
    unittest.main()
