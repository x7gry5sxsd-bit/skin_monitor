"""Тесты ядра xcore: голоса модулей, сценарии, бумага без заглядывания, обучение голосов, страницы; xfree без сброса на дыре;
сводка xdaily собирается при пустых данных; Telegram пускает только разрешённые модули."""
import importlib.util, time, math, os, random, sys, time, types, unittest
from array import array

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def stub_mm():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("core_test"); mm.STATS_TOKEN = "S"; mm.sent = []
    mm.tg = lambda t: mm.sent.append(t)
    xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
    return mm, xp


def load(name, env):
    mm, xp = stub_mm()
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
    sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
    os.environ.update(env)
    try:
        spec = importlib.util.spec_from_file_location(name + "_t", os.path.join(ROOT, name + ".py"))
        M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
    finally:
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    return M, mm


def cache(n_coins=40, hours=760, t_last=None, seed=1):
    rnd = random.Random(seed); t_last = t_last or (int(time.time()) // 3600 * 3600 - 3600)
    C = {}
    for i in range(n_coins):
        d = {k: array("d") for k in "ohlcv"}; d["t"] = array("q"); px = 1.0 + i
        for k in range(hours):
            o = px; px *= math.exp(rnd.gauss(0, 0.01)); h = max(o, px) * 1.003; l = min(o, px) * 0.997
            for key, v in zip("tohlcv", (t_last - (hours - 1 - k) * 3600, o, h, l, px, 1e5)): d[key].append(v)
        C[f"C{i}"] = d
    return C


class Core(unittest.TestCase):
    def setUp(self):
        self.X, self.mm = load("xcore", {"XCO_ON": "0"})
        self.X.save = lambda: None; self.X.ON = True
        self.X.L.update({"snap": [], "vs": {}, "vcool": {}, "open": [], "done": [], "view": {}, "loaded": 1})
        self.C = cache()
        xf = types.ModuleType("xfree"); xf.CACHE = self.C; xf.L = {"last": [{"coin": "C1", "up": 0.6, "dn": 0.1}], "t": time.time() + 5}
        xf.LAST_VOL = {c: 1e6 for c in self.C}; xf.LAST_VOL["XRP"] = 5e8
        now = time.time()
        xu = types.ModuleType("xupbit"); xu.L = {"pump_sig": [{"coin": "C2", "t": now - 3600, "src": "upbit", "state": "шорт"}],
                                                   "prem": [{"coin": "C3", "t": now - 1800, "ex": 3.1}],
                                                   "pos": {"C2": {"coin": "C2", "kind": "listing", "mode": "paper"}}}
        xpsy = types.ModuleType("xpsy"); xpsy.L = {"view": {"C4": {"fomo": 92, "panic": 10, "перегруз": "лонги", "фандинг_8ч_%": 0.08}},
                                                   "flags": [{"t": now - 600, "c": "C5", "code": "ПС3з", "dir": 1}]}
        xpsy.HYP = {"ПС3з": ("шорты в ловушке", 1, "")}
        xr = types.ModuleType("xregime"); xr.L = {}; xr.current = lambda: {"режим": "боковик"}
        self.mods = {"xfree": xf, "xupbit": xu, "xpsy": xpsy, "xregime": xr}
        self.old = {k: sys.modules.get(k) for k in self.mods}
        sys.modules.update(self.mods)

    def tearDown(self):
        for k, v in self.old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v

    def test_forecasts_votes_scenarios(self):
        X = self.X; X.step()
        F = X.L["view"]
        self.assertEqual(len(F), len(self.C))                        # каждая монета — в прогнозе (климатология без компаса)
        self.assertEqual(F["C2"]["сторона"], "шорт"); self.assertIn("корея_памп", [v["code"] for v in F["C2"]["голоса"]])
        self.assertEqual(F["C3"]["сторона"], "шорт"); self.assertEqual(F["C3"]["проверенных_за"], 1)   # (17.12) переплата снова «проверено»
        self.assertEqual({v["code"]: v["st"] for v in F["C3"]["голоса"]}["корея_переплата"], "проверено")
        self.assertEqual({v["code"]: v["st"] for v in F["C2"]["голоса"]}["корея_listing"], "проверено")
        self.assertEqual(F["C1"]["сторона"], "лонг")                  # модель вверх (довод, вес 0,25)
        self.assertIn("FOMO", [v["code"] for v in F["C4"]["голоса"]])
        a = F["C2"]["сценарии"]["А"]
        self.assertLess(a["цель"], a["вход"]); self.assertGreater(a["стоп"], a["вход"])
        self.assertTrue(3 <= a["стоп_%"] <= 15)
        a = F["C1"]["сценарии"]["А"]; self.assertGreater(a["цель"], a["вход"]); self.assertLess(a["стоп"], a["вход"])
        self.assertTrue(any(p["kind"] == "контроль" for p in X.L["open"]))
        self.assertTrue(any(p["c"] == "C2" and p["side"] == -1 for p in X.L["open"]))
        self.assertIn("XRP: нет в кеше свечей", "; ".join(X.L["cov"]["крупные_без_прогноза"]))
        self.assertIn("ЛОНГ", X.brief()); self.assertIn("ШОРТ", X.brief())

    def test_paper_close_and_vote_learning_no_lookahead(self):
        X = self.X; X.step()
        t0 = X.L["open"][0]["t0"]
        # время ещё не пришло → ничего не закрыто, голоса не созрели
        X.paper_close(time.time()); X.mature(time.time())
        self.assertEqual(X.L["done"], [])
        # дописываю 26 свечей вперёд: монета C2 падает на 20% (шорт по Корее должен взять цель)
        for c, d in self.C.items():
            px = d["c"][-1]
            for k in range(1, 27):
                t = d["t"][-1] + 3600; o = px
                px = px * (0.99 if c == "C2" else 1.0)
                for key, v in zip("tohlcv", (t, o, max(o, px) * 1.001, min(o, px) * 0.999, px, 1e5)): d[key].append(v)
        later = t0 + 25 * 3600 + 700
        X.paper_close(later); X.mature(later)
        c2 = [p for p in X.L["done"] if p["c"] == "C2"][0]
        self.assertEqual(c2["why"], "цель"); self.assertGreater(c2["итог"], 0)
        st = X.vote_stat("корея_памп", 24)
        self.assertIsNone(st)                                       # одно наблюдение — статистики ещё нет (n < 5)
        self.assertEqual(X.L["vs"]["корея_памп|24"]["n"], 1)
        self.assertGreater(X.L["vs"]["корея_памп|24"]["sx"], 0.1)    # C2 обогнала среднюю монету вниз
        self.assertEqual(X.L["snap"], [])
        s = X.paper_stats("ядро"); self.assertIsNotNone(s)
        self.assertTrue(X.ladder().startswith("бумага"))
        self.assertIn("сверх", c2)                                   # (v1.4) ход сверх средней монеты посчитан
        self.assertGreater(c2["сверх"], 0)                          # C2 упала сильнее рынка — шорт сверх рынка в плюсе
        self.assertIsNotNone(X.paper_stats("ядро", key="сверх"))

    def test_ladder_needs_excess_over_market(self):
        X = self.X
        # падающий рынок: ядро шортит и «обыгрывает» случайный контроль, но сверх рынка — ноль → ступень не растёт
        for d in range(20):
            for k in range(3):
                X.L["done"].append({"kind": "ядро", "c": "A", "side": -1, "итог": 0.02, "сверх": 0.0005 * (-1) ** k, "day": d, "why": "время"})
            X.L["done"].append({"kind": "контроль", "c": "B", "side": 1, "итог": -0.02, "сверх": 0.0, "day": d, "why": "время"})
        self.assertIn("не лучше рынка", X.ladder())
        for p in X.L["done"]:
            if p["kind"] == "ядро": p["сверх"] = 0.01 + 0.001 * (p["day"] % 3)
        self.assertTrue(X.ladder().startswith("алерты"))

    def test_crowd_votes(self):
        X = self.X; d = self.C["C6"]
        hi24 = max(d["h"][-25:-1]); d["h"][-1] = hi24 * 1.05; d["c"][-1] = hi24 * 0.99
        sys.modules["xpsy"].L["view"]["C6"] = {"лик_шорт_к_неделе": 5.0}
        sys.modules["xpsy"].L["view"]["C7"] = {"лик_лонг_к_неделе": 12.0, "лик_лонг_к_ОИ": 0.004, "r1_%": -4.0, "оборот_часа_к_норме": 3.0}
        X.step()
        self.assertIn("охота_за_стопами_шортов", [v["code"] for v in X.L["view"]["C6"]["голоса"]])
        self.assertIn("капитуляция_лонгов", [v["code"] for v in X.L["view"]["C7"]["голоса"]])

    def test_coingecko_long_paper(self):
        X = self.X
        xb = types.ModuleType("xbase"); xb.ST = {"trend": ["C1", "C2"]}; sys.modules["xbase"] = xb
        try:
            X.step()                                                     # первый опрос — точка отсчёта, входов нет
            self.assertFalse([p for p in X.L["open"] if p["kind"] == "cg_лонг"])
            xb.ST["trend"] = ["C1", "C2", "C8", "NOPERP"]
            X.cg_step(time.time(), X.L["view"])
            cg = [p for p in X.L["open"] if p["kind"] == "cg_лонг"]
            self.assertEqual([p["c"] for p in cg], ["C8"]); self.assertEqual(cg[0]["H"], 168)
            self.assertEqual(X.L["cg_skip"][-1]["c"], "NOPERP")
            X.cg_step(time.time(), X.L["view"])                          # повтор — без дублей (пауза 72 ч)
            self.assertEqual(len([p for p in X.L["open"] if p["kind"] == "cg_лонг"]), 1)
            X.step()
            self.assertIn("coingecko_тренд", [v["code"] for v in X.L["view"]["C8"]["голоса"]])
            t0 = cg[0]["t0"]; d = self.C["C8"]; px = d["c"][-1]
            for k in range(1, 172):                                      # +0,1% в час неделю → лонг в плюсе, без стопа
                o = px; px *= 1.001
                for key, v in zip("tohlcv", (d["t"][-1] + 3600, o, px * 1.001, o * 0.999, px, 1e5)): d[key].append(v)
            X.paper_close(t0 + 169 * 3600 + 700)
            done = [p for p in X.L["done"] if p["kind"] == "cg_лонг"][0]
            self.assertEqual(done["why"], "время"); self.assertGreater(done["итог"], 0.1)
            self.assertIn("рано доверять", X.cg_ladder())
        finally:
            sys.modules.pop("xbase", None)

    def test_empty_cache_retries(self):
        X = self.X; sys.modules["xfree"].CACHE = {}
        self.assertFalse(X.step()); self.assertIn("кеш xfree пуст", X.L["err"])
        sys.modules["xfree"].CACHE = self.C; t = sys.modules["xfree"].L["t"]; sys.modules["xfree"].L["t"] = X.T0 - 1
        self.assertFalse(X.step()); self.assertIn("загружается", X.L["err"])       # после перезапуска — ждать полного прохода
        sys.modules["xfree"].L["t"] = t
        sys.modules["xfree"].CACHE = self.C
        self.assertTrue(X.step()); self.assertIsNone(X.L["err"])

    def test_no_momentum_vote_after_big_pump(self):
        X = self.X; d = self.C["C9"]
        for k in range(1, 25): d["c"][-k] = d["c"][-25] * (1 + 0.5 * (25 - k) / 24)          # +50% за сутки
        X.step()
        self.assertNotIn("моментум", [v["code"] for v in X.L["view"]["C9"]["голоса"]])

    def test_weights_learned(self):
        X = self.X; T = int(time.time() // 86400)
        X.L["vs"]["модель|24"] = {"n": 80, "sx": -0.8, "sr": -1.0, "np": 20, "d": {str(T - d): [-0.06 + 0.01 * (d % 3), 6] for d in range(14)}}
        w = X.weight("модель", "довод"); self.assertLess(w, 0)          # работает наоборот → отрицательный вес
        X.L["vs"]["делистинг|24"] = {"n": 70, "sx": -0.7, "sr": -1.0, "np": 20, "d": {str(T - d): [-0.05 + 0.002 * (d % 3), 5] for d in range(14)}}
        self.assertEqual(X.weight("делистинг", "проверено"), 0.0)
        self.assertEqual(X.weight("новый", "довод"), 0.25)

    def test_adaptive_decay_and_regime(self):
        X = self.X; T = int(time.time() // 86400)
        # старые 10 дней — сильный плюс, свежие 5 — минус: с затуханием вес падает (голос «ослаб»)
        d = {str(T - k): ([0.30 + 0.01 * (k % 3), 6] if k >= 5 else [-0.12 - 0.01 * (k % 2), 6]) for k in range(15)}
        X.L["vs"]["толпа|24"] = {"n": 90, "sx": 1.0, "sr": 0.0, "np": 50, "d": d}
        plain = 100 * sum(v[0] for v in d.values()) / sum(v[1] for v in d.values())
        self.assertLess(X.vote_adapt("толпа")["сверх_рынка_%"], plain)            # свежие дни весят больше
        # режим: в «рост» голос работает, в «падение» — нет; при режиме «падение» и ≥ 5 днях его — вес по этим дням
        X.L["regday"] = {str(T - k): ("рост" if k % 2 else "падение") for k in range(15)}
        d2 = {str(T - k): ([0.05 + 0.005 * (k % 3), 6] if k % 2 else [-0.05 - 0.005 * (k % 3), 6]) for k in range(15)}
        X.L["vs"]["тренд|24"] = {"n": 90, "sx": 0.0, "sr": 0.0, "np": 45, "d": d2}
        X.L["regime"] = "рост"; self.assertGreater(X.weight("тренд", "довод"), 0)
        X.L["regime"] = "падение"; self.assertLess(X.weight("тренд", "довод"), 0)
        # снимок весов и изменения
        X.L["wsnap"] = {"1": {"тренд": 0.5}, "2": {"тренд": -0.4}}
        up, dn = X.weight_changes(); self.assertEqual(dn[0][0], "тренд")

    def test_pages(self):
        X = self.X; X.step()
        cl = self.mm.app.test_client()
        self.assertEqual(cl.get("/core?t=x").status_code, 403)
        r = cl.get("/core?t=S"); self.assertEqual(r.status_code, 200); self.assertIn("лонг", r.get_json())
        r = cl.get("/core/coin?c=C2&t=S"); self.assertEqual(r.get_json()["сторона"], "шорт")
        self.assertIn("нет_прогноза", cl.get("/core/coin?c=XRP&t=S").get_json())
        self.assertEqual(cl.get("/core/votes?t=S").status_code, 200)
        self.assertIn("xcore", cl.get("/core/brief?t=S").get_data(as_text=True))


class FreeGap(unittest.TestCase):
    def test_short_gap_filled_long_gap_resets(self):
        os.environ["XFR_ON"] = "0"
        mm, xp = stub_mm()
        old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper", "xmodel")}
        xm = types.ModuleType("xmodel"); xm.add_fc = lambda *a, **k: None
        sys.modules.update({"mm_scanner": mm, "xpaper": xp, "xmodel": xm})
        try:
            spec = importlib.util.spec_from_file_location("xfree_t", os.path.join(ROOT, "xfree.py"))
            F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
        except Exception as e:
            self.skipTest(f"xfree не грузится в тесте: {e}")
        finally:
            for k, v in old.items():
                if v is None: sys.modules.pop(k, None)
                else: sys.modules[k] = v
        t = 1797000000 // 3600 * 3600
        rows = [(t + k * 3600, 1, 1, 1, 1, 1) for k in range(10)] + [(t + k * 3600, 2, 2, 2, 2, 1) for k in range(13, 20)]
        F.merge("A", rows)
        d = F.CACHE["A"]; self.assertEqual(len(d["t"]), 20); self.assertEqual(d["v"][11], 0.0); self.assertEqual(d["c"][11], 1)
        self.assertEqual(list(d["t"]), [t + k * 3600 for k in range(20)])
        F.merge("B", rows[:5] + [(t + 100 * 3600, 3, 3, 3, 3, 1)])
        self.assertEqual(len(F.CACHE["B"]["t"]), 1)


class Daily(unittest.TestCase):
    def test_builds_with_nothing(self):
        D, mm = load("xdaily", {"XDY_ON": "0"})
        txt = D.build()
        for k in ("1. Здоровье", "2. Деньги", "3. Модули", "4. Психология", "5. Гипотезы", "6. Новое", "6а. Прогноз роста", "Прикрытие",
                  "7. Что мы могли упустить", "8. Риски"):
            self.assertIn(k, txt)
        self.assertIn("нет данных", txt)
        self.assertIn("Состояние", txt)


class DailyGrowth(unittest.TestCase):
    def test_growth_lines(self):
        D, _ = load("xdaily", {"XDY_ON": "0"})
        xc = types.ModuleType("xcompass"); xc.L = {"view": {"BTC": {"72h": {"decision_kind": "тренд", "decision": "LONG", "expected_value_after_costs": 0.0115}}}}
        xc.trend_stats = lambda: {"n": 4, "в_плюсе_%": 75, "ср_%": 1.2}
        core = types.ModuleType("xcore"); core.L = {"t_run": 1, "open": [{"kind": "cg_лонг", "c": "PEPE", "t0": 1797000000}]}
        core.paper_stats = lambda kind, side=None: None; core.cg_ladder = lambda: "бумага (0 из 30)"
        core.top = lambda side, n=10: [{"coin": "SOL", "оценка": 0.9, "сценарии": {"А": {"P_направления_24ч": 0.41, "цель_%": 3.2, "стоп_%": 5.0}}}]
        xu = types.ModuleType("xupbit"); xu.L = {"pos": {"ZETA": {"mode": "live", "n": 10, "cs": 10, "px": 0.6}}}
        old = {k: sys.modules.get(k) for k in ("xcompass", "xcore", "xupbit")}
        sys.modules.update({"xcompass": xc, "xcore": core, "xupbit": xu})
        try:
            g = "\n".join(D.growth({}))
        finally:
            for k, v in old.items():
                if v is None: sys.modules.pop(k, None)
                else: sys.modules[k] = v
        self.assertIn("BTC — тренд-лонг", g); self.assertIn("+1.15%", g); self.assertIn("рано доверять", g)
        self.assertIn("PEPE — CoinGecko-лонг", g); self.assertIn("SOL — лонг ядра", g)
        self.assertIn("живых шортов 1 на ~$60", g)


class TgFilter(unittest.TestCase):
    def test_allow_list_and_action_mark(self):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from test_alerts import load_mm
        M = load_mm(); M.TG_ALLOW = {"xupbit", "xshortlive"}
        sent = []
        old_q = M.TG_Q
        class Q:
            def put_nowait(self, x): sent.append(x[0])
        M.TG_Q = Q(); M.TG_TOKEN, M.TG_CHAT = "t", "c"
        M._TG_THREAD["t"] = type("T", (), {"is_alive": lambda self: True})()
        try:
            g = {"__name__": "xnews"}; exec("def f(m, t): m.tg(t)", g); g["f"](M, "бумага: новость")
            g2 = {"__name__": "xupbit"}; exec("def f(m, t): m.tg(t)", g2); g2["f"](M, "Закрыт AT: закрыта на бирже (вручную?)")
            g2["f"](M, "Открыт шорт ZETA")
        finally:
            M.TG_Q = old_q
        self.assertEqual(len(sent), 2)
        self.assertTrue(sent[0].startswith("👉")); self.assertFalse(sent[1].startswith("👉"))
        self.assertEqual(M.TG_HIDDEN[-1]["модуль"], "xnews")


if __name__ == "__main__":
    unittest.main()
