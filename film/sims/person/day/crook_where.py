"""Which points of the shirt make the lump at the elbow: along the arm and round it, and how far they stand off the sleeve round them.   crook_where.py t"""
from elbowpic import *
t = float(av[0]) if av else 118.3
V, F = fg["cloth"]["V"], fg["cloth"]["F"]
a, d = g.H("arm1_r"), g.H("fore1_r") - g.H("arm1_r"); e = g.H("hand_r") - g.H("fore1_r")
al = (V - a) @ d / (d @ d); fo_ = (V - g.H("fore1_r")) @ e / (e @ e)
arm = np.linalg.norm(V - (a + np.clip(al, 0, 1)[:, None] * d), axis=1)
print("upper arm", np.round(np.linalg.norm(d), 3), "fore", np.round(np.linalg.norm(e), 3), "dir", np.round(P.unit(d), 2), np.round(P.unit(e), 2))
c = np.asarray(cam_of(t), float); X = P.shapes(P.act(t), fo); Y = np.concatenate([X[k] for k in names])
p = P.act(t); R, tt = P.globals_of(p); h = R[g.i["fore1_r"]] @ g.head[g.i["fore1_r"]] + tt[g.i["fore1_r"]]
q = vw.Cam(c[:3], h, np.degrees(2 * np.arctan(0.42 / 2 / np.linalg.norm(h - c[:3]))), (440, 440))
r_ = vw.cast(q, Y, T); tid = r_[2]
im = tid.reshape(440, 440)
b = im[158:184, 205:235]                       # (where the lump stands in the sketch)
ids = np.unique(b[b >= 0]); ids = ids[part[ids] == names.index("cloth")]
v = np.unique(T[ids] - off["cloth"])
print(len(v), "points; rest x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (*np.percentile(V[v, 0], [2, 98]), *np.percentile(V[v, 1], [2, 98]), *np.percentile(V[v, 2], [2, 98])))
print("along upper arm %.2f..%.2f, along forearm %.2f..%.2f" % (*np.percentile(al[v], [2, 98]), *np.percentile(fo_[v], [2, 98])))
o = V - (g.H("fore1_r") + fo_[:, None] * e); ax = P.unit(e); u = P.unit(np.cross(ax, [0, 1.0, 0])); w = np.cross(ax, u)
an = np.degrees(np.arctan2(o @ w, o @ u)); print("round the arm (degrees; 0 =", np.round(u, 2), ", 90 =", np.round(w, 2), ")", np.round(np.percentile(an[v], [2, 25, 50, 75, 98])))
np.save("C:/Nerodyn/story-film/person/dev/day/crook_v.npy", v)
