"""Тесты xfast: вход на взлёте «Ученика», тейк и стоп по минутам, обе в одной минуте, разрыв, сутки, повтор только на новом взлёте, молчание сервера, сообщения, страница. Без сети."""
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
        s.M, s.mm = load(); s.g4 = s.M.VAR.pop("Г"); s.U = s.M.U; s.c = s.mm.app.test_client(); s.out = []; s.k = P.candles(); s.U.L["sym"] = {"AAAUSDT": "AAA", "BTCUSDT": "BTC", "ETHUSDT": "ETH", **{f"C{i}USDT": f"C{i}" for i in range(50)}}; s.U.L["sym_t"] = T + 9e6; s.K = {}; s.bars = lambda c, a, b: [x for x in s.K.get(c, []) if a <= x[0] <= b]
        def get(u, **p):
            if "klines" in u and p["interval"] == "4h": r = random.Random(p["symbol"]); q = 1.; return [[0, 0, 0, 0, str(q * 2.718 ** r.gauss(0, .02))] for _ in range(181)]
            if "klines" in u: return s.k
            raise AssertionError(u)
        s.U.get = get
    def post(s, t, r=None): s.out.append((t, r)); return len(s.out)
    def G(s, x=1.): return {k: (1. * (x if k == "AAA" else 1),) * 2 + (1e7,) for k in s.U.L["sym"].values()}
    def ring(s, q, jump=1.25): s.U.L["ring"] = [(q - i * 900, {k: 1. * (jump if k == "AAAUSDT" and i == 0 else 1) for k in s.U.L["sym"]}) for i in range(17)]; s.U.L["t"] = q + 9
    def step(s, t, x=1.): return s.M.step(t, s.G(x), s.post, lambda *a: .0005, s.bars)
    def open_(s): s.ring(T); s.step(T + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 1); s.step(T + 904, 1.25); s.assertEqual([g["в"] for g in s.M.opened()], ["А", "Б", "В"])
    def minute(s, t, o, h, l, c): s.K.setdefault("AAA", []).append((t, 1.25 * o, 1.25 * h, 1.25 * l, 1.25 * c))
    def test_entry(s):
        s.open_(); t = s.out[0][0]; [s.assertIn(w, t) for w in ("AAA вниз", "Бумага", "Вход: 1,25", "А: тейк 1,2125 (−3%), стоп 1,3125 (+5%)", "В: тейк 1,1875 (−5%), стоп 1,375 (+10%)")]; s.assertEqual(len(s.out), 1); s.step(T + 920, 1.25); s.assertEqual(len(s.out), 1)
        s.ring(T + 900); s.k = P.candles(end=T + 900); s.step(T + 915, 1.25); s.assertEqual(s.M.L["ждут"], [])                         # вторая сделка на том же взлёте не нужна
    def test_take_and_account(s):
        s.open_(); s.minute(T + 900, 1, 1, .96, .97); s.step(T + 964, 1.2); s.assertEqual(len(s.M.opened()), 3)                         # минута входа: тейк не засчитан
        s.minute(T + 960, .97, .98, .965, .97); s.step(T + 1024, 1.2); s.assertEqual([g["в"] for g in s.M.opened()], ["В"]); f = s.M.done("А")[0]["факт"]; s.assertAlmostEqual(f["итог"], .03 - .004 + .0005); s.assertEqual(f["t"], T + 1020); s.assertAlmostEqual(s.M.money("А"), 100 * (1 + .05 * .0265), 4)
        s.assertEqual(len(s.out), 3); s.assertEqual(s.out[1][1], 1); [s.assertIn(w, s.out[1][0]) for w in ("✅", "Бумага", "вариант А", "тейк", "Взяли +2,6%", "Счёт А: 100,13 $")]
    def test_both_is_stop_and_gap(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1.06, .96, 1); s.step(T + 1024); s.assertEqual(s.M.done("А")[0]["факт"]["почему"], "стоп"); s.assertEqual(s.M.done("Б")[0]["факт"]["почему"], "тейк")
        s.minute(T + 1020, 1.2, 1.3, 1.1, 1.2); s.step(T + 1084); f = s.M.done("В")[0]["факт"]; s.assertAlmostEqual(f["итог"], -.2 - .004 + .0005); s.assertIn("❌", s.out[-1][0]); s.assertIn("Потеряли", s.out[-1][0])            # открылась выше стопа — по открытию
    def test_silence(s):
        """сервер молчал час — итог тот же, что по минутам"""
        s.open_(); [s.minute(T + 900 + 60 * i, 1, 1.01, .99 - .0005 * i, 1) for i in range(60)]; s.step(T + 4504, 1.); a = s.M.done("А")[0]["факт"]["t"]; s.assertEqual(a, T + 900 + 60 * 42); s.assertEqual(s.M.opened("В")[0]["до"], T + 4500)
    def test_day_end(s):
        s.open_(); g = s.M.opened("А")[0]; [s.minute(T + 900 + 60 * i, 1, 1.01, .99, 1) for i in range(1441)]; s.step(g["T"] + 65, 1.24); s.assertEqual(len(s.M.opened()), 0); s.assertEqual(g["факт"]["почему"], "сутки прошли"); s.assertAlmostEqual(g["факт"]["итог"], 1 - 1.24 / 1.25 - .004 + .0005, 4)
    def test_again_only_on_new_rise(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, .97, .98, .9, .97); s.step(T + 1024, 1.25); s.assertEqual(s.M.opened(), [])
        q = T + 1800; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(s.M.L["ждут"], []); q = T + 4500; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 0)     # час взлёта начался раньше закрытия
        q = T + 5400; s.ring(q); s.k = P.candles(end=q); s.step(q + 12, 1.25); s.assertEqual(len(s.M.L["ждут"]), 1)
    def test_bought_is_skipped(s): s.k = P.candles(buy=.55); s.ring(T); s.step(T + 12, 1.25); s.assertEqual(s.M.L["ждут"], [])
    def test_late_entry(s): s.ring(T); s.step(T + 12, 1.25); s.step(T + 1600, 1.25); s.assertEqual(s.M.L["log"], [])
    def test_daily(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1, .9, 1); s.step(T + 1024); n = len(s.out); m = T + 86400 - 10800; s.step(m + 5); s.assertEqual(len(s.out), n + 1); [s.assertIn(w, s.out[-1][0]) for w in ("Бумага", "02.01", "сделок 3, в плюсе 3", "А +0,13%")]; s.step(m + 70); s.assertEqual(len(s.out), n + 1)
    def test_funding_waits(s):
        s.open_(); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1, .9, 1); s.M.step(T + 1024, s.G(), s.post, lambda *a: None, s.bars); s.assertEqual(len(s.M.opened()), 3); s.step(T + 1084); s.assertEqual(len(s.M.opened()), 0)
    def test_fourth(s):
        """Г: тейк 20, стоп 40 — живёт там, где остальных выбило"""
        s.assertEqual(s.g4, (.20, .40)); s.M.VAR["Г"] = s.g4; s.ring(T); s.step(T + 12, 1.25); s.step(T + 904, 1.25); self_ = s.out[0][0]; s.assertIn("Г: тейк 1 (−20%), стоп 1,75 (+40%)", self_); s.minute(T + 900, 1, 1, 1, 1); s.minute(T + 960, 1, 1.15, .9, 1); s.step(T + 1024, 1.2); s.assertEqual([g["в"] for g in s.M.opened()], ["Г"]); s.minute(T + 1020, 1, 1, .79, .8); s.step(T + 1084, 1.); s.assertAlmostEqual(s.M.done("Г")[0]["факт"]["итог"], .2 - .004 + .0005); s.assertIn("Г: 20% и 40%", s.c.get("/fast?t=S").get_data(True))
    def test_page(s):
        t = s.c.get("/fast?t=S").get_data(True); s.assertIn("Открытых нет", t); s.open_(); s.step(T + 964, 1.2); t = s.c.get("/fast?t=S").get_data(True); [s.assertIn(w, t) for w in ("А: 3% и 5%", "Ученик: сутки", "AAA, Б", "1,2125", "Бумага")]; s.assertEqual(s.c.get("/fast").status_code, 403); s.assertEqual(s.c.get("/fast/log").status_code, 403)
    def test_telegram_failure_repeats(s): s.ring(T); s.step(T + 12, 1.25); s.M.step(T + 904, s.G(1.25), lambda t, r=None: None, lambda *a: 0., s.bars); s.step(T + 970, 1.25); s.assertEqual(len(s.out), 1)
if __name__ == "__main__": unittest.main()
