"""МОЗГ v2 (19.12.2026, задача владельца «эксперт в графике каждой монеты»): разметка SMC по всем ликвидным монетам Gate →
точка входа → голоса ВСЕХ источников с весами по их живому счёту → картинка графика с разметкой → решение Claude Opus →
карточка в Telegram (картинка, вход, цель 1, цель 2, стоп, за/против, вероятность и счёт) → проверка цель 1 / цель 2 / стоп →
разбор: какие источники были правы, веса меняются сами. Только бумага и сигналы, ничего не торгует.

Правила (записаны до работы):
  * Монеты: бессрочные USDT Gate, оборот за сутки ≥ $3 млн, до 150 по обороту. Монеты с корейской активностью (корейский голос в
    ядре бота) НЕ берутся — корейские модули работают отдельно. Если больше половины карточек за сутки связаны с Кореей — тревога.
  * Разметка — та же, что проверялась на истории (job_smc.py, SMC-1): свинги, пулы ликвидности, снятие, слом структуры, зоны
    старшего ТФ (имбаланс, ордер-блок), тренд старшего ТФ. Пары: 4ч→1ч, 1ч→15м, 15м→5м. Точка — слом структуры на последней
    закрытой свече входного ТФ (на 5м — на одной из двух последних).
  * Голоса: каждый источник — «за» (+1), «против» (−1) или «нейтрально» (0) относительно стороны сетапа. Вес — по живому счёту:
    голоса ядра бота — по их проверке в боте (t по дням, дни); рыночные источники (фандинг, толпа, крупные, ОИ, ликвидации, стакан,
    рынок BTC, Hyperliquid) — по собственному счёту этого модуля: на старте 0,3, дальше доля правоты (сходится за 20 сигналов).
  * Ни один источник не даёт сигнал в одиночку: нужен хотя бы один источник «за» кроме самого графика и сумма голосов > 0.
    Сильные (|вес| ≥ 0,5) за и против одновременно → «НЕ ВХОДИТЬ».
  * Opus видит картинку с разметкой, все данные и голоса, свои прошлые ошибки на похожих сетапах и решает.
    Не больше 2 решений за запуск и 24 в сутки. Лимит подписки → пауза 1 ч.
  * Проверка: половина на цели 1, остаток — цель 2 или безубыток; стоп раньше — стоп; срок — по паре (72/24/8 ч). Издержки 0,2%.
"""
import json, os, re, time, math, tempfile, subprocess, collections, bisect
import numpy as np
import requests
from concurrent.futures import ThreadPoolExecutor
import mapkit as K
import job_snap as SN
import job_smc as M
import job_brain1 as B1
import job_brainlearn as BL
import job_brainlab as LAB
import job_brainfeed as FEED

LEDGER_URL = B1.LEDGER_URL
LIVE = {"P1": ("1h", 3600, "4h", 14400, 72, 1), "P2": ("15m", 900, "1h", 3600, 24, 1), "P3": ("5m", 300, "15m", 900, 8, 2)}
LIVE_NAME = {"P1": "1ч (контекст 4ч)", "P2": "15м (контекст 1ч)", "P3": "5м (контекст 15м)"}
TYPE_NAME = {"S1": "снятие ликвидности + слом", "S2": "снятие + слом по тренду", "S3": "снятие в зоне + слом",
             "S4": "полный: снятие → зона → слом, по тренду"}
MIN_VOL, N_COINS, PER_RUN, PER_DAY, COST = 3e6, 150, 2, 24, 0.002
MKT_SRC = ["фандинг", "толпа", "крупные", "ОИ", "ликвидации", "стакан", "рынок BTC", "Hyperliquid"]
HL = "https://api.hyperliquid.xyz/info"
SMC_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/smc/result.json"
HL_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/hl/hl_top.json"

def f(x):
    try: return float(x)
    except Exception: return float("nan")

fmt, rows = B1.fmt, B1.rows

# ───────────────────────── поиск сетапов ─────────────────────────
def arrs(cs, step, now):
    cs = [x for x in cs if x[0] + step <= now]                       # только закрытые свечи
    if len(cs) < 60: return None
    a = np.array([x[:5] for x in cs], float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4], cs

BTC24 = {}
def scan_coin(c, now):
    """→ [сетап] с разметкой для картинки. Свечи: 5м 300, 15м 300, 1ч 300, 4ч 200."""
    try:
        raw = {iv: SN.candles(c, iv, n) for iv, n in (("5m", 300), ("15m", 300), ("1h", 300), ("4h", 200))}
    except Exception:
        return []
    out = []
    for pp, (iv, st, civ, cst, hold_h, fresh) in LIVE.items():
        A, B = arrs(raw[iv], st, now), arrs(raw[civ], cst, now)
        if not A or not B: continue
        T, o, h, l, cl, cs = A; TH, oh, hh, lh, ch, chs = B
        n = len(cl); last = cl[-1]
        for side in (1, -1):
            if side > 0: O, H, L, C, OH, HH, LH, CH = o, h, l, cl, oh, hh, lh, ch
            else: O, H, L, C, OH, HH, LH, CH = -o, -l, -h, -cl, -oh, -lh, -hh, -ch
            ctx = M.htf_context(TH, OH, HH, LH, CH, cst)
            # «следующая свеча» — текущая цена: вход по рынку сейчас
            T2_ = np.append(T, T[-1] + st); O2 = np.append(O, C[-1]); H2 = np.append(H, C[-1]); L2 = np.append(L, C[-1]); C2 = np.append(C, C[-1])
            S = M.setups(T2_, O2, H2, L2, C2, st, ctx, hold_h)
            for s in S:
                if s["j"] < n + 1 - fresh: continue                   # слом не на свежей свече
                e = s["e"]; R = s["R"]
                if not (e - R < C[-1] < s["t1"]): continue
                tp = "S4" if (s["trend"] == 1 and s["zone"]) else ("S2" if s["trend"] == 1 else ("S3" if s["zone"] else "S1"))
                sg = side
                zones = [(z[2] * sg, z[3] * sg) for z in ctx[2] if z[0] <= T[-1] + st < z[1]][-6:]
                a48 = cl[-49:]; vol = float(np.std(np.diff(np.log(a48)))) * 100
                m24 = side * (cl[-1] / cl[-25] - 1) * 100
                feat = {"тренд": int(s["trend"]), "зона": int(bool(s["zone"])), "R%": 100 * R / abs(e), "ц1R": (s["t1"] - e) / R,
                        "ц2R": (s["t2"] - e) / R, "вол%": vol, "ход24%": m24, "btc24%": side * BTC24.get("v", 0.0),
                        "час": time.gmtime(now).tm_hour}
                out.append({"c": c, "pair": pp, "side": side, "type": tp, "entry": e * sg, "stop": s["stop"] * sg, "feat": feat,
                            "t1": s["t1"] * sg, "t2": s["t2"] * sg, "R%": round(100 * R / abs(e), 2), "trend": s["trend"] * sg,
                            "zones": [(min(a, b), max(a, b)) for a, b in zones], "sweep_j": None, "last": float(last),
                            "candles": cs[-120:], "ctx_candles": chs[-60:], "tf": iv, "ctf": civ, "hold": hold_h})
    return out

# ───────────────────────── голоса источников ─────────────────────────
def wshrink(x, m): return round(0.3 * (1 - m) + x * m, 2)

# (аудит 19.12, «да» владельца) слои, проваленные на истории или ошибавшиеся вживую, — вес 0:
#   компас (cmp: t −0,65 на истории, 98% совпадает с климатологией), у_дна/у_вершины_недели и моментум (D01–D30, КУДА-1 — провалены),
#   паника и фандинг в прямом виде (вживую со знаком наоборот, t −4,9 / −3,4).
FAILED = {"компас": "провален на истории (t −0,65)", "у_дна_недели": "провален (D-серия)", "у_вершины_недели": "провален (D-серия)",
          "моментум": "провален (D-серия)", "паника": "вживую ошибается со знаком наоборот", "фандинг": "вживую ошибается со знаком наоборот"}
YOUNG_CAP = 0.45                                           # слой с проверкой < 10 дней не бывает «сильным» (≥ 0,5)

