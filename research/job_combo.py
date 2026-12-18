"""СОВОКУПНОСТЬ и РЕЖИМЫ (18.12, задача владельца: «порог не снижаем — меняем метод»).

Идея владельца: при 800+ проверках порог t ≈ 4 убивает умеренные настоящие эффекты, а слабые сигналы могут работать вместе
или только в своём режиме рынка. Метод — двухступенчатый: отбор только на поиске (первые 70% времени), подтверждение ОДИН раз
на закрытых 30%, поправка — на число того, что идёт на подтверждение. Закрытые данные этой панели ни для какого отбора не
использовались (у D01–D30 ни одна гипотеза не прошла поиск; из перебора закрытые смотрелись только у одной пары).

ПРЕДРЕГИСТРАЦИЯ (записано 18.12 03:50 Мск, до расчёта):
  Панель — как у поиска направления (job_dir): Gate, 120 самых торгуемых перпов, 180 дн, часы, та же статистика; граница 70/30.
  ПУЛ сигналов — всё, что считается на этой панели:
    • гипотезы D01–D30: результаты поиска из dir/registry.json (17.12); берутся с 1,5 ≤ |t| ≤ 3,9; знак — с поиска (у гипотез
      с минусом на поиске сторона переворачивается);
    • пары перебора «A за 24 ч → B сейчас» (400): поиск пересчитывается на этой панели теми же правилами; берутся с 1,5 ≤ |t| ≤ 3,9,
      знак — с поиска.
    Не входят (не считаются на одной панели — честно): события охоты и делистингов (редкие, свои окна), карта (недельные портфели,
    макро, Deribit, соцданные — отдельные проверки), признаки КУДА-1 (не сделки), ранние проверки журнала (другие данные/код).
  СОВОКУПНОСТЬ (без подгонки весов): каждое срабатывание сигнала k на монете (не чаще раза в 24 ч на монету и сигнал) даёт голос
    знак_k × сторона_k, голос живёт 24 ч. Оценка S = сумма живых голосов монеты (веса равные). Сделка: |S| ≥ 2 (согласны хотя бы два
    слабых сигнала сверх несогласных) → сторона = знак S, вход — открытие следующего часа, 24 ч, монета не чаще раза в 24 ч.
    Мера — ход сверх средней монеты часа; итог — после 0,4% и фандинга. Проверка — ОДИН раз на закрытых 30%. Если на закрытых
    < 20 сделок — объявленный заранее запасной порог |S| ≥ 1.
  РЕЖИМЫ (заданы заранее): по BTC — рост (ход за 30 дн > +10%), падение (< −10%), боковик (иначе); по индексу страха/жадности
    (alternative.me) — крайний страх (≤ 20) и норма (> 20). Для каждого сигнала пула и каждого режима на поиске: отбор, если в режиме
    ≥ 30 сделок, мера > 0 в сторону знака, t по дням ≥ 2,5, а во всех остальных сделках того же сигнала мера ≤ 0.
    Отобранные проверяются ОДИН раз на закрытых в том же режиме.
  ПОДТВЕРЖДЕНИЕ: семья = совокупность + все отобранные режимы (k штук); порог t = Φ⁻¹(1 − 0,025 / (1 + k)); нужно мера > 0,
    t по дням ≥ порога, итог > 0. Прошедшее — не «доказано», а «кандидат, подтверждён на закрытых»: дальше только бумага вперёд
    (короткий список), «доказано» — после проверки вперёд. В общий счёт журнала идут: 1 (совокупность) + число ячеек режимов.
"""
import json, math, os, time, collections, warnings
warnings.filterwarnings("ignore")
from statistics import NormalDist
import numpy as np
import requests
import job_crowd as JC
import job_dir as JD

DIR_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/dir/registry.json"
TLO, THI = 1.5, 3.9
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s[:300]); print(s, flush=True)

