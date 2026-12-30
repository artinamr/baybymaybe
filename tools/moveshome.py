"""The film's moves (tools/moves.py) from the farm's folder to where the encoder looks for them.   python tools/moveshome.py [farm/v1] [over]
(over: they take the place of the ones that are there: a stretch whose scene has changed)"""
import os
import re
import sys

R = "C:/Nerodyn/story-film"
S, D = os.path.join(R, sys.argv[1] if len(sys.argv) > 1 else "farm/v1"), os.path.join(R, "final/moves")
os.makedirs(D, exist_ok=True)
n = 0
for f in os.listdir(S):
    if re.fullmatch(r"n?\d{5}\.m\.png", f) and (not os.path.exists(os.path.join(D, f)) or "over" in sys.argv[2:]):
        if os.path.exists(os.path.join(D, f)):
            os.remove(os.path.join(D, f))
        os.link(os.path.join(S, f), os.path.join(D, f))
        n += 1
have = {f[:-6] for f in os.listdir(D) if f.endswith(".m.png")}
left = [w for w in [f"n{round(k / 60 * 1000):05d}" for k in range(240, 0, -1)] + [f"{k:05d}" for k in range(9600)] if w not in have]
print(n, "new,", len(have), "there,", len(left), "to come", ("from " + left[0]) if left else "")
