"""Composing the start: postures at the wheel, seen from the start screen's own camera. start_lab.py out file"""
import sys
import numpy as np
from common import *
import strip as ST
r = np.radians
CAM = ST.cam_at(-4.0)


def clock(a, R=P.HAND_R):
    return P.HUB + R * np.array([np.sin(r(a)), 0, np.cos(r(a))])


def arm_try(f, s, h, e, sh):
    k = 1 if s == "r" else -1
    a, psi = r(h[0]), r(h[1])
    out = np.array([np.sin(a), 0, np.cos(a)]) * (h[2] if len(h) > 2 else 1)
    tan = np.array([np.cos(a), 0, -np.sin(a)])
    palm = np.cos(psi) * np.array([0, 1.0, 0]) - k * np.sin(psi) * tan
    W, H = P.on_bar(s, clock(h[0]), out, palm)
    f.arm(s, W, H, np.array([k * e[0], e[1], e[2]]), up=sh[0], fwd=sh[1])
    return f, W


def lean(f):
    """How the body stands over its feet: share of the way from the left foot to the right."""
    c = f.pos("spine3")
    return round(float((c[0] - make.feet["l"][0]) / (make.feet["r"][0] - make.feet["l"][0])), 2)


def make(p, sp, R, L, fr, fl, gaze=None, nk=None, er=(1.0, -0.4, -0.7), el=(1.0, -0.4, -0.7), sr=(4, 4), sl=(4, 4), gr=1.0, gl=1.0):
    """p: pelvis (x, y, height, yaw, tilt, roll); R, L: (clock angle of the handle, palm turn); fr fl: feet (x, y, up, yaw, roll, knee out)."""
    # (the body goes where both hands can truly hold)
    p = list(p)
    for _ in range(40):
        f = P.Fig()
        f.pelvis((p[0], p[1], P.FLOOR + P.rig().sole + p[2]), *p[3:])
        f.spine(*sp)
        d = np.zeros(3)
        for s, h in (("r", R), ("l", L)):
            hold_, W = arm_try(f, s, h, er if s == "r" else el, sr if s == "r" else sl)
            q = W - f.pos(f"arm1_{s}")
            n = np.linalg.norm(q)
            d += q / n * max(n - 0.985 * n / f.reach[s], 0) * 0.6
        if np.linalg.norm(d) < 2e-4:
            break
        for i in range(3):
            p[i] += d[i]
    make.p = p
    f = P.Fig()
    f.pelvis((p[0], p[1], P.FLOOR + P.rig().sole + p[2]), *p[3:])
    f.spine(*sp)
    for s, h, e, sh in (("r", R, er, sr), ("l", L, el, sl)):
        arm_try(f, s, h, e, sh)
        f.fingers(s, *P._told(P.GRIP))
    for q, v in (("r", fr), ("l", fl)):
        if isinstance(v[0], str):
            # (as far out as the leg is long: "0.985" of its length)
            want, k = float(v[0]), (1 if q == "r" else -1)
            a, b = 0.0, 1.3
            for _ in range(30):
                m = (a + b) / 2
                f.foot(q, (k * m + make.p[0], *v[1:]))
                a, b = (m, b) if f.reach["leg_" + q] < want else (a, m)
            v = (k * a + make.p[0], *v[1:])
        f.foot(q, v)
        make.feet[q] = v
    if nk is not None:
        f.neck(*nk)
    else:
        g = P.HUB if gaze is None else np.array(gaze, float)
        f.gaze(g - f.pos("head") - [0, 0.06, 0.08], 0.7, limit=(40, 35, 50))
    make.f = f
    make.lean = lean(f)
    return f.done()


def tell(name, f):
    print(name, "pelvis", np.round(make.p[:3], 3), "feet", [round(float(make.feet[q][0]), 2) for q in "lr"], "over", make.lean, "reach", {k: round(float(v), 3) for k, v in f.reach.items()}, "| wrists R", np.round(f.arm_read("r")[-4:]).tolist(), "L", np.round(f.arm_read("l")[-4:]).tolist())


def view(p, th, res=(620, 620), fov=None, tall=2.6, eye=None):
    c = np.array([0.05, -1.95, P.FLOOR + 1.08])
    e = CAM[:3] if eye is None else c + np.array(eye, float)
    d = np.linalg.norm(e - c)
    s = P.shapes(p, ST.Hung())
    pp = [(s[n], ST.fg[n]["F"]) for n in ST.fg] + [(v, f, (0.16, 0.10, 0.06)) for v, f in ST.wheel(th)]
    return vw.draw(vw.Cam(e, c, np.degrees(2 * np.arctan(tall / 2 / d)), res), pp, lamp=(0.0, -2.6, 6.2), lampat=(0, -2.0, 1.6), key=2.4, shadow=1000, amb=0.10)


make.feet = {}

if __name__ == "__main__":
    ims, keep = [], {}
    ns = dict(np=np, P=P)
    for name, kw in eval(open(sys.argv[2]).read(), ns).items():
        th = kw.pop("th")
        p = make(**kw)
        tell(name, make.f)
        k = name.split()[0]
        keep[k + "_root"], keep[k + "_q"], keep[k + "_th"] = p.root, p.q, th
        ims.append(view(p, th))
        ims.append(view(p, th, res=(620, 620), eye=(9.0, -3.0, 0.6)))
    np.savez("C:/Nerodyn/story-film/person/work/start_poses.npz", **keep)
    print(vw.sheet(ims, 4, vw.OUT + sys.argv[1]))