def core_weight(code):
    if code in FAILED: return 0.0, FAILED[code] + " — вес 0"
    a = (((B1.SYSD.get("votes") or {}).get("голоса") or {}).get(code) or {}).get("24ч") or {}
    t_, d_ = f(a.get("t_по_дням")), f(a.get("дней"))
    if not math.isfinite(t_) or not math.isfinite(d_): return 0.3, "проверки мало"
    m = min(1.0, d_ / 10); w = wshrink(max(-1, min(1, t_ / 3)), m)
    if d_ < 10: w = max(-YOUNG_CAP, min(YOUNG_CAP, w))
    return w, f"t {t_:.1f} за {d_:.0f} дн" + (" (молодой — не сильный)" if d_ < 10 else "")

# (19.12) рыночные голоса, чьи идеи уже провалены в журнале (ТОЛПА-1, 13–14.12, Gate): вес 0, пока ТОЛПА-2 (Binance) не докажет обратное
MKT_FAILED = {"толпа": "идея провалена (ТОЛПА-1: Т2/Т2з)", "крупные": "идея провалена (ТОЛПА-1: Т1/Т1з)",
              "фандинг": "идея провалена (ТОЛПА-1: Ф1/Ф2; в ядре — знак наоборот)", "ликвидации": "идея провалена (ТОЛПА-1: К1/К1з)",
              "ОИ": "не прошёл ТОЛПА-2 (Binance, 12 мес.: t 2,8, после комиссий 0)"}

def own_weight(st, name):
    if name in MKT_FAILED: return 0.0, MKT_FAILED[name] + " — вес 0"
    s = (st.get("источники") or {}).get(name) or {}; r_, w_ = s.get("верно", 0), s.get("неверно", 0); n = r_ + w_
    if n == 0: return 0.3, "своего счёта ещё нет"
    p = (r_ + 1) / (n + 2); return wshrink(2 * p - 1, min(1.0, n / 20)), f"прав {r_} из {n}"

HLD = {}
def hl_positions():
    """Позиции лучших и худших трейдеров Hyperliquid (адреса — research-results/hl/hl_top.json) → {монета: (лучшие $, худшие $)}."""
    if "pos" in HLD: return HLD["pos"]
    pos = collections.defaultdict(lambda: [0.0, 0.0])
    try:
        top = requests.get(HL_URL, timeout=30).json()
        who = [(x["a"], 0) for x in (top.get("лучшие") or [])[:60]] + [(x["a"], 1) for x in (top.get("худшие") or [])[:30]]
        def one(aw):
            try:
                r = requests.post(HL, json={"type": "clearinghouseState", "user": aw[0]}, timeout=20).json()
                return aw[1], [(p["position"]["coin"], f(p["position"]["szi"]) * f(p["position"].get("entryPx")))
                               for p in r.get("assetPositions") or [] if p.get("position")]
            except Exception:
                return aw[1], []
        with ThreadPoolExecutor(8) as ex:
            for k, ps in ex.map(one, who):
                for coin, usd in ps:
                    if math.isfinite(usd): pos[coin.upper()][k] += usd
    except Exception as e:
        K.log("Hyperliquid:", str(e)[:80])
    HLD["pos"] = dict(pos); return HLD["pos"]

def market_data(c):
    st = SN.stats(c, "1h", 8)
    ob = K.get(f"{K.GATE}/futures/usdt/order_book", {"contract": c, "limit": 20}) or {}
    ct = K.get(f"{K.GATE}/futures/usdt/contracts/{c}") or {}
    mult = f(ct.get("quanto_multiplier") or 1)
    bids = sum(f(x.get("p")) * f(x.get("s")) * mult for x in (ob.get("bids") or [])[:20])
    asks = sum(f(x.get("p")) * f(x.get("s")) * mult for x in (ob.get("asks") or [])[:20])
    return {"stats": st, "fund": f(ct.get("funding_rate")), "bids": bids, "asks": asks}

