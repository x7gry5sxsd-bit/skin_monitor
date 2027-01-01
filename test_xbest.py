"""Тесты xbest: признаки, правило, источник и запасной путь, запись до исхода, сверка, планка, сообщение, страницы. Без сети. PYTHONPATH со Flask."""
import importlib.util, json, math, os, sys, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
with open(os.path.join(ROOT, "xbest.py"), encoding="utf-8") as f_: SRC = f_.read()
H = 1798700400 // 3600 * 3600


def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("best_test"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xbest"}; mm.sent = []; mm.ans = []; mm.tg_send = lambda t, tries=2, reply=None, quiet=False: ((mm.ans if reply else mm.sent).append(t), (True, 100 + len(mm.sent), None))[1]; xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: xp.db.append(a) if not fetch else []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper", "xsay")}; sys.modules.pop("xsay", None); sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp; os.environ["XBEST_ON"] = "0"
    try: sp = importlib.util.spec_from_file_location("xbest_t", os.path.join(ROOT, "xbest.py")); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    finally:
        for k, v in old.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    return M, mm, xp


def bars(last=0.0, buy=.5, n=176, vol=1e6, calm=.004):
    """Свечи Binance: спокойная монета, последний закрытый час ходит на last, доля рыночных покупок buy. Дальше — незакрытая свеча."""
    p, o = 10.0, []
    for i in range(n):
        t = H - (n - 1 - i) * 3600; a = p; p *= math.exp(calm if i % 2 else -calm)
        if i == n - 2: p = a * (1 + last)
        q = vol * (8 if i == n - 2 and last else 1); o.append([t * 1000, str(a), "0", "0", str(p), "0", 0, str(q), 0, "0", str(q * (buy if i == n - 2 else .5)), "0"])
    return o


