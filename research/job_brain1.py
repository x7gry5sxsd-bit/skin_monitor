"""(АРХИВ v1, 19.12: помощники для job_brain v2) МОЗГ (xbrain на GitHub, 18.12, задача владельца): думающий эксперт по графикам всех монет Gate — бумага и сигналы.

Каждые 30 минут (.github/workflows/brain.yml в main, код — ветка res):
  1. Снимок: 150 самых торгуемых перпов USDT Gate; отбор монет, где «что-то происходит» (объём к обычному, сжатие хода, открытый
     интерес за 4 ч, ликвидации, сдвиг толпы, фандинг) — как job_snap. Монеты с открытой карточкой и сигналом за 12 ч — пропуск.
  2. Claude Sonnet (подписка владельца, секрет CLAUDE_CODE_OAUTH_TOKEN; бесплатный ИИ GitHub закрыт 30.07.2026) одним запросом
     смотрит кандидатов — 3 по рынку + до 2 по нашей системе: есть ли идея и насколько сильная.
  3. Claude Opus (запасной — Sonnet) думает над лучшей идеей силой ≥ 50, не чаще 24 раз в сутки: читает график как
     действия людей и выдаёт карточку ЛОНГ / ШОРТ / ПРОПУСК: вход, цель, стоп, срок, вероятность, 3 причины, тип ситуации.
     Перед решением видит свой счёт и последние ошибки.
  4. Карточка — в Telegram (секреты GitHub TG_BOT_TOKEN, TG_CHAT_ID), всё — в research-results/brain/cards.json.
  5. Проверка: по 5-мин свечам Gate — что раньше: цель или стоп (в одной свече — считаю стоп), иначе закрытие в срок.
     Итог «если бы входили по каждому»: $100 на сигнал, после 0,1% комиссии. Раз в день (после 09:00 Мск) — одна строка в Telegram.
  6. Подстройка: тип ситуации с ≥ 10 закрытыми и попаданием < 35% — присылается только при вероятности ≥ 70% (остальное — тихо, на
     бумагу); хороший тип — как обычно. Ничего не торгуется.
"""
import json, os, re, time, math, collections, subprocess, tempfile
import numpy as np
import requests
import mapkit as K
import job_snap as SN

LEDGER_URL = "https://raw.githubusercontent.com/x7gry5sxsd-bit/skin_monitor/research-results/brain/cards.json"
INF = "https://models.github.ai/inference/chat/completions"
CAT = "https://models.github.ai/catalog/models"
DEEP_PREF = ["anthropic/claude-opus", "anthropic/claude-sonnet", "anthropic/claude", "openai/gpt-5", "openai/o3", "openai/o4-mini",
             "openai/gpt-4.1", "xai/grok-3", "openai/gpt-4o", "meta/llama-4-maverick"]
BANNED = ("deepseek",)                                     # решение владельца 18.12: DeepSeek не брать никогда
SCREEN_PREF = ["openai/gpt-4.1-mini", "openai/gpt-4o-mini", "openai/gpt-5-mini", "meta/llama-3.3-70b-instruct", "mistral-ai/mistral-small"]
SETUPS = ["ловушка_покупателей", "ловушка_продавцов", "выжимание_шортов", "выжимание_лонгов", "раздача", "накопление",
          "пробой_после_сжатия", "отскок_после_паники", "продолжение_тренда", "другое"]
NOTIONAL, FEE = 100.0, 0.001
LOG = K.LOG

