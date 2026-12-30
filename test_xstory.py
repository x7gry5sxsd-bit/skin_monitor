"""Тесты xstory: журнал входов, главный участник, запись до исхода, сверка с рынком, доверие, молчание, страницы. Без сети."""
import importlib.util, json, math, os, random, sys, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
H = 1798600000 // 86400 * 86400 + 3600                                            # 01:00 UTC


def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("story_test"); mm.STATS_TOKEN = "S"; xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: xp.db.append(a) if not fetch else []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp; os.environ["XST_ON"] = "0"
    try: sp = importlib.util.spec_from_file_location("xstory_t", os.path.join(ROOT, "xstory.py")); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    finally:
        for k, v in old.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    return M, mm, xp


def world(n=80, h=H):
    """n монет: чем больше номер, тем прыгучее и тем больше новых за сутки."""
    C, R, TK = {}, {}, {}
    for k in range(n):
        r = random.Random(k); p = 1.0; d = {x: [] for x in "tohlcv"}; oi = 1e7; q = {}
        for i in range(724):
            t = h - (724 - i) * 3600; a = p; p *= math.exp(r.gauss(0, .002 + .0002 * k)); fresh = i >= 700; oi *= 1 + (.01 * k / n if fresh else 0)
            for x, v in zip("tohlcv", (t, a, max(a, p), min(a, p), p, 2e5 + (1e4 * k * k if fresh else 0))): d[x].append(v)
            q[t] = (oi, .5, 1.2)
        C[f"C{k}"], R[f"C{k}"], TK[f"C{k}"] = d, q, (p, 0.0001)
    return C, R, TK


