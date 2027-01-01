"""Тесты xmoment: «наблюдаю» молчит, доказанная стрелка говорит в общем пределе, раздел и подробная страница, старая запись, пустая запись. Без сети."""
import copy, os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XDECIDE_ON"] = "0"; os.environ["XMOMENT_ON"] = "0"; T = 1798848000
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("moment"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdecide"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xmoment")
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xmoment as M
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
def trade(c="AAA", s=-1, **k): return {**dict(id=f"{c}-1", c=c, t=T - 120, t1=T - 60, d=1, R=.25, точка=T - 900, край=2., мир="солист", ждёт=0, px=1.9, половина=1.765, q=.6, p=.7, s=s, жду=.01, почему=["оборот растёт, а цена уже не идёт"], отмена=2., цель=1.765, случ=["B", 1.]), **k}
def data(**k):
    d = dict(t=T, начало=T - 9 * 86400, монет=180, бурь=2, событий=40, память={"вершина": 30, "дно": 9999}, доверие={"вершина": .5, "дно": .4}, бури=[dict(c="AAA", d=1, R=.25, стадия="откат", мин=9, p=.7, q=.6, меняется=["оборот растёт, а цена уже не идёт"], законы=["сдача громкая"], мир="солист", px=1.9, край=2., жду=.01), dict(c="BBB", d=-1, R=.08, стадия="идёт", мин=0, p=.505, q=.5, меняется=["<b>толпа</b>"], законы=["буря тянет бурю"], мир=None, px=1., край=.99, жду=-.004)],
             открытые=[], закрытые=[], дни=[], неделя=dict(n=0, верно=0, монетка=0., сверх=None, стрелок=0, плюс=0), счета={"мозг": 100., "случайная": 99.5, "обратная": 98., "биткоин": 101.}, экзамен=dict(решений=0, суток=0, часов=0, остаток=0., t=0., случайная=0., доказана=False), угол=dict(n=0, суток=0, назад=0, монетка=0, деньги=None), вопросы=[], голоса={"вершина": [dict(имя="скорость", вес=-.02)], "дно": []}, сбои={})
    d.update(k); return d
class Moment(unittest.TestCase):
    def setUp(s): s.M, s.mm = load(); s.c = s.mm.app.test_client(); s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out); s.real = s.M.time.time; s.M.time.time = lambda: T + 30
    def tearDown(s): s.M.time.time = s.real
    def page(s, d, u="/decide/now"): s.M.L["d"] = d; return s.c.get(u + "?t=S").get_data(True)
    def test_quiet(s): s.M.step(T + 30, data(открытые=[trade()]), s.post); s.assertEqual(s.out, [])
    def test_speaks_when_proven(s):
        E = dict(решений=120, суток=12, часов=80, остаток=.004, t=2.7, случайная=-.003, доказана=True); s.M.step(T + 30, data(открытые=[trade()], экзамен=E), s.post); s.assertEqual(len(s.out), 1); [s.assertIn(w, s.out[0][0]) for w in ("AAA", "вниз", "Вход", "Отмена", "Выход", "оборот растёт")]
        s.M.step(T + 90, data(открытые=[trade()], экзамен=E), s.post); s.assertEqual(len(s.out), 1); s.M.step(T + 150, data(закрытые=[trade(итог=.066, разворот=1)], экзамен=E), s.post); s.assertEqual((len(s.out), s.out[1][1]), (2, 1)); s.assertIn("✅", s.out[1][0])
        s.M.step(T + 160, data(открытые=[trade(f"Z{i}", id=f"Z{i}-1") for i in range(9)], экзамен=E), s.post); s.assertLessEqual(len(s.out), 10)
    def test_page(s):
        t = s.page(data(открытые=[trade("CCC"), trade("DDD", 0)], закрытые=[trade("EEE", 0, разворот=-1, итог=-.01), trade("FFF", разворот=1, итог=.06)], дни=[dict(день="2027-01-02", n=5, верно=3, сделок=2, итог=.01, случ=-.01)], неделя=dict(n=20, верно=12, монетка=11.2, сверх=.01, стрелок=2, плюс=1), вопросы=[dict(d=1, слова="толпа перестала прибывать", с_ним=[30, -.05], без=[40, .01], ответ="копим случаи")]))
        [s.assertIn(w, t) for w in ("Сейчас в моменте", "AAA", "склоняюсь вниз: 70 из 100, по одному расстоянию 60", "сторона не видна", "CCC", "наблюдаю", "Отмена", "12 из 20", "монетка угадала бы 11", "только наблюдаю", "пошла дальше", "Отдельная догадка", "толпа перестала прибывать", "−5 к монетке", "Случайная монета")]; s.assertNotIn("<b>толпа</b>", t); s.assertNotIn("DDD", t); s.assertEqual(s.c.get("/decide/now").status_code, 403); s.assertEqual(s.c.get("/decide/now/log").status_code, 403)
    def test_old_and_empty(s): s.assertIn("молчит", s.page(data(t=T - 3600))); s.assertIn("не прочитана", s.page(None)); s.assertIn("бурь нет", s.page(data(бури=[])))
    def test_step_reads(s):
        s.M.xsay.fresh = lambda b, f, h: ("h1", data()); s.M.step(); s.assertEqual(s.M.L["sha"], "h1"); s.assertEqual(s.M.L["d"]["монет"], 180); s.M.xsay.fresh = lambda b, f, h: (h, None); s.assertFalse(s.M.step()); s.assertEqual(s.M.L["d"]["монет"], 180)
if __name__ == "__main__": unittest.main()
