# Сверка живого модуля с расчётом: xbest считает ноябрь 2026 час за часом из тех же свечей и должен найти те же события.
from best_atoms import *
import types, importlib.util, json, collections
mm = types.ModuleType("mm_scanner"); mm.app = types.SimpleNamespace(route=lambda *a, **k: (lambda f: f)); mm.TG_ALLOW = set(); xp = types.ModuleType("xpaper"); sys.modules.update(mm_scanner=mm, xpaper=xp); fl = types.ModuleType("flask"); fl.request = fl.jsonify = None; sys.modules.setdefault("flask", fl); os.environ["XBEST_ON"] = "0"; sys.path.insert(0, "step2/live")
import xbest as X
nm, P, W, Q, G2, cf = setup(); lc, ok, b, q = Q["lc"], Q["ok"], Q["b"], np.nan_to_num(P["q"]); end = (ts(2026, 12, 1)-T0)//3600; cl = np.exp(ffill(lc)); o = set(); seen = {}
for t in range((ts(2026, 6, 1)-T0)//3600, end-76):
    I = np.where(ok[:, t])[0]; F = {}
    for i in I:
        f = X.shape(cl[i, t-174:t+1].tolist(), q[i, t-174:t+1].tolist(), (np.nan_to_num(b[i, t-174:t+1])*q[i, t-174:t+1]).tolist())
        if f: F[nm[i]] = f
    if len(F) < 20: continue
    m = X.market4(F)
    for c, f in F.items():
        k, z = X.judge(f, m)
        if k and k.startswith("взлёт") and t-seen.get(c, -99) >= 24: seen[c] = t; o.add((c, int(T0//3600+t)))
E = {(x[0], x[1]) for x in json.load(open("step2/out/bfor_new/ev.json"))["вниз|без покупателей|6"] if x[2] >= math.log(1.09) and ts(2026, 6, 1) <= x[1]*3600 < ts(2026, 12, 1)-76*3600}; e = {}
near = lambda a, B: any((a[0], a[1]+d) in B for d in range(-24, 25)); print("модуль", len(o), "расчёт", len(E), "точно совпали", len(o & E), "| из расчёта не нашёл в пределах суток", sorted(x for x in E if not near(x, o)), "| лишние", sorted(x for x in o if not near(x, E)))
