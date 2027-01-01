"""
THE WHOLE FACTORY, at any moment: World() builds it once, pose(t) sets every
moving thing for t, and the light. shot.py asks for frames; nothing here
remembers the frame before.
"""
import importlib
import math
import os

import bpy
import numpy as np

import hall as H
import lamplist
import lib as L
import mats as M
import tile as TL
import timeline as TM


def ss(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def clock_text(t, at=3):
    """The wall's clock as the board shows it: always in the same eight places, from column `at`."""
    m = int(math.floor(TM.hours(t) * 60 + 1e-4)) % 1440
    hh, mm = divmod(m, 60)
    return (" " * at + f"{(hh - 1) % 12 + 1:2d}:{mm:02d} {'AM' if hh < 12 else 'PM'}").ljust(14)


def ticking(a, b, day, at=3, step=0.15):
    """
    The board as a clock from a to b: every minute as it comes, or, when they fly, as many as the flaps can
    show (each the time in the middle of its stay, so the board and the clock on the wall agree).
    """
    out, last = [], None
    for t in np.arange(a, b + 1e-9, 1 / 120):
        fast = abs(TM.hours(t + 0.1) - TM.hours(t - 0.1)) * 300 * step > 2     # (more than two minutes a stay)
        x = clock_text(min(t + step / 2 + 0.05, b) if fast else t, at)
        if last is None or (x != last[1] and t - last[0] >= step):
            last = (float(t), x)
            out.append((float(t), x, day, "clock"))
    if clock_text(b, at) != last[1]:
        out.append((last[0] + step, clock_text(b, at), day, "clock"))
    return out


def told(a, b, day, at=3):
    """The same, the first of it coming out of other words."""
    f, *r = ticking(a, b, day, at)
    return [(f[0], f[1], day, "words")] + r


# (In the picture until 10.4 s, from 15.1 to 21.9, 36.8 to 40.8, 76.3 to 88.6, 96.4 to 104.5, and from 152.9: tools/seen.py.)
BOARD = [
    (-9.0, "", 0),
    (-1.75, "", 0, "ripple"),                # (as the camera comes up to it: it wakes, and is empty again)
    (0.35, "THE QUIET LEAK", 0),
    *told(9.0, 24.5, 0),
    (24.6, "53%", 0),
    *told(27.2, 33.4, 0),
    *ticking(34.0, 44.0, 0, 1),             # (all night, to the right of the pile and its badge)
    (46.6, "ONCE", 0),
    (50.1, "TWICE", 0),
    (53.6, "3 TIMES", 0),
    (55.3, "PAID", 0),
    (59.0, "", 0),
    *told(71.0, 88.0, 0),
    # The turn: the clock runs back, and the board has turned its flaps to their white side.
    *told(90.6, 100.0, 1),
    (103.6, "    7:40 PM   ", 1, "clock"),
    (108.8, "    7:41 PM   ", 1, "clock"),
    (113.7, "    3:12 AM   ", 1),
    (118.6, "", 1),
    (121.0, "ONCE", 1),
    (129.4, "PAID", 1),
    (132.4, "", 1),
    (143.6, "    6:00 PM   ", 1),
]


class World:
    def __init__(self, parts=("hall", "board", "lost", "drive", "old", "phone", "inbox", "presses", "person", "new", "tree")):
        self.parts = parts
        self.hall = H.Hall()
        self.board = H.Board()
        self.board.script(BOARD)
        self.o = {}

        def opt(key, mod, cls, *a):
            if key not in parts:
                return None
            try:
                m = importlib.import_module(mod)
            except ModuleNotFoundError as e:
                if e.name != mod:
                    raise
                print("not here yet:", mod)
                return None
            if not hasattr(m, cls):
                print("half written:", mod)
                return None
            try:
                self.o[key] = getattr(m, cls)(*a)
            except Exception as e:
                if os.environ.get("FILM_STRICT"):
                    raise
                print("not ready:", mod, repr(e))
                return None
            return self.o[key]

        self.lost = opt("lost", "lost", "Lost")
        self.drive = opt("drive", "drive", "Drive")
        self.old = opt("old", "oldline", "OldLine")
        self.phone = opt("phone", "phone", "Phone")
        self.inbox = opt("inbox", "inbox", "Inbox")
        self.presses = opt("presses", "presses", "Presses")
        self.person = opt("person", "person", "Person")
        self.new = opt("new", "newline", "NewLine")
        c = self.c = L.collection("sam")
        import sam as SM

        self.SM = SM
        if self.presses is not None:
            import presses as PR

            face = PR.sam_face_material()
            self.PR = PR
        else:
            face = M.sam_face()
            self.PR = None
        self.face = face
        self.sam = L.obj("sam", TL.sam_mesh(face), c)
        # It is no lamp for itself, nor are the tiles it goes by (tile.not_itself), and nobody aims at its face: all through the film.
        self.sam_own = TL.not_itself(self.sam)
        self.sam_near = [self.sam] + [o for m in (self.old, self.inbox) if m for o in (m.tiles.ob, m.tiles.src)]
        for o in self.sam_near:
            o.light_linking.receiver_collection = self.sam_own
        self.face.cycles.emission_sampling = "NONE"
        self.sam.rotation_mode = "QUATERNION"

        self.rig_works()
        self.storm = None
        self.tree = None                     # (built when it is first wanted: the night does without it)
        self.breeze = None
        import evening as EV

        self.evening = EV.Evening()
        if self.person:
            self.evening.at_table(self.person.c.all_objects)
        L.shade(("hall", "board", "drive", "oldline", "oldphone", "inbox", "evening"))

    # ------------------------------------------------------------------
    def rig_works(self):
        """Everything of the old works hangs on one frame, so it can go down like a stage lift."""
        e = self.works = bpy.data.objects.new("works", None)
        L.link(e, L.collection("works"))
        cs = [m.c for k, m in self.o.items() if k in ("drive", "old", "phone", "inbox", "presses")]
        cs += [self.hall.deck, bpy.data.collections["oldfloor"]]
        self.old_c = cs
        for c in cs:
            for ob in c.all_objects:
                if ob.parent is None and ob is not e:
                    ob.parent = e
        self.isle_cut()

    def isle_cut(self):
        """The round of deck the person stands on has the deck's own grain."""
        for ob in self.hall.isle.objects:
            if ob.name.startswith("island"):
                top = next(o for o in self.hall.deck.objects if o.name.startswith("deck.top"))
                d = np.array(ob.location) - np.array(top.location)
                me = ob.data
                v = np.zeros(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", v)
                v = v.reshape(-1, 3) + d.astype(np.float32)
                me.vertices.foreach_set("co", v.ravel())
                ob.location = top.location
                me.update()

    # ------------------------------------------------------------------
    def start_storm(self):
        """Every tile in the hall, as it lies or stands when the wind comes."""
        import storm as ST

        P, Q, I, N, T = [], [], [], [], []

        def take(cp, hide=None):
            n, me = cp.n, cp.me
            p, q, z = np.zeros(n * 3, np.float32), np.zeros(n * 4, np.float32), np.zeros(n * 3, np.float32)
            i, k = np.zeros(n, np.float32), np.zeros(n, np.float32)
            me.vertices.foreach_get("co", p)
            me.attributes["rot"].data.foreach_get("value", q)
            me.attributes["size"].data.foreach_get("vector", z)
            me.attributes["id"].data.foreach_get("value", i)
            me.attributes["tone"].data.foreach_get("value", k)
            on = z.reshape(-1, 3)[:, 0] > 0.5
            P.append(p.reshape(-1, 3)[on]), Q.append(q.reshape(-1, 4)[on]), I.append(i[on]), N.append(k[on])
            T.append(cp)

        take(self.lost.tiles)
        take(self.lost.heap)
        if self.old:
            take(self.old.tiles)
        if self.inbox:
            take(self.inbox.tiles)
        if self.phone and hasattr(self.phone, "tiles"):
            take(self.phone.tiles)
        self.taken = T
        self.storm = ST.Storm(np.concatenate(P), np.concatenate(Q), np.concatenate(I), np.concatenate(N))
        self.flock = L.Copies("storm", TL.mesh("storm", [M.china()]), self.storm.n, L.collection("storm"))
        self.flock.set(id=self.storm.id, tone=self.storm.tone, glow=np.zeros(self.storm.n))
        self.flock.me.attributes.new("shift", "FLOAT", "POINT")
        self.renamed = False
        self.start_grout()
        print("storm", self.storm.n, "tiles", flush=True)

    def start_grout(self):
        """A white bed comes up to just under the faces as each tile is set, so the joints read as soft lines."""
        import storm as ST

        S = self.storm
        m = S.kind < 2
        self.set_i = np.nonzero(m)[0]
        p, wall = S.p1[m].copy(), S.kind[m] == 1
        d = TL.D / 2 - 0.0045
        p[:, 2] += np.where(wall, 0, d)
        p[:, 1] -= np.where(wall, d, 0)
        q = np.where(wall[:, None], L.quat_axis([1.0, 0, 0], np.array(math.pi / 2)), np.array([1.0, 0, 0, 0]))
        x, y = ST.PX / 2 + 0.0005, ST.PY / 2 + 0.0005
        me = L.mesh_from("bed", [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], smooth=False, mats=[M.bed()])
        self.bed = L.Copies("bed", me, len(p), L.collection("storm"))
        self.bed.set(pos=p, rot=q, size=np.zeros((len(p), 3)))
        self.bed_done = False
        self.start_end(me, d)

    def start_end(self, bed, d):
        """
        The wall at the hall's far end, and the last two rows before it on the floor and on the long wall: tiles in their bed, like
        everywhere. (The storm lays what the camera watches. This is first seen at a hundred seconds, from sixty metres off; when it
        was plain plaster, the room stopped there.)
        """
        import storm as ST

        rng = np.random.default_rng(31)
        xe, half = H.X1 - 0.25, int(114 / ST.PX) * ST.PX / 2                  # the wall's face; how far the storm's own rows go
        col = half + (np.arange(2) + 0.5) * ST.PX
        up = ST.FLOOR + (np.arange(int(17.7 / ST.PY)) + 0.5) * ST.PY
        out = ST.WALL_Y - 0.03 - (np.arange(int(43.0 / ST.PY)) + 0.5) * ST.PY
        along = ST.WALL_Y - TL.D - 0.006 - (np.arange(int((ST.WALL_Y - H.SOUTH_Y) / ST.PX)) + 0.5) * ST.PX
        grid = lambda a, b: [v.ravel() for v in np.meshgrid(a, b)]
        (ey, ez), (wx, wz), (fx, fy) = grid(along, up), grid(col, up), grid(col, out)
        k, full = TL.D / 2 + 0.004, np.full
        P = np.concatenate([np.stack([full(len(ey), xe - k), ey, ez], 1), np.stack([wx, full(len(wx), ST.WALL_Y - k), wz], 1), np.stack([fx, fy, full(len(fx), ST.FLOOR - TL.D / 2)], 1)])
        kind = np.repeat([0, 1, 2], [len(ey), len(wx), len(fx)])
        n = len(P)
        # (Set by hand like the others, each a hair askew about a line in its own face; the blank side to the room.)
        u, v, o = *rng.normal(size=(2, n)), np.zeros(n)
        ax = np.stack([np.stack(w, 1) for w in ((o, u, v), (u, o, v), (u, v, o))])[kind, np.arange(n)]
        a = 0.50 * np.tanh(np.abs(rng.normal(0, 0.42, n)) / 0.50)
        lie = np.stack([L.quat_axis([0, 0, 1.0], math.pi / 2), L.quat_axis([0, 0, 1.0], math.pi), TL.FLAT_DOWN])[kind]
        Q = L.quat_mul(L.quat_axis(ax, np.radians(a)), lie)
        self.end = L.Copies("end", TL.mesh("end", [M.china()]), n, L.collection("storm"))
        self.end.set(pos=P, rot=Q, id=rng.integers(0, 32, n), tone=rng.random(n), glow=np.zeros(n))
        back = np.stack([L.quat_mul(L.quat_axis([0, 1.0, 0], -math.pi / 2), L.quat_axis([0, 0, 1.0], math.pi / 2)), L.quat_axis([1.0, 0, 0], math.pi / 2), np.array([1.0, 0, 0, 0])])[kind]
        self.end_bed = L.Copies("endbed", bed, n, L.collection("storm"))
        self.end_bed.set(pos=P + d * np.array([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, 1.0]])[kind], rot=back)

    def pose_bed(self, t):
        import storm as ST

        if self.bed_done and t > ST.END + 0.5:
            return
        u = np.clip((t - self.storm.b[self.set_i] + 0.10) / 0.30, 0, 1)
        u = u * u * (3 - 2 * u)
        self.bed.set(size=np.repeat(u[:, None], 3, 1))
        self.bed_done = t > ST.END + 0.5

    # ------------------------------------------------------------------
    def pose(self, t):
        import storm as ST

        T = TM
        self.board.pose(t)
        blow = t >= ST.SHAKE
        old = t < ST.SINK[1] + 0.05
        if self.lost:
            self.lost.pose(t)
        if blow and self.storm is None and self.lost:
            self.pose_old(ST.SHAKE)
            bpy.context.view_layer.update()
            self.start_storm()
        if old:
            self.pose_old(t)
        if self.lost:
            self.lost.lie(ss(t, ST.LIFT - 0.3, ST.LIFT + 1.8))
        for c in self.old_c:
            c.hide_render = not old
        if not old and self.phone:
            self.phone.show(False)
        d = ST.sink(t)
        self.works.location = (0, 0, -d)
        self.hall.pit.hide_render = not (d > 0 and t < 96.0)
        self.hall.isle.hide_render = not d > 0
        # (Day comes, and it is clean oak. Mostly before the lamp leaves it: dark as it was, it lay like a hole among the white.)
        self.hall.oak.outputs[0].default_value = max(ss(t, 91.2, 96.8), 0.975 * ss(t, L.K("oak.from", 90.5), L.K("oak.to", 92.2)))
        if self.storm:
            for cp in self.taken:
                cp.ob.hide_render = blow
            self.flock.ob.hide_render = self.bed.ob.hide_render = not blow       # (also when a machine goes back into the night)
            self.end.ob.hide_render = self.end_bed.ob.hide_render = t < 98.0       # (out of the picture until 100.0)
            if blow:
                import camera as CAM

                p, q = self.storm.at(t)
                on = self.storm.dealt is not None and t >= self.storm.dealt[0]
                if on != self.renamed:
                    i, by = self.storm.names(t)
                    self.flock.me.attributes["shift"].data.foreach_set("value", np.asarray(by, np.float32))
                    self.flock.set(id=i)
                    self.renamed = on
                self.flock.set(pos=p, rot=q)
                self.pose_bed(t)
        if self.person:
            self.person_pose(t)
        if self.new:
            on = t >= 92.3
            self.new.show(on)
            if on:
                self.new.pose(t)
        if "tree" in self.parts:
            import tree as TR

            if t >= TR.ON and self.tree is None:
                self.tree = TR.Tree()
            if self.tree is not None:
                self.tree.show(t >= TR.ON)
                if t >= TR.ON:
                    self.tree.pose(t)
            import breeze as BR

            if t >= BR.ON and self.breeze is None:
                self.breeze = BR.Breeze()
            if self.breeze is not None:
                self.breeze.show(t >= BR.ON)
                if t >= BR.ON:
                    self.breeze.pose(t)
        self.sam_pose(t)
        self.hall.open_door(self.evening.pose(t))
        self.hall.swing_lamps(self.trembling(t))
        if self.PR is not None:
            self.PR.edge_light(t)
        self.hall.flex(3, 1 - ss(t, 29.2, 29.7) * (1 - ss(t, 32.35, 32.75)))     # (it would hang across Sam's name)
        self.hall.flex(6, 0.4 if t < 11 or 74 < t < 90 else 1.0)                 # (and this one across the title, and the time)
        self.light(t)
        lamplist.trim()

    @staticmethod
    def trembling(t):
        """The presses' blows go up through the posts: the hall's lamps tremble on their flexes (degrees each), the near ones most."""
        x = np.array([l[0] for l in H.LAMPS])
        a = np.zeros(len(x))
        for i, (ts, k) in enumerate(zip(TM.STAMPS, (1.0, 1.0, 1.0, 0.7))):
            u = t - ts
            if 0 < u < 6:
                near = np.exp(-np.abs(x - np.clip(x, 7.5, 18.5)) / 5.0)
                way = np.where((np.arange(len(x)) + i) % 2, 1.0, -1.0)
                a += k * near * way * (1.1 * math.exp(-u / 1.1) * np.sin(2 * math.pi * (0.27 + 0.012 * np.arange(len(x))) * u) + 0.10 * math.exp(-u / 0.25) * math.sin(2 * math.pi * 6.0 * u))
        return a * (1 - ss(t, 57.2, 58.4))

    def pose_old(self, t):
        if self.drive:
            self.drive.pose(t)
        if self.old:
            self.old.pose(t)
            if self.PR is not None and 45 < t < 57:
                self.PR.rattle(self.old, t)   # the blow goes through every tile on the line
        if self.phone:
            self.phone.pose(t)               # (always, also far off: its light reaches further than it is seen)
        if self.inbox:
            self.inbox.pose(t)
        if self.presses:
            self.presses.pose(t)

    def person_pose(self, t):
        import person as PE

        self.person.pose(PE.act(t) if hasattr(PE, "act") else PE.helm(float(TM.wheel(t))))

    def sam_pose(self, t):
        import storm as ST

        on = True
        if t < ST.SHAKE:
            p, q = self.SM.at(t)
            if self.PR is not None:
                dz, rock = self.PR.hop(t, float(p[0])) if 45 < t < 57 else (0.0, 0.0)
                p = p + np.array([0, 0, dz])
                if rock:
                    q = L.quat_mul(np.array([math.cos(rock / 2), 0, math.sin(rock / 2), 0]), q)
        else:
            p, q, on = self.sam_storm(t)
            if self.PR is not None:
                # The clock runs back, and what was stamped on it comes off again: paid, the invoice, the quote, the sheet.
                u = (np.clip(t - self.UNDO, 0, 0.38) / 0.38)
                n = int((u >= 1).sum())
                self.PR.set_sam_print(self.face, 4 - n, 0.0, float(ss(float(u[n]), 0, 1)) if n < 4 else 0.0)
        self.sam.hide_render = not on
        self.sam.location, self.sam.rotation_quaternion = p, q

    # Sam's, in the storm: when, where on the picture (0..1 across, 0..1 down), how many metres from the lens.
    SKY = np.array([
        (88.05, 1.40, 0.66, 8.6), (88.45, 1.01, 0.46, 6.8), (88.90, 0.79, 0.31, 5.7), (89.35, 0.70, 0.285, 5.2), (89.85, 0.70, 0.34, 5.2), (90.35, 0.735, 0.45, 6.2), (90.85, 0.725, 0.59, 8.2),
        (91.35, 0.645, 0.70, 10.2), (91.85, 0.525, 0.735, 11.3), (92.35, 0.405, 0.68, 12.0), (92.80, 0.335, 0.56, 12.4), (93.25, 0.29, 0.42, 12.8), (93.70, 0.17, 0.32, 13.2), (94.20, -0.12, 0.30, 13.4),
    ])

    UNDO = np.array([89.72, 90.20, 90.68, 91.16])

    def sam_storm(self, t):
        """
        Sam's goes up with the rest, and is the one that comes in to the person: once
        round them in the still air in the middle, face to the lens, while the white floor
        is laid under it; then away along the hall to where the new line will take it.
        """
        import camera as CAM
        import storm as ST

        p0, q0 = self.SM.at(ST.SHAKE)
        a, away, end = ST.LIFT + 0.5, 93.05, 95.4
        if self.new is None or t >= end:
            return p0, q0, False
        import newline as NL

        # The lens now, and the place in its picture.
        e, l, fov = CAM.at(t)
        e, v = np.asarray(e, float), np.asarray(l, float) - np.asarray(e, float)
        v = v / np.linalg.norm(v)
        right = np.cross(v, [0, 0, 1.0])
        right /= np.linalg.norm(right)
        K = self.SKY
        x, y, d = (float(L.spline(K[:, 0], K[:, i], t)) for i in (1, 2, 3))
        h = math.tan(math.radians(fov) / 2)
        ray = v + right * ((x - 0.5) * 2 * h) + np.cross(right, v) * ((0.5 - y) * 2 * h * 9 / 16)
        W = e + ray / np.linalg.norm(ray) * d
        W[2] = 1.7 + 0.5 * np.logaddexp(0.0, (W[2] - 1.7) / 0.5)          # (it never dips to the floor)
        k0 = float(ST.ss(t, a, a + 0.85))
        p = p0 + np.array([0, 0, 1.6 * k0])
        p = p + (W - p) * k0
        # And away, low over the place where the line will come up.
        P1 = np.array(NL.sam_at(end)[0], float).reshape(-1)[:3]
        k1 = float(ST.s5((t - away) / (end - 0.1 - away)))
        p = p + (np.array([P1[0], P1[1], 0.92 + 2.2 * (1 - k1)]) - p) * k1
        # Its face to the lens, leaning a little this way and that, like everything the wind has.
        f = p - e
        f /= np.linalg.norm(f)
        up = np.cross(right, f)
        up /= np.linalg.norm(up)
        q = L.quat_from(np.stack([np.cross(f, up), f, up], 1))
        sway = L.quat_mul(L.quat_axis([0, 0, 1.0], np.array(0.34 * math.sin(1.9 * t + 0.6))), L.quat_axis([1.0, 0, 0], np.array(0.30 * math.sin(2.3 * t))))
        sway = L.quat_mul(L.quat_axis([0, 1.0, 0], np.array(0.16 * math.sin(1.3 * t + 1.0))), sway)
        q = L.quat_mul(q, sway)
        q = L.slerp(np.asarray(q0, float), q, ST.ss(t, a, a + 0.9))
        q = L.slerp(q, TL.FLAT_UP, float(ST.ss(k1, 0.10, 0.80)))
        return p, q, True

    # ------------------------------------------------------------------
    def light(self, t):
        import look

        self.grade, self.sun, self.air = look.at(t, self)
        if t < 0 or getattr(self, "at_door", False):
            import door

            # (Pictures are dealt out in any order: leaving the door puts back what it changed.)
            self.at_door = t < 0
            door.light(self, min(t, 0.0)) if t < 0 else door.leave(self)
