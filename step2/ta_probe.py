import subprocess, sys
for p in ("TA-Lib", "pandas-ta-classic", "ta", "pandas-ta", "tulipindicators", "finta", "stock-indicators", "ta-py", "technical"):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", p], capture_output=True, text=True); print(p, "OK" if r.returncode == 0 else "НЕТ "+r.stderr.strip()[-160:])
import importlib.metadata as m
for p in ("TA-Lib", "pandas-ta-classic", "ta", "pandas-ta", "finta", "stock-indicators", "ta-py", "technical"):
    try: d = m.metadata(p); print(p, d["Version"], "| лицензия:", (d.get("License-Expression") or d.get("License") or "")[:80].replace("\n", " "), [c for c in d.get_all("Classifier") or [] if "License" in c])
    except Exception as e: print(p, repr(e))
try:
    import talib; G = talib.get_function_groups(); print("talib", talib.__version__, {k: len(v) for k, v in G.items()}); [print(k, v) for k, v in G.items()]
except Exception as e: print(repr(e))
try:
    import pandas_ta_classic as p; print("pta", {k: v for k, v in p.Category.items()}, sum(map(len, p.Category.values())))
except Exception as e: print(repr(e))
try:
    import finta; print("finta", [x for x in dir(finta.TA) if x[:1].isupper()])
except Exception as e: print(repr(e))
