"""Последний рывок: руки на одних и тех же взлётах, по минутам. PREREG_PUSH.md"""
from helm_lib import *
THR = 1.0005; LM, MKF = .0002, .0005
class Film:
    """минуты взлёта от входа: открытие, верх, низ, конец, фандинг"""
    def __init__(z, X, slip, flat=None):
        z.o, z.h, z.l, z.c = (X[:, i, B0:B0+LIM+1].astype(float) for i in range(4)); cc = ff(X[:, 3, B0-1:B0+LIM+1].astype(float)); z.cf = cc[:, 1:]; z.on = np.where(np.isfinite(z.o), z.o, cc[:, :-1]); z.fu = X[:, 15, B0:B0+LIM+1].astype(float); z.p = z.on[:, 0]; z.n = len(X)
        z.mk, z.lm = (MKF+slip, LM) if flat is None else (flat/2, flat/2)                            # рыночная и лимитная сторона
    def short(z, i, m, P, lim, fee):
        """шорт с минуты m по цене P; lim — исполнились внутри минуты: стоп в ней считаю, тейк нет → итог, минута выхода, чем"""
        h, l, o = z.h[i], z.l[i], z.on[i]; S, T = P*(1+SL), P*(1-TP); a = np.where(h[m:LIM] >= S)[0]; b = np.where(l[m+(1 if lim else 0):LIM] < T)[0]; a = a[0]+m if len(a) else 9999; b = b[0]+m+(1 if lim else 0) if len(b) else 9999
        if a == b == 9999: e = LIM-1; r = z.cf[i, e]/P-1; f = z.mk; w = "срок"
        elif a <= b: e = a; r = max(S, o[a] if a > m else S)/P-1; f = z.mk; w = "стоп"
        else: e = b; r = -TP; f = z.lm; w = "тейк"
        return -r-fee-f+z.fu[i, min(e+1, LIM)]-z.fu[i, m], e, w
    def now(z, i): return z.short(i, 0, z.p[i], False, z.mk)
    def touch(z, i, k, L, a=0): j = np.where(z.h[i, a:L] > z.p[i]*(1+k)*THR)[0]; return j[0]+a if len(j) else -1
    def net(z, i, k, L, miss):
        """заявка на +k, живёт L минут; miss: 0 пропустить, 1 по рынку → итог, исполнена ли, минута входа, чем"""
        j = z.touch(i, k, L)
        if j >= 0: r, e, w = z.short(i, j, z.p[i]*(1+k), True, z.lm); return r, 1, j, w
        if not miss: return 0., 0, -1, "нет"
        r, e, w = z.short(i, L, z.on[i, L], False, z.mk); return r, 0, L, w
    def ride(z, i, g, s, L):
        """лонг с тейком g и стопом s, потом шорт → итог двоих, итог лонга, чем кончился лонг, минута"""
        p = z.p[i]; u = z.touch(i, g, L); d = np.where(z.l[i, :L] <= p*(1-s))[0]; d = d[0] if len(d) else -1
        if d >= 0 and (u < 0 or d <= u): x = min(p*(1-s), z.on[i, d]) if d > 0 else p*(1-s); a = x/p-1-2*z.mk; b = z.short(i, d, x, True, z.mk); return a+b[0], a, "стоп", d, b[2]
        if u >= 0: a = g-z.mk-z.lm; b = z.short(i, u, p*(1+g), True, z.lm); return a+b[0], a, "тейк", u, b[2]
        x = z.on[i, L]; a = x/p-1-2*z.mk; b = z.short(i, L, x, False, z.mk); return a+b[0], a, "срок", L, b[2]
def streak(v, t): r = w = 0; s = [r := r+1 if x <= 0 else 0 for x in np.asarray(v)[np.argsort(t)]]; return max(s) if s else 0
def nobest(v, t, k=5):
    d = collections.defaultdict(float); [d.__setitem__(b//86400, d[b//86400]+a) for a, b in zip(v, t)]; top = set(sorted(d, key=lambda a: -d[a])[:k]); g = np.array([b//86400 not in top for b in t], bool); return float(v[g].mean())
def week(v, t): d = collections.defaultdict(float); [d.__setitem__(b//604800, d[b//604800]+a) for a, b in zip(v, t)]; return min(d.values())
def months(v, t): d = collections.defaultdict(list); [d[DAY(b)[2:7]].append(a) for a, b in zip(v, t)]; return " ".join("%s:%+.1f(%d)" % (k, 100*np.mean(x), len(x)) for k, x in sorted(d.items()))
def arms(F):
    """все постоянные руки: {имя: итог на каждый взлёт}"""
    n = range(F.n); A = {"1 сразу": np.array([F.now(i)[0] for i in n])}; J = {}
    for k in (.005, .01, .02, .03, .05):
        for L in (15, 60, 240):
            for miss in (0, 1): q = [F.net(i, k, L, miss) for i in n]; nm = f"+{100*k:g}%, {L} мин, {'по рынку' if miss else 'пропуск'}"; A["2 "+nm] = np.array([a[0] for a in q]); A["смесь "+nm] = .5*A["1 сразу"]+.5*A["2 "+nm]; J["2 "+nm] = J["смесь "+nm] = np.array([a[1] for a in q])
    for g in (.005, .01):
        for s in (.005, .01, .02, .03, .05):
            for L in (15, 60, 240): q = [F.ride(i, g, s, L) for i in n]; nm = f"3 тейк {100*g:g}%, стоп {100*s:g}%, {L} мин"; A[nm] = np.array([a[0] for a in q]); J[nm] = np.array([a[2] == "тейк" for a in q]); J[nm+"|лонг"] = np.array([a[1] for a in q])
    return A, J
def row(nm, v, b, t, ok=None):
    d = v-b; m, T = tt(d, t); return "%-44s на взлёт %+.2f%% | прибавка %+.2f п.п. (t %+.1f), без 5 лучших дней %+.2f | худшая неделя %+.0f%%, серия убытков %d, в плюсе %.0f%s" % (nm, 100*v.mean(), 100*m, T, 100*nobest(d, t), 100*week(v, t), streak(v, t), 100*(v > 0).mean(), " | сработала у %.0f из 100" % (100*ok.mean()) if ok is not None else ""), (m, T)
