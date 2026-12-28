"""
What the broken end's simulation starts from: the jobs that go over before Sam's, and Sam's.
    blender -b -P film/sims/ends.py -- <out.npz> <spin x> <more spin y> <spin z> <vy>
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np

import lib as L
import lost
import oldpaths as OP
import sam as SM
import timeline as TM

T0, T1 = 57.5, 66.5


def start(wx=0.0, wy=0.0, wz=0.0, vy=0.0, seed=3):
    """`wx, wy, wz, vy`: the little that Sam's tile has of its own as it leaves the edge."""
    tt = np.linspace(56, 66, 20001)
    ph = TM.phase(tt)
    P, Q, V, W, when, slot = [], [], [], [], [], []
    end = OP.RAMP.len - 0.02
    rng = np.random.default_rng(seed)
    for k in range(33, SM.SLOT_B):
        s = -7.6 + ph - 0.85 - k * TM.PITCH - 18.8
        if s[0] > end:
            continue
        t = float(np.interp(end, s, tt))
        if t < T0 + 0.2:
            continue
        v = float(np.interp(t, tt[1:], np.diff(s) / np.diff(tt)))
        p, q = OP.ride(OP.RAMP, end)
        P.append(p), Q.append(q), V.append((v, rng.normal(0, 0.05), 0)), W.append((rng.normal(0, 0.15), 1.9 + rng.normal(0, 0.2), rng.normal(0, 0.15)))
        when.append(t), slot.append(k)
    # Sam's, last.
    e = 1 / 240
    p0, q0, a0 = SM.teeter(SM.DROP - SM.TIP - e)
    p1, q1, a1 = SM.teeter(SM.DROP - SM.TIP)
    P.append(p1), Q.append(q1), V.append((p1 - p0) / e + np.array([0.12, vy, 0])), W.append((wx, (a1 - a0) / e + wy, wz)), when.append(SM.DROP), slot.append(SM.SLOT_B)
    hp, hq = lost.heap()
    bp, bq = lost.beside_heap()
    P_, Q_ = np.concatenate([hp, bp]), np.concatenate([hq, bq])
    # What may be knocked about: the ones on top, round where they come down.
    d = np.hypot(hp[:, 0] - 28.3, hp[:, 1] - 0.3)
    over = np.array([((np.hypot(P_[:, 0] - p[0], P_[:, 1] - p[1]) < 0.3) & (P_[:, 2] > p[2] + 0.05)).sum() for p in hp])
    loose = np.flatnonzero((d < 2.0) & (over < 2))
    boxes = np.array([[26.9, 0.75, 4.55, 0.9, 0.62, 0.20], lost.DECK])
    return dict(pos=np.array(P), rot=np.array(Q), vel=np.array(V), spin=np.array(W), when=np.array(when), t0=T0, t1=T1, mu=0.75, boxes=boxes, slots=np.array(slot),
                still_pos=P_, still_rot=Q_, loose=loose, index=np.arange(len(hp)), hole=np.array([lost.HEAP_X - 5.6, lost.HEAP_X + 5.6, -6.4, 7.2]))


if __name__ == "__main__":
    a = L.argv()
    np.savez(a[0], **start(*map(float, a[1:5])))
