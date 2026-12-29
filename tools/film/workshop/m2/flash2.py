"""flash2.py <folder> <pictures a second> [from s] [to s]: does the film flash, as it is really seen? In real seconds, at the pace at which
it plays by itself and with the wheel at its fastest (m2/played.mjs says which second of film stands on the screen when).
WCAG 2.3.1: no more than three flashes in any one second; a flash is a pair of opposing changes of a tenth of full light or
more, the darker under 0.8, over more than a quarter of any third by third of the picture. Counted in two ways:
  each point   every point of the picture for itself (the letter of the rule: a camera that swings past bars of light counts)
  as one       the light of each third by third taken together, up or down (what the broadcasters' test looks for)"""
import json, os, sys
import numpy as np
from PIL import Image
D, FPS = sys.argv[1], float(sys.argv[2])
A = float(sys.argv[3]) if len(sys.argv) > 3 else 0
Z = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9
W, H = 30, 18
have = {int(n.split(".")[0]): n for n in os.listdir(D) if n.endswith((".jpg", ".png")) and not n.endswith(".z.png")}
lin = np.where(np.arange(256) / 255 <= 0.04045, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + 0.055) / 1.055) ** 2.4)
seen = {}
def light(k):
    if k not in seen:
        a = np.asarray(Image.open(f"{D}/{have[k]}").convert("RGB").resize((W * 8, H * 8), Image.BOX))
        seen[k] = (lin[a] * [0.2126, 0.7152, 0.0722]).sum(axis=2).reshape(H, 8, W, 8).mean(axis=(1, 3))
    return seen[k]
def turns(L):
    """L: time x anything. True where the light has just come back a tenth from the furthest it had gone the other way."""
    hi = L[0].copy(); lo = L[0].copy(); way = np.zeros(L[0].shape, np.int8); T = np.zeros(L.shape, bool)
    for i in range(1, len(L)):
        l = L[i]; hi = np.maximum(hi, l); lo = np.minimum(lo, l)
        down = (way >= 0) & (hi - l >= 0.1) & (l < 0.8)
        up = (way <= 0) & (l - lo >= 0.1) & (lo < 0.8) & ~down
        way[down] = -1; way[up] = 1
        lo[down] = l[down]; hi[down] = l[down]; hi[up] = l[up]; lo[up] = l[up]
        T[i] = down | up
    return T
w, h = W // 3, H // 3
def boxes(m):
    c = np.pad(m.astype(np.float32).cumsum(-2).cumsum(-1), [(0, 0)] * (m.ndim - 2) + [(1, 0), (1, 0)])
    return (c[..., h:, w:] - c[..., :-h, w:] - c[..., h:, :-w] + c[..., :-h, :-w]) / (w * h)
def within(T):  # turns in the second that ends here
    C = np.pad(T.astype(np.int16).cumsum(0), [(1, 0)] + [(0, 0)] * (T.ndim - 1)); n = len(T)
    return np.stack([C[i + 1] - C[max(0, i - 59)] for i in range(n)])
P = json.load(open("C:/Nerodyn/story-film/player/m2/played.json"))
lo, hi = min(have), max(have)
for name, say in (("auto", "as it plays by itself"), ("fast", "with the wheel at its fastest")):
    s = [t for t in P[name] if max(A, lo / FPS) <= t <= min(Z, hi / FPS)]
    ks = [min(hi, max(lo, round(t * FPS))) for t in s]
    ks = [k if k in have else min(have, key=lambda q: abs(q - k)) for k in ks]
    L = np.stack([light(k) for k in ks])
    one = within(turns(L))
    share = boxes(one >= 7).max(axis=(1, 2))
    most = np.array([max((q for q in range(1, 16) if m), default=0) for m in zip(*[boxes(one >= q).max(axis=(1, 2)) > 0.25 for q in range(1, 16)])]) if False else None
    counts = np.stack([boxes(one >= q).max(axis=(1, 2)) > 0.25 for q in range(1, 17)]).sum(0)     # turns that a quarter of some part has had
    whole = within(turns(boxes(L))).max(axis=(1, 2))
    print(f"\n{say}:")
    for what, c in (("each point", counts), ("as one", whole)):
        bad = [i for i in range(len(s)) if c[i] >= 7]
        out = []
        for i in bad:
            if out and s[i] - s[out[-1][1]] < 1.0: out[-1][1] = i; out[-1][2] = max(out[-1][2], c[i]); out[-1][3] = max(out[-1][3], share[i])
            else: out.append([i, i, c[i], share[i]])
        print(f"  {what:11s}", "; ".join(f"{s[a]:.1f} to {s[b]:.1f} s: {m / 2:.1f} a second" + (f" over {100 * q:.0f}% of a part" if what == "each point" else "") for a, b, m, q in out) or "never more than three flashes in a second")
    # the busiest places apart from each other
    for what, c in (("each point", counts), ("as one", whole)):
        left = c.astype(float).copy(); tops = []
        for _ in range(8):
            i = int(left.argmax())
            if left[i] < 4: break
            tops.append(f"{s[i]:.1f} s: {left[i] / 2:.1f}")
            left[[j for j in range(len(s)) if abs(s[j] - s[i]) < 2]] = 0
        print(f"  busiest, {what}: " + ", ".join(tops))
