"""Тесты xpupil: признаки как в проверке, правило, вход через четверть часа, сверка через сутки, счёт и доверие, связи, общий предел Telegram, страница. Без сети."""
import math, os, random, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XDECIDE_ON"] = "0"; os.environ["XPUPIL_ON"] = "0"; T = 1798848000                    # 02.01.2027 00:00 UTC
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("pupil"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdecide"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; W = ("xdecide", "xsay", "xpupil")
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in W]
    try: import xpupil as M
    finally: [sys.modules.pop(k, None) for k in W]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
def candles(jump=.25, buy=.48, n=700, end=T, tf=900):
    r = random.Random(1); p = 1.; o = []
    for i in range(n):
        p *= math.exp(r.gauss(0, .001)) * ((1 + jump) ** .25 if i >= n - 4 else 1); v = 1e5; o.append([(end - (n - i) * tf) * 1000, p, p, p, str(p), 1, 0, str(v), 1, 1, str(v * (buy if i >= n - 4 else .5))])
    return o
def G_(k): return {"sy": "AAAUSDT", "вид": k, "мир": 2, "gate": True, "след": {"rsi": 80., "полоса": 1.2, "сутки": .2, "покупки": .48}, "час": .1, "z": 6., "px": 1.25}
class Pupil(unittest.TestCase):
    def setUp(s):
        s.M, s.mm = load(); M = s.M; s.c = s.mm.app.test_client(); s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out); M.L["sym"] = {"AAAUSDT": "AAA", "BTCUSDT": "BTC", "ETHUSDT": "ETH", **{f"C{i}USDT": f"C{i}" for i in range(50)}}; M.L["sym_t"] = T + 9e9; s.k = candles()
        def get(u, **p):
            if "klines" in u and p["interval"] == "4h": r = random.Random(p["symbol"]); q = 1.; o = []; [(o.append([0, 0, 0, 0, str(q * math.exp(sum(r.gauss(0, .02) for _ in range(1))))])) for _ in range(181)]; return o
            if "klines" in u: return s.k
            if "openInterest" in u: return [{"sumOpenInterest": "100"}, {"sumOpenInterest": "116"}]
            if "LongShort" in u: return [{"longShortRatio": "1.5"}]
            if "premium" in u: return {"lastFundingRate": "0.0001"}
            raise AssertionError(u)
        M.get = get
    def P(s, x=1.): return {k: 1. * (x if k == "AAAUSDT" else 1) for k in s.M.L["sym"]}
    def G(s, x=1.): return {k: (1. * (x if k == "AAA" else 1),) * 2 + (1e7,) for k in list(s.M.L["sym"].values())}
    def run_(s, n=17, x=1.25):
        for i in range(n): s.M.step(T - (16 - i) * 900 + 10, s.P(x if i == 16 else 1.), s.G(x if i == 16 else 1.), s.post, lambda *a: 0.)
    def get(s, u): return s.c.get(u + "?t=S").get_data(True)
    def test_shape(s): f = s.M.shape(candles(), T + 5); s.assertAlmostEqual(math.exp(f["час"]) - 1, .25, 1); s.assertAlmostEqual(f["покупки"], .48, 2); s.assertIsNone(s.M.shape(candles(), T + 905)); s.assertIsNone(s.M.shape(candles(n=500), T + 5)); s.assertGreater(f["rsi"], 70); s.assertGreater(f["полоса"], 1)
    def test_judge(s):
        f = dict(час=math.log(1.25), ч4=math.log(1.25), s7=.05, покупки=.5, оборот7=5e6); J = s.M.judge; s.assertEqual(J(f, 0)[0], "резкий"); s.assertEqual(J({**f, "час": math.log(1.1)}, 0)[0], "обычный"); s.assertEqual(J({**f, "час": math.log(1.07)}, 0)[0], "частый")
        [s.assertIsNone(J({**f, **q}, 0)[0]) for q in ({"покупки": .501}, {"оборот7": 2e6}, {"s7": .5}, {"час": math.log(1.05)})]
    def test_world(s):
        r = random.Random(2); b = [1.]; [b.append(b[-1] * math.exp(r.gauss(0, .01))) for _ in range(180)]; w = [1.]; [w.append(w[-1] * math.exp(r.gauss(0, .05))) for _ in range(180)]; s.assertEqual(s.M.world(s.M.share(b, b, b)), 0); s.assertEqual(s.M.world(s.M.share(w, b, b)), 2); s.assertIsNone(s.M.share(b[:90], b, b))
    def test_life(s):
        s.run_(); M = s.M; s.assertEqual(len(M.L["ждут"]), 1); g = M.L["ждут"][0]; s.assertEqual((g["c"], g["вид"]), ("AAA", "резкий")); s.assertIn("готовлюсь", s.get("/decide/pupil")); M.step(T + 910, s.P(1.25), s.G(1.25), s.post, lambda *a: 0.); g = M.L["log"][0]; s.assertEqual((g["px"], g["доля"]), (1.25, .05)); s.assertEqual(len(s.out), 1); [s.assertIn(w, s.out[0][0]) for w in ("🔻 AAA вниз", "RSI", "Люди", "Бумага, гипотеза", "336 раз", "Отмена")]
        t = s.get("/decide/pupil"); [s.assertIn(w, t) for w in ("AAA", "Вход", "стопа нет", "Сейчас")]; M.step(T + 900 + 86400 + 20, s.P(1.), s.G(1.), s.post, lambda *a: -.001); f = g["факт"]; s.assertAlmostEqual(f["итог"], .2 - .001 - .004, 4); s.assertEqual(len(s.out), 1); s.assertAlmostEqual(M.purse()[0], 100 * (1 + .05 * f["итог"]), 3); s.assertIn("+19,5%", s.get("/decide/pupil")); s.assertEqual(M.live("резкий")[0], 1)
    def test_no_buy_rule(s): s.k = candles(buy=.55); s.run_(); s.assertEqual(s.M.L["ждут"], [])
    def test_once_a_day(s): s.run_(); g = s.M.L["ждут"][0]; s.assertTrue(s.M.busy("AAA", "резкий", T + 3600)); s.assertFalse(s.M.busy("AAA", "резкий", g["t0"] + 86401))
    def test_missed_entry(s): s.run_(); s.M.enter(T + 4000, s.P(), s.G()); s.assertEqual((s.M.L["ждут"], s.M.L["log"]), ([], []))
    def test_not_on_gate(s): s.run_(); s.M.L["ждут"][0].update(gate=False); g = s.M.enter(T + 900, s.P(1.2), {k: v for k, v in s.G().items() if k != "AAA"})[0]; s.assertEqual((g["доля"], g["px"]), (0, 1.2)); g["факт"] = {"итог": .1}; s.assertEqual(s.M.done(), [])
    def Z(s, n, f): s.M.L["log"] = [{"c": f"Z{i}", "вид": "обычный", "мир": 2, "t": T + i * 9000, "t0": T, "T": T + i * 9000 + 86400, "px": 1., "gate": True, "доля": .05, "след": {"rsi": float(i % 2) + i / 1e3, "покупки": .5}, "факт": {"выход": 1., "итог": f(i), "случайная": -.01, "обратная": -f(i)}} for i in range(n)]
    def test_crowd(s):
        M = s.M; old = M.get; A = {f"C{i}USDT": i for i in range(50)}
        def get(u, **p):
            if "ticker/24hr" in u: return [{"symbol": x, "quoteVolume": "9e6"} for x in M.L["sym"]]
            if "klines" in u: r = random.Random(p["symbol"]); q = 1.; i = A.get(p["symbol"], 0); o = []; [(o.append([0, 0, 0, 0, str(q), 0, (T - (182 - j) * 14400) * 1000, str(2e6 * (1 + i if j >= 176 else 1))]), q := q * math.exp(r.gauss(0, .05))) for j in range(182)]; return o
            if "LongShort" in u: return [{"longShortRatio": str(1 + A.get(p["symbol"], 0) / 50)}]
            return old(u, **p)
        M.get = get; w = M.crowd(T + 1800, s.G(), 0); s.assertTrue(8 <= len(w) <= 11); s.assertTrue(all(A[g["sy"]] >= 38 for g in w)); s.assertEqual(M.crowd(T + 9000, s.G(), 0), []); g = M.enter(T + 2700, s.P(), s.G())[0]; s.assertEqual((g["доля"], g["T"] - g["t"]), (0, 7 * 86400)); g["факт"] = {"итог": .1}; s.assertEqual((M.done(), len(M.done("толпа"))), ([], 1)); s.assertIn("Проба: толпа купила солиста", s.get("/decide/pupil")); s.assertIn("Сегодня пропускаем", s.get("/decide/pupil")); M.speak(T + 2700, s.post); s.assertEqual(s.out, [])
    def test_trust(s): M = s.M; s.Z(60, lambda i: -.1); s.assertLess(M.trust("обычный")[0], 0); s.assertIn("ушёл в тень", s.get("/decide/pupil")); s.Z(3, lambda i: .05); s.assertEqual(M.trust("обычный")[1], 1.)
    def test_learn(s): M = s.M; r = random.Random(3); s.Z(40, lambda i: (.1 if i % 2 else -.1) + r.gauss(0, .02)); x = M.learn(T + 9e5); s.assertEqual([v["a"] for v in x], ["rsi"]); s.assertEqual(M.learn(T + 9e5), []); s.assertEqual(M.link(x[0]), ([], [])); s.assertIn("RSI на часе выше обычного", s.get("/decide/pupil"))
    def test_exam(s): s.Z(99, lambda i: .05 + (i % 3) * .01); s.assertIn("99 из 100", s.M.exam(T)); s.Z(100, lambda i: .05 + (i % 3) * .01); s.assertIn("Экзамен сдан", s.M.exam(T)); s.Z(100, lambda i: -.05 + (i % 3) * .01); s.assertIn("не сдан", s.M.exam(T))
    def sig(s, i, k, t0, c="AAA", d=.05): return {**G_(k), "id": str(i), "c": c, "t0": t0, "t": t0 + 900, "T": t0 + 900 + 86400, "доля": d}
    def test_one_rise_one_message(s):
        M = s.M; E = []; M.xsay.edit = lambda i, t, src: E.append((i, t)) or True; M.L["log"] = [s.sig(1, "частый", T)]; M.speak(T + 905, s.post); a = s.out[0][0]; [s.assertIn(w, a) for w in ("Бумага", "UTC+8", "Итог будет на странице")]; s.assertNotIn("Мск", a)
        M.L["log"].append(s.sig(2, "обычный", T + 900)); M.speak(T + 1805, s.post); M.L["log"].append(s.sig(3, "резкий", T + 1800, d=0)); M.speak(T + 2705, s.post); s.assertEqual((len(s.out), len(E), E[-1][0], E[-1][1].count("Ещё вход")), (1, 2, 1, 2)); s.assertIn("только слежу", E[-1][1]); s.assertIn("Бумага", E[-1][1])
        for g in M.L["log"]: g["факт"] = {"выход": 1., "итог": .1}
        M.speak(T + 90000, s.post); s.assertEqual(len(s.out), 1)                                   # итоги — только на странице
    def test_quiet_where_fast_speaks(s):
        """о монете, о которой говорит «Быстрый», «Ученик» молчит; о чужой — пишет"""
        M = s.M; old = sys.modules.get("xfast"); sys.modules["xfast"] = types.SimpleNamespace(covers=lambda c, now: c == "AAA")
        try: M.L["log"] = [s.sig(1, "частый", T), s.sig(2, "обычный", T, "BBB")]; M.speak(T + 905, s.post); s.assertEqual(len(s.out), 1); s.assertIn("BBB", s.out[0][0]); M.speak(T + 990, s.post); s.assertEqual(len(s.out), 1)
        finally: sys.modules.pop("xfast"); old and sys.modules.__setitem__("xfast", old)
    def test_moments(s):
        """лучший и худший момент по минутам, порциями, с восстановлением от входа; на итог не влияет"""
        M = s.M; g = s.sig(1, "обычный", T); g["t"] += 9; g["T"] += 9; M.L["log"] = [g]; K = {T + 900: (1.4, 1.0, 1.25), T + 960: (1.3, 1.2, 1.22), T + 1020: (1.25, 1.1, 1.24), T + 1080: (1.375, 1.24, 1.3)}; ask = []; f = lambda g, a, b, iv: ask.append((a, iv)) or [(t, *v) for t, v in sorted(K.items()) if a <= t <= b]
        s.assertTrue(M.moments(T + 1085, f)); s.assertEqual((g["верх"], g["низ"]), ([.12, T + 1020], [-.04, T + 960])); s.assertFalse(M.moments(T + 1100, f)); M.moments(T + 1400, f); s.assertEqual((g["низ"], ask[-1]), ([-.1, T + 1080], (T + 1080, "1m")))
        t = s.get("/decide/pupil"); [s.assertIn(w, t) for w in ("+12,0% в 02.01 08:17", "−10,0% в 02.01 08:18", "UTC+8")]; s.assertNotIn("Мск", t); g["факт"] = {"выход": 1.3, "итог": -.044}; s.assertIn("+12,0% в 02.01 08:17", s.get("/decide/pupil"))
        M.L["мт"] = 0; M.moments(T + 9e5, lambda *a: []); s.assertEqual(g["мсбой"], 1); s.assertEqual(g["факт"]["итог"], -.044)
    def test_telegram_limit(s): M = s.M; M.D.L["n"] = {M.D.lt(T + 900, "%Y-%m-%d"): 9}; s.run_(); M.step(T + 910, s.P(1.25), s.G(1.25), s.post, lambda *a: 0.); s.assertEqual(s.out, [])
    def test_pages(s): [s.assertEqual(s.c.get(u).status_code, 403) for u in ("/decide/pupil", "/decide/pupil/log")]; t = s.get("/decide/pupil"); [s.assertIn(w, t) for w in ("Сегодня пропускаем", "Виды входов", "Экзамен идёт", "−451%")]; s.assertEqual(s.c.get("/decide/pupil/log?t=S").get_json()["версия"], s.M.VERSION)
    def test_closed(s):
        def no(*a, **k): raise s.M.Closed("Binance не отдаёт данные отсюда (код 451)")
        s.M.get = no; s.assertRaises(s.M.Closed, s.M.step, T + 10)
if __name__ == "__main__": unittest.main()
