"""How much the folds change from one film frame to the next (in the rest pose, so the body's own motion is not in it)."""
import sys
import numpy as np
from t_person import fo, fg, P
fps = 30
spans = [tuple(float(x) for x in a.split(":")) for a in sys.argv[1:]] or [(76, 84), (147.5, 158)]
hung = fg["cloth"]["V"]
for a, b in spans:
    last, rows = None, []
    for k in range(int(a * fps), int(b * fps) + 1):
        t = k / fps
        v = fo.at(P.act(t).cloth, hung)
        if last is not None:
            d = np.linalg.norm(v - last, axis=1)
            rows.append((t, np.quantile(d, 0.5), np.quantile(d, 0.99), d.max()))
        last = v
    r = np.array(rows)
    print(f"{a} to {b}: change in one frame, mm: middle {np.median(r[:, 1]) * 1e3:.1f}, usual 99% {np.median(r[:, 2]) * 1e3:.1f}")
    for i in np.argsort(-r[:, 2])[:6]:
        print("   t=%.3f  half %.1f  99%% %.1f  most %.1f" % (r[i, 0], *(r[i, 1:] * 1e3)))
