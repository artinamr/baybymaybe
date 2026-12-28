"""Speed of head, hips, hands and feet over film time: speed_plot.py out.png t0 t1 [file.npz] [marks=5] [seen=1]"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
out, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
opt = dict(v.split("=", 1) for v in sys.argv[4:] if "=" in v)
f = next((v for v in sys.argv[4:] if v.endswith(".npz")), "C:/Nerodyn/story-film/person/work/motion.npz")
z = np.load(f)
T, X, N = z["t"], z["x"], [str(n) for n in z["names"]]
V = np.diff(X, axis=0) * 60
Tv = (T[1:] + T[:-1]) / 2
S = np.linalg.norm(V, axis=2)
A = np.diff(V, axis=0) * 60                 # at T[1:-1]
J = np.linalg.norm(np.diff(A, axis=0), axis=2)      # change of acceleration in a 60th, at Tv[1:-1]
WAS = None
if "was" in opt:
    w = np.load(opt["was"])
    assert np.allclose(w["t"], T) and [str(n) for n in w["names"]] == N
    WAS = np.linalg.norm(np.diff(w["x"], axis=0) * 60, axis=2)
SEEN = [(-4.0, -2.0), (6.0, 9.5), (44.25, 44.75), (70.7, 105.0), (118.0, 118.7), (143.0, 158.6)]
P = [("head", "Head"), ("pelvis", "Hips"), ("hand_l", "Left hand (wrist)"), ("hand_r", "Right hand (wrist)"), ("foot_l", "Left foot (ankle)"), ("foot_r", "Right foot (ankle)")]
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "axes.edgecolor": "#cfcfcb", "axes.linewidth": 1, "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
wide = float(opt.get("wide", 19))
fig, ax = plt.subplots(6, 1, figsize=(wide, 11.5), sharex=True, dpi=100)
m = (Tv >= a) & (Tv <= b)
n = int(opt.get("marks", 5))
for q, (k, name) in zip(ax, P):
    i = N.index(k)
    top = max(S[m, i].max() * 1.18, 0.02)
    if opt.get("seen", "1") == "1":
        off = [a] + [min(max(v, a), b) for s in SEEN for v in s] + [b]
        for u, v in zip(off[::2], off[1::2]):
            if v > u:
                q.axvspan(u, v, color="#f1f0ec", lw=0)
    lw = 2 if b - a < 40 else 1.1
    if WAS is not None:
        top = max(top, WAS[m, i].max() * 1.1)
        q.plot(Tv[m], WAS[m, i], color="#a3a29b", lw=lw, solid_joinstyle="round", label="before (the set of 22:16)")
    q.plot(Tv[m], S[m, i], color="#257de0", lw=lw, solid_joinstyle="round", label="now")
    q.set_ylim(0, top)
    q.set_xlim(a, b)
    q.grid(axis="y", color="#e6e5e0", lw=1)
    q.set_axisbelow(True)
    for s in ("top", "right", "left"):
        q.spines[s].set_visible(False)
    q.tick_params(length=0)
    q.set_title(name, loc="left", fontsize=12, fontweight="semibold", color="#191919", pad=4)
    q.set_ylabel("m/s")
    # the sharpest corners
    c, t = J[:, i], Tv[1:-1]
    g = np.where((t >= a) & (t <= b))[0]
    done = []
    for j in g[np.argsort(-c[g])]:
        if len(done) >= n or c[j] < float(opt.get("least", 1.0)):
            break
        if all(abs(t[j] - u) > (b - a) / 60 for u in done):
            done.append(t[j])
            y = np.interp(t[j], Tv, S[:, i])
            q.plot([t[j]], [y], "o", ms=8, mfc="#191919", mec="white", mew=2, zorder=5)
            q.annotate(f"{t[j]:.2f}  {c[j]:.0f}", (t[j], y), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=9.5, color="#666666")
ax[-1].set_xlabel("Film time in seconds. Dots: the sharpest corners (time, and by how many m/s² the acceleration changes within a 60th of a second). Shaded: the person is not in the picture.")
fig.suptitle(opt.get("title", f"How fast each part moves, {a:g} to {b:g} s"), x=0.01, ha="left", fontsize=15, fontweight="semibold")
if WAS is not None:
    ax[0].legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, frameon=False, fontsize=11, handlelength=1.6, borderaxespad=0.2)
fig.tight_layout(rect=(0, 0, 1, 0.985))
fig.savefig(out)
print(out)
