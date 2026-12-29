import sys
sys.argv = ["lamps.py"]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("C:/Nerodyn/story-film/player/lamps.py", encoding="utf-8").read())
def when(i, up, a, b):
    x, z = LAMPS[i]
    out = []
    for k in range(int((b - a) * 20) + 1):
        t = a + k / 20
        s = seen(t, (x, -0.9, z + up))
        if s and -s[3] < s[0] < 1 + s[3] and -0.06 < s[1] < 1.04:
            out.append((round(t, 2), round(s[0], 2), round(s[1], 2), round(200 * s[3])))
    return out
for i, ups, a, b in ((2, (0, 3, 4, 5, 6, 7.6, 9), 27, 45), (3, (0, 3, 5, 7.6, 9), 27, 45)):
    for up in ups:
        o = when(i, up, a, b)
        # the stretches
        runs, cur = [], []
        for q in o:
            if cur and q[0] - cur[-1][0] > 0.06:
                runs.append(cur); cur = []
            cur.append(q)
        if cur: runs.append(cur)
        print(f"lamp {i}, {up} m up:", "; ".join(f"{r[0][0]} to {r[-1][0]} s, ({r[0][1]},{r[0][2]}) to ({r[-1][1]},{r[-1][2]}), {r[0][3]}% wide" for r in runs) or "never in the picture")
