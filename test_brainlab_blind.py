"""Слепая проверка честная: молчание ИИ — не промах, история пересчитана, тревога приходит. Без сети."""
import json, os, random, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "research"))
import job_brainlab as LAB
import job_brainlearn as BL

NOW = 1798637000
def group(i, n=5):
    r = random.Random(i); m = lambda: {"ОИ_8ч_%": r.random(), "счета_лонг_шорт": r.random(), "ход_24ч_%": r.random()}
    return [(f"M{i}{q}_USDT", m()) for q in range(n)]
def play(ans, n=4):
    """n групп, ИИ отвечает строкой ans (или функцией от числа вызовов)."""
    mv = [{"c": f"M{i}0_USDT", "side": 1, "начало": NOW, "размер_%": 9} for i in range(n)]; it = iter(range(n)); calls = []
    def ask(models, s, u): calls.append(u); return (ans, "claude-opus") if ans and len(calls) == 1 else (None, ["ИИ не подключён"])
    with mock.patch.object(LAB, "twins", lambda A, m, k=4: group(next(it))): return LAB.case_control({}, mv, ask, json.loads, NOW)
def pick(xs): return json.dumps({"выбор": [{"группа": i + 1, "монета": x} for i, x in enumerate(xs) if x]})

class Blind(unittest.TestCase):
    def test_silence_is_not_a_miss(self):
        R = play(None); self.assertEqual((R["групп"], R["ответов"], R["угадал"], R["модель"]), (4, 0, 0, None)); self.assertTrue(all(g["угадал"] is None for g in R["группы"]))
        s = LAB.blind_stats([R]); self.assertEqual((s["групп"], s["без_ответа"], s["доля_%"], s["вывод"]), (0, 4, None, "рано"))
    def test_wrong_answer_is_a_miss(self):
        right = [g["ответ"] for g in play(None)["группы"]]; bad = ["A" if x != "A" else "B" for x in right]
        self.assertEqual([play(pick(right))[k] for k in ("ответов", "угадал")], [4, 4]); self.assertEqual([play(pick(bad))[k] for k in ("ответов", "угадал")], [4, 0])
    def test_partial_and_garbage(self):
        right = [g["ответ"] for g in play(None)["группы"]]; R = play(pick([right[0], "", "Z", right[3]])); self.assertEqual((R["ответов"], R["угадал"]), (2, 2)); self.assertEqual(LAB.blind_stats([R])["без_ответа"], 2)
    def test_history_recount_is_stable(self):
        g = lambda v, a: {"выбор": v, "ответ": a, "угадал": v == a}; H = [{"t": 1, "групп": 3, "угадал": 2, "группы": [g("B", "B"), g("D", "D"), g("A", "C")]}, {"t": 2, "групп": 2, "угадал": 0, "группы": [g(None, "A"), g(None, "B")]}, {"t": 3, "групп": 0}]
        a = LAB.blind_stats(H); self.assertEqual((a["групп"], a["угадал"], a["без_ответа"], a["доля_%"], a["вывод"]), (3, 2, 2, 66.7, "рано")); self.assertEqual(LAB.blind_stats(H), a)
    def test_verdict_needs_30_and_luck(self):
        g = lambda ok: {"выбор": "A", "ответ": "A" if ok else "B"}; H = lambda k, n: [{"групп": n, "группы": [g(i < k) for i in range(n)]}]
        self.assertEqual(LAB.blind_stats(H(10, 20))["вывод"], "рано"); self.assertEqual(LAB.blind_stats(H(8, 40))["вывод"], "не лучше случайного"); self.assertEqual(LAB.blind_stats(H(18, 40))["вывод"], "лучше случайного"); self.assertAlmostEqual(LAB.tail_p(1, 1), .2)
    def test_players_without_ai(self):
        R = play(None, 6); a, b = R["без_ИИ"]["рост ОИ"]; self.assertEqual(a, 6); self.assertLessEqual(b, 6); self.assertEqual(R["без_ИИ"]["тонкий стакан"], [0, 0]); s = LAB.blind_stats([R])["без_ИИ"]; self.assertEqual(s["рост ОИ"]["вывод"], "рано")
        G = [{"движение": {"side": -1}, "ответ": "B", "состав": [("A", "x", {"фандинг_%": -1}), ("B", "y", {"фандинг_%": 2})]}]; self.assertEqual(LAB.players(G)["фандинг против хода"], [1, 1])
    def test_weekly_text(self):
        t = LAB.weekly_lines({}, [play(None)])[1]; self.assertIn("промахами не считаю", t); self.assertNotIn("0 из 4 (", t)
    def test_missed_text_when_silent(self):
        R = {"движения": [{"эксперт": "не видел", "side": 1, "c": "A_USDT", "размер_%": 9}], "модель": None}; self.assertIn("ИИ молчит", BL.missed_text(R)); self.assertNotIn("нельзя", BL.missed_text(R)); self.assertIn("нельзя", BL.missed_text({**R, "модель": "opus"}))

class Watch(unittest.TestCase):
    def test_alarm_once_then_weekly_then_recovery(self):
        w = {"ответ": NOW}; self.assertIsNone(LAB.ai_watch(w, NOW + 3600, 0, False)); a = LAB.ai_watch(w, NOW + 27 * 3600, 0, False); self.assertIn("молчит", a); self.assertIn("Доступа к ИИ нет", a)
        self.assertIsNone(LAB.ai_watch(w, NOW + 28 * 3600, 0, False)); self.assertIn("молчит", LAB.ai_watch(w, NOW + 27 * 3600 + 7 * 86400, 0, True)); t = NOW + 9 * 86400; self.assertIn("снова", LAB.ai_watch(w, t, t, True)); self.assertIsNone(LAB.ai_watch(w, t + 60, t, True)); self.assertIn("молчит", LAB.ai_watch(w, t + 27 * 3600, t, True))
    def test_state_survives_json(self):
        w = {"ответ": NOW}; LAB.ai_watch(w, NOW + 30 * 3600, 0, False); w = json.loads(json.dumps(w)); self.assertIsNone(LAB.ai_watch(w, NOW + 31 * 3600, 0, False))

if __name__ == "__main__": unittest.main()
