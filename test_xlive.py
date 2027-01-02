"""Тесты xlive: чтение записи, сообщение только вслух и свежее, один раз, страницы. Без сети."""
import json, os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XLIVE_ON"] = "0"; T = 1798700400
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("live"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xlive"}; mm.sent = []; mm.tg_send = lambda t, tries=2, reply=None, quiet=False: (mm.sent.append((t, reply)), (True, len(mm.sent) + 100, None))[1]; old = {k: sys.modules.pop(k, None) for k in ("mm_scanner", "xlive", "xsay")}; sys.modules["mm_scanner"] = mm
    try: import xlive as M
    finally: sys.modules.pop("xlive", None); sys.modules.pop("xsay", None); [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
g = lambda **k: dict({"c": "AAA", "s": 1, "г": "обязан от 20%", "сила": .3, "кто": "0x12…: купить на 50 000 $ за 30 мин", "t": T - 20, "h": 10, "жду": .003, "цена_круга": .002, "размах": .01, "px": 2.0, "вслух": 1, "и": {}}, **k)
OK_ = {"обязан от 20%|10": {"n": 80, "сбылось": 52, "движений": 70, "дней": 6, "вверх": 40, "вниз": 30, "t": 3.0, "тг": 1}, "вынос|15": {"n": 34, "сбылось": 20, "движений": 5, "дней": 1, "вверх": 2, "вниз": 3, "t": 4.0, "тг": 0}}
D = lambda *z: {"допуск": OK_, "t": T, "монет": 150, "всего": 9, "экзамен": {"сказано": 0, "решение": "21.01.2027", "итог": "идёт"}, "голоса": [{"голос": "вынос", "мин": 5, "n": 9, "монет": 4, "верно": .55, "ход": .001, "остаётся": -.002, "t": None, "пустышка": -.003, "худший": -.02}], "сейчас": list(z), "итоги": [g(c="<b>B", и={"10": [-.004, -.002, .001]}), g(c="C", и={"10": None})]}
class Live(unittest.TestCase):
    def setUp(self): self.M, self.mm = load(); self.M.ON = True
    def test_speaks_once_only_admitted_and_fresh(self):
        M = self.M; M.step(T, D(g(), g(c="TEN", вслух=0), g(c="OLD", t=T - 600), g(c="VYN", г="вынос", h=15))); M.step(T + 5, D(g())); self.assertEqual(len(self.mm.sent), 1); t = self.mm.sent[0][0]; self.assertTrue(t.startswith("🔺 AAA вверх, 10 минут (до ")); [self.assertIn(w, t) for w in ("Цена сейчас: 2\n", "Вероятность: 62% (таких было 80, сбылось 52)", "🟢 Прошёл свой экзамен", "Отменю: если ниже 1,98")]; [self.assertNotIn(w, t.lower()) for w in ("пауза", "ошибк", "вручную", "не сработал", "закрыл сам")]
        d = D(); d["итоги"] = [g(и={"10": [-.004, -.002, .001]})]; M.step(T + 700, d); M.step(T + 720, d); self.assertEqual(len(self.mm.sent), 2); self.assertEqual(self.mm.sent[1][1], 101); self.assertIn("❌ Промах. AAA: было 2, стало 1,996, ход −0,20% за 10 минут. После издержек −0,40%", self.mm.sent[1][0])
    def test_no_admission_table_is_silent(self): d = D(g()); d.pop("допуск"); self.M.step(T, d); self.assertEqual(self.mm.sent, [])
    def test_pages(self):
        c = self.mm.app.test_client(); self.assertEqual(c.get("/live").status_code, 403); self.assertEqual(c.get("/live?t=S").status_code, 200); self.M.step(T, D(g())); t = c.get("/live?t=S").get_data(True); [self.assertIn(w, t) for w in ("Живые минуты", "промах", "не сверил", "Пустышка", "Пока молчу", "Кого пускаю в Telegram")]; self.assertNotIn("<b>B<", t); self.assertIn("вынос", c.get("/live/brief?t=S").get_data(True)); self.assertTrue(json.loads(c.get("/live/log?t=S").get_data(True))["запись"])
    def test_silent_record(self): self.M.fetch = lambda: None; self.assertFalse(self.M.step(T)); self.M.L["d"] = D(); self.assertIn("молчит", self.M.status(T + 7200))
if __name__ == "__main__": unittest.main()
