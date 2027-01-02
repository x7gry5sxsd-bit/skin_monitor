# xsay.py — 🗣 ОДИН ФОРМАТ ДЛЯ ВСЕХ ПРОГНОЗОВ (31.12.2026). Служба, живые минуты и лучшие ситуации говорят одинаково: монета и сторона, срок, цена, чего жду, вероятность со счётом, почему, отмена, проверено или гипотеза.
#   Когда срок вышел, итог приходит ответом на то же сообщение. Сам ничего не решает и не торгует: только слова, отправка и свежая запись с GitHub.
import math, re, threading, time
import requests
import mm_scanner as mm

REPO = "x7gry5sxsd-bit/skin_monitor"
S = requests.Session(); S.headers["User-Agent"] = "skin_monitor"
REFS = {"t": 0, "b": ""}; LOCK = threading.Lock()
OK, HYP, WEAK = "🟢 Прошёл свой экзамен", "🟡 Гипотеза", "⚪️ Слабый"

def lt(t, f="%H:%M"): return time.strftime(f, time.gmtime(t + 3 * 3600))
def my(t, f="%H:%M"): return time.strftime(f, time.gmtime(t + 8 * 3600))                 # время владельца, UTC+8
def num(v):
    """Цена: пять значащих цифр, без степеней, с запятой."""
    if v is None: return "—"
    v = float(v)
    if not v: return "0"
    d = max(0, 4 - int(math.floor(math.log10(abs(v))))); t = f"{v:.{min(d, 12)}f}"; return (t.rstrip("0").rstrip(".") if "." in t else t).replace(".", ",").replace("-", "−")
def pc(v, d=1): return "—" if v is None else f"{v * 100:+.{d}f}%".replace(".", ",").replace("-", "−")
def span(m): return f"{m} минут" + ("а" if m == 1 else "") if m < 60 else "1 час" if m == 60 else f"{m // 60} часа" if m < 300 else "сутки"

def card(c, s, m, t, px, p, wait=None, such=None, why="", cancel=None, mark=HYP, note=None, act=None):
    """s: 1 вверх, −1 вниз, 0 — качнёт (или act: «утихнет»). t — когда записан, m — срок в минутах, such — (таких было, сбылось)."""
    end = t + m * 60; o = [f"{'🔺' if s > 0 else '🔻' if s < 0 else '🌙' if act else '🌊'} {c} {'вверх' if s > 0 else 'вниз' if s < 0 else act or 'качнёт'}, {span(m)} (до {lt(end, '%H:%M:%S' if m == 1 else '%H:%M' if m < 1440 else '%d.%m %H:%M')} Мск)", f"Цена сейчас: {num(px)}"]
    if wait: o.append(f"Жду: {wait}")
    o.append(f"Вероятность: {p * 100:.0f}%" + ("" if such is None else f" (таких было {such[0]}, сбылось {such[1]})" if such[0] else " (таких ещё не было)"))
    if why: o.append(f"Почему: {why}")
    o.append(f"Отменю: {cancel or 'не отменяю, сверю в срок'}")
    o.append(mark + (f". {note}" if note else "")); return "\n".join(o)

def result(ok, c, px, end, move, m, tail=""):
    """Ответ на сообщение, когда срок вышел."""
    if ok is None and end is not None: return f"⚪️ {c}: цена не сдвинулась, {num(px)} как и было. Ни промах, ни попадание, в счёт не идёт."
    if ok is None: return f"⚪️ {c}: не сверила, запись прервалась. В счёт не идёт."
    return f"{'✅ Сбылось' if ok else '❌ Промах'}. {c}: было {num(px)}, стало {num(end)}, ход {pc(move, 2)} за {span(m).replace('минута', 'минуту')}.{(' ' + tail) if tail else ''}"

def post(text, src, reply=None, quiet=False, bold=False):
    """Отправить и вернуть номер сообщения: на него потом придёт итог. Молчит, если модуль не в списке разрешённых."""
    if "*" not in mm.TG_ALLOW and src not in mm.TG_ALLOW: return None
    ok, mid, why = mm.tg_send(text[:3900], tries=2, reply=reply, quiet=quiet, **({"bold": len(text.split("\n")[0].encode("utf-16-le")) // 2} if bold else {})); return mid if ok else None

def edit(mid, text, src):
    """Дописать уже отправленное сообщение: новые входы в ту же монету не плодят новых сообщений."""
    if "*" not in mm.TG_ALLOW and src not in mm.TG_ALLOW: return False
    try: r = S.post(f"https://api.telegram.org/bot{mm.TG_TOKEN}/editMessageText", json={"chat_id": mm.TG_CHAT, "message_id": mid, "text": text[:3900], "disable_web_page_preview": True}, timeout=15); return r.status_code == 200 or "not modified" in r.text
    except requests.RequestException: return False

def sha(branch):
    """Номер последней записи ветки. Обычный адрес git, без ключа и без лимита в 60 запросов в час."""
    with LOCK:
        if time.time() - REFS["t"] > 5: r = S.get(f"https://github.com/{REPO}.git/info/refs", params={"service": "git-upload-pack"}, timeout=12); REFS.update(t=time.time(), b=r.text if r.status_code == 200 else "")
        m = re.search(r"([0-9a-f]{40}) refs/heads/" + re.escape(branch) + r"\n", REFS["b"]); return m.group(1) if m else None

def fresh(branch, path, seen=None):
    """Самая свежая запись. → (номер, данные); данные None, если новее той, что уже видели, нет."""
    try:
        h = sha(branch)
        if h and h == seen: return h, None
        for u in ([f"https://raw.githubusercontent.com/{REPO}/{h}/{path}"] if h else []) + [f"https://raw.githubusercontent.com/{REPO}/{branch}/{path}"]:
            r = S.get(u, timeout=15)
            if r.status_code == 200: d = r.json(); return h, d if isinstance(d, dict) and d.get("t") else None
    except Exception: pass
    return seen, None
