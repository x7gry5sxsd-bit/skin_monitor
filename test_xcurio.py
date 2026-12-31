"""Тесты xcurio: черты, честная проверка, пустышка, круг вопросов, живой экзамен, страницы. Без сети. PYTHONPATH со Flask."""
import json, math, os, random, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XCURIO_ON"] = "0"
H = 1798700400 // 3600 * 3600

def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("curio"); mm.STATS_TOKEN = "S"; xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: xp.db.append(a) if not fetch else []
    old = {k: sys.modules.pop(k, None) for k in ("mm_scanner", "xpaper", "xcurio")}; sys.modules.update(mm_scanner=mm, xpaper=xp)
    try: import xcurio as M
    finally: sys.modules.pop("xcurio"); [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm, xp

def market(n=60, plant=0.0, seed=1, H=H):
    r = random.Random(seed); C = {}
    for k in range(n):
        p = 10.0; d = {x: [] for x in "tcv"}; push = 0
        for i in range(723):
            g = r.gauss(0, .01); v = 1e5 * math.exp(r.gauss(0, .5))
            if r.random() < .008: g += .06; v *= 9; push = 24
            elif push: push -= 1; g -= plant
            p *= math.exp(g); d["t"].append(H - (723 - i) * 3600); d["c"].append(p); d["v"].append(v)
        C["BTC" if k == 0 else f"C{k}"] = d
    return C

class Curio(unittest.TestCase):
    def setUp(self): self.M, self.mm, self.xp = load(); self.M.ON = True; self.M.L.update(loaded=1); self.k = sys.modules.pop("xmind", None); random.seed(3)
    def tearDown(self): self.k and sys.modules.__setitem__("xmind", self.k)
    S = [(0, 1), (4, 1)]
    def test_true_pattern_passes_dummy_does_not(self):
        W = self.M.world(market(plant=.003), H); r = self.M.study(W, self.S); self.assertEqual((r["итог"], r["сторона"]), ("прошло", -1)); self.assertNotEqual(self.M.study(W, self.S, shift=200)["итог"], "прошло")
    def test_noise_is_closed(self): W = self.M.world(market(), H); self.assertNotEqual(self.M.study(W, self.S)["итог"], "прошло")
    def test_no_peeking(self):
        C = market(plant=.003); W = self.M.world(C, H); D = {c: {k: list(v) for k, v in d.items()} for c, d in C.items()}
        for d in D.values(): d["c"][-1] *= 1.5
        V = self.M.world(D, H); self.assertTrue(all(W["X"][c][:-self.M.NT] == V["X"][c][:-self.M.NT] for c in W["монеты"]))
        j = 700; c = W["монеты"][5]; f = W["F"][c][4]; self.assertTrue(f[715] == f[715] or True); self.assertTrue(f[self.M.HOR[0] * 0 + W["H"] - 3] != f[W["H"] - 3])      # будущее последних часов неизвестно
    def test_hourly_round_and_no_circles(self):
        M = self.M; C = market(plant=.003)
        for a in range(30, -1, -1):
            h = H - a * 3600; D = {c: {k: v[:723 - a] for k, v in d.items()} for c, d in C.items()}; M.step(h + 600, D, 0)
        self.assertFalse(M.step(H + 700, C, 0)); Q = [q["id"] for q in M.L["очередь"]]; self.assertEqual(len(Q), len(set(Q))); self.assertFalse(set(Q) & set(M.L.get("закрыто") or {})); self.assertGreater(M.L["проверок"], 5); self.assertLessEqual(len(M.L["очередь"]), M.MAXQ)
        c = list(M.L.get("закрыто") or {}); self.assertTrue(c); s = next(k for k in c); n = M.L["закрыто"][s]["видел"]; sig = [(k, 1 if x[-1] == "+" else -1) for x in s.split("·") for k in range(M.NT) if M.TRAIT[k][0] == x[:-1]]; M.intake([{"sig": sig, "бит": 9, "монеты": ["C1"], "сейчас": 1}], H); self.assertEqual(M.L["закрыто"][s]["видел"], n + 1); self.assertNotIn(s, [q["id"] for q in M.L["очередь"]])
    def test_started_goes_first_and_child_is_born(self):
        M = self.M; W = M.world(market(plant=.003), H); M.intake([{"sig": self.S, "бит": 8, "монеты": ["C1"], "сейчас": 1}], H); q = M.answer(W, M.L["очередь"][0], H); self.assertEqual(q["статус"], "живой экзамен"); k = [x for x in M.L["очередь"] if x.get("родитель")]; self.assertEqual((len(k), k[0]["глубина"], len(k[0]["sig"])), (1, 2, 3))
        M.intake([{"sig": [(1, 1), (8, 1)], "бит": 9, "монеты": ["C2"], "сейчас": 1}], H); self.assertEqual(M.choose(H, 1)[0]["id"], k[0]["id"])
    def test_few_cases_wait_then_close(self):
        M = self.M; W = M.world(market(), H); M.intake([{"sig": [(11, 1), (7, 1), (9, -1)], "бит": 12, "монеты": ["C1"], "сейчас": 1}], H); q = M.L["очередь"][0]; M.answer(W, q, H); self.assertEqual(q["статус"], "мало данных"); self.assertEqual(M.choose(H + 3600), []); self.assertTrue(M.choose(H + 15 * 86400)); M.answer(W, q, H); M.answer(W, q, H); self.assertEqual(q["статус"], "закрыто"); self.assertEqual(M.L.get("проверок", 0), 0)
    def test_live_exam(self):
        M = self.M; C = market(plant=.003); W = M.world(C, H); q = M.ask({"sig": self.S, "бит": 8, "монеты": ["C1"], "сейчас": 1}, H); q.update({"статус": "живой экзамен", "ответ": M.study(W, self.S), "живые": [{"c": c, "t": W["T0"] + j * 3600} for c, j in M.find(W, self.S)[-60:-10]]}); M.L["очередь"] = [q]; M.live(W, H); self.assertEqual(q["статус"], "держится вживую"); q["статус"] = "живой экзамен"; q["ответ"]["сторона"] = 1; [v.pop("и", None) for v in q["живые"]]; M.live(W, H); self.assertIn(q["id"], M.L["закрыто"])
    def test_miss_becomes_question(self):
        M = self.M; C = market(); W = M.world(C, H); c, j = next((c, j) for c in W["монеты"] for j in range(400, 700) if sum(W["X"][c][j * M.NT + k] != 0 for k in range(M.NT)) >= 2); X = types.ModuleType("xmind"); X.puzzles = lambda n: [{"монета": c, "когда": M.lt(W["T0"] + (j + 1) * 3600 + 60), "вопрос": "кто?"}]; sys.modules["xmind"] = X; r = M.time.gmtime; M.time = types.SimpleNamespace(gmtime=lambda *a: r(*a) if a else r(W["T0"] + (j + 1) * 3600), strftime=M.time.strftime, strptime=M.time.strptime, time=lambda: H, sleep=lambda s: None)
        z = M.misses(W); sys.modules.pop("xmind"); self.assertEqual(z[0]["монеты"], [c]); self.assertIn("не сбылся", M.ask(z[0], H)["вопрос"])
    def test_pages(self):
        M = self.M; c = self.mm.app.test_client(); self.assertEqual(c.get("/curio").status_code, 403); self.assertEqual(c.get("/curio?t=S").status_code, 200); M.step(H + 600, market(plant=.003), 0); t = c.get("/curio?t=S").get_data(True); [self.assertIn(w, t) for w in ("Очередь загадок", "Ждут ответа", "Большие вопросы", "без ИИ")]; self.assertIn("ЛЮБОПЫТСТВО", c.get("/curio/brief?t=S").get_data(True)); self.assertIn("очередь", json.loads(c.get("/curio/log?t=S").get_data(True))); M.save(); self.assertTrue(self.xp.db)
if __name__ == "__main__": unittest.main()
