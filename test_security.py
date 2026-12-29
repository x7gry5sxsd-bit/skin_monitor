"""(30.12) Ключи не выходят наружу: ключ чтения не раскрывает главный, ничего не меняет, журнал и ответы без ключей.
Без сети и базы. Запуск: python3 -m unittest test_security -v"""
import importlib.util, io, logging, os, sys, types, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
MAIN, READ = "main-KEY+0123456789/abcdefXYZ&q=1", "read-key-0123456789-abcdefXYZ"     # в главном есть знаки, которые меняет quote/escape
BOT, GATE = "123456789" + ":AA" + "Fake" * 8, "gate-secret-0123456789"             # выдуманные
ENV = {"DATABASE_URL": "postgres://u:parolparol@h/db", "TG_BOT_TOKEN": BOT, "TG_CHAT_ID": "1", "STATS_TOKEN": MAIN, "READ_TOKEN": READ,
       "GATE_SECRET": GATE, "MM_SCAN": "0", "TM_ON": "0"}


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, file))
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m


class _Empty:
    """Вместо модулей x*.py, которые подключает tm_bot, — пустышки: проверяются только страницы самого tm_bot."""
    def find_spec(self, name, path=None, target=None):
        if name.startswith("x") and os.path.exists(os.path.join(ROOT, name + ".py")):
            return importlib.util.spec_from_loader(name, self)
    def create_module(self, spec): return types.ModuleType(spec.name)
    def exec_module(self, m): pass


