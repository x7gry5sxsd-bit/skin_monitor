"""Тесты карты перевеса xreg: реестр и живой счёт, сходимость с историей, итог охоты → тихая бумага, размер «было бы так»,
страница /map и разделы сводки; без итога охоты — «в работе», а не ошибка."""
import importlib.util, os, sys, time, types, unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from test_xcore import load


def load_reg(mm):
    spec = importlib.util.spec_from_file_location("xreg_t", os.path.join(ROOT, "xreg.py"))
    M = importlib.util.module_from_spec(spec)
    old = {k: sys.modules.get(k) for k in ("mm_scanner", "xpaper")}
    xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: [] if k.get("fetch") else None
    sys.modules.update({"mm_scanner": mm, "xpaper": xp}); os.environ["XRG_ON"] = "0"
    try: spec.loader.exec_module(M)
    finally:
        os.environ.pop("XRG_ON", None)
        for k, v in old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    M.ON = True
    return M


HUNT = {"t": int(time.time()) - 3600, "проверок_всего": 247, "порог_t": 3.72, "источники": {"okx": "900 объявлений", "upbit": "не отвечает"},
        "отчёт": {"новых_событий": 3, "новые_вердикты": ["F01 1 дн: ❌ провалена на поиске", "F02 7 дн: ✅ прошла"], "на_бумагу": ["F02 OKX: делистинг фьючерса, 7 дн"],
                  "в_копилке": ["F03: ⏳ копим"]},
        "гипотезы": [{"id": "F02", "если": "OKX: делистинг фьючерса или свопа", "то": "шорт", "сторона": -1, "статус": "доказан",
                      "вердикты": {"24": "❌ провалена", "168": "✅ прошла: закрытые 30% +5%"},
                      "свежие": [{"c": "AAA", "t": time.time() - 7200, "title": "OKX to delist AAA swap"}], "события": [1, 2]},
                     {"id": "F03", "если": "OKX: снижение плеча", "то": "шорт", "сторона": -1, "статус": "кандидат", "вердикты": {"24": "⏳ копим"}}]}


