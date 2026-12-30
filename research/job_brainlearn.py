"""УЧЁБА МОЗГА (19.12.2026, задача владельца «чтобы мозг учился и не зацикливался»). Помощники для job_brain.py v2.

Правила (записаны до работы):
  1. Разбор пропущенных движений — раз в сутки, первый круг после 08:30 Мск, окно — прошлые 24 ч:
     монеты эксперта (оборот ≥ $3 млн, до 101); сильное движение = наибольший рост (минимум → позже максимум) или падение
     (максимум → позже минимум) внутри окна за ≤ 24 ч, размер ≥ max(6%, 2,5 × обычный суточный ход монеты за прошлые ~8 дн).
     Берутся 8 сильнейших вверх и 8 вниз (по размеру в «обычных ходах»).
     «Видел» = тень/карточка эксперта по монете в ту же сторону за 4 ч до начала … 2 ч после начала; тогда — чем отсеяна.
     «Не видел» — признаки на момент начала (только прошлые данные): оборот 3 ч к суткам, сжатие диапазона 12 ч к 48 ч, близость
     к максимуму/минимуму 7 дн, BTC за 6 ч, доля хода в первый час (≥ 60% — похоже на новость, заранее не видно).
     Один запрос Opus в сутки: по каждому движению — можно ли было увидеть заранее (да / частично / нельзя), по какому признаку.
  2. Память случаев: перед решением — 8 ближайших исторических случаев (библиотека SMC, с монетой и датой) и до 5 своих теней
     с итогом (та же пара и сторона, ближайшие по признакам).
  3. Свод уроков — раз в 7 дней (с 26.12): только корзины теней с ≥ 30 итогами, у которых обе половины по времени одного знака
     и средний итог после издержек по модулю ≥ 0,10%. Opus пишет уроки ТОЛЬКО из этих цифр; уроки идут в подсказку совета.
  4. page.json — последние 60 решений совета (картинка, 7 экспертов, сценарии, решение, итог) + свод теней — для страницы /brain.
"""
import json, math, time, collections
import numpy as np
import mapkit as K
import job_snap as SN

def f(x):
    try: return float(x)
    except Exception: return float("nan")

# ───────────── 1. пропущенные движения ─────────────
def strong_moves(coins, now):
    out = []
    for c in coins:
        try: cs = [x for x in SN.candles(c, "1h", 220) if x[0] + 3600 <= now]
        except Exception: continue
        if len(cs) < 120: continue
        T = np.array([x[0] for x in cs]); H = np.array([x[2] for x in cs], float); L = np.array([x[3] for x in cs], float)
        C = np.array([x[4] for x in cs], float); V = np.array([x[5] if len(x) > 5 else 0 for x in cs], float)
        w0 = np.searchsorted(T, now - 24 * 3600)
        if w0 < 60: continue
        lr = np.diff(np.log(C[:w0])); sd24 = float(np.std(lr[-192:])) * math.sqrt(24) * 100
        for side in (1, -1):
            best = None
            for i in range(w0, len(cs)):
                if side > 0:
                    j = i + int(np.argmax(H[i:min(len(cs), i + 24)])); size = (H[j] / L[i] - 1) * 100
                else:
                    j = i + int(np.argmin(L[i:min(len(cs), i + 24)])); size = (1 - L[j] / H[i]) * 100
                if best is None or size > best[0]: best = (size, i, j)
            if not best: continue
            size, i, j = best
            if size < max(6.0, 2.5 * sd24) or j <= i: continue
            first = ((H[i] / L[i] - 1) * 100) if side > 0 else ((1 - L[i] / H[i]) * 100)
            pre = {"оборот_3ч_к_суткам": round(float(V[max(0, i - 3):i].mean() / max(1e-9, V[max(0, i - 24):i].mean())), 2),
                   "сжатие_12ч_к_48ч": round(float((H[i - 12:i].max() - L[i - 12:i].min()) / max(1e-12, H[i - 48:i].max() - L[i - 48:i].min())), 2),
                   "до_макс_7дн_%": round(float((H[max(0, i - 168):i].max() / C[i - 1] - 1) * 100), 1),
                   "до_мин_7дн_%": round(float((1 - L[max(0, i - 168):i].min() / C[i - 1]) * 100), 1),
                   "доля_хода_в_первый_час_%": round(100 * min(1.0, first / max(1e-9, size)))}
            out.append({"c": c, "side": side, "размер_%": round(size, 1), "в_обычных_ходах": round(size / max(0.1, sd24), 1),
                        "начало": int(T[i]), "пик": int(T[j]), "часов": int(j - i), "признаки": pre})
    up = sorted([m for m in out if m["side"] > 0], key=lambda m: -m["в_обычных_ходах"])[:8]
    dn = sorted([m for m in out if m["side"] < 0], key=lambda m: -m["в_обычных_ходах"])[:8]
    return up + dn