def tok(): return os.environ.get("GITHUB_TOKEN", "")
def HDR(): return {"Authorization": f"Bearer {tok()}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                   "Content-Type": "application/json", "Accept-Encoding": "identity"}
DIAG = []                                                  # (18.12) что ответил сервер, если ответ не разобран — в cards.json → state.диагностика

def diag(where, r):
    try:
        b = r.content or b""
        DIAG.append({"где": where, "код": r.status_code, "тип": r.headers.get("content-type", ""), "сжатие": r.headers.get("content-encoding", ""), "адрес": str(r.url)[:120],
                     "переходы": [h.status_code for h in r.history], "куда": str(r.headers.get("location", ""))[:120],
                     "длина": len(b), "начало": b[:200].decode("utf-8", "replace")})
    except Exception as e:
        DIAG.append({"где": where, "ошибка": str(e)[:80]})

# ───────────── наша система (бот skin_monitor на Render, ключ только для чтения) ─────────────
BOT = "https://skin-monitor.onrender.com"
SYSD = {}                                                  # /core и /core/votes — один раз за запуск

def bot(path, **p):
    rt = os.environ.get("BOT_READ_TOKEN", "").strip()
    if not rt: return None
    try:
        r = requests.get(BOT + path, params={**p, "t": rt}, timeout=60)
        return r.json() if r.status_code == 200 else None
    except Exception as e:
        K.log("бот", path, str(e)[:60]); return None

KNOW = """ЧТО МЫ УЖЕ ЗНАЕМ (наши проверки до 19.12.2026; строгий порог — с поправкой на ~990 проверок). Это справка, не основа:
основа — твоё чтение графика и всех данных вместе.
- Доказано на истории одно: токены из раздач Binance (HODLer, Launchpool, Megadrop) в первые 14 дней падают сильнее BTC
  (худший случай −96% — без стопа опасно). Относится только к монетам, где такая раздача реально была.
- Кандидаты (не доказано): премия Coinbase → BTC на 1–4 ч; базис Deribit.
- ПРОВАЛЕНО (не используй как довод): «у дна недели → вверх / у вершины → вниз», моментум и разворот по дням, портфели,
  календарь, связь с Nasdaq/DXY, соцсети. Ядро бота в целом не лучше случайного. Паника и фандинг как голоса ошибались.
- Корейские модули работают отдельно; монеты с корейской активностью этому эксперту не дают."""

REGD = {}
def walk(x, sym, out):
    if isinstance(x, dict):
        if any(isinstance(v, str) and v.upper() in (sym, sym + "_USDT") for v in x.values()):
            out.append(x); return
        for v in x.values(): walk(v, sym, out)
    elif isinstance(x, list):
        for v in x: walk(v, sym, out)

def reg_mentions(sym):
    """Упоминания монеты в реестре и модулях бота: события, раздачи, корейские сделки, делистинги, короткий список."""
    if not REGD:
        for pth in ("/reg", "/upbit", "/bdl", "/kwallet"): REGD[pth] = bot(pth)
        try:
            rt = os.environ.get("BOT_READ_TOKEN", "").strip()
            h = requests.get(BOT + "/map", params={"t": rt}, timeout=60).text if rt else ""
            REGD["/map"] = re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", "\n", h))
        except Exception:
            REGD["/map"] = ""
    out = []
    for pth in ("/reg", "/upbit", "/bdl", "/kwallet"):
        hits = []; walk(REGD.get(pth), sym, hits)
        out += [f"{pth}: {json.dumps(x, ensure_ascii=False, default=str)[:300]}" for x in hits[-4:]]
    for ln in (REGD.get("/map") or "").splitlines():
        if re.search(rf"\b{re.escape(sym)}\b", ln) and len(out) < 14: out.append("/map: " + ln.strip()[:200])
    return out

MKT = {}
def market_block():
    """BTC — фон всего рынка (один раз за запуск)."""
    if "txt" not in MKT:
        try:
            h4 = SN.candles("BTC_USDT", "4h", 18); h1 = SN.candles("BTC_USDT", "1h", 24)
            MKT["txt"] = f"РЫНОК В ЦЕЛОМ — BTC (перп Gate):\n[4 часа]\n{rows(h4, 18)}\n[1 час]\n{rows(h1, 24)}"
        except Exception:
            MKT["txt"] = "РЫНОК В ЦЕЛОМ: нет данных BTC"
    return MKT["txt"]

KR = ("корея", "kr_")
CORE_C = {}
def core_coin(sym):
    if sym not in CORE_C: CORE_C[sym] = bot("/core/coin", c=sym) or {}
    return CORE_C[sym]

def korean(c):
    """Есть ли у монеты корейский голос в ядре бота — такие монеты эксперт не берёт (владелец 19.12)."""
    return any(str(v.get("code", "")).lower().startswith(KR) for v in (core_coin(c[:-5]).get("голоса") or []))

def sys_load():
    SYSD["core"] = bot("/core") or {}; SYSD["votes"] = bot("/core/votes") or {}
    K.log("наша система:", "есть" if SYSD["core"] else "нет данных (секрет BOT_READ_TOKEN или бот спит)")

def sys_picks(skip, n=2):
    """Монеты, где наша система видит сильный перевес с хотя бы одним проверенным голосом."""
    core = SYSD.get("core") or {}
    xs = [f for f in (core.get("лонг") or []) + (core.get("шорт") or []) if isinstance(f, dict) and f.get("coin")
          and any(v.get("st") == "проверено" and v.get("dir") == (1 if f.get("оценка", 0) > 0 else -1) for v in f.get("голоса") or [])]
    xs.sort(key=lambda f: -abs(f.get("оценка") or 0))
    return [f"{f['coin']}_USDT" for f in xs if f"{f['coin']}_USDT" not in skip][:n]

def vstat(code):
    a = ((SYSD.get("votes") or {}).get("голоса") or {}).get(code) or {}
    s = a.get("24ч")
    if not s: return "живая проверка: данных мало"
    return (f"живая проверка за 24 ч: голосов {s.get('n')}, дней {s.get('дней')}, ход сверх рынка {s.get('сверх_рынка_%')}%, "
            f"t по дням {s.get('t_по_дням')}")

def sys_block(c):
    sym = c[:-5]
    core = core_coin(sym); psy = bot("/psy/coin", c=sym) or {}; cmp_ = bot("/compass/coin", c=sym) or {}
    if not (core or psy or cmp_): return "ЧТО ВИДИТ НАША СИСТЕМА: данных нет (бот недоступен)."
    out = ["ЧТО ВИДИТ НАША СИСТЕМА (бот skin_monitor, много слоёв: листинги/делистинги, новости, психология толпы, фандинг, "
           "компас и др.). У каждого голоса — его живая проверка. Заметно доверять можно только слою с t по дням ≥ 2 при ≥ 10 днях "
           "(и это ещё не доказательство); остальное — слабый довод; отрицательный ход сверх рынка — слой ошибается, читай наоборот."]
    pp = ((SYSD.get("core") or {}).get("бумага") or {})
    if pp.get("ядро") or pp.get("контроль"):
        out.append(f"Ядро в целом на бумаге: сделка {(pp.get('ядро') or {}).get('ср_%')}% против случайного контроля {(pp.get('контроль') or {}).get('ср_%')}% "
                   f"({(pp.get('ядро') or {}).get('n')} сделок).")
    if core.get("голоса") is not None:
        out.append(f"Ядро по монете: сторона {core.get('сторона')}, оценка {core.get('оценка')}, коридор 24 ч, %: {core.get('коридор_24ч_%')}")
        for v in core["голоса"]:
            if str(v.get("code", "")).lower().startswith(KR): continue
            out.append(f"- {v.get('code')}: за {'лонг' if (v.get('dir') or 0) > 0 else 'шорт'}, сила {v.get('s')}, {v.get('st')} — {v.get('why')} | {vstat(v.get('code'))}")
        if not core["голоса"]: out.append("- голосов нет")
    else:
        out.append(f"Ядро: {core.get('нет_прогноза') or 'нет данных'}")
    if psy.get("психология") or psy.get("гипотезы_за_сутки"):
        out.append(f"Психология толпы (не доказана): {json.dumps(psy.get('психология'), ensure_ascii=False)[:500]}; "
                   f"гипотезы за сутки: {json.dumps(psy.get('гипотезы_за_сутки'), ensure_ascii=False)[:400]}")
    if cmp_.get("decision") is not None or len(cmp_) > 3:
        out.append(f"Компас (не доказан, мало живых дней): {json.dumps({k: v for k, v in cmp_.items() if k != 'coin'}, ensure_ascii=False)[:600]}")
    reg = (SYSD.get("votes") or {}).get("режим")
    if reg: out.append(f"Режим рынка по системе: {reg}")
    try: mm = reg_mentions(sym)
    except Exception as e: mm = []; K.log("реестр:", str(e)[:60])
    out.append("Монета в реестре, сделках и событиях бота: " + ("\n  " + "\n  ".join(mm) if mm else "не упоминается"))
    return "\n".join(out) + "\n\n" + KNOW

def body_json(r):
    """JSON ответа; понимает и потоковый ответ (строки data: …)."""
    try: return r.json()
    except Exception: pass
    txt = (r.content or b"").decode("utf-8", "replace").strip()
    if txt.startswith("data:"):
        parts = []
        for ln in txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:") or ln.endswith("[DONE]"): continue
            try:
                d = (json.loads(ln[5:].strip()).get("choices") or [{}])[0]
                parts.append((d.get("delta") or d.get("message") or {}).get("content") or "")
            except Exception: pass
        return {"choices": [{"message": {"content": "".join(parts)}}]}
    return None

def content_of(j):
    try: c = j["choices"][0]["message"].get("content")
    except Exception: return None
    if isinstance(c, list): c = "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
    return c or None

# ───────────── ИИ GitHub ─────────────
def catalog():
    try:
        r = requests.get(CAT, headers=HDR(), timeout=30)
        d = body_json(r) if r.status_code == 200 else None
        if not isinstance(d, list):
            diag("каталог", r); d = []
        return [{"id": x.get("id"), "tier": x.get("rate_limit_tier"), "publisher": x.get("publisher")} for x in d if isinstance(x, dict)]
    except Exception as e:
        K.log("каталог моделей недоступен:", str(e)[:80]); return []

def order(cat, pref):
    """Модели каталога в порядке предпочтения; для сильной — без mini/nano, если они не названы явно."""
    ids = [m["id"] for m in cat if m.get("id")]
    out = []
    for p in pref:
        for i in sorted(ids):
            il = i.lower()
            if not il.startswith(p) or i in out or any(b in il for b in BANNED): continue
            if ("mini" in il or "nano" in il) and "mini" not in p: continue
            out.append(i)
    return out or pref

CL_SCREEN, CL_DEEP = ["sonnet", "opus"], ["opus", "sonnet"]      # владелец 18.12: Sonnet смотрит, Opus решает
DEEP_MAX_DAY, SCREEN_MIN = 24, 50                    # владелец 19.12: порог для Opus 60 → 50
AI = {"ok": 0}                                             # (30.12) когда ИИ последний раз ответил по делу — для тревоги «ИИ молчит»
LIMIT = {}                                                 # отметка «упёрлись в лимит подписки» за этот запуск

def claude_on(): return bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "").strip())

