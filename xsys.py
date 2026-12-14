# xsys.py — 🩺 ДИАГНОСТИКА ПЕРЕЗАПУСКОВ И РЕСУРСОВ (12.12). Ничего не торгует, ничего не меняет в других модулях.
#   Зачем: сервер перезапускается, а причина не видна. При каждом старте модуль записывает, ПОЧЕМУ прошлый процесс
#   закончился, по фактам, а не догадкам:
#     · получен SIGTERM и коммит новый            → деплой;
#     · получен SIGTERM, коммит тот же            → перезапуск платформой (ручной рестарт, перенос, сбой проверки здоровья);
#     · SIGTERM не было, память у предела          → вероятно нехватка памяти (жёсткое убийство, OOM);
#     · SIGTERM не было, память в норме            → падение без сигнала (всплеск памяти между замерами / интерпретатор);
#   Пульс раз в минуту: память процесса (VmRSS) и контейнера (cgroup), потоки, сборщик мусора; раз в 30 мин — размер
#   состояния модулей (L/ST/P/CACHE), чтобы видеть, кто растёт. Ловит необработанные исключения в потоках
#   (поток модуля, умерший молча, = модуль перестал работать). Хранение — paper_xarb id='sys_v1'.
#   Страница (?t=STATS_TOKEN или READ_TOKEN): /sys. XSYS_ON=0 — выключить; XSYS_MEM_MB — лимит памяти тарифа (512).
import os, sys, time, json, gc, signal, threading, logging, traceback, ctypes, statistics
from flask import jsonify, request
import psycopg2
import mm_scanner as mm
import xpaper

def env(k, d=""):
    return os.getenv(k, d).strip()

VERSION = "xsys v1.1 · 14.12"
ON = env("XSYS_ON", "1") == "1"
LIMIT_MB = float(env("XSYS_MEM_MB", "512"))
COMMIT = (env("RENDER_GIT_COMMIT") or "?")[:10]
T0 = time.time()
log = logging.getLogger("xsys")
L = {"boots": [], "rss": [], "texc": [], "sizes": {}, "beat": None, "term": None}
LOCK = threading.RLock()

def rss_mb():
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    return None

def cgroup_mb():
    for p in ("/sys/fs/cgroup/memory.current", "/sys/fs/cgroup/memory/memory.usage_in_bytes"):
        try:
            with open(p) as f:
                return round(int(f.read().strip()) / 2 ** 20, 1)
        except (OSError, ValueError):
            continue
    return None

def classify(prev_beat, term, commit, limit_mb=LIMIT_MB):
    """Причина конца прошлого процесса по последнему пульсу и записи SIGTERM."""
    if not prev_beat:
        return "первый запуск с диагностикой"
    if term and term.get("t", 0) >= prev_beat.get("t", 0) - 120:
        if term.get("commit") != commit and commit != "?":
            return "деплой (новый коммит)"
        return "перезапуск платформой (SIGTERM без нового коммита)"
    peak = max(x for x in (prev_beat.get("rss"), prev_beat.get("rss_max10"), prev_beat.get("cg")) if x is not None) \
        if any(prev_beat.get(k) is not None for k in ("rss", "rss_max10", "cg")) else None
    if peak is not None and peak >= 0.85 * limit_mb:
        return f"вероятно нехватка памяти (без SIGTERM, перед концом {peak:.0f} из {limit_mb:.0f} МБ)"
    if prev_beat.get("commit") not in (None, "?", commit) and commit != "?":
        return "новый коммит, но SIGTERM не записан (деплой с жёсткой остановкой?)"
    return "падение без сигнала при нормальной памяти (всплеск между замерами, ошибка интерпретатора или платформа)"

def _db_quick(js):
    """Запись при остановке: короткий таймаут, чтобы уложиться в отведённые платформой секунды."""
    conn = psycopg2.connect(mm.DB_URL, connect_timeout=5)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("INSERT INTO paper_xarb(id, js) VALUES ('sys_v1', %s) ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js", (js,))
    finally:
        conn.close()

def save(quick=False):
    with LOCK:
        js = json.dumps(L, ensure_ascii=False, default=str)
    (_db_quick(js) if quick else xpaper.q("""INSERT INTO paper_xarb(id, js) VALUES ('sys_v1', %s)
                                               ON CONFLICT (id) DO UPDATE SET js = EXCLUDED.js""", (js,)))

def on_term(sig, frame):
    try:
        with LOCK:
            L["term"] = {"t": int(time.time()), "commit": COMMIT, "rss": rss_mb(), "up_s": int(time.time() - T0)}
        save(quick=True)
    except Exception:
        pass
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGTERM)

def on_thread_exc(a):
    try:
        with LOCK:
            L["texc"] = (L["texc"] + [{"t": int(time.time()), "поток": getattr(a.thread, "name", "?"),
                                       "ошибка": f"{a.exc_type.__name__}: {str(a.exc_value)[:200]}",
                                       "где": "".join(traceback.format_tb(a.exc_traceback)[-2:])[-400:]}])[-100:]
    except Exception:
        pass
    _orig_hook(a)

_orig_hook = threading.excepthook

def deep_size(o, limit=300000):
    """Приближённый размер объекта (байты) с обходом вложенных контейнеров; не дольше limit объектов."""
    seen = set(); stack = [o]; total = 0; n = 0
    while stack and n < limit:
        x = stack.pop(); i = id(x)
        if i in seen: continue
        seen.add(i); n += 1
        try:
            total += sys.getsizeof(x)
        except TypeError:
            continue
        if isinstance(x, dict):
            stack.extend(x.keys()); stack.extend(x.values())
        elif isinstance(x, (list, tuple, set, frozenset)):
            stack.extend(x)
    return total