def seen(m, sh, cards):
    a, b = m["начало"] - 4 * 3600, m["начало"] + 2 * 3600
    for x in sh:
        if x["c"] == m["c"] and x["side"] == m["side"] and a <= x["t"] <= b:
            return f"видел ({x['группа']}{': ' + x['правило'] if x.get('правило') else ''}{'; совет: ' + x['совет_решение'] if x.get('совет_решение') else ''})"
    for c in cards:
        if c.get("v") == 2 and c["монета"] == m["c"] and a <= c["t"] <= b:
            return f"видел (совет: {c['решение']})"
    return "не видел"

def missed_report(coins, now, sh, cards, btc6, ask, jparse, base_fn=None, failed_txt="", metrics_txt=""):
    ms = strong_moves(coins, now)
    for m in ms:
        m["эксперт"] = seen(m, sh, cards); m["признаки"]["BTC_6ч_%"] = btc6.get(m["начало"], None)
        if base_fn:
            try: m["база"] = base_fn(m)
            except Exception: m["база"] = None
    if not ms: return {"t": now, "движений": 0, "текст": "сильных движений за сутки не было"}
    tab = "\n".join(f"{i + 1}. {m['c'][:-5]} {'ВВЕРХ' if m['side'] > 0 else 'ВНИЗ'} {m['размер_%']}% за {m['часов']} ч "
                    f"(начало {time.strftime('%d.%m %H:%M', time.gmtime(m['начало'] + 3 * 3600))} Мск, {m['в_обычных_ходах']} обычных ходов); "
                    f"эксперт: {m['эксперт']}; признаки до начала: {json.dumps(m['признаки'], ensure_ascii=False)}; "
                    f"базовая частота таких же флагов за прошлые сутки по всем монетам: {json.dumps(m.get('база'), ensure_ascii=False)}"
                    for i, m in enumerate(ms))
    sysm = ("Ты — честный разборщик торговой системы. Для каждого сильного движения скажи, можно ли было его увидеть ЗАРАНЕЕ по данным "
            "до начала (не задним числом). Признаки: оборот 3 ч к суткам (>2 — оживление), сжатие диапазона (<0,4 — пружина), близость к "
            "максимуму/минимуму 7 дн, BTC за 6 ч, доля хода в первый час (≥60% — похоже на новость: заранее не видно). Если эксперт видел "
            "и отказался — оцени, был ли отказ разумным по тем же данным. ГЛАВНОЕ: «можно было увидеть» — только если базовая частота "
            "этих флагов показывает, что за ними движение приходило заметно чаще, чем у всех монет; иначе это взгляд задним числом. "
            "Не придумывай данных. " + failed_txt + " Ответ — ТОЛЬКО JSON, по-русски, без двойных кавычек внутри текста.")
    user = (f"Сильные движения за прошлые 24 ч (монеты эксперта):\n{tab}\n\nОтвет JSON: {{\"движения\": [{{\"номер\": 1, \"заранее\": "
            f"\"да|частично|нельзя\", \"по_какому_признаку\": \"одна строка\", \"почему_эксперт_пропустил\": \"одна строка\"}}, …], "
            f"\"вывод\": \"2–3 строки: что системно упускаем\", \"признаки\": [{{\"условия\": [{{\"метрика\": \"одна из: {metrics_txt}\", "
            f"\"условие\": \">|<\", \"порог\": число}}], \"сторона\": \"вверх|вниз\", \"почему\": \"…\"}}] — 0–3 признака для накопления, "
            f"не из провалённых}}")
    ans, mdl = ask(["opus", "sonnet"], sysm, user)
    j = jparse(ans) if ans else None
    if j and isinstance(j.get("движения"), list):
        for d in j["движения"]:
            try: ms[int(d.get("номер")) - 1]["разбор"] = d
            except Exception: pass
    return {"t": now, "движений": len(ms), "движения": ms, "вывод": (j or {}).get("вывод", ""), "признаки": (j or {}).get("признаки") or [],
            "модель": mdl if ans else None}