def ask_claude(models, system, user, effort=None):
    """→ (ответ, модель) или (None, ошибки). Claude Code в режиме -p, без инструментов, в пустой папке."""
    errs = []
    for m in models:
        try:
            cmd = ["claude", "-p", "--model", m, "--output-format", "json", "--max-turns", "1", "--system-prompt", system]
            if effort: cmd += ["--effort", effort]
            p = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=900, cwd=tempfile.mkdtemp())
            if effort and p.returncode != 0 and "effort" in (p.stderr or "").lower():      # старая версия без --effort
                p = subprocess.run(cmd[:-2], input=user, capture_output=True, text=True, timeout=900, cwd=tempfile.mkdtemp())
        except Exception as e:
            errs.append(f"{m}: {str(e)[:100]}"); continue
        out = (p.stdout or "").strip(); j = None
        try: j = json.loads(out)
        except Exception:
            i = out.rfind("\n{")
            try: j = json.loads(out[i + 1:] if i >= 0 else out)
            except Exception: j = None
        if not isinstance(j, dict):
            DIAG.append({"где": f"claude {m}", "код": p.returncode, "вывод": out[:300], "ошибки": (p.stderr or "")[:300]})
            errs.append(f"{m}: нет ответа (код {p.returncode})"); continue
        res = j.get("result")
        if j.get("is_error") or not isinstance(res, str) or not res.strip():
            why = str(res or j.get("subtype") or "")[:200]
            if "limit" in why.lower(): LIMIT["да"] = why
            DIAG.append({"где": f"claude {m}", "ошибка": why, "вид": j.get("subtype")})
            errs.append(f"{m}: {why[:100]}"); continue
        used = list((j.get("modelUsage") or {}).keys()); AI["ok"] = int(time.time())
        return res, (used[0] if used else f"claude-{m}")
    return None, errs

EFFORT_SCREEN, EFFORT_DEEP = "high", "high"               # владелец 18.12: начать с high (max — позже, если нужно)
def ask(models, system, user, max_out=900):
    if claude_on(): return ask_claude(models, system, user, EFFORT_DEEP if max_out >= 1200 else EFFORT_SCREEN)
    return None, ["ИИ не подключён (нет секрета CLAUDE_CODE_OAUTH_TOKEN)"]

