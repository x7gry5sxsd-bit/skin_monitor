"""Тесты xfast: вход на взлёте «Ученика», шесть вариантов, тейк и стоп по минутам, обе в одной минуте, разрыв, сутки, повтор только на новом взлёте, молчание сервера, лучший и худший момент и их восстановление, сообщения главного варианта, страница. Без сети."""
import os, random, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.update(XDECIDE_ON="0", XPUPIL_ON="0", XFAST_ON="0"); T = 1798848000
import test_xpupil as P
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("fast"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xfast"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xpupil", "xfast")
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xfast as M
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
class Fast(unittest.TestCase):
    def setUp(s):
        s.M, s.mm = load(); s.U = s.M.U; s.c = s.mm.app.test_client(); s.out = []; s.k = P.candles(); s.U.L["sym"] = {"AAAUSDT": "AAA", "BTCUSDT": "BTC", "ETHUSDT": "ETH", **{f"C{i}USDT": f"C{i}" for i in range(50)}}; s.U.L["sym_t"] = T + 9e6; s.K = {}; s.bars = lambda c, a, b: [x for x in s.K.get(c, []) if a <= x[0] <= b]
        def get(u, **p):
            if "klines" in u and p["interval"] == "4h": r = random.Random(p["symbol"]); q = 1.; return [[0, 0, 0, 0, str(q * 2.718 ** r.gauss(0, .02))] for _ in range(181)]
            if "klines" in u: return s.k
            raise AssertionError(u)
        s.U.get = get
    def post(s, t, r=None): s.out.append((t, r)); return len(s.out)
    def G(s, x=1.): return {k: (1. * (x if k == "AAA" else 1),) * 2 + (1e7,) for k in s.U.L["sym"].values()}
    def ring(s, q, jump=1.25): s.U.L["ring"] = [(q - i * 900, {k: 1. * (jump if k == "AAAUSDT" and i == 0 else 1) for k in s.U.L["sym"]}) for i in range(17)]; s.U.L["t"] = q + 9
    def step(s, t, x=1.): return s.M.step(t, s.G(x), s.post, lambda *a: .0005, s.bars)
    def names(s): return "".join(g["в"] for g in s.M.opened())
    def one(s, v): return next(g for g in s.M.L["log"] if g["в"] == v)
    def open_(s): s.ring(T); s.step(T + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 1); s.step(T + 904, 1.25); s.assertEqual(s.names(), "АБВГДЕ"); s.out.clear()
    def minute(s, t, o, h, l, c): s.K.setdefault("AAA", []).append((t, 1.25 * o, 1.25 * h, 1.25 * l, 1.25 * c))
    def test_variants(s): s.assertEqual(s.M.VAR, {"А": (.03, .05), "Б": (.03, .10), "В": (.05, .10), "Г": (.20, .40), "Д": (.08, .30), "Е": (.12, .30)}); s.assertEqual(s.M.MAIN, "Е")
    def test_messages(s):
        """скоро вход → вход → итог, одной веткой, только вариант Е"""
        s.ring(T); s.step(T + 12, 1.25); a, r = s.out[0]; [s.assertIn(w, a) for w in ("👀 AAA: в 08:15 вход ВНИЗ", "Бумага", "взлетела на 24%", "не покупают: покупок 48 из 100 $", "UTC+8")]; s.assertIsNone(r); s.step(T + 70, 1.25); s.assertEqual(len(s.out), 1)
        s.step(T + 904, 1.25); a, r = s.out[1]; s.assertEqual(r, 1); [s.assertIn(w, a) for w in ("🔻 AAA ВНИЗ", "Бумага, вариант Е", "Вход: 1,25", "Тейк: 1,1 (−12%)", "Стоп: 1,625 (+30%)", "Не позже: 03.01, 08:15 (UTC+8)", "Доля: 5% счёта", "Опоздал: ниже 1,2375 уже не догонять")]; s.assertEqual(len(s.out), 2)
        s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1.04, .94, .95); s.step(T + 1024, 1.2); s.assertEqual(s.names(), "ГДЕ"); s.assertEqual(len(s.out), 2)                                  # А, Б, В закрылись молча
        s.minute(T + 1020, .95, .96, .87, .88); s.step(T + 1084, 1.1); s.assertEqual(len(s.out), 3); a, r = s.out[2]; s.assertEqual(r, 2); [s.assertIn(w, a) for w in ("✅ AAA: взяли 11,7%", "Бумага, вариант Е", "Вышли по 1,1 в 08:17 (UTC+8): тейк", "Лучший момент: +12,0% в 08:17", "Счёт: 100,58 $ из 100 $")]
        s.ring(T + 1800); s.k = P.candles(end=T + 1800); s.step(T + 1815, 1.25); s.assertEqual(len(s.out), 3); s.assertTrue(all("Проверено" not in a for a, _ in s.out))
    def test_loss_message(s): s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1.31, 1, 1.3); s.step(T + 1024, 1.6); a = s.out[0][0]; [s.assertIn(w, a) for w in ("❌ AAA: потеряли 30,3%", "стоп", "Бумага", "Лучший момент: не было")]; s.assertEqual(s.names(), "Г")
    def test_cancel(s):
        s.ring(T); s.step(T + 12, 1.25); s.step(T + 1600, 1.25); s.assertEqual(s.M.L["log"], []); s.assertEqual(s.out[1][1], 1); [s.assertIn(w, s.out[1][0]) for w in ("вход отменён", "Бумага", "опоздал")]; s.step(T + 1700, 1.25); s.assertEqual(len(s.out), 2)
        s.out.clear(); q = T + 3600; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(len(s.out), 1); g = s.G(1.25); g.pop("AAA"); s.M.step(q + 904, g, s.post, lambda *a: 0., s.bars); s.assertIn("нет цены", s.out[1][0]); s.assertEqual(s.M.L["log"], [])
    def test_no_promise_while_main_open(s):
        """Е ещё открыт — ни «скоро вход», ни второго входа от него; остальные живут своей жизнью на странице"""
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1, .94, 1); s.step(T + 1024, 1.25); q = T + 5400; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 1); s.step(q + 904, 1.25); s.assertEqual(s.out, []); s.assertEqual(sorted(s.names()), sorted("ГДЕАБВ"))
    def test_take_and_account(s):
        s.open_(); s.minute(T + 900, 1, 1, .96, .97); s.step(T + 964, 1.2); s.assertEqual(s.names(), "АБВГДЕ")                         # минута входа: тейк не засчитан
        s.minute(T + 960, .97, .98, .965, .97); s.step(T + 1024, 1.2); s.assertEqual(s.names(), "ВГДЕ"); f = s.M.done("А")[0]["факт"]; s.assertAlmostEqual(f["итог"], .03 - .004 + .0005); s.assertEqual(f["t"], T + 1020); s.assertAlmostEqual(s.M.money("А"), 100 * (1 + .05 * .0265), 4); s.assertEqual(s.out, [])
    def test_both_is_stop_and_gap(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1.06, .96, 1); s.step(T + 1024); s.assertEqual(s.M.done("А")[0]["факт"]["почему"], "стоп"); s.assertEqual(s.M.done("Б")[0]["факт"]["почему"], "тейк")
        s.minute(T + 1020, 1.2, 1.25, 1.1, 1.2); s.step(T + 1084); f = s.M.done("В")[0]["факт"]; s.assertAlmostEqual(f["итог"], -.2 - .004 + .0005)                                       # открылась выше стопа — по открытию
    def test_moments(s):
        """насколько была за нас и против нас и когда; выход обрезает"""
        s.open_(); s.minute(T + 900, 1, 1.02, .98, 1.01); s.minute(T + 960, 1, 1.04, .99, 1); s.minute(T + 1020, 1, 1.01, .95, .96); s.minute(T + 1080, 1, 1.06, .9, 1); s.step(T + 1144, 1.2); a, e = s.one("А"), s.one("Е"); s.assertEqual((a["верх"], a["низ"]), ([.03, T + 1020], [-.04, T + 960])); s.assertEqual((e["верх"], e["низ"]), ([.1, T + 1080], [-.06, T + 1080]))
        s.assertEqual(s.one("В")["факт"]["почему"], "тейк"); t = s.c.get("/fast?t=S").get_data(True); [s.assertIn(w, t) for w in ("+10,0% в 02.01 08:18", "−6,0% в 02.01 08:18", "Закрытые", "+3,0% в 02.01 08:17")]
    def test_moments_restored(s):
        """сделки, открытые и закрытые до правки: моменты восстановлены от входа, итоги и счёт прежние"""
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1.03, .96, .99); s.minute(T + 1020, .99, 1, .98, .99); s.step(T + 1084, 1.2); b = {g["в"]: (g["верх"], g["низ"]) for g in s.M.L["log"]}; m = s.M.money("А"); d = s.one("Е")["до"]
        for g in s.M.L["log"]: [g.pop(k, None) for k in ("верх", "низ", "мдо")]
        for i in range(4): s.step(T + 1144 + 60 * i, 1.2)
        s.assertEqual({g["в"]: (g["верх"], g["низ"]) for g in s.M.L["log"]}, b); s.assertEqual((s.M.money("А"), s.names(), s.one("Е")["до"]), (m, "ВГДЕ", d)); s.assertEqual(b["Е"], ([.04, T + 960], [-.03, T + 960]))
    def test_silence(s):
        """сервер молчал час — итог тот же, что по минутам"""
        s.open_(); [s.minute(T + 900 + 60 * i, 1, 1.01, .99 - .0005 * i, 1) for i in range(60)]; s.step(T + 4504, 1.); s.assertEqual(s.M.done("А")[0]["факт"]["t"], T + 900 + 60 * 42); s.assertEqual(s.one("В")["до"], T + 4500)
    def test_day_end(s):
        s.open_(); g = s.one("Е"); [s.minute(T + 900 + 60 * i, 1, 1.01, .99, 1) for i in range(1441)]; s.step(g["T"] + 65, 1.24); s.assertEqual(s.names(), ""); s.assertEqual(g["факт"]["почему"], "сутки прошли"); s.assertAlmostEqual(g["факт"]["итог"], 1 - 1.24 / 1.25 - .004 + .0005, 4); s.assertTrue(any("сутки прошли" in a for a, _ in s.out))
    def test_again_only_on_new_rise(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, .97, .98, .7, .97); s.step(T + 1024, 1.25); s.assertEqual(s.names(), "")
        q = T + 1800; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(s.M.L["ждут"], []); q = T + 4500; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 0)     # час взлёта начался раньше закрытия
        q = T + 5400; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 1)
    def test_bought_is_skipped(s): s.k = P.candles(buy=.55); s.ring(T); s.step(T + 12, 1.25); s.assertEqual(s.M.L["ждут"], []); s.assertEqual(s.out, [])
    def test_daily(s):
        """одна строка по всем вариантам в полночь владельца"""
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1, .9, 1); s.step(T + 1024); s.assertEqual(s.out, []); m = T + 86400 - 28800; s.step(m + 5); s.assertEqual(len(s.out), 1); a = s.out[0][0]; [s.assertIn(w, a) for w in ("📒 Бумага, итог дня 02.01", "А +0,13% (1)", "В +0,23% (1)", "Г +0,00% (0)", "Е +0,00% (0)")]; s.assertNotIn("\n", a); s.step(m + 70); s.assertEqual(len(s.out), 1)
    def test_funding_waits(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1, .7, 1); s.M.step(T + 1024, s.G(), s.post, lambda *a: None, s.bars); s.assertEqual(s.names(), "АБВГДЕ"); s.step(T + 1084); s.assertEqual(s.names(), "")
    def test_page(s):
        t = s.c.get("/fast?t=S").get_data(True); s.assertIn("Открытых нет", t); s.open_(); s.step(T + 964, 1.2); t = s.c.get("/fast?t=S").get_data(True); [s.assertIn(w, t) for w in ("А: 3% и 5%", "Д: 8% и 30%", "Е: 12% и 30%", "судит только живой счёт", "Ученик: сутки", "AAA, Б", "1,2125", "Бумага", "Лучший момент")]; s.assertLess(t.index("AAA, Е"), t.index("AAA, А")); s.assertEqual(s.c.get("/fast").status_code, 403); s.assertEqual(s.c.get("/fast/log").status_code, 403)
    def test_telegram_failure_repeats(s): s.M.step((s.ring(T), T + 12)[1], s.G(1.25), lambda t, r=None: None, lambda *a: 0., s.bars); s.step(T + 70, 1.25); s.assertEqual(len(s.out), 1); s.M.step(T + 904, s.G(1.25), lambda t, r=None: None, lambda *a: 0., s.bars); s.step(T + 970, 1.25); s.assertEqual(len(s.out), 2); s.assertEqual(s.out[1][1], 1)
    def test_bold_first_line(s):
        """первая строка крупно, строка дня обычная; слова «Проверено» в пометках нет"""
        A = []; s.mm.tg_send = lambda t, **k: A.append(k) or (True, 5, None); s.assertEqual(s.M.xsay.post("🔻 US ВНИЗ\nБумага", "xfast", bold=True), 5); s.M.xsay.post("x", "xfast"); s.assertEqual(A[0]["bold"], 10); s.assertNotIn("bold", A[1]); s.assertNotIn("Проверено", s.M.xsay.OK)
    def test_covers(s): s.assertFalse(s.M.covers("AAA", T)); s.ring(T); s.step(T + 12, 1.25); s.M.ON = True; s.assertTrue(s.M.covers("AAA", T + 20)); s.step(T + 904, 1.25); s.assertTrue(s.M.covers("AAA", T + 950)); s.assertFalse(s.M.covers("BTC", T + 950))
if __name__ == "__main__": unittest.main()
