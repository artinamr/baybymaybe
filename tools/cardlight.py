"""
Every card of the page against the finished pictures behind it: how well its title and its small line can be read at their worst moment, and how strong
the page's ground (components/story/timeline.ts, `ground`) has to be for the page's own rule: a title 5 to 1, a small line 6 to 1.
    python tools/cardlight.py [step in sixtieths, 6] [only these chapters …]
The turn's two cards are judged on the page (their letters are large and stand elsewhere).
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wordlight as L

D = "C:/Nerodyn/story-film/final/look"


def one(job):
    c, step, k = job
    i, p, a, b = c[0], c[1], c[2], c[3]
    L.K.on = lambda t, c=c: [c] if c[2] <= t <= c[3] else []
    have = [n for n in range(int(a * 60) + 1, int(b * 60), step)]
    here = [n for n in have if os.path.exists(f"{D}/{n:05d}.jpg")]

    def worst(g):
        L.OWN[(i, p)] = g
        big, small = (99, 0), (99, 0)
        for n in here:
            for m in L.measure(f"{D}/{n:05d}.jpg", n / 60):
                if m[1] > 30:
                    big = min(big, (float(m[0]), n / 60))
                else:
                    small = min(small, (float(m[0]), n / 60))
        return big, small

    now = worst(k)
    need = k
    if here and (now[0][0] < 5 or now[1][0] < 6):
        for g in [x / 100 for x in range(int(k * 100) + 2, 80, 4)]:
            w = worst(g)
            need = g
            if w[0][0] >= 5 and w[1][0] >= 6:
                break
    elif here:
        # Would less do? (Never under 0.1: a title that stands on nothing at all looks pasted on.)
        for g in [x / 100 for x in range(int(k * 100) - 2, 9, -2)]:
            w = worst(g)
            if w[0][0] < 5.2 or w[1][0] < 6.2:
                break
            need = g
    return i, p, c[4], k, len(here), len(have), now, need


if __name__ == "__main__":
    step = next((int(x) for x in sys.argv[1:] if x.isdigit()), 6)
    only = [x for x in sys.argv[1:] if not x.isdigit()]
    t = open(r"C:\Nerodyn\wt\story\components\story\timeline.ts", encoding="utf-8").read()
    import re
    page = re.findall(r'id: "([\w-]+)", part: "(\w+)", in: ([\d.]+), out: ([\d.]+)(?:, ground: ([\d.]+))?', t)
    # (cards.py calls a chapter's second and third "main" too: the same order as the page's list.)
    cards = [(c, float(q[4]) if q[4] else L.ELSE) for c, q in zip(L.K.CARDS, page)]
    assert all(c[0] == q[0] for c, q in zip(L.K.CARDS, page)), "the two lists are not in the same order"
    jobs = [(c, step, k) for c, k in cards if c[0] != "turn" and (not only or c[0] in only)]
    with ProcessPoolExecutor(3) as ex:
        for i, p, s, k, h, n, now, need in ex.map(one, jobs):
            f = lambda x: f"{x[0]:5.1f} at {x[1]:6.2f}" if x[0] < 99 else "      -        "
            print(f"{i:13} {s[:34]:34} ground {k:.2f}  home {h:3}/{n:3}  title {f(now[0])}  line {f(now[1])}" + (f"   NEEDS {need:.2f}" if need > k else f"   {need:.2f} would do" if need < k - 0.03 else ""))