def sizes():
    out = {}
    for name, m in list(sys.modules.items()):
        if not (name.startswith("x") or name in ("mm_scanner", "tm_bot")) or m is None: continue
        for attr in ("L", "ST", "P", "CACHE", "PEND", "STATE", "H", "GP"):
            v = getattr(m, attr, None)
            if isinstance(v, (dict, list)):
                out[f"{name}.{attr}"] = round(deep_size(v) / 2 ** 20, 2)
    return dict(sorted(out.items(), key=lambda kv: -kv[1])[:25])

def boot():
    r = xpaper.q("SELECT js FROM paper_xarb WHERE id = 'sys_v1'", fetch=True)
    prev = json.loads(r[0][0]) if r else {}
    for k in ("boots", "rss", "texc", "sizes"):
        if k in prev: L[k] = prev[k]
    pb, term = prev.get("beat"), prev.get("term")
    L["boots"] = (L["boots"] + [{"t": int(T0), "commit": COMMIT, "причина_прошлого_конца": classify(pb, term, COMMIT),
                                 "прошлый_пульс": pb, "sigterm": term,
                                 "простой_с": int(T0 - pb["t"]) if pb else None}])[-60:]
    L["term"] = None; L["texc"] = [x for x in L["texc"] if T0 - x["t"] < 7 * 86400]

def beat():
    now = time.time(); r = rss_mb(); cg = cgroup_mb()
    with LOCK:
        L["rss"] = (L["rss"] + [[int(now), r, cg, threading.active_count()]])[-24 * 60:]          # сутки поминутно
        last10 = [x[1] for x in L["rss"][-10:] if x[1] is not None]
        L["beat"] = {"t": int(now), "rss": r, "cg": cg, "rss_max10": max(last10) if last10 else None,
                     "threads": threading.active_count(), "commit": COMMIT, "gc": gc.get_count()}

TRIM_MIN = int(env("XSYS_TRIM_MIN", "10"))

def trim(why="по расписанию"):
    """(14.12) Вернуть системе освобождённую память. Python держит у себя кучу после больших расчётов (компас, ядро,
    сохранения в базу) — из-за этого память росла за сутки с ~400 до ~490 МБ из 512 и сервер перезапускался.
    gc.collect() + malloc_trim(0) отдают пустые страницы обратно; ничего не удаляют из данных модулей."""
    before = rss_mb()
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    after = rss_mb()
    with LOCK:
        L["trim"] = ((L.get("trim") or []) + [[int(time.time()), before, after, why]])[-60:]
    return before, after

def loop():
    k = 0
    while True:
        try:
            beat()
            r = (L.get("beat") or {}).get("rss")
            if k % max(1, TRIM_MIN) == 2:
                trim()
            elif r and r >= 0.85 * LIMIT_MB:
                trim("память выше 85% лимита")
            if k % 30 == 5:
                s = sizes()
                with LOCK: L["sizes"] = {"t": int(time.time()), "МБ": s}
            if k % 5 == 0: save()
        except Exception:
            log.exception("xsys")
        k += 1
        time.sleep(60)

def ok():
    return mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN

@mm.app.route("/sys")
def sys_page():
    if not ok(): return "forbidden", 403
    with LOCK:
        rs = [x for x in L["rss"] if x[1] is not None]
        day = [x for x in rs if time.time() - x[0] < 86400]
        bt = L["boots"][-30:]
        kinds = {}
        for b in L["boots"]:
            if time.time() - b["t"] < 7 * 86400:
                k = b["причина_прошлого_конца"].split(" (")[0]; kinds[k] = kinds.get(k, 0) + 1
        return jsonify({"версия": VERSION, "коммит": COMMIT, "работает_мин": round((time.time() - T0) / 60, 1),
                        "память_МБ": {"сейчас": rss_mb(), "контейнер": cgroup_mb(), "макс_сутки": max((x[1] for x in day), default=None),
                                      "лимит": LIMIT_MB},
                        "потоков": threading.active_count(), "перезапуски_за_7_дней_по_причинам": kinds,
                        "перезапуски": list(reversed(bt)), "упавшие_потоки": L["texc"][-20:],
                        "крупные_состояния_модулей_МБ": L.get("sizes"),
                        "возврат_памяти": {"раз_в_мин": TRIM_MIN, "последние": [[time.strftime("%d.%m %H:%M", time.gmtime(x[0] + 3 * 3600)), x[1], x[2], x[3]]
                                                                                for x in (L.get("trim") or [])[-10:]],
                                           "в_среднем_освобождено_МБ": round(statistics.mean([x[1] - x[2] for x in (L.get("trim") or []) if x[1] and x[2]]), 1)
                                           if any(x[1] and x[2] for x in (L.get("trim") or [])) else None},
                        "память_по_часам": [[time.strftime("%d.%m %H:%M", time.gmtime(x[0] + 3 * 3600)), x[1], x[2], x[3]]
                                            for x in day[::60]]})

if ON:
    try:
        boot(); save()
    except Exception:
        log.exception("xsys boot")
    try:
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGTERM, on_term)
        threading.excepthook = on_thread_exc
    except Exception:
        log.exception("xsys signal")
    threading.Thread(target=loop, daemon=True, name="xsys").start()
