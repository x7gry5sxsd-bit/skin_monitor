"""Тесты xcalm: чтение записи, числа, страницы, молчание записи, защита ключом. Без сети."""
import os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XCALM_ON"] = "0"; T = 1798724000
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("calm"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = set(); mm.sent = []; mm.tg_send = lambda *a, **k: mm.sent.append(a); old = {k: sys.modules.get(k) for k in ("mm_scanner",)}; sys.modules["mm_scanner"] = mm; sys.modules.pop("xcalm", None); sys.modules.pop("xsay", None)
    try: import xcalm as M
    finally: sys.modules.pop("xcalm", None); sys.modules.pop("xsay", None); [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
A = lambda n=4, i=-.12, v=200., **k: {"n": n, "итог": i, "$": v, "плюс": 2, "рынком": 1, "комиссия": .1, "худшая": -83.0, "худ_монета": "INIT", "худшая_$": -.41, **k}
N = lambda имя, **k: {"имя": имя, "правила": {}, "всего": A(**k), "дни": {"2026-12-30": A(i=.05), "2026-12-31": A(i=-.17)}, "сетей": 80, "стоит": 5, "ждёт_выхода": 2, "вложено": 100, "на_руках": -.03, "монеты": [["INIT", 4, -.12, 200.0]]}
D = lambda: {"t": T, "монет": 80, "заявка": 50, "сети": {"а": N("с <прогнозом>"), "б": N("без прогноза", i=-.5)}, "последние": [{"k": "а", "c": "INIT", "t": T - 60, "T": T - 5, "s": 1, "вход": .19, "выход": .191, "usd": 50, "итог": .24, "бп": 48.6, "рынком": 0}], "метроном": {"акции": {"рынков": 5, "середина": .03, "больше_трети": []}, "крипта": {"рынков": 9, "середина": .02, "больше_трети": []}}, "тихо": [["APR", 15.4, 49.8, 22.1]], "бурно": [["O", 72.0, 52.4, None]], "сбои": {"лента оборвалась": 1}}
class Calm(unittest.TestCase):
    def setUp(s): s.M, s.mm = load(); s.M.ON = True; s.c = s.mm.app.test_client()
    def test_locked(s): [s.assertEqual(s.c.get(u).status_code, 403) for u in ("/calm", "/calm/brief", "/calm/log")]
    def test_empty(s): s.assertIn("не прочитана", s.c.get("/calm?t=S").get_data(True)); s.assertFalse(s.M.step({}))
    def test_page(s):
        s.assertTrue(s.M.step(D())); t = s.c.get("/calm?t=S").get_data(True); [s.assertIn(w, t) for w in ("−0,12 $", "−0,060%", "−0,41 $", "1 из 2", "без прогноза", "31.12", "INIT", "купил, продал", "+0,486%", "Самые бурные", "0,15%", "лента оборвалась — 1", "Настоящих заявок нет", "Робот-метроном не работает")]; s.assertNotIn("<прогнозом>", t); s.assertEqual(s.mm.sent, [])
        b = s.c.get("/calm/brief?t=S").get_data(True); s.assertIn("сделок 4, осталось −0,12 $", b); s.assertEqual(s.c.get("/calm/log?t=S").get_json()["запись"]["монет"], 80)
    def test_robot_back(s): d = D(); d["метроном"]["акции"] = {"рынков": 5, "середина": .8, "больше_трети": ["HIMS"]}; s.M.step(d); t = s.c.get("/calm?t=S").get_data(True); s.assertIn("Робот-метроном вернулся", t); s.assertIn("(HIMS)", t)
    def test_no_trades(s): d = D(); d["сети"]["а"]["всего"] = A(n=0, i=0., v=0.); d["сети"]["а"]["дни"] = {}; s.M.step(d); s.assertIn("сделок ещё не было", s.M.brief()); s.assertEqual(s.c.get("/calm?t=S").status_code, 200)
    def test_silent(s): s.M.step(D()); s.assertIn("молчит", s.M.status(T + 3600)); s.assertNotIn("молчит", s.M.status(T + 60))
if __name__ == "__main__": unittest.main()