def fng_hist():
    try:
        d = requests.get("https://api.alternative.me/fng/", params={"limit": 0, "format": "json"}, timeout=30).json()["data"]
        return {int(x["timestamp"]) // 86400: int(x["value"]) for x in d}
    except Exception as e:
        log("индекс страха недоступен:", str(e)[:80]); return {}

def main(out):
    os.makedirs(out, exist_ok=True); t_start = time.time()
    reg = requests.get(DIR_URL, timeout=30).json()
    H0 = {h["id"]: h for h in reg.get("гипотезы") or []}
    now = int(time.time()) // 3600 * 3600; t_first = now - JD.DAYS * 86400; t0 = t_first - JD.WARM * 86400
    tk = JC.get("tickers")
    coins = ["BTC_USDT"] + [x["contract"] for x in sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))
                            if x["contract"].endswith("_USDT") and x["contract"] != "BTC_USDT"][:JD.NCOIN]
    D = {}
    for c in coins:
        try:
            cd = JC.fetch_candles(c, t0, now); stt = JC.fetch_stats(c, t0, now); fu = JC.fetch_funding(c, t0, now)
            if len(cd) < 24 * 60 or len(stt) < 24 * 30: continue
            al = JC.align_offset(cd, stt)
            if not al or al[1] > 0.003: continue
            A, F = JC.build(cd, stt, fu, t0, now, al[0])
            D[c] = (A, F, JD.features(A, F))
        except Exception as e:
            log("пропуск", c, str(e)[:80])
    log("монет:", len(D), f"{time.time() - t_start:.0f} с")
    if "BTC_USDT" not in D or len(D) < 30:
        json.dump({"ошибка": "мало данных", "журнал": LOG}, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False); return
    BA = D["BTC_USDT"][0]; BTC4 = D["BTC_USDT"][2]["r4"]
    cut = t_first + int(JD.DAYS * JD.CUT) * 86400
    def fwd(A, H):
        o = A["o"]; return JD.sh(o, -(H + 1)) / JD.sh(o, -1) - 1
    MK = {}
    for H in (4, 8, 24, 48, 72):
        M = np.vstack([fwd(A, H) for (A, F, X) in D.values()])
        MK[H] = np.nanmean(M, axis=0)
    # режимы по времени (общие для всех монет: та же сетка часов)
    with np.errstate(invalid="ignore", divide="ignore"):
        b30 = BA["c"] / JD.sh(BA["c"], 720) - 1
    FG = fng_hist()
    def regimes(i):
        out_ = []
        if np.isfinite(b30[i]): out_.append("рост" if b30[i] > 0.10 else "падение" if b30[i] < -0.10 else "боковик")
        v = FG.get(int(BA["t"][i]) // 86400)
        if v is not None: out_.append("крайний_страх" if v <= 20 else "норма")
        return out_
    # ── пул: гипотезы ──
    pool = []
    for k, h in sorted(H0.items()):
        s = h.get("поиск") or {}
        t_ = s.get("t")
        if t_ is not None and TLO <= abs(t_) <= THI:
            pool.append(("hyp", k, 1 if (s.get("сверх_рынка_%") or 0) > 0 else -1))
    log("гипотез в пуле:", [(p[1], p[2]) for p in pool])
    # ── пул: пары (поиск пересчитывается теми же правилами) ──
    q = {}
    for ev, (f, sgn) in JD.EVENTS.items():
        vals = np.concatenate([X[f][(A["t"] < cut) & (A["t"] >= t_first)] for c, (A, F, X) in D.items() if c != "BTC_USDT"])
        vals = vals[np.isfinite(vals)]
        q[ev] = float(np.percentile(vals, 90 if sgn > 0 else 10)) if len(vals) else np.nan
    EV = {}
    for c, (A, F, X) in D.items():
        if c == "BTC_USDT": continue
        E = {}
        for ev, (f, sgn) in JD.EVENTS.items():
            with np.errstate(invalid="ignore"): E[ev] = (X[f] >= q[ev]) if sgn > 0 else (X[f] <= q[ev])
        W = {ev: np.convolve(E[ev].astype(int), np.ones(24, int), "full")[:len(E[ev])] > 0 for ev in E}
        EV[c] = (E, W)
    pair_se = collections.defaultdict(list)
    for c, (E, W) in EV.items():
        A = D[c][0]; r = fwd(A, 24)
        for a in JD.EVENTS:
            Wa = JD.sh(W[a].astype(float), 1) > 0
            for b in JD.EVENTS:
                last = -10 ** 9
                for i in np.flatnonzero(Wa & E[b]):
                    if A["t"][i] < t_first or A["t"][i] >= cut or not np.isfinite(r[i]) or i - last < 24: continue
                    last = i; pair_se[(a, b)].append((int(A["t"][i]), r[i] - MK[24][i]))
    for (a, b), R in pair_se.items():
        if len(R) < 50: continue
        m = float(np.mean([x[1] for x in R])); sd = 1 if m > 0 else -1
        t_ = JD.tday([sd * x[1] for x in R], [x[0] for x in R])
        if TLO <= t_ <= THI: pool.append(("pair", f"{a}→{b}", sd))
    log("пул всего:", len(pool), "из них пар:", sum(1 for p in pool if p[0] == "pair"))
    # ── срабатывания каждого сигнала пула: (монета, индекс, голос) и сделки с его сроком ──
    fires = collections.defaultdict(list); trades = collections.defaultdict(list)
    for c, (A, F, X) in D.items():
        if c == "BTC_USDT": continue
        C = JD.catalog(A, F, X, BTC4); E, W = EV[c]
        for kind, key, sg in pool:
            if kind == "hyp":
                cond, side, H = C[key]
                sdarr = side if isinstance(side, np.ndarray) else np.full(len(A["t"]), side, float)
            else:
                a, b = key.split("→"); cond = (JD.sh(W[a].astype(float), 1) > 0) & E[b]; sdarr = np.ones(len(A["t"])); H = 24
            r = fwd(A, H); last = -10 ** 9
            for i in np.flatnonzero(np.nan_to_num(cond).astype(bool)):
                if A["t"][i] < t_first or not np.isfinite(sdarr[i]) or sdarr[i] == 0 or i - last < 24: continue
                last = i; v = int(sg * np.sign(sdarr[i]))
                fires[c].append((i, v, key))
                if np.isfinite(r[i]):
                    f = F["fund"][i] if np.isfinite(F["fund"][i]) else 0.0
                    trades[key].append((int(A["t"][i]), v * (r[i] - MK[H][i]), v * r[i] - JD.COST - v * f * H / 8, i))
    # ── совокупность ──
    def combo(thr):
        rows = []
        for c, (A, F, X) in D.items():
            if c == "BTC_USDT" or not fires[c]: continue
            S = np.zeros(len(A["t"]))
            for i, v, _ in fires[c]: S[i:i + 24] += v
            r = fwd(A, 24); last = -10 ** 9
            for i in np.flatnonzero(np.abs(S) >= thr):
                if A["t"][i] < t_first or not np.isfinite(r[i]) or i - last < 24: continue
                last = i; sd = 1 if S[i] > 0 else -1; f = F["fund"][i] if np.isfinite(F["fund"][i]) else 0.0
                rows.append((int(A["t"][i]), sd * (r[i] - MK[24][i]), sd * r[i] - JD.COST - sd * f * 3))
        rows.sort(); return [x for x in rows if x[0] < cut], [x for x in rows if x[0] >= cut]
    se2, cl2 = combo(2); thr_used = 2
    if len(cl2) < 20:
        se2, cl2 = combo(1); thr_used = 1
        log("закрытых при |S| ≥ 2 меньше 20 — запасной порог |S| ≥ 1 (объявлен заранее)")
    # ── режимы: отбор на поиске ──
    REG = ("рост", "падение", "боковик", "крайний_страх", "норма")
    picks, cells, explore = [], 0, []
    for kind, key, sg in pool:
        T = trades[key]
        se = [x for x in T if x[0] < cut]
        if not se: continue
        for rg in REG:
            cells += 1
            a_ = [x for x in se if rg in regimes(x[3])]; b_ = [x for x in se if rg not in regimes(x[3])]
            if len(a_) < 30: continue
            ta = JD.tday([x[1] for x in a_], [x[0] for x in a_]); ma = float(np.mean([x[1] for x in a_])); mb = float(np.mean([x[1] for x in b_])) if b_ else 0.0
            explore.append({"сигнал": key, "режим": rg, "n": len(a_), "сверх_%": round(100 * ma, 2), "t": ta, "в_остальных_сверх_%": round(100 * mb, 2)})
            if ma > 0 and ta >= 2.5 and mb <= 0:
                picks.append((key, rg))
    k = len(picks); tconf = round(NormalDist().inv_cdf(1 - 0.025 / (1 + k)), 2)
    log("ячеек режимов:", cells, "отобрано:", k, picks, "порог подтверждения t", tconf)
    def verdict(cl):
        s = JD.summ(cl)
        ok = bool(s and s["сверх_рынка_%"] > 0 and s["t"] >= tconf and s["сделка_%"] > 0)
        return s, ("✅ подтверждён на закрытых — кандидат в короткий список" if ok else "❌ не подтвердился на закрытых")
    cs, cv = verdict(cl2)
    res_combo = {"порог_голосов": thr_used, "поиск_для_сведения": JD.summ(se2), "закрытые": cs, "вердикт": cv}
    res_reg = []
    for key, rg in picks:
        cl = [x for x in trades[key] if x[0] >= cut and rg in regimes(x[3])]
        s, v = verdict([x[:3] for x in cl])
        res_reg.append({"сигнал": key, "режим": rg, "закрытые": s, "вердикт": v if s and s["n"] >= 10 else "⏳ на закрытых мало сделок в этом режиме"})
    # режимы на закрытых — сколько времени в каждом
    rg_share = collections.Counter(r for i in range(len(BA["t"])) if BA["t"][i] >= cut for r in regimes(i))
    out_ = {"t": int(time.time()), "граница": time.strftime("%d.%m.%Y", time.gmtime(cut)), "монет": len(D),
            "пул": [{"тип": p[0], "сигнал": p[1], "знак": p[2], "сделок_поиск": len([x for x in trades[p[1]] if x[0] < cut])} for p in pool],
            "совокупность": res_combo, "режимы": {"ячеек": cells, "отобрано": k, "порог_подтверждения_t": tconf, "итог": res_reg,
                                                "закрытые_часы_по_режимам": dict(rg_share), "разведка_лучшие": sorted(explore, key=lambda x: -x["t"])[:15]},
            "в_общий_счёт_журнала": 1 + cells, "индекс_страха_дней": len(FG), "секунд": round(time.time() - t_start), "журнал": LOG}
    json.dump(out_, open(os.path.join(out, "registry.json"), "w"), ensure_ascii=False, indent=1, default=float)
    log("совокупность:", res_combo["вердикт"], "режимы:", [(r["сигнал"], r["режим"], r["вердикт"][:20]) for r in res_reg])

if __name__ == "__main__":
    main("out/combo")
