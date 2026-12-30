"""Истории прямо сейчас: тот же код, что пойдёт в бота, на живых данных Gate. Прогнозы пишутся до исхода."""
import sys, types, os; os.environ["XST_ON"] = "0"; sys.path.insert(0, "step2")
from lib import *
class App:
    def route(self, *a, **k): return lambda f: f
mm = types.ModuleType("mm_scanner"); mm.app = App(); mm.STATS_TOKEN = ""; sys.modules["mm_scanner"] = mm; xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; sys.modules["xpaper"] = xp
fl = types.ModuleType("flask"); fl.request = None; fl.jsonify = None; sys.modules["flask"] = fl
import xstory_copy as M
now = int(time.time()); h = now//3600*3600; TK = M.funds(); ct_ = {x["name"][:-5] for x in contracts()}; vol = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; cs = sorted((c for c in ct_ if c in TK), key=lambda c: -vol.get(c, 0))[:220]
def cd(c): k = gcandles(c+"_USDT", "1h", h-730*3600, h-1); T = sorted(t for t in k if t < h); return c, {"t": T, "o": [k[t][0] for t in T], "h": [k[t][1] for t in T], "l": [k[t][2] for t in T], "c": [k[t][3] for t in T], "v": [k[t][4] for t in T]}
C = {c: d for c, d in (x for x in pmap(cd, cs, 8) if x) if len(d["t"]) >= 720 and d["t"][-1] >= h-7200}; print("монет со свечами", len(C)); M.L.update(log=[], loaded=1); M.L["xx"] = 0
print("шаг", M.step(now, C, TK, gap=.05), M.L.get("err"), "ошибок сети", M.L.get("err_n")); F = M.L["now"]; print("время", time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(now)), "монет в расчёте", len(F), collections.Counter(f["кто"] for f in F.values())); print(M.brief()); N = [x for x in get(f"{G}/futures/usdt/contracts") if x.get("in_delisting")]; print("\nGate закрывает фьючерс:", [x["name"][:-5] for x in N])
for w in ("новички", "старожилы", "платящие шорты", "запертые лонги", "запертые шорты", "усталые держатели"):
    v = [c for c in M.ordered() if F[c]["кто"] == w][:12]; print("\n##", w)
    for c in v: print("  ", c, {k: F[c].get(k) for k in ("новых_за_сутки", "размах", "ход24", "толпа", "фандинг_сутки", "боль_лонгов", "боль_шортов", "вход_лонгов", "заперты_шорты", "счёт", "px", "опасность", "опасность_p", "фаза", "возраст_вспышки", "ускорение", "ход7д", "покупки", "рост_ОИ")}, "оборот млн", round(vol[c]/1e6, 1)); 
    if v: print("   →", M.words(M.tell(v[0], now)))
ph = [(F[c]["фаза"], c, F[c]["возраст_вспышки"], F[c]["кто"], round(F[c]["ход24"], 3)) for c in F if F[c]["фаза"]]; print("\nвспышки:", sorted(ph)); [print("\n", M.words(M.tell(c, now))) for c in M.ordered()[:12]]
json.dump({"t": now, "base": M.L["base"], "log": M.L["log"]}, open("step2/out/story_now2/forecast.json", "w"), ensure_ascii=False)
