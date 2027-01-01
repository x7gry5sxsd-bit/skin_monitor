"""Три эпохи по очереди: скачать часы из прежних запусков, посчитать приборы и закрытые идеи"""
import os, subprocess, sys, glob, shutil
R = [("y22", "52881464100", "y22-*"), ("old", "52821689211", "old-*"), ("new", "52769680206", "story-*")]
for era, run, pat in R:
    shutil.rmtree("data", ignore_errors=True); subprocess.run(["gh", "run", "download", run, "-p", pat, "-D", "data"], check=True); print("\n########", era, len(glob.glob("data/**/*.npz", recursive=True)), flush=True); subprocess.run([sys.executable, "-u", "step2/dec_h.py"], env=dict(os.environ, ERA=era), check=True)
shutil.rmtree("data", ignore_errors=True); os.makedirs("data"); [shutil.move(f, "data/") for f in glob.glob("keep/*.npz")]; print([(f, os.path.getsize("data/"+f)) for f in os.listdir("data")])
