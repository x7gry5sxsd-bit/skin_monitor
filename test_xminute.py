"""Тесты минуты выплаты: прогноз сохраняется до выплаты, сверка через 60 с, контроль, доверие, деньги, страницы. Без сети."""
import importlib.util, json, os, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)


def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("minute_test"); mm.STATS_TOKEN = "S"; xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: xp.db.append(a) if not fetch else []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp; os.environ["XMN_ON"] = "0"
    try: sp = importlib.util.spec_from_file_location("xminute_t", os.path.join(ROOT, "xminute.py")); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    finally:
        for k, v in old.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    M.ON = True; M.L.update(log=[], loaded=1); return M, mm, xp


T = 1798606800
def ct(c, r, t=T, **k): return {"name": c + "_USDT", "funding_rate_indicative": str(r), "funding_next_apply": t, **k}


class Ex:
    def map(self, f, x): return [f(i) for i in x]


class Minute(unittest.TestCase):
    def setUp(self): self.M, self.mm, self.xp = load()

    def test_steps_and_pick(self):
        M = self.M; self.assertEqual([M.step_of(r)[0] for r in (-.02, -.01, -.007, -.004, -.0025, .003)], ["≤ −1%", "≤ −1%", "−1…−0,5%", "−0,5…−0,3%", "−0,3…−0,2%", "≥ +0,2%"]); self.assertIsNone(M.step_of(-.001)); self.assertIsNone(M.step_of(.0001))
        b, c = M.pick([ct("A", -.01), ct("B", -.0001), ct("C", -.02, T + 3600), ct("D", -.02, in_delisting=True), ct("E", -.003)], T); self.assertEqual([x[0] for x in b], ["A", "E"]); self.assertEqual([x[0] for x in c], ["B"])

    def run_hour(self, move, C=None):
        M = self.M; clk = [T - 100]; saved = []
        M.contracts = lambda: C or [ct("A", -.012), ct("E", -.0025), ct("B", 0.0)]
        def book(c):
            p = 100 * (1 + (move.get(c, 0) if clk[0] >= T else 0)); return p * .9995, p * 1.0005
        M.book = book; M.save = lambda: saved.append((clk[0], json.loads(json.dumps(M.L["log"])))); M.hour(T, Ex(), sleep=lambda s: clk.__setitem__(0, clk[0] + s), clock=lambda: clk[0]); return saved

    def test_saved_before_payout_and_settled_after(self):
        s = self.run_hour({"A": -.012, "E": .001}); self.assertLess(s[0][0], T); self.assertTrue(all("верно" not in f for f in s[0][1])); L = {f["c"]: f for f in self.M.L["log"]}
        self.assertEqual((L["A"]["верно"], L["E"]["верно"], L["B"]["верно"], L["B"]["ступень"]), (1, 0, 0, "контроль")); self.assertTrue(L["A"]["голос"]); self.assertFalse(L["E"]["голос"])
        for k in ("куда", "p", "px", "ставка"): self.assertEqual(s[0][1][0][k], self.M.L["log"][0][k])

    def test_paper_entry_is_after_the_drop(self):                 # вся просадка в первую секунду: вход после неё даёт только издержки
        self.run_hour({"A": -.012}); f = next(f for f in self.M.L["log"] if f["c"] == "A"); self.assertAlmostEqual(f["бумага_5с"], -.002, 4)

    def test_dead_book_has_no_voice(self):
        F = self.M.forecast(T, [("A", -.012), ("Z", -.012)], [], {"A": (99.95, 100.05), "Z": (99, 101)}); self.assertEqual([f["голос"] for f in F], [True, False])

    def test_no_price_is_not_a_miss(self):
        M = self.M; F = M.forecast(T, [("A", -.02)], [], {"A": (1, 1.001)}); M.settle(F, {}); self.assertIsNone(F[0]["верно"])

    def fill(self, nm, days, hit, n=3, paper=None):
        for d in range(days):
            for j in range(n): self.M.L["log"].append({"T": T - d * 86400, "c": f"Z{j}", "ступень": nm, "верно": hit(d, j), "куда": -1, "p": .8, "голос": True, "ставка": -.01, "ход": -.01, **({"бумага_5с": paper} if paper is not None else {})})

    def test_trust(self):
        M = self.M; self.assertGreater(M.prob("≤ −1%"), .84); self.assertTrue(M.trust("≤ −1%")[0]); self.fill("≤ −1%", 7, lambda d, j: 0); self.assertTrue(M.trust("≤ −1%")[0]); self.fill("≤ −1%", 9, lambda d, j: 0); self.assertFalse(M.trust("≤ −1%")[0])
        self.assertFalse(M.trust("≥ +0,2%")[0]); self.fill("≥ +0,2%", 10, lambda d, j: 1); self.assertTrue(M.trust("≥ +0,2%")[0])

    def test_money(self):
        M = self.M; self.assertEqual(M.money()[0], "копим"); self.fill("≤ −1%", 25, lambda d, j: 1, paper=-.001); self.assertEqual(M.money()[0], "закрыть"); M.L["log"] = []; self.fill("≤ −1%", 25, lambda d, j: 1, paper=.003)
        for i, f in enumerate(M.L["log"]): f["бумага_5с"] += .001 * (i // 3 % 2)
        self.assertEqual(M.money()[0], "кандидат")

    def test_card_line_and_pages(self):
        M = self.M; t = int(time.time()); M.L["next"] = {"A": {"T": t + 600, "ставка": -.012}, "E": {"T": t + 600, "ставка": -.0025}}; self.assertIn("ниже", M.for_coin("A")["словами"]); self.assertIsNone(M.for_coin("E")); self.assertIsNone(M.for_coin("Q")); self.run_hour({"A": -.012}); c = self.mm.app.test_client()
        for u in ("/minute", "/minute/brief", "/minute/log"): self.assertEqual(c.get(u).status_code, 403); self.assertEqual(c.get(u + "?t=S").status_code, 200)
        self.assertIn("верно", c.get("/minute?t=S").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
