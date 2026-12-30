"""The sleeve's elbow at the card without and with its place drawn even.   elbow_even.py out.jpg wide t t t"""
from elbowpic import *
out, wide = av[0], float(av[1]); ts = [float(x) for x in av[2:]]
rows = []
for on in (0, 1):
    D.ELBOW_EVEN = ("elbow", 1.0, 0.0) if on else ("none", 1.0, 0.0); clear()
    rows.append([pic(t, wide, S=360, tag="even" if on else "before") for t in ts])
o = Image.new("RGB", (360 * len(ts), 720))
for j, r in enumerate(rows):
    for i, x in enumerate(r): o.paste(x, (360 * i, 360 * j))
o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
