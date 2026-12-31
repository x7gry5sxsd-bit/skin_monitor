"""Тесты xdeal: страница, слова, Telegram не больше восьми в день, ответы на первое сообщение, защита ключом. Без сети."""
import os, sys, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["XDEAL_ON"] = "0"; T = 1798740000
def load():
    from flask import Flask
    mm = types.ModuleType("mm_scanner"); mm.app = Flask("deal"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = {"xdeal"}; mm.tg_send = lambda *a, **k: (True, 1, ""); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}; sys.modules.update(mm_scanner=mm, xpaper=xp); [sys.modules.pop(k, None) for k in ("xdeal", "xsay")]
    try: import xdeal as M
    finally: [sys.modules.pop(k, None) for k in ("xdeal", "xsay")]; [sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v) for k, v in old.items()]
    return M, mm
def G(i="1-AAA-1", t=T - 60, **k): return {"id": i, "w": 1, "c": i.split("-")[1], "s": -1, "t": t, "px": 2.5, "сейчас": 2.4, "почему": "за сутки вошли 60% всех <позиций>", "причина": "новички, вниз", "флаги": [], "горит": [], "приборы": ["приток людей за час в 1.1 раза к обычному"], "кругом": {"вошли": 60, "толпа": 1.3, "стакан": "↓"}, "тг": True, "доля": 1.0, "счёт": {"держать": .038, "стоп": .038, "живая": .038, "раз в минуту": .038}, "осталось_ч": 23.9, **k}
FLAG = {"t": T, "доля": .5, "px": 2.55, "почему": "толпа встала рядом с нами: толпа сдвинулась на 12%", "ход": -.02}
A = lambda n, x: {"n": n, "сумма": n * x, "плюс": n // 2, "худший": -.3, "дни": {"2026-12-31": [n, n * x]}}
def D(o=(), c=(), s=None, t=T): return {"t": t, "монет": 101, "круг": 1.02, "решение": 1801699200, "открытые": list(o), "закрытые": list(c), "счёт": s or {}, "причины": {"1": "новички, вниз"}, "сбои": {}}
class Deal(unittest.TestCase):
    def setUp(s): s.M, s.mm = load(); s.M.ON = True; s.c = s.mm.app.test_client(); s.out = []; s.post = lambda t, r=None: s.out.append((t, r)) or len(s.out)
    def get(s, u): return s.c.get(u + "?t=S").get_data(True)
    def test_locked(s): [s.assertEqual(s.c.get(u).status_code, 403) for u in ("/deal", "/deal/brief", "/deal/log")]
    def test_empty(s): s.assertIn("не прочитана", s.get("/deal")); s.assertFalse(s.M.step({}))
    def test_page(s):
        s.M.step(D([G(флаги=[FLAG], горит=["толпа встала рядом"], доля=.5)], [], {"все": {"держать": A(10, .01), "живая": A(10, -.002)}, "1": {"держать": A(10, .01)}}), T, s.post); t = s.get("/deal")
        [s.assertIn(w, t) for w in ("AAA вниз", "уменьшили вдвое", "+3,80%", "&lt;позиций&gt;", "Горит", "+1,00%", "−0,20%", "1 из 1", "+1,00 $", "Без живого выхода", "новички, вниз", "04.02.2027")]; s.assertIn("AAA вниз от 2,5", s.get("/deal/brief")); s.assertEqual(s.c.get("/deal/log?t=S").get_json()["запись"]["монет"], 101)
    def test_three_messages(s):
        g = G(); s.assertTrue(s.M.step(D([g]), T, s.post)); s.M.step(D([g]), T + 20, s.post); s.assertEqual(len(s.out), 1); s.assertIn("Бумага, гипотеза", s.out[0][0]); s.assertIn("вниз, 24 часа", s.out[0][0])
        g = G(флаги=[FLAG, FLAG]); s.M.step(D([g], t=T + 40), T + 40, s.post); s.M.step(D([g], t=T + 60), T + 60, s.post); s.assertEqual(len(s.out), 2); s.assertEqual(s.out[1][1], 1); s.assertIn("уменьшили вдвое", s.out[1][0])
        e = G(T=T + 86400, выход=2.6, итог={"держать": -.05, "стоп": -.05, "живая": -.01, "раз в минуту": -.01}); s.M.step(D([], [e], t=T + 86400), T + 86400, s.post); s.M.step(D([], [e], t=T + 86420), T + 86420, s.post); s.assertEqual(len(s.out), 3); s.assertIn("Выход помог", s.out[2][0]); s.assertEqual(s.out[2][1], 1)
    def test_quiet_without_mark(s): s.M.step(D([G(тг=False)]), T, s.post); s.assertEqual(s.out, [])
    def test_late_entry_silent(s): s.M.step(D([G(t=T - 3600)]), T, s.post); s.assertEqual(s.out, [])
    def test_day_limit(s): s.M.step(D([G(f"1-C{i}-1") for i in range(12)]), T, s.post); s.assertEqual(len(s.out), 8); s.M.step(D([G("1-NEW-1", t=T + 86400)], t=T + 86400), T + 86400, s.post); s.assertEqual(len(s.out), 9)
    def test_stale_record_silent(s): s.M.step(D([G()], t=T - 7200), T, s.post); s.assertEqual(s.out, []); s.assertIn("молчит", s.M.status(T))
if __name__ == "__main__": unittest.main()
