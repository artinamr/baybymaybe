"""A small kit for building the story film's machines in Blender: bevelled
blocks, turned forms, plates, tubes and profiles swept along a path, in the
film's own space (metres, y up). A Model joins them, has Blender bake the
occlusion between them, and packs them for the page (pack.py)."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix

# name: colour (linear), roughness, metalness, how far its edges wear, light
PAL = {
    "black": ((0.016, 0.017, 0.020), 0.24, 0.0, 0.55, 0),
    "iron": ((0.040, 0.041, 0.045), 0.52, 0.55, 0.45, 0),
    "steel": ((0.46, 0.47, 0.49), 0.30, 1.0, 0.1, 0),
    "brass": ((0.74, 0.49, 0.20), 0.27, 1.0, 0.1, 0),
    "ivory": ((0.70, 0.66, 0.58), 0.30, 0.0, 0.2, 0),
    "rubber": ((0.020, 0.019, 0.019), 0.74, 0.0, 0.0, 0),
    "red": ((0.42, 0.028, 0.016), 0.26, 0.0, 0.1, 0),
    "leather": ((0.085, 0.036, 0.016), 0.62, 0.0, 0.0, 0),
    "glass": ((0.006, 0.0065, 0.008), 0.06, 0.0, 0.0, 0),
    "titan": ((0.115, 0.117, 0.125), 0.36, 1.0, 0.25, 0),
    "white": ((0.80, 0.80, 0.795), 0.24, 0.0, 0.0, 0),
    "satin": ((0.74, 0.74, 0.735), 0.48, 0.0, 0.0, 0),
    "alu": ((0.70, 0.705, 0.72), 0.32, 1.0, 0.0, 0),
    "indigo": ((0.105, 0.047, 0.871), 0.35, 0.0, 0.0, 0),
    "seam": ((0.02, 0.02, 0.022), 0.6, 0.0, 0.0, 0),
}
NAMES = list(PAL)

def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1):
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    return m @ (Matrix.Diagonal((*s, 1)) if isinstance(s, (tuple, list)) else Matrix.Scale(s, 4))

def rounded(w, h, r, n=8, x=0, y=0, power=2.0):
    """A rounded rectangle's outline, anticlockwise (power > 2: a squircle's softer corner)."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); o = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); c, s = math.cos(a), math.sin(a)
            k = 2 / power
            o.append((x + cx + r * math.copysign(abs(c) ** k, c), y + cy + r * math.copysign(abs(s) ** k, s)))
    return o