class Best(unittest.TestCase):
    def setUp(self):
        self.M, self.mm, self.xp = load(); M = self.M; M.ON = True; M.L.update(log=[], loaded=1); self.B = {f"C{k}": bars() for k in range(60)}; self.G = {f"C{k}": (10.0, 5e6) for k in range(60)}; self.closed = None
        def bget(path, **p):
            if self.closed: raise M.Closed(self.closed)
            if path == "exchangeInfo": return {"symbols": [{"symbol": c + "USDT", "baseAsset": c, "quoteAsset": "USDT", "contractType": "PERPETUAL", "status": "TRADING", "onboardDate": 0, "underlyingType": "EQUITY" if c == "C59" else "COIN"} for c in self.B]}
            return self.B[p["symbol"][:-4]]
        M.bget = bget; M.from_gate = lambda now, G: {}; M.path = lambda c, a, b: (12.0, 7.0); M.time = types.SimpleNamespace(time=lambda: H + 60, sleep=lambda s: None, strftime=M.time.strftime, gmtime=M.time.gmtime)
        X = types.ModuleType("xstory"); X.fund_sum = lambda c, a, b: -.001; X.puzzles = lambda n: []; self.keep = {k: sys.modules.get(k) for k in ("xstory", "xmind")}; sys.modules["xstory"] = X; sys.modules.pop("xmind", None); M.settle.__defaults__ = (None, lambda c, a, b: (12.0, 7.0))
    def tearDown(self):
        for k, v in self.keep.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    def go(self, now=H + 60, G=None): return self.M.step(now, dict(G or self.G))

    def test_calm_market_is_empty(self): self.go(); self.assertEqual(self.M.L["log"], []); self.assertEqual(self.M.L["n"], 59); self.assertIn("Сейчас лучших ситуаций нет", self.M.brief()); self.assertEqual(self.mm.sent, [])
    def test_unclosed_bar_not_used(self): self.B["C1"][-1][4] = "20"; self.go(); self.assertEqual(self.M.L["log"], [])
    def test_rise_without_buyers_is_down(self):
        self.B["C1"] = bars(.20, .47); self.B["C2"] = bars(.10, .49); self.B["C3"] = bars(.20, .55); self.B["C4"] = bars(.07, .45); self.B["C59"] = bars(.3, .4); self.go(); g = {x["c"]: x for x in self.M.L["log"]}
        self.assertEqual({c: x["вид"] for c, x in g.items()}, {"C1": "взлёт15", "C2": "взлёт9"}); self.assertEqual(g["C1"]["T"], H + 60 + 86400); self.assertEqual(self.mm.sent, []); t = self.M.words(g["C1"])      # гипотеза в Telegram не идёт
        for w in ("🔻 C1 вниз, сутки (до ", "Цена сейчас: ", "Жду: ", "Вероятность: ", "таких ещё не было", "После издержек", "худший случай −530%", "Почему: ", "Отменю: ", "🟡 Гипотеза", "Оговорка", "47,0%"): self.assertIn(w, t)
        for w in ("пауза", "ошибк", "вручную", "не сработал", "закрыл сам", "⛔"): self.assertNotIn(w, t.lower())
    def test_crash_is_shadow_hypothesis(self): self.B["C1"] = bars(-.2, .55); self.go(); g = self.M.L["log"][0]; self.assertEqual((g["вид"], self.M.KIND[g["вид"]]["s"]), ("обвал15", 1)); self.assertEqual(self.mm.sent, []); self.assertIn("нет", self.M.brief())
    def test_market_rise_is_not_a_signal(self): self.B = {c: bars(.12, .45) for c in self.B}; self.go(); self.assertEqual(self.M.L["log"], [])
    def test_once_a_day_and_once_an_hour(self):
        self.B["C1"] = bars(.2, .4); self.go(); self.go(H + 90); self.assertEqual(len(self.M.L["log"]), 1); self.M.L["h"] = 0; self.go(H + 120); self.assertEqual((len(self.M.L["log"]), len(self.mm.sent)), (1, 0))
    def test_korea_listing_excluded(self):
        X = types.ModuleType("xmind"); X.active = lambda now: {"C1": [{"code": "листинг_корея", "T": H + 9e4}], "C7": [{"code": "делистинг_24ч", "T": H + 80000}]}; sys.modules["xmind"] = X; self.B["C1"] = bars(.2, .4); self.go(); g = self.M.L["log"]; self.assertEqual([(x["c"], x["вид"], x["T"]) for x in g], [("C7", "делистинг", H + 80000)]); self.assertEqual(self.mm.sent, [])
    def test_closed_by_country_falls_back(self):
        self.closed = "Binance не отдаёт данные отсюда (код 451)"; f = self.M.shape([float(x[4]) for x in bars(.2)[:-1]], [1e6] * 175, None); c = self.M.shape([float(x[4]) for x in bars()[:-1]], [1e6] * 175, None); self.M.from_gate = lambda now, G: {**{f"C{k}": dict(c, c=f"C{k}") for k in range(2, 60)}, "C1": dict(f, c="C1", **{"покупки": -.05})}
        self.go(); g = self.M.L["log"][0]; self.assertEqual((g["вид"], g["ист"]), ("взлёт_gate", "Gate")); self.assertIn("451", self.M.brief()); self.assertEqual(self.mm.sent, []); self.assertIn("Binance сейчас недоступен", self.M.words(g))
    def test_no_buyers_data_no_signal(self): f = self.M.shape([float(x[4]) for x in bars(.2)[:-1]], [1e6] * 175, None); self.assertIsNone(self.M.judge(f, [0] * 4)[0])
    def test_settle_money(self):
        self.B["C1"] = bars(.2, .4); self.go(); G = dict(self.G, C1=(9.0, 5e6)); self.go(H + 60 + 86399, G); self.assertNotIn("факт", self.M.L["log"][0]); self.go(H + 60 + 86400, G); f = self.M.L["log"][0]["факт"]
        self.assertAlmostEqual(f["итог"], .1 - .001 - .004); self.assertAlmostEqual(f["худшее"], -.2); self.assertEqual(f["верно"], 1); self.assertAlmostEqual(f["с_защитой"], .099 - .1 / 60 - .008, places=3); self.assertEqual(self.M.L["base"], [])
    def test_late_is_honest_and_funding_retry(self):
        self.B["C1"] = bars(.2, .4); self.go(); self.M.settle(H + 60 + 86400 + 60, self.G, fund=lambda *a: None); self.assertNotIn("факт", self.M.L["log"][0]); self.M.settle(H + 60 + 86400 + 1900, self.G, fund=lambda *a: None); self.assertNotIn("итог", self.M.L["log"][0]["факт"])
        self.M.L["log"][0].pop("факт"); self.M.settle(H + 60 + 86400 + 7300, self.G); self.assertIn("почему", self.M.L["log"][0]["факт"])
    def test_bar_learns_from_income(self):
        M = self.M; now = H + 60; e0, b0 = M.expect("взлёт15", now), M.bar(now); self.assertAlmostEqual(b0, .01); self.assertTrue(.02 < e0 < .035); self.assertTrue(M.passes("взлёт15", now)); self.assertTrue(M.passes("взлёт9", now)); self.assertFalse(M.passes("обвал15", now) and M.KIND["обвал15"]["тг"])
        M.L["log"] = [{"c": f"C{k}", "вид": "взлёт15", "t": now - k * 3600, "T": now, "показал": True, "факт": {"итог": -.05, "ход": .05, "верно": 0}} for k in range(40)]; self.assertGreater(M.bar(now), .03); self.assertLess(M.expect("взлёт15", now), e0); self.assertFalse(M.passes("взлёт15", now))
        for g in M.L["log"]: g["факт"]["итог"] = .08
        self.assertAlmostEqual(M.bar(now), .01); self.assertTrue(M.passes("взлёт15", now))
    def test_exam_rules_are_fixed(self):
        M = self.M; f = lambda V: M.L.update(log=[{"c": f"C{k}", "вид": "взлёт15" if k % 2 else "взлёт9", "t": H + k, "T": H, "показал": True, "факт": {"итог": v}} for k, v in enumerate(V)])
        self.assertEqual((M.EX_D, M.EX_S, M.EX_B, M.EX_MIN, M.EX_MAX), (.04, .22, 2.9, 40, 300)); f([.2] * 39); self.assertEqual(M.exam()["итог"], "идёт"); f([.2] * 40); self.assertEqual(M.exam()["итог"], "подтверждена"); self.assertTrue(M.passes("взлёт15", H))
        f([-.1] * 40); self.assertEqual(M.exam()["итог"], "закрыта"); self.assertFalse(M.passes("взлёт15", H)); self.assertFalse(M.passes("взлёт9", H)); f([.05] * 10 + [-.7] * 3); self.assertEqual(M.exam()["итог"], "в тени досрочно"); f([.02] * 300); self.assertEqual(M.exam()["итог"], "не доказана")
        f([.2] * 40 + [-2.] * 5); self.assertEqual(M.exam()["итог"], "подтверждена"); M.L["log"][0]["вид"] = "делистинг"; self.assertEqual(M.exam()["сверено"], 40 if len(M.L["log"]) > 40 else 39); self.assertTrue(M.exam_words())
    def test_context_and_lesson(self):
        X = types.ModuleType("xmind"); X.active = lambda now: {"C1": [{"code": "памп", "T": H + 9e4}]}; X.CAUSES = {"памп": {"имя": "Памп", "куда": 1}}; X.answer = lambda c, now=None: {"минута": "выплата через час"}; sys.modules["xmind"] = X; sys.modules["xstory"].L = {"now": {"C1": {"новых_за_сутки": .4, "опасность": "высокая"}}}
        N = types.ModuleType("xnews"); N.coin_news = lambda c, h: [{"title": "<b>новость</b>", "t": 1}]; keep = sys.modules.get("xnews"); sys.modules["xnews"] = N
        try: self.B["C1"] = bars(.2, .4); self.go()
        finally: sys.modules.pop("xnews") if keep is None else sys.modules.__setitem__("xnews", keep)
        g = self.M.L["log"][0]; v = g["вокруг"]; self.assertEqual(set(v), {"причина", "спор", "минута", "приток", "опасность", "новости"}); self.assertIn("40%", v["приток"]); self.assertIn("C1 вниз", self.M.words(g)); self.assertNotIn("<b>новость", self.mm.app.test_client().get("/best?t=S").get_data(True))
        self.assertIn("вниз до", self.M.for_coin("C1", H + 100)); self.assertIsNone(self.M.for_coin("C2", H + 100))
        L = self.M.lesson; self.assertIsNone(L(g)); self.assertIn("Катастрофа", L({"факт": {"итог": -.5}})); self.assertIn("Стоп отнял", L({"факт": {"итог": .1, "худшее": -.4}})); self.assertIn("спокойно", L({"факт": {"итог": .1, "худшее": -.1}})); self.assertIn("Почти ноль", L({"факт": {"итог": -.02}}))
    def test_proven_speaks_and_answers(self):
        M = self.M; M.exam = lambda: {"итог": "подтверждена", "счёт": 3.0, "сверено": 60, "катастроф": 0}; self.B["C1"] = bars(.2, .4); self.go(); self.assertEqual(len(self.mm.sent), 1); self.assertIn("🟢 Прошёл свой экзамен", self.mm.sent[0]); self.assertFalse(M.answer()); self.go(H + 60 + 86400, dict(self.G, C1=(9.0, 5e6))); self.assertTrue(M.answer()); self.assertFalse(M.answer()); self.assertIn("✅ Сбылось. C1: было", self.mm.ans[0]); self.assertIn("После издержек +9,5%", self.mm.ans[0])
    def test_miss_becomes_puzzle(self): self.B["C1"] = bars(.2, .4); self.go(); self.go(H + 60 + 86400, dict(self.G, C1=(14.0, 5e6))); z = self.M.puzzles(); self.assertEqual(z[0]["монета"], "C1"); self.assertIn("Кто её двигал", z[0]["вопрос"]); t = self.mm.app.test_client().get("/best?t=S").get_data(True); [self.assertIn(w, t) for w in ("Видели:", "Кончилось:", "Учит:", "Катастрофа")]
    def test_pages(self):
        self.B["C1"] = bars(.2, .4); self.B["C2"] = bars(-.2, .6); self.go(); c = self.mm.app.test_client(); self.assertEqual(c.get("/best").status_code, 403); t = c.get("/best?t=S").get_data(True)
        for w in ("C1: вниз", "C2: вверх", "Гипотеза", "Вероятность", "Худший случай", "Что отменит", "Можно ли верить", "Что вышло", "Август–декабрь 2026", "Живой экзамен", "Ставка на случай"): self.assertIn(w, t)
        self.assertNotIn("nan%", t); self.assertIn("C1 вниз", c.get("/best/brief?t=S").get_data(True)); j = json.loads(c.get("/best/log?t=S").get_data(True)); self.assertEqual(len(j["прогнозы"]), 2)
    def test_twin_names(self): G = {"PEPE": 1, "1000SATS": 1}; self.assertEqual([self.M.twin(x, G) for x in ("1000PEPE", "1000SATS", "НЕТ")], ["PEPE", "1000SATS", None])
    def test_no_orders_no_keys(self):
        for w in ("orders", "SECRET", "API_KEY", "os.environ[", ".post(", "proxies"): self.assertNotIn(w, SRC)


if __name__ == "__main__": unittest.main()
