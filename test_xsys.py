"""Тесты диагностики перезапусков xsys: классификация причин, запись SIGTERM, упавшие потоки, страница /sys."""
import importlib.util, json, os, signal, sys, threading, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(ROOT, "xscen.py")): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def load(store):
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("xsys_test"); mm.STATS_TOKEN = "S"; mm.DB_URL = "x"
    xp = types.ModuleType("xpaper")
    def q(sql, params=(), fetch=False):
        if fetch: return [(store["js"],)] if "js" in store else []
        store["js"] = params[0]
    xp.q = q
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
    sys.modules["mm_scanner"], sys.modules["xpaper"] = mm, xp
    os.environ["XSYS_ON"] = "0"
    try:
        spec = importlib.util.spec_from_file_location("xsys_t", os.path.join(ROOT, "xsys.py"))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    finally:
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    m._db_quick = lambda js: store.__setitem__("js", js)
    return m, mm


class Classify(unittest.TestCase):
    def setUp(self):
        self.X, _ = load({})

    def test_cases(self):
        c = self.X.classify
        beat = {"t": 1000, "rss": 200, "rss_max10": 210, "commit": "aaa"}
        self.assertEqual(c(None, None, "aaa"), "первый запуск с диагностикой")
        self.assertEqual(c(beat, {"t": 1030, "commit": "aaa"}, "bbb"), "деплой (новый коммит)")
        self.assertIn("платформой", c(beat, {"t": 1030, "commit": "aaa"}, "aaa"))
        self.assertIn("нехватка памяти", c(dict(beat, rss_max10=470), None, "aaa"))
        self.assertIn("падение без сигнала", c(beat, None, "aaa"))
        self.assertIn("падение без сигнала", c(beat, {"t": 10, "commit": "aaa"}, "aaa"))   # старый SIGTERM не считается


class Lifecycle(unittest.TestCase):
    def test_boot_records_previous_end_and_term(self):
        store = {"js": json.dumps({"beat": {"t": int(time.time()) - 90, "rss": 480, "commit": "aaa"}, "boots": []})}
        X, mm = load(store)
        X.COMMIT = "aaa"; X.boot()
        self.assertIn("нехватка памяти", X.L["boots"][-1]["причина_прошлого_конца"])
        X.beat(); self.assertIsNotNone(X.L["beat"]["rss"])
        old_sig, old_kill = signal.signal, os.kill
        signal.signal = lambda *a: None; os.kill = lambda *a: None          # не убивать тестовый процесс
        try:
            X.on_term(signal.SIGTERM, None)
        finally:
            signal.signal, os.kill = old_sig, old_kill
        saved = json.loads(store["js"]); self.assertEqual(saved["term"]["commit"], "aaa")
        X2, _ = load(store); X2.COMMIT = "bbb"; X2.boot()
        self.assertEqual(X2.L["boots"][-1]["причина_прошлого_конца"], "деплой (новый коммит)")

    def test_dead_thread_is_recorded_and_page(self):
        X, mm = load({})
        X._orig_hook = lambda a: None
        old = threading.excepthook; threading.excepthook = X.on_thread_exc
        try:
            t = threading.Thread(target=lambda: 1 / 0, name="xmodule-loop"); t.start(); t.join()
        finally:
            threading.excepthook = old
        self.assertEqual(X.L["texc"][-1]["поток"], "xmodule-loop")
        X.beat(); X.L["sizes"] = {"t": 0, "МБ": X.sizes()}
        j = mm.app.test_client().get("/sys?t=S").get_json()
        self.assertEqual(j["упавшие_потоки"][-1]["поток"], "xmodule-loop")
        self.assertIn("память_МБ", j)

    def test_trim_returns_memory_and_page(self):
        X, mm = load({})
        junk = [bytearray(1000) for _ in range(20000)]; del junk          # ~20 МБ мелких объектов
        b, a = X.trim("тест")
        self.assertEqual(X.L["trim"][-1][3], "тест")
        if b and a: self.assertLessEqual(a, b + 1)
        j = mm.app.test_client().get("/sys?t=S").get_json()
        self.assertEqual(j["возврат_памяти"]["последние"][-1][3], "тест")


if __name__ == "__main__":
    unittest.main()
