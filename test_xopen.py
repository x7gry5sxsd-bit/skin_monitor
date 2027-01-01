"""Тесты xopen: по умолчанию выключен, подмена и откат, объявления Binance, список рынков Upbit, RSS, страница. Без сети."""
import os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.pop("XOPEN", None)
from flask import Flask
class R:
    def __init__(s, j=None, b=b"", c=200): s.j, s.content, s.status_code = j, b, c
    def json(s): return s.j
def load():
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("open"); mm.STATS_TOKEN = "S"; old = sys.modules.get("mm_scanner"); sys.modules["mm_scanner"] = mm; sys.modules.pop("xopen", None)
    try: import xopen as M
    finally: sys.modules.pop("xopen", None); sys.modules.pop("mm_scanner", None) if old is None else sys.modules.__setitem__("mm_scanner", old)
    return M, mm
class Open(unittest.TestCase):
    def setUp(s): s.M, s.mm = load()
    def net(s, f): s.M.S.get = lambda u, **k: f(u, k.get("params") or {})
    def test_off_by_default(s): s.assertFalse(s.M.ON); s.assertEqual(s.M.L["заменено"], []); j = s.mm.app.test_client().get("/open?t=S").get_json(); s.assertFalse(j["включено"]); s.assertEqual(len(j["что_заменит"]), 6); s.assertEqual(s.mm.app.test_client().get("/open").status_code, 403)
    def test_patch_and_back(s):
        m = types.ModuleType("xbdl"); f = m.posts = lambda: ["пост"]; old = sys.modules.get("xbdl"); sys.modules["xbdl"] = m
        try: s.M.patch(); s.assertEqual(m.posts(), []); s.assertEqual(s.M.L["заменено"], ["xbdl.posts"]); s.M.unpatch(); s.assertIs(m.posts, f); s.assertEqual(s.M.L["заменено"], [])
        finally: sys.modules.pop("xbdl"); old and sys.modules.__setitem__("xbdl", old)
    def test_binance(s):
        s.net(lambda u, p: R({"data": {"catalogs": [{"articles": [{"id": p["catalogId"], "title": f"Binance Will List {p['catalogId']}", "releaseDate": 1798848000000}]}]}})); a = s.M.ann_binance(); s.assertEqual(len(a), 3); s.assertEqual(a[0][1], 1798848000); s.assertEqual(s.M.new_listings(), [("cms48", "Binance Will List 48")]); s.assertEqual(s.M.new_listings("other"), [])
        s.net(lambda u, p: R(c=451)); s.assertRaises(RuntimeError, s.M.cms); s.assertEqual(s.M.L["ответы"]["Binance"]["ответ"], "HTTP 451")
    def test_upbit(s):
        B = [{"market": f"KRW-C{i}", "market_event": {"warning": False}} for i in range(20)]; s.net(lambda u, p: R(B)); s.assertEqual(s.M.upbit_items(1000)[0], [])
        N = [dict(x, market_event={"warning": x["market"] == "KRW-C3"}) for x in B[:19]] + [{"market": "KRW-NEW"}]; s.net(lambda u, p: R(N)); e, _ = s.M.upbit_items(1060); s.assertEqual([x["title"] for x in e], ["(C19) KRW 거래지원 종료 안내", "(NEW) KRW 신규 거래지원 안내", "(C3) KRW 거래 유의 종목 지정 안내"]); s.assertEqual(len({x["id"] for x in e}), 3)
        s.net(lambda u, p: R(N[:5])); s.assertEqual(len(s.M.upbit_items(1120)[0]), 3); s.assertEqual(len(s.M.L["upbit"]), 20)           # обрезанный ответ не снимает рынки
        s.net(lambda u, p: R(c=429)); s.assertIsNone(s.M.upbit_items(1180)[0])
    def test_rss(s):
        x = b"\n<rss><channel><item><title>A &amp; B</title><link>http://a</link><pubDate>Fri, 01 Jan 2027 10:00:00 +0000</pubDate></item></channel></rss>"; n = []; s.net(lambda u, p: n.append(u) or R(b=x if "u.today" not in u else b"<html")); o = s.M.rss_items(); s.assertEqual(len(o), len(s.M.RSS) - 1); s.assertEqual((o[0]["title"], o[0]["ts"]), ("A & B", 1798797600)); k = len(n); s.M.rss_items(); s.assertEqual(len(n), k)
    def test_signatures(s):
        """функции, которые подменяю, есть в модулях на своих местах"""
        H = os.path.dirname(os.path.abspath(__file__)); [s.assertIn(f"def {f}(", open(os.path.join(H, m + ".py"), encoding="utf-8").read(), m) for m, f, _ in s.M.PLAN]
if __name__ == "__main__": unittest.main()