def votes(sp, st):
    """→ [(источник, голос +1/0/−1, вес, почему, счёт)] относительно стороны сетапа."""
    c, d = sp["c"], sp["side"]; V = []
    md = market_data(c); S = md["stats"]
    def add(name, v, why, w=None, sc=None):
        if w is None: w, sc = own_weight(st, name)
        V.append((name, int(v), w, why, sc))
    fr = md["fund"]
    add("фандинг", (-1 if fr > 0.0003 else 1 if fr < -0.0003 else 0) * d, f"{fr * 100:.3f}% за 8 ч" if math.isfinite(fr) else "нет данных")
    if S:
        a, b = S[-1], S[0]
        lsr, top = f(a.get("lsr_account")), f(a.get("top_lsr_size"))
        add("толпа", (-1 if lsr > 1.8 else 1 if 0 < lsr < 0.6 else 0) * d, f"лонгов/шортов по счетам {lsr:.2f}")
        add("крупные", (-1 if (top < 1 and lsr > 1) else 1 if (top > 1 and lsr < 1) else 0) * d, f"крупные {top:.2f} против толпы {lsr:.2f}")
        oi1, oi0 = f(a.get("open_interest_usd")), f(b.get("open_interest_usd"))
        px = sp["candles"][-1][4] / max(1e-12, sp["candles"][-min(len(sp["candles"]), 8 * 3600 // {"5m": 300, "15m": 900, "1h": 3600}[sp["tf"]])][1]) - 1
        dio = oi1 / oi0 - 1 if oi0 > 0 else 0
        vo = (np.sign(px) if dio > 0.03 else -np.sign(px) if dio < -0.03 else 0)
        add("ОИ", int(vo) * d, f"ОИ {dio * 100:+.1f}% при цене {px * 100:+.1f}% за ~8 ч")
        ll = sum(f(x.get("long_liq_usd")) for x in S[-4:]); sl = sum(f(x.get("short_liq_usd")) for x in S[-4:])
        add("ликвидации", (1 if (ll > 3 * sl and ll > 1e5) else -1 if (sl > 3 * ll and sl > 1e5) else 0) * d,
            f"за 4 ч лонгов ликвидировано {ll / 1e3:.0f}к$, шортов {sl / 1e3:.0f}к$")
    q = md["bids"] / md["asks"] if md["asks"] > 0 else 1
    add("стакан", (1 if q > 1.5 else -1 if q < 0.67 else 0) * d, f"покупки/продажи в 20 уровнях {q:.2f}")
    if c != "BTC_USDT":
        b = SN.candles("BTC_USDT", "1h", 13); m = (b[-1][4] / b[0][1] - 1) if len(b) > 2 else 0
        add("рынок BTC", (1 if m > 0.015 else -1 if m < -0.015 else 0) * d, f"BTC за 12 ч {m * 100:+.1f}%")
    hp = hl_positions().get(c[:-5].upper())
    if hp:
        best, worst = hp; v = (np.sign(best) if abs(best) > 1e6 else 0) or (-np.sign(worst) if abs(worst) > 5e5 else 0)
        add("Hyperliquid", int(v) * d, f"лучшие трейдеры {best / 1e6:+.1f}М$, худшие {worst / 1e6:+.1f}М$")
    else:
        add("Hyperliquid", 0, "монеты нет у крупных на Hyperliquid")
    add("опционы", 0, "опционы есть только у BTC/ETH — по этой монете нет" if c not in ("BTC_USDT", "ETH_USDT") else "нет живых данных", 0.0, "—")
    # голоса ядра бота (ядро, модель, компас, психология, новости, события бирж, тренды…), без Кореи
    core = B1.core_coin(c[:-5])
    for v in core.get("голоса") or []:
        code = str(v.get("code", ""))
        if code.lower().startswith(B1.KR): continue
        w, sc = core_weight(code)
        add(code, (1 if (v.get("dir") or 0) * d > 0 else -1 if (v.get("dir") or 0) * d < 0 else 0), str(v.get("why") or "")[:90], w, sc)
    return V

def judge(V):
    """Правила до решения: не в одиночку, сумма > 0, нет сильного противоречия."""
    score = round(sum(w * v for _, v, w, _, _ in V), 2)
    pro = [x for x in V if x[1] > 0 and x[2] > 0]; con = [x for x in V if x[1] < 0 and x[2] > 0]
    s_pro = [x for x in pro if x[2] >= 0.5]; s_con = [x for x in con if x[2] >= 0.5]
    if s_pro and s_con: return score, f"НЕ ВХОДИТЬ: сильные источники спорят ({', '.join(x[0] for x in s_pro)} против {', '.join(x[0] for x in s_con)})"
    if not pro: return score, "НЕ ВХОДИТЬ: кроме графика никто не за"
    if score <= 0: return score, f"НЕ ВХОДИТЬ: сумма голосов {score}"
    return score, None

# ───────────────────────── математик: похожие случаи из истории ─────────────────────────
LIB_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/smclib/lib.json"
LIB = {}
FK = ["тренд", "зона", "R%", "ц1R", "ц2R", "вол%", "ход24%", "btc24%"]
FW = np.array([1.0, 1.0, 1.0, 1.5, 0.5, 1.0, 1.0, 1.0])

def lib():
    if "rows" not in LIB:
        try:
            d = requests.get(LIB_URL + f"?{int(time.time())}", timeout=60).json(); cols = d["cols"]; R_ = d["rows"]
            LIB["cols"] = cols; LIB["rows"] = R_; ix = {c: i for i, c in enumerate(cols)}
            LIB["pair"] = np.array([r[ix["пара"]] for r in R_]); LIB["side"] = np.array([r[ix["сторона"]] for r in R_], int)
            LIB["X"] = np.array([[r[ix[k]] for k in FK] for r in R_], float)
            LIB["Y"] = np.array([[r[ix["ц1"]], r[ix["ц2"]], r[ix["стоп"]], r[ix["итог%"]]] for r in R_], float)
            LIB["coin"] = [r[ix["монета"]] if "монета" in ix else "?" for r in R_]; LIB["t"] = [r[ix["t"]] for r in R_]
            K.log(f"библиотека случаев: {len(R_)}")
        except Exception as e:
            LIB["rows"] = []; K.log("библиотеки случаев нет:", str(e)[:80])
    return LIB

def mathx(sp):
    """Расчёт, а не мнение: ~60 самых похожих исторических случаев, базовая частота типа, вероятность без перевеса, досягаемость."""
    e, st_, t1, t2 = sp["entry"], sp["stop"], sp["t1"], sp["t2"]; E = abs(e)
    d_s, d_1 = abs(e - st_) / E * 100, abs(t1 - e) / E * 100
    m = {"без_перевеса_%": round(100 * d_s / (d_s + d_1)), "стоп_%": round(d_s, 2), "цель1_%": round(d_1, 2)}
    bars = sp["hold"] * 3600 // {"5m": 300, "15m": 900, "1h": 3600}[sp["tf"]]
    m["досягаемость"] = round(d_1 / max(1e-9, sp["feat"]["вол%"] * math.sqrt(bars)), 2)
    m["плечо_не_больше"] = int(max(1, min(20, 100 // (d_s + 1.0))))
    L = lib()
    if L.get("rows"):
        sel = (L["pair"] == sp["pair"]) & (L["side"] == sp["side"])
        X, Y = L["X"][sel], L["Y"][sel]
        if len(X) >= 100:
            x = np.array([sp["feat"][k] for k in FK], float)
            mu, sd = np.nanmean(X, 0), np.nanstd(X, 0) + 1e-9
            D = np.sqrt(np.nansum((((X - mu) / sd - (x - mu) / sd) * FW) ** 2, 1))
            k = np.argsort(D)[:60]; Yk = Y[k]
            idx = np.where(sel)[0][k[:8]]
            m["случаи"] = [{"дата": time.strftime("%d.%m.%Y", time.gmtime(L["t"][q])), "монета": str(L["coin"][q]).replace("_USDT", ""),
                            "сторона": int(L["side"][q]), "R%": round(float(L["X"][q][2]), 2), "тренд": int(L["X"][q][0]),
                            "зона": int(L["X"][q][1]), "ц1": int(L["Y"][q][0]), "ц2": int(L["Y"][q][1]), "стоп": int(L["Y"][q][2]),
                            "итог%": float(L["Y"][q][3])} for q in idx]
            m.update({"похожих": int(len(k)), "похожие_цель1_%": round(100 * Yk[:, 0].mean()), "похожие_цель2_%": round(100 * Yk[:, 1].mean()),
                      "похожие_стоп_%": round(100 * Yk[:, 2].mean()), "похожие_итог_%": round(float(Yk[:, 3].mean()), 2),
                      "цель2_если_цель1_%": round(100 * Yk[:, 1].sum() / max(1, Yk[:, 0].sum()))})
            tsel = sel & ((L["X"][:, 0] == 1) == (sp["type"] in ("S2", "S4"))) & ((L["X"][:, 1] == 1) == (sp["type"] in ("S3", "S4")))
            Yt = L["Y"][tsel]
            if len(Yt): m.update({"тип_случаев": int(len(Yt)), "тип_цель1_%": round(100 * Yt[:, 0].mean()), "тип_итог_%": round(float(Yt[:, 3].mean()), 2)})
    m["опора_%"] = m.get("похожие_цель1_%", m["без_перевеса_%"])
    return m

def math_text(m):
    t = (f"Без всякого перевеса (случайное блуждание) цель 1 раньше стопа: {m['без_перевеса_%']}% (стоп {m['стоп_%']}%, цель 1 {m['цель1_%']}%). "
         f"Досягаемость цели 1 за срок: {m['досягаемость']} обычного хода (≤1 — реально, >1.5 — далеко). Безопасное плечо: не больше {m['плечо_не_больше']}x.")
    if "похожих" in m:
        t += (f"\nПохожие случаи из истории (SMC, 143 монеты, {m['похожих']} ближайших по признакам): цель 1 раньше стопа {m['похожие_цель1_%']}%, "
              f"цель 2 {m['похожие_цель2_%']}%, стоп {m['похожие_стоп_%']}%, средний итог после издержек {m['похожие_итог_%']:+}%.")
    if "тип_случаев" in m:
        t += f"\nВесь этот тип сетапа на этой паре ТФ: {m['тип_случаев']} случаев, цель 1 раньше стопа {m['тип_цель1_%']}%, итог {m['тип_итог_%']:+}%."
    return t

def ev(p, cd, m):
    e = cd["вход"]; g1 = abs(cd["цель1"] - e) / e; g2 = abs(cd["цель2"] - e) / e; L_ = abs(e - cd["стоп"]) / e
    q2 = m.get("цель2_если_цель1_%", 40) / 100
    return p * (0.5 * g1 + 0.5 * q2 * g2) - (1 - p) * L_ - COST

def calib(cards):
    xs = [c for c in cards if c.get("v") == 2 and c.get("исход") and c["исход"].get("итог") != "не исполнено"
          and c.get("решение") in ("ЛОНГ", "ШОРТ") and c.get("вероятность") is not None]
    if not xs: return "калибровки ещё нет"
    out = []
    for a, b in ((0, 50), (50, 60), (60, 70), (70, 80), (80, 101)):
        g = [c for c in xs if a <= float(c["вероятность"]) < b]
        if g: out.append(f"{a}–{min(b, 100)}%: сбылось {sum('цель 1' in c['исход']['итог'] for c in g)} из {len(g)}")
    return "; ".join(out)

# ───────────────────────── картинка ─────────────────────────
def picture(sp, path, plan=None):
    try: import matplotlib
    except ImportError:
        subprocess.run(["pip", "install", "-q", "matplotlib"], capture_output=True, timeout=300); import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cs = sp["candles"][-100:]; n = len(cs)
    fig, ax = plt.subplots(figsize=(12, 6.5), dpi=110); fig.patch.set_facecolor("white")
    for i, (t, o, h, l, c, v) in enumerate(cs):
        col = "#26a69a" if c >= o else "#ef5350"
        ax.vlines(i, l, h, color=col, linewidth=0.8)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o, c)), 0.7, max(abs(c - o), (h - l) * 0.01 + 1e-12), color=col))
    lo = min(x[3] for x in cs); hi = max(x[2] for x in cs)
    p = plan or sp
    levels = [("вход", p["entry"], "#1565c0"), ("стоп", p["stop"], "#c62828"), ("цель 1", p["t1"], "#2e7d32"), ("цель 2", p["t2"], "#1b5e20")]
    for a, b in sp["zones"]:
        if b >= lo * 0.97 and a <= hi * 1.03:
            ax.add_patch(plt.Rectangle((0, a), n + 25, b - a, color="#ffb300", alpha=0.15, linewidth=0))
    for name, y, col in levels:
        ax.axhline(y, color=col, linestyle="--", linewidth=1.1)
        ax.text(n + 26, y, f"{name} {fmt(y)}", color=col, va="center", fontsize=9, bbox=dict(facecolor="white", edgecolor="none", pad=1))
    # где сняли ликвидность и где слом структуры
    w = cs[-16:]; k0 = n - len(w)
    if sp["side"] > 0: i_s = k0 + min(range(len(w)), key=lambda i: w[i][3]); y_s = cs[i_s][3]
    else: i_s = k0 + max(range(len(w)), key=lambda i: w[i][2]); y_s = cs[i_s][2]
    ax.annotate("снятие ликвидности", xy=(i_s, y_s), xytext=(max(0, i_s - 22), y_s - (hi - lo) * 0.07 * sp["side"]), fontsize=8, color="#6d4c41",
                arrowprops=dict(arrowstyle="->", color="#6d4c41"), va="center")
    ax.annotate("слом структуры", xy=(n - 1, cs[-1][4]), xytext=(n - 18, cs[-1][4] + (hi - lo) * 0.08 * sp["side"]), fontsize=8,
                color="#37474f", arrowprops=dict(arrowstyle="->", color="#37474f"))
    # путь цены: сейчас → цель 1 → цель 2
    x0 = n - 1; ax.plot([x0, x0 + 10, x0 + 22], [sp["last"], p["t1"], p["t2"]], color="#6a1b9a", linewidth=1.6, linestyle=":")
    ax.annotate("", xy=(x0 + 22, p["t2"]), xytext=(x0 + 10, p["t1"]), arrowprops=dict(arrowstyle="->", color="#6a1b9a"))
    ys = [y for _, y, _ in levels] + [lo, hi]
    pad = (max(ys) - min(ys)) * 0.05; ax.set_ylim(min(ys) - pad, max(ys) + pad); ax.set_xlim(-1, n + 40)
    step = max(1, n // 8)
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([time.strftime("%d.%m %H:%M", time.gmtime(cs[i][0] + 3 * 3600)) for i in range(0, n, step)], fontsize=8)
    side = "ЛОНГ" if sp["side"] > 0 else "ШОРТ"
    ax.set_title(f"{sp['c'][:-5]} · {LIVE_NAME[sp['pair']]} · {side} · {TYPE_NAME[sp['type']]}  (жёлтое — зоны старшего ТФ)", fontsize=11)
    ax.grid(alpha=0.2); fig.tight_layout(); fig.savefig(path); plt.close(fig)
    return path

# ───────────────────────── решение Opus ─────────────────────────
SYSTEM = """Ты — председатель совета экспертов мирового уровня. Перед тобой точка входа, найденная разметкой графика.
Помни факт: сама разметка (снятие ликвидности → зона → слом) на истории 143 монет перевеса НЕ дала — цель 1 раньше стопа в 44–48%,
после комиссий минус. Значит, сделку оправдывает только то, что сверх разметки видят эксперты и расчёт.

Сначала ОТКРОЙ И ПОСМОТРИ КАРТИНКУ chart.png (инструмент Read): свечи, жёлтые зоны старшего ТФ, вход, стоп, цели, путь цены.

Проведи совет. Каждый эксперт думает НЕЗАВИСИМО, по своим данным, и голосует ЗА / ПРОТИВ / НЕЙТРАЛЬНО с уверенностью 0–100:
1. Аналитик структуры (SMC): тренд старшего ТФ, какую ликвидность сняли, настоящий ли слом, реакция от зоны, встречные зоны и
   пулы ликвидности на пути к целям.
2. Психолог толпы: кто попал в ловушку, кто будет вынужден закрываться и где их стопы; жадность/страх; позиции счетов и крупных.
3. Аналитик потоков: фандинг, открытый интерес, ликвидации, стакан, крупные трейдеры Hyperliquid — куда толкают деньги.
4. Математик: опирается ТОЛЬКО на расчёт (похожие случаи из истории, вероятность без перевеса, досягаемость). Его вероятность —
   якорь всего совета.
5. Аналитик рынка: BTC, режим рынка, сила монеты против рынка.
6. Риск-менеджер: соотношение цель/стоп, безопасное плечо (ликвидация должна быть дальше стопа), что потеряем при ошибке.
7. Адвокат дьявола: самый сильный довод ПРОТИВ сделки.
Голоса источников системы даны с весами по их живому счёту — ни один источник не решает в одиночку.

Председатель: начни с вероятности математика и сдвигай её только на силу доводов, которых нет в расчёте (обычно не больше чем на
10–15 пунктов). Вероятность — честная и откалиброванная: при 60% ты ошибаешься в 40 случаях из 100. Можешь уточнить вход
(диапазон), цель 1 (ближайшая ликвидность), цель 2 (уровень старшего ТФ), стоп (там, где идея ломается); цель 1 / стоп ≥ 1,0.
НЕ ВХОДИТЬ, если: эксперты сильно спорят, ожидаемый результат после комиссий 0,2% не в плюсе, движение уже прошло, мутно.
Свои прошлые ошибки на похожих сетапах (даны ниже) не повторяй.
Не зацикливайся на одном сценарии: перед решением опиши 3–4 картины (продолжение, разворот, боковик, пробой) с вероятностями
(сумма 100) и выбери. Сверься с памятью случаев (похожие прошлые графики и их итог) и с подтверждёнными уроками.

Ответ — ТОЛЬКО JSON, по-русски, простыми словами. Внутри текста не используй двойные кавычки " — только «ёлочки»."""

def deep_prompt(sp, V, verdict, pack, hist, mistakes, m=None, memory="", lessons=None):
    vt = "\n".join(f"- {n}: {'ЗА' if v > 0 else 'ПРОТИВ' if v < 0 else 'нейтрально'}, вес {w} ({sc}) — {why}" for n, v, w, why, sc in V)
    side = "ЛОНГ" if sp["side"] > 0 else "ШОРТ"
    return (f"ТОЧКА ВХОДА: {sp['c'][:-5]} · {LIVE_NAME[sp['pair']]} · {side} · сетап «{TYPE_NAME[sp['type']]}»\n"
            f"Разметка: вход {fmt(sp['entry'])} (цена сейчас {fmt(sp['last'])}), стоп {fmt(sp['stop'])}, цель 1 {fmt(sp['t1'])}, "
            f"цель 2 {fmt(sp['t2'])}, риск {sp['R%']}%, срок {sp['hold']} ч. Зоны старшего ТФ: "
            f"{'; '.join(f'{fmt(a)}–{fmt(b)}' for a, b in sp['zones']) or 'нет'}.\n"
            f"Такие сетапы на истории: {hist}\n\nРАСЧЁТ МАТЕМАТИКА:\n{math_text(m) if m else 'нет'}\n\n"
            f"ГОЛОСА ИСТОЧНИКОВ (сумма с весами: {verdict}):\n{vt}\n\n"
            f"ВСЕ ДАННЫЕ ПО МОНЕТЕ:\n{pack}\n\nСВОИ ПРОШЛЫЕ ОШИБКИ НА ПОХОЖИХ СЕТАПАХ:\n{mistakes}\n\n"
            f"ПАМЯТЬ СЛУЧАЕВ — похожие прошлые графики и чем закончились (история SMC и свои тени):\n{memory or 'пока нет'}\n\n"
            f"ПОДТВЕРЖДЁННЫЕ УРОКИ (из теней, после комиссий):\n{chr(10).join('- ' + x for x in (lessons or [])) or 'пока нет'}\n\n"
            "Ответ JSON: {\"совет\": [{\"эксперт\": \"структура|психология|потоки|математик|рынок|риск|адвокат дьявола\", "
            "\"голос\": \"ЗА|ПРОТИВ|НЕЙТРАЛЬНО\", \"уверенность\": 0–100, \"довод\": \"одна строка\"}, … все 7], "
            "\"решение\": \"" + side + "\"|\"НЕ ВХОДИТЬ\", \"вход_от\": число, \"вход_до\": число, \"цель1\": число, "
            "\"цель2\": число, \"стоп\": число, \"вероятность_цели1\": 0–100, \"что_произошло\": [\"строка 1\", \"строка 2\"], "
            "\"за\": \"кратко: какие эксперты и источники за\", \"против\": \"кратко: какие против\", \"главный_риск\": \"одна строка\", "
            "\"сценарии\": [{\"картина\": \"продолжение|разворот|боковик|пробой\", \"вероятность\": 0–100, \"что_дальше\": \"одна строка\"}, … 3–4, "
            "сумма вероятностей 100], \"выбранный_сценарий\": \"какая картина и почему — одна строка\"}")

def ask_opus(system, user, png):
    """Claude Code -p, Opus, может открыть картинку (только инструмент Read), в отдельной папке."""
    if not B1.claude_on(): return None, "ИИ не подключён"
    wd = tempfile.mkdtemp(); import shutil; shutil.copy(png, os.path.join(wd, "chart.png"))
    for m in ("opus", "sonnet"):
        cmd = ["claude", "-p", "--model", m, "--output-format", "json", "--max-turns", "4", "--allowedTools", "Read",
               "--effort", "high", "--system-prompt", system]
        try:
            p = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=900, cwd=wd)
            if p.returncode != 0 and "effort" in (p.stderr or "").lower():
                cmd = [x for x in cmd if x not in ("--effort", "high")]
                p = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=900, cwd=wd)
            j = json.loads((p.stdout or "").strip() or "{}")
        except Exception as e:
            B1.DIAG.append({"где": f"opus {m}", "ошибка": str(e)[:200]}); continue
        res = j.get("result")
        if j.get("is_error") or not isinstance(res, str) or not res.strip():
            why = str(res or j.get("subtype") or "")[:200]
            if "limit" in why.lower(): B1.LIMIT["да"] = why
            B1.DIAG.append({"где": f"opus {m}", "ошибка": why}); continue
        used = list((j.get("modelUsage") or {}).keys()); B1.AI["ok"] = int(time.time())
        return res, (used[0] if used else f"claude-{m}")
    return None, "нет ответа"

# ───────────────────────── проверка и учёба ─────────────────────────
def resolve(cd, now):
    """Вход засчитывается, только если цена дошла до середины диапазона входа в окне min(2 ч, срок/3); иначе «не исполнено».
    Дальше: цель 1 (половина), цель 2 или безубыток, стоп, срок — по 5-мин свечам."""
    return resolve_levels(cd["монета"], 1 if cd["решение"] == "ЛОНГ" else -1, cd["вход"], cd["стоп"], cd["цель1"], cd["цель2"],
                          cd["t"], cd["срок_ч"], now, need_touch=True)

def resolve_levels(c, d, e, stop, t1, t2, t0, hold_h, now, need_touch=False):
    end = t0 + hold_h * 3600
    cs = K.fut_candles(c, "5m", t0, min(now, end) + 300, step=300); ks = sorted(k for k in cs if k >= t0 - 299)
    if not ks: return None
    half = False; r = 0.0
    if need_touch:
        win = t0 + min(2 * 3600, hold_h * 3600 / 3); j0 = None
        for i, k in enumerate(ks):
            if k > win: break
            o, h, l, cl, v = cs[k]
            if l <= e <= h: j0 = i; break
        if j0 is None:
            if now >= win or now >= end: return {"итог": "не исполнено", "р": 0.0, "когда": int(win)}
            return None
        ks = ks[j0:]
    for k in ks:
        o, h, l, cl, v = cs[k]
        hi, lo = (h, l) if d > 0 else (-l, -h)
        E, S_, T1, T2 = (e, stop, t1, t2) if d > 0 else (-e, -stop, -t1, -t2)
        if not half:
            if lo <= S_: return {"итог": "стоп", "р": (S_ - E) / abs(E) - COST, "когда": k}
            if hi >= T1: half = True; r = 0.5 * (T1 - E) / abs(E); continue
        else:
            if lo <= E: return {"итог": "цель 1, остаток в безубыток", "р": r - COST, "когда": k}
            if hi >= T2: return {"итог": "цель 1 и цель 2", "р": r + 0.5 * (T2 - E) / abs(E) - COST, "когда": k}
    if now >= end:
        cl = cs[ks[-1]][3]; X = cl if d > 0 else -cl; E = e if d > 0 else -e
        return {"итог": "срок" + (" (цель 1 была)" if half else ""), "р": r + (0.5 if half else 1) * (X - E) / abs(E) - COST, "когда": ks[-1]}
    return None

def learn(cd, st):
    """Кто был прав: при плюсе — источники «за», при минусе — «против». Веса пересчитываются из этих счётчиков."""
    if cd["исход"]["итог"] == "не исполнено": cd["разбор"] = "вход не исполнен — в учёт не идёт"; return
    win = cd["исход"]["р"] > 0; right, wrong = [], []
    for n, v, w, why, sc in cd.get("голоса") or []:
        if v == 0 or n not in MKT_SRC:
            if v != 0: (right if (v > 0) == win else wrong).append(n)
            continue
        s = st.setdefault("источники", {}).setdefault(n, {"верно": 0, "неверно": 0})
        if (v > 0) == win: s["верно"] += 1; right.append(n)
        else: s["неверно"] += 1; wrong.append(n)
    cd["разбор"] = f"Правы были: {', '.join(right) or 'никто'}; ошиблись: {', '.join(wrong) or 'никто'}."

def track(cards, tp=None):
    xs = [c for c in cards if c.get("исход") and c["исход"].get("итог") != "не исполнено" and c.get("решение") in ("ЛОНГ", "ШОРТ")
          and (tp is None or c.get("сетап") == tp)]
    if not xs: return "сигналов этого типа ещё не было"
    hit = sum("цель 1" in c["исход"]["итог"] for c in xs)
    return f"цель 1 раньше стопа: {hit} из {len(xs)}, в среднем {100 * np.mean([c['исход']['р'] for c in xs]):+.2f}%"

def mistakes(cards, tp, side):
    xs = [c for c in cards if c.get("исход") and c["исход"]["р"] <= 0 and c.get("сетап") == tp and c.get("решение") == side][-5:]
    if not xs: return "пока нет"
    return "\n".join(f"- {c['монета'][:-5]} {time.strftime('%d.%m %H:%M', time.gmtime(c['t'] + 3 * 3600))}: {c['исход']['итог']} "
                     f"{100 * c['исход']['р']:+.2f}%. Думал: {' / '.join(c.get('что_произошло') or [])[:200]}. {c.get('разбор', '')}" for c in xs)

def hist_text(smc, sp):
    t = (smc.get("tests_by") or {}).get(f"{sp['type']}_{sp['pair']}")
    if not t: return "проверка на истории ещё не готова"
    s = t.get("поиск") or {}; b = t.get("разбивка_поиска") or {}
    return (f"{t.get('вердикт')}; на поиске {s.get('n')} сделок, в среднем {s.get('мера_%')}% после издержек, t {s.get('t')}, "
            f"цель 1 раньше стопа {b.get('цель1_раньше_стопа_%')}%")

def jparse2(s):
    """JSON из ответа: без ```-оград, с запасными попытками (лишние запятые, кавычки внутри текста)."""
    if not s: return None
    t = re.sub(r"<think>.*?</think>", "", s, flags=re.S)
    t = re.sub(r"```(?:json)?", "", t).strip()
    i = t.find("{")
    if i < 0: return None
    try: return json.JSONDecoder().raw_decode(t[i:])[0]
    except Exception: pass
    u = t[i:t.rfind("}") + 1]
    u = re.sub(r",\s*([}\]])", r"\1", u)                                   # лишние запятые
    u = u.replace("\u201c", "«").replace("\u201d", "»").replace("\u201e", "«")  # типографские кавычки
    try: return json.loads(u)
    except Exception: pass
    # кавычка внутри текста: внутри строки " закрывает её, только если дальше идёт : , } ] — иначе экранируем
    out, ins, k = [], False, 0
    while k < len(u):
        ch = u[k]
        if ch == "\\" and ins: out.append(u[k:k + 2]); k += 2; continue
        if ch == '"':
            if not ins: ins = True; out.append(ch)
            else:
                nxt = u[k + 1:].lstrip()[:1]
                if nxt in (":", ",", "}", "]", ""): ins = False; out.append(ch)
                else: out.append('\\"')
        else: out.append(ch)
        k += 1
    try: return json.loads("".join(out))
    except Exception: return B1.jparse(s)

# ───────────── теневой учёт (аудит 19.12): каждая точка — и отсеянная, и с отказом совета — проверяется по ценам ─────────────
def shadow_add(sh, sp, score, why, now):
    if any(x["c"] == sp["c"] and x["pair"] == sp["pair"] and x["side"] == sp["side"] and x["t"] > now - sp["hold"] * 3600 for x in sh[-400:]):
        return None
    x = {"t": now, "c": sp["c"], "pair": sp["pair"], "type": sp["type"], "side": sp["side"], "e": sp["last"], "stop": sp["stop"],
         "t1": sp["t1"], "t2": sp["t2"], "hold": sp["hold"], "сумма": score, "группа": "отсеяна голосами" if why else "прошла голоса",
         "правило": why, "feat": sp.get("feat")}
    sh.append(x); return x

def shadow_resolve(sh, now, limit=30):
    n = 0
    for x in sh:
        if n >= limit: break
        if x.get("исход") or now < x["t"] + x["hold"] * 3600 + 300: continue
        try:
            r = resolve_levels(x["c"], x["side"], x["e"], x["stop"], x["t1"], x["t2"], x["t"], x["hold"], now)
            if r: x["исход"] = {"итог": r["итог"], "р": round(r["р"], 5)}
        except Exception as e:
            x["исход"] = {"итог": "ошибка", "р": 0.0}; K.log("тень", x["c"], str(e)[:60])
        n += 1

def shadow_text(sh):
    G = collections.defaultdict(list)
    for x in sh:
        if x.get("исход") and x["исход"]["итог"] not in ("ошибка",):
            G[x.get("совет_решение") and f"совет: {x['совет_решение']}" or x["группа"]].append(x["исход"])
    if not G: return "теневых итогов ещё нет"
    return "; ".join(f"{g}: {len(v)} шт., цель 1 раньше стопа {100 * np.mean(['цель 1' in o['итог'] for o in v]):.0f}%, "
                     f"в среднем {100 * np.mean([o['р'] for o in v]):+.2f}%" for g, v in sorted(G.items()))

def tg_photo(png, caption):
    t = os.environ.get("TG_BOT_TOKEN", "").strip(); ch = os.environ.get("TG_CHAT_ID", "").strip()
    if t.startswith("bot"): t = t[3:]
    if not t or not ch: K.log("Telegram: нет секретов"); return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{t}/sendPhoto", data={"chat_id": ch, "caption": caption[:1024]},
                          files={"photo": open(png, "rb")}, timeout=40)
        if r.status_code != 200:
            try: K.log("Telegram: HTTP", r.status_code, str(r.json().get("description"))[:100])
            except Exception: K.log("Telegram: HTTP", r.status_code)
            return B1.tg(caption)
        K.log("Telegram: карточка с картинкой отправлена"); return True
    except Exception as e:
        K.log("Telegram:", str(e)[:80]); return B1.tg(caption)

