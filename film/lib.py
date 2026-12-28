"""
THE FILM'S TOOLBOX (Blender 5.3, Cycles). Geometry from numpy, instancing by
the thousand, node materials written as short expressions, and the render
settings. No keyframes anywhere: the film is a function of its frame number,
and shot.py sets everything for a frame, then renders it.

Units are metres, Z is up. The line runs along +X, the camera looks towards
+Y, the back wall stands at +Y.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get("FILM_ASSETS", os.path.join(HERE, "..", "assets"))


# --------------------------------------------------------------------------
# the scene
# --------------------------------------------------------------------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


# --------------------------------------------------------------------------
# meshes from arrays
# --------------------------------------------------------------------------
def mesh_from(name, verts, faces, uvs=None, smooth=True, mats=(), mat_index=None):
    """verts (n,3); faces: list of index lists, or an (m,3|4) array; uvs per loop (l,2)."""
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, dtype=np.float32)
    if isinstance(faces, np.ndarray):
        k = faces.shape[1]
        loops = faces.astype(np.int32).ravel()
        starts = np.arange(0, len(loops), k, dtype=np.int32)
        me.vertices.add(len(verts))
        me.vertices.foreach_set("co", verts.ravel())
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.add(len(starts))
        me.polygons.foreach_set("loop_start", starts)
        me.update(calc_edges=True)
    else:
        me.from_pydata([tuple(v) for v in verts.tolist()], [], [list(map(int, f)) for f in faces])
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.asarray(uvs, dtype=np.float32).ravel())
    for m in mats:
        me.materials.append(m)
    if mat_index is not None:
        me.polygons.foreach_set("material_index", np.asarray(mat_index, dtype=np.int32))
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.validate()
    me.update()
    return me


def obj(name, me, coll=None, mat=None):
    ob = bpy.data.objects.new(name, me)
    if mat is not None:
        if len(me.materials) == 0:
            me.materials.append(mat)
        else:
            me.materials[0] = mat
    return link(ob, coll)


def rounded_rect(w, h, r, seg=8):
    """The outline of a rounded rectangle, counter-clockwise, centred (n,2)."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


def slab(name, w, h, d, r=0.05, bevel=0.012, seg=8, bseg=4, crown=0.0, mats=(), side_mat=0):
    """
    A slab with rounded corners and a rounded edge, face in the XZ plane
    looking to -Y (towards the camera), centred. `crown` swells the face a
    little, the way a glazed tile does. UV: the face is 0..1 on both sides.
    """
    prof = []  # (inset, y)
    for i in range(bseg + 1):
        a = (math.pi / 2) * i / bseg
        prof.append((bevel * (1 - math.sin(a)), -d / 2 + bevel * (1 - math.cos(a)) if False else -d / 2 + bevel * (1 - math.cos(a))))
    # front rounding goes from the face (inset=bevel) to the side (inset=0)
    front = [(bevel * (1 - math.sin(math.pi / 2 * i / bseg)), -d / 2 + bevel * (1 - math.cos(math.pi / 2 * i / bseg))) for i in range(bseg + 1)]
    back = [(ins, -y) for ins, y in reversed(front)]
    rings = front + back
    verts, faces, uv, mi = [], [], [], []
    n = None
    for ins, y in rings:
        o = rounded_rect(w - 2 * ins, h - 2 * ins, max(r - ins, 1e-4), seg)
        n = len(o)
        for x, z in o:
            verts.append((x, y, z))
    R = len(rings)

    def uvof(x, z):
        return (x / w + 0.5, z / h + 0.5)

    for i in range(R - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, e = a + n, b + n
            f = (a, b, e, c)
            faces.append(f)
            mi.append(side_mat)
            for k in f:
                uv.append(uvof(verts[k][0], verts[k][2]))
    # caps: rings shrinking to the middle, so the crown has points to lift
    def cap(base, sgn):
        prev = list(range(base, base + n))
        steps = 5 if crown else 1
        ring0 = [verts[k] for k in prev]
        for s in range(1, steps + 1):
            t = s / steps
            if s == steps:
                ci = len(verts)
                y0 = ring0[0][1]
                verts.append((0, y0 + sgn * -1 * crown if False else y0 - sgn * 0 + (-crown if sgn > 0 else crown), 0))
                for j in range(n):
                    f = (prev[(j + 1) % n], prev[j], ci) if sgn > 0 else (prev[j], prev[(j + 1) % n], ci)
                    faces.append(f)
                    mi.append(0)
                    for k in f:
                        uv.append(uvof(verts[k][0], verts[k][2]))
            else:
                cur = []
                k1 = 1 - t
                lift = crown * (1 - k1 * k1)
                for x, y, z in ring0:
                    cur.append(len(verts))
                    verts.append((x * k1, y + (-lift if sgn > 0 else lift), z * k1))
                for j in range(n):
                    a, b = prev[j], prev[(j + 1) % n]
                    c, e = cur[j], cur[(j + 1) % n]
                    f = (b, a, c, e) if sgn > 0 else (a, b, e, c)
                    faces.append(f)
                    mi.append(0)
                    for k in f:
                        uv.append(uvof(verts[k][0], verts[k][2]))
                prev = cur

    cap(0, 1)
    cap((R - 1) * n, -1)
    me = mesh_from(name, verts, faces, uv, True, mats, mi)
    return me


def lathe(name, prof, seg=48, axis="Z", mats=(), caps=False, smooth=True):
    """Spin a profile [(radius, height)...] round an axis."""
    prof = np.asarray(prof, dtype=float)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    m = len(prof)
    V = np.zeros((m * seg, 3))
    for i, (r, h) in enumerate(prof):
        V[i * seg:(i + 1) * seg, 0] = r * c
        V[i * seg:(i + 1) * seg, 1] = r * s
        V[i * seg:(i + 1) * seg, 2] = h
    if axis == "X":
        V = V[:, [2, 0, 1]]
    elif axis == "Y":
        V = V[:, [1, 2, 0]]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(seg), indexing="ij")
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j], 1)
    return mesh_from(name, V, F, None, smooth, mats)


