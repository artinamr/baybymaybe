"""The rented machine's program, tried on one of the farm's (no graphics card there): shot.py tool=podtest"""
import json
import os
import subprocess
import time
import urllib.request

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = "/tmp/film"
os.makedirs(D, exist_ok=True)
log = open("/tmp/pod.txt", "w")
p = subprocess.Popen(["bash", os.path.join(R, "tools", "pod.sh"), "run"], stdout=log, stderr=log, env={**os.environ, "POD_DIR": D})
t0 = time.time()
i = json.load(open(os.path.join(R, "farm", "pod.json")))["id"]
while time.time() - t0 < 1500:
    time.sleep(10)
    fs = sorted(f for f in (os.listdir(f"{D}/out/{i}") if os.path.isdir(f"{D}/out/{i}") else []))
    if any(f.endswith(".jxl") for f in fs) and not any(f.endswith(".png") and not f.endswith(".z.png") for f in fs) and all("DONE" in open(f"{D}/out/{i}/{f}").read() for f in fs if f.startswith("log")):
        break
print("after", round(time.time() - t0), "s:", fs)
L = json.loads(urllib.request.urlopen("http://127.0.0.1:8888/list.json", timeout=20).read())
print("served:", L)
j = next(k for k in L if k.endswith(".jxl"))
print("one fetched:", len(urllib.request.urlopen("http://127.0.0.1:8888/" + j, timeout=20).read()), "of", L[j])
print(open("/tmp/pod.txt").read()[-3000:])
for f in fs:
    if f.startswith("log"):
        print(f, open(f"{D}/out/{i}/{f}").read()[-600:])
p.kill()
os.makedirs("out", exist_ok=True)
open("out/pod.txt", "w").write(open("/tmp/pod.txt").read())
