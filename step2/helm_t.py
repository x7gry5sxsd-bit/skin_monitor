"""Стрелка сделки, часть 7: живой код на настоящих ответах Gate (фьючерсы Binance отсюда закрыты, не обхожу). Пример владельца AVNT 02.01.2027, только до рывка 14:15 UTC+8. Это не проверка"""
import subprocess, sys, os, types, time, json
subprocess.run("pip install -q flask requests; git fetch -q --depth 1 origin claude/hand && rm -rf /tmp/srv && mkdir /tmp/srv && git archive FETCH_HEAD xhelm.py xsay.py xdecide.py xpupil.py | tar x -C /tmp/srv", shell=True, check=True); os.environ.update(XDECIDE_ON="0", XPUPIL_ON="0", XHELM_ON="0")
from flask import Flask
mm = types.ModuleType("mm_scanner"); mm.app = Flask("x"); mm.STATS_TOKEN = "S"; mm.TG_ALLOW = set(); xp = types.ModuleType("xpaper"); xp.q = lambda *a, **k: []; sys.modules.update(mm_scanner=mm, xpaper=xp); sys.path.insert(0, "/tmp/srv"); import xhelm as H
H.symbol = lambda c, now, G: None
def market(a, b, get=None):
    """тот же рынок по ценам Gate"""
    R = []
    for c in H.BIG:
        try: R.append({int(x["t"]): H.math.log(float(x["c"])/float(x["o"])) for x in H.U.get(f"{H.U.GATE}/candlesticks", contract=c+"_USDT", interval="5m", **{"from": int(a)//300*300, "to": int(b)//300*300-1})})
        except Exception as e: print(c, repr(e)[:80])
    for t in range(int(a)//300*300, int(b)//300*300, 300): v = [r[t] for r in R if t in r]; H.MR[t] = sum(v)/len(v) if v else 0.
H.market = market; G = H.U.gate(); print("монет Gate", len(G), "AVNT есть", "AVNT" in G); t0 = 1798865100; Q = H.gk("AVNT", t0-60, t0+5400); px = Q[t0][0]; H.L["G"] = G; end = t0+5400
g = dict(id="проба", вид="взлёт", c="AVNT", t=t0, px=px, почему="проба"); H.enter(g); H.L["речь"].clear(); k = 0; said = []
while g["до"] < end and g in H.L["open"] and k < 200: H.advance(g, g["до"]+600, lambda *a: 0.); k += 1; said.append((H.my(g["до"]), round(100*(1-(g.get("сейчас") or px)/px), 1), g["ответ"], [p[0] for p in g.get("знаки", []) if p[1]], g.get("знаки", [["", 0, ""]]*2)[1][2])); g.pop("простая", None) and None
for s in said: print(s)
print("мерки:", {a: g.get(a) for a in ("sy", "s7", "vr", "поз0", "ликв", "смена")}); print("ошибка:", H.L.get("err")); print("знаки:", g.get("знаки"))
