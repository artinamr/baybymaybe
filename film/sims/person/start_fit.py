"""
The start's own channels, on top of the stroke's: from the lunge to nothing,
the arms never longer than they are, no jerk. Writes "start" into the lab's
moves.npz (one row every tenth of a second). start_fit.py [draw]
"""
import sys
import start_lab as SL
from common import *
import timeline as TM

LAB = os.environ["NEW"] + "/data/person/moves.npz"
POSE = dict(p=(-0.06, -2.04, 0.74, 0, 6, 10), sp=(6, 12, -4), R=(45, 80), L=(-45, 80), fr=(0.24, -2.05, 0, -30, 0, 12), fl=("0.985", -2.32, 0, 30, -22, 3), nk=(13, 3, -4))
p = SL.make(**POSE)
SL.tell("lunge", SL.make.f)
P.LUNGE["l"] = tuple(float(x) for x in SL.make.feet["l"])
print("LUNGE l", P.LUNGE["l"])
W = [float(np.degrees(P.stroke(t))) % 180 for t in np.linspace(P.START_AT, P.START_AT + P.START_ROWS, 129)]
assert P.starts(), "the wheel does not start from rest here"
assert abs(W[0] - 45) < 0.1, W[0]
c0 = P.wave("helm", W[0] / 180)
c1 = c0.copy()
c1[:9] = [SL.make.p[0], SL.make.p[1] + 2.1, SL.make.p[2] - 0.902, *SL.make.p[3:], *POSE["sp"]]
c1[11:19] = [1.0, 1.0, 0.4, 0.4, 4, 4, 4, 4]
f = P._at_helm(W[0], c1, P.LUNGE)
nk = np.array(POSE["nk"], float) - f.now["nk"]
D = np.concatenate([c1 - c0, nk])
# how each part of it goes: (from, to) in seconds
WHEN = {"x": (0.55, 2.7), "y": (0.35, 2.3), "z": (0.6, 2.5), "turn": (0.3, 2.3), "spine": (0.35, 2.3), "arm": (0.2, 1.7), "neck": (0.3, 2.0)}
G = ["x", "y", "z"] + ["turn"] * 3 + ["spine"] * 3 + ["arm"] * 10 + ["neck"] * 3
T = np.linspace(0, 3.2, 33)
K = np.stack([D * np.array([1 - P.smooth(t, *WHEN[g]) for g in G]) for t in T])
fine = np.linspace(0, 3.2, 129)


def reaches(K):
    P._moves["start"] = K
    out = []
    for t in fine:
        P.start(P.START_AT + t)
        q = P.start.last
        out.append([q.reach["r"], q.reach["l"], q.reach["leg_r"], q.reach["leg_l"]] + [*(q.pos("arm1_r")), *(q.pos("arm1_l")), *(q.pos("hand_r")), *(q.pos("hand_l"))])
    return np.array(out)


# where an arm is too long for its handle, the body goes nearer: a little at a time, and evenly over the time around it
E = np.zeros((33, 3))
own = []
for th in W:
    P._at_helm(th, P.wave("helm", th / 180))
    q = P._at_helm(th, P.wave("helm", th / 180))
    own.append([q.reach["r"], q.reach["l"]])
most = np.maximum(np.array(own) + 0.0004, 0.9855)      # (the stroke's own arms are as long as this)
g = np.exp(-0.5 * (np.arange(-6, 7) / 2.6) ** 2)
g /= g.sum()
for it in range(60):
    K2 = K.copy()
    K2[:, :3] += E
    R = reaches(K2)
    d = np.zeros((129, 3))
    for i, (a, h) in enumerate(((4, 10), (7, 13))):
        v = R[:, h:h + 3] - R[:, a:a + 3]
        n = np.linalg.norm(v, axis=1, keepdims=True)
        over = np.maximum(R[:, i:i + 1] - most[:, i:i + 1] + 0.0008, 0)
        d += v / n * over * n
    worst = (R[:, :2] - most).max()
    if worst < 0.0002:
        break
    dk = np.stack([np.interp(T, fine, d[:, i]) for i in range(3)], 1)
    dk = np.stack([np.maximum.reduce([np.roll(np.abs(dk[:, i]), s) for s in (-1, 0, 1)]) * np.sign(np.stack([np.roll(dk[:, i], s) for s in (-1, 0, 1)]).sum(0)) for i in range(3)], 1)
    edge = np.array([P.smooth(x) for x in np.clip(np.minimum(T / 0.6, (3.2 - T) / 0.5), 0, 1)])[:, None]
    E += 1.1 * edge * np.stack([np.convolve(np.pad(dk[:, i], 6), g, "valid") for i in range(3)], 1)
print("passes", it, "worst arm over its most", round(worst, 4), "body moved at most", np.abs(E).max(0).round(3))
K2 = K.copy()
K2[:, :3] += E
K2[-1] = 0
R = reaches(K2)
print("  T    th   arms r l        legs r l")
for i in range(0, 129, 8):
    print(f"{fine[i]:.2f} {W[i]:5.0f}  ", R[i, :4].round(3))
# speeds and jerks of the pelvis and the head, beside the stroke's own
z = dict(np.load(LAB))
z["start"] = K2
np.savez_compressed(LAB, **z)
P._moves["start"] = K2
def track(ts, act):
    out = []
    for t in ts:
        p = act(t)
        out.append([P.joint(p, n) for n in ("pelvis", "spine1", "head", "arm1_r", "arm1_l", "hand_r", "hand_l", "foot_l", "foot_r")])
    return np.array(out)
ts = np.arange(P.START_AT, 0.6, 1 / 30)
X = track(ts, P.act)
v = np.linalg.norm(np.diff(X, axis=0), axis=2) * 30
a = np.linalg.norm(np.diff(X, 2, axis=0), axis=2) * 900
names = ("pelvis", "spine1", "head", "arm1_r", "arm1_l", "hand_r", "hand_l", "foot_l", "foot_r")
Y = track(np.arange(10, 13.4, 1 / 30), P.act)
va, aa = np.linalg.norm(np.diff(Y, axis=0), axis=2) * 30, np.linalg.norm(np.diff(Y, 2, axis=0), axis=2) * 900
for i, n in enumerate(names):
    print(f"{n:8} fastest {v[:, i].max():5.2f} m/s (stroke {va[:, i].max():5.2f})   sharpest {a[:, i].max():6.1f} m/s2 at {ts[a[:, i].argmax()]:.2f} (stroke {aa[:, i].max():6.1f})")

if "draw" in sys.argv:
    import strip as ST
    ims = []
    H = ST.Hung()
    for t in (-4.0, -3.7, -3.4, -3.1, -2.8, -2.5, -2.2, -1.9, -1.6, -1.3, -0.8, 0.0):
        p = P.act(t)
        ims.append(SL.view(p, float(np.degrees(TM.wheel(t))), res=(430, 430)))
    for t in (-4.0, -3.7, -3.4, -3.1, -2.8, -2.5, -2.2, -1.9, -1.6, -1.3, -0.8, 0.0):
        p = P.act(t)
        ims.append(SL.view(p, float(np.degrees(TM.wheel(t))), res=(430, 430), eye=(9.0, -3.0, 0.6)))
    print(vw.sheet(ims, 6, vw.OUT + "start_seq.png"))
