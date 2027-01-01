"""
WHO FLIES PAST: the storm's names, dealt so that nobody reads the same one twice in a picture. The heaps have 32 prints among 55,527 tiles, so wherever fifty
of them can be read at once five have the same name. There are 64 prints. From picture FROM on (when hardly one can be read) every tile whose name comes to be
read, and could not be read before, gets one of the 64, as different as can be from all it is ever in a picture with.

    python tools/deal.py            works it out (about a minute), writes film/data/dealt.npz; storm.py (`names`) takes it from there
    python tools/deal.py check      only says how it stands, picture by picture

Run it again whenever the storm's ways or its camera change. (No Blender. Needs C:/Nerodyn/story-film/out/storm_in.npz.)
"""
import collections
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import namesakes as N

np, cv2, ST, CAM = N.np, N.cv2, N.ST, N.CAM
FROM, TO = 5288, 5780
DATA = os.path.join(HERE, "..", "film", "data", "dealt.npz")
HALF = np.array([[x, y, z] for x in (-0.36, 0.36) for y in (-0.028, 0.028) for z in (-0.25, 0.25)])


def depths(s, f, w=480, h=270):
    """What stands in the way on a picture not drawn yet: the tiles alone, each as its own outline, the near over the far."""
    t = f / 60
    e, l, fov = (np.asarray(v, float) for v in CAM.at(t))
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    B, k = np.stack([r, np.cross(r, d), d], 1), math.tan(math.radians(float(fov)) / 2)
    p, q = s.at(t)
    c = (p - e) @ B
    ok = np.flatnonzero((c[:, 2] > 0.35) & (c[:, 2] < 40) & (np.abs(c[:, 0]) < c[:, 2] * k * 1.1 + 0.5) & (np.abs(c[:, 1]) < c[:, 2] * k * 0.65 + 0.5))
    ok = ok[np.argsort(-c[ok, 2])]
    C = (N.turn(q[ok], HALF) + p[ok][:, None] - e) @ B
    z = np.full((h, w), N.FAR, np.float32)
    x, y = w / 2 * (1 + C[..., 0] / np.maximum(C[..., 2], 0.05) / k), h / 2 - w / 2 * C[..., 1] / np.maximum(C[..., 2], 0.05) / k
    P = np.stack([x, y], -1).clip(-4000, 4000).astype(np.float32)
    for i in range(len(ok)):
        cv2.fillConvexPoly(z, cv2.convexHull(P[i]).astype(np.int32), float(C[i, :, 2].max()))
    return z


def readers(s, pics, least):
    """{picture: {tile: how tall}}"""
    out = {}
    for f in pics:
        there = os.path.exists(f"{N.PLATES}/{f:05d}.z.png")
        v, _ = N.seen(s, f, least) if there else N.seen(s, f, least, depths(s, f))
        out[f] = {a: h for a, h, *_ in v}
    return out


def say(R, ids, title):
    worst = []
    for f, r in R.items():
        c = collections.Counter(int(ids[a]) for a in r)
        big = collections.Counter(int(ids[a]) for a, h in r.items() if h >= 13)
        worst.append((max(c.values(), default=0), max(big.values(), default=0), f, len(r)))
    print(title, f"{len(R)} pictures, up to {max(w[3] for w in worst)} names at once; the same one",
          ", ".join(f"{k}x in {sum(w[0] == k for w in worst)}" for k in range(2, 12) if any(w[0] == k for w in worst)),
          "| of those 13 points tall or more:", ", ".join(f"{k}x in {sum(w[1] == k for w in worst)}" for k in range(2, 12) if any(w[1] == k for w in worst)) or "never", flush=True)


if __name__ == "__main__":
    d = np.load("C:/Nerodyn/story-film/out/storm_in.npz")
    s = ST.Storm(d["p0"], d["q0"], d["id"], d["tone"])
    was = np.floor(d["id"] + 0.5).astype(int)
    R = readers(s, range(FROM, TO, 3), 7.0)
    say(R, was, "as the heaps have them:")
    if "check" in ARGS:
        z = np.load(DATA)
        now = was.copy(); now[z["i"]] = z["now"]
        say(R, now, "as they are dealt:     ")
        raise SystemExit
    # Whose name somebody has read keeps it; and who shows so much as a letter when the others change theirs.
    before = set().union(*[set(r) for r in readers(s, range(5234, FROM, 3), 8.0).values()], *[{a for a, *_ in N.seen(s, f, 4.0, any=True)[0]} for f in range(FROM - 10, FROM + 3, 2)])
    who = sorted(set().union(*[set(r) for r in R.values()]) | before)
    at = {a: i for i, a in enumerate(who)}
    n = len(who)
    print(n, "tiles whose name is read,", len(before), "keep the one they have", flush=True)
    W = np.zeros((n, n), np.float32)
    F = sorted(R)
    for f in F:
        i = np.array([at[a] for a in R[f]], int)
        h = np.minimum(np.array([R[f][a] for a in R[f]]), 45.0)
        if len(i):
            W[np.ix_(i, i)] += np.minimum(h[:, None], h[None]) ** 2
    # (And soon after one another, a fifth of a second to a second: less.)
    for f in F:
        for g in (f + 12, f + 24, f + 48):
            if g in R and R[f] and R[g]:
                i, j = np.array([at[a] for a in R[f]], int), np.array([at[a] for a in R[g]], int)
                m = np.minimum(np.minimum(np.array(list(R[f].values())), 45)[:, None], np.minimum(np.array(list(R[g].values())), 45)[None]) ** 2 * 0.12
                W[np.ix_(i, j)] += m; W[np.ix_(j, i)] += m.T
    np.fill_diagonal(W, 0)
    rng = np.random.default_rng(11)
    col = np.array([was[a] for a in who])
    free = np.array([i for i, a in enumerate(who) if a not in before])
    col[free] = rng.integers(0, 64, len(free))
    S = np.stack([W @ (col == k) for k in range(64)], 1)
    steps, T0 = 400000, float(np.percentile(W[W > 0], 60))
    for k in range(steps):
        a = free[rng.integers(len(free))]
        b = rng.integers(64)
        c = col[a]
        if b == c:
            continue
        e = S[a, b] - S[a, c]
        if e <= 0 or rng.random() < math.exp(-e / (T0 * (1 - k / steps) ** 2 + 1e-3)):
            S[:, b] += W[:, a]; S[:, c] -= W[:, a]
            col[a] = b
    now = was.copy()
    now[who] = col
    i = np.flatnonzero(now != was)
    np.savez_compressed(DATA, i=i.astype(np.int32), was=was[i].astype(np.int8), now=now[i].astype(np.int8), at=np.float64((FROM - 0.5) / 60))
    say(R, now, "as they are dealt:     ")
    print(len(i), "tiles have another name from", FROM, "on;", round(os.path.getsize(DATA) / 1024, 1), "KB")
