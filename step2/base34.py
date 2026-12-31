"""Как часто монета вообще уходит на 3 и 4 обычных хода: октябрь–ноябрь 2026."""
from lib import *
import glob; HZ = (1, 5, 15, 60, 240, 1440); o = {}
Y = np.concatenate([np.load(f)["Y"] for f in glob.glob("data/**/f2026-1[01].npz", recursive=True)])
for h in (1, 5, 15): i = HZ.index(h); v = np.maximum(Y[:, 5*i+1], -Y[:, 5*i+2])/(Y[:, -1]*math.sqrt(h)); v = v[np.isfinite(v)]; o[f"обычно {h}"] = {str(k): round(float((v >= k).mean()), 4) for k in (1, 1.5, 2, 3, 4)}
print(json.dumps(o, ensure_ascii=False))
