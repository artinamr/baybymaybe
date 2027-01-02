"""
THE STORM GOES ROUND WHAT STANDS IN ITS EYE. Its elbow room (jostle.py) knew
the lens, the person's sight and the other tiles, but not the works, the round
of wood and the person's own body: a few dozen tiles went through them. Here
the same bodies, already on the ways they have, see the works coming as they
see the lens, and part round them; nobody else moves but those they push.

    python film/sims/round.py works=<file> [in= out=film/data/jostle.npz] [from=5250 to=5430] [also= thin=<names>] [was=<jostle.npz before>]

(The works as points: python tools/bl.py tools/stormworks.py -- <file> from= to=)
"""
import math
import os
import sys
import time
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.append("C:/Nerodyn/tools/pylib")

import numpy as np
from scipy import ndimage as ND

import camera as CAM
import storm as ST
import tile as TL

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
SUB = 4
F0, F1 = int(A.get("from", 5250)), int(A.get("to", 5430))
OUT = A.get("out", os.path.join(HERE, "..", "data", "jostle.npz"))
HALF = np.array([TL.W, TL.D, TL.H]) / 2
SPRING = float(A.get("spring", 2.6))
SHY, FAR = float(A.get("shy", 90)), float(A.get("far", 1.5))      # how hard they turn away from the works, and from how far
WALL = float(A.get("wall", 1500))                                 # and what it takes to go in all the same
PUSH, LENS, WIDE, MOST = float(A.get("push", 900)), 230.0, 5.0, float(A.get("most", 170))
CLEAR = 0.03
VOX = 0.06
GAP = float(A.get("gap", 0.85))                                   # openings smaller than twice this are no way through
AHEAD = [(0, 1.0), (8, 0.9), (16, 0.75), (25, 0.55), (35, 0.35)]  # pictures: they see it coming
c0 = time.time()
say = lambda *x: print(f"[{time.time() - c0:4.0f}]", *x, flush=True)


class Solid:
    """How far it is to a thing (made of points on its surface), in metres, and which way is away from it."""

    def __init__(self, p, gap):
        self.lo = p.min(0) - 2.2
        n = np.ceil((p.max(0) + 2.2 - self.lo) / VOX).astype(int) + 1
        v = np.zeros(n, bool)
        i = np.floor((p - self.lo) / VOX + 0.5).astype(int)
        v[i[:, 0], i[:, 1], i[:, 2]] = True
        hard = ND.binary_fill_holes(v)
        d = ND.distance_transform_edt(~hard) * VOX
        shut = ND.distance_transform_edt(d < gap) * VOX > gap if gap else hard
        shut |= hard
        self.hard = (ND.distance_transform_edt(~hard) - ND.distance_transform_edt(hard)).astype(np.float32) * VOX
        s = (ND.distance_transform_edt(~shut) - ND.distance_transform_edt(shut)) * VOX
        self.d = ND.gaussian_filter(s, 1.6).astype(np.float32)
        self.g = np.stack(np.gradient(self.d, VOX), -1).astype(np.float32)
        say("solid", n, "filled", round(float(hard.mean()) * 100, 1), "%, shut", round(float(shut.mean()) * 100, 1), "%")

    def at(self, x, hard=False):
        """(distance, outward) at the places x; far away: 9 and nothing."""
        u = (x - self.lo) / VOX
        m = ((u > 0) & (u < np.array(self.d.shape) - 1)).all(1)
        r, n = np.full(len(x), 9.0), np.zeros((len(x), 3))
        if m.any():
            c = u[m].T
            r[m] = ND.map_coordinates(self.hard if hard else self.d, c, order=1)
            if not hard:
                n[m] = np.stack([ND.map_coordinates(self.g[..., k], c, order=1) for k in range(3)], 1)
                n[m] /= np.maximum(np.linalg.norm(n[m], axis=1), 1e-3)[:, None]
        return r, n


