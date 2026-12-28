"""Their list of words (seconds) beside mine (screens), read as text: nothing of theirs is run."""
import json, re
m = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))["map"]
def P(t):
    for (p0, t0), (p1, t1) in zip(m, m[1:]):
        if t <= t1: return p0 + (t - t0) / (t1 - t0) * (p1 - p0)
def T(p):
    for (p0, t0), (p1, t1) in zip(m, m[1:]):
        if p <= p1: return t0 + (p - p0) / (p1 - p0) * (t1 - t0)
theirs = re.findall(r'^\s+\("([\w-]+)", "(main|beat)", ([\d.]+), ([\d.]+), "([^"]+)", "([^"]*)"\)', open("C:/Nerodyn/wt/farm/film/cards.py", encoding="utf-8").read(), re.M)
src = open("C:/Nerodyn/wt/story/components/story/timeline.ts", encoding="utf-8").read()
mine = {(a, b): (float(c), float(d)) for a, b, c, d in re.findall(r'id: "([\w-]+)", part: "(\w+)", in: ([\d.]+), out: ([\d.]+)', src)}
i = src.index("STOPS"); rests = [float(p) for p, _ in re.findall(r"\[([\d.]+), ([\d.]+)\]", src[i:src.index("];", i)])]
print(f"{'':22}{'theirs, s':>14}{'= P':>15}   {'mine, P':>14}{'= s':>16}   rests on it")
for a, b, c, d, t, l in theirs:
    p, q = P(float(c)), P(float(d)); x, y = mine[(a, b)]
    far = max(abs(p - x), abs(q - y))
    print(f"{a + ' ' + b:22}{c:>7}{d:>7}{p:8.2f}{q:7.2f}   {x:7.2f}{y:7.2f}{T(x):9.1f}{T(y):7.1f}   {[r for r in rests if x <= r < y]}{'   <- differs' if far > 0.06 else ''}")
