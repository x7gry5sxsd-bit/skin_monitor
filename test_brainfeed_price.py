"""Запись вперёд хранит цену (30.12). Без сети: биржи подменены."""
import os, sys, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "research"))
import job_brainfeed as F

class Price(unittest.TestCase):
    def snap(self, last):
        def get(u, params=None, **k):
            if u.endswith("/contracts"): return [{"name": "PEPE_USDT", "quanto_multiplier": "1"}]
            if u.endswith("/futures/usdt/tickers"): return [{"contract": "PEPE_USDT", "last": last, "mark_price": "0.0000042561", "index_price": "0.0000042550", "volume_24h_quote": "5000000"}]
            return []
        with mock.patch.object(F.K, "get", get), mock.patch.object(F, "news", lambda now: ([], {})), mock.patch.object(F, "gj", lambda *a, **k: None), mock.patch.object(F.S, "post", side_effect=OSError):
            return F.snapshot(["PEPE_USDT"], int(time.time()), {})
    def test_price_is_exact(self):
        d = self.snap("0.0000042557"); m = d["монеты"]["PEPE_USDT"]
        self.assertEqual(m["цена"], 0.0000042557); self.assertEqual(m["марк"], 0.0000042561); self.assertEqual(m["индекс"], 0.000004255)
        self.assertLess(abs(m["цена_t"] - time.time()), 60); self.assertEqual(d["_рынок"]["с_ценой"], 1)
        self.assertEqual(m["оборот_сутки_млн"], 5.0)
    def test_no_price_no_field(self):
        d = self.snap("0"); self.assertNotIn("цена", d["монеты"]["PEPE_USDT"]); self.assertEqual(d["_рынок"]["с_ценой"], 0)

if __name__ == "__main__": unittest.main()
