"""КОМПАС-ИСТОРИЯ (18.12, задача владельца): в живой копилке ядра голос «компас» — n 379, t +17,8, а в реестре он «провален».

Разбор кода (до расчёта): t в ядре уже считается по дням (кластеры — сутки), повторов одной монеты нет (пауза 24 ч на монету ×
голос). Но голоса пишутся только с 14.12 — это ≤ 4 дней, а при 3–4 кластерах формула t сильно занижает разброс: t 17,8 на 4 днях
ничего не доказывает. Кроме того, сам голос: перекос = 0,5·(движок вверх − вниз) − 0,5·(климатология вверх − вниз), а движок
вычитает средний дрейф — значит, голос компаса в основном «ПРОТИВ частоты ходов монеты за прошлые 30 дней» (разворот месяца).
Поэтому проверяю на истории (≈ год, сотни дней), без ожидания 10 живых дней.

ПРЕДРЕГИСТРАЦИЯ:
  100 самых торгуемых перпов Gate, часовые свечи (история Gate ~1 год). Каждый день в 00:00 UTC для каждой монеты с ≥ 720 часами —
  тот же расчёт, что у компаса на сервере: xscen (код с сервера, main/xscen.py), последние 720 ч, ewma-масштаб, 200 путей
  (на сервере 1000 — меньше путей = больше шума, это против нас), полоса 2%, климатология по тем же 720 ч, смесь 50/50.
  Голос — знак перекоса при |перекос| ≥ 0,02 (как в xcore). Вход — открытие 01:00 UTC, выход через 24 ч. Мера — ход в сторону
  голоса сверх средней монеты того же окна; итог — после 0,4%. t — по дням (одно число на день: среднее голосов дня), 70/30.
  Проверка 1 (К1): голос компаса. Проверка 2 (К2, разбор): только климатологическая часть (−знак(клим. вверх − вниз)), чтобы
  увидеть, разворот ли это. В общий счёт журнала — 2. Порог «доказано» — общий; «кандидат в короткий список» — на поиске t ≥ 2,
  итог > 0 и на закрытых мера > 0 (смотрится один раз).
"""
import json, os, time, math, zlib, importlib.util, collections
import numpy as np
import requests
import mapkit as K

XSCEN_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/main/xscen.py"
NCOIN, NPATH, BAND, COST = 100, 200, 0.02, 0.004

def load_xscen():
    d = "/tmp/xscen_mod"; os.makedirs(d, exist_ok=True)
    src = requests.get(XSCEN_URL, timeout=30).text
    open(os.path.join(d, "xscen.py"), "w").write(src)
    spec = importlib.util.spec_from_file_location("xscen", os.path.join(d, "xscen.py")); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m

def clim(cl, H, band):
    w = [cl[k + H] / cl[k] - 1 for k in range(0, len(cl) - H)]
    if not w: return None
    return sum(x > band for x in w) / len(w), sum(x < -band for x in w) / len(w)

def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time()
    X = load_xscen()
    now = int(time.time()) // 86400 * 86400
    tk = K.get(f"{K.GATE}/futures/usdt/tickers") or []
    coins = [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0)) if x["contract"].endswith("_USDT")][:NCOIN]
    C = {}; ARR = {}
    for c in coins:
        d = K.fut_candles(c, "1h", now - 420 * 86400, now)
        if len(d) > 2000:
            C[c] = d; ks = sorted(d)
            ARR[c] = (np.array(ks, dtype=np.int64), [d[k][0] for k in ks], [d[k][1] for k in ks], [d[k][2] for k in ks], [d[k][3] for k in ks])
    K.log("монет:", len(C), f"{time.time() - t0:.0f} с")
    days = sorted({t // 86400 * 86400 for d in C.values() for t in d})
    rows1, rows2 = [], []; agree = [0, 0]
    for D in days:
        if D + 25 * 3600 > now: continue
        e, x = D + 3600, D + 25 * 3600
        rets = {}; votes = []
        for c, d in C.items():
            if e not in d or x not in d: continue
            rets[c] = d[x][0] / d[e][0] - 1
            ts_, O_, H_, L_, C_ = ARR[c]
            i1 = int(np.searchsorted(ts_, D)); i0 = int(np.searchsorted(ts_, D - 720 * 3600))
            if i1 - i0 < 600: continue
            o, hh, ll, cl = O_[i0:i1], H_[i0:i1], L_[i0:i1], C_[i0:i1]
            B = X.demean(X.bars(o, hh, ll, cl))
            if len(B) < 600: continue
            sc = X.vol_scale(B)
            sim = X.simulate(B, NPATH, 24, sc, 0.0, {"L": (0.05, 0.03, 1), "S": (0.05, 0.03, -1)}, seed=zlib.crc32(f"{c}|{D // 3600}|24".encode()))
            if sim is None: continue
            s = X.summarize(sim[0], BAND); cm = clim(cl, 24, BAND)
            if not cm: continue
            asym = 0.5 * (s["up"] - s["down"]) - 0.5 * (cm[0] - cm[1])
            ac = -0.5 * (cm[0] - cm[1])
            votes.append((c, 1 if asym > 0 else -1 if asym < 0 else 0, abs(asym) >= 0.02, 1 if ac > 0 else -1 if ac < 0 else 0, abs(ac) >= 0.02))
        if len(rets) < 20: continue
        mk = float(np.mean(list(rets.values())))
        for c, v1, ok1, v2, ok2 in votes:
            if c not in rets: continue
            if ok1 and v1: rows1.append((e, v1 * (rets[c] - mk), v1 * rets[c] - COST))
            if ok2 and v2: rows2.append((e, v2 * (rets[c] - mk), v2 * rets[c] - COST))
            if ok1 and ok2 and v1 and v2: agree[0] += v1 == v2; agree[1] += 1
    allt = sorted(r[0] for r in rows1 + rows2)
    if not allt:
        json.dump({"ошибка": "нет голосов", "журнал": K.LOG}, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False); return
    cut = allt[0] + K.CUT * (allt[-1] - allt[0])
    def dayrows(rows):
        g = collections.defaultdict(list)
        for t, a, b in rows: g[t].append((a, b))
        return [(t, float(np.mean([v[0] for v in g[t]])), float(np.mean([v[1] for v in g[t]]))) for t in sorted(g)]
    res = {}
    for tid, rows in (("К1_компас", rows1), ("К2_только_климатология", rows2)):
        se, cl = K.split(dayrows(rows), cut)
        s = K.summ(se, period=86400); c = K.summ(cl, period=86400)
        cand = bool(s and s["t"] >= 2 and s["мера_%"] > 0 and s["итог_%"] > 0)
        res[tid] = {"голосов": len(rows), "поиск_по_дням": s, "закрытые_по_дням": c if cand else None,
                    "кандидат": bool(cand and c and c["мера_%"] > 0),
                    "заметка": "закрытые показаны, только если на поиске t ≥ 2 и итог > 0"}
    out_ = {"t": int(time.time()), "монет": len(C), "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)), "проверки": res,
            "совпадение_знака_компаса_и_климатологии_%": round(100 * agree[0] / agree[1], 1) if agree[1] else None,
            "в_общий_счёт_журнала": 2, "секунд": round(time.time() - t0), "журнал": K.LOG[-100:]}
    json.dump(out_, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False, indent=1, default=float)
    K.log("компас на истории:", json.dumps(res, ensure_ascii=False)[:600])

if __name__ == "__main__":
    main("out/cmp")