def council_text(cd):
    cs = cd.get("совет") or []
    za = sum(str(x.get("голос", "")).upper().startswith("ЗА") for x in cs); pr = sum(str(x.get("голос", "")).upper().startswith("ПРОТ") for x in cs)
    lines = [f"🧠 Совет по {cd['монета'][:-5]}: {za} за, {pr} против, {len(cs) - za - pr} нейтрально"]
    for x in cs[:7]:
        g = str(x.get("голос", "")); em = "✅" if g.upper().startswith("ЗА") else "❌" if g.upper().startswith("ПРОТ") else "➖"
        lines.append(f"{em} {x.get('эксперт')}: {str(x.get('довод', ''))[:150]} ({x.get('уверенность')}%)")
    m = cd.get("математика") or {}
    if "похожих" in m:
        lines.append(f"📐 Похожие случаи ({m['похожих']}): цель 1 раньше стопа {m['похожие_цель1_%']}%, итог {m['похожие_итог_%']:+}% · без перевеса {m['без_перевеса_%']}%")
    sc = cd.get("сценарии") or []
    if sc:
        lines.append("Сценарии: " + " · ".join(f"{x.get('картина')} {x.get('вероятность')}%" for x in sc[:4] if isinstance(x, dict))
                     + (f" → {cd.get('выбранный_сценарий', '')[:120]}" if cd.get("выбранный_сценарий") else ""))
    lines.append(f"Главный риск: {cd.get('главный_риск', '')[:200]}")
    if cd.get("правило"): lines.append(f"Правило: {cd['правило']}")
    return "\n".join(lines)