def ask_github(models, system, user, max_out=900):
    """→ (ответ, модель) или (None, ошибки). Модели по порядку; 429/403/недоступна — следующая."""
    errs = []
    for m in models:
        for variant in (0, 1):
            body = {"model": m, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if variant == 0: body.update({"max_tokens": max_out, "temperature": 0.3})
            else: body.update({"max_completion_tokens": max_out * 4})
            try:
                r = requests.post(INF, json=body, timeout=180, headers=HDR())
            except Exception as e:
                errs.append(f"{m}: {str(e)[:60]}"); break
            if r.status_code == 200:
                c = content_of(body_json(r))
                if c: return c, m
                if len(DIAG) < 12: diag(f"ответ {m}", r)
                errs.append(f"{m}: пустой ответ"); break
            t = r.text[:200]
            if r.status_code == 400 and variant == 0 and ("max_tokens" in t or "temperature" in t):
                continue
            errs.append(f"{m}: HTTP {r.status_code} {t[:80]}"); break
    return None, errs

def jparse_list(s):
    if not s: return []
    s = re.sub(r"<think>.*?</think>", "", s, flags=re.S)
    j = s.rfind("]")
    for i in [k for k, ch in enumerate(s) if ch == "["][:50]:
        if i >= j: break
        try:
            v = json.loads(s[i:j + 1])
            if isinstance(v, list) and any(isinstance(x, dict) for x in v): return [x for x in v if isinstance(x, dict)]
        except Exception: pass
    v = jparse(s)
    if isinstance(v, dict):
        for x in v.values():                               # {"монеты": [...]} и подобное
            if isinstance(x, list) and x and isinstance(x[0], dict): return [y for y in x if isinstance(y, dict)]
        return [v]
    return []

def jparse(s):
    if not s: return None
    s = re.sub(r"<think>.*?</think>", "", s, flags=re.S)
    for m in reversed(list(re.finditer(r"\{.*\}", s, flags=re.S))):
        try: return json.loads(m.group(0))
        except Exception: pass
    i, j = s.find("{"), s.rfind("}")
    if i >= 0 and j > i:
        try: return json.loads(s[i:j + 1])
        except Exception: return None
    return None

# ───────────── данные монеты (компактно, < 8000 токенов) ─────────────
def fmt(x):
    if x == 0: return "0"
    d = max(0, 5 - int(math.floor(math.log10(abs(x)))) - 1)
    return f"{x:.{min(d, 10)}f}"

def rows(cs, n):
    out = []
    for t, o, h, l, c, v in cs[-n:]:
        out.append(f"{time.strftime('%d.%m %H:%M', time.gmtime(t + 3 * 3600))} {fmt(o)} {fmt(h)} {fmt(l)} {fmt(c)} {v / 1e3:.0f}к$")
    return "\n".join(out)

def coin_pack(c):
    d = {"1д": SN.candles(c, "1d", 30), "4ч": SN.candles(c, "4h", 42), "1ч": SN.candles(c, "1h", 48), "15м": SN.candles(c, "15m", 32),
         "5м": SN.candles(c, "5m", 36)}
    st = SN.stats(c, "1h", 24)
    ob = K.get(f"{K.GATE}/futures/usdt/order_book", {"contract": c, "limit": 20}) or {}
    ct = K.get(f"{K.GATE}/futures/usdt/contracts/{c}") or {}
    mult = float(ct.get("quanto_multiplier") or 1)
    fu = K.get(f"{K.GATE}/futures/usdt/funding_rate", {"contract": c, "limit": 9}) or []
    def f(x):
        try: return float(x)
        except Exception: return float("nan")
    crowd = []
    for s in st:
        crowd.append(f"{time.strftime('%d.%m %H:%M', time.gmtime(int(s.get('time', 0)) + 3 * 3600))} лонги_счета {f(s.get('lsr_account')):.2f} "
                     f"крупные {f(s.get('top_lsr_size')):.2f} тейкеры {f(s.get('lsr_taker')):.2f} ОИ {f(s.get('open_interest_usd')) / 1e6:.2f}М$ "
                     f"ликв_лонг {f(s.get('long_liq_usd')) / 1e3:.0f}к$ ликв_шорт {f(s.get('short_liq_usd')) / 1e3:.0f}к$")
    bids = sum(f(x.get("p")) * f(x.get("s")) * mult for x in (ob.get("bids") or [])[:20])
    asks = sum(f(x.get("p")) * f(x.get("s")) * mult for x in (ob.get("asks") or [])[:20])
    last = d["5м"][-1][4] if d["5м"] else None
    fus = ", ".join(f"{f(x.get('r')) * 100:.3f}" for x in fu if isinstance(x, dict))
    bb = (ob.get("bids") or [{}])[0].get("p") if ob.get("bids") else "?"; aa = (ob.get("asks") or [{}])[0].get("p") if ob.get("asks") else "?"
    txt = (f"МОНЕТА {c[:-5]} (перп Gate). Цена сейчас {fmt(last) if last else '?'}. Время МСК.\n"
           f"Свечи (время открытия, o h l c, оборот):\n[1 день]\n{rows(d['1д'], 30)}\n[4 часа]\n{rows(d['4ч'], 42)}\n[1 час]\n{rows(d['1ч'], 48)}\n"
           f"[15 минут]\n{rows(d['15м'], 32)}\n[5 минут]\n{rows(d['5м'], 36)}\n"
           f"Толпа по часам (лонги_счета = лонгов/шортов по числу счетов; крупные = то же у крупных по объёму; тейкеры = покупки/продажи "
           f"по рынку; ОИ — открытый интерес):\n" + "\n".join(crowd) + "\n"
           f"Фандинг (за 8 ч, %): {fus}\n"
           f"Стакан, 20 уровней: покупки {bids / 1e3:.0f}к$, продажи {asks / 1e3:.0f}к$; лучшие цены {bb} / {aa}")
    sb = market_block() + "\n\n" + sys_block(c)
    SYSD.setdefault("примеры", {})[c] = sb[-3000:]                # для проверки: что эксперт получил от нашей системы
    txt = txt[:max(8000, 40000 - len(sb))] + "\n\n" + sb
    short = (f"=== {c[:-5]} · цена {fmt(last) if last else '?'}\n[4 часа]\n{rows(d['4ч'], 12)}\n[1 час]\n{rows(d['1ч'], 24)}\n"
             f"[15 минут]\n{rows(d['15м'], 12)}\nТолпа (последние 6 ч):\n" + "\n".join(crowd[-6:]) +
             f"\nФандинг, %: {fus}\n" + "\n".join(x for x in sb.split("\n\nЧТО МЫ УЖЕ ЗНАЕМ")[0].splitlines()
                                                 if x.startswith(("Ядро по монете", "- ", "  /", "Монета в реестре")))[:2200])
    return txt, last, d, short

SYSTEM = """Ты — лучший в мире трейдер криптофьючерсов и психолог толпы. График для тебя — не индикаторы, а следы решений живых людей
и тех, кого рынок ВЫНУДИТ действовать. Твоя задача — найти, кто сейчас окажется неправ и будет вынужден купить или продать, и встать
на другую сторону. Если такого перевеса нет — ПРОПУСК: пропуск лучше плохой сделки.

Как читать данные:
- Рынок в целом — BTC за 3 дня и сутки: монета редко идёт против сильного движения рынка.
- Свечи: время открытия (Мск), открытие, максимум, минимум, закрытие, оборот в $. Дни и 4 часа — контекст, час — картина,
  15 и 5 минут — точка входа.
- Толпа по часам: «лонги_счета» — во сколько раз счетов в лонге больше, чем в шорте (>1 — толпа в лонгах); «крупные» — то же у
  крупных по объёму (расхождение с толпой важно); «тейкеры» — покупки/продажи по рынку (>1 — давят покупатели); «ОИ» — открытый
  интерес (растёт с ценой — новые деньги; цена растёт, а ОИ падает — закрываются шорты); ликвидации лонгов и шортов в $.
- Фандинг за 8 ч: плюс — лонги платят шортам, минус — наоборот; сильный — кто-то держит дорогую позицию и может её сбросить.
- Стакан: деньги на покупку и продажу в 20 ближайших уровнях — тонкий стакан = резкие движения и проскальзывание.
- «Что мы уже знаем»: итоги наших проверок — доказанное, рабочее вживую и проваленное. Доказанное — сильный довод,
  проваленное не используй.
- «Что видит наша система»: голоса бота по слоям (листинги, новости, психология, фандинг, компас и др.) с живой проверкой
  каждого. Почти все слои ещё НЕ доказаны: это слабые доводы. Слой с отрицательной проверкой ошибается — читай наоборот.
  График и толпа важнее.

Перед решением ответь себе по порядку:
1. Контекст: куда идёт рынок монеты по дням и 4 часам, где цена в диапазоне недели и месяца, где крупные уровни
   (экстремумы, места большого оборота).
2. Кто в позиции: толпа и крупные — вместе или против; кто давит по рынку; новые деньги заходят или позиции закрываются.
3. Кто вынужден: где стопы и ликвидации толпы (за свежими экстремумами и уровнями, где она набирала позицию), кто платит фандинг,
   были ли каскады ликвидаций и в какую сторону.
4. Ловушки: вынос экстремума с возвратом, объём без продолжения, рост без новых денег, падение на закрытии лонгов.
5. Что толпа сделает дальше и где цена найдёт ликвидность.
6. Риск: стоп — за уровнем, где идея становится неверной (не произвольный процент); цель — у ближайшей ликвидности.
   Цель/стоп не хуже 1,2. Комиссия 0,1% за круг. Движение уже прошло или стакан слишком тонкий — ПРОПУСК.
7. Вероятность — честная и откалиброванная: сколько раз из 100 в такой ситуации цель будет раньше стопа.
8. Свои прошлые ошибки (они даны ниже) — не повторяй.

ГЛАВНОЕ: ты эксперт, а не пересказчик. Решение строится на ТВОЁМ чтении графика, толпы и рынка в целом (BTC). Справка нашей
системы и наши итоги — лишь один из входов: используй их, только если график это подтверждает, и не повторяй голоса системы как
причины. Раздачи и прочие события относятся только к тем монетам, где они реально есть в данных; если идея держится
только на справке, а график её не подтверждает — ПРОПУСК.

Ответ: ТОЛЬКО JSON, по-русски, простыми словами. Три причины, каждая до 120 знаков: 1) что делают люди; 2) кто будет вынужден
действовать и почему; 3) главный риск — где ты можешь быть неправ."""

def deep_prompt(pack, last, record, mistakes):
    return (f"{pack}\n\nТвой счёт: {record}\nТвои последние ошибки на похожих ситуациях (учти, не повторяй):\n{mistakes or 'пока нет'}\n\n"
            f"Реши по этой монете. Ответ — JSON: {{\"решение\": \"ЛОНГ\"|\"ШОРТ\"|\"ПРОПУСК\", \"тип\": один из {SETUPS}, "
            f"\"таймфрейм\": \"5м\"|\"15м\"|\"1ч\"|\"4ч\", \"вход\": число (цена сейчас {fmt(last)} или лимит рядом), \"цель\": число, "
            f"\"стоп\": число, \"срок_ч\": целое 2–72, \"вероятность\": целое 1–99, \"почему\": [3 строки]}}")

SCREEN_SYS = """Ты — опытный трейдер криптофьючерсов и психолог толпы. Быстро, но вдумчиво оцени каждую монету: есть ли сильная
идея на часы вперёд — место, где толпа окажется неправа и будет вынуждена купить или продать.
Данные: свечи (время Мск, открытие, максимум, минимум, закрытие, оборот), толпа по часам (лонги_счета > 1 — толпа в лонгах;
крупные — то же у крупных; тейкеры > 1 — давят покупатели; ОИ — открытый интерес; ликвидации), фандинг. Строки «- …» — голоса нашей
системы: почти все не доказаны, это слабые доводы; «Монета в реестре…» — события и сделки бота по монете; «Что мы уже знаем» —
итоги наших проверок: доказанное — сильный довод, проваленное не используй. График и толпа важнее недоказанного.
Оценивай сам, как эксперт: справка системы — только подтверждение, не основание. Учитывай рынок в целом (BTC).
Сила 0–100: 80+ — ясная асимметрия, понятно, кто вынужден, и где ставить стоп; 60–79 — хорошая идея; ниже 60 — мутно или движение
уже прошло. Не завышай: сильных идей мало. Ответ только JSON.
"""
def screen_prompt(pack):
    return (f"{KNOW}\n\n{market_block()}\n\n{pack}\n\nОтвет JSON — список по каждой монете: [{{\"монета\": \"ТИКЕР\", \"идея\": \"лонг\"|\"шорт\"|\"нет\", "
            f"\"сила\": 0–100, \"почему\": \"одна строка\"}}]")

# ───────────── проверка карточек ─────────────
def resolve(cd, now):
    """Карточка → итог по 5-мин свечам Gate. Вход по рынку (|вход/цена−1| ≤ 0,3%) или лимит (исполнение — в первые 2 ч)."""
    t0, H = cd["t"], cd["срок_ч"]; c = cd["монета"]; side = 1 if cd["решение"] == "ЛОНГ" else -1
    end = t0 + H * 3600
    cs = K.fut_candles(c, "5m", t0, min(now, end) + 300)
    ks = sorted(k for k in cs if k >= t0 - 300)
    if not ks: return None
    entry = cd["вход"]; filled = cd.get("рынок", True); i0 = 0
    if not filled:
        for i, k in enumerate(ks):
            if k > t0 + 7200: break
            if cs[k][2] <= entry <= cs[k][1]: filled, i0 = True, i; break
        if not filled:
            return {"итог": "не исполнилась", "р": 0.0} if now >= t0 + 7200 else None
    for k in ks[i0:]:
        o, h, l, cl, v = cs[k]
        hit_stop = (l <= cd["стоп"]) if side > 0 else (h >= cd["стоп"])
        hit_tp = (h >= cd["цель"]) if side > 0 else (l <= cd["цель"])
        if hit_stop: return {"итог": "стоп", "р": side * (cd["стоп"] / entry - 1) - FEE, "когда": k}
        if hit_tp: return {"итог": "цель", "р": side * (cd["цель"] / entry - 1) - FEE, "когда": k}
    if now >= end:
        return {"итог": "срок", "р": side * (cs[ks[-1]][3] / entry - 1) - FEE, "когда": ks[-1]}
    return None

def record_text(cards):
    done = [x for x in cards if x.get("исход") and x["исход"]["итог"] != "не исполнилась"]
    if not done: return "пока нет закрытых сигналов"
    win = sum(x["исход"]["итог"] == "цель" for x in done)
    by = collections.defaultdict(list)
    for x in done: by[x.get("тип", "другое")].append(x["исход"]["итог"] == "цель")
    tp = "; ".join(f"{k} {sum(v)}/{len(v)}" for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))[:6])
    pnl = sum(NOTIONAL * x["исход"]["р"] for x in done)
    return f"закрыто {len(done)}, цель раньше стопа {win} ({100 * win / len(done):.0f}%), итог по $100 на сигнал {pnl:+.0f}$; по типам: {tp}"

