"""Other ways for the elbow (and a steeper hand) at the card: is the name free, how is the wrist bent, how high the elbow?"""
from namefree import *
old = D._touch.__defaults__
g = P.rig()
def show(tag, ts=(118.0, 118.3)):
    o = []
    for t in ts:
        p = P.act(t); h = hidden(t, p)[0].mean() * 100
        R, tt = P.globals_of(p); J = lambda n: R[g.i[n]] @ g.head[g.i[n]] + tt[g.i[n]]
        s, e, w = J("arm1_r"), J("fore1_r"), J("hand_r")
        rd = D.card.last.arm_read("r")
        o.append("%g: %2.0f%%  elbow %.2f wrist %.2f  bend %s" % (t, h, e[2], w[2], np.round(rd[6:], 0)))
    print(tag, "  |  ".join(o), flush=True)
def clear():
    for f in vars(D).values():
        if hasattr(f, "cache_clear"): f.cache_clear()
if __name__ == "__main__":
    show("now            ")
    for E in ((0.7, -0.5, -0.3), (0.85, -0.45, -0.1), (0.9, -0.4, 0.1), (0.9, -0.2, 0.3)):
        D._touch.__defaults__ = (old[0], old[1], np.array(E), old[3]); clear()
        show("elbow %s" % (E,))
