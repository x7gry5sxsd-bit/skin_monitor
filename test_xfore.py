"""Тесты xfore 2.0 и xsay: единый формат, допуск, одно сообщение на прогноз, ответ с итогом, итог дня, страницы. Без сети."""
import json, os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XFORE_ON"] = "0"; T = 1798700400
BAD = ("пауза", "ошибк", "вручную", "не сработал", "закрыл сам", "⛔")
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("fore"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xfore"}; mm.sent = []; mm.tg_send = lambda t, tries=2, reply=None, quiet=False: (mm.sent.append((t, reply, quiet)), (True, len(mm.sent) + 100, None))[1]; xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: [] if fetch else xp.db.append(a)
    names = ("mm_scanner", "xpaper", "xsay", "xfore"); old = {k: sys.modules.pop(k, None) for k in names}; sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
    try: import xfore as M
    finally: [sys.modules.pop(k, None) for k in names]; [sys.modules.__setitem__(k, v) for k, v in old.items() if v is not None]
    return M, mm, xp
g = lambda **k: dict({"г": "сторона", "id": "с1", "c": "MAGMA", "t": T - 10, "h": 15, "до": T + 890, "s": -1, "p": .57, "обычно": .5, "px": 5.006, "lo": 4.92, "hi": 4.97, "отмена": 5.06, "слабый": 0, "статус": "гипотеза", "таких": 58, "сбылось": 33, "тг": 1, "почему": "похожие монеты ушли вниз, эта ещё нет"}, **k)
st = lambda **k: g(**{**dict(г="буря", id="б1", c="MINA", s=0, h=5, до=T + 290, p=.71, обычно=.43, ход_жду=.019, lo=.04678, hi=.0486, px=.047655, отмена=None, статус="проверено", почему="торгуют в 15 раз больше обычного"), **k})
def D(now=(), done=(), **k): return dict({"t": T, "монет": 120, "написано": 9, "сейчас": list(now), "итоги": list(done), "таблица": [{"голос": "буря", "мин": 5, "вид": "ясный", "n": 40, "движений": 6, "дней": 1, "обещала": .7, "сбылось": .68, "обычно": .43, "тг": True, "почему": "история", "t": 2.0}], "приборы": [{"прибор": "стакан", "мин": 1, "n": 62, "движений": 1, "верно": .55, "ход": .0003, "t": None}], "дни": {"2026-12-31": {"буря|5|ясный": [40, 27, 28.0, 6], "сторона|1|слабый": [9, 3, 4.6, 2]}}}, **k)
class Fore(unittest.TestCase):
    def setUp(self): self.M, self.mm, self.xp = load(); self.M.ON = True
    def test_format(self):
        self.assertEqual(self.M.words(g()), "🔻 MAGMA вниз, 15 минут (до 10:14 Мск)\nЦена сейчас: 5,006\nЖду: 4,92–4,97\nВероятность: 57% (таких было 58, сбылось 33)\nПочему: похожие монеты ушли вниз, эта ещё нет\nОтменю: если выше 5,06\n🟡 Гипотеза")
        t = self.M.words(st(таких=0)); [self.assertIn(w, t) for w in ("🌊 MINA качнёт, 5 минут", "уйдёт на 1,9% или дальше, до 0,04678 или 0,0486", "таких ещё не было", "🟢 Прошёл свой экзамен. Обычно так бывает в 43% случаев")]; [self.assertNotIn(w, t.lower()) for w in BAD]
    def test_calm(self):
        q = st(г="затишье", id="з1", h=15, до=T + 890, ход_жду=.012, p=.82, обычно=.542); t = self.M.words(q); [self.assertIn(w, t) for w in ("🌙 MINA утихнет, 15 минут", "останется между 0,04678 и 0,0486, это ±1,2%", "Обычно так бывает в 54% случаев")]; self.assertIn("✅ Сбылось. MINA: было 0,047655, стало 0,0478. За 15 минут дальше ±1,2% не ушла", self.M.verdict(dict(q, верно=1, конец=.0478, ход=.003, сверено=T + 890))); self.assertIn("буря не кончилась", self.M.verdict(dict(q, верно=0, куда=-1, конец=.0467, ход=-.02, сверено=T + 90)))
    def test_price_words(self):
        n = self.M.xsay.num; self.assertEqual([n(x) for x in (0.000001976, 5.006, 96321.5, .04, None, 100)], ["0,000001976", "5,006", "96322", "0,04", "—", "100"]); self.assertIn("до 10:00:50", self.M.words(g(h=1)))
    def test_one_message_then_answer(self):
        M, mm = self.M, self.mm; M.step(T, D([st(), g(тг=0), st(id="б2", t=T - 400), g(id="с9", h=1, t=T - 50)])); M.step(T + 5, D([st()])); self.assertEqual(len(mm.sent), 1); self.assertIsNone(mm.sent[0][1])
        w = st(верно=1, куда=1, сверено=T + 110, конец=.0487, ход=.0219); M.step(T + 120, D(done=[w], t=T + 120)); M.step(T + 130, D(done=[w], t=T + 130)); self.assertEqual(len(mm.sent), 2); t, r, q = mm.sent[1]; self.assertEqual((r, q), (101, True)); [self.assertIn(x, t) for x in ("✅ Сбылось. MINA: было 0,047655, дошла до 0,0486, это +2,0%", "вверх", "за 2 мин")]
    def test_miss_and_lost(self):
        M, mm = self.M, self.mm; M.step(T, D([g(), st()])); M.step(T + 900, D(done=[g(верно=0, конец=5.03, ход=.0048, сверено=T + 890)], t=T + 900)); self.assertIn("❌ Промах. MAGMA: было 5,006, стало 5,03, ход +0,48% за 15 минут", mm.sent[2][0]); M.step(T + 3000, D(t=T + 3000)); self.assertIn("не сверила", mm.sent[3][0]); self.assertEqual(mm.sent[3][1], [x["id"] for x in M.L["sent"].values() if x["г"] == "буря"][0]); self.assertIn("До 1,9% не дошла", M.verdict(st(верно=0, конец=.0477, ход=.001, сверено=T + 290)))
    def test_flat_price_is_not_a_break(self): self.assertIn("цена не сдвинулась", self.M.verdict(g(верно=None, конец=5.006, ход=0.0, сверено=T))); self.assertIn("за 1 минуту.", self.M.verdict(g(h=1, верно=1, конец=5.0, ход=-.001, сверено=T)))
    def test_not_allowed_is_silent(self): self.mm.TG_ALLOW.clear(); self.M.step(T, D([st()])); self.assertEqual(self.mm.sent, [])
    def test_old_record_is_silent(self): self.M.step(T + 4000, D([st(t=T + 3990)])); self.assertEqual(self.mm.sent, [])
    def test_day(self):
        M, mm = self.M, self.mm; n = T + 11 * 3600; M.L["sent"] = {"a": {"id": 5, "t": T, "до": T, "г": "буря", "h": 5, "p": .7, "итог": 1}, "b": {"id": 6, "t": T, "до": T, "г": "буря", "h": 5, "p": .7, "итог": 0}}; M.step(n, D(t=n)); M.step(n + 60, D(t=n)); self.assertEqual(len(mm.sent), 1); t = mm.sent[0][0]; [self.assertIn(w, t) for w in ("ИТОГ ДНЯ, 31.12", "прогнозов 2, обещала 1, сбылось 1", "Буря, 5 мин: 40 прогнозов в 6 движениях рынка, обещала 70%, сбылось 68%")]; self.assertNotIn("Сторона", t)
    def test_pages(self):
        c = self.mm.app.test_client(); self.assertEqual(c.get("/fore").status_code, 403); self.assertEqual(c.get("/fore?t=S").status_code, 200); self.M.time = types.SimpleNamespace(time=lambda: T); self.M.step(T, D([st(), g(c="<b>X"), g(id="с3", слабый=1, c="WEAK")], [st(верно=1, куда=1, сверено=T, конец=.0487, ход=.02)]))
        self.M.L["old"] = {"сейчас": [{"id": "1", "c": "LONG", "t": T - 60, "h": 60, "вверх": 0, "p": .64, "px": 1.0, "lo": .97, "hi": .99, "отмена": 1.02, "слабый": 0, "почему": "рынок"}, {"id": "2", "c": "TCH", "t": T - 60, "h": 60, "вверх": 1, "p": .6, "обычно": .24, "уровень": 1.03, "px": 1.0, "lo": .97, "hi": .99, "отмена": None, "вид": "касание", "слабый": 0, "почему": "рынок"}], "таблица": [{"мин": 60, "n": 900, "обещал": .55, "верно": .54}]}
        self.M.L["d"].update(ветер={"дует": [{"имя": "Nasdaq", "код": "QQQ", "минута": .0004, "десять": -.0021}], "ждут вверх": [], "ждут вниз": ["ZIL"]}, планка=.04, сегодня_в_тг=3); t = c.get("/fore?t=S").get_data(True); [self.assertIn(w, t) for w in ("⬇️ Nasdaq", "−0,21%", "Ветер вниз, до них ещё не дошёл:</b> ZIL", "бури от 4,0%", "Сегодня отправлено 3", "MINA", "Обещала и сбылось", "Какой прибор смотрит", "WEAK", "✅ сбылось", "LONG", "TCH", "держит слово")]; self.assertNotIn("<b>X", t); self.assertIn("MINA", c.get("/fore/brief?t=S").get_data(True)); self.assertTrue(json.loads(c.get("/fore/log?t=S").get_data(True))["запись"])
    def test_fresh_uses_git_then_raw(self):
        X = self.M.xsay; h = "a" * 40; U = []
        def get(u, params=None, timeout=0): U.append(u); return types.SimpleNamespace(status_code=200, text=f"003f{h} refs/heads/claude/now-state\n", json=lambda: {"t": 1})
        X.S = types.SimpleNamespace(get=get); self.assertEqual(X.fresh("claude/now-state", "now.json"), (h, {"t": 1})); self.assertIn(h, U[1]); self.assertEqual(X.fresh("claude/now-state", "now.json", h), (h, None))
    def test_keeps_messages_between_deploys(self): self.M.L["loaded"] = 1; self.M.step(T, D([st()])); self.M.save(); self.assertIn("б1", self.xp.db[-1][1])
if __name__ == "__main__": unittest.main()