def mistakes_text(cards, tp, side):
    bad = [x for x in cards if x.get("исход") and x["исход"]["итог"] == "стоп"]
    sim = [x for x in bad if x.get("тип") == tp or x.get("решение") == side][-5:]
    return "\n".join(f"- {x['монета'][:-5]} {x['решение']} ({x.get('тип')}): думал «{'; '.join(x.get('почему', [])[:2])}» → стоп "
                     f"{100 * x['исход']['р']:+.1f}%" for x in sim)

def setup_gate(cards, tp, prob):
    d = [x for x in cards if x.get("тип") == tp and x.get("исход") and x["исход"]["итог"] in ("цель", "стоп", "срок")]
    if len(d) >= 10 and sum(x["исход"]["итог"] == "цель" for x in d) / len(d) < 0.35:
        return prob >= 70, f"тип «{tp}» пока плохо сбывается ({sum(x['исход']['итог'] == 'цель' for x in d)}/{len(d)})"
    return True, None

def valid(card, last):
    try:
        side = card["решение"]
        if side == "ПРОПУСК": return True
        e, tp, sl = float(card["вход"]), float(card["цель"]), float(card["стоп"])
        if side == "ЛОНГ" and not (sl < e < tp): return False
        if side == "ШОРТ" and not (tp < e < sl): return False
        if abs(e / last - 1) > 0.015: return False
        if abs(tp / e - 1) / max(abs(sl / e - 1), 1e-9) < 1.0: return False
        H = int(card["срок_ч"]); P = int(card["вероятность"])
        return 2 <= H <= 72 and 1 <= P <= 99 and len(card.get("почему") or []) >= 1
    except Exception:
        return False