class Story(unittest.TestCase):
    def setUp(self):
        self.M, self.mm, self.xp = load(); M = self.M; z = M.settle; M.settle = lambda TK, now, fund=lambda c, a, b: 0.0: z(TK, now, fund); M.L.update(log=[], loaded=1); M.ON = True; self.C, self.R, self.TK = world(); self.keep = sys.modules.get("xmind"); sys.modules.pop("xmind", None)
    def tearDown(self):
        if self.keep: sys.modules["xmind"] = self.keep
        else: sys.modules.pop("xmind", None)
    def step(self, now=H + 60, TK=None, C=None): return self.M.step(now, self.C if C is None else C, dict(TK or self.TK), get=lambda c, h: self.R[c], gap=0, paid=lambda c, h: -.02, fund=lambda c, a, b: 0.0)

    def test_ledger_totals_and_pain(self):
        L = self.M.ledger; flat = [(100, 100, 1e4, .5, 1e6)] * 300; z = L(flat); self.assertAlmostEqual(z["вход_лонгов"], 0, places=6); self.assertEqual(z["боль_лонгов"], 0)
        drop = flat + [(80, 80, 0, .5, 8e5)]; z = L(drop); self.assertGreater(z["боль_лонгов"], .99); self.assertEqual(z["боль_шортов"], 0); self.assertLess(z["новых_за_сутки"], .5)
        new = flat + [(100, 100, 1e4, .9, 3e6)]; z = L(new); self.assertGreater(z["новых_за_сутки"], .6)
        self.assertIsNone(L(flat[:100])); self.assertIsNone(L([])); self.assertIsNone(L(flat + [(None, None, 0, None, None)]))
    def test_ledger_closing_never_negative(self):
        r = random.Random(3); rows = [(100, 100, r.uniform(0, 5e7), r.random(), 10 ** r.uniform(4, 7)) for _ in range(720)]; z = self.M.ledger(rows)
        for k in ("боль_лонгов", "боль_шортов", "заперты_лонги", "заперты_шорты", "новых_за_сутки"): self.assertTrue(0 <= z[k] <= 1.000001, (k, z[k]))
    def test_ranks_ties(self): self.assertEqual(self.M.ranks([1, 1, 3]), [.5, .5, 1.0])
    def test_cast_extremes(self):
        self.step(); F = self.M.L["now"]; n = {c for c in F if F[c]["кто"] == "новички"}; o = {c for c in F if F[c]["кто"] == "старожилы"}; self.assertEqual((len(n), len(o)), (8, 8)); self.assertTrue(all(int(c[1:]) >= 65 for c in n)); self.assertTrue(all(int(c[1:]) < 25 for c in o))
    def test_few_coins_no_story(self):
        C = {c: self.C[c] for c in list(self.C)[:30]}; self.step(C=C); self.assertFalse(self.M.L.get("now")); self.assertEqual(self.M.L["log"], [])
    def test_recorded_before_outcome_once_a_day(self):
        self.step(); G = self.M.L["log"]; n = len(G); self.assertEqual(n, 16); self.assertTrue(all("факт" not in f and f["T"] == f["t"] + 86400 for f in G)); a = json.dumps(G, sort_keys=True); self.M.L["h"] = None; self.step(H + 7200); self.assertEqual(json.dumps(self.M.L["log"], sort_keys=True), a)
    def test_settle_is_against_market(self):
        self.step(); G = self.M.L["log"]; T = G[0]["T"]; nb = {f["c"] for f in G if f["куда"] < 0}; TK = {c: (p * (1.05 if c in nb else 1.10), r) for c, (p, r) in self.TK.items()}; self.M.settle(TK, T - 5); self.assertFalse(any("факт" in f for f in G)); self.M.settle(TK, T + 5)
        for f in G: self.assertEqual(f["факт"]["сбылось"], 1 if f["куда"] < 0 else 0)                            # новички выросли, но слабее рынка — сбылось; старожилы как рынок — нет
    def test_settle_counts_funding(self):
        self.step(); G = self.M.L["log"]; TK = {c: (p * 1.01, r) for c, (p, r) in self.TK.items()}; self.M.settle(TK, G[0]["T"] + 5, lambda c, a, b: .02 if c == G[0]["c"] else None); self.assertAlmostEqual(G[0]["факт"]["ход"], -.01); self.assertEqual(G[0]["факт"]["сбылось"], int(G[0]["куда"] < 0)); self.assertIsNone(G[1]["факт"]["сбылось"])
    def test_late_settle_is_not_counted(self):
        self.step(); G = self.M.L["log"]; self.M.settle(self.TK, G[0]["T"] + 9000); self.assertTrue(all(f["факт"]["сбылось"] is None for f in G)); self.assertEqual(self.M.groups("новички"), ([], 0))
    def test_trust_fades_and_unproven_have_no_side(self):
        M = self.M; self.assertTrue(M.trust("новички")[0]); self.assertFalse(M.trust("запертые лонги")[0]); self.assertIsNone(M.prob("запертые шорты"))
        M.L["log"] = [{"c": "A", "кто": "новички", "куда": -1, "t": H + d * 86400, "T": H, "px": 1, "след": {}, "факт": {"сбылось": int(d % 3 == 0), "ход": 0, "рынок": 0}} for d in range(25)]; self.assertFalse(M.trust("новички")[0]); self.assertLess(M.prob("новички"), .57)
    def test_silence_is_honest(self):
        self.step(); F = self.M.L["now"]; c = next(c for c in F if not F[c]["кто"]); o = self.M.tell(c, H + 60); self.assertIsNone(o["история"]); self.assertIn("стороны не вижу", o["почему"]); self.assertIn("истории нет", self.M.words(o)); self.assertIn("нет данных", self.M.tell("ZZZ")["почему"])
    def test_cause_beats_type(self):
        self.step(); m = types.ModuleType("xmind"); m.L = {"size": {}}; m.CAUSES = {"делистинг_24ч": {"имя": "24 часа до снятия с Binance", "куда": -1, "мера": "хуже рынка", "почему": "обязаны выйти", "отмена": "отмена", "осталось": "+10%"}}
        m.active = lambda now=None: {"C5": [{"code": "делистинг_24ч", "p": .7, "T": H + 9999}]}; sys.modules["xmind"] = m; o = self.M.tell("C5", H + 60); self.assertEqual(o["куда"], "вниз"); self.assertIn("закроют дверь", o["кто"]); self.assertTrue(self.M.words(o))
    def test_negative_funding_type(self):
        self.TK["C40"] = (self.TK["C40"][0], -.01); self.step(); f = self.M.L["now"]["C40"]; self.assertEqual(f["кто"], "платящие шорты"); self.assertEqual(f["фандинг_сутки"], -.02)
    def test_big_miss_is_a_puzzle(self):
        self.step(); G = self.M.L["log"]; c = next(f["c"] for f in G if f["куда"] < 0); TK = dict(self.TK); TK[c] = (TK[c][0] * 3, 0); self.M.settle(TK, G[0]["T"] + 5); z = self.M.puzzles(); self.assertEqual([p["монета"] for p in z], [c]); json.dumps(z)
    def test_pages(self):
        c = self.mm.app.test_client(); self.assertIn("собирается", c.get("/story/brief?t=S").get_data(as_text=True)); self.step()
        for u in ("/story", "/story/brief", "/story/coin", "/story/log"): self.assertEqual(c.get(u).status_code, 403); self.assertEqual(c.get(u + "?t=S").status_code, 200, u)
        t = c.get("/story?t=S&c=C79").get_data(as_text=True); self.assertIn("Новички", t); self.assertIn("знание, а не доход", t); self.assertNotIn("<script>", c.get("/story?t=S&c=<script>").get_data(as_text=True)); self.assertIn("слабее рынка", c.get("/story/brief?t=S").get_data(as_text=True))
    def test_no_orders_and_save(self):
        s = __import__("pathlib").Path(ROOT, "xstory.py").read_text(); self.assertNotIn("xexec", s); self.assertNotIn(".post(", s.lower()); self.step(); self.M.save(); self.assertEqual(set(json.loads(self.xp.db[-1][0])), {"log", "base", "day"})
    def test_pull_only_closed_hours(self):
        M = self.M; M.stats = lambda c, frm=None: [{"time": H - 3600 * k, "open_interest_usd": 5, "lsr_taker": 1, "lsr_account": 2} for k in range(0, 5)]; d = M.pull("Q", H); self.assertNotIn(H, d); self.assertEqual(d[H - 3600], (5.0, .5, 2.0))


if __name__ == "__main__": unittest.main()
