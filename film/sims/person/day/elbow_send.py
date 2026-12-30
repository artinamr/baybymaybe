from elbow_try import *
def look(tag, ts=(125.2, 125.6, 125.8)):
    o = []
    for t in ts:
        p = P.act(t); R, tt = P.globals_of(p); J = lambda n: R[g.i[n]] @ g.head[g.i[n]] + tt[g.i[n]]
        rd = D.send.last.arm_read("r")
        o.append("%g: elbow %.2f wrist %.2f shoulder %.2f reach %.2f bend %s" % (t, J("fore1_r")[2], J("hand_r")[2], J("arm1_r")[2], D.send.last.reach["r"], np.round(rd[6:], 0)))
    print(tag, "  |  ".join(o), flush=True)
if __name__ == "__main__": look("now         ")
for E in ((0.6, -0.5, -0.4), (0.7, -0.5, -0.3), (0.3, -0.5, -0.8)) if __name__ == "__main__" else ():
    D._touch.__defaults__ = (old[0], old[1], np.array(E), old[3]); clear()
    look("elbow %s" % (E,))
