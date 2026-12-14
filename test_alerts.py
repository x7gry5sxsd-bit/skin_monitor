"""Тесты доставки алертов (mm_scanner.tg) и цепочки эстафеты (xrelay) без сети, базы и Telegram."""
import datetime as dt, importlib.util, os, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def load_mm():
    """Настоящий mm_scanner под другим именем, база подменена."""
    import psycopg2

    class Cur:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def execute(self, *a, **k): pass
        def fetchall(self): return []

    class Conn:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def cursor(self): return Cur()
        def close(self): pass

    real = psycopg2.connect; psycopg2.connect = lambda *a, **k: Conn()
    os.environ.update(DATABASE_URL="x", TG_BOT_TOKEN="T", TG_CHAT_ID="1", STATS_TOKEN="S", MM_SCAN="0")
    try:
        spec = importlib.util.spec_from_file_location("mm_real_for_test", os.path.join(ROOT, "mm_scanner.py"))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    finally:
        psycopg2.connect = real
    m.TG_ALLOW = {"*"}            # 14.12: в тестах доставки сообщения идут из тестового модуля — пускаю все
    return m


class Resp:
    def __init__(self, code, js=None, text=""):
        self.status_code, self._js, self.text = code, js or {}, text or str(js)
    def json(self): return self._js


class Telegram(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mm = load_mm()

    def setUp(self):
        shim = types.SimpleNamespace(**{k: getattr(time, k) for k in ("time", "strftime", "gmtime", "localtime")})
        shim.sleep = lambda s: None                             # без ожиданий внутри модуля, глобальный time не трогаю
        self._t, self.mm.time = self.mm.time, shim
        self.calls = []

    def tearDown(self):
        self.mm.time = self._t

    def post(self, seq):
        it = iter(seq)
        def f(url, json=None, timeout=None):
            self.calls.append(json["text"]); x = next(it)
            if isinstance(x, Exception): raise x
            return x
        self.mm.requests.post = f

    def test_retry_after_429_then_ok(self):
        self.post([Resp(429, {"parameters": {"retry_after": 1}}), Resp(200, {"result": {"message_id": 77}})])
        self.assertEqual(self.mm.tg_send("x"), (True, 77, None))

    def test_network_error_then_ok(self):
        self.post([self.mm.requests.ConnectionError("down"), Resp(200, {"result": {"message_id": 5}})])
        self.assertTrue(self.mm.tg_send("x")[0])

    def test_bad_request_not_retried(self):
        self.post([Resp(400, {"description": "chat not found"}), Resp(200, {"result": {"message_id": 1}})])
        ok, mid, why = self.mm.tg_send("x")
        self.assertFalse(ok); self.assertEqual(len(self.calls), 1); self.assertIn("400", why)

    def test_long_text_split_under_limit(self):
        text = "\n".join(f"строка {i} " + "я" * 90 for i in range(200))
        parts = self.mm._chunks(text)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= self.mm.TG_MAX for p in parts))
        self.assertEqual("\n".join(parts), text)
        one = self.mm._chunks("ж" * 9000)
        self.assertTrue(all(len(p) <= self.mm.TG_MAX for p in one)); self.assertEqual("".join(one), "ж" * 9000)

    def test_queue_delivers_and_logs_failures(self):
        self.post([Resp(200, {"result": {"message_id": 1}}), Resp(403, {"description": "bot was blocked"})])
        n0 = self.mm.TG_STAT["доставлено"]; f0 = self.mm.TG_STAT["не_доставлено"]
        self.mm.tg("первое"); self.mm.tg("второе")
        for _ in range(200):
            if self.mm.TG_Q.empty() and self.mm.TG_STAT["доставлено"] + self.mm.TG_STAT["не_доставлено"] >= n0 + f0 + 2: break
            time.sleep(0.01)
        self.assertEqual(self.mm.TG_STAT["доставлено"], n0 + 1)
        self.assertEqual(self.mm.TG_STAT["не_доставлено"], f0 + 1)
        self.assertEqual(self.calls, ["первое", "второе"])                 # порядок сохранён
        self.assertIn("403", list(self.mm.TG_LOG)[-1]["ошибка"])

    def test_tg_returns_immediately(self):
        self.post([Resp(200, {"result": {"message_id": 1}})])
        t = time.time(); self.mm.tg("быстро"); self.assertLess(time.time() - t, 0.05)

    def test_alerts_pages(self):
        c = self.mm.app.test_client()
        self.assertEqual(c.get("/alerts?t=X").status_code, 403)
        self.assertEqual(c.get("/alerts?t=S").status_code, 200)
        self.post([Resp(200, {"result": {"message_id": 42}})])
        j = c.get("/alerts/test?t=S").get_json()
        self.assertTrue(j["доставлено"]); self.assertEqual(j["telegram_message_id"], [42])


