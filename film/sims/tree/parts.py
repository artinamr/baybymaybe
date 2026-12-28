"""Takes the jacaranda apart: the wood by pieces, and one line for each leaf place. -> parts.npz"""
import json, sys, numpy as np
sys.path.append(r"C:\Nerodyn\tools\pylib")
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
D = "C:/Nerodyn/wt/farm/assets/models/jacaranda_tree/"
g = json.load(open(D + "jacaranda_tree.gltf")); buf = np.memmap(D + "jacaranda_tree.bin", np.uint8, "r")
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def acc(i):
    a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); c = NC[a["type"]]; t = CT[a["componentType"]]
    x = np.frombuffer(buf, t, a["count"] * c, o)
    return x.reshape(-1, c) if c > 1 else x
P = {}
for p in g["meshes"][0]["primitives"]:
    n = g["materials"][p["material"]]["name"].split("_")[-1]
    V = acc(p["attributes"]["POSITION"]).astype(np.float64); V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)      # z up
    UV = acc(p["attributes"]["TEXCOORD_0"]); I = acc(p["indices"]).reshape(-1, 3).astype(np.int64)
    q = np.round(V * 20000).astype(np.int64); q -= q.min(0); m = q.max(0) + 1
    u, inv = np.unique((q[:, 0] * m[1] + q[:, 1]) * m[2] + q[:, 2], return_inverse=True)
    J = inv[I]; e = np.concatenate([J[:, [0, 1]], J[:, [1, 2]]])
    k, lab = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(len(u), len(u))), directed=False)
    P[n] = dict(V=V, UV=UV, I=I, piece=lab[inv], k=k)
# --- the leaves: centre, foot (where it meets the wood), way it points, its flat side, length
L = P["leaves"]; V, lab, k = L["V"], L["piece"], L["k"]
n = np.bincount(lab, minlength=k); C = np.stack([np.bincount(lab, V[:, i], k) for i in range(3)], 1) / n[:, None]
d = V - C[lab]
cov = np.stack([np.bincount(lab, d[:, i] * d[:, j], k) for i in range(3) for j in range(3)], 1).reshape(-1, 3, 3) / n[:, None, None]
w, E = np.linalg.eigh(cov)
long, flat = E[:, :, 2], E[:, :, 0]
s = np.einsum("ij,ij->i", d, long[lab])
lo, hi = np.full(k, 1e9), np.full(k, -1e9); np.minimum.at(lo, lab, s); np.maximum.at(hi, lab, s)
A, B = C + long * lo[:, None], C + long * hi[:, None]
wood = np.concatenate([P["branches"]["V"], P["trunk"]["V"]]); T = cKDTree(wood)
da, ia = T.query(A, workers=-1); db, ib = T.query(B, workers=-1)
sw = db < da
foot = np.where(sw[:, None], B, A); tip = np.where(sw[:, None], A, B); way = tip - foot; ln = np.linalg.norm(way, axis=1)
near = np.minimum(da, db)
print("leaves", k, "length pct", np.percentile(ln, [1, 25, 50, 75, 99]).round(3), "foot to wood pct", np.percentile(near, [50, 90, 99]).round(3))
b = P["branches"]; bc = np.bincount(b["piece"][b["I"][:, 0]], minlength=b["k"])
bs = np.zeros(b["k"]); lo = np.full((b["k"], 3), 1e9); hi = -lo
np.minimum.at(lo, b["piece"], b["V"]); np.maximum.at(hi, b["piece"], b["V"]); bs = np.linalg.norm(hi - lo, axis=1)
print("branch pieces", b["k"], "size pct", np.percentile(bs, [1, 25, 50, 75, 90, 99, 100]).round(2)); o = np.argsort(-bc)
for q in (10, 50, 200, 1000, 5000): print("  first", q, "pieces hold", bc[o[:q]].sum(), "of", bc.sum(), "tris; smallest of them", bs[o[:q]].min().round(2), "m")
np.savez("C:/Nerodyn/story-film/tree/parts.npz", foot=foot, way=way, flat=flat, near=near, bV=b["V"].astype(np.float32), bI=b["I"].astype(np.int32), bUV=b["UV"].astype(np.float32), bP=b["piece"].astype(np.int32),
         tV=P["trunk"]["V"].astype(np.float32), tI=P["trunk"]["I"].astype(np.int32), tUV=P["trunk"]["UV"].astype(np.float32))
# --- a drawing from the front and the side, 40 px a metre
from PIL import Image, ImageDraw
S = 34
def draw(ax, nme):
    im = np.full((21 * S, 27 * S, 3), 255, np.float32)
    def put(X, col, a):
        i = ((20 - X[:, 2]) * S).astype(int); j = ((X[:, ax] + 13.5) * S).astype(int); ok = (i >= 0) & (i < im.shape[0]) & (j >= 0) & (j < im.shape[1])
        np.add.at(im, (i[ok], j[ok]), -np.array(col) * a)
    put(foot, (60, 90, 0), 0.35); put(P["branches"]["V"], (110, 130, 150), 0.10); put(P["trunk"]["V"], (110, 160, 170), 0.20)
    I = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); D_ = ImageDraw.Draw(I)
    for h in range(0, 21, 2): D_.line([(0, (20 - h) * S), (I.width, (20 - h) * S)], fill=(255, 200, 200)); D_.text((2, (20 - h) * S - 11), str(h), fill=(200, 0, 0))
    for x in range(-12, 13, 4): D_.line([((x + 13.5) * S, 0), ((x + 13.5) * S, I.height)], fill=(200, 220, 255)); D_.text(((x + 13.5) * S + 2, 2), str(x), fill=(0, 0, 200))
    return I
a, b_ = draw(0, "front"), draw(1, "side"); I = Image.new("RGB", (a.width * 2 + 10, a.height), (0, 0, 0)); I.paste(a, (0, 0)); I.paste(b_, (a.width + 10, 0)); I.save("C:/Nerodyn/story-film/tree/bones.png"); print(I.size)
