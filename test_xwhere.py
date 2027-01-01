"""Тесты xwhere: раздел и страница, «не знаю», недоказанный молчит, строка дня, доказанный говорит и отвечает, старая и пустая запись, защита. Без сети."""
import os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.update(XDECIDE_ON="0", XWHERE_ON="0"); T = 1798848000
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("where"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdecide"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xwhere")
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xwhere as M
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
def deal(**k): return {**dict(id="AAA-1", c="AAA", t=T - 90, t1=T - 89, d=1, s=-1, p=.63, голос="ш", ситуация=1, кто="шорты уже выкупили своё", px=1.25, тейк=1., стоп=1.75, T=T + 14000, сейчас=1.2, имя="шорты выкупились → вниз", отменит="новые покупатели"), **k}
def data(ok=False, **k): return {**dict(t=T, начало=T - 9 * 86400, монет=170, бурь=90, сутки=40, задержка=dict(медиана=180, худшие=400, n=90), бури=[dict(id="BBB-1", c="BBB", t=T - 60, d=-1, ход=-.018, кто="<b>никто</b>", s=0, p=None, голос=None, мс=180, ситуация="обвал без продавцов", сейчас=.004)], открытые=[], закрытые=[], ситуации=[dict(ситуация="новые покупатели", ход=1, бурь=30, четвертей=20, вверх15=.35, ср15=-.002, вверх60=.3, ср60=-.004)], экзамен={"ш": dict(четвертей=12, суток=3, сделок=12, верно=.58, обещал=.63, остаток=.001, t=.4, случайная=-.004, случ_в_плюсе=.4, доказан=ok, имя="шорты выкупились → вниз", сторона=-1, история="62 из 100")}, счета={"мозг": 100.4, "случайная": 99., "обратная": 98.}, сторона=dict(четвертей=5, верно=.6, ход5=.001), вопросы=[dict(t=T - 9e4, ситуация=6, ход=1, признак="поз5", порог=.01, вверх_если="больше", сила=2.8, имя="новые покупатели", четвертей=7, верно=.57, ход15=.001)], день=None, сбои={}, пульс=5), **k}
class Where(unittest.TestCase):
    def setUp(s): s.M, s.mm = load(); s.c = s.mm.app.test_client(); s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out); s.real = s.M.time.time; s.M.time.time = lambda: T + 30
    def tearDown(s): s.M.time.time = s.real
    def page(s, d): s.M.L["d"] = d; return s.c.get("/where?t=S").get_data(True)
    def test_page(s):
        t = s.page(data()); [s.assertIn(w, t) for w in ("Куда", "Обвал без продавцов", "не знаю", "От биржи до решения 0,2 с.", "12/200", ">58<", "наблюдаю", "После хода вверх", "«сторона»", "«поз5» больше обычного", "62 из 100")]; s.assertNotIn("<b>никто</b>", t)
        t = s.page(data(открытые=[deal()], закрытые=[deal(итог=-.05, почему="стоп", случайная=.01, если_бы_вышел=-.02)])); [s.assertIn(w, t) for w in ("AAA 🔻 вниз, наблюдаю", "Кто вынужден", "63 из 100", "1,25", "1,75", "Отменит: новые покупатели", "−5,0%")]; s.assertIn("Причина сломалась", s.page(data(открытые=[deal(сломалась=[T, 1.3, "пришли новые покупатели"], тейк=None)]))); s.assertEqual(s.c.get("/where").status_code, 403); s.assertEqual(s.c.get("/where/log").status_code, 403)
    def test_quiet_until_proven(s): s.M.step(T + 30, data(открытые=[deal()]), s.post); s.assertEqual(s.out, [])
    def test_speaks(s):
        s.M.step(T + 30, data(True, открытые=[deal()]), s.post); s.assertEqual(len(s.out), 1); [s.assertIn(w, s.out[0][0]) for w in ("бумага", "вниз", "Шанс 63", "Стоп", "Отменит")]; s.M.step(T + 70, data(True, открытые=[deal()]), s.post); s.assertEqual(len(s.out), 1); s.M.step(T + 99, data(True, закрытые=[deal(итог=.1, почему="срок")]), s.post); s.assertEqual(s.out[1][1], 1); s.assertIn("✅", s.out[1][0])
    def test_day_line(s):
        x = dict(день="2027-01-02", главная=["никого нет", 1, 31], видно=["новые покупатели", 1, .3, 20], сделок=4, верно=3, прав="шорты выкупились → вниз", обманулся=None, итог=.01, вопрос=None); s.M.L["день"] = "2027-01-01"; s.M.step(T + 30, data(день=x), s.post); s.assertEqual(len(s.out), 1); [s.assertIn(w, s.out[0][0]) for w in ("Бумага", "02.01", "никого нет", "вниз 70 из 100", "Стрелок 4, верных 3", "Был прав")]; s.assertNotIn("\n", s.out[0][0]); s.M.step(T + 70, data(день=x), s.post); s.assertEqual(len(s.out), 1)
    def test_old_and_empty(s): s.assertIn("молчит", s.page(data(t=T - 3600))); s.assertIn("не прочитана", s.page(None)); s.assertIn("Бурь нет", s.page(data(бури=[], ситуации=[], задержка=None, вопросы=[], сторона=None))); s.assertFalse(s.M.step(T + 5000, data(True, открытые=[deal()]), s.post)); s.assertEqual(s.out, [])
if __name__ == "__main__": unittest.main()