def missed_text(R):
    if not R.get("движения"): return "🔎 Разбор движений: " + R.get("текст", "нет данных")
    ms = R["движения"]; see = sum(m["эксперт"].startswith("видел") for m in ms)
    can = sum(str((m.get("разбор") or {}).get("заранее", "")).startswith("да") for m in ms)
    no = sum(str((m.get("разбор") or {}).get("заранее", "")).startswith("нельз") for m in ms)
    lines = [f"🔎 Сильные движения за сутки: {len(ms)}. Эксперт видел {see}; " + (f"заранее можно было увидеть {can}, нельзя — {no}." if R.get("модель") else "ИИ молчит: было ли видно заранее — неизвестно.")]
    for m in ms[:8]:
        r = m.get("разбор") or {}
        b = m.get("база") or {}
        bt = f" · такие флаги: {b.get('раз')} раз, движение {b.get('доля_%')}% (у всех {b.get('у_всех_монет_%')}%)" if b.get("раз") else ""
        lines.append(f"{'⬆' if m['side'] > 0 else '⬇'} {m['c'][:-5]} {m['размер_%']}% · {m['эксперт'][:60]} · заранее: {r.get('заранее', '?')} — "
                     f"{str(r.get('по_какому_признаку', ''))[:90]}{bt}")
    if R.get("вывод"): lines.append("Вывод: " + str(R["вывод"])[:400])
    return "\n".join(lines)

# ───────────── 2. память своих случаев ─────────────
FKS = ["тренд", "зона", "R%", "ц1R", "вол%", "ход24%", "btc24%"]
def own_cases(sh, sp, k=5):
    xs = [x for x in sh if x.get("исход") and x.get("feat") and x["pair"] == sp["pair"] and x["side"] == sp["side"]
          and x["исход"].get("итог") not in ("ошибка",)]
    if len(xs) < 3: return []
    X = np.array([[x["feat"].get(q, 0) for q in FKS] for x in xs], float); x0 = np.array([sp["feat"].get(q, 0) for q in FKS], float)
    sd = np.nanstd(X, 0) + 1e-9; D = np.sqrt(np.nansum(((X - x0) / sd) ** 2, 1))
    return [xs[i] for i in np.argsort(D)[:k]]

def cases_text(hist_rows, own):
    out = []
    for r in hist_rows:
        out.append(f"- история {r['дата']} {r['монета']} {'лонг' if r['сторона'] > 0 else 'шорт'}: риск {r['R%']}%, тренд {r['тренд']:+d}, "
                   f"зона {'да' if r['зона'] else 'нет'} → {'цель 1' if r['ц1'] else 'стоп' if r['стоп'] else 'срок'}"
                   f"{' и цель 2' if r['ц2'] else ''}, итог {r['итог%']:+.2f}%")
    for x in own:
        out.append(f"- своё {time.strftime('%d.%m %H:%M', time.gmtime(x['t'] + 3 * 3600))} {x['c'][:-5]} ({x['группа']}"
                   f"{', совет ' + x['совет_решение'] if x.get('совет_решение') else ''}) → {x['исход']['итог']}, {100 * x['исход']['р']:+.2f}%")
    return "\n".join(out) or "похожих случаев пока нет"

