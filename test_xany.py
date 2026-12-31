"""Тесты xany: ранги и мерка, правило честности, «не знаю», запись до исхода, сверка, доверие, страницы. Без сети. PYTHONPATH со Flask."""
import importlib.util, json, math, os, random, sys, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
with open(os.path.join(ROOT, "xany.py"), encoding="utf-8") as f_: SRC = f_.read()
H = 1798600000 // 86400 * 86400 + 3600


def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("any_test"); mm.STATS_TOKEN = "S"; xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: xp.db.append(a) if not fetch else []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp; os.environ["XANY_ON"] = "0"
    try: sp = importlib.util.spec_from_file_location("xany_t", os.path.join(ROOT, "xany.py")); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    finally:
        for k, v in old.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    return M, mm, xp


def world(n=100):
    """n монет: чем больше номер, тем прыгучее и тем больше новых. → (признаки xstory, свечи, строки Gate, цены)"""
    F, C, R, PX = {}, {}, {}, {}
    for k in range(n):
        r = random.Random(k); s = .02 + .002 * k; p = 10.0; d = {x: [] for x in "tohlcv"}
        for i in range(723):
            a = p; p *= math.exp(r.gauss(0, s / 24 ** .5))
            for x, v in zip("tohlcv", (H - (723 - i) * 3600, a, max(a, p) * 1.001, min(a, p) * .999, p, 1e5)): d[x].append(v)
        c = f"C{k}"; cl = d["c"]; C[c] = d; R[c] = {H - 3600: (1e6, .5, 1.5)}; PX[c] = p
        F[c] = {"размах": s, "новых_за_сутки": k / n, "заперты_лонги": .1, "заперты_шорты": k / n / 2, "боль_лонгов": .3, "боль_шортов": .2, "толпа": 1.5, "ход24": cl[-1] / cl[-25] - 1, "ход7д": cl[-1] / cl[-169] - 1, "рост_ОИ": 0.0, "px": p}
    return F, C, R, PX