class Reg(unittest.TestCase):
    def setUp(self):
        X, self.mm = load("xcore", {"XCO_ON": "0"})
        self.R = load_reg(self.mm)
        now = time.time()
        up = types.ModuleType("xupbit"); up.L = {"pos": {"BNB": {"mode": "live", "n": 10, "cs": 0.01, "px": 600}}, "done":
            [{"kind": "listing", "mode": "live", "px": 1.0, "exit": 0.85, "pnl": 6.0, "t_close": now - 100, "coin": "Z"} for _ in range(6)]
            + [{"kind": "pump", "mode": "live", "px": 1.0, "exit": 1.05, "pnl": -3.0, "t_close": now - 86400 * 3, "coin": "Y"} for _ in range(12)]}
        dy = types.ModuleType("xdaily"); dy.L = {"cap": 870.0}
        ps = types.ModuleType("xpsy"); ps.L = {"world": [{"fng": 6}]}
        X.L.update({"view": {}, "done": []})
        X.path = lambda c, t0, H: [(1.0, 1, 1, 1.0)] + [(1.0, 1, 1, 0.9)] * (H - 1)
        self.mods = {"xupbit": up, "xdaily": dy, "xpsy": ps, "xcore": X}
        self.old = {k: sys.modules.get(k) for k in self.mods}
        sys.modules.update(self.mods)

    def tearDown(self):
        for k, v in self.old.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v

    def test_live_vs_history(self):
        T = {r["id"]: r for r in self.R.table()}
        self.assertEqual(T["K-LIST"]["живое"]["режим"], "живой")
        self.assertIn("рано", T["K-LIST"]["сходится"])                             # 6 из 10
        self.assertTrue(T["K-PUMP"]["сходится"].startswith("🔴"))                   # живое в минусе при плюсе на истории
        self.assertEqual(T["K-PUMP"]["риск_было_бы_%"], 0.5)                        # доказан (17.12), живых < 20
        self.assertEqual(T["OKNO"]["статус"], "провален"); self.assertEqual(T["OKNO"]["риск_было_бы_%"], 0)
        self.assertTrue(any("K-PUMP" in d for d in self.R.decisions(self.R.table(), time.time())))

    def test_sizing_skew(self):
        s = self.R.sizing(time.time())
        self.assertEqual(s["перекос_предел_%"], 100)                                # страх 6 < 15
        self.assertEqual(s["шорты_$"], 60); self.assertTrue(s["перекос_ок"])
        self.assertEqual(s["день_$"], 36.0)

    def test_hunt_to_paper(self):
        R = self.R
        class Resp:
            status_code = 200
            def json(self): return HUNT
        R.requests = types.SimpleNamespace(get=lambda *a, **k: Resp())
        now = time.time()
        R.hunt_fetch(now); R.hunt_paper(now)
        self.assertNotIn("события", R.L["hunt"]["гипотезы"][0])                   # тяжёлое в память не берём
        self.assertEqual(len(R.L["paper"]), 1); self.assertEqual(R.L["paper"][0]["id"], "F02/168")
        R.hunt_paper(now); self.assertEqual(len(R.L["paper"]), 1)                  # без повторов
        R.hunt_paper(now + 9 * 86400); self.assertAlmostEqual(R.L["paper"][0]["итог"], 0.096, 3)
        T = {r["id"]: r for r in R.table()}
        self.assertEqual(T["F02"]["статус"], "доказан"); self.assertEqual(T["F02"]["живое"]["n"], 1)
        txt = " ".join(R.discovery_text(now))
        self.assertIn("легли на бумагу", txt); self.assertIn("F01 1 дн", txt)

    def test_no_hunt_yet_and_404(self):
        R = self.R
        class Resp:
            status_code = 404
            def json(self): return {}
        R.requests = types.SimpleNamespace(get=lambda *a, **k: Resp())
        R.hunt_fetch(time.time())
        self.assertIn("ещё не прошла", R.L["hunt_err"])
        self.assertIn("ещё не прошла", " ".join(R.discovery_text()))

    def test_map_page_and_daily(self):
        cl = self.mm.app.test_client()
        self.assertEqual(cl.get("/map").status_code, 403)
        b = cl.get("/map", query_string={"t": "S"}).get_data(as_text=True)
        for w in ("Карта перевеса", "Ваши решения", "Реестр сигналов", "Доказано", "Провалено", "было бы", "В работе"):
            self.assertIn(w, b)
        self.assertIn("K-LIST", cl.get("/reg", query_string={"t": "S"}).get_data(as_text=True))
        self.assertIn("Доказано", cl.get("/reg/brief", query_string={"t": "S"}).get_data(as_text=True))
        d = self.R.daily_sections()
        self.assertTrue(d["реестр"][0].startswith("ДОКАЗАН")); self.assertTrue(d["решения"])
        self.assertTrue(any("K-PUMP" in x for x in d["живое"]))

    def test_daily_has_discovery(self):
        D, _ = load("xdaily", {"XDY_ON": "0"})
        old = sys.modules.get("xreg"); sys.modules["xreg"] = self.R
        self.R.requests = types.SimpleNamespace(get=lambda *a, **k: (_ for _ in ()).throw(OSError("нет сети")))
        try:
            txt = D.build()
        finally:
            if old is None: sys.modules.pop("xreg", None)
            else: sys.modules["xreg"] = old
        for w in ("9. Отчёт открытий за сутки", "10. Реестр сигналов", "11. Живые сигналы", "Мои решения", "0. НАПРАВЛЕНИЕ"):
            self.assertIn(w, txt)
        self.assertLess(txt.index("0. НАПРАВЛЕНИЕ"), txt.index("1. Здоровье"))           # первым блоком

    def test_dir_text(self):
        R = self.R
        R.L["dir"] = {"t": int(time.time()), "порог_t": 3.99, "проверок_всего": 723, "проверено_этой_ночью": ["D01", "D02"],
                      "осталось_в_каталоге": 20, "перебор": {"пар": 400}, "куда": {"эпизодов": 5000, "признаки": [
                          {"признак": "oi24", "поиск_z": 3.1, "закрытые_z": 1.2}]},
                      "отчёт": {"прошли": [], "кандидаты": ["D04"], "куда_прошли": []}}
        t = " ".join(R.dir_text())
        self.assertIn("Новых доказанных предсказателей направления нет", t); self.assertIn("D04", t); self.assertIn("oi24", t)

    def test_watch_events_and_instant_paper(self):
        R = self.R; now = time.time(); t_ann = now - 600
        class Resp:
            def __init__(self, d): self.d = d; self.status_code = 200
            def json(self): return self.d
        def get(url, params=None, **k):
            if "contracts" in url: return Resp([{"name": f"C{i}_USDT"} for i in range(120)] + [{"name": "AAA_USDT"}])
            if "announcement-types" in url: return Resp({"data": [{"annType": "announcements-delistings"}]})
            if "okx.com" in url: return Resp({"data": [{"details": [{"pTime": str(int(t_ann * 1000)), "title": "OKX to delist AAA perpetual swap"},
                                                                    {"pTime": str(int(t_ann * 1000)), "title": "OKX to delist ZZZ perpetual swap"}]}]})
            if "upbit" in url: return Resp({"data": {"notices": [{"listed_at": "2020-01-01T00:00:00+09:00", "title": "[거래] 거래지원 종료 안내 (AAA)"}]}})
            if "registry.json" in url: return Resp(HUNT)
            raise OSError(url)
        R.requests = types.SimpleNamespace(get=get)
        xd = types.ModuleType("xdelist")                                                   # Upbit — через xdelist (API или Telegram)
        xd.fetch = lambda: ([{"title": "[거래] 거래지원 종료 안내 (AAA)", "listed_at": "2020-01-01T00:00:00+09:00"},
                             {"title": "[거래] 유의 종목 지정 안내 (C7)", "listed_at": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(now - 300))}], "ок (Telegram)")
        xd.ts_of = lambda x: __import__("datetime").datetime.fromisoformat(x["listed_at"]).timestamp()
        self.old.setdefault("xdelist", sys.modules.get("xdelist")); sys.modules["xdelist"] = xd
        R.watch(now)
        self.assertEqual(R.L["upbit_via"], "ок (Telegram)")
        self.assertEqual(sorted((e["h"], e["c"]) for e in R.L["events"]), [("F02", "AAA"), ("F06", "C7")])  # ZZZ без перпа, старое — мимо
        R.watch(now + 10); self.assertEqual(len(R.L["events"]), 2)                       # опрос не чаще раза в 3 мин
        R.L["watch_t"] = 0; R.watch(now + 400); self.assertEqual(len(R.L["events"]), 2)  # без дублей
        R.hunt_fetch(now); R.hunt_paper(now)
        p = [x for x in R.L["paper"] if x["c"] == "AAA"]
        self.assertEqual(len(p), 1)                                                      # событие из слежки и из ночного — одна сделка
        t_first = min(int(t_ann), int(HUNT["гипотезы"][0]["свежие"][0]["t"]))               # раннее из двух источников
        e0 = (t_first + 3600) // 3600 * 3600
        self.assertEqual(p[0]["t0"], e0 + 3600); self.assertEqual(p[0]["H"], 168)        # вход как на истории (≥ 1 ч после объявления)
        b = self.mm.app.test_client().get("/map", query_string={"t": "S"}).get_data(as_text=True)
        self.assertIn("Слежка за объявлениями", b); self.assertIn("AAA", b)

    def test_alias_f09_from_f07_events_and_binance(self):
        R = self.R; now = time.time()
        R.L["hunt"] = {"t": int(now), "гипотезы": [{"id": "F09", "если": "Upbit ввод/вывод → шорт", "сторона": -1,
                                                     "вердикты": {"72": "✅ прошла"}}]}
        R.L["events"] = [{"h": "F07", "c": "AAA", "t": int(now) - 600, "title": "입출금 중단 (AAA)"}]
        R.hunt_paper(now)
        self.assertEqual([(p["id"], p["c"]) for p in R.L["paper"]], [("F09/72", "AAA")])
        self.assertEqual(R.classify("binance", "binance", "Binance Futures Will Update Leverage & Margin Tiers of USDⓈ-M AAAUSDT"), "F11")
        self.assertEqual(R.tickers("binance", "Will Delist USDⓈ-M AAAUSDT Perpetual", {"AAA"}), ["AAA"])
        self.assertFalse(any("Не открывать новые шорты" in d for d in R.decisions(R.table(), now)))   # владелец ответил 17.12

    def test_idle_modules_only_project(self):
        self.assertNotIn("xml", self.R.idle_modules())


if __name__ == "__main__":
    unittest.main()
