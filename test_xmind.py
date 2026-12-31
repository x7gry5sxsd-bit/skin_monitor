"""Тесты нового «мозга» xmind: сторона только от причины, запись до исхода, сверка, доверие, путь к деньгам, размах, страницы. Без сети."""
import importlib.util, json, math, os, random, sys, time, types, unittest
from array import array

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)


def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("mind_test"); mm.STATS_TOKEN = "S"; mm.tg = lambda t: None
    xp = types.ModuleType("xpaper"); xp.db = []; xp.q = lambda q, a=None, fetch=False: xp.db.append(a) if not fetch else []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp; os.environ["XMD_ON"] = "0"
    try:
        sp = importlib.util.spec_from_file_location("xmind_t", os.path.join(ROOT, "xmind.py")); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    finally:
        for k, v in old.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    return M, mm, xp


NOW = 1798600000 // 3600 * 3600


def ser(vol, n=730, end=NOW, seed=1, p=1.0):
    r = random.Random(seed); d = {"t": array("q"), "c": array("d"), "v": array("d")}
    for i in range(n): p *= math.exp(r.gauss(0, vol)); d["t"].append(end - (n - i) * 3600); d["c"].append(p); d["v"].append(1e5)
    return d


class Mind(unittest.TestCase):
    def setUp(self):
        self.M, self.mm, self.xp = load(); M = self.M; M.ON = True; M.L.update(log=[], loaded=1)
        self.C = {f"C{i}": ser(0.003 + 0.0004 * i, seed=i) for i in range(60)}; self.PX = {c: d["c"][-1] for c, d in self.C.items()}
        for i in range(60): self.PX[f"X{i}"] = 1.0
        self.fund = 0.0; M.fund24 = lambda c, now: self.fund; M.fund_between = lambda c, a, b: self.fund
        self.keep = {k: sys.modules.get(k) for k in ("xupbit", "xbdl", "xreg", "xdelist", "xcore", "xfree", "xtrend")}
        for k in self.keep: m = types.ModuleType(k); m.L = {}; sys.modules[k] = m
        self.xu, self.xb = sys.modules["xupbit"].L, sys.modules["xbdl"].L

    def tearDown(self):
        for k, v in self.keep.items(): sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)

    def step(self, now=NOW, PX=None, C=None): return self.M.step(now, dict(PX or self.PX), C or self.C, barrier_on=False)

    def prem(self, c="C50", ex=6.0, t=NOW - 600): self.xu.setdefault("prem", []).append({"coin": c, "ex": ex, "t": t, "px": 1, "src": "upbit"})

    def test_big_size_never_gives_side(self):
        sys.modules["xfree"].L["last"] = [{"coin": "C59", "up": 0.9, "dn": 0.05}]; sys.modules["xcore"].L["view"] = {"C59": {"оценка": 2.0}}; self.step(); a = self.M.answer("C59", NOW)
        self.assertEqual(a["куда"], "сторона неизвестна"); self.assertNotIn("вероятность", a); self.assertTrue(a["размах"]["24 ч"]); self.assertEqual(self.M.L["log"], [])

    def test_cause_gives_side_and_card(self):
        self.prem(); self.step(); a = self.M.answer("C50", NOW)
        for k in ("монета", "причина", "куда", "когда", "вероятность", "размах", "фандинг_заберёт", "отменит"): self.assertTrue(a[k], k)
        self.assertIn("вниз", a["куда"]); self.assertEqual(a["вероятность"], "73%"); self.assertIs(self.M.L["log"][0]["главный"], True); self.assertEqual(self.M.L["log"][0]["оплачено"], "не оплачено")

    def test_main_signal_needs_big_size(self):
        self.prem("C1"); self.step(); f = self.M.L["log"][0]; self.assertIs(f["главный"], False); self.assertEqual(f["code"], "переплата_5_спокойная"); self.assertEqual(self.M.answer("C1", NOW)["куда"], "сторона неизвестна"); self.step(NOW + 300); self.assertEqual(len(self.M.L["log"]), 1)

    def test_funding_paid(self):
        self.fund = -0.02; self.prem(); self.step(); f = self.M.L["log"][0]; self.assertEqual(f["оплачено"], "оплачено"); self.assertIn("6.0%", self.M.answer("C50", NOW)["фандинг_заберёт"])
        self.assertIsNone(self.M.judge("переплата_5", .1, None)[1])

    def test_written_once_and_never_changed(self):
        self.prem(); self.step(); a = json.dumps(self.M.L["log"][0], ensure_ascii=False); self.prem(ex=9, t=NOW + 3600); self.PX["C50"] *= 0.9; self.step(NOW + 7200)
        self.assertEqual(len(self.M.L["log"]), 1); self.assertEqual(json.dumps(self.M.L["log"][0], ensure_ascii=False), a)

    def test_old_event_does_not_reopen(self):                  # второй сигнал внутри срока первого не оживает, когда первый кончился
        self.prem(); self.step(); self.prem(ex=7, t=NOW + 40 * 3600); self.step(NOW + 41 * 3600); self.step(NOW + 73 * 3600); self.assertEqual(len(self.M.L["log"]), 1)

    def test_no_prices_no_action(self):
        self.prem(); M = self.M; M.tickers = lambda: None; self.assertFalse(M.step(NOW, None, self.C, barrier_on=False)); self.assertEqual(M.L["log"], [])

    def test_delisting_window(self):
        self.xb["e24"] = [{"c": "C5", "dday": "2026-12-30", "D": NOW + 86400 + 7200, "t_plan": NOW + 7200, "state": "ждёт"}]; self.step()
        self.assertEqual(self.M.L["log"], []); self.assertEqual(self.M.ahead(NOW)[0]["c"], "C5"); self.step(NOW + 7300); f = self.M.L["log"][0]; self.assertEqual((f["code"], f["T"]), ("делистинг_24ч", NOW + 86400 + 7200))

    def test_cancel_and_settle_keeps_miss(self):
        self.prem(); self.step(); p = self.PX["C50"]; up = dict(self.PX, C50=p * 1.3); self.step(NOW + 3600, up); f = self.M.L["log"][0]; self.assertIn("против", f["отмена"]["почему"])
        self.assertEqual(self.M.answer("C50", NOW + 3600)["куда"], "сторона неизвестна"); T = f["T"]; C = {c: self.fwd(d, 1.0) for c, d in self.C.items()}; self.step(T + 60, dict(self.PX, C50=p * 1.1), C)
        self.assertEqual(f["факт"]["сбылось"], 0); self.assertAlmostEqual(f["факт"]["итог"], -.29 - .004)

    def fwd(self, d, k, h=80):
        n = {q: d[q][:] for q in d}; p = d["c"][-1]
        for i in range(h): n["t"].append(NOW + i * 3600); n["c"].append(p * k); n["v"].append(1e5)
        return n

    def test_settle_versus_market(self):                      # рынок −10%, монета −5%: «слабее рынка» НЕ сбылось, хотя цена упала
        self.prem(); self.step(); f = self.M.L["log"][0]; C = {c: self.fwd(d, .9) for c, d in self.C.items()}; self.step(f["T"] + 60, dict(self.PX, C50=f["px"] * .95), C)
        self.assertAlmostEqual(f["факт"]["рынок"], -.1, 3); self.assertEqual(f["факт"]["сбылось"], 0); self.assertAlmostEqual(f["факт"]["итог"], .046, 3)

    def test_settle_after_gap_uses_price_at_deadline(self):
        self.prem(); self.step(); f = self.M.L["log"][0]; C = {c: self.fwd(d, .8 if c == "C50" else 1.0) for c, d in self.C.items()}; self.step(f["T"] + 4 * 3600, dict(self.PX, C50=f["px"] * 3), C)
        self.assertAlmostEqual(f["факт"]["ход"], -.2, 3); self.assertEqual(f["факт"]["сбылось"], 1)

    def hist(self, code, hits, per=3, net=.05, wk0=0, late=False):
        x = self.M.CAUSES[code]; W = 86400 if x["редкая"] else 604800
        for i, h in enumerate(hits):
            for j in range(per):
                self.M.L["log"].append({"id": f"{code}{i}{j}{wk0}", "c": f"Z{j}", "code": code, "t_ev": NOW - (wk0 + len(hits) - i) * W, "t": 0, "T": 1, "p": .7, "поздно": late, "оплачено": "не оплачено", "факт": {"сбылось": h, "итог": net if h else -net}})

    def test_trust_minimum_and_demotion_and_return(self):
        M = self.M; self.hist("памп_корея", [0] * 7); self.assertTrue(M.trust("памп_корея")[0]); p7 = M.prob("памп_корея"); self.assertLess(p7, (52 * .72 + 5) / 62)
        self.hist("памп_корея", [0], wk0=20); ok, w = M.trust("памп_корея"); self.assertFalse(ok); self.assertIn("сомнением", w); self.prem("C3"); self.drift(False); self.xu["pump_sig"] = [{"coin": "C47", "t": NOW - 60, "why": "x"}]; self.step(); self.assertNotIn("C47", M.active(NOW)); self.assertIn("в тени", M.answer("C47", NOW)["почему"])
        self.hist("памп_корея", [1] * 12, wk0=0); self.assertTrue(M.trust("памп_корея")[0])

    def test_late_not_in_trust(self):
        self.hist("памп_корея", [0] * 12, late=True); self.assertTrue(self.M.trust("памп_корея")[0]); self.prem(t=NOW - 40 * 3600); self.step(); self.assertTrue(next(f for f in self.M.L["log"] if f["c"] == "C50")["поздно"])

    def test_one_week_many_coins_is_one_voice(self):
        self.hist("памп_корея", [0], per=60); self.assertTrue(self.M.trust("памп_корея")[0]); x = self.M.CAUSES["памп_корея"]; p0 = (x["k"] * x["p"] + 5) / (x["k"] + 10); self.assertAlmostEqual(self.M.prob("памп_корея"), p0 * 20 / 21, delta=.01)

    def test_hypothesis_shadow_then_promoted(self):
        M = self.M; M.L["bev"] = [{"code": "барьер_ввод", "c": "C9", "t": NOW - 60, "px": 1, "перепл": 3.0}]; self.step(); self.assertEqual(M.L["log"][0]["куда"], "вверх"); self.assertNotIn("C9", M.active(NOW))
        self.hist("барьер_ввод", [1, 1, 1, 0, 1, 1, 1, 1, 1]); self.assertTrue(M.trust("барьер_ввод")[0]); self.assertIn("вверх", M.answer("C9", NOW)["куда"])

    def test_money_rules(self):
        M = self.M; self.assertEqual(M.money("переплата_5")[0], "копим"); self.hist("переплата_5", [1, 1, 1, 0, 1, 1, 1, 1]); self.assertEqual(M.money("переплата_5")[0], "кандидат"); self.hist("переплата_3", [0, 0, 1, 0, 1, 0, 0, 1]); self.assertEqual(M.money("переплата_3")[0], "закрыть")

    def test_long_side_pays_funding(self):
        M = self.M; self.fund = .01; f = {"code": "барьер_ввод", "c": "C9", "t": NOW, "T": NOW + 72 * 3600, "px": self.PX["C9"], "оплачено": "неизвестно"}; C = {c: self.fwd(d, 1.0) for c, d in self.C.items()}
        self.assertTrue(M.settle(f, NOW + 72 * 3600 + 60, dict(self.PX, C9=self.PX["C9"] * 1.1), C)); self.assertEqual(f["факт"]["сбылось"], 1); self.assertAlmostEqual(f["факт"]["итог"], .1 - .004 - .01, 4)

    def test_barrier_events(self):
        M = self.M; A = {"C1": [1, 1], "C2": [1, 1], "C3": [0, 1]}; B = {"C1": [0, 1], "C2": [0, 0], "C3": [1, 1]}; cur = [A]
        class R:
            def __init__(s, d): s.d = d
            def json(s): return s.d
        PX = {"C1": 1.0, "C2": 1.0, "C3": 1.0}
        M.S = types.SimpleNamespace(get=lambda u, **k: R({"status": "0000", "data": {c: {"deposit_status": v[0], "withdrawal_status": v[1]} for c, v in cur[0].items()}}) if "assets" in u else R({"data": {"USDT": {"closing_price": "1000"}, "C1": {"closing_price": "1010"}, "C2": {"closing_price": "1000"}, "C3": {"closing_price": "1050"}}}))
        M.barrier(NOW, PX); self.assertFalse(M.L.get("bev")); cur[0] = B; M.barrier(NOW + 300, PX); self.assertEqual({(x["code"], x["c"]) for x in M.L["bev"]}, {("барьер_ввод", "C1"), ("барьер_открыли", "C3")})
        cur[0] = A; M.barrier(NOW + 9000, PX); self.assertEqual(len(M.L["bev"]), 2)       # был перерыв — времени события не знаю

    def test_range_learns_after_20_days(self):
        M = self.M; t = NOW
        for i in range(22):
            C = {c: dict(d, t=array("q", [x + i * 86400 for x in d["t"]])) for c, d in self.C.items()}; PX = {c: d["c"][-1] * (1.25 if i % 2 else 1) for c, d in self.C.items()}; M.step(t + i * 86400, dict(PX), C, barrier_on=False)
            if i == 15: self.assertIsNone(M.L.get("adj"))
        self.assertEqual(M.L["adj"], 1.5); self.assertTrue(M.L["miss"])

    def drift(self, up):
        for c, d in self.C.items():
            for i in range(len(d["c"])): d["c"][i] *= math.exp((.0004 if up else -.0004) * i)
        self.PX.update({c: d["c"][-1] for c, d in self.C.items()})

    def test_pump_in_growing_market_is_shadow(self):
        self.drift(True); self.xu["pump_sig"] = [{"coin": "C47", "t": NOW - 60, "why": "x"}]; self.step(); self.assertEqual(self.M.L["log"][0]["code"], "памп_корея_рост"); self.assertEqual(self.M.L["log"][0]["след"]["рост"], 1); self.assertNotIn("C47", self.M.active(NOW))

    def test_pump_in_falling_market_speaks(self):
        self.drift(False); self.xu["pump_sig"] = [{"coin": "C47", "t": NOW - 60, "why": "x"}]; self.step(); self.assertEqual(self.M.L["log"][0]["code"], "памп_корея"); self.assertIn("C47", self.M.active(NOW))

    def test_one_korean_dependence_one_forecast(self):
        self.drift(False); self.prem("C47"); self.xu["pump_sig"] = [{"coin": "C47", "t": NOW - 60, "why": "x"}]; self.step(); self.assertEqual(len(self.M.L["log"]), 1)

    def test_minute_and_risk_in_card(self):
        x = types.ModuleType("xminute"); x.for_coin = lambda c: {"T": NOW, "словами": "12:00 Мск — выплата"}; sys.modules["xminute"] = x
        try: self.prem(); self.step(); a = self.M.answer("C50", NOW); self.assertIn("выплата", a["минута"]); self.assertTrue(a["риск"]); self.assertIn("Когда:", self.M.card(a))
        finally: sys.modules.pop("xminute")

    def test_misses_become_puzzles(self):
        self.prem(); self.step(); f = self.M.L["log"][0]; self.assertEqual(self.M.puzzles(), []); C = {c: self.fwd(d, 1.0) for c, d in self.C.items()}; self.step(f["T"] + 60, dict(self.PX, C50=f["px"] * 1.1), C); p = self.M.puzzles(); self.assertEqual(p[0]["вид"], "промах причины"); self.assertIn("ход72", p[0]["след"])

    def test_suspects_need_many_cases(self):
        M = self.M
        def put(n):
            M.L["log"] = [{"id": str(i), "c": "Z", "code": "переплата_5", "t_ev": NOW - (i // 8) * 604800, "t": 0, "T": 1, "p": .7, "поздно": False, "след": {"ход72": 1.0 if i % 2 else 0.0}, "факт": {"сбылось": int(not i % 2 or i % 16 == 1), "итог": 0, "ход": 0}} for i in range(n)]
        put(40); self.assertEqual(M.suspects(), []); put(160); self.assertEqual([x["след"] for x in M.suspects()], ["ход72"])

    def test_upbit_flags_go_to_shadow(self):
        self.xu["fev"] = [{"coin": "C9", "src": "upbit", "flag": "разница с мировой ценой", "t": NOW - 60, "px": 1}, {"coin": "C10", "src": "bithumb", "flag": "предупреждение", "t": NOW - 60, "px": 1}]; self.step(); self.assertEqual([f["code"] for f in self.M.L["log"]], ["метка_цена"]); self.assertEqual(self.M.active(NOW), {})

    def test_quiet_volume_alarm(self):
        M = self.M; d = self.C["C2"]; d["v"][-1] = 1.2e6; d["c"][-1] = d["c"][-7]; self.PX["C2"] = d["c"][-1]; self.C["C58"]["v"][-1] = 1.2e6; self.step(); self.assertIn("C2", M.L["alarm"]); self.assertNotIn("C58", M.L["alarm"]); a = M.answer("C2", NOW)
        self.assertEqual(a["куда"], "сторона неизвестна"); self.assertIn("9,5%", a["настораживает"]); C = {c: self.fwd(x, 1.07 if c == "C2" else 1.0, 30) for c, x in self.C.items()}; self.step(NOW + 26 * 3600, None, C); self.assertEqual(M.L["alarm_s"], [1, 1])

    def test_pages(self):
        self.prem(); self.step(); self.M.L["t"] = NOW; c = self.mm.app.test_client(); self.M.time = types.SimpleNamespace(time=lambda: NOW + 60, strftime=time.strftime, gmtime=time.gmtime)
        for u in ("/mind", "/mind/brief", "/mind/coin", "/mind/log", "/mind/puzzles"): self.assertEqual(c.get(u).status_code, 403); self.assertEqual(c.get(u + "?t=S").status_code, 200)
        h = c.get("/mind?t=S&c=C50").get_data(as_text=True); self.assertIn("главный сигнал", h); self.assertIn("Корея переплачивает", h); self.assertNotIn("<script", c.get("/mind?t=S&c=<script>").get_data(as_text=True).lower())
        self.assertIn("C50", c.get("/mind/brief?t=S").get_data(as_text=True))

    def test_saved_state_survives_restart(self):
        self.prem(); self.step(); self.M.save(); js = self.xp.db[-1][0]; M2, _, x2 = load(); x2.q = lambda q, a=None, fetch=False: [(js,)]; M2.xpaper = x2; M2.load(); self.assertEqual(M2.L["log"], json.loads(js)["log"])


    def life_mod(self, H, done):
        M = self.M; self.xu["done"] = done; M.hourly = lambda c, a, b: [x for x in H if a <= x[0] <= b]; return M

    def test_life_early_exit_and_stop(self):
        t = NOW - 200 * 3600; H = [(t + i * 3600, 100 - i * .2 + .5, 100 - i * .2) for i in range(-1, 200)]                # цена плавно падает
        rec = {"coin": "AAA", "mode": "live", "kind": "listing", "t": t, "t_close": t + 9 * 3600, "px": 100, "exit": 92, "pnl": 24, "outcome": "закрыта владельцем на Gate"}
        M = self.life_mod(H, [rec, dict(rec, coin="P", kind="pump"), dict(rec, coin="B", mode="paper"), dict(rec, coin="N", t=NOW - 3600)]); self.assertEqual(M.life_step(NOW), 1); self.assertEqual(M.life_step(NOW), 0)
        v, z = M.life(); self.assertEqual([x["монета"] for x in v], ["AAA"]); self.assertAlmostEqual(v[0]["правило_%"], 33.4, delta=.3); self.assertEqual(v[0]["жизнь_%"], 8.0); self.assertEqual(z["закрыто_раньше"], 1); self.assertLess(z["ранний_выход_дал_пп"], -20); self.assertIn("отдало", M.life_words(z))
        up = [(t + i * 3600, 100 + i, 100 + i) for i in range(-1, 200)]; self.assertAlmostEqual(M.path_rule(up, t, 100)[0], -.29); self.assertEqual(M.path_rule(up, t, 100)[1], "стоп"); self.assertIsNone(M.path_rule(H[:50], t, 100))
        c = self.mm.app.test_client(); self.assertEqual(c.get("/mind/life").status_code, 403); self.assertEqual(c.get("/mind/life?t=S").get_json()["свод"]["сделок"], 1); json.dumps(M.L["life"])
        self.step(); self.assertIn("ЖИЗНЬ ПРОТИВ ПРАВИЛА", M.brief()); self.assertIn("жизнь против правила", c.get("/mind?t=S").get_data(as_text=True))

    def test_life_waits_and_survives_no_data(self):
        t = NOW - 170 * 3600; M = self.life_mod([], [{"coin": "AAA", "mode": "live", "t": t, "t_close": t + 60, "px": 1, "exit": 1, "pnl": 0, "outcome": "время"}]); self.assertEqual(M.life_step(NOW), 0); self.assertEqual(M.life_step(NOW + 5 * 86400), 1); self.assertIsNone(M.life()[1])


if __name__ == "__main__":
    unittest.main()