class Any(unittest.TestCase):
    def setUp(self):
        self.M, self.mm, self.xp = load(); F, C, R, self.px = world(); st = types.ModuleType("xstory"); st.L = {"now": F, "h": H}; st.RAW = R; st.candles = lambda h: C; st.cause_of = lambda c, now: None; self.st = st
        self.keep = sys.modules.get("xstory"); sys.modules["xstory"] = st; self.M.ON = True; self.M.L.update(log=[], loaded=1); self.M.tickers = lambda: dict(self.px); self.M.one = lambda c, now: None
    def tearDown(self): sys.modules.pop("xstory", None) if self.keep is None else sys.modules.__setitem__("xstory", self.keep)
    def go(self, now=H + 60, px=None): return self.M.step(now, dict(px or self.px))

    def test_rank_matches_study(self):
        r = self.M.rank1; V = [float(i) for i in range(100)]; self.assertAlmostEqual(r(0.0, V), .01 - .5); self.assertAlmostEqual(r(99.0, V), .5); self.assertAlmostEqual(r(1.0, [1.0] * 40), 20.5 / 40 - .5); self.assertEqual(r(None, V), 0); self.assertEqual(r(1.0, [1.0] * 5), 0)
    def test_rule_of_honesty(self):
        M = self.M
        for k, v in M.TAB.items(): self.assertGreaterEqual(min(v["рынок"].values()), M.PASS, k); self.assertEqual(set(v["рынок"]), {2022, 2023, 2024, 2026})
        up = [k for k, v in M.TAB.items() if k[1] > 0 and min(v["доллары"].values()) >= M.PASS]; self.assertEqual(up, [])       # «вверх» условие не прошло, и страница его не говорит
        self.assertNotIn("Вверх\"", SRC)
    def test_wild_coin_down_calm_coin_beats(self):
        self.go(); Z = [self.M.tell(c, H) for c in self.M.L["now"]]; dn = [o for o in Z if o["s"] < 0]; up = [o for o in Z if o["s"] > 0]; self.assertTrue(dn and up)
        self.assertGreater(min(int(o["монета"][1:]) for o in dn), max(int(o["монета"][1:]) for o in up)); self.assertTrue(any(o["куда"] == "Вниз" for o in dn)); self.assertTrue(all("обгонит" in o["куда"] for o in up))
        o = next(o for o in dn if o["куда"] == "Вниз"); self.assertEqual(o["h"], 24); self.assertGreaterEqual(o["вероятность"], .55); self.assertLess(o["вероятность"], .57); self.assertTrue(o["почему"])
    def test_middle_does_not_know(self):
        self.go(); o = self.M.tell("C50", H); self.assertEqual((o["s"], o["куда"]), (0, "Не знаю")); self.assertIn("не знаю", self.M.words(o)); n = sum(1 for c in self.M.L["now"] if not self.M.tell(c, H)["s"]); self.assertGreater(n, 40)
    def test_unusual_day_is_silent(self): self.go(); f = self.M.L["now"]["C99"]; f["обычный"] = False; o = self.M.tell("C99", H); self.assertEqual(o["s"], 0); self.assertIn("необычный", o["почему"][0])
    def test_unknown_coin(self): self.go(); o = self.M.tell("НЕТ", H); self.assertTrue(o["пусто"]); self.assertFalse(self.M.write(o, "владелец", H))
    def test_daily_round_and_settle(self):
        M = self.M; self.go(); G = M.L["log"]; n = len(G); self.assertGreater(n, 5); self.assertTrue(all(g["s"] and not g.get("факт") and g["T"] == g["t"] + g["h"] * 3600 for g in G)); self.go(H + 3700); self.assertEqual(len(G), n)
        px = {c: p * (.8 if int(c[1:]) > 60 else 1.01) for c, p in self.px.items()}; self.go(H + 60 + 86400, px); z = [g for g in M.L["log"] if g["h"] == 24 and g.get("факт")]; self.assertTrue(z); dn = [g for g in z if g["мера"] == "доллары"]; self.assertTrue(dn and all(g["факт"]["доллары"] == 1 and g["факт"]["рынок"] == 1 for g in dn)); self.assertTrue(all(not g.get("факт") for g in G if g["h"] > 24 and g["t"] < H + 86400))
    def test_not_before_time_and_late(self):
        M = self.M; self.go(); M.settle(H + 60 + 86399, self.px); self.assertFalse(any(g.get("факт") for g in M.L["log"])); M.settle(H + 60 + 8 * 86400, self.px); self.assertTrue(all("почему" in g["факт"] for g in M.L["log"])); self.assertEqual(M.L["base"], [])
    def test_question_logged_once_and_dont_know_settled(self):
        M = self.M; self.go(); o = M.tell("C50", H + 100); self.assertTrue(M.write(o, "владелец", H + 100)); self.assertFalse(M.write(o, "владелец", H + 200)); M.settle(H + 100 + 86400, self.px); g = next(g for g in M.L["log"] if g["c"] == "C50"); self.assertIn("ход", g["факт"]); self.assertNotIn("рынок", g["факт"])
    def test_trust_fades_after_20_bad_days(self):
        M = self.M; k = (24, -1, "высокая"); p0, a, _ = M.trust(k, "доллары"); self.assertAlmostEqual(p0, .555, places=2); self.assertTrue(a)
        for d in range(20): M.L["log"].append({"c": "X", "t": H + d * 86400, "T": 0, "h": 24, "s": -1, "ступень": "высокая", "факт": {"рынок": 0, "доллары": 0}})
        p, a, n = M.trust(k, "доллары"); self.assertFalse(a); self.assertEqual(n, 20); self.assertLess(p, .40); self.go(); self.assertFalse(any(M.tell(c, H)["куда"] == "Вниз" for c in M.L["now"]))
    def test_income_with_funding_and_hedge(self):
        M = self.M; self.st.fund_sum = lambda c, a, b: -.01; self.go(); px = {c: p * (.8 if int(c[1:]) > 60 else 1.02) for c, p in self.px.items()}; self.go(H + 60 + 86400, px); g = next(g for g in M.L["log"] if g.get("факт") and g["мера"] == "доллары"); q = g["факт"]
        self.assertAlmostEqual(q["итог"], -(-.2 + .01) - .004, places=4); av = sum(px[c] / self.px[c] - 1 for c in self.px) / len(self.px); self.assertAlmostEqual(q["с_защитой"], -(-.2 + .01 - av) - .008, places=3); self.assertTrue(any(x["доход_вживую"].startswith("вживую") for x in M.score()))
    def test_no_funding_no_money(self): M = self.M; self.go(); self.go(H + 60 + 86400); self.assertTrue(all("итог" not in g["факт"] and "рынок" in g["факт"] for g in M.L["log"] if g.get("факт")))
    def test_cause_beats_chart(self):
        M = self.M; X = dict(имя="Листинг", почему="Покупатели кончаются", мера="хуже рынка", куда=-1, осталось="+3,6%", отмена="цена вырастет на 28%", p=.78, st="проверено"); self.st.cause_of = lambda c, now: ({"code": "листинг_корея", "T": H + 90000, "p": .7}, X) if c == "C2" else None
        self.go(); o = M.tell("C2", H); self.assertEqual((o["s"], o["куда"], o["причина"], o["h"]), (-1, "Отстанет от рынка", "Листинг", 25)); self.assertIn("+3,6%", o["доход"]); self.assertEqual(set(o["слои"]), {"Причина", "Сила", "Опасность", "Приток", "Минута", "Новости"}); g = next(g for g in M.L["log"] if g["c"] == "C2"); self.assertEqual(g["T"], H + 90000); self.assertFalse(M.write(o, "владелец", H + 4000)); self.assertIn("Листинг", M.card(o)); self.assertIn("мало живых сверок", M.words(o))
    def test_miss_becomes_riddle(self):
        M = self.M; self.go(); px = {c: p * (2 if int(c[1:]) > 60 else 1.0) for c, p in self.px.items()}; self.go(H + 60 + 86400, px); z = M.puzzles(); self.assertTrue(z); self.assertIn("Кто пришёл", z[0]["вопрос"]); self.assertIn("размах", z[0]["след"])
    def test_every_step_has_income(self): self.assertEqual(set(self.M.LEFT), set(self.M.TAB)); self.go(); self.assertTrue(all(o["доход"] and o["возраст"] for o in self.M.seen())); self.assertTrue(any("от −0,7% до −0,1%" in o["доход"] for o in self.M.seen()))
    def test_fresh_prices_shared(self): M = self.M; self.go(); a = M.base(H + 100); self.assertIs(M.base(H + 200), a); self.assertIsNot(M.base(H + 5000), a)
    def test_waits_for_story(self): self.st.L = {}; self.assertFalse(self.M.refresh(H)); self.assertIn("xstory", self.M.L["err"]); self.assertIn("не готов", self.M.brief())
    def test_pages(self):
        M = self.M; M.time = types.SimpleNamespace(time=lambda: H + 120, strftime=M.time.strftime, gmtime=M.time.gmtime); c = self.mm.app.test_client(); self.assertEqual(c.get("/any").status_code, 403); self.assertIn("не готов", c.get("/any?t=S&c=C1").get_data(True)); self.go()
        t = c.get("/any?t=S&c=c99_usdt").get_data(True); self.assertIn("C99", t); self.assertIn("Что отменит", t); self.assertIn("2022 год", t); t = c.get("/any?t=S&c=C50").get_data(True); self.assertIn("Не знаю", t); self.assertIn("Ответ записан", t); self.assertIn("Ваши вопросы", t)
        t = c.get("/any?t=S&c=<script>alert(1)</script>").get_data(True); self.assertNotIn("<script>", t); self.assertIn("не знаю", c.get("/any/brief?t=S").get_data(True)); j = json.loads(c.get("/any/log?t=S").get_data(True)); self.assertTrue(j["прогнозы"]); self.assertEqual(c.get("/any/log").status_code, 403)
    def test_save_load(self): M = self.M; self.go(); M.save(); js = self.xp.db[-1][0]; self.assertEqual(len(json.loads(js)["log"]), len(M.L["log"])); self.assertNotIn("now", json.loads(js))
    def test_never_trades(self):
        t = SRC
        for w in ("orders", "xexec", "S.post", "KEY", "SECRET"): self.assertNotIn(w, t)


if __name__ == "__main__": unittest.main()