def caption(cd, demo=False):
    side = cd["решение"]; em = "🟢" if side == "ЛОНГ" else "🔴"
    return ((("ДЕМО по запросу · " if demo else "") +
             f"{em} {side} {cd['монета'][:-5]} · {LIVE_NAME[cd['пара']]} · {TYPE_NAME[cd['сетап']]}\n"
             f"Вход {fmt(cd['вход_от'])}–{fmt(cd['вход_до'])} · Цель 1 {fmt(cd['цель1'])} · Цель 2 {fmt(cd['цель2'])} · Стоп {fmt(cd['стоп'])} · срок {cd['срок_ч']} ч\n"
             f"{' '.join(cd.get('что_произошло') or [])[:300]}\n"
             f"За: {cd.get('за', '')[:160]}\nПротив: {cd.get('против', '')[:160]}\n"
             f"Цель 1 раньше стопа: {cd.get('вероятность')}% · ожидание после комиссий {cd.get('ожидание_%', 0):+}% · "
             f"плечо не больше {(cd.get('математика') or {}).get('плечо_не_больше', '?')}x\nТакие сигналы: {cd.get('счёт_типа')}\n"
             f"Бумага, не сделка · {cd.get('модель')}"))

def valid(cd):
    d = 1 if cd["решение"] == "ЛОНГ" else -1
    try:
        e = (cd["вход_от"] + cd["вход_до"]) / 2
        ok = d * (cd["цель2"] - cd["цель1"]) >= 0 and d * (cd["цель1"] - e) > 0 and d * (e - cd["стоп"]) > 0
        rr = abs(cd["цель1"] - e) / abs(e - cd["стоп"])
        return ok and rr >= 1.0 and abs(e / cd["цена_при_решении"] - 1) <= 0.01
    except Exception:
        return False

