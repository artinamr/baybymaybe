"""What the recorded motion shows: still stretches, corners (sudden changes of acceleration), trembling. motion_look.py [file] [t0 t1]"""
import sys
import numpy as np
f = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".npz") else "C:/Nerodyn/story-film/person/work/motion.npz"
z = np.load(f)
T, X, N = z["t"], z["x"], [str(n) for n in z["names"]]
a = [float(v) for v in sys.argv[1:] if not v.endswith(".npz")]
SPANS = [tuple(a)] if a else [(-4, -2), (4, 10.5), (15.5, 21), (43.5, 46), (70, 81), (81, 87.5), (87.5, 106.5), (117.5, 119), (143, 149), (149, 151.5), (151.5, 158.8)]
V = np.gradient(X, 1 / 60, axis=0)
S = np.linalg.norm(V, axis=2)
A = np.diff(X, 2, axis=0) * 3600            # at T[1:-1]
J = np.linalg.norm(np.diff(A, axis=0), axis=2)      # a change of acceleration in a 60th, at T[1.5..]
for lo, hi in SPANS:
    m = (T >= lo) & (T <= hi)
    print(f"== {lo} to {hi}")
    # still: head, chest and hips all under 2 mm/s
    q = S[:, [N.index(n) for n in ("head", "spine5", "pelvis")]].max(1) < 0.002
    q &= m
    k = 0
    idx = np.where(q)[0]
    if len(idx):
        for r in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
            if len(r) >= 18:
                print(f"   head, chest and hips under 2 mm/s from {T[r[0]]:.2f} to {T[r[-1]]:.2f} ({len(r) / 60:.2f} s); hands then at most {S[r][:, [N.index('hand_l'), N.index('hand_r')]].max() * 1000:.1f} mm/s")
    for n in ("head", "spine5", "pelvis", "hand_l", "hand_r", "foot_l", "foot_r", "shin1_l", "shin1_r", "fore1_l", "fore1_r"):
        i = N.index(n)
        t = T[1:-2] + 0.5 / 60
        g = (t >= lo) & (t <= hi)
        if not g.any():
            continue
        c = J[g, i]
        tt = t[g]
        top = []
        for k in np.argsort(-c):
            if all(abs(tt[k] - u) > 0.08 for u, _ in top):
                top.append((tt[k], c[k]))
            if len(top) == 4:
                break
        print(f"   {n:8s} fastest {S[m, i].max():5.2f} m/s; usual change of acceleration in a 60th {np.median(c):5.2f}, largest", ", ".join(f"{c_:.1f} at {t_:.2f}" for t_, c_ in top), "m/s2")
