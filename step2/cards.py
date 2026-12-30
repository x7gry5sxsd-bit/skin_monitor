"""Сухой прогон нового «мозга» по настоящим данным за последние 14 дней: час за часом, теми же функциями, что пойдут в бота. Без ключей и сделок."""
import sys, types, re, importlib.util, traceback, os
from array import array
from lib import *
os.environ["XMD_ON"] = "0"
class App:
    def route(s, *a, **k): return lambda f: f
fl = types.ModuleType("flask"); fl.request = None; fl.jsonify = lambda *a, **k: None; sys.modules["flask"] = fl
mm = types.ModuleType("mm_scanner"); mm.app = App(); mm.STATS_TOKEN = ""; sys.modules["mm_scanner"] = mm; sys.modules["xpaper"] = types.ModuleType("xpaper")
sp = importlib.util.spec_from_file_location("xmind", "step2/xmind_copy.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
os.environ["XMN_ON"] = "0"; sp2 = importlib.util.spec_from_file_location("xminute", "step2/xminute_copy.py"); MN = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(MN); sys.modules["xminute"] = MN
D = 14; T1 = int(time.time())//3600*3600; T0 = T1 - (D+31)*86400; ts_ = [x["name"][:-5] for x in contracts()]
tk = {x["contract"][:-5]: float(x.get("volume_24h_quote") or 0) for x in get(f"{G}/futures/usdt/tickers") if x["contract"].endswith("_USDT")}; cs = sorted(c for c in ts_ if tk.get(c, 0) >= 3e5)
K = dict(zip(cs, pmap(lambda c: gcandles(c+"_USDT", "1h", T0, T1), cs, 8))); K = {c: v for c, v in K.items() if v and len(v) > 40}; print("монет Gate", len(K))
KR = {"upbit": "https://api.upbit.com/v1", "bithumb": "https://api.bithumb.com/v1"}; KP = {}
def kc(a):
    s, c = a; o = {}; to = None
    for _ in range(3):
        p = dict(market=f"KRW-{c}", count=200); time.sleep(.09)
        if to: p["to"] = to
        d = get(f"{KR[s]}/candles/minutes/60", **p)
        if not isinstance(d, list) or not d: break
        for x in d: o[int(dt.datetime.fromisoformat(x["candle_date_time_utc"]).replace(tzinfo=dt.timezone.utc).timestamp())] = float(x["trade_price"])
        m = min(o)
        if m <= T1 - (D+1)*86400: break
        to = time.strftime("%Y-%m-%dT%H:%M:%SZ" if s == "upbit" else "%Y-%m-%d %H:%M:%S", time.gmtime(m))
    return a, o
todo = [(s, m["market"][4:]) for s in KR for m in get(f"{KR[s]}/market/all") or [] if m["market"].startswith("KRW-") and (m["market"][4:] in K or m["market"] == "KRW-USDT")]; KP = dict(r for r in pmap(kc, todo, 5) if r); print("рядов Кореи", len(KP))
def tg(ch, since):
    o, bf = [], None
    for _ in range(80):
        r = S.get(f"https://t.me/s/{ch}", params={"before": bf} if bf else None, timeout=30)
        if r.status_code != 200: break
        ids, old = [], False
        for b in re.split(r'<div class="tgme_widget_message_wrap', r.text)[1:]:
            p = re.search(r'data-post="[^"/]+/(\d+)"', b); x = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', b, re.S); t = re.search(r'<time[^>]*datetime="([^"]+)"', b)
            if not p: continue
            ids.append(int(p.group(1)))
            if x and t: u = dt.datetime.fromisoformat(t.group(1).replace("Z", "+00:00")).timestamp(); o.append((int(u), re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", x.group(1))).replace("&amp;", "&"))); old |= u < since
        if not ids or old: break
        bf = min(ids); time.sleep(.3)
    return sorted(set(o))
B, U = tg("binance_announcements", T1-40*86400), tg("upbit_news", T1-(D+8)*86400); print("постов", len(B), len(U)); e24, dl, mt, air, ud, lst = [], [], [], [], [], []
for t, x in B:
    h = x[:200]; m = re.search(r"(?i)will delist (.+?) on (\d{4}-\d\d-\d\d)", h)
    if m and not re.search(r"(?i)margin|futures|perpetual|loan|earn|trading pairs", h):
        T = int(dt.datetime.fromisoformat(m.group(2)+"T03:00:00+00:00").timestamp())
        for c in re.findall(r"[A-Z0-9]{2,12}", m.group(1)):
            if c in K: e24.append({"c": c, "dday": m.group(2), "D": T, "t_plan": T-86400, "state": "ждёт", "t_ann": t}); dl.append({"c": c, "t": t, "dday": m.group(2)})
    m = re.search(r"(?i)extend the monitoring tag to include (.+?)(?: on |\n|$)", h)
    if m: mt += [{"c": c, "t": t, "src": "mt"} for c in re.findall(r"[A-Z0-9]{2,12}", m.group(1)) if c in K]
for t, x in U:
    c_ = [c for c in re.findall(r"\(([A-Z0-9]{2,12})\)", x[:400]) if c in K]
    if "거래지원 종료" in x[:200]: ud += [{"kind": "делистинг", "coin": c, "t_seen": t, "title": x[:80]} for c in c_]
    if "신규" in x[:200] and "거래지원" in x[:200] and "KRW" in x[:200]: lst += [{"coin": c, "src": "upbit", "t_start": t+3600, "note": "время начала торгов взято как объявление + 1 ч"} for c in c_]
print("снятия Binance", [(x["c"], x["dday"]) for x in e24], "| теги", [(x["c"], day(x["t"])) for x in mt], "| снятия Upbit", [(x["coin"], day(x["t_seen"])) for x in ud], "| листинги Upbit", [(x["coin"], day(x["t_start"])) for x in lst])
prem, pump, cool, pc = [], [], {}, {}; import statistics as st
for h in range(T1-(D+3)*86400, T1, 3600):                      # метка h — свеча, закрывшаяся в h+3600
    for s in KR:
        u = KP.get((s, "USDT"), {}).get(h)
        if not u: continue
        q = {}
        for (s2, c), v in KP.items():
            if s2 != s or c == "USDT" or h not in v or h not in K[c]: continue
            vol = sum(K[c][x][4] for x in range(h-23*3600, h+1, 3600) if x in K[c])
            if vol < 1e6: continue
            r = v[h]/u/K[c][h][3]-1
            if abs(r) < .5: q[c] = r
            if h-3600 in v and h-3600 in K[c]:
                a, b = v[h]/v[h-3600]-1, K[c][h][3]/K[c][h-3600][3]-1
                if a >= .05 and a-b >= .02 and h-pc.get(c, 0) >= 72*3600: pc[c] = h; pump.append({"coin": c, "t": h+3600, "src": s, "why": f"{s} +{a*100:.1f}% за час, Gate за тот же час {b*100:+.1f}%"})
        if len(q) < 20: continue
        md = st.median(q.values())
        for c, r in q.items():
            if r-md >= .02 and h-cool.get((s, c), 0) >= 24*3600: cool[(s, c)] = h; prem.append({"coin": c, "src": s, "t": h+3600, "ex": round((r-md)*100, 2), "px": K[c][h][3]})
print("сигналов: переплата", len(prem), "памп", len(pump))
FR = {}
def fr(c, a, b):
    if c not in FR: FR[c] = sorted((int(x["t"]), float(x["r"])) for x in get(f"{G}/futures/usdt/funding_rate", contract=c+"_USDT", limit=1000) or [])
    q = [r for t, r in FR[c] if a < t <= b]; return round(sum(q), 5) if q or (FR[c] and FR[c][0][0] <= a) else None
M.fund24 = lambda c, now: fr(c, now-86400, now); M.fund_between = fr
full = {c: {"t": array("q", sorted(v)), "c": array("d", [v[t][3] for t in sorted(v)]), "v": array("d", [v[t][4] for t in sorted(v)])} for c, v in K.items()}
for n in ("xupbit", "xbdl", "xreg", "xdelist", "xfree"): m = types.ModuleType(n); m.L = {}; sys.modules[n] = m
M.L.update(log=[], loaded=1); M.ON = True; import bisect
for now in range(T1-D*86400, T1+1, 3600):
    C, PX = {}, {}
    for c, d in full.items():
        n = bisect.bisect_right(d["t"], now-3600)
        if n > 100 and d["t"][n-1] >= now-7200: C[c] = {k: d[k][max(0, n-730):n] for k in "tcv"}; PX[c] = d["c"][n-1]
    f = lambda q, k="t": [x for x in q if x[k] <= now]
    sys.modules["xupbit"].L.update(prem=f(prem), pump_sig=f(pump), ev=f(lst, "t_start")); sys.modules["xbdl"].L.update(e24=f(e24, "t_ann"), open=f(dl)+f(mt)); sys.modules["xdelist"].L["events"] = f(ud, "t_seen")
    M.step(now, PX, C, barrier_on=False)
now = T1; L = M.L; G_ = L["log"]; print("\nзаписано прогнозов", len(G_), "сверено", sum(bool(f.get("факт")) for f in G_), "отменено", sum(bool(f.get("отмена")) for f in G_)); M.time.time = lambda: T1+1
print(M.brief()); print("\nразборы:", json.dumps(M.lessons(), ensure_ascii=False, indent=1)); print("пропущенные взрывы:", json.dumps(M.missed(), ensure_ascii=False)[:3000]); print("размах по дням:", L.get("cover"))
MN.L.update(log=[], loaded=1); MN.L["next"] = MN.upcoming(MN.contracts(), time.time()); MN.time.time = time.time; print("ближайшие выплаты:", {c: (x["ставка"], M.lt(x["T"])) for c, x in list(MN.L["next"].items())[:15]}); print("ЗАГАДКИ:", json.dumps(M.puzzles(20), ensure_ascii=False)[:5000]); A = M.active(now); print("\nКАРТОЧКИ")
for f in sorted((v[0] for v in A.values()), key=lambda f: (f["оплачено"] == "оплачено", not f.get("главный"), -f["p"]))[:12]: print(json.dumps(M.answer(f["c"], now, A), ensure_ascii=False, indent=1))
for c in ("BTC", "ETH", "SOL"): print(json.dumps(M.answer(c, now, A), ensure_ascii=False))
out("cards", "log", G_)