# ───────────── Telegram ─────────────
def tg(text):
    t = os.environ.get("TG_BOT_TOKEN", "").strip(); ch = os.environ.get("TG_CHAT_ID", "").strip()
    if t.startswith("bot"): t = t[3:]
    if not t or not ch:
        K.log("Telegram: нет секретов TG_BOT_TOKEN / TG_CHAT_ID — карточка только в журнале"); return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{t}/sendMessage", json={"chat_id": ch, "text": text, "disable_web_page_preview": True}, timeout=20)
        if r.status_code != 200:                           # описание ошибки Telegram, без токена
            try: K.log("Telegram: HTTP", r.status_code, str(r.json().get("description"))[:100])
            except Exception: K.log("Telegram: HTTP", r.status_code)
        else: K.log("Telegram: отправлено")
        return r.status_code == 200
    except Exception as e:
        K.log("Telegram:", str(e)[:80]); return False

def card_text(cd, score):
    side = cd["решение"]; e = cd["вход"]
    arrow = "🟢 ЛОНГ" if side == "ЛОНГ" else "🔴 ШОРТ"
    pct = lambda x: f"{100 * (x / e - 1):+.1f}%"
    return (f"{arrow} {cd['монета'][:-5]} · {cd.get('таймфрейм', '1ч')}\n"
            f"Вход {fmt(e)} → цель {fmt(cd['цель'])} ({pct(cd['цель'])}) · стоп {fmt(cd['стоп'])} ({pct(cd['стоп'])}) · срок {cd['срок_ч']} ч\n"
            f"Цель раньше стопа: {cd['вероятность']}% (оценка эксперта)\n" + "\n".join(f"• {x}" for x in (cd.get("почему") or [])[:3]) +
            f"\nСчёт эксперта: {score}\nМодель: {cd.get('модель')} · только бумага")

