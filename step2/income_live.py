"""Ответы страницы прямо сейчас: код бота (xstory + xany) на живых данных Gate. Пишутся до исхода."""
import sys, types, os; os.environ["XST_ON"] = os.environ["XANY_ON"] = "0"; sys.path.insert(0, "step2")
from lib import *
class App:
    def route(self, *a, **k): return lambda f: f
mm = types.ModuleType("mm_scanner"); mm.app = App(); mm.STATS_TOKEN = ""; sys.modules["mm_scanner"] = mm; xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; sys.modules["xpaper"] = xp; fl = types.ModuleType("flask"); fl.request = None; fl.jsonify = None; sys.modules["flask"] = fl
import xstory_copy as X, xany_copy as M
sys.modules["xstory"] = X; now = int(time.time()); h = now//3600*3600; TK = X.funds(); CT = contracts(); vol = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers")}; cs = sorted((x["name"][:-5] for x in CT), key=lambda c: -vol.get(c, 0))[:185]
def cd(c): k = gcandles(c+"_USDT", "1h", h-731*3600, h-1); T = sorted(t for t in k if t < h); return c, {"t": T, **{q: [k[t][j] for t in T] for j, q in enumerate("ohlcv")}}
C = {c: d for c, d in (x for x in pmap(cd, cs, 8) if x) if len(d["t"]) >= 723 and d["t"][-1] >= h-7200}; X.candles = lambda h_: C; X.L.update(log=[], loaded=1); M.L.update(log=[], loaded=1); print("монет со свечами", len(C)); print("xstory", X.step(now, C, TK, gap=.05), X.L.get("err"), "ошибок сети", X.L.get("err_n")); print("xany", M.step(time.time()), M.L.get("err"))
N_ = M.L["now"]; print("время", time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(M.L["base"][-1]["t"])), "монет", len(N_), "обычных", sum(f["обычный"] for f in N_.values()), "сторона видна у", len(M.seen())); Z = {c: M.tell(c) for c in N_}
print("пустых полей:", {k: sum(f.get(k) is None for f in N_.values()) for k in M.FEAT})
for o in M.seen(): print("  ", M.words(o), "| цена", N_[o["монета"]]["px"], "| место по обороту", cs.index(o["монета"])+1)
print("\nсрез крупных:"); 
for c in cs[:25]:
    if c in Z: print("  ", M.words(Z[c])[:330], "| цена", N_[c]["px"], "|", [(x["срок"], x["обгонит_рынок"], x["уверенность"]) for x in Z[c].get("сроки", [])], "ход24 %+.3f размах %.3f новых %.2f" % (N_[c]["ход24"], N_[c]["размах"], N_[c]["новых_за_сутки"]))
json.dump({"t": now, "base": M.L["base"], "log": M.L["log"], "все": {c: {"s": o["s"], "h": o["h"], "куда": o["куда"], "p": o.get("вероятность")} for c, o in Z.items()}}, open("step2/out/income_live/forecast.json", "w"), ensure_ascii=False)
