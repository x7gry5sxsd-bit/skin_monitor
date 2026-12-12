"""Запуск исследований на серверах GitHub (ветка research). Результаты — research/out/ → ветка research-results.
Какие задания запускать — research/JOBS.txt (по одному имени на строку, файл research/job_<имя>.py с функцией main(out))."""
import importlib, json, os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE); os.makedirs(OUT, exist_ok=True)
jobs = [x.strip() for x in open(os.path.join(HERE, "JOBS.txt")).read().split() if x.strip() and not x.startswith("#")]
log = {}
for j in jobs:
    t = time.time()
    try:
        importlib.import_module(f"job_{j}").main(os.path.join(OUT, j))
        log[j] = {"ok": True, "sec": round(time.time() - t)}
    except Exception:
        log[j] = {"ok": False, "sec": round(time.time() - t), "error": traceback.format_exc()[-3000:]}
    print(j, log[j])
json.dump({"t": int(time.time()), "jobs": log}, open(os.path.join(OUT, "run_log.json"), "w"), ensure_ascii=False, indent=1)