# ───────────── главный цикл одного запуска ─────────────
def main(out):
    os.makedirs(out, exist_ok=True); t0 = time.time(); now = int(time.time())
    try:
        L = requests.get(LEDGER_URL, timeout=20).json()
    except Exception:
        L = {}
    cards = L.get("cards") or []; st = L.get("state") or {}
    # 1) проверка открытых
    for cd in cards:
        if cd.get("исход") or cd["решение"] == "ПРОПУСК": continue
        try:
            res = resolve(cd, now)
            if res: cd["исход"] = res
        except Exception as e:
            K.log("проверка", cd.get("монета"), str(e)[:60])
    # 2) строка за сутки — после 09:00 Мск, раз в день
    day = time.strftime("%Y-%m-%d", time.gmtime(now + 3 * 3600))
    if time.gmtime(now + 3 * 3600).tm_hour >= 9 and st.get("day_sent") != day:
        y = [x for x in cards if x.get("исход") and now - x["исход"].get("когда", now) <= 86400 and x["исход"]["итог"] != "не исполнилась"]
        sig = [x for x in cards if x["решение"] != "ПРОПУСК" and now - x["t"] <= 86400]
        pnl = sum(NOTIONAL * x["исход"]["р"] for x in y)
        tg(f"🧠 Эксперт за сутки: сигналов {len(sig)}, закрыто {len(y)}, цель раньше стопа {sum(x['исход']['итог'] == 'цель' for x in y)}, "
           f"итог {pnl:+.0f}$ по $100 на сигнал. Всего: {record_text(cards)}")
        st["day_sent"] = day
    # 3) отбор монет
    tk = [x for x in (K.get(f"{K.GATE}/futures/usdt/tickers") or []) if x.get("contract", "").endswith("_USDT")]
    tk = sorted(tk, key=lambda x: -float(x.get("volume_24h_quote") or 0))[:SN.N_LIQ]
    busy = {cd["монета"] for cd in cards if (not cd.get("исход") and cd["решение"] != "ПРОПУСК") or now - cd["t"] < 12 * 3600}
    rows_ = []
    for x in tk:
        c = x["contract"]
        if c in busy: continue
        try:
            h = SN.candles(c, "1h", 168); s_ = SN.stats(c, "1h", 48)
            if len(h) < 100 or len(s_) < 24: continue
            v = np.array([r[5] for r in h], float); cl = np.array([r[4] for r in h]); hi = np.array([r[2] for r in h]); lo = np.array([r[3] for r in h])
            tr = (hi - lo) / cl; base = np.array([v[i:i + 4].sum() for i in range(0, len(v) - 8, 4)])
            oi = [float(q.get("open_interest_usd") or 0) for q in s_]; liq = [float(q.get("long_liq_usd") or 0) + float(q.get("short_liq_usd") or 0) for q in s_]
            lsr = [float(q.get("lsr_account") or 0) for q in s_]
            rows_.append({"c": c, "vr": v[-4:].sum() / base.mean() if base.mean() > 0 else np.nan, "comp": tr[-12:].mean() / tr.mean() if tr.mean() > 0 else np.nan,
                          "oi4": oi[-1] / oi[-5] - 1 if oi[-5] > 0 else np.nan, "lq4": sum(liq[-4:]) / (np.mean(liq) * 4) if np.mean(liq) > 0 else np.nan,
                          "dlsr": lsr[-1] - lsr[-13], "fund": float(x.get("funding_rate") or 0)})
        except Exception:
            pass
    for r in rows_:
        r["оценка"] = (abs(SN.z(r["vr"], [q["vr"] for q in rows_])) + abs(SN.z(r["oi4"], [q["oi4"] for q in rows_])) + max(0, SN.z(r["lq4"], [q["lq4"] for q in rows_]))
                       + abs(SN.z(r["dlsr"], [q["dlsr"] for q in rows_])) + max(0, -SN.z(r["comp"], [q["comp"] for q in rows_])) + abs(SN.z(r["fund"], [q["fund"] for q in rows_])))
    rows_.sort(key=lambda r: -r["оценка"])
    top = [r["c"] for r in rows_[:3]]
    K.log("отбор:", [(r["c"], round(r["оценка"], 1)) for r in rows_[:6]], f"{time.time() - t0:.0f} с")
    sys_load()
    live = {x["contract"] for x in tk}
    src = {c: "рынок" for c in top}
    for c in sys_picks(busy | set(top), 6):
        if c in live and len([x for x in top if src.get(x) == "наша система"]) < 2 and not korean(c):
            top.append(c); src[c] = "наша система"
    kr = [c for c in top if korean(c)]
    if kr: K.log("Корея — не беру (отдельные модули):", kr)
    top = [c for c in top if c not in kr]
    if len(top) < 3:
        for r in rows_[3:12]:
            if len(top) >= 3: break
            if r["c"] not in top and r["c"] not in busy and not korean(r["c"]): top.append(r["c"]); src[r["c"]] = "рынок"
    K.log("к эксперту:", [(c, src[c]) for c in top])
    # 4) модели: Claude через подписку владельца
    deep_m, screen_m = CL_DEEP, CL_SCREEN
    day_k = time.strftime("%Y-%m-%d", time.gmtime(now + 3 * 3600))
    if (st.get("глубоких") or {}).get("день") != day_k: st["глубоких"] = {"день": day_k, "n": 0}
    pause = float(st.get("пауза_до") or 0)
    # 5) быстрый взгляд — один запрос на всех кандидатов
    packs, ideas, shorts = {}, [], []
    for c in top:
        try:
            pk, last, _, sh = coin_pack(c); packs[c] = (pk, last); shorts.append(sh)
        except Exception as e:
            K.log("данные", c, str(e)[:80])
    if now < pause:
        K.log("пауза ИИ до", time.strftime("%d.%m %H:%M", time.gmtime(pause + 3 * 3600)), "Мск — лимит подписки")
    elif shorts:
        ans, mdl = ask(screen_m, SCREEN_SYS, screen_prompt("\n\n".join(shorts)))
        js = jparse_list(ans) if ans else []
        if ans and not js: DIAG.append({"где": "взгляд: ответ не разобран", "ответ": ans[:1500]})
        by = {c[:-5].upper(): c for c in packs}
        for j in js:
            c = by.get(str(j.get("монета", "")).upper().replace("_USDT", ""))
            if c and str(j.get("идея", "нет")).lower() in ("лонг", "шорт"):
                try: ideas.append((int(float(j.get("сила") or 0)), c, j))
                except Exception: pass
        K.log("взгляд", mdl if ans else mdl, [(j.get("монета"), j.get("идея"), j.get("сила")) for j in js])
    ideas.sort(key=lambda x: -x[0])
    # 6) глубокое решение по лучшей идее
    new = None
    if ideas and ideas[0][0] < SCREEN_MIN:
        K.log("сильной идеи нет: лучшая", ideas[0][1], ideas[0][0])
    if ideas and ideas[0][0] >= SCREEN_MIN and st["глубоких"]["n"] >= DEEP_MAX_DAY:
        K.log("глубоких решений сегодня уже", st["глубоких"]["n"], "— жду завтра")
    if ideas and ideas[0][0] >= SCREEN_MIN and st["глубоких"]["n"] < DEEP_MAX_DAY and not LIMIT:
        st["глубоких"]["n"] += 1
        _, c, j = ideas[0]; pk, last = packs[c]
        side_guess = "ЛОНГ" if str(j.get("идея")).lower() == "лонг" else "ШОРТ"
        ans, mdl = ask(deep_m, SYSTEM, deep_prompt(pk, last, record_text(cards), mistakes_text(cards, None, side_guess)), 1200)
        cd = jparse(ans) if ans else None
        if not ans: K.log("глубокая модель недоступна:", mdl)
        if cd and valid(cd, last):
            cd = {"t": now, "монета": c, "решение": cd["решение"], "тип": cd.get("тип", "другое"), "таймфрейм": cd.get("таймфрейм", "1ч"),
                  "вход": float(cd.get("вход") or last), "цель": float(cd.get("цель") or 0), "стоп": float(cd.get("стоп") or 0),
                  "срок_ч": int(cd.get("срок_ч") or 24), "вероятность": int(cd.get("вероятность") or 50), "почему": (cd.get("почему") or [])[:3],
                  "модель": mdl, "цена_при_решении": last, "взгляд": j, "отбор": src.get(c, "рынок")}
            if cd["решение"] != "ПРОПУСК":
                cd["рынок"] = abs(cd["вход"] / last - 1) <= 0.003
                if cd["рынок"]: cd["вход"] = last
                ok, why = setup_gate(cards, cd["тип"], cd["вероятность"])
                cd["отправлено"] = bool(ok and tg(card_text(cd, record_text(cards))))
                if not ok: cd["тихо"] = why
            new = cd; cards.append(cd)
        elif cd:
            K.log("карточка отброшена (не прошла проверку уровней):", json.dumps(cd, ensure_ascii=False)[:200])
    if LIMIT: st["пауза_до"] = now + 3600; K.log("лимит подписки:", LIMIT["да"][:120], "— пауза 1 ч")
    st["последний_запуск"] = now; st["модели"] = {"глубокая": deep_m[:3], "быстрая": screen_m[:3]}
    st["диагностика"] = DIAG[-12:]; st["наша_система"] = SYSD.get("примеры") or {}
    json.dump({"t": now, "cards": cards[-2000:], "state": st, "счёт": record_text(cards), "последняя": new, "журнал": LOG[-80:]},
              open(os.path.join(out, "cards.json"), "w"), ensure_ascii=False, default=float)
    K.log("готово:", (new or {}).get("монета"), (new or {}).get("решение"), f"{time.time() - t0:.0f} с")

if __name__ == "__main__":
    main("out/brain")