class Relay(unittest.TestCase):
    """Исходы дня эстафеты на заглушках: сигнал, нет сигнала, нет данных (повтор), поздний живой вход."""

    def setUp(self):
        from flask import Flask
        self.sent = []
        mm = types.ModuleType("mm_scanner"); mm.app = Flask("relay_test"); mm.STATS_TOKEN = "S"
        mm.tg = lambda t: self.sent.append(t); mm.tg_now = lambda t: (self.sent.append(t), [(True, 9, None)])[1]
        xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
        self._old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
        sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
        os.environ.update(XRL_ON="0", XRL_LIVE="1")
        spec = importlib.util.spec_from_file_location("xrelay_t", os.path.join(ROOT, "xrelay.py"))
        self.R = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.R)
        self.R.L.update({"days": {}, "open": [], "start": 0, "loaded": 1})
        self.R.vols = lambda: {}
        self.opened = []; self.R.live_open = lambda key, side, ex: self.opened.append(side)
        self.R.live_manage = lambda now: None
        self.d = dt.date(2026, 12, 11)                           # пятница

    def tearDown(self):
        for k, v in self._old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v

    def run_at(self, minutes_after_15, move):
        R = self.R; t15 = R.kst(self.d, 15)
        def candle(c, t):
            if move is None: return None
            if t == R.kst(self.d, 9): return (100.0, 100.0)
            return (100.0 * (1 + move), 100.0)
        R.candle = candle
        R.step(t15 + minutes_after_15 * 60)

    def test_short_signal_alerts_and_enters(self):
        self.run_at(3, -0.031)
        self.assertTrue(any("ШОРТ" in s and "-3.10%" in s for s in self.sent)); self.assertEqual(self.opened, [-1])

    def test_no_signal_day_still_reports(self):
        self.run_at(3, 0.008)
        self.assertTrue(any("сигнала нет" in s for s in self.sent)); self.assertEqual(self.opened, [])

    def test_missing_data_retries_then_reports(self):
        self.run_at(3, None)
        self.assertNotIn("2026-12-11", self.R.L["days"]); self.assertEqual(self.sent, [])   # не записан — будет повтор
        self.run_at(20, -0.031)                                                           # данные пришли — вход в окне
        self.assertEqual(self.opened, [-1])
        self.R.L["days"].clear(); self.sent.clear()
        self.run_at(41, None)
        self.assertIn("why", self.R.L["days"]["2026-12-11"])
        self.assertTrue(any("нет свечей" in s for s in self.sent))

    def test_late_live_entry_is_reported(self):
        self.run_at(35, -0.031)
        self.assertEqual(self.opened, [])
        self.assertTrue(any("ПРОПУЩЕН" in s for s in self.sent))

    def test_long_signal_tells_live_is_short_only(self):
        self.run_at(3, 0.031)
        self.assertEqual(self.opened, [])
        self.assertTrue(any("живой вход не делаю" in s for s in self.sent))

    def test_selftest_route(self):
        c = sys.modules["mm_scanner"].app.test_client()
        j = c.get("/relay/test?t=S").get_json()
        self.assertTrue(j["доставлено"]); self.assertEqual(j["сигнал"], "ШОРТ")
        self.assertTrue(any("ТЕСТ, НЕ СДЕЛКА" in s for s in self.sent))


if __name__ == "__main__":
    unittest.main()
