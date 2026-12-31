# Живой прогон xbest на настоящих ценах, без ключей и без сообщений. Binance с американской машины может отказать — тогда путь через Gate.
import sys, types, os, json, time, math
import requests
mm = types.ModuleType("mm_scanner"); mm.app = types.SimpleNamespace(route=lambda *a, **k: (lambda f: f)); mm.TG_ALLOW = set(); mm.sent = []; mm.tg = mm.sent.append; xp = types.ModuleType("xpaper"); fl = types.ModuleType("flask"); fl.request = fl.jsonify = None; sys.modules.update(mm_scanner=mm, xpaper=xp, flask=fl); os.environ["XBEST_ON"] = "0"; sys.path.insert(0, "step2/live")
import xbest as X
now = time.time(); X.L.update(log=[], loaded=1); X.ON = True; G = X.tickers(); print("монет Gate", len(G)); t = time.time(); F = X.from_gate(now, G); print("Gate: монет", len(F), "секунд %.0f" % (time.time()-t)); m = X.market4(F)
for c, f in sorted(F.items(), key=lambda x: -abs(x[1]["r"][-1]))[:6]: print(c, "час %+.1f%%" % (100*math.expm1(f["r"][-1])), "покупки", f["покупки"], X.judge(f, m))
X.L.pop("h", None); t = time.time(); X.step(now if now % 3600 > 45 else now + 45); print("полный круг, секунд %.0f" % (time.time()-t)); print(X.brief()); print("сообщений", len(mm.sent), mm.sent[:1]); print(json.dumps(X.L.get("near"), ensure_ascii=False)); json.dump({k: v for k, v in X.L.items() if k not in ("sym", "other")}, open("step2/out/best_live/state.json", "w"), ensure_ascii=False)