# ───────────────────────── главный цикл ─────────────────────────
def main(out):
    now = int(time.time()); os.makedirs(out, exist_ok=True)
    led = {}
    lf = os.environ.get("LEDGER_FILE", "")
    if lf and os.path.exists(lf) and os.path.getsize(lf) > 10:
        try: led = json.load(open(lf))                               # свежий журнал из ветки (не кэш raw)
        except Exception: led = {}
    if not led:
        try: led = requests.get(LEDGER_URL + f"?{now}", timeout=30).json()
        except Exception: led = {}
    cards = led.get("cards") or []; st = led.get("state") or {}; sh = led.get("тени") or []
    try:
        smc = requests.get(SMC_URL + f"?{now}", timeout=30).json(); smc["tests_by"] = {t["id"].replace("SMC1_", ""): t for t in smc.get("tests") or []}
    except Exception: smc = {}
    # 1) проверка открытых карточек и учёба
    for cd in cards:
        if cd.get("v") == 2 and cd.get("решение") in ("ЛОНГ", "ШОРТ") and not cd.get("исход"):
            try:
                r = resolve(cd, now)
                if r: cd["исход"] = r; learn(cd, st); K.log("итог", cd["монета"], r["итог"], f"{100 * r['р']:+.2f}%", cd["разбор"])
            except Exception as e: K.log("проверка", cd.get("монета"), str(e)[:80])
    shadow_resolve(sh, now)
    # 2) сутки: строка счёта и тревога по Корее
    day = time.strftime("%Y-%m-%d", time.gmtime(now + 3 * 3600))
    if time.gmtime(now + 3 * 3600).tm_hour >= 9 and st.get("день_строки") != day:
        x24 = [c for c in cards if c.get("v") == 2 and c["t"] > now - 86400 and c.get("решение") in ("ЛОНГ", "ШОРТ")]
        B1.tg(f"🧠 Эксперт за сутки: карточек {len(x24)}. Всего: {track(cards)}.\nЧестность вероятностей: {calib(cards)}.\n"
              f"Тени (все точки, без отбора): {shadow_text(sh)}.")
        st["день_строки"] = day
    # 3) поиск точек входа по всем ликвидным монетам
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    coins = [x["contract"] for x in sorted(tk, key=lambda x: -f(x.get("volume_24h_quote") or 0))
             if x.get("contract", "").endswith("_USDT") and f(x.get("volume_24h_quote") or 0) >= MIN_VOL][:N_COINS]
    hh = time.gmtime(now + 3 * 3600)
    if (hh.tm_hour > 8 or (hh.tm_hour == 8 and hh.tm_min >= 30)) and st.get("разбор_день") != day:
        try:
            bb = SN.candles("BTC_USDT", "1h", 40); bt = {x[0]: x[4] for x in bb}
            btc6 = {t: round((bt[t] / bt[t - 6 * 3600] - 1) * 100, 1) for t in bt if t - 6 * 3600 in bt}
            ask = lambda m, s_, u: B1.ask_claude(m, s_, u, "high")
            feed = FEED.load_feed(now, 54); meta = FEED.load_meta(now)
            nw = (B1.bot("/news", n=800) or {}).get("новости") or []; unl = LAB.load_unlocks()
            ALL = LAB.load_all(coins[:101], now, B1.bot, feed, meta, nw, unl); W = LAB.window(ALL, now)
            K.log(f"лаборатория мозга: монет {len(ALL)}, монето-часов в окне {len(W)}, снимков записи {len(feed)}, новостей xnews {len(nw)}, "
                  f"разлоков {sum(len(v) for v in (unl or {}).values())}, монет с сектором {sum(1 for S_ in ALL.values() if S_.get('сектор'))}")
            def base_fn(mv):
                S_ = ALL.get(mv["c"]); i_ = int(np.searchsorted(S_["T"], mv["начало"])) if S_ else None
                m_ = LAB.metrics_at(S_, i_) if S_ else None
                return LAB.base_rate(W, LAB.flagset(m_), mv["side"]) if m_ else None
            R = BL.missed_report(coins[:101], now, sh, cards, btc6, ask, jparse2, base_fn, LAB.FAILED_TXT, ", ".join(LAB.METRICS))
            reg = led.setdefault("реестр", {})
            n0 = LAB.registry_seed(reg, now)
            n1 = LAB.registry_add(reg, R.get("признаки"), "разбор", now)
            CC = LAB.case_control(ALL, R.get("движения") or [], ask, jparse2, now)
            n2 = LAB.registry_add(reg, CC.get("признаки"), "случай-контроль", now)
            LAB.registry_day(reg, W, day)
            led.setdefault("слепые", []).append(CC); led["слепые"] = led["слепые"][-200:]
            if any(r.get("пустышка_прошла") for r in LAB.registry_score(reg)):
                B1.tg("⚠️ Лаборатория мозга: признак-пустышка прошёл проверку — метод сломан, разбираюсь. Новых предложений не будет до починки.")
            txt = BL.missed_text(R)
            if CC.get("групп"):
                txt += ((f"\n🎯 Случай — контроль вслепую: Opus угадал победителя {CC['угадал']} из {CC['ответов']} (случайно — 1 из 5). "
                         f"Отличие не нашлось: {sum('не нашл' in str(g.get('отличие', '')).lower() for g in CC['группы'])}. " if CC["ответов"] else
                         f"\n🎯 Случай — контроль вслепую: ИИ не ответил, {CC['групп']} групп промахами не считаю. ") +
                        f"Новых признаков в реестр: {n0 + n1 + n2} (всего {len(reg)}).")
            B1.tg(txt); st["разбор_движений"] = txt
            led.setdefault("разборы", []).append(R); K.log("разбор движений:", R.get("движений"), "групп:", CC.get("групп"))
        except Exception as e:
            K.log("разбор движений:", str(e)[:120])
        st["разбор_день"] = day
    if hh.tm_wday == 6 and hh.tm_hour >= 9 and st.get("неделя_лаб") != day:                       # воскресенье: 3 строки
        try:
            lines = LAB.weekly_lines(led.get("реестр") or {}, led.get("слепые") or [])
            B1.tg("🧪 Лаборатория мозга за неделю:\n" + "\n".join(lines)); st["неделя_лаб_строки"] = lines
        except Exception as e: K.log("неделя лаборатории:", str(e)[:100])
        st["неделя_лаб"] = day
    if now >= 1798243200 and now - float((st.get("уроки") or {}).get("t") or 0) >= 7 * 86400:      # с 26.12, раз в неделю
        try:
            Lw = BL.weekly_lessons(sh, lambda m, s_, u: B1.ask_claude(m, s_, u, "high"), jparse2, now); st["уроки"] = Lw
            B1.tg("📚 Свод уроков за неделю (только подтверждённое тенями после комиссий):\n" +
                  ("\n".join("- " + x for x in Lw["уроки"]) or Lw.get("текст", "")))
        except Exception as e:
            K.log("уроки:", str(e)[:120])
    busy = {c["монета"] for c in cards if c.get("v") == 2 and not c.get("исход") and c.get("решение") in ("ЛОНГ", "ШОРТ")}
    busy |= {c["монета"] for c in cards if c.get("v") == 2 and c["t"] > now - 6 * 3600}
    try:
        bb = SN.candles("BTC_USDT", "1h", 26); BTC24["v"] = (bb[-1][4] / bb[-25][4] - 1) * 100
    except Exception: BTC24["v"] = 0.0
    t0 = time.time(); found = []
    with ThreadPoolExecutor(6) as ex:
        for res in ex.map(lambda c: scan_coin(c, now), coins): found += res
    K.log(f"монет {len(coins)}, точек входа {len(found)} за {time.time() - t0:.0f} с")
    B1.sys_load()
    force = ""
    try: force = open(os.path.join(os.path.dirname(__file__), "FORCE3.txt")).read().strip()
    except Exception: pass
    demo = bool(force) and st.get("force_done") != force
    if demo and not lib().get("rows"):
        demo = False; K.log("демо-карточки отложены: библиотека похожих случаев ещё строится")
    # 4) голоса и правила; Корея — мимо
    cands = []
    order_ = {"S4": 0, "S2": 1, "S3": 2, "S1": 3}
    for sp in sorted(found, key=lambda s: (order_[s["type"]], -s["R%"])):
        if sp["c"] in busy or any(x[0]["c"] == sp["c"] for x in cands): continue
        if B1.korean(sp["c"]): K.log("Корея — не беру:", sp["c"]); continue
        try: V = votes(sp, st)
        except Exception as e: K.log("голоса", sp["c"], str(e)[:80]); continue
        score, stop_why = judge(V)
        K.log("точка", sp["c"], sp["pair"], sp["type"], "лонг" if sp["side"] > 0 else "шорт", "сумма", score, stop_why or "→ эксперту")
        sp["тень"] = shadow_add(sh, sp, score, stop_why, now)
        cands.append((sp, V, score, stop_why))
        if len(cands) >= 12: break
    go = [x for x in cands if not x[3]]
    go.sort(key=lambda x: -x[2])
    if demo:                                                             # 3 карточки по запросу владельца: лучшие точки без Кореи
        go = sorted(cands, key=lambda x: (x[3] is not None, -x[2]))[:3]
    limit = 3 if demo else PER_RUN
    if (st.get("решений") or {}).get("день") != day: st["решений"] = {"день": day, "n": 0}
    pause = float(st.get("пауза_до") or 0)
    new = []
    for sp, V, score, why in go[:limit]:
        if now < pause or (not demo and st["решений"]["n"] >= PER_DAY) or B1.LIMIT: break
        mm = mathx(sp)
        if not demo:
            pre = ev(min(0.95, (mm["опора_%"] + 15) / 100), {"вход": sp["entry"], "цель1": sp["t1"], "цель2": sp["t2"], "стоп": sp["stop"]}, mm)
            skip = "риск меньше 0,8% — комиссия съедает ход" if sp["R%"] < 0.8 else (
                   f"даже с запасом +15 п. к расчёту ожидание {100 * pre:+.2f}% — не в плюсе" if pre <= 0 else None)
            if skip:
                K.log("до совета отсеяно", sp["c"], skip)
                if sp.get("тень"): sp["тень"]["группа"] = "отсеяна до совета (расчёт)"; sp["тень"]["правило"] = skip
                continue
        pic = f"chart_{sp['c'][:-5]}_{time.strftime('%Y%m%d_%H%M', time.gmtime(now + 3 * 3600))}.png"
        try: png = picture(sp, os.path.join(out, pic))
        except Exception as e: K.log("картинка", sp["c"], str(e)[:80]); continue
        pack, last, _, _ = B1.coin_pack(sp["c"])
        side = "ЛОНГ" if sp["side"] > 0 else "ШОРТ"
        memory = BL.cases_text(mm.get("случаи") or [], BL.own_cases(sh, sp))
        ans, mdl = ask_opus(SYSTEM, deep_prompt(sp, V, f"{score}" + (f" — {why}" if why else ""), pack, hist_text(smc, sp),
                                                mistakes(cards, sp["type"], side), mm, memory, (st.get("уроки") or {}).get("уроки")), png)
        st["решений"]["n"] += 1
        j = jparse2(ans) if ans else None
        if not j:
            K.log("ответ Opus не разобран", sp["c"], str(ans)[:200]); B1.DIAG.append({"где": f"разбор {sp['c']}", "ответ": str(ans)[:6000]}); continue
        dec = str(j.get("решение", "")).upper()
        cd = {"v": 2, "t": now, "монета": sp["c"], "пара": sp["pair"], "сетап": sp["type"], "решение": "ЛОНГ" if "ЛОНГ" in dec else "ШОРТ" if "ШОРТ" in dec else "НЕ ВХОДИТЬ",
              "вход_от": f(j.get("вход_от")), "вход_до": f(j.get("вход_до")), "цель1": f(j.get("цель1")), "цель2": f(j.get("цель2")),
              "стоп": f(j.get("стоп")), "вероятность": j.get("вероятность_цели1"), "что_произошло": j.get("что_произошло") or [],
              "за": str(j.get("за") or ""), "против": str(j.get("против") or ""), "голоса": V, "сумма_голосов": score,
              "правило": why, "модель": mdl, "цена_при_решении": last or sp["last"], "срок_ч": sp["hold"], "демо": demo,
              "разметка": {k: sp[k] for k in ("entry", "stop", "t1", "t2", "R%", "zones")}, "счёт_типа": track(cards, sp["type"]),
              "совет": j.get("совет") or [], "главный_риск": str(j.get("главный_риск") or ""), "математика": mm, "признаки": sp["feat"],
              "сценарии": j.get("сценарии") or [], "выбранный_сценарий": str(j.get("выбранный_сценарий") or ""), "картинка": pic}
        if cd["решение"] in ("ЛОНГ", "ШОРТ") and cd["решение"] != side: cd["решение"] = "НЕ ВХОДИТЬ"; cd["правило"] = "Opus развернул сторону сетапа"
        if cd["решение"] in ("ЛОНГ", "ШОРТ"):
            if not valid(cd): cd["правило"] = "уровни не прошли проверку"; cd["решение"] = "НЕ ВХОДИТЬ"
            else:
                cd["вход"] = (cd["вход_от"] + cd["вход_до"]) / 2
                p0 = f(cd["вероятность"]); a_ = mm["опора_%"]
                if not math.isfinite(p0): p0 = a_
                p1 = max(a_ - 20, min(a_ + 20, p0))
                if p1 != p0: cd["правило"] = f"вероятность совета {p0:.0f}% ограничена расчётом ({a_}% ± 20)"
                cd["вероятность"] = round(p1); cd["ожидание_%"] = round(100 * ev(p1 / 100, cd, mm), 2)
                if cd["ожидание_%"] <= 0 and not demo:
                    cd["правило"] = f"ожидаемый результат после комиссий {cd['ожидание_%']:+}% — не в плюсе"; cd["решение"] = "НЕ ВХОДИТЬ"
        if cd["решение"] in ("ЛОНГ", "ШОРТ"):
            try: png2 = picture(sp, png, {"entry": cd["вход"], "stop": cd["стоп"], "t1": cd["цель1"], "t2": cd["цель2"]})
            except Exception: png2 = png
            tg_photo(png2, caption(cd, demo)); B1.tg(council_text(cd))
        elif demo:
            tg_photo(png, f"ДЕМО по запросу · {sp['c'][:-5]} · {LIVE_NAME[sp['pair']]} · {TYPE_NAME[sp['type']]}: НЕ ВХОДИТЬ.\n"
                          f"{' '.join(cd['что_произошло'])[:400]}\nЗа: {cd['за'][:150]}\nПротив: {cd['против'][:150]}"); B1.tg(council_text(cd))
        K.log("решение", sp["c"], cd["решение"], cd.get("правило") or "", mdl)
        if sp.get("тень"): sp["тень"]["совет_решение"] = cd["решение"]; sp["тень"]["совет_вероятность"] = cd.get("вероятность")
        new.append(cd)
    if demo: st["force_done"] = force
    # 5) тревога: Корея в карточках (должно быть 0)
    x24 = [c for c in cards + new if c.get("v") == 2 and c["t"] > now - 86400 and c.get("решение") in ("ЛОНГ", "ШОРТ")]
    kr = [c for c in x24 if any(str(n).lower().startswith(B1.KR) for n, *_ in c.get("голоса") or [])]
    if x24 and len(kr) * 2 > len(x24): B1.tg(f"⚠️ Эксперт: больше половины карточек за сутки связаны с Кореей ({len(kr)} из {len(x24)}) — ошибка модуля, разбираюсь.")
    if B1.LIMIT: st["пауза_до"] = now + 3600; K.log("лимит подписки — пауза 1 ч")
    # 6) запись вперёд раз в час (минуты :40–:59 Мск), по монетам лаборатории; бесплатно, на GitHub
    tn = int(time.time()); ht = time.gmtime(tn + 3 * 3600); hk = time.strftime("%Y-%m-%d %H", ht)
    if ht.tm_min >= 40 and st.get("запись_час") != hk and tn - now < 900:
        try:
            meta = FEED.meta_step(FEED.load_meta(tn), coins[:101], tn)
            snap = FEED.snapshot(coins[:101], tn, meta, B1.bot); FEED.save(snap, out)
            json.dump(meta, open(os.path.join(out, "meta.json"), "w"), ensure_ascii=False)
            R_ = snap["_рынок"]; st["запись_час"] = hk
            st["запись_вперёд"] = {"час": hk, "монет": R_.get("монет"), "со_стаканом": R_.get("со_стаканом"), "с_DEX": R_.get("с_DEX"),
                                   "новостей": R_.get("новостей_за_час"), "секунд": R_.get("секунд"),
                                   "источники_не_отвечают": [k for k, v in (R_.get("источники") or {}).items() if v < 0],
                                   "источники": R_.get("источники"),
                                   "секторов_готово": len(meta.get("категории_t") or {}), "пулов_DEX": len(meta.get("пул") or {})}
            K.log("запись вперёд:", st["запись_вперёд"])
        except Exception as e:
            K.log("запись вперёд:", str(e)[:120])
    try:                                                            # (30.12) сторож: ИИ молчит — тревога в Telegram, а не тихие «промахи»
        w = st.setdefault("ии", {})
        if not w.get("ответ"):                                       # первый запуск сторожа: когда ИИ отвечал последний раз — из записанного
            w["ответ"] = int(max([float(z.get("t") or 0) for z in led.get("разборы") or [] if z.get("модель")] + [float(c.get("t") or 0) for c in cards if c.get("модель")] + [0]))
        msg = LAB.ai_watch(w, now, B1.AI["ok"], B1.claude_on())
        if msg: B1.tg(msg); K.log(msg[:120])
    except Exception as e: K.log("сторож ИИ:", str(e)[:120])
    cards = (cards + new)[-2000:]
    st["последний_запуск"] = now; st["диагностика"] = B1.DIAG[-12:]
    st["веса_источников"] = {n: own_weight(st, n)[0] for n in MKT_SRC}
    st["тени_итог"] = shadow_text(sh)
    try: json.dump(BL.page(cards, sh, st, shadow_text), open(os.path.join(out, "page.json"), "w"), ensure_ascii=False, default=float)
    except Exception as e: K.log("page:", str(e)[:80])
    st["реестр_счёт"] = LAB.registry_score(led.get("реестр") or {})[:30]; st["слепые_счёт"] = LAB.blind_stats(led.get("слепые") or [])
    json.dump({"t": now, "cards": cards, "тени": sh[-6000:], "разборы": (led.get("разборы") or [])[-30:], "реестр": led.get("реестр") or {},
               "слепые": (led.get("слепые") or [])[-200:], "state": st,
               "счёт": track(cards), "журнал": K.LOG[-120:]},
              open(os.path.join(out, "cards.json"), "w"), ensure_ascii=False, indent=1, default=float)
    K.log("готово:", len(new), "решений")
