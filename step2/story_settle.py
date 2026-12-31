"""Итог 21 истории (запись 30.12 15:26 UTC, срок ровно сутки): ждём срока, берём цены Gate и сверяем тем же кодом, что в боте."""
import sys, types, os; os.environ["XST_ON"] = "0"; sys.path.insert(0, "step2")
from lib import *
class App:
    def route(self, *a, **k): return lambda f: f
mm = types.ModuleType("mm_scanner"); mm.app = App(); mm.STATS_TOKEN = ""; sys.modules["mm_scanner"] = mm; xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; sys.modules["xpaper"] = xp
fl = types.ModuleType("flask"); fl.request = None; fl.jsonify = None; sys.modules["flask"] = fl
import xstory_copy as M
d = json.load(open("step2/out/story_now/forecast.json")); T = max(f["T"] for f in d["log"])
def go(tag):
    now = int(time.time()); TK = M.funds(); M.L.update(log=json.loads(json.dumps(d["log"])), loaded=1, base=d["base"]); L = M.L["log"]
    if tag == "промежуточно": [f.update(T=now) for f in L]
    M.settle(TK, now); print("\n", tag, time.strftime("%d.%m %H:%M:%S UTC", time.gmtime(now))); R = []
    for f in L: q = f.get("факт") or {}; R.append(q.get("сбылось")); print(" ", f["c"], f["кто"], "вверх" if f["куда"] > 0 else "вниз", f["p"], q)
    R = [r for r in R if r is not None]; print("сбылось", sum(R), "из", len(R)); return L
go("промежуточно")
while time.time() < T+20: time.sleep(min(60, max(1, T+20-time.time())))
json.dump(go("итог"), open("step2/out/story_settle/result.json", "w"), ensure_ascii=False)
