"""Тесты сторожа эксперта xbrainw: тревога при молчании > 30 мин, повтор не чаще 3 ч, «снова работает», ошибка сети."""
import os, sys, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from test_xcore import load

NOW = 1797700000


class BrainW(unittest.TestCase):
    def setUp(self):
        self.W, self.mm = load("xbrainw", {"XBW_ON": "0"})
        self.sent = []; self.mm.tg = lambda m: self.sent.append(m)
        self.W.L.update({"last_circle": None, "checked": None, "alert_at": None, "alerts": 0, "err": None, "ok_job": None})

    def at(self, t_last, ok=True):
        self.W.fetch = lambda: (t_last, ok)

    def test_fresh_no_alert(self):
        self.at(NOW - 600); self.assertIsNone(self.W.check(NOW)); self.assertEqual(self.sent, [])

    def test_stale_alert_repeat_and_recover(self):
        self.at(NOW - 40 * 60)
        m = self.W.check(NOW); self.assertIn("молчит 40 мин", m)
        self.assertIsNone(self.W.check(NOW + 600))                      # повтор не раньше 3 ч
        self.assertIsNotNone(self.W.check(NOW + 3 * 3600 + 1))
        self.at(NOW + 4 * 3600 - 60)
        m = self.W.check(NOW + 4 * 3600); self.assertIn("снова работает", m)
        self.assertIsNone(self.W.L["alert_at"]); self.assertEqual(len(self.sent), 3)

    def test_network_error_is_quiet(self):
        def boom(): raise RuntimeError("нет сети")
        self.W.fetch = boom
        self.assertIsNone(self.W.check(NOW)); self.assertIn("нет сети", self.W.L["err"]); self.assertEqual(self.sent, [])

    def test_page(self):
        self.at(NOW - 120); self.W.check(NOW)
        c = self.mm.app.test_client()
        self.assertEqual(c.get("/brainw?t=bad").status_code, 403)
        r = c.get(f"/brainw?t={self.mm.STATS_TOKEN}"); self.assertEqual(r.status_code, 200)
        self.assertIn("последний_круг", r.get_json())


class BrainPage(unittest.TestCase):
    def setUp(self):
        self.W, self.mm = load("xbrainw", {"XBW_ON": "0"})

    def test_render(self):
        d = {"t": NOW, "теней": 5, "тени_итог": "отсеяна голосами: 3 шт.", "разбор_движений": "🔎 тест", "уроки": ["урок <1>"],
             "решения": [{"t": NOW, "монета": "HYPE_USDT", "пара": "P2", "сетап": "S4", "решение": "НЕ ВХОДИТЬ", "картинка": "chart_HYPE.png",
                          "совет": [{"эксперт": "структура", "голос": "ПРОТИВ", "уверенность": 70, "довод": "боковик"}],
                          "сценарии": [{"картина": "боковик", "вероятность": 50, "что_дальше": "стоит"}], "что_произошло": ["a", "b"]}]}
        self.W.PAGE.update({"t": 9e18, "d": d})
        c = self.mm.app.test_client()
        self.assertEqual(c.get("/brain?t=bad").status_code, 403)
        r = c.get(f"/brain?t={self.mm.STATS_TOKEN}"); h = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        for x in ("HYPE", "chart_HYPE.png", "боковик", "структура", "урок &lt;1&gt;"): self.assertIn(x, h)


if __name__ == "__main__":
    unittest.main()
