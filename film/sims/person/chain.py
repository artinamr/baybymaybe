"""The clothes through the whole part, without a break: chain.py B (the start) | A (on from there: the wheel, letting go, the storm) | E (the lamp, the way out) | S (standing) | L (the letting go again, for the left sleeve)"""
import os
import sys
import time
import numpy as np
from sim import *
import timeline as TM
what = sys.argv[1]
ct.windll.kernel32.SetPriorityClass(ct.windll.kernel32.GetCurrentProcess(), 0x4000)          # after everything else on this machine
t0 = time.time()
S = Sim(sub=24, every=5)
say = lambda *a: print(*a, round(time.time() - t0), "s", flush=True)
FPS = 30
X, T = [], []


def rec(t):
    X.append((S.x - S.last[3]).astype(np.float32))
    T.append(t)


def save(name):
    np.save(WORK + f"new_{name}.npy", np.array(X)); np.save(WORK + f"new_{name}_t.npy", np.array(T))
    os.replace(WORK + f"new_{name}.npy", WORK + f"take_{name}.npy"); os.replace(WORK + f"new_{name}_t.npy", WORK + f"take_{name}_t.npy")
    say("SAVED", name, len(X), "from", round(T[0], 2), "to", round(T[-1], 2))
    X.clear(); T.clear()


def begin(x, v, pose):
    S.x[...] = x
    S.keep["v"][...] = v
    S.last = S.lastd = None
    S.frame(pose)


def tell(i, *a):
    if i % 50 == 0:
        say(*a, "deepest", round(S.s.rstat[0] * 1000, 1), "mm")


def half(name, i, at):
    """A copy on the way, each under a name of its own; never a reason to stop."""
    if i in at:
        try:
            np.save(WORK + f"half_{name}_{i}.npy", np.array(X)); np.save(WORK + f"half_{name}_{i}_t.npy", np.array(T))
        except OSError as e:
            say("no copy at", i, e)


def storm(t):
    """The air in the eye of the storm: it comes round with the tiles, in gusts, and lifts a little."""
    k = P.soft(t, 86.6, 88.6) * P.soft(t, 95.6, 92.4)
    if k <= 0:
        return None
    a = 0.95 * (t - 87.0) + 0.5 * np.sin(1.7 * t)
    d, e = np.array([-np.sin(a), np.cos(a), 0.0]), np.array([np.cos(a), np.sin(a), 0.0])
    g = 1.05 + 0.35 * np.sin(2.3 * t) + 0.25 * np.sin(5.1 * t + 1.0)

    def f(x):
        s = x @ d
        u = 1 + 0.45 * np.sin(5.5 * s - 8.0 * t + 1.7 * x[:, 2]) + 0.30 * np.sin(9.0 * (x @ e) + 4.0 * x[:, 2] - 11.0 * t)
        return k * g * (u[:, None] * (d * 0.95 + np.array([0, 0, 0.32])) + 0.25 * np.sin(7.0 * x[:, 2] + 6.0 * t)[:, None] * e)
    return f


def sea(t):
    """The evening air through the open door, from in front of them."""
    k = P.soft(t, 152.4, 156.0)
    if k <= 0:
        return None
    g = 0.55 + 0.16 * np.sin(1.3 * t) + 0.12 * np.sin(2.9 * t + 0.7)

    def f(x):
        u = 1 + 0.35 * np.sin(6.0 * x[:, 1] + 3.0 * x[:, 2] + 6.5 * t) + 0.25 * np.sin(8.0 * x[:, 0] - 5.0 * x[:, 2] + 4.0 * t)
        return k * g * u[:, None] * np.array([0.12, -0.95, 0.08])
    return f


if what == "B":
    # into the lunge they start in, and a while in it; then it gives
    assert P.starts(), "the wheel does not start from rest here"
    z = np.load(WORK + "dressed.npz")
    begin(z["x"], 0, REST)
    first = P.act(P.START_AT)
    for i in range(54):
        S.frame(P.mix(REST, first, P.smooth((i + 1) / 54)))
    for i in range(60):
        S.frame(first)
    say("ready")
    for i in range(int(round(-P.START_AT * FPS)) + 1):
        t = P.START_AT + i / FPS
        if i:
            S.frame(P.act(t))
        rec(t - P.START_AT)
        tell(i, "start", round(t, 2))
    save("start")
