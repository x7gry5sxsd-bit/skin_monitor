"""Минута выплаты фандинга: прогноз до выплаты, сверка через минуту, бумажный шорт после. Публичные данные Gate, без ключей и сделок. Правила — PREREG.md."""
import asyncio, json, os, random, subprocess, time, requests
from concurrent.futures import ThreadPoolExecutor
SEC = int(os.environ.get("SEC", "19500")); RUN = os.environ.get("GITHUB_RUN_ID", "0") + "-" + os.environ.get("PART", "0"); BR = "claude/minute-run"; G = "https://api.gateio.ws/api/v4/futures/usdt"; S = requests.Session()
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=40, pool_maxsize=40)); EX = ThreadPoolExecutor(40); t_end = time.time() + SEC; NEW = []
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True).returncode
def book(c):
    try: d = S.get(f"{G}/order_book", params={"contract": c, "limit": 5}, timeout=4).json(); return float(d["bids"][0]["p"]), float(d["asks"][0]["p"]), float(d["current"]), sum(float(x["s"]) * float(x["p"]) for x in d["bids"])
    except Exception: return None
def push():
    os.makedirs("minute/live", exist_ok=True); f = f"minute/live/fund_{time.strftime('%Y-%m-%d', time.gmtime())}_{RUN}.jsonl"
    with open(f, "a") as h: h.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in NEW)
    NEW.clear(); sh("git config user.name research-bot; git config user.email research-bot@users.noreply.github.com; git add minute/live"); sh('git commit -qm "минута выплаты: живая запись"')
    for _ in range(6):
        if sh(f"git pull -q --rebase origin {BR} && git push -q origin HEAD:{BR}") == 0: return
        time.sleep(random.random() * 5 + 1)
while True:
    T = (int(time.time()) // 3600 + 1) * 3600
    if T - time.time() < 45: T += 3600
    if T + 330 > t_end: break
    time.sleep(max(0, T - 40 - time.time()))
    try: C = S.get(f"{G}/contracts", timeout=20).json()
    except Exception as e: print("нет списка", repr(e)[:100], flush=True); continue
    L = [(x["name"], float(x.get("funding_rate_indicative") or x.get("funding_rate") or 0), int(float(x.get("funding_interval") or 0)), float(x.get("quanto_multiplier") or 0)) for x in C if x["name"].endswith("_USDT") and not x.get("in_delisting") and abs(int(float(x.get("funding_next_apply") or 0)) - T) < 5]
    big = [x for x in L if abs(x[1]) >= .002]; ctl = [x for x in L if abs(x[1]) <= .0003]; random.shuffle(ctl); W = [(x, 1) for x in big[:25]] + [(x, 0) for x in ctl[:12]]; print(time.strftime("%H:%M:%S", time.gmtime()), "выплат", len(L), "крупных", len(big), flush=True)
    if not big: continue
    snap = {}
    for off in (-6, 1, 2, 5, 10, 30, 60, 300):
        time.sleep(max(0, T + off - time.time())); t0 = time.time(); snap[off] = list(EX.map(lambda w: book(w[0][0]), W))
        if off == -6:
            for (x, k), b in zip(W, snap[off]):
                if b: print("ПРОГНОЗ" if k else "контроль", time.strftime("%H:%M:%S", time.gmtime(time.time())), x[0][:-5], "через минуту после выплаты", "НИЖЕ" if x[1] < 0 else "ВЫШЕ", "ставка %+.3f%%" % (100 * x[1]), "цена %.8g" % ((b[0] + b[1]) / 2), flush=True)
    for j, (x, k) in enumerate(W):
        b = {o: snap[o][j] for o in snap}
        if not (b[-6] and b[60]): continue
        m = {o: (v[0] + v[1]) / 2 if v else None for o, v in b.items()}; s = -1 if x[1] < 0 else 1; y = m[60] / m[-6] - 1; r = {"t": T, "c": x[0][:-5], "вид": "выплата" if k else "контроль", "ставка": x[1], "интервал": x[2], "куда": "ниже" if s < 0 else "выше", "ход60": round(y, 6), "верно": int(y * s > 0), "путь": {o: round(v / m[-6] - 1, 6) if v else None for o, v in m.items()}, "спред": round(b[-6][1] / b[-6][0] - 1, 6), "покупателей_$": round(b[-6][3] * x[3])}
        for o in (1, 2, 5, 10):
            if b[o] and b[300]: r[f"бумага_{o}с"] = round(b[o][0] / b[300][1] - 1 - .001 if s < 0 else b[300][0] / b[o][1] - 1 - .001, 6)
        NEW.append(r)
        if k: print("СВЕРКА", r["c"], "%+.2f%%" % (100 * y), "верно" if r["верно"] else "ОШИБКА", "| ставка %+.2f%%" % (100 * x[1]), "| бумага через 5 с %s" % r.get("бумага_5с"), flush=True)
    push()
if NEW: push()