def tube(name, path, radius, seg=12, closed=False, mats=()):
    """A round bar along a path of points; radius a number or one per point."""
    P = np.asarray(path, dtype=float)
    n = len(P)
    R = np.full(n, radius, dtype=float) if np.isscalar(radius) else np.asarray(radius, dtype=float)
    if closed:
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    up = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([0, 1.0, 0])
    N = np.zeros_like(P)
    v = np.cross(T[0], up)
    v /= np.linalg.norm(v)
    N[0] = v
    for i in range(1, n):
        v = N[i - 1] - T[i] * np.dot(N[i - 1], T[i])
        N[i] = v / (np.linalg.norm(v) + 1e-12)
    B = np.cross(T, N)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = (P[:, None, :] + R[:, None, None] * (np.cos(a)[None, :, None] * N[:, None, :] + np.sin(a)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    m = n if closed else n - 1
    i, j = np.meshgrid(np.arange(m), np.arange(seg), indexing="ij")
    i, j = i.ravel(), j.ravel()
    i2 = (i + 1) % n
    F = np.stack([i * seg + j, i * seg + (j + 1) % seg, i2 * seg + (j + 1) % seg, i2 * seg + j], 1)
    faces = F
    if not closed:
        faces = [list(f) for f in F.tolist()] + [list(range(seg))[::-1], [(n - 1) * seg + k for k in range(seg)]]
    return mesh_from(name, V, faces, None, True, mats)


def extrude(name, outline, depth, bevel=0.0, bseg=3, holes=(), mats=(), axis="Y", smooth=True):
    """A flat shape (outline in XZ, with holes) given a thickness along Y, its edges rounded."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    for ring in [outline, *holes]:
        sp = cu.splines.new("POLY")
        sp.points.add(len(ring) - 1)
        for i, (x, z) in enumerate(ring):
            sp.points[i].co = (x, z, 0, 1)
        sp.use_cyclic_u = True
    cu.extrude = max(depth / 2 - bevel, 0.0)
    cu.bevel_depth = bevel
    cu.bevel_resolution = bseg
    cu.offset = -bevel
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    # curve XY plane -> our XZ plane
    R = Matrix.Rotation(math.pi / 2, 4, "X")
    if axis == "Z":
        R = Matrix.Identity(4)
    elif axis == "X":
        R = Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    me.transform(R)
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    if smooth:
        autosmooth(me, 32)
    return me


def autosmooth(me, deg=30):
    """Smooth shading with hard edges past an angle (as custom normals, so no modifier is needed)."""
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.set_sharp_from_angle(angle=math.radians(deg))


def box(name, sx, sy, sz, bevel=0.0, seg=3, mats=()):
    """A box with rounded edges, centred."""
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=0.7, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    autosmooth(me, 40)
    return me


def join(name, parts, mats=None):
    """
    Several meshes in one: parts = [(mesh, matrix)] or [(mesh, matrix, material)].
    Keeps each part's own materials.
    """
    import bmesh

    out = bpy.data.meshes.new(name)
    bm = bmesh.new()
    slots = []
    for p in parts:
        me, M = p[0], p[1]
        m2 = me.copy()
        m2.transform(M)
        if M.determinant() < 0:
            m2.flip_normals()
        if len(p) > 2 and p[2] is not None:
            m2.materials.clear()
            m2.materials.append(p[2])
        remap = []
        for m in m2.materials:
            if m not in slots:
                slots.append(m)
            remap.append(slots.index(m))
        if remap:
            idx = np.zeros(len(m2.polygons), dtype=np.int32)
            m2.polygons.foreach_get("material_index", idx)
            idx = np.asarray(remap, dtype=np.int32)[np.minimum(idx, len(remap) - 1)]
            m2.polygons.foreach_set("material_index", idx)
        bm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
    bm.to_mesh(out)
    bm.free()
    for m in slots:
        out.materials.append(m)
    out.update()
    return out


def T(x=0, y=0, z=0):
    return Matrix.Translation((x, y, z))


def Rx(d):
    return Matrix.Rotation(math.radians(d), 4, "X")


def Ry(d):
    return Matrix.Rotation(math.radians(d), 4, "Y")


def Rz(d):
    return Matrix.Rotation(math.radians(d), 4, "Z")


def S(x, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return Matrix.Diagonal((x, y, z, 1))


# --------------------------------------------------------------------------
# thousands of copies
# --------------------------------------------------------------------------
class Copies:
    """
    Many copies of one mesh, placed by arrays and moved by writing the arrays
    again: a cloud of points carrying a turn, a size and a number each, and
    one geometry node group that puts the mesh on them. The shader reads the
    numbers with an Attribute node ("id", "tone", "glow") set to Instancer.
    """

    def __init__(self, name, source, n, coll=None):
        self.n = n
        me = bpy.data.meshes.new(name)
        me.vertices.add(n)
        for a, kind in (("rot", "QUATERNION"), ("size", "FLOAT_VECTOR"), ("id", "FLOAT"), ("tone", "FLOAT"), ("glow", "FLOAT")):
            me.attributes.new(a, kind, "POINT")
        me.attributes["size"].data.foreach_set("vector", np.ones(n * 3, dtype=np.float32))
        self.me = me
        self.ob = obj(name, me, coll)
        src = bpy.data.objects.new(name + ".src", source)
        self.src = src
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N = ng.nodes
        gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
        oi = N.new("GeometryNodeObjectInfo")
        oi.inputs["Object"].default_value = src
        oi.inputs["As Instance"].default_value = True
        ip = N.new("GeometryNodeInstanceOnPoints")
        ar = N.new("GeometryNodeInputNamedAttribute")
        ar.data_type = "QUATERNION"
        ar.inputs["Name"].default_value = "rot"
        az = N.new("GeometryNodeInputNamedAttribute")
        az.data_type = "FLOAT_VECTOR"
        az.inputs["Name"].default_value = "size"
        m2p = N.new("GeometryNodeMeshToPoints")
        L = ng.links.new
        L(gi.outputs[0], m2p.inputs["Mesh"])
        L(m2p.outputs["Points"], ip.inputs["Points"])
        L(oi.outputs["Geometry"], ip.inputs["Instance"])
        L(next(o for o in ar.outputs if o.enabled and o.name == "Attribute"), ip.inputs["Rotation"])
        L(next(o for o in az.outputs if o.enabled and o.name == "Attribute"), ip.inputs["Scale"])
        L(ip.outputs["Instances"], go.inputs[0])
        md = self.ob.modifiers.new("copies", "NODES")
        md.node_group = ng

    def set(self, pos=None, rot=None, size=None, id=None, tone=None, glow=None):
        """pos (n,3), rot (n,4) as w,x,y,z, size (n,3), the rest (n,)."""
        me = self.me
        if pos is not None:
            me.vertices.foreach_set("co", np.asarray(pos, dtype=np.float32).ravel())
        A = me.attributes
        if rot is not None:
            A["rot"].data.foreach_set("value", np.asarray(rot, dtype=np.float32).ravel())
        if size is not None:
            A["size"].data.foreach_set("vector", np.asarray(size, dtype=np.float32).ravel())
        for k, v in (("id", id), ("tone", tone), ("glow", glow)):
            if v is not None:
                A[k].data.foreach_set("value", np.asarray(v, dtype=np.float32).ravel())
        me.update()


def quat_mul(a, b):
    aw, ax, ay, az = np.moveaxis(np.asarray(a, float), -1, 0)
    bw, bx, by, bz = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], -1)


def quat_axis(axis, ang):
    axis = np.asarray(axis, float)
    ang = np.asarray(ang, float)
    axis = axis / (np.linalg.norm(axis, axis=-1, keepdims=True) + 1e-12)
    s = np.sin(ang / 2)[..., None]
    return np.concatenate([np.cos(ang / 2)[..., None], np.broadcast_to(axis, s.shape[:-1] + (3,)) * s], -1)


def quat_rot(q, v):
    q = np.asarray(q, float)
    v = np.asarray(v, float)
    u = q[..., 1:]
    w = q[..., :1]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def slerp(a, b, t):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = np.sum(a * b, -1, keepdims=True)
    b = np.where(d < 0, -b, b)
    d = np.abs(d).clip(0, 1)
    th = np.arccos(d)
    t = np.asarray(t, float)[..., None] if np.ndim(t) else t
    s = np.sin(th)
    k0 = np.where(s < 1e-5, 1 - t, np.sin((1 - t) * th) / np.maximum(s, 1e-9))
    k1 = np.where(s < 1e-5, t, np.sin(t * th) / np.maximum(s, 1e-9))
    q = k0 * a + k1 * b
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


# --------------------------------------------------------------------------
# materials, written as expressions
# --------------------------------------------------------------------------
class Mat:
    """
    A node material with a short way of writing it:
        m = Mat("enamel"); n = m.noise(4, detail=6); m.bsdf(color=..., rough=m.ramp(n, 0.1, 0.3))
    Every helper returns an output socket; numbers and sockets mix freely.
    """

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")
        self._co = {}

    def node(self, kind, **kw):
        n = self.nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)):
            if sock.type == "RGBA" and len(v) == 3:
                v = (*v, 1.0)
            sock.default_value = v
        else:
            if sock.type == "RGBA":
                v = (v, v, v, 1.0)
            elif sock.type == "VECTOR":
                v = (v, v, v)
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(n.inputs[i], v)
        return n.outputs[0]

    def add(self, a, b):
        return self.math("ADD", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def pow(self, a, b):
        return self.math("POWER", a, b)

    def ramp(self, v, lo=0.0, hi=1.0, a=0.0, b=1.0, smooth=False):
        """Map v from a..b to lo..hi, held at the ends."""
        n = self.node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP" if smooth else "LINEAR")
        self.put(n.inputs[0], v)
        self.put(n.inputs[1], a)
        self.put(n.inputs[2], b)
        self.put(n.inputs[3], lo)
        self.put(n.inputs[4], hi)
        return n.outputs[0]

    def mix(self, t, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_factor=True)
        self.put(n.inputs[0], t)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, t, a, b):
        n = self.node("ShaderNodeMix", data_type="FLOAT", clamp_factor=True)
        self.put(n.inputs[0], t)
        self.put(n.inputs[2], a)
        self.put(n.inputs[3], b)
        return n.outputs[0]

    def coord(self, kind="Object"):
        if kind not in self._co:
            if kind == "Position":
                self._co[kind] = self.node("ShaderNodeNewGeometry").outputs["Position"]
            else:
                self._co[kind] = self.node("ShaderNodeTexCoord").outputs[kind]
        return self._co[kind]

    def scaled(self, v, s, off=(0, 0, 0)):
        n = self.node("ShaderNodeMapping")
        self.put(n.inputs["Vector"], v)
        self.put(n.inputs["Scale"], s if isinstance(s, tuple) else (s, s, s))
        self.put(n.inputs["Location"], off)
        return n.outputs[0]

    def noise(self, scale=5.0, detail=4.0, rough=0.5, dist=0.0, vec=None, color=False, kind="FBM", w=None):
        n = self.node("ShaderNodeTexNoise", noise_type=kind)
        if w is not None:
            n.noise_dimensions = "4D"
            self.put(n.inputs["W"], w)
        self.put(n.inputs["Vector"], vec if vec is not None else self.coord())
        self.put(n.inputs["Scale"], scale)
        self.put(n.inputs["Detail"], detail)
        self.put(n.inputs["Roughness"], rough)
        self.put(n.inputs["Distortion"], dist)
        return n.outputs["Color" if color else 0]

    def voronoi(self, scale=5.0, feature="F1", vec=None, out=0, rand=1.0):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.put(n.inputs["Vector"], vec if vec is not None else self.coord())
        self.put(n.inputs["Scale"], scale)
        self.put(n.inputs["Randomness"], rand)
        return n.outputs[out]

    def image(self, path, vec=None, data=False, interp="Cubic", ext="REPEAT", box=False, out=0):
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        n = self.node("ShaderNodeTexImage", image=img, interpolation=interp, extension=ext)
        if box:
            n.projection = "BOX"
            n.projection_blend = 0.25
        if vec is not None:
            self.put(n.inputs[0], vec)
        return n.outputs[out]

    def attr(self, name, kind="INSTANCER"):
        return self.node("ShaderNodeAttribute", attribute_type=kind, attribute_name=name).outputs["Fac"]

    def rgb(self, sock):
        n = self.node("ShaderNodeSeparateColor")
        self.put(n.inputs[0], sock)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def xyz(self, sock):
        n = self.node("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], sock)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(self, x=0.0, y=0.0, z=0.0):
        n = self.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def bump(self, h, strength=0.2, dist=0.01, normal=None):
        n = self.node("ShaderNodeBump")
        self.put(n.inputs["Height"], h)
        self.put(n.inputs["Strength"], strength)
        self.put(n.inputs["Distance"], dist)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return n.outputs[0]

    def normal_map(self, color, strength=1.0):
        n = self.node("ShaderNodeNormalMap")
        self.put(n.inputs["Color"], color)
        self.put(n.inputs["Strength"], strength)
        return n.outputs[0]

    def round_edges(self, radius=0.006, samples=4, normal=None):
        n = self.node("ShaderNodeBevel", samples=samples)
        self.put(n.inputs["Radius"], radius)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return n.outputs[0]

    def ao(self, dist=0.2, samples=8, inside=False, only_local=False):
        n = self.node("ShaderNodeAmbientOcclusion", samples=samples, inside=inside, only_local=only_local)
        self.put(n.inputs["Distance"], dist)
        return n.outputs["AO"]

    def facing(self, blend=0.3):
        n = self.node("ShaderNodeLayerWeight")
        self.put(n.inputs[0], blend)
        return n.outputs["Facing"]

    def wear(self, amount=0.5, radius=0.02, scale=9.0):
        """Where an edge has been rubbed: 1 on worn edges, broken up by noise."""
        g = self.node("ShaderNodeNewGeometry")
        b = self.round_edges(radius, 6)
        d = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.put(d.inputs[0], b)
        self.put(d.inputs[1], g.outputs["Normal"])
        e = self.math("SUBTRACT", 1.0, d.outputs["Value"])
        n = self.noise(scale, 8, 0.65)
        return self.ramp(self.add(self.mul(e, 6.0), self.mul(self.sub(n, 0.5), 1.4)), 0, 1, 1.0 - amount * 0.8, 1.25 - amount * 0.8)

    def bsdf(self, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, normal=None, spec=None, ior=None, coat=None, coat_rough=None, coat_normal=None, coat_tint=None,
             sss=None, sss_radius=None, sss_scale=None, trans=None, emit=None, emit_strength=None, sheen=None, sheen_rough=None, aniso=None, alpha=None, thin=None, tangent=None):
        n = self.node("ShaderNodeBsdfPrincipled")
        I = n.inputs
        pairs = (("Base Color", color), ("Roughness", rough), ("Metallic", metal), ("Normal", normal), ("Specular IOR Level", spec), ("IOR", ior), ("Coat Weight", coat),
                 ("Coat Roughness", coat_rough), ("Coat Normal", coat_normal), ("Coat Tint", coat_tint), ("Subsurface Weight", sss), ("Subsurface Radius", sss_radius), ("Subsurface Scale", sss_scale),
                 ("Transmission Weight", trans), ("Emission Color", emit), ("Emission Strength", emit_strength), ("Sheen Weight", sheen), ("Sheen Roughness", sheen_rough),
                 ("Anisotropic", aniso), ("Alpha", alpha), ("Tangent", tangent))
        for k, v in pairs:
            if v is not None:
                self.put(I[k], v)
        self.surface(n.outputs[0])
        return n

    def surface(self, sh):
        self.nt.links.new(sh, self.out.inputs["Surface"])

    def done(self):
        return self.m


def flat(name, color, rough=0.5, metal=0.0, **kw):
    m = Mat(name)
    m.bsdf(color, rough, metal, **kw)
    return m.done()


def glow(name, color, strength):
    m = Mat(name)
    e = m.node("ShaderNodeEmission")
    m.put(e.inputs[0], color)
    m.put(e.inputs[1], strength)
    m.surface(e.outputs[0])
    return m.done()


# --------------------------------------------------------------------------
# lights and camera
# --------------------------------------------------------------------------
def kelvin(k):
    """The colour of a glowing body at k kelvin, as linear RGB (largest channel 1)."""
    t = k / 100
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -0.1332
    g = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.12 * (t - 60) ** -0.0755
    b = 255 if t >= 66 else (0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04)
    c = np.clip([r, g, b], 0, 255) / 255
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return tuple((lin / lin.max()).tolist())


def light(name, kind, loc, power, color=(1, 1, 1), size=0.1, size_y=None, look=None, spot=None, blend=0.5, coll=None, spread=None, group=None):
    L = bpy.data.lights.new(name, kind)
    L.energy = power
    L.color = color[:3]
    if kind == "AREA":
        L.shape = "RECTANGLE" if size_y else "DISK"
        L.size = size
        if size_y:
            L.size_y = size_y
        if spread:
            L.spread = math.radians(spread)
    elif kind == "SUN":
        L.angle = math.radians(size)
    else:
        L.shadow_soft_size = size
        if kind == "SPOT":
            L.spot_size = math.radians(spot or 60)
            L.spot_blend = blend
    ob = bpy.data.objects.new(name, L)
    ob.location = loc
    if look is not None:
        aim(ob, look)
    if group:
        ob.lightgroup = group
    return link(ob, coll)


def aim(ob, at, up="Y"):
    d = Vector(at) - ob.location
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("-Z", up)


def camera(eye=(0, -10, 2), at=(0, 0, 1), fov=40, roll=0.0):
    sc = bpy.context.scene
    if sc.camera is None:
        c = bpy.data.cameras.new("cam")
        c.sensor_fit = "HORIZONTAL"
        c.clip_start = 0.02
        c.clip_end = 600
        sc.camera = link(bpy.data.objects.new("cam", c))
    cam = sc.camera
    cam.location = eye
    d = Vector(at) - Vector(eye)
    q = d.to_track_quat("-Z", "Y")
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q
    cam.data.angle = math.radians(fov)
    return cam


def sky_color(color, strength):
    w = bpy.data.worlds.get("w") or bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o, b = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    b.inputs[0].default_value = (*color[:3], 1)
    b.inputs[1].default_value = strength
    nt.links.new(b.outputs[0], o.inputs[0])
    return w


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------
def cycles(res=(1920, 1080), samples=64, denoise=True, threshold=0.02, bounces=(8, 3, 4, 8), clamp=6.0, device="CPU"):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU" if device == "CPU" else "GPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = threshold
    cy.adaptive_min_samples = min(16, samples)
    cy.use_denoising = denoise
    if denoise:
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        cy.denoising_prefilter = "ACCURATE"
        try:
            cy.denoising_quality = "HIGH"
        except Exception:
            pass
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = bounces
    cy.transparent_max_bounces = 12
    cy.volume_bounces = 0
    cy.sample_clamp_indirect = clamp
    cy.sample_clamp_direct = 0
    cy.blur_glossy = 0.6
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.use_light_tree = True
    cy.seed = 0
    r = sc.render
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.use_persistent_data = True
    r.film_transparent = False
    r.use_motion_blur = False
    r.filter_size = 1.3
    return sc


def device_gpu(kind):
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = kind
    p.get_devices()
    on = []
    for d in p.devices:
        d.use = d.type == kind
        if d.use:
            on.append(d.name)
    return on


def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