class Security(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = dict(os.environ); cls.mods = dict(sys.modules); cls.handlers = [(h, h.formatter) for h in logging.getLogger().handlers]
        os.environ.update(ENV)
        # база — заглушка: настоящего psycopg2 может не быть, и подключаться некуда
        pg, ex = types.ModuleType("psycopg2"), types.ModuleType("psycopg2.extras")
        pg.connect = mock.MagicMock(); ex.execute_values = lambda *a, **k: None; pg.extras = ex
        sys.modules.update({"psycopg2": pg, "psycopg2.extras": ex})
        for n in [n for n in sys.modules if n.startswith("x") and os.path.exists(os.path.join(ROOT, n + ".py"))] + ["mm_scanner"]:
            sys.modules.pop(n, None)
        cls.finder = _Empty(); sys.meta_path.insert(0, cls.finder)
        cls.mm = load("mm_scanner", "mm_scanner.py"); cls.tm = load("tm_bot_sec", "tm_bot.py")
        cls.tm.q = lambda *a, **k: [("cs2", "Нож & Ко", 5, 1, 2, .1, .1, .2, 1, 2, 3, 4, 50)]
        from flask import request
        mm = cls.mm
        ok = lambda: request.args.get("t") == mm.STATS_TOKEN
        mm.app.add_url_rule("/_echo", "_echo", lambda: (f"<a href='/x?t={request.args.get('t')}'>x</a>", 200) if ok() else ("forbidden", 403))
        mm.app.add_url_rule("/_err", "_err", lambda: (f"сбой: {GATE} https://api.telegram.org/bot{BOT[:29]}", 200) if ok() else ("forbidden", 403))
        mm.app.add_url_rule("/_bal", "_bal", lambda: "изменено" if ok() and request.args.get("set") else "нет")
        cls.c = mm.app.test_client()

    @classmethod
    def tearDownClass(cls):
        sys.meta_path.remove(cls.finder); os.environ.clear(); os.environ.update(cls.env)
        for n in set(sys.modules) - set(cls.mods): sys.modules.pop(n, None)
        sys.modules.update(cls.mods)
        for h, f in cls.handlers: h.setFormatter(f)

    def get(self, path, key=None, **kw):
        q = dict(kw.pop("q", {}));
        if key: q["t"] = key
        return self.c.get(path, query_string=q, **kw)

    def clean(self, text, *bad):
        from html import escape
        from urllib.parse import quote
        for b in bad:
            for f in (b, quote(b), escape(b)): self.assertNotIn(f, text)

    def test_history_with_read_key_never_shows_main_key(self):
        r = self.get("/history", READ); t = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200); self.assertIn("/item?t=" + READ, t); self.clean(t, MAIN)

    def test_history_with_main_key_keeps_working_links(self):
        from urllib.parse import quote
        t = self.get("/history", MAIN).get_data(as_text=True)
        self.assertIn("/item?t=" + quote(MAIN), t); self.assertNotIn(READ, t)

    def test_any_page_that_echoes_the_key_is_cleaned(self):
        r = self.get("/_echo", READ)
        self.assertEqual(r.status_code, 200); self.clean(r.get_data(as_text=True), MAIN)

    def test_other_secrets_never_leave_even_for_owner(self):
        for k in (READ, MAIN):
            t = self.get("/_err", k).get_data(as_text=True)
            self.clean(t, GATE, BOT); self.assertNotIn(BOT[:29], t); self.assertIn("***", t)

    def test_read_key_cannot_change_anything(self):
        for p, q in (("/_bal", {"set": "1"}), ("/_bal", {"reset": "1"}), ("/history", {"tg": "1"}), ("/alerts/test", {}), ("/myip", {}), ("/data/keys", {})):
            self.assertEqual(self.get(p, READ, q=q).status_code, 403, p)
        self.assertEqual(self.c.post("/history", query_string={"t": READ}).status_code, 403)
        self.assertEqual(self.get("/_bal", MAIN, q={"set": "1"}).get_data(as_text=True), "изменено")

    def test_wrong_or_missing_key_is_refused(self):
        for k in (None, "x", READ + "x", MAIN[:-1], ""):
            self.assertEqual(self.get("/history", k).status_code, 403)

    def test_key_in_header_works_with_same_limits(self):
        r = self.get("/history", headers={"X-Key": READ})
        self.assertEqual(r.status_code, 200); self.clean(r.get_data(as_text=True), MAIN)
        self.assertEqual(self.get("/_bal", q={"set": "1"}, headers={"X-Key": READ}).status_code, 403)
        self.assertEqual(self.get("/history", headers={"X-Key": MAIN}).status_code, 200)
        self.assertEqual(self.get("/history", headers={"X-Key": "x"}).status_code, 403)

    def test_all_report_with_read_key(self):
        r = self.get("/all", READ); t = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200); self.clean(t, MAIN); self.assertIn("/history → 200", t)

    def test_browser_does_not_pass_address_to_other_sites(self):
        r = self.get("/history", READ)
        self.assertEqual(r.headers["Referrer-Policy"], "no-referrer"); self.assertEqual(r.headers["Cache-Control"], "no-store")

    def test_log_has_no_keys(self):
        buf = io.StringIO(); h = logging.StreamHandler(buf); h.setFormatter(self.mm._SafeFormatter("%(message)s"))
        lg = logging.getLogger("sec_test"); lg.addHandler(h); lg.propagate = False
        lg.warning('"GET /core?c=BTC&t=%s HTTP/1.1" 200', READ); lg.warning("url /history?t=%s&days=7", MAIN); lg.warning("ключ %s", GATE)
        try: raise RuntimeError(f"https://api.telegram.org/bot{BOT}/sendMessage https://e.io/v2?apikey=ABCDEF123&x=1")
        except RuntimeError: lg.exception("сбой")
        t = buf.getvalue(); self.clean(t, READ, MAIN, GATE, BOT, "ABCDEF123"); self.assertIn("c=BTC&t=***", t)

    def test_telegram_error_does_not_show_bot_key(self):
        mm = self.mm; post, slp = mm.requests.post, mm.time.sleep
        def fail(url, **k): raise mm.requests.ConnectionError(f"HTTPSConnectionPool(host='api.telegram.org', port=443): Max retries exceeded with url: {url[24:]}")
        mm.requests.post = fail; mm.time.sleep = lambda s: None
        try: ok, _, why = mm.tg_send("x", tries=1)
        finally: mm.requests.post, mm.time.sleep = post, slp
        self.assertFalse(ok); self.assertNotIn(BOT[:14], why); self.assertIn("bot***", why)


if __name__ == "__main__":
    unittest.main()
