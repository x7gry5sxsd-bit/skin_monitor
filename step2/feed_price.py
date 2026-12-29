from lib import *
import glob, subprocess
subprocess.run("git clone -q --depth 1 --branch research-results --filter=blob:none --sparse https://github.com/x7gry5sxsd-bit/skin_monitor.git /tmp/rr && cd /tmp/rr && git sparse-checkout set brain/feed", shell=True, check=True)
F = {}
for f in sorted(glob.glob("/tmp/rr/brain/feed/*/*.json.gz")): d = json.load(gzip.open(f)); F[f.split("feed/")[1]] = (int(d["_t"]), list(d["монеты"]))
cs = sorted({c for _, m in F.values() for c in m}); t0 = min(t for t, _ in F.values()) - 600; print("файлов", len(F), "монет", len(cs), day(t0)); K = dict(zip(cs, pmap(lambda c: gcandles(c, "5m", t0, time.time()), cs, 6)))
R = {}; ok = n = 0
for f, (t, m) in F.items():
    R[f] = {}
    for c in m:
        n += 1; v = (K.get(c) or {}).get(t//300*300)
        if v: ok += 1; R[f][c] = [v[0], v[3]]
print("монето-часов", n, "цена восстановлена %.2f%%" % (100*ok/n)); json.dump({"что": "цена Gate: [открытие, закрытие] 5-мин свечи, внутри которой сделан снимок", "цены": R}, gzip.open("step2/out/feed_price/prices.json.gz", "wt"), ensure_ascii=False)
