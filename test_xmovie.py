"""Тесты xmovie: карточка стрелки, шанс сейчас и минуту назад, что сдвинуло, кривая, недоказанная молчит, строка дня, доказанная говорит и отвечает, место внутри «Куда», старая и пустая запись, защита. Без сети."""
import os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.update(XDECIDE_ON="0", XWHERE_ON="0", XMOVIE_ON="0"); T = 1798848000
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("movie"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdecide"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xwhere", "xmovie")
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xmovie as M, xwhere as H
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, H, mm
def deal(**k): return {**dict(id="AAA-1", c="AAA", t=T - 90, t1=T - 29, d=-1, s=1, p=.61, минута=1, px=1.25, тейк=1.3125, стоп=1.1875, T=T + 14000, сейчас=1.26, худшее=-.01), **k}
def arrow(c="AAA", **k): return {**dict(id=c + "-1", c=c, t=T - 150, d=-1, ход=-.021, ситуация="новые продавцы", кто="новые продавцы", минута=2, идёт=True, s=0, шанс=.52, был=.535, сдвинуло=["премия к индексу", -.015], после=.004, путь=[.55, .535, .52], сделка=None), **k}
def data(ok=False, **k): return {**dict(t=T, начало=T - 9 * 86400, монет=106, фильмов=90, досмотрено=60, сутки=40, граница=.05, порог=.01, стрелки=[arrow("BBB")], открытые=[], закрытые=[], экзамен=dict(сделок=12, четвертей=12, суток=3, верно=.58, обещал=.6, остаток=.001, t=.4, случайная=-.004, доказан=ok), правило=dict(сделок=3, четвертей=3, суток=2, верно=.33, обещал=None, остаток=-.01, t=-1, случайная=None, доказан=False), счета={"стрелка": 100.4, "случайная": 99., "обратная": 98., "правило": 99.5}, кривая=[dict(m=0, четвертей=30, бурь=60, верно=.55, остаток=-.001), dict(m=10, четвертей=0, бурь=0, верно=None, остаток=None)], кривая_громких=[], честность=[[.57, .54, 22]], переворот=[0, None], память=dict(помнит="всё", ночей=2, фильмов=412, до=T, минут=9., счёт={"старое": -.02, "всё": -.031, "свежее громче": .004}), день=None, история=dict(текст="На истории монетка", кривая=[], громкие=[[0, 51.9, -.3, 9], [15, 51.9, -.31, 9]]), сбои={"поток оборвался": 1}, пульс=5), **k}
class Movie(unittest.TestCase):
    def setUp(s): s.M, s.H, s.mm = load(); s.c = s.mm.app.test_client(); s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out); s.real = s.M.time.time; s.M.time.time = lambda: T + 30
    def tearDown(s): s.M.time.time = s.real
    def page(s, d): s.M.L["d"] = d; return s.c.get("/where/arrow?t=S").get_data(True)
    def test_page(s):
        t = s.page(data()); [s.assertIn(w, t) for w in ("шанс около монетки", ">вверх 52<", ">вверх 54<", "премия к индексу (−1,5 к «вверх»)", "12/200", "Не доказана", ">51,9<", ">55<", "57 из 100", "история и всё живое", "живых бурь в учёбе: 412", "−0,031", "На истории монетка", "поток оборвался — 1", "UTC+8")]
        t = s.page(data(стрелки=[arrow(s=1, шанс=.61, был=.5, сделка=deal()), arrow("<b>X")], закрытые=[deal(итог=-.054, почему="стоп", случайная=.01, переворот=[T, 7, -.02])])); [s.assertIn(w, t) for w in ("AAA 🔺 вверх", "вверх 61 из 100", "50 на 50", "1,25", "1,3125", "1,1875", "Отменит: стрелка перевернётся", "<svg", "−5,4%", "−2,0%")]; s.assertNotIn("<b>X", t); s.assertIn("перевернулась на минуте 7", s.page(data(стрелки=[arrow(сделка=deal(переворот=[T, 7, -.02]))])))
        s.assertEqual(s.c.get("/where/arrow").status_code, 403); s.assertEqual(s.c.get("/where/arrow/log").status_code, 403)
    def test_inside_where(s):
        s.M.L["d"] = data(); s.M.ON = True; sys.modules["xmovie"] = s.M
        try: t = s.c.get("/where?t=S").get_data(True)
        finally: sys.modules.pop("xmovie")
        s.assertIn("🧭 Куда", t); s.assertIn("🎬 Стрелка", t); s.assertIn("/where/arrow?t=S", t)
    def test_quiet_until_proven(s): s.M.step(T + 30, data(открытые=[deal()], закрытые=[deal(id="Q", итог=.01, почему="тейк")]), s.post); s.assertEqual(s.out, [])
    def test_speaks(s):
        s.M.step(T + 30, data(True, открытые=[deal()]), s.post); s.assertEqual(len(s.out), 1); [s.assertIn(w, s.out[0][0]) for w in ("Бумага", "AAA 🔺 вверх", "Шанс 61", "Стоп", "UTC+8", "Отменит")]; s.assertNotIn("Проверено", s.out[0][0]); s.M.step(T + 70, data(True, открытые=[deal()]), s.post); s.assertEqual(len(s.out), 1); s.M.step(T + 99, data(True, закрытые=[deal(итог=.046, почему="тейк")]), s.post); s.assertEqual(s.out[1][1], 1); s.assertIn("✅ Бумага", s.out[1][0])
    def test_day_line(s):
        x = dict(день="2027-01-02", фильмов=640, сделок=4, верно=3, итог=.0031, минута=[10, .58, 41], помнит="старое", ночей=1); s.M.step(T + 30, data(день=x), s.post); s.assertEqual(len(s.out), 1); [s.assertIn(w, s.out[0][0]) for w in ("Бумага", "02.01", "640", "Сделок 4, верных 3", "+0,31%", "минута 10: верно 58")]; s.assertNotIn("\n", s.out[0][0]); s.M.step(T + 70, data(день=x), s.post); s.assertEqual(len(s.out), 1)
    def test_old_and_empty(s): s.assertIn("молчит", s.page(data(t=T - 3600))); s.assertIn("не прочитана", s.page(None)); s.assertIn("слушает первые полчаса", s.page(data(стрелки=[], досмотрено=0, кривая=[], история=None, честность=[], сбои={"рано: ещё не слышал получаса": 3}))); s.assertFalse(s.M.step(T + 5000, data(True, открытые=[deal()]), s.post)); s.assertEqual(s.out, [])
if __name__ == "__main__": unittest.main()