class Model:
    def __init__(self, name):
        self.name = name; self.nodes = {}; self.origin = {}; self.on("main")
    def on(self, node, origin=(0, 0, 0)):
        """Go on building in this node (a part that moves by itself), about this origin."""
        self.node = node
        if node not in self.nodes: self.nodes[node] = ([], [], []); self.origin[node] = origin
        return self
    # -- putting things in
    def add(self, bm, mat, m=None, cell=0.3, bevel=0.0, seg=2, angle=30, both=None):
        """Take a bmesh: subdivide it (the occlusion is per vertex), round its edges, place it."""
        if m is not None: bm.transform(m)
        if cell:
            for _ in range(6):
                long_ = [e for e in bm.edges if e.calc_length() > cell * 1.6]
                if not long_: break
                bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=True)
        a = NAMES.index(mat) * 2
        for f in bm.faces: f.material_index = a
        bm.normal_update()
        if bevel:
            ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
            bmesh.ops.bevel(bm, geom=ed, offset=bevel, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True, material=a + 1)
        V, F, M = self.nodes[self.node]; n = len(V)
        o = Vector(self.origin[self.node])
        bm.verts.index_update()
        V.extend([(v.co + o)[:] for v in bm.verts])
        for f in bm.faces: F.append([v.index + n for v in f.verts]); M.append(f.material_index)
        bm.free(); return self
    def box(self, mat, w, h, d, m=None, bevel=0.012, seg=2, cell=0.3, taper=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * d))
            if taper and v.co.y > 0: v.co.x *= taper[0]; v.co.z *= taper[1]
        return self.add(bm, mat, m, cell, min(bevel, w * 0.3, h * 0.3, d * 0.3), seg)
    def lathe(self, mat, pts, m=None, n=40, cell=0.0, arc=1.0):
        """Turned about y. A point [r, y, 1] keeps its corner sharp."""
        bm = bmesh.new(); rings = []
        for p in pts:
            r, y = p[0], p[1]
            if r <= 1e-6: rings.append([bm.verts.new((0, y, 0))])
            else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))) for i in range(n)])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = [a[i % len(a)], b[i % len(b)], b[j % len(b)], a[j % len(a)]]
                u = []
                for v in q:
                    if v not in u: u.append(v)
                if len(u) > 2: bm.faces.new(u)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat, m, cell)
    def rod(self, mat, r, h, m=None, n=18, cap=0.0, cell=0.0):
        c = cap or min(r * 0.18, h * 0.2)
        k = max(1, int(h / cell)) if cell else 1
        body = [(r, c + (h - 2 * c) * i / k) for i in range(k + 1)]
        return self.lathe(mat, [(0, 0), (r - c, 0)] + body + [(r - c, h), (0, h)], m, n)
    def between(self, mat, a, b, r, n=14, r2=None):
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        q = Vector((0, 1, 0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        r2 = r if r2 is None else r2; c = min(r, r2) * 0.2
        return self.lathe(mat, [(0, 0), (r - c, 0), (r, c), (r2, L - c), (r2 - c, L), (0, L)], Matrix.Translation(a) @ q, n)
    def beam(self, mat, a, b, w, d, bevel=0.01, up=(0, 0, 1), taper=None, cell=0.35):
        """A bar from a to b, w wide and d deep (d along `up`)."""
        a, b = Vector(a), Vector(b); y = (b - a); L = y.length; y.normalize()
        z = Vector(up); z = (z - y * z.dot(y)).normalized(); x = y.cross(z)
        m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = (a + b) / 2
        return self.box(mat, w, L, d, m, bevel, cell=cell, taper=taper)
    def plate(self, mat, outline, t, m=None, bevel=0.012, seg=2, cell=0.35, holes=()):
        """An outline in x/y, t thick about z = 0 (with holes)."""
        bm = bmesh.new()
        loops = [outline] + [list(h) for h in holes]
        es = []
        for lp in loops:
            vs = [bm.verts.new((x, y, t / 2)) for x, y in lp]
            es += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        if holes: bmesh.ops.triangle_fill(bm, edges=es, use_beauty=True, use_dissolve=False)
        else: bm.faces.new(bm.verts)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.z < 0: f.normal_flip()
        r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=nv, vec=(0, 0, -t))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if cell and not holes:
            # A grid over the flats, so the occlusion has somewhere to live.
            xs = [p[0] for p in outline]; ys = [p[1] for p in outline]
            for lo, hi, no in ((min(xs), max(xs), (1, 0, 0)), (min(ys), max(ys), (0, 1, 0))):
                k = int((hi - lo) / cell)
                for i in range(1, k): 
                    c = lo + (hi - lo) * i / k
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(c, 0, 0) if no[0] else (0, c, 0), plane_no=no, dist=1e-4)
        return self.add(bm, mat, m, 0, bevel, seg, 40)
    def sweep(self, mat, path, prof, m=None, bevel=0.0, closed=False, side=(0, 0, 1), caps=True):
        """A profile [(across, up)] carried along a path, `side` across it."""
        bm = bmesh.new(); P_ = [Vector(p) for p in path]; n = len(P_); rings = []
        s0 = Vector(side)
        for i, p in enumerate(P_):
            d = (P_[(i + 1) % n] - P_[i - 1]) if closed else (P_[min(n - 1, i + 1)] - P_[max(0, i - 1)])
            d.normalize(); s = (s0 - d * s0.dot(d)).normalized(); u = s.cross(d)
            if u.y < 0 and abs(s0.y) < 0.5: u = -u
            rings.append([bm.verts.new(p + s * a + u * b) for a, b in prof])
        k = len(prof)
        for i in range(n if closed else n - 1):
            a, b = rings[i], rings[(i + 1) % n]
            for j in range(k): bm.faces.new((a[j], b[j], b[(j + 1) % k], a[(j + 1) % k]))
        if caps and not closed: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat, m, 0, bevel, 2, 40)
    def tube(self, mat, pts, r, n=12, smooth=10, closed=False):
        """A round tube through points (a smooth curve)."""
        P_ = [np.array(p, float) for p in pts]; c = []
        N = len(P_)
        for i in range(N if closed else N - 1):
            a, b = P_[i], P_[(i + 1) % N]; z = P_[i - 1] if closed or i else 2 * a - b; e = P_[(i + 2) % N] if closed or i < N - 2 else 2 * b - a
            for q in range(smooth):
                t = q / smooth; c.append(0.5 * (2 * a + (b - z) * t + (2 * z - 5 * a + 4 * b - e) * t * t + (3 * a - z - 3 * b + e) * t ** 3))
        if not closed: c.append(P_[-1])
        bm = bmesh.new(); rings = []; up = None
        for i, p in enumerate(c):
            d = c[(i + 1) % len(c)] - c[i - 1] if closed else c[min(len(c) - 1, i + 1)] - c[max(0, i - 1)]
            d = Vector(d).normalized()
            up = Vector((0, 1, 0)) if up is None and abs(d.y) < 0.9 else Vector((1, 0, 0)) if up is None else up
            s = d.cross(up).normalized(); up = s.cross(d).normalized()
            rings.append([bm.verts.new(Vector(p) + s * r * math.cos(2 * math.pi * j / n) + up * r * math.sin(2 * math.pi * j / n)) for j in range(n)])
        for i in range(len(c) if closed else len(c) - 1):
            a, b = rings[i], rings[(i + 1) % len(c)]
            for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
        if not closed: bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat)
    def loft(self, mat, rings, m=None, seg=0, bevel=0.0):
        """Outlines of equal length at rising heights: [(y, outline in x/z)], capped."""
        bm = bmesh.new(); R = [[bm.verts.new((x, y, z)) for x, z in o] for y, o in rings]; k = len(R[0])
        for a, b in zip(R, R[1:]):
            for j in range(k): bm.faces.new((a[j], b[j], b[(j + 1) % k], a[(j + 1) % k]))
        bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat, m, 0, bevel, 2, 40)
    def bolt(self, mat, p, d=(0, 0, 1), r=0.022, h=0.014):
        q = Vector((0, 1, 0)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()
        return self.lathe(mat, [(r, 0), (r, h * 0.5), (r * 0.72, h * 0.9), (0, h)], Matrix.Translation(p) @ q, 10)

    # -- finishing
    def finish(self, ground=None, samples=48, reach=0.9, sharp=35):
        """Blender works out the shade in every corner; returns {node: arrays}."""
        sc = bpy.context.scene
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        obs = {}
        for i in range(len(NAMES) * 2):
            if f"m{i:02d}" not in bpy.data.materials: bpy.data.materials.new(f"m{i:02d}")
        for node, (V, F, M) in self.nodes.items():
            me = bpy.data.meshes.new(node); me.from_pydata(V, [], F); me.update()
            for i in range(len(NAMES) * 2): me.materials.append(bpy.data.materials[f"m{i:02d}"])
            me.polygons.foreach_set("material_index", M)
            me.polygons.foreach_set("use_smooth", [True] * len(F)); me.set_sharp_from_angle(angle=math.radians(sharp))
            o = bpy.data.objects.new(node, me); sc.collection.objects.link(o)
            t = o.modifiers.new("t", "TRIANGULATE"); t.keep_custom_normals = True
            w = o.modifiers.new("w", "WEIGHTED_NORMAL"); w.keep_sharp = True; w.mode = "FACE_AREA"; w.weight = 60
            bpy.context.view_layer.objects.active = o; o.select_set(True)
            for md in ("w", "t"): bpy.ops.object.modifier_move_to_index(modifier=md, index=0 if md == "w" else 1)
            for md in ("w", "t"): bpy.ops.object.modifier_apply(modifier=md)
            o.select_set(False)
            o.data.color_attributes.new("ao", "BYTE_COLOR", "CORNER"); o.data.color_attributes.active_color = o.data.color_attributes["ao"]; o.data.color_attributes.render_color_index = 0
            obs[node] = o
        for g in ground or ():
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.transform(T(*g[0]) @ Matrix.Diagonal((*g[1], 1)))
            me = bpy.data.meshes.new("g"); bm.to_mesh(me); bm.free(); sc.collection.objects.link(bpy.data.objects.new("g", me))
        sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.device = "CPU"
        if sc.world is None: sc.world = bpy.data.worlds.new("w")
        sc.world.light_settings.distance = reach
        sc.render.bake.target = "VERTEX_COLORS"; sc.render.bake.margin = 0
        for o in obs.values(): o.select_set(True)
        bpy.context.view_layer.objects.active = next(iter(obs.values()))
        bpy.ops.object.bake(type="AO")
        out = {}
        for node, o in obs.items():
            me = o.data; n = len(me.loops)
            vi = np.empty(n, int); me.loops.foreach_get("vertex_index", vi)
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            no = np.empty(n * 3); me.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3)
            ao = np.empty(n * 4); me.color_attributes["ao"].data.foreach_get("color", ao); ao = ao.reshape(-1, 4)[:, 0]
            mi = np.empty(len(me.polygons), int); me.polygons.foreach_get("material_index", mi); mi = np.repeat(mi, 3)
            # One shade a point, however many faces meet there (but not across a hard edge).
            key = np.concatenate([np.round(co[vi], 4), np.round(no, 2)], 1)
            _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
            c = np.bincount(inv); ao = (np.bincount(inv, ao) / c)[inv]
            out[node] = dict(p=co[vi] - np.array(self.origin[node]), n=no, ao=ao, m=mi, o=self.origin[node])
        self.obs = obs
        return out
    def look(self, path, eye, at, size=(900, 600), lens=45, samples=24, dark=True):
        """A quick picture, to judge the shape by."""
        sc = bpy.context.scene
        for i in range(len(NAMES)):
            (c, r, me, w, _) = PAL[NAMES[i]]
            for k in (0, 1):
                m = bpy.data.materials[f"m{i * 2 + k:02d}"]; m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
                e = w * k * 0.6; mix = [a + (0.4 - a) * e for a in c]
                b.inputs["Base Color"].default_value = (*mix, 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = max(me, e)
        def area(loc, to, e, s, col):
            L = bpy.data.lights.new("a", "AREA"); L.energy = e; L.size = s; L.color = col
            o = bpy.data.objects.new("a", L); o.location = loc; o.rotation_euler = (Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
        a = Vector(at)
        area(a + Vector((-1.5, 7, 3)), a, 900 if dark else 1500, 1.2, (1, 0.8, 0.6) if dark else (1, 0.97, 0.92))
        area(a + Vector((5, 4, -6)), a, 700, 4, (0.6, 0.75, 1)); area(a + Vector((-7, 2.5, 4)), a, 220 if dark else 700, 5, (0.8, 0.88, 1))
        sc.world.use_nodes = True; bg = sc.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.05, 0.06, 0.08, 1) if dark else (0.7, 0.72, 0.75, 1); bg.inputs[1].default_value = 1
        ca = bpy.data.cameras.new("c"); ca.lens = lens; co = bpy.data.objects.new("c", ca); co.location = eye
        z = (Vector(eye) - a).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); y = z.cross(x)
        co.rotation_euler = Matrix((x, y, z)).transposed().to_euler(); sc.collection.objects.link(co); sc.camera = co
        sc.cycles.samples = samples; sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = path
        sc.view_settings.view_transform = "AgX"
        bpy.ops.render.render(write_still=True)
