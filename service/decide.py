"""«РЕШЕНИЕ» на бумаге: один счёт, одно решение в день, правила в PREREG_DECIDE.md. Открытые данные Gate, без ключей биржи и без сделок.
Запуск: decide.py once — один проход; decide.py loop — проход каждые 10 минут до конца части. Состояние — ветка claude/decide-state."""
import json, math, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
G = "https://api.gateio.ws/api/v4/futures/usdt"; S = requests.Session(); S.headers["User-Agent"] = "skin_monitor paper research"; S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16))
BR, ST, DAY = "claude/decide-live", "claude/decide-state", 86400; START, END = 1798763400, 1809129600          # 01.01.2027 … решение о счёте 01.05.2027
RISK, SLOTS, CAP, K, COST, VMIN, AGE = .01, 5, .5, 3., .002, 1e6, 60; VER = 2; SKIP = {"USDC", "FDUSD", "USDE", "USD1", "DAI", "TUSD", "EUR", "GBP", "PAXG", "XAUT", "XAU", "XAG", "BTCDOM", "ALL", "DEFI"}; NOTE = {}
# прибор: знак (куда помогает вверх), вес на старте, имя. Вес 0 — на истории не помог, слушаем тенью
INS = {"сила": (1, 1., "Сила: рост за 30 дней среди всех"), "спокойствие": (-1, 1., "Спокойствие: дневной размах меньше, чем у других"), "фандинг": (-1, 1., "Фандинг: за рост платят меньше других"), "покупки": (1, 1., "Покупки: берут по рынку чаще других"),
       "приток 7д": (1, 0., "Приток людей за неделю"), "приток 1д": (1, 0., "Приток людей за сутки"), "толпа": (-1, 0., "Толпа стоит в лонге"), "сдвиг толпы": (-1, 0., "Толпа переходит в лонг")}
f = lambda x: float(x or 0)
def js(u, tries=3, **q):
    for i in range(tries):
        try:
            r = S.get(f"{G}/{u}", params=q, timeout=15)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
        except Exception: pass
        time.sleep(1.5*(i+1))
    NOTE["Gate не ответил"] = NOTE.get("Gate не ответил", 0)+1; return None
def pmap(fn, L):
    with ThreadPoolExecutor(12) as ex: return list(ex.map(fn, L))

# ───────────── данные ─────────────
def days(c, T, n=130):
    """дневные свечи до закрытия T (не включая): [t, o, h, l, c, оборот $]"""
    a = [x for x in js("candlesticks", contract=c+"_USDT", interval="1d", limit=n) or [] if int(x["t"]) < T and int(x["t"]) % DAY == 0]; return np.array([[int(x["t"]), f(x["o"]), f(x["h"]), f(x["l"]), f(x["c"]), f(x.get("sum"))] for x in a]) if a else np.zeros((0, 6))
def look(c, A, T):
    """приборы монеты на закрытии T; None — не в игре"""
    if len(A) < AGE or A[-1, 0] != T-DAY or (np.diff(A[:, 0]) != DAY).any() or A[-30:, 5].mean() < VMIN: return None
    h, l, c_ = A[:, 2], A[:, 3], A[:, 4]; r = np.diff(np.log(c_)); sma = c_[-50:].mean(); r30 = math.log(c_[-1]/c_[-31]); s = float(np.clip(math.sqrt(np.mean(r[-30:]**2)), .01, .5)); H, L = h[-51:-1].max(), l[-51:-1].min()
    return dict(c=c, px=c_[-1], sma=sma, r30=r30, s=s, up=bool(c_[-1] > sma and r30 > 0), dn=bool(c_[-1] < sma and r30 < 0), bu=bool(c_[-1] > H and c_[-1] > sma and r30 > 0), bd=bool(c_[-1] < L and c_[-1] < sma and r30 < 0), q=A[-30:, 5].mean(), A=A)
