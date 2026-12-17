"""Тесты /chart: стрелка только при доказанной опоре, «преимущества нет» без угадывания, история сбывания, страница и топ-5."""
import importlib.util, os, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from test_xcore import load, cache


def fc(coin, S, votes, px=1.0):
    side = "лонг" if S > 0 else "шорт"
    sgn = 1 if S > 0 else -1
    return {"coin": coin, "t": int(time.time()), "цена": px, "оценка": S, "сторона": side, "голоса": votes,
            "сценарии": {"А": {"сторона": side, "вход": px, "цель": px * (1 + sgn * 0.03), "стоп": px * (1 - sgn * 0.05),
                               "цель_%": 3.0, "стоп_%": 5.0, "P_направления_24ч": 0.31}}}


def v(code, d, st, w=1.0, s=1.0, why=None):
    return {"code": code, "dir": d, "s": s, "st": st, "w": w, "why": why or f"{code} <b>{d}</b>"}


class Chart(unittest.TestCase):
    def setUp(self):
        X, mm = load("xcore", {"XCO_ON": "0"})
        C = cache(5)
        xf = types.ModuleType("xfree"); xf.CACHE = {"AAA": C[list(C)[0]], "BBB": C[list(C)[1]]}
        self._old = {k: sys.modules.get(k) for k in ("xcore", "xfree", "mm_scanner")}
        sys.modules.update({"xcore": X, "xfree": xf, "mm_scanner": mm})
        spec = importlib.util.spec_from_file_location("xchart_t", os.path.join(ROOT, "xchart.py"))
        self.H = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.H)
        self.X, self.mm = X, mm
        X.L.update({"loaded": 1, "t_run": int(time.time()), "done": [], "vs": {}, "view": {
            "AAA": fc("AAA", -1.4, [v("корея_переплата", -1, "проверено"), v("FOMO", -1, "довод", 0.25)]),
            "BBB": fc("BBB", 0.8, [v("модель", 1, "довод", 0.25), v("компас", 1, "довод", 0.25), v("FOMO", 1, "довод", 0.25),
                                   v("паника", 1, "довод", 0.25)]),
            "CCC": fc("CCC", 0.2, [v("тренд", 1, "проверено", 1, 0.2)]),
            "DDD": fc("DDD", 1.2, [v("тренд", 1, "проверено"), v("делистинг", -1, "проверено", 1, 0.3)])}})

    def tearDown(self):
        for k, m in self._old.items():
            if m is None: sys.modules.pop(k, None)
            else: sys.modules[k] = m

    def test_arrow_rules(self):
        H, F = self.H, self.X.L["view"]
        self.assertEqual(H.arrow(self.X, F["AAA"])["dir"], -1)                    # проверенный голос → стрелка вниз
        b = H.arrow(self.X, F["BBB"])
        self.assertEqual(b["dir"], 0); self.assertIn("без своих проверенных сделок", b["why_none"])  # только доводы → не угадываем
        self.assertEqual(H.arrow(self.X, F["CCC"])["dir"], 0)                    # слабая сумма
        self.assertIn("спорят", H.arrow(self.X, F["DDD"])["why_none"])           # проверенные против друг друга

    def test_learned_vote_counts(self):
        X, H = self.X, self.H
        X.L["vs"]["модель|24"] = {"n": 80, "sx": 0.8, "sr": 0.5, "np": 50, "d": {str(k): [0.01 + 0.001 * (k % 3), 1] for k in range(80)}}
        self.assertTrue(H.learned(X, "модель"))
        self.assertEqual(H.arrow(X, X.L["view"]["BBB"])["dir"], 1)

    def test_history_and_text(self):
        X, H = self.X, self.H
        for k in range(25):
            X.L["done"].append({"kind": "ядро", "side": -1, "S": -1.3, "итог": 0.01 if k % 4 else -0.02, "сверх": 0.005, "day": k})
        h = H.history(X, -1, -1.4)
        self.assertEqual(h["n"], 25); self.assertEqual(h["в_плюсе_%"], 72)
        txt = " ".join(H.explain(X, X.L["view"]["AAA"], H.arrow(X, X.L["view"]["AAA"])))
        self.assertIn("72%", txt); self.assertIn("24 час", txt); self.assertIn("проверен на истории", txt)
        sys.modules["xfree"].L = {"last": [{"coin": "BBB", "up": 0.40, "dn": 0.35}]}
        txt2 = " ".join(H.explain(X, X.L["view"]["BBB"], H.arrow(X, X.L["view"]["BBB"])))
        self.assertIn("Не угадываю", txt2); self.assertIn("Сильный ход вероятнее обычного в 3.4 раза", txt2)

    def test_page_and_brief(self):
        cl = self.mm.app.test_client()
        self.assertEqual(cl.get("/chart").status_code, 403)
        r = cl.get("/chart", query_string={"t": "S"})
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("ВНИЗ", body); self.assertIn("<svg", body)                 # по умолчанию — самая уверенная (AAA)
        self.assertNotIn("<b>-1</b>", body)                                      # текст модулей экранируется
        body = cl.get("/chart", query_string={"t": "S", "c": "bbb"}).get_data(as_text=True)
        self.assertIn("ПРЕИМУЩЕСТВА НЕТ", body)
        body = cl.get("/chart", query_string={"t": "S", "c": "ZZZ"}).get_data(as_text=True)
        self.assertIn("НЕТ ПРОГНОЗА", body)
        b = cl.get("/chart/brief", query_string={"t": "S"}).get_data(as_text=True)
        self.assertIn("AAA ВНИЗ", b); self.assertNotIn("BBB", b)


if __name__ == "__main__":
    unittest.main()