def main():
    z = np.load("C:/Nerodyn/story-film/out/storm_in.npz")
    s = ST.Storm(z["p0"], z["q0"], z["id"], z["tone"])
    J = {k: v for k, v in np.load(A.get("in", os.path.join(HERE, "..", "data", "jostle.npz"))).items()}
    s.room = dict(ids=J["ids"], off=J["off"], t0=float(J["t0"]), fps=float(J["fps"]))
    w = np.load(A["works"])
    names, who, pts, move, f0 = list(w["names"]), w["who"], w["pts"], w["move"], int(w["f0"])
    sinks = move[-1, :, 2] < -0.05
    # (The lamp over them goes up out of the way; the evening's table waits under the floor.)
    stands = ~sinks & (np.abs(move[-1]).max(1) < 0.05) & ~np.array([x.startswith("ev.") for x in names])
    mv = move[:, np.flatnonzero(sinks)]
    say(int(sinks.sum()), "things go down together to within", round(float(np.ptp(mv[:, :, 2], axis=1).max()), 3), "m;", int(stands.sum()), "stand")
    down = np.median(mv[:, :, 2], 1)
    # (Close by, everything; further off only what is named: what else stands there nobody is seen to go through.)
    near = np.hypot(pts[:, 0] - ST.CX, pts[:, 1] - ST.CY) < float(A.get("round", 5.0))
    near |= np.isin(who, [k for k, x in enumerate(names) if x in A.get("also", "").split(",")])
    up = pts[:, 2] > ST.FLOOR - 0.5
    goes = Solid(pts[near & sinks[who]], GAP)
    rest = Solid(pts[near & up & stands[who]], 0.25)
    # Slender things further off, one goes round on either side: posts, the badge. (They go down with the works.)
    thin = np.isin(who, [k for k, x in enumerate(names) if x in A.get("thin", "").split(",") and sinks[k]])
    thin = Solid(pts[thin], 0.0) if thin.any() else None
    T = np.arange(F0, F1 + 1) / 60
    dz = np.array([np.interp(f, np.arange(f0, f0 + len(down)), down) for f in range(F0, F1 + 1)])
    # who is about
    hot = np.zeros(s.n, bool)
    for t in T[::6]:
        p = s.at(t)[0]
        hot |= (np.hypot(p[:, 0] - ST.CX, p[:, 1] - ST.CY) < 12) & (p[:, 2] < 14)
    ids = np.flatnonzero(hot)
    n = len(ids)
    X, Rt, Fr = np.zeros((len(T), n, 3)), np.zeros((len(T), n, 3, 3), np.float32), np.zeros((len(T), n))
    for f, t in enumerate(T):
        p, q = s.at(t)
        X[f], Rt[f] = p[ids], ST.axes(q[ids])
        Fr[f] = s.way(t)[2][ids]
    E = np.stack([CAM.at(t)[0] for t in T]).astype(float)
    say(n, "bodies")
    SG = np.array([[x, y, k] for x in (-1, 0, 1) for y in (-1, 1) for k in (-1, 0, 1)])

    def inside(x, f):
        """Which of them stand in something, and how deep (corners and edges, without the closing of gaps)."""
        c = (x[:, None] + np.einsum("vk,nka->nva", SG * (HALF - 0.006), Rt[f])).reshape(-1, 3)
        a = goes.at(c - [0, 0, dz[f]], hard=True)[0]
        b = np.minimum(a, rest.at(c, hard=True)[0])
        if thin is not None:
            b = np.minimum(b, thin.at(c - [0, 0, dz[f]], hard=True)[0])
        return -b.reshape(len(x), -1).min(1)

    deep0 = np.stack([inside(X[f], f) for f in range(0, len(T), 3)])
    say("before:", int((deep0 > 0.02).any(0).sum()), "go in somewhere, for", int((deep0 > 0.02).sum() * 3), "pictures in all")

    def others(x, f, u):
        """The lens and the sight of the person."""
        e = E[f - 1] * (1 - u) + E[f] * u
        r = x - e
        g = np.maximum(np.linalg.norm(r, axis=1), 0.05)
        acc = r * (LENS * np.maximum(1 - g / WIDE, 0) ** 2 / g)[:, None]
        w = np.array([ST.CX, ST.CY, 1.75]) - e
        far = np.linalg.norm(w)
        w = w / far
        q = r @ w
        side = r - q[:, None] * w
        h = np.linalg.norm(side, axis=1)
        q = q / far
        wide = 1.5 * (0.5 + 1.0 * np.clip(q, 0, 1))
        return acc + side * (110 * np.maximum(1 - h / wide, 0) ** 1.5 / np.maximum(h, 0.12) * ST.ss(q, 0.05, 0.25) * (1 - ST.ss(q, 1.02, 1.12)))[:, None]

    def depth(i, j, x, AX, R):
        c = x[j] - x[i]
        best = np.full(len(i), 9.0)
        nor = np.zeros((len(i), 3))
        for k in range(6):
            ax = R[i, k] if k < 3 else R[j, k - 3]
            o = np.einsum("na,na->n", c, ax)
            pen = np.abs(np.einsum("nka,na->nk", AX[i], ax)).sum(1) + np.abs(np.einsum("nka,na->nk", AX[j], ax)).sum(1) - np.abs(o)
            less = pen < best
            best = np.where(less, pen, best)
            nor[less] = (ax * np.where(o < 0, -1.0, 1.0)[:, None])[less]
        return best, nor

    # Two that were inside one another before all this may stay so (`was=` the file of then); any others push each other out.
    W = X
    if "was" in A:
        J0 = {k: v for k, v in np.load(A["was"]).items()}
        s.room = dict(ids=J0["ids"], off=J0["off"], t0=float(J0["t0"]), fps=float(J0["fps"]))
        W = np.stack([s.at(t)[0][ids] for t in T])
    KEEP = float(A.get("keep", 1.0))
    d, v = np.zeros((n, 3)), np.zeros((n, 3))
    out = np.zeros((len(T), n, 3), np.float32)
    dt = 1 / (60 * SUB)
    moved = np.linalg.norm(X - W, axis=2).max(0) > 0.02          # (who went another way in an earlier pass)
    for f in range(1, len(T)):
        R = Rt[f]
        AX = R * (HALF + 0.008)[None, :, None]
        # (They are drawn home ever more firmly as the works have gone.)
        k_ = SPRING + 2.6 * float(ST.ss(f / (len(T) - 1), 0.62, 0.9))
        for k in range(SUB):
            u = (k + 0.5) / SUB
            x0 = X[f - 1] * (1 - u) + X[f] * u
            x = x0 + d
            loose = np.minimum(1, (Fr[f - 1] * (1 - u) + Fr[f] * u) * 3)
            acc = -(k_ ** 2) * d - 2 * 0.95 * k_ * v
            for h, much in AHEAD:
                j = min(f + h, len(T) - 1)
                y = X[j] + d + v * (h / 60) * 0.5 if h else x
                for S_, off in ((goes, dz[j]), (rest, 0.0), (thin, dz[j])):
                    if S_ is None:
                        continue
                    r, nn = S_.at(y - [0, 0, off])
                    m = r < FAR + 0.5
                    if not m.any():
                        continue
                    thick = np.abs(np.einsum("nka,na->nk", R[m] * HALF[None, :, None], nn[m])).sum(1) + CLEAR
                    gap = r[m] - thick
                    a_ = much * SHY * np.clip(1 - gap / FAR, 0, 1.6) ** 2
                    if not h:
                        a_ = a_ + WALL * np.maximum(-gap, 0) - 16 * np.minimum((v[m] * nn[m]).sum(1), 0) * (gap < 0.05)
                    acc[m] += nn[m] * (a_ * loose[m])[:, None]
            if k == 0:
                pair = None
            act = np.linalg.norm(d, axis=1) + 0.03 * np.linalg.norm(v, axis=1) > 0.002
            if W is not X:
                act |= moved
            if act.any():
                acc += (others(x, f, u) - others(x0, f, u)) * (act * loose)[:, None]
                if pair is None:
                    i, j = ST.near(x, 0.98)
                    m = act[i] | act[j]
                    pair = i[m], j[m]
                i, j = pair
                if len(i):
                    c = x[j] - x[i]
                    m = np.einsum("na,na->n", c, c) < 0.80
                    i, j = i[m], j[m]
                    best, nor = depth(i, j, x, AX, R)
                    was, _ = depth(i, j, x0 if W is X else W[f - 1] * (1 - u) + W[f] * u, AX, R)
                    more = best - KEEP * np.maximum(was, 0)
                    on = (best > 0) & (more > 0)
                    i, j, nor, more = i[on], j[on], nor[on], more[on]
                    close = -((v[j] - v[i]) * nor).sum(1)
                    force = np.clip(PUSH * more + 14.0 * np.maximum(close, 0), 0, 130) * np.sqrt(loose[i] * loose[j])
                    Q = nor * force[:, None]
                    for ax in range(3):
                        acc[:, ax] += np.bincount(j, Q[:, ax], n) - np.bincount(i, Q[:, ax], n)
            L = np.linalg.norm(acc, axis=1)
            acc *= np.minimum(1, MOST / np.maximum(L, 1e-6))[:, None]
            v += acc * dt
            sp = np.linalg.norm(v, axis=1)
            v *= np.minimum(1, 9.0 / np.maximum(sp, 1e-6))[:, None]
            d += v * dt
            low = ST.FLOOR - 0.35 - (x0[:, 2] + d[:, 2])
            hit = (low > 0) & (d[:, 2] < 0)
            d[hit, 2] = np.minimum(d[hit, 2] + low[hit], 0)
            v[hit, 2] = np.maximum(v[hit, 2], 0)
        out[f] = d
        if f % 15 == 0:
            say(F0 + f, "most", round(float(np.linalg.norm(d, axis=1).max()), 2), "m, moved", int((np.linalg.norm(d, axis=1) > 0.05).sum()), "in something", int((inside(X[f] + d, f) > 0.02).sum()))
    # soft in time, and nothing at either end
    g = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2)
    g /= g.sum()
    pad = np.concatenate([np.repeat(out[:1], 4, 0), out, np.repeat(out[-1:], 4, 0)])
    out = sum(g[k] * pad[k:k + len(T)] for k in range(9))
    N = len(T)
    out *= (ST.ss(np.arange(N), 0, 10) * (1 - ST.ss(np.arange(N), N - 36, N - 4)))[:, None, None]
    deep = np.stack([inside(X[f] + out[f], f) for f in range(0, len(T), 3)])
    say("after:", int((deep > 0.02).any(0).sum()), "go in somewhere, for", int((deep > 0.02).sum() * 3), "pictures in all")
    still = np.flatnonzero((deep > 0.02).any(0))
    for i in still[:40]:
        b = np.flatnonzero(deep[:, i] > 0.02) * 3 + F0
        print("   ", ids[i], f"{b[0]}..{b[-1]}", "deep", round(float(deep[:, i].max()), 2), "moved", round(float(np.linalg.norm(out[:, i], axis=1).max()), 2))
    big = np.linalg.norm(out, axis=2)
    say("moved more than 5 cm:", int((big.max(0) > 0.05).sum()), "most", round(float(big.max()), 2), "m; pictures", F0 + int(np.flatnonzero((big > 0.003).any(1))[0]), "to", F0 + int(np.flatnonzero((big > 0.003).any(1))[-1]))
    sp = np.linalg.norm(np.diff(X + out, axis=0), axis=2) * 60
    sp0 = np.linalg.norm(np.diff(X, axis=0), axis=2) * 60
    say("fastest of those moved", round(float(sp[:, big.max(0) > 0.05].max()), 1), "m/s (before", round(float(sp0[:, big.max(0) > 0.05].max()), 1), ")")
    top = big.max(0)
    acc = np.linalg.norm(np.diff(X + out, n=2, axis=0), axis=2) * 3600
    acc0 = np.linalg.norm(np.diff(X, n=2, axis=0), axis=2) * 3600
    m = top > 0.05
    say("over 0.5, 1, 2, 3, 4 m:", [int((top > b).sum()) for b in (0.5, 1, 2, 3, 4)], " hardest turn, the worst of a hundred and the worst:", np.percentile(acc[:, m].max(0), [50, 99, 100]).round(), "before", np.percentile(acc0[:, m].max(0), [50, 99, 100]).round())
    # into the file
    mine = np.flatnonzero(big.max(0) > 0.004)
    gid = ids[mine]
    oid, off, t0, fps = J["ids"], J["off"], float(J["t0"]), float(J["fps"])
    new = gid[~np.isin(gid, oid)]
    if len(new):
        oid = np.concatenate([oid, new.astype(oid.dtype)])
        off = np.concatenate([off, np.zeros((len(off), len(new), 3), off.dtype)], 1)
    place = {int(a): b for b, a in enumerate(oid)}
    TT = t0 + np.arange(len(off)) / fps
    for m, i in zip(mine, gid):
        add = np.stack([np.interp(TT, T, out[:, m, k], left=0, right=0) for k in range(3)], 1)
        off[:, place[int(i)]] = np.clip(off[:, place[int(i)]] + np.round(add * 4000), -32767, 32767).astype(off.dtype)
    J.update(ids=oid, off=off)
    np.savez_compressed(OUT, **J)
    say("written", OUT, round(os.path.getsize(OUT) / 1e6, 1), "MB", len(new), "new")


if __name__ == "__main__":
    main()
