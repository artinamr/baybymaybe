"""One small binary for a set of models: a JSON head, then each node's vertices
and triangles, gzipped (components/story/film/pack.ts reads it)."""
import gzip, json, struct
import numpy as np
from kit import NAMES, PAL

def pack(path, models):
    head, blobs, off = {}, [], 0
    def put(a):
        nonlocal off
        b = a.tobytes(); b += b"\0" * (-len(b) % 4); r = [off, len(a.ravel())]; blobs.append(b); off += len(b); return r
    for name, nodes in models.items():
        for node, d in nodes.items():
            p = d["p"]; lo, hi = p.min(0), p.max(0); size = np.maximum(hi - lo, 1e-6)
            q = np.round((p - lo) / size * 65535).astype(np.uint16)
            n = np.round(d["n"] * 127).astype(np.int8)
            ao = np.round(np.clip(d["ao"], 0, 1) * 63).astype(np.uint8)
            rec = np.concatenate([q.astype(np.int32), n.astype(np.int32), ao[:, None].astype(np.int32), d["m"][:, None].astype(np.int32)], 1)
            u, first, inv = np.unique(rec, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
            # Drop the slivers, and keep the vertices in the order the triangles use them.
            t = inv.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
            order, idx = np.unique(t.ravel(), return_index=True); rank = np.argsort(idx); remap = np.empty(len(u), int); remap[order[rank]] = np.arange(len(order))
            u = u[order[rank]]; t = remap[t]
            # Planes, each as steps from the one before: they pack far smaller.
            def delta(a, k): return np.diff(a.astype(np.int64), axis=0, prepend=np.zeros((1, a.shape[1]), np.int64)).astype(k)
            h = dict(lo=[round(float(c), 5) for c in lo], size=[round(float(c), 5) for c in size], o=[float(c) for c in d["o"]], v=len(u), i=len(t) * 3,
                     p=put(delta(u[:, :3], np.uint16).T.copy()), n=put(delta(u[:, 3:6], np.int8).T.copy()), a=put(u[:, 6].astype(np.uint8)), m=put(u[:, 7].astype(np.uint8)))
            f = t.ravel(); h["f"] = put(np.diff(f, prepend=0).astype(np.int32 if len(u) > 32000 else np.int16)); h["w"] = len(u) > 32000
            head[f"{name}/{node}"] = h
    j = json.dumps(dict(mats=[[*[round(c, 4) for c in PAL[n][0]], *PAL[n][1:4]] for n in NAMES], nodes=head), separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    raw = struct.pack("<I", len(j)) + j + b"".join(blobs)
    z = gzip.compress(raw, 9, mtime=0); open(path, "wb").write(z)
    print(path, "nodes", len(head), "verts", sum(h["v"] for h in head.values()), "tris", sum(h["i"] for h in head.values()) // 3, "kB", len(z) // 1024)

def pack_figure(path, z):
    v, g = z["v"], z["grip"]; lo = np.minimum(v.min(0), g.min(0)); size = np.maximum(v.max(0), g.max(0)) - lo
    f = z["f"]; order, idx = np.unique(f.ravel(), return_index=True); rank = np.argsort(idx); keep = order[rank]
    remap = np.empty(len(v), int); remap[keep] = np.arange(len(keep)); f = remap[f]
    q = lambda a: np.round((a[keep] - lo) / size * 65535).astype(np.uint16)
    moved = np.where(np.abs(g - v).max(1)[keep] > 2e-4)[0]
    blobs, off = [], 0
    def put(a):
        nonlocal off
        b = a.tobytes(); b += b"\0" * (-len(b) % 4); r = [off, len(a.ravel())]; blobs.append(b); off += len(b); return r
    n8 = lambda a: np.round(a[keep] * 127).astype(np.int8)
    J = json.loads(str(z["joints"]))
    J = {k: [round(c, 4) for c in a] for k, a in J.items() if k in ("pelvis", "spine-4", "spine-2", "neck", "head", "palm-l", "palm-r") or k[2:] in ("clavicle", "shoulder", "elbow", "hand", "upper-leg", "knee", "ankle", "finger-3-1", "toe-2-1")}
    h = dict(lo=[float(c) for c in lo], size=[float(c) for c in size], v=len(keep), bones=[str(b) for b in z["bones"]], joints=J,
             p=put(q(v).T.copy()), n=put(n8(z["n"]).T.copy()), a=put(np.round(z["ao"][keep] * 255).astype(np.uint8)),
             bi=put(z["bi"][keep].astype(np.uint8)), bw=put(np.round(z["bw"][keep] * 255).astype(np.uint8)),
             gi=put(moved.astype(np.uint16)), gp=put(q(g)[moved].T.copy()), gn=put(n8(z["gn"])[moved].T.copy()), f=put(f.ravel().astype(np.uint16)))
    j = json.dumps(h, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    raw = gzip.compress(struct.pack("<I", len(j)) + j + b"".join(blobs), 9, mtime=0); open(path, "wb").write(raw)
    print(path, "verts", len(keep), "tris", len(f), "kB", len(raw) // 1024)

if __name__ == "__main__":
    # python pack.py <dir of .npz files> <public/story>
    import sys, os
    src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    models = {}
    for name in ("belts", "phone", "inbox", "press", "end", "wheel", "over", "nphone", "bubble", "sheet", "shelf", "desk", "post"):
        z = np.load(f"{src}/{name}.npz"); m = {}
        for key in z.files: node, a = key.split("|"); m.setdefault(node, {})[a] = z[key]
        models[name] = m
    pack(f"{out}/line.bin", models)
    pack_figure(f"{out}/figure.bin", np.load(f"{src}/figure.npz"))