def more(x, T):
    """фандинг, покупки и люди для монет в игре"""
    c = x["c"]+"_USDT"; F = [f(z["r"]) for z in js("funding_rate", contract=c, limit=200) or [] if T-7*DAY < int(z["t"]) <= T]; x["f7"] = sum(F) if F else np.nan
    a = {int(z["time"])//DAY: z for z in js("contract_stats", contract=c, interval="1d", limit=10) or []}; d = T//DAY-1; g = [a[k] for k in range(d-6, d+1) if k in a]; b = sum(f(z.get("long_taker_size")) for z in g); e = sum(f(z.get("short_taker_size")) for z in g); x["tb"] = b/(b+e) if b+e > 0 else np.nan
    oi = lambda k: f((a.get(k) or {}).get("open_interest")); ls = lambda k: f((a.get(k) or {}).get("lsr_account")); x["o7"] = oi(d)/oi(d-7)-1 if oi(d-7) else np.nan; x["o1"] = oi(d)/oi(d-1)-1 if oi(d-1) else np.nan; x["ls"] = ls(d) or np.nan; x["l3"] = ls(d)/ls(d-3)-1 if ls(d-3) else np.nan; return x
def ranks(P):
    for k, v in (("сила", "r30"), ("спокойствие", "s"), ("фандинг", "f7"), ("покупки", "tb"), ("приток 7д", "o7"), ("приток 1д", "o1"), ("толпа", "ls"), ("сдвиг толпы", "l3")):
        a = np.array([x.get(v, np.nan) for x in P], float); g = np.where(np.isfinite(a))[0]; r = np.full(len(P), np.nan)
        if len(g) >= 5: r[g] = np.argsort(np.argsort(a[g]))/(len(g)-1)
        for x, y in zip(P, r): x.setdefault("rk", {})[k] = None if not np.isfinite(y) else round(float(y), 3)
def score(x, W, d=1, drop=None): return sum(w*INS[k][0]*(1 if W.get(k+"±", 1) > 0 else -1)*d*((x["rk"].get(k) if x["rk"].get(k) is not None else .5)-.5) for k, w in W.items() if not k.endswith("±") and k != drop)

# ───────────── доверие и вопросы ─────────────
def tcor(a, b, g):
    a, b = np.array(a, float), np.array(b, float); n = len(set(g))
    if n < 4 or a.std() == 0 or b.std() == 0: return 0.
    r = float(np.corrcoef(a, b)[0, 1]); return r*math.sqrt(max(n-2, 1))/math.sqrt(max(1-r*r, 1e-6))
def trust(Z):
    """раз в день по закрытым теням вверх: дни входа — независимые случаи"""
    D = [g for g in Z["тени_закрыты"] if g["s"] > 0]; W = Z["веса"]; out = {}
    for k, (sg, w0, _) in INS.items():
        q = [(g["rk"][k], min(g["R"], 10.), g["t"]//DAY) for g in D if g["rk"].get(k) is not None]; n, nd = len(q), len({x[2] for x in q}); t = tcor(*zip(*q)) if n >= 10 else 0.; out[k] = dict(n=n, дней=nd, t=round(t, 2))
        if w0 > 0 and n >= 30 and nd >= 15: W[k] = round(float(np.clip(w0+.25*sg*t, 0, 2)), 2)
        if w0 == 0 and n >= 60 and nd >= 25: W[k] = round(min(1., .25*abs(t)), 2) if abs(t) >= 2.5 else 0.; W[k+"±"] = 1 if sg*t >= 0 else -1
    return out
def ask(Z, g):
    """вопрос из промаха: чем проигравшая сильнее всего отличалась от середины; дальше на него отвечают тени"""
    k = max((x for x in g["rk"] if g["rk"][x] is not None), key=lambda x: abs(g["rk"][x]-.5), default=None)
    if k is None: return
    hi = g["rk"][k] > .5; q = next((x for x in Z["вопросы"] if x["прибор"] == k and x["верх"] == hi), None)
    if q: q["промахов"] += 1; q["монеты"] = (q["монеты"]+[g["c"]])[-5:]; return
    Z["вопросы"].append(dict(t=g["конец"], прибор=k, верх=hi, промахов=1, монеты=[g["c"]], ответ="копим случаи"))
def answer(Z):
    D = [g for g in Z["тени_закрыты"] if g["s"] > 0]
    for q in Z["вопросы"]:
        a = [(float((g["rk"][q["прибор"]] > .8) if q["верх"] else (g["rk"][q["прибор"]] < .2)), min(g["R"], 10.), g["t"]//DAY) for g in D if g["rk"].get(q["прибор"]) is not None]; x, y = [v[1] for v in a if v[0]], [v[1] for v in a if not v[0]]; q.update(n=len(x), без=len(y), R=round(float(np.mean(x)), 2) if x else None, R0=round(float(np.mean(y)), 2) if y else None)
        if len(x) < 20 or len(y) < 20: q["ответ"] = "копим случаи"; continue
        t = tcor(*zip(*a)); q["т"] = round(t, 2); q["ответ"] = "да, проверено" if t <= -4 else "похоже, да" if t <= -2 else "наоборот, с этим лучше" if t >= 2 else "нет, случайность"

# ───────────── сделки ─────────────
def R_of(g, px): return (g["s"]*(px/g["px"]-1)-g["s"]*g.get("фанд", 0.)-2*COST)/(g.get("k", K)*g["m"])
def val(g, px): return g["s"]*(px/g["px"]-1)-g["s"]*g.get("фанд", 0.)-2*COST
def fund(g, now): g["фанд"] = sum(f(z["r"]) for z in js("funding_rate", contract=g["c"]+"_USDT", limit=1000) or [] if g["t"] < int(z["t"]) <= now)
def close(g, px, t, why): g.update(выход=px, конец=int(t), почему_вышли=why); g["R"] = round(R_of(g, px), 3); g["итог"] = round(val(g, px), 5); return g
def watch(L, now, last):
    """стопы по пятиминуткам с прошлой проверки: задел — исполнение на 0,5% хуже"""
    def one(c):
        q = js("candlesticks", contract=c+"_USDT", interval="5m", **{"from": int(last-last % 300), "to": int(now)}); return c, [(int(x["t"]), f(x["o"]), f(x["h"]), f(x["l"]), f(x["c"])) for x in q or []]
    B = dict(pmap(one, sorted({g["c"] for g in L}))); done = []
    for g in L:
        for t, o, h, l, c in B.get(g["c"], []):
            if t < g["t"]: continue
            g["сейчас"] = c; g["цена_от"] = t
            if (g["s"] > 0 and l <= g["стоп"]) or (g["s"] < 0 and h >= g["стоп"]): fund(g, t); close(g, min(g["стоп"], o)*.995 if g["s"] > 0 else max(g["стоп"], o)*1.005, t, "цена дошла до отмены"); done.append(g); break
        if not g.get("конец") and now-g.get("цена_от", g["t"]) > 3*DAY: fund(g, now); close(g, g.get("сейчас", g["px"]), now, "монету сняли с торгов"); done.append(g)
    return done
def openg(x, s, now, px, T): return dict(id=f"{x['c']}-{T//DAY}-{'u' if s > 0 else 'd'}", c=x["c"], s=s, t=int(now), px=px, m=round(x["s"], 5), стоп=px*(1-s*K*x["s"]), rk=x["rk"], сейчас=px, фанд=0.)
def settle(Z, nm, g):
    a = Z["счета"][nm]; a["$"] *= 1+g["доля"]*g["итог"]; a["сделок"] += 1; a["плюс"] += g["R"] > 0; a["R"] = round(a["R"]+g["R"], 3); a["пик"] = max(a["пик"], a["$"]); a["просадка"] = round(min(a["просадка"], a["$"]/a["пик"]-1), 4)
def fresh(): return dict(версия=VER, t=0, начало=START, решение=END, день=0, счета={k: {"$": 100., "сделок": 0, "плюс": 0, "R": 0., "пик": 100., "просадка": 0.} for k in ("решение", "случайная монета")}, btc0=None, открытые=[], закрытые=[], случайные=[], тени=[], тени_закрыты=[], веса={k: v[1] for k, v in INS.items()}, вопросы=[], дни=[], утро=None)
def tick(Z, now, log):
    """проверка стопов"""
    last = Z["t"] or now-600; L = Z["открытые"]+Z["случайные"]+Z["тени"]+Z.get("аналитика", [])
    if L: watch(L, now, last)
    sweep(Z, log)
def sweep(Z, log):
    for g in Z.get("аналитика", []):
        if not g.get("конец") and g["t"] < g["до"] <= (Z["t"] or 0): fund(g, g["до"]); close(g, g["сейчас"], g["до"], "вышел срок")
    for k, nm in (("открытые", "решение"), ("случайные", "случайная монета"), ("аналитика", "аналитик")):
        for g in [g for g in Z.get(k, []) if g.get("конец")]:
            Z[k].remove(g); settle(Z, nm, g); log.append(dict(что=nm, **g))
            if k == "открытые":
                Z["закрытые"] = ([g]+Z["закрытые"])[:60]
                if g["R"] <= 0: ask(Z, g)
    for g in [g for g in Z["тени"] if g.get("конец")]: Z["тени"].remove(g); Z["тени_закрыты"].append(g); log.append(dict(что="тень", **g))
    Z["тени_закрыты"] = Z["тени_закрыты"][-3000:]
def morning(Z, now, log, ai=None):
    T = int(now//DAY)*DAY; C = {x["name"][:-5]: x for x in js("contracts", 4) or [] if x["name"].endswith("_USDT") and not x.get("contract_type") and not x.get("in_delisting") and x.get("status") == "trading"}; V = {x["contract"][:-5]: (f(x.get("volume_24h_quote")), f(x.get("last"))) for x in js("tickers", 4) or []}
    if len(C) < 100 or len(V) < 100: raise RuntimeError("Gate не отдал список монет")
    hold = {g["c"] for g in Z["открытые"]+Z["случайные"]+Z["тени"]}; L = [c for c in C if c not in SKIP and (V.get(c, (0, 0))[0] >= .3*VMIN or c in hold)]; D = dict(zip(L, pmap(lambda c: days(c, T), L))); P = [x for x in (look(c, D[c], T) for c in L) if x]; on = {c: (float(np.mean(A[-50:, 4])), A[-1, 4], math.log(A[-1, 4]/A[-31, 4])) for c, A in D.items() if len(A) >= 51 and A[-1, 0] == T-DAY}
    b = next((x for x in P if x["c"] == "BTC"), None)
    if b is None: raise RuntimeError("нет дневных свечей биткоина")
    pmap(lambda x: more(x, T), P); ranks(P); W = Z["веса"]; wea = b["px"] > b["sma"]; br = float(np.mean([x["px"] > x["sma"] for x in P]))
    for g in Z["открытые"]+Z["случайные"]+Z["тени"]:                                        # жива ли причина
        fund(g, now); q = on.get(g["c"])
        if q and not ((q[1] > q[0] and q[2] > 0) if g["s"] > 0 else (q[1] < q[0] and q[2] < 0)): close(g, V.get(g["c"], (0, 0))[1] or g["сейчас"], now, "причина умерла: рост закончился" if g["s"] > 0 else "причина умерла: падение закончилось")
    sweep(Z, log); tr = trust(Z); answer(Z); W = Z["веса"]; U = [x for x in P if x["bu"]]; N = [x for x in P if x["bd"]]; U.sort(key=lambda x: -score(x, W)); op = {g["c"] for g in Z["открытые"]}; F = [x for x in U if x["c"] not in op]; pick = F[0] if F else None; px = lambda x: V.get(x["c"], (0, 0))[1] or x["px"]
    for x, s in [(x, 1) for x in U]+[(x, -1) for x in N]:
        if not any(g["c"] == x["c"] and g["s"] == s for g in Z["тени"]): g = openg(x, s, now, px(x), T); g["погода"] = bool(wea) if s > 0 else not wea; Z["тени"].append(g)
    full = len(Z["открытые"]) >= SLOTS; go = bool(pick and wea and not full and START-DAY <= now < END)
    sizef = lambda x: min(CAP, RISK/(K*x["s"]))
    if go: g = openg(pick, 1, now, px(pick), T); g["доля"] = round(sizef(pick), 4); g["почему"] = words(pick, W); Z["открытые"].append(g); log.append(dict(что="вход", **g))
    if wea and U and len(Z["случайные"]) < SLOTS and now < END:
        q = [x for x in U if x["c"] not in {g["c"] for g in Z["случайные"]}]
        if q: x = q[int(np.random.default_rng(T//DAY).integers(len(q)))]; g = openg(x, 1, now, px(x), T); g["доля"] = round(sizef(x), 4); Z["случайные"].append(g)
    alt = {k: (sorted(F, key=lambda x: -score(x, W, drop=k))[0]["c"] if F else None) for k in INS}; best = pick or (next((x for x in P if Z["открытые"] and x["c"] == Z["открытые"][-1]["c"]), None))
    M = dict(t=int(now), день=T, монет=len(P), выше_средней=round(br, 3), биткоин=dict(px=b["px"], sma=round(b["sma"], 2), рост=bool(wea)), вверх=len(U), вниз=len(N), вошли=bool(go), мест=SLOTS-len(Z["открытые"]), почему_нет=None if go else "биткоин ниже своей средней за 50 дней: на истории входы вверх в такую погоду зарабатывали заметно меньше" if not wea else "сегодня ни одна монета не обновила максимум за 50 дней" if not U else "все пять мест заняты" if full else "все лучшие уже в сделках")
    M["очередь"] = [dict(c=x["c"], балл=round(score(x, W), 2), px=px(x), s=round(x["s"], 4), r30=round(math.exp(x["r30"])-1, 3), rk=x["rk"]) for x in U[:8]]
    M["приборы"] = [dict(k=k, имя=INS[k][2], вес=W[k], старт=INS[k][1], сказал=(pick["rk"].get(k) if pick else None), без_него=alt[k], изменил=bool(pick and W[k] > 0 and alt[k] != pick["c"]), **tr.get(k, {})) for k in INS]
    if best: A = best["A"][-100:]; c_ = best["A"][:, 4]; M["лучший"] = dict(c=best["c"], px=px(best), стоп=px(best)*(1-K*best["s"]), s=round(best["s"], 4), доля=round(sizef(best), 4), риск=RISK, почему=words(best, W), график=[[int(a[0]), a[1], a[2], a[3], a[4]] for a in A[-90:]], средняя=[round(float(c_[max(0, i-49):i+1].mean()), 10) for i in range(len(c_)-min(90, len(A)), len(c_))], в_сделке=bool(go or not pick))
    Z["утро"] = M; Z["день"] = T; Z["btc0"] = Z["btc0"] or V["BTC"][1]; Z["btc"] = V["BTC"][1]; mark(Z); Z["дни"] = (Z["дни"]+[dict(t=T, реш=round(Z["стоит"]["решение"], 2), сл=round(Z["стоит"]["случайная монета"], 2), btc=round(Z["стоит"]["биткоин"], 2), c=pick["c"] if go else None)])[-400:]; log.append(dict(что="утро", **{k: v for k, v in M.items() if k != "лучший"}))
    if ai: ai(Z, P, U, N, M, now, log)
def words(x, W):
    o = [f"обновила максимум за 50 дней и держится выше своей средней, за месяц {100*(math.exp(x['r30'])-1):+.0f}%"]; n = {"сила": ("сильнее {p:.0f}% монет", "слабее {q:.0f}% монет"), "спокойствие": ("ходит резче {p:.0f}% монет", "спокойнее {q:.0f}% монет"), "фандинг": ("за рост платят дороже, чем в {p:.0f}% монет", "за рост платят дешевле, чем в {q:.0f}% монет"), "покупки": ("покупают по рынку чаще, чем {p:.0f}% монет", "покупают по рынку реже, чем {q:.0f}% монет")}
    for k, (a, b) in n.items():
        r = x["rk"].get(k)
        if r is not None and W.get(k, 0) > 0 and abs(r-.5) >= .15: o.append((a if r > .5 else b).format(p=100*r, q=100*(1-r)))
    return o
def mark(Z):
    Z["стоит"] = {nm: Z["счета"][nm]["$"]*(1+sum(g["доля"]*val(g, g["сейчас"]) for g in Z.get(k, []))) for k, nm in (("открытые", "решение"), ("случайные", "случайная монета"), ("аналитика", "аналитик")) if nm in Z["счета"]}; Z["стоит"]["биткоин"] = 100*Z["btc"]/Z["btc0"] if Z.get("btc0") and Z.get("btc") else 100.

# ───────────── запись ─────────────
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
def read():
    sh(f"git fetch -q --depth 1 origin {ST}"); r = sh("git show FETCH_HEAD:decide.json")
    try: Z = json.loads(r.stdout); return {**fresh(), "версия": 1, **Z}
    except Exception: return None
def write(Z, log):
    Z["сбои"] = dict(NOTE); raw = json.dumps(Z, ensure_ascii=False); sh("rm -rf /tmp/st; mkdir -p /tmp/st"); open("/tmp/st/decide.json", "w", encoding="utf-8").write(raw); tree = sh("GIT_INDEX_FILE=/tmp/st/ix git update-index --add --cacheinfo 100644,$(git hash-object -w /tmp/st/decide.json),decide.json && GIT_INDEX_FILE=/tmp/st/ix git write-tree").stdout.strip(); c = sh(f"git commit-tree {tree} -m 'решение: запись'").stdout.strip()
    for _ in range(3):
        if sh(f"git push -q -f origin {c}:refs/heads/{ST}").returncode == 0: break
        time.sleep(4)
    else: print("запись не ушла", flush=True)
    if log:
        os.makedirs("log", exist_ok=True)
        with open(f"log/{time.strftime('%Y-%m', time.gmtime())}.jsonl", "a", encoding="utf-8") as h: h.writelines(json.dumps(x, ensure_ascii=False)+"\n" for x in log)
        sh("git add log; git commit -qm 'решение: журнал'")
        for _ in range(4):
            if sh(f"git pull -q --rebase -X theirs origin {BR} && git push -q origin HEAD:{BR}").returncode == 0: break
            sh("git rebase --abort"); time.sleep(3)
def step(Z, now=None):
    now = now or time.time(); log = []; tick(Z, now, log)
    if int(now//DAY)*DAY != Z["день"] and now % DAY >= 240:
        try: morning(Z, now, log, analyst())
        except Exception as e: NOTE["утро"] = repr(e)[:120]; print("утро:", repr(e), flush=True)
    t = js("tickers", contract="BTC_USDT"); Z["btc"] = f(t[0]["last"]) if t else Z.get("btc"); Z["t"] = int(now); mark(Z); write(Z, log); print(time.strftime("%d.%m %H:%M", time.gmtime(now)), "счёт %.2f" % Z["стоит"]["решение"], "открыто", len(Z["открытые"]), "теней", len(Z["тени"]), "закрыто теней", len(Z["тени_закрыты"]), dict(NOTE), flush=True)
def analyst():
    """место под думающего аналитика: ВЫКЛЮЧЕНО, пока владелец сам не поставит DECIDE_AI=1 и ключ API в секреты"""
    if os.environ.get("DECIDE_AI") != "1" or not os.environ.get("ANTHROPIC_API_KEY"): return None
    import think; return think.decide
def main():
    sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com"); mode = sys.argv[1] if len(sys.argv) > 1 else "once"; end = time.time()+int(os.environ.get("SEC", "19800")); Z = read()
    if Z is None:
        if sh(f"git ls-remote --heads origin {ST}").stdout.strip(): print("запись есть, но не читается: не трогаю"); sys.exit(1)
        Z = fresh()
    if Z.get("версия") != VER and not Z["открытые"] and not Z["закрытые"]: Z = fresh(); print("правила уточнены до первой сделки, начинаю заново", flush=True)
    if mode == "once":
        if time.time()-Z["t"] < 2400: print("цепочка жива, запись свежая"); return
        return step(Z)
    while time.time() < end:
        t0 = time.time(); step(Z); time.sleep(max(5, 600-(time.time()-t0)))
if __name__ == "__main__": main()