# ───────────── 3. свод уроков ─────────────
def buckets(sh):
    rows = [x for x in sh if x.get("исход") and x["исход"].get("итог") not in ("ошибка",) and x.get("feat")]
    B = collections.defaultdict(list)
    for x in rows:
        F = x["feat"]; keys = [("пара", x["pair"]), ("тип", x["type"]), ("сторона", "лонг" if x["side"] > 0 else "шорт"),
                               ("группа", x.get("совет_решение") and f"совет {x['совет_решение']}" or x["группа"]),
                               ("тренд", F.get("тренд")), ("зона", F.get("зона")), ("риск", "<1%" if F.get("R%", 0) < 1 else "1–2%" if F.get("R%", 0) < 2 else ">2%"),
                               ("BTC_24ч", "рос" if F.get("btc24%", 0) > 1 else "падал" if F.get("btc24%", 0) < -1 else "стоял")]
        for kv in keys: B[kv].append((x["t"], x["исход"]["р"], "цель 1" in x["исход"]["итог"]))
        B[(("пара", x["pair"]), ("сторона", keys[2][1]))].append((x["t"], x["исход"]["р"], "цель 1" in x["исход"]["итог"]))
    out = []
    for k, v in B.items():
        if len(v) < 30: continue
        v.sort(); h = len(v) // 2; m1 = np.mean([a[1] for a in v[:h]]); m2 = np.mean([a[1] for a in v[h:]]); m = np.mean([a[1] for a in v])
        if np.sign(m1) == np.sign(m2) and abs(m) >= 0.001:
            out.append({"корзина": str(k), "n": len(v), "итог_%": round(100 * m, 3), "половины_%": [round(100 * m1, 3), round(100 * m2, 3)],
                        "цель1_%": round(100 * np.mean([a[2] for a in v]))})
    return sorted(out, key=lambda r: -abs(r["итог_%"]) * math.sqrt(r["n"]))

def weekly_lessons(sh, ask, jparse, now):
    bs = buckets(sh)
    if not bs: return {"t": now, "уроки": [], "текст": "подтверждённых уроков нет (нужно ≥ 30 итогов в корзине и обе половины одного знака)"}
    sysm = ("Ты — строгий аналитик. Сформулируй уроки для торгового совета ТОЛЬКО из переданных цифр теней (после издержек). "
            "Не добавляй ничего от себя. Урок — одна строка: где система теряет или находит деньги и что из этого следует для решения. "
            "Не больше 7 уроков. Ответ — ТОЛЬКО JSON, без двойных кавычек внутри текста.")
    user = f"Корзины теней (n ≥ 30, обе половины одного знака):\n{json.dumps(bs[:25], ensure_ascii=False)}\n\nОтвет JSON: {{\"уроки\": [\"…\"]}}"
    ans, mdl = ask(["opus", "sonnet"], sysm, user); j = jparse(ans) if ans else None
    L = [str(x)[:220] for x in (j or {}).get("уроки") or []][:7]
    return {"t": now, "уроки": L, "корзины": bs[:25], "модель": mdl if ans else None}

# ───────────── 4. данные для страницы /brain ─────────────
def page(cards, sh, st, shadow_text):
    xs = [c for c in cards if c.get("v") == 2][-60:]
    items = []
    for c in reversed(xs):
        items.append({k: c.get(k) for k in ("t", "монета", "пара", "сетап", "решение", "правило", "вероятность", "ожидание_%", "вход_от",
                                             "вход_до", "цель1", "цель2", "стоп", "что_произошло", "за", "против", "главный_риск", "совет",
                                             "сценарии", "исход", "разбор", "картинка", "модель")})
    return {"t": int(time.time()), "решения": items, "тени_итог": shadow_text(sh), "теней": len(sh),
            "разбор_движений": st.get("разбор_движений"), "уроки": (st.get("уроки") or {}).get("уроки")}
