"""Тесты xdecide: страница, слова, влияние приборов, Telegram не больше десяти в день, ответы на вход, защита ключом. Без сети."""
import os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XDECIDE_ON"] = "0"; T = 1798848300                                  # пятница → суббота, 02.01.2027 00:05 UTC
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("decide"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdecide"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in ("xdecide", "xsay")]
    try: import xdecide as M
    finally: [sys.modules.pop(k, None) for k in ("xdecide", "xsay")]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
def G(c="AAA", t=T, **k): return {"id": f"{c}-1-u", "c": c, "s": 1, "t": t, "px": 2., "m": .05, "стоп": 1.7, "сейчас": 2.2, "фанд": .001, "доля": .0667, "rk": {"сила": .9}, "почему": ["обновила <максимум> за 50 дней"], **k}
def Y(up=True, go=True, q=("AAA", "BBB")):
    K = [[T - 86400 * (90 - i), 1 + i / 90, 1.05 + i / 90, .95 + i / 90, 1.01 + i / 90] for i in range(90)]; b = None if not q else {"c": q[0], "px": 2., "стоп": 1.7, "s": .05, "доля": .0667, "почему": ["обновила <максимум> за 50 дней"], "график": K, "средняя": [1 + i / 100 for i in range(90)]}
    return {"t": T, "монет": 90, "вверх": len(q), "вниз": 1, "вошли": go, "биткоин": {"px": 110. if up else 90., "sma": 100., "рост": up}, "почему_нет": None if go else "биткоин ниже своей средней за 50 дней", "лучший": b, "очередь": [{"c": c, "балл": 1.2, "px": 2., "r30": .5} for c in q], "приборы": [{"k": "сила", "имя": "Сила", "вес": 1., "сказал": .9 if q else None, "без_него": q[1] if q else None, "изменил": bool(q)}, {"k": "толпа", "имя": "Толпа", "вес": 0., "сказал": .4 if q else None, "без_него": q[0] if q else None, "изменил": False}]}
def D(o=(), c=(), m=None, t=T, **k): A = {"$": 101., "сделок": len(c), "плюс": 0, "R": -1., "пик": 101., "просадка": -.02}; return {"t": t, "решение": 1809129600, "открытые": list(o), "закрытые": list(c), "тени": [1, 2], "тени_закрыты": [], "счета": {"решение": A, "случайная монета": A}, "стоит": {"решение": 101.5, "случайная монета": 99., "биткоин": 98.}, "утро": m or Y(), "вопросы": [], "сбои": {}, **k}
class Decide(unittest.TestCase):
    def setUp(s): s.M, s.mm = load(); s.M.ON = True; s.c = s.mm.app.test_client(); s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out)
    def get(s, u): return s.c.get(u + "?t=S").get_data(True)
    def test_locked(s): [s.assertEqual(s.c.get(u).status_code, 403) for u in ("/decide", "/decide/brief", "/decide/log")]
    def test_empty(s): s.assertIn("не прочитана", s.get("/decide")); s.assertFalse(s.M.step({}))
    def test_page(s):
        s.M.step(D([G()], [G("CCC", выход=1.7, итог=-.155, R=-1.03, конец=T, почему_вышли="цена дошла до отмены")], вопросы=[{"прибор": "сила", "верх": True, "монеты": ["CCC"], "ответ": "копим случаи", "n": 3, "R": -.5, "R0": .2}]), T, s.post); t = s.get("/decide")
        [s.assertIn(w, t) for w in ("AAA вверх", "Лучший график", "<svg", "отмена 1,7", "−15,0%", "&lt;максимум&gt;", "7% счёта", "да, без него была бы BBB", "нет голоса, слушаю тенью", "нет, вход разрешён", "101,50 $", "цена дошла до отмены", "Хуже ли, когда «сила» высоко", "01.05.2027", "×0,97", "копим случаи")]; s.assertNotIn("<максимум>", t); s.assertIn("AAA от 2", s.get("/decide/brief")); s.assertEqual(s.c.get("/decide/log?t=S").get_json()["запись"]["t"], T)
    def test_stand_aside(s): s.M.step(D(m=Y(False, False)), T, s.post); t = s.get("/decide"); [s.assertIn(w, t) for w in ("Стоим в стороне", "Первая в очереди AAA", "да, запретила вход", "не берём")]
    def test_no_candidates(s): s.M.step(D(m=Y(True, False, ())), T, s.post); s.assertIn("Стоим в стороне", s.get("/decide")); s.assertNotIn("<svg", s.get("/decide"))
    def test_entry_exit(s):
        s.M.L["w"] = True; s.M.step(D([G()]), T, s.post); s.M.step(D([G()]), T + 600, s.post); s.assertEqual(len(s.out), 1); s.assertIn("Решение дня: 🔺 AAA вверх", s.out[0][0]); s.assertIn("Бумага, гипотеза", s.out[0][0])
        e = G(выход=3., итог=.45, R=3., конец=T + 9 * 86400, почему_вышли="причина умерла: рост закончился"); [s.M.step(D([], [e], t=T + 9 * 86400 + k), T + 9 * 86400 + k, s.post) for k in (0, 600)]; x = [o for o in s.out if "вышли" in o[0]]; s.assertEqual(len(x), 1); s.assertEqual(x[0][1], 1); s.assertIn("+45,0%", x[0][0]); s.assertIn("9 дн", x[0][0])
    def test_weather_once(s): [s.M.step(D(m=Y(False, False)), T + k, s.post) for k in (0, 600)]; s.assertEqual(len(s.out), 1); s.assertIn("Стоим в стороне", s.out[0][0]); s.M.step(D(t=T + 86400), T + 86400, s.post); s.assertTrue(any("можно входить" in o[0] for o in s.out))
    def test_day_limit(s): s.M.step(D([G(f"C{i}") for i in range(15)]), T, s.post); s.assertEqual(len(s.out), 9)                       # десятое место — для итога
    def test_pupil_section(s):
        sys.modules["xpupil"] = types.SimpleNamespace(section=lambda now: "<h2>Ученик</h2>")
        try: s.M.step(D(), T, s.post); x = s.get("/decide"); s.assertLess(x.index("Ученик"), x.index("Кто как повлиял"))
        finally: sys.modules.pop("xpupil")
        s.M.L["n"] = {}; [s.assertTrue(s.M.say("а", None, T, s.post)) for _ in range(10)]; s.assertIsNone(s.M.say("а", None, T, s.post)); s.assertEqual(s.M.left(T), 0)
    def test_week(s): s.M.L["w"] = True; t = T + 86400 + 8 * 3600; [s.M.step(D(t=t + k), t + k, s.post) for k in (0, 600)]; s.assertEqual(len(s.out), 1); s.assertIn("итог недели", s.out[0][0])
    def test_old_entry_silent(s): s.M.L["w"] = True; s.M.step(D([G(t=T - 86400)]), T, s.post); s.assertEqual(s.out, [])
    def test_stale_silent(s): s.M.step(D([G()], t=T - 9000), T, s.post); s.assertEqual(s.out, []); s.assertIn("молчит", s.M.status(T))
if __name__ == "__main__": unittest.main()