elif what == "A":
    # on from the last moment of the start, once round to forget where it came from, then the round that is kept
    Z = np.load(WORK + "take_start.npy", mmap_mode="r")
    pa, pb = P.act(-1 / FPS), P.act(0.0)
    begin(Z[-1].astype(float) + pb.root, ((Z[-1].astype(float) + pb.root) - (Z[-2].astype(float) + pa.root)) * FPS, pb)
    w, a0 = P.WHEEL_RATE, P.stroke(0.0) % np.pi
    n = int(round(np.pi / w * FPS))
    for i in range(1, 2 * n + 16):
        th = a0 + np.pi * i / n
        S.frame(P.helm(th))
        if i >= n:
            rec(th)
        tell(i, "helm", i)
    save("helm")
    TH0 = float(TM.wheel(TM.LET_GO))
    left = (TH0 - th) % np.pi
    m = max(1, int(np.ceil(left / w * FPS)))
    for i in range(1, m + 1):
        S.frame(P.helm(th + left * i / m))
    say("at the moment of letting go")
    for i in range(int((P.OFF["stand"] + 1.0) * FPS) + 1):
        t = i / FPS
        S.breeze = storm(TM.LET_GO + t)
        S.frame(P.act(TM.LET_GO + t))
        rec(t)
        tell(i, "off", round(TM.LET_GO + t, 2))
        half("off", i, (240, 400))
    save("off")
elif what == "A2":
    # the storm again from a copy on the way
    Z, zt = np.load(WORK + "part_off.npy"), np.load(WORK + "part_off_t.npy")
    k = len(zt) - 1
    ra, rb = P.act(TM.LET_GO + zt[k - 1]).root, P.act(TM.LET_GO + zt[k]).root
    p = P.act(TM.LET_GO + zt[k])
    S.x[...] = Z[k].astype(float) + rb
    S.keep["v"][...] = ((Z[k].astype(float) + rb) - (Z[k - 1].astype(float) + ra)) * FPS
    S.last = S.lastd = None
    S.breeze = None
    X, T = [Z[i] for i in range(k + 1)], [float(v) for v in zt]
    x0, v0 = S.x.copy(), S.keep["v"].copy()
    S.frame(p, sub=1)                   # (only to learn the body's place; the cloth is put back)
    S.x[...], S.keep["v"][...] = x0, v0
    say("from", round(TM.LET_GO + T[-1], 3))
    for i in range(k + 1, int((P.OFF["stand"] + 1.0) * FPS) + 1):
        t = i / FPS
        S.breeze = storm(TM.LET_GO + t)
        S.frame(P.act(TM.LET_GO + t))
        rec(t)
        tell(i, "off", round(TM.LET_GO + t, 2))
        half("off", i, (300, 400, 480))
    save("off")
elif what == "L":
    # the letting go once more, for another way of the left arm only: on from an early moment of the piece as it is, till the arms hang (left_patch.py mixes the sleeve in)
    Z, zt = np.load(WORK + "take_off.npy", mmap_mode="r"), np.load(WORK + "take_off_t.npy")
    k = 3
    ra, rb = P.act(TM.LET_GO + zt[k - 1]).root, P.act(TM.LET_GO + zt[k]).root
    p = P.act(TM.LET_GO + zt[k])
    x0 = Z[k].astype(float) + rb
    v0 = (x0 - (Z[k - 1].astype(float) + ra)) * FPS
    S.x[...], S.keep["v"][...] = x0, v0
    S.last = S.lastd = None
    S.breeze = None
    X, T = [Z[i] for i in range(k + 1)], [float(v) for v in zt[:k + 1]]
    S.frame(p, sub=1)                   # (only to learn the body's place; the cloth is put back)
    S.x[...], S.keep["v"][...] = x0, v0
    for i in range(k + 1, int(6.2 * FPS) + 1):
        t = i / FPS
        S.breeze = storm(TM.LET_GO + t)
        S.frame(P.act(TM.LET_GO + t))
        rec(t)
        tell(i, "left", round(TM.LET_GO + t, 2))
    save("left")
elif what == "E":
    # the way out, from the last easy seconds of standing (a little before P.END_AT, where this piece takes over)
    a = P.END_AT - 0.1
    z = np.load(WORK + "dressed.npz")
    begin(z["x"], 0, REST)
    first = P.act(a - 1.5)
    for i in range(42):
        S.frame(P.mix(REST, first, P.smooth((i + 1) / 42)))
    for i in range(45):
        S.frame(P.act(a - 1.5 + (i + 1) / FPS))
    say("in place")
    for i in range(int((160.3 - a) * FPS) + 1):
        t = a + i / FPS
        S.breeze = sea(t)
        if i:
            S.frame(P.act(t))
        rec(t)
        tell(i, "end", round(t, 2))
        half("end", i, (150, 300))
    save("end")
elif what == "S":
    # standing: starts from the folds the ending starts from, goes once round and a little over
    C = P.STAND_CYCLE
    Z, zt = np.load(WORK + "take_end.npy", mmap_mode="r"), np.load(WORK + "take_end_t.npy")
    a = float(zt[0])
    ph = (a - TM.LET_GO - P.OFF["stand"]) % C
    p = P.stand(ph)
    begin(Z[0].astype(float) + p.root, 0, p)
    for i in range(int((C + 1.35) * FPS) + 1):
        t = ph + i / FPS
        if i:
            S.frame(P.stand(t % C))
        rec(t)
        tell(i, "stand", i)
    save("stand")
say("done")
