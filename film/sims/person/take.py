"""One take: python take.py dress|helm|off|stand|lamp   (frames go to work/take_<name>.npy with their poses' times)"""
import os
import sys
import time
import numpy as np
from sim import *
import timeline as TM
what = sys.argv[1]
SUB = int(sys.argv[2]) if len(sys.argv) > 2 else 20
TH0 = float(TM.wheel(P.LET_GO)) if hasattr(P, "LET_GO") else float(TM.wheel(TM.LET_GO))
t0 = time.time()
S = Sim(sub=SUB, every=5)
say = lambda *a: print(*a, round(time.time() - t0), "s", flush=True)
if what == "dress":
    for i in range(40):
        S.frame(REST, k=0.30 + 0.70 * P.soft(i / 39), layers=0, grav=0.25, drag=6.0)
    say("grown")
    for i in range(36):
        S.frame(REST, grav=min(1.0, 0.25 + i / 15), drag=3.0)
    np.savez(WORK + "dressed.npz", x=S.x, v=S.keep["v"])
    say("dressed; deepest", S.s.rstat[0])
    C = REST.root - g.head[0] + np.array([0, 0.02, 0.80])
    ims = [S.look(C + P.unit(d) * 4.4, C, 25, (480, 720), REST) for d in ((0.35, -1, 0.12), (1, 0.1, 0.1), (-0.4, 1, 0.1))]
    print(vw.sheet(ims, 3, vw.OUT + "dress.png"))
    sys.exit()
z = np.load(WORK + "dressed.npz")
S.x[...] = z["x"]
S.keep["v"][...] = 0
S.last = None
S.frame(REST)
X, T = [], []


def go(first, n=42):
    for i in range(n):
        S.frame(P.mix(REST, first, P.smooth((i + 1) / n)))
    say("in place")


def rec(t):
    X.append((S.x - S.last[3]).astype(np.float32))
    T.append(t)


def save(name):
    np.save(WORK + f"take_{name}.npy", np.array(X))
    np.save(WORK + f"take_{name}_t.npy", np.array(T))
    say("saved", name, len(X))
    X.clear(); T.clear()


if what == "helm":
    # a turn to settle in, then the one that is kept (and a little more, to join its ends)
    w = P.WHEEL_RATE
    a0 = np.radians(10)
    go(P.helm(a0))
    n = int(round(np.pi / w * 30))
    for i in range(1, 2 * n + 16):
        th = a0 + np.pi * i / n
        S.frame(P.helm(th))
        if i >= n:
            rec(th)
        if i % 50 == 0:
            say(i)
    save("helm")
elif what == "off":
    w = P.WHEEL_RATE
    go(P.helm(TH0 - w * 1.0))
    for i in range(30):
        S.frame(P.helm(TH0 - w * (1 - (i + 1) / 30)))
    fps = 24
    for i in range(int(P.OFF["stand"] * fps) + 1 + 24):
        t = i / fps
        S.frame(P.act(TM.LET_GO + t), dt=1 / fps)
        rec(t)
        if i % 50 == 0:
            say(i)
    save("off")
elif what == "stand":
    # comes in the way the film does: from the end of the piece before, then twice round
    go(P.stand(0.0))
    fps = 30
    n = int(round(P.STAND_CYCLE * fps))
    for i in range(-75, n + 40):
        t = P.STAND_CYCLE * i / n
        S.frame(P.stand(t % P.STAND_CYCLE), dt=1 / fps)
        if i >= 0:
            rec(t)
        if i % 50 == 0:
            say(i, "deepest", round(S.s.rstat[0] * 1000, 1), "mm")
    save("stand")
elif what == "lamp":
    go(P.stand(0.0))
    for i in range(20):
        S.frame(P.stand(0.0))
    n = int(P.LAMP_TIME * 30)
    for i in range(n + 1):
        S.frame(P.lamp_off(i / n))
        rec(i / n)
    save("lamp")
    s = 0.0
    out0, k = True, 0
    # setting off, then three strides; the last is kept
    st = 2 * P.STEP
    while s < P.WALK0 + 3 * st + 0.3:
        v = P.PACE * (0.35 + 0.65 * P.soft(s, 0.0, 0.6))
        s0 = s
        s += v / 30
        if s0 < P.WALK0 <= s:
            rec(s0 / P.WALK0)
            save("walk0")
        S.frame(P.walk(s))
        if s < P.WALK0:
            rec(s / P.WALK0)
        elif s >= P.WALK0 + 2 * st:
            rec((s - P.WALK0) / st)
        k += 1
        if k % 50 == 0:
            say(k)
    save("walk")
elif what == "end":
    # from the last easy seconds to the way out, by the film's own clock
    a = 146.0
    go(P.act(a))
    for i in range(24):
        S.frame(P.act(a))
    n = int((160.3 - a) * 30)
    for i in range(n + 1):
        t = a + i / 30
        S.frame(P.act(t))
        rec(t)
        if i % 25 == 0:
            say(i, round(t, 2), "deepest", round(S.s.rstat[0] * 1000, 1), "mm")
        if i in (150, 300):
            np.save(WORK + "take_end_part.npy", np.array(X)); np.save(WORK + "take_end_part_t.npy", np.array(T))
    save("end")
say("done")
