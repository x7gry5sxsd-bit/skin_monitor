"""Тесты xfore: фраза, сообщение раз в час и только ясные, честность словами, страницы. Без сети."""
import json, os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XFORE_ON"] = "0"; T = 1798700400
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("fore"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = set(); mm.sent = []; mm.tg = mm.sent.append; old = {k: sys.modules.pop(k, None) for k in ("mm_scanner", "xfore")}; sys.modules["mm_scanner"] = mm
    try: import xfore as M
    finally: sys.modules.pop("xfore"); [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
g = lambda **k: dict({"id": "1", "c": "AAA", "t": T - 60, "h": 60, "вверх": 0, "p": .64, "px": 1.0, "lo": .97, "hi": .99, "отмена": 1.02, "слабый": 0, "почему": "рынок падает"}, **k)
D = lambda *z, n=900: {"t": T, "версия": "общая картина", "монет": 150, "написано": 9, "сейчас": list(z), "таблица": [{"мин": 60, "n": n, "сеток": 9, "обещал": .55, "верно": .54, "ясных": 40, "ясных обещал": .63, "ясных верно": .6, "внутри": .81, "brier": .24, "частота": .25, "куда шло": .5, "как рынок": .51}], "итоги": [g(c="<b>B", конец=1.1, ход=.1, верно=0, внутри=0, отменён=T), g(c="C", верно=None)]}
class Fore(unittest.TestCase):
    def setUp(self): self.M, self.mm = load(); self.M.ON = True
    def test_phrase(self): self.assertEqual(self.M.phrase(g()), "AAA, сейчас 1. Через 1 час ниже, вероятность 64%. Ожидаю 0,97–0,99. Отменю, если выше 1,02. Вижу это, потому что: рынок падает.")
    def test_message_hourly_only_clear(self):
        M = self.M; M.step(T, D(g(), g(id="2", c="WEAK", слабый=1, p=.52), g(id="3", c="MIN", h=5), g(id="4", c="OLD", t=T - 2000))); self.assertEqual(len(self.mm.sent), 1); t = self.mm.sent[0]; self.assertIn("⬇️ AAA", t); [self.assertNotIn(w, t) for w in ("WEAK", "MIN", "OLD")]; [self.assertNotIn(w, t.lower()) for w in ("пауза", "ошибк", "вручную", "не сработал", "закрыл сам")]
        M.step(T + 100, D(g(id="5", t=T + 50))); self.assertEqual(len(self.mm.sent), 1); M.step(T + 3700, D(g(id="6", t=T + 3650))); self.assertEqual(len(self.mm.sent), 2); M.step(T + 7400, D(g(id="6", t=T + 7300))); self.assertEqual(len(self.mm.sent), 2)
    def test_touch(self):
        M = self.M; k = lambda **a: g(вид="касание", вверх=1, p=.6, обычно=.24, уровень=1.03, отмена=None, **a); self.assertIn("За 1 час поднимется до 1,03 или выше, вероятность 60% (обычно 24%)", M.phrase(k())); M.step(T, D(k(id="7"), k(id="8", h=240), g(id="9"))); t = self.mm.sent[0]; self.assertEqual(t.count("🌊 AAA"), 1); self.assertIn("⬇️ AAA", t)
        d = D(k(id="7")); d["таблица"][0]["к"] = {"n": 900, "обещал": .24, "было": .25, "лучше простого": .08, "ясных": 30, "ясных обещал": .6, "ясных было": .58}; d["итоги"].append(k(id="10", верно=1, конец=1.04, ход=.04)); M.time = types.SimpleNamespace(time=lambda: T, strftime=M.time.strftime, gmtime=M.time.gmtime); M.step(T, d); t = self.mm.app.test_client().get("/fore?t=S").get_data(True); [self.assertIn(w, t) for w in ("Дойдёт ли до уровня: счёт", "дойдёт до 1,03", "обычно 24%")]
    def test_honest_words(self):
        f = lambda n, a, b: self.M.honest({"n": n, "обещал": a, "верно": b}); self.assertIn("рано", f(10, .6, .6)); self.assertEqual(f(999, .6, .58), "держит слово"); self.assertIn("больше", f(999, .64, .55)); self.assertIn("чаще", f(999, .55, .62))
    def test_pages(self):
        c = self.mm.app.test_client(); self.assertEqual(c.get("/fore").status_code, 403); self.assertEqual(c.get("/fore?t=S").status_code, 200); self.M.time = types.SimpleNamespace(time=lambda: T, strftime=self.M.time.strftime, gmtime=self.M.time.gmtime); self.M.step(T, D(g(), g(id="2", c="WEAK", слабый=1, p=.52))); t = c.get("/fore?t=S").get_data(True); [self.assertIn(w, t) for w in ("AAA", "Держит ли служба слово", "держит слово", "❌ промах", "Слабые", "WEAK")]; self.assertNotIn("<b>B<", t); self.assertIn("AAA", c.get("/fore/brief?t=S").get_data(True)); self.assertTrue(json.loads(c.get("/fore/log?t=S").get_data(True))["запись"])
    def test_silent(self): self.M.fetch = lambda: None; self.assertFalse(self.M.step(T)); self.M.L["d"] = D(); self.assertIn("молчит", self.M.status(T + 7200))
if __name__ == "__main__": unittest.main()
