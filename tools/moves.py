"""
HOW FAR EVERYTHING GOES BY ITSELF, as a picture. For a film picture and every point of it: where the thing that is
seen there goes in one sixtieth of a second, apart from what the camera does. Not guessed from the pictures: each
thing is named (one quick drawing in which every thing shows its number instead of its colour), and where it was a
moment before and will be a moment after is asked of the film itself.

    shot.py -- tool=moves out=DIR frames=0:9600     (sixtieths of a second; -240:0 is the way in; several: 1040:1700,4680:9600)
               deal=3/40                            (the fourth of forty equal parts)      every=12 (only those)
    shot.py -- tool=moves out=DIR times=43.8,68.8   (seconds; named in milliseconds)
    shot.py -- tool=moves out=DIR door=0:65         (the start screen: where everything goes while the lamp swings on by one picture)

<name>.m.png beside the picture's own name: 480 x 270, sixteen bits: how far it goes across (red) and down (green), in
points of a picture 1920 wide, right and down being more: 32768 + 64 a point; blue: how near it is, as in the depth picture
(to see that both saw the same thing). What the page does with it: tools/between.py.
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import bpy
import numpy as np
from mathutils import kdtree

import camera as CAM
import comp as C
import lib as L

L.TRY.setdefault("gulf.sea", "0")       # (the water outside the door is worked out anew for every picture: three seconds that nobody needs here)

H = 1 / 120
DW, DH = 480, 270
FAR_OFF = 0.8           # metres in a sixtieth of a second: nothing goes so fast (it was put somewhere else)

# ---- everything made of many copies remembers its arrays, and has a number for each copy
ALL = []
_init, _set = L.Copies.__init__, L.Copies.set


def init(self, name, source, n, coll=None):
    _init(self, name, source, n, coll)
    self.a = dict(pos=np.zeros((n, 3)), rot=np.tile([1.0, 0, 0, 0], (n, 1)), size=np.ones((n, 3)))
    self.stamp = 0
    self.first = ALL[-1].first + ALL[-1].n if ALL else 1
    ALL.append(self)
    self.me.attributes.new("num", "FLOAT", "POINT").data.foreach_set("value", (self.first + np.arange(n)).astype(np.float32))


def set_(self, pos=None, rot=None, size=None, id=None, tone=None, glow=None):
    for k, v in (("pos", pos), ("rot", rot), ("size", size)):
        if v is not None:
            self.a[k] = np.array(v, float).reshape(self.n, -1)
            self.stamp += 1
    _set(self, pos, rot, size, id, tone, glow)


L.Copies.__init__, L.Copies.set = init, set_
import door as DR       # noqa: E402  (after the two above)
import world as WD      # noqa: E402


def namer():
    """What everything is painted with: its number."""
    m = bpy.data.materials.new("name")
    m.use_nodes = True
    N, K = m.node_tree.nodes, m.node_tree.links.new
    N.clear()
    e, o, a = N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeOutputAOV")
    e.inputs["Strength"].default_value = 1             # (with none at all it would be no surface: one would see what is behind it too)
    K(e.outputs[0], o.inputs[0])
    a.aov_name = "who"
    c, i, n = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeObjectInfo"), N.new("ShaderNodeAttribute")
    n.attribute_type, n.attribute_name = "INSTANCER", "num"
    K(i.outputs["Object Index"], c.inputs[0])
    K(n.outputs["Fac"], c.inputs[1])
    K(c.outputs[0], a.inputs["Color"])
    return m


def turn(q):
    q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    w, x, y, z = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)


class Film:
    def __init__(self):
        L.reset()
        self.w = WD.World()
        self.no = {}
        self.sc = sc = L.cycles((DW, DH), 1, denoise=False)
        cy, vl = sc.cycles, bpy.context.view_layer
        cy.use_adaptive_sampling = cy.use_light_tree = False
        cy.max_bounces = cy.diffuse_bounces = cy.glossy_bounces = cy.transmission_bounces = cy.transparent_max_bounces = 0
        cy.pixel_filter_type, cy.filter_width = "BOX", 0.01
        vl.use_pass_z = True
        v = vl.aovs.add()
        v.name, v.type = "who", "COLOR"
        vl.material_override = namer()
        st = sc.render.image_settings
        st.media_type = "MULTI_LAYER_IMAGE"
        st.file_format, st.color_depth, st.exr_codec = "OPEN_EXR_MULTILAYER", "32", "ZIP"
        self.at = {}

    def names(self):
        """A number for every thing that is not one of many copies (new ones come as the film goes on)."""
        for o in bpy.data.objects:
            if o.type in ("MESH", "CURVE", "FONT", "SURFACE", "META") and o.name not in self.no:
                self.no[o.name] = len(self.no) + 1
                o.pass_index = self.no[o.name]
        self.by = {v: k for k, v in self.no.items()}

    def soft(self):
        """The things that change their shape: the person, and the new line's band as it comes up."""
        out = [o for o in bpy.data.objects if o.name.startswith("person ") and o.type == "MESH"]
        n = self.w.new
        if n is not None:
            out += [n.bando, n.threado, n.slot] + [x[0] for x in n.lips]
        return out

    def pose(self, t, fresh=False):
        """Where everything is at t (a second of the film; or ("door", 31.5), the lamp's place on the start screen)."""
        if not isinstance(t, tuple):
            t = round(t * 120) / 120
        if t in self.at and not fresh:
            return self.at[t]
        self.at.pop(t, None)
        self.w.pose(DR.T0 if isinstance(t, tuple) else t)
        if isinstance(t, tuple):
            DR.pose(self.w, t[1])
        m = bpy.data.objects.get("mist")                             # (what the pit fills with: as long as one sees through it, it isn't there)
        if m is not None and m.visible_camera != (self.w.hall.mist[2].default_value >= 0.5):
            m.visible_camera = not m.visible_camera
        bpy.context.view_layer.update()
        self.names()
        # (Arrays that have not been written since are the same ones: nothing is copied twice.)
        s = dict(cp={c.first: (c, dict(c.a), np.array(c.ob.matrix_world)) for c in ALL}, ob={o.name: np.array(o.matrix_world) for o in bpy.data.objects if o.name in self.no}, me={})
        for o in self.soft():
            v = np.zeros(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", v)
            m = s["ob"].get(o.name, np.eye(4))
            s["me"][o.name] = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        self.at = {k: v for k, v in list(self.at.items())[-3:]}
        self.at[t] = s
        return s

    def draw(self, t, tmp, door=False):
        c0 = time.time()
        if door:
            was, will, now = self.pose(("door", t - 0.5)), self.pose(("door", t + 0.5)), self.pose(("door", t), True)
            t = DR.T0
        else:
            was, will, now = self.pose(t - H), self.pose(t + H), self.pose(t, True)      # (the last one: it is drawn)
        cam = L.camera(*[tuple(x) if np.ndim(x) else x for x in CAM.at(t)])
        c1 = time.time()
        self.sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        c2 = time.time()
        img = C.read(tmp)
        os.remove(tmp)
        bpy.context.view_layer.update()
        who = next(v for k, v in img.items() if k.lower() == "who")
        if not np.array_equal(who[..., 3] > 1, np.zeros(who.shape[:2], bool)):
            raise RuntimeError("more than one surface to a point")
        z = next(v for k, v in img.items() if k.lower() in ("depth", "z"))[..., 0]
        cm = C.Cam(cam, DW, DH)
        rays = cm.rays(DW, DH)
        P = (cm.o + rays * np.minimum(z, 500)[..., None]).reshape(-1, 3).astype(float)
        a, b = np.rint(who[..., 0]).astype(int).ravel(), np.rint(who[..., 1]).astype(int).ravel()
        hit = z.ravel() < 400
        if "WHO" in os.environ:                                       # (WHO=400,225: what is seen there?)
            x, y = map(int, os.environ["WHO"].split(","))
            i = y * DW + x
            print("there:", self.by.get(int(a[i])), ALL[np.searchsorted([c.first for c in ALL], b[i], "right") - 1].me.name if b[i] else "", f"{z[y, x]:.2f} m away", flush=True)
        P0, P1 = P.copy(), P.copy()                                   # where it was, where it will be
        firsts = np.array([c.first for c in ALL])
        # the many copies
        i = np.nonzero(hit & (b > 0))[0]
        if len(i):
            k = np.searchsorted(firsts, b[i], "right") - 1
            for q in np.unique(k):
                c = ALL[q]
                if c.first not in was["cp"] or c.first not in will["cp"]:
                    continue
                j = i[k == q]
                n = b[j] - c.first
                if n.max() >= c.n:
                    print("odd", c.me.name, c.n, "asked for", n.max(), flush=True)
                    j, n = j[n < c.n], n[n < c.n]
                S = [s["cp"][c.first] for s in (was, now, will)]
                same = all(S[0][1][x] is S[2][1][x] for x in ("pos", "rot", "size")) and np.array_equal(S[0][2], S[2][2])
                if same:
                    continue
                M = []
                for _, r, m in S:
                    R = turn(r["rot"][n]) * r["size"][n][:, None, :]
                    A = np.einsum("ij,njk->nik", m[:3, :3], R)
                    M.append((A, r["pos"][n] @ m[:3, :3].T + m[:3, 3], np.abs(r["size"][n]).min(1)))
                ok = M[1][2] > 1e-3
                inv = np.zeros_like(M[1][0])
                inv[ok] = np.linalg.inv(M[1][0][ok])
                l = np.einsum("nij,nj->ni", inv, P[j] - M[1][1])
                g = [ok & (s > 1e-3) for _, _, s in (M[0], M[2])]
                for (A, o, s), to, h in ((M[0], P0, g[0]), (M[2], P1, g[1])):
                    to[j[h]] = (np.einsum("nij,nj->ni", A, l) + o)[h]
                # (One that goes from one set of copies to another is hidden in the first before, or in the second after: it came as it goes.)
                for a_, b_, h in ((P0, P1, g[1] & ~g[0]), (P1, P0, g[0] & ~g[1])):
                    a_[j[h]] = 2 * P[j[h]] - b_[j[h]]
        # everything else
        for q in np.unique(a[hit & (b == 0)]):
            name = self.by.get(int(q))
            if name is None:
                continue
            j = np.nonzero(hit & (b == 0) & (a == q))[0]
            if name in now["me"]:
                V = [s["me"].get(name) for s in (was, now, will)]
                if V[0] is None or V[2] is None or len(V[0]) != len(V[1]) or np.array_equal(V[0], V[2]):
                    continue
                T = kdtree.KDTree(len(V[1]))
                for n, v in enumerate(V[1]):
                    T.insert(v, n)
                T.balance()
                d = V[2] - V[0]
                for x in j:
                    f = T.find_n(P[x], 4)
                    u = np.array([1 / (r + 0.002) for _, _, r in f])
                    e = (d[[n for _, n, _ in f]] * u[:, None]).sum(0) / u.sum()
                    P0[x], P1[x] = P[x] - e / 2, P[x] + e / 2
                continue
            M = [s["ob"].get(name) for s in (was, now, will)]
            if M[0] is None or M[2] is None or np.allclose(M[0], M[2], atol=1e-9) or abs(np.linalg.det(M[1])) < 1e-12:
                continue
            l = (P[j] - M[1][:3, 3]) @ np.linalg.inv(M[1][:3, :3]).T
            P0[j], P1[j] = l @ M[0][:3, :3].T + M[0][:3, 3], l @ M[2][:3, :3].T + M[2][:3, 3]
        far = np.linalg.norm(P1 - P0, axis=1) > FAR_OFF
        P0[far], P1[far] = P[far], P[far]
        # on the picture, the camera held still
        def seen(X):
            v = (X - cm.o) @ cm.R
            d = np.maximum(-v[:, 2], 0.05)
            return np.stack([v[:, 0] / d / cm.tx * 960, -v[:, 1] / d / cm.ty * 540], 1)
        mv = (seen(P1) - seen(P0)).reshape(DH, DW, 2)
        self.took = (c1 - c0, c2 - c1, time.time() - c2)
        return np.clip(mv, -500, 500), np.rint(C.depth_code(z, DW) * 255) / 255


def main():
    A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
    OUT = os.path.abspath(A["out"])
    os.makedirs(OUT, exist_ok=True)
    if "times" in A:
        todo = [(f"{int(round(float(t) * 1000)):06d}".replace("-", "n"), float(t)) for t in A["times"].split(",")]
    elif "door" in A:
        a, b = map(int, A["door"].split(":"))
        todo = [(f"{i:05d}", i) for i in range(a, b)]
    else:
        todo = []
        for part in A["frames"].split(","):
            a, b = map(int, part.split(":")[:2])
            todo += [(f"{k:05d}" if k >= 0 else f"n{int(round(-k / 60 * 1000)):05d}", k / 60) for k in range(a, b, int(A.get("every", 1)))]
    if "deal" in A:
        i, n = map(int, A["deal"].split("/"))
        todo = todo[i * len(todo) // n:(i + 1) * len(todo) // n]
    s = time.time()
    f = Film()
    print(f"BUILT {time.time() - s:.0f}s, {len(todo)} pictures, {sum(c.n for c in ALL)} copies", flush=True)
    n, most, took = 0, float(A.get("most", 1e9)) * 60, []
    for name, t in todo:
        out = os.path.join(OUT, name + ".m.png")
        if os.path.exists(out):
            continue
        if time.time() - s > most:
            print("time is up", flush=True)
            break
        a = time.time()
        mv, near = f.draw(t, os.path.join(OUT, name + ".exr"), "door" in A)
        C.write(out, np.dstack([0.5 + (mv * 64 + 0.5) / 65535, near]).astype(np.float64), 16)
        m = np.hypot(mv[..., 0], mv[..., 1])
        n += 1
        took.append(f.took)
        if n < 4 or n % 60 == 0 or len(todo) < 40:
            print(f"MOVES {name}  moving {(m > 0.2).mean() * 100:.1f}%, at most {m.max():.1f}  {time.time() - a:.1f}s (asking, drawing, working out: {' '.join(f'{x:.1f}' for x in np.mean(took, 0))})", flush=True)
    print(f"DONE {n} in {time.time() - s:.0f}s", flush=True)


main()
