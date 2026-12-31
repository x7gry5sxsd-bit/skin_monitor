# Двигатель любопытства на настоящих свечах Gate: трое суток по часам, как если бы он уже жил. Без ключей и сообщений.
from lib import *
import types, random
mm = types.ModuleType("mm_scanner"); mm.app = types.SimpleNamespace(route=lambda *a, **k: (lambda f: f)); xp = types.ModuleType("xpaper"); fl = types.ModuleType("flask"); fl.request = fl.jsonify = None; sys.modules.update(mm_scanner=mm, xpaper=xp, flask=fl); os.environ["XCURIO_ON"] = "0"; sys.path.insert(0, "step2/live")
import xcurio as X
H = int(time.time())//3600*3600; cr = {x["name"] for x in contracts()}; T = [x for x in get(f"{G}/futures/usdt/tickers") if x["contract"] in cr and float(x["volume_24h_quote"]) >= 3e5]; T = sorted(T, key=lambda x: -float(x["volume_24h_quote"]))[:260]; print("монет", len(T))
def one(x): r = gcandles(x["contract"], "1h", H-810*3600, H-3600); k = sorted(t for t in r if t < H); return x["contract"][:-5], dict(t=k, c=[r[t][3] for t in k], v=[r[t][4] for t in k])
C = dict(pmap(one, T, 8)); random.seed(5); X.L["loaded"] = 1; X.ON = True; t0 = time.time()
for a in range(72, -1, -1):
    h = H-a*3600; D = {}
    for c, d in C.items():
        n = sum(t < h for t in d["t"][-80:])+len(d["t"])-min(80, len(d["t"]))
        if n >= 700 and d["t"][n-1] == h-3600: D[c] = {k: d[k][max(0, n-721):n] for k in d}
    X.step(h+600, D, 0)
print("секунд на обход %.1f" % ((time.time()-t0)/73)); print(X.status()); print(X.honest()); print(X.brief())
print("\nжили экзаменом:"); [print(q["id"], q["ответ"], q.get("живой_итог"), "живых", len(q["живые"])) for q in X.L["очередь"] if q["статус"] in ("живой экзамен", "держится вживую")]
print("\nпричины закрытия", collections.Counter(d["почему"].split(":")[0] for d in X.L["закрыто"].values())); json.dump({k: X.L.get(k) for k in X.KEEP}, open("step2/out/curio_live/state.json", "w"), ensure_ascii=False)
