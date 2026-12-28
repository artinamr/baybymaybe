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
import lib as L
import mats as M
import tile as TL
import timeline as TM


def ss(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def clock_text(t):
    """The wall's clock, as text."""
    h = TM.hours(t) % 24
    m = int(round(h * 60 + 1e-6)) % 1440
    hh, mm = divmod(m, 60)
    return f"{(hh - 1) % 12 + 1}:{mm:02d} {'AM' if hh < 12 else 'PM'}"


BOARD = [
    (-9.0, "", 0),
    (0.35, "THE QUIET LEAK", 0),
    (9.0, "7:33 PM", 0),
    (14.6, "7:36 PM", 0),
    (16.0, "7:38 PM", 0),
    (24.6, "53%", 0),
    (27.2, "7:39 PM", 0),
    (32.6, "7:40 PM", 0),
    (34.6, "8:15 PM       ", 0),
    (35.4, "10:02 PM      ", 0),
    (36.0, "12:47 AM      ", 0),
    (36.5, "2:26 AM       ", 0),
    (37.0, "4:31 AM       ", 0),
    (37.6, "6:50 AM       ", 0),
    (38.4, "8:44 AM       ", 0),
    (39.2, "9:13 AM       ", 0),
    (46.6, "ONCE", 0),
    (50.1, "TWICE", 0),
    (53.6, "3 TIMES", 0),
    (55.3, "PAID", 0),
    (59.0, "", 0),
    (64.6, "A YEAR LATER", 0),
    (70.0, "11:47 PM", 0),
    # The turn: the clock runs back, and the board has turned its flaps to their white side.
    (90.6, "10:52 PM", 1),
    (93.4, "9:36 PM", 1),
    (94.3, "8:41 PM", 1),
    (95.1, "8:05 PM", 1),
    (95.9, "7:38 PM", 1),
    (103.6, "7:40 PM", 1),
    (108.8, "7:41 PM", 1),
    (113.7, "3:12 AM", 1),
    (118.6, "", 1),
    (121.0, "ONCE", 1),
    (129.4, "PAID", 1),
    (132.4, "", 1),
    (137.2, "ONE YEAR ON", 1),
    (143.6, "6:00 PM", 1),
]


class World:
    def __init__(self, parts=("hall", "board", "lost", "drive", "old", "phone", "inbox", "presses", "person", "new")):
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
        self.sam = L.obj("sam", TL.sam_mesh(face), c)
        self.sam.rotation_mode = "QUATERNION"
        self.shoe = L.obj("sam.shoe", TL.shoe("samshoe"), c)
        self.shoe.rotation_mode = "QUATERNION"

        self.rig_works()
        self.storm = None
        import evening as EV

        self.evening = EV.Evening()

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
            take(self.old.riders.tiles)
        if self.inbox:
            take(self.inbox.tiles)
        if self.phone and hasattr(self.phone, "tiles"):
            take(self.phone.tiles)
        self.taken = T
        self.storm = ST.Storm(np.concatenate(P), np.concatenate(Q), np.concatenate(I), np.concatenate(N))
        self.flock = L.Copies("storm", TL.mesh("storm", [M.china()]), self.storm.n, L.collection("storm"))
        self.flock.set(id=self.storm.id, tone=self.storm.tone, glow=np.zeros(self.storm.n))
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
        self.hall.oak.outputs[0].default_value = ss(t, 91.2, 96.8)     # (day comes, and it is clean oak)
        if self.storm:
            for cp in self.taken:
                cp.ob.hide_render = blow
            self.flock.ob.hide_render = not blow
            if blow:
                import camera as CAM

                p, q = self.storm.at(t, CAM.at(t)[0] if t < 97 else None)
                self.flock.set(pos=p, rot=q)
                self.pose_bed(t)
        if self.person:
            self.person_pose(t)
        if self.new:
            on = t >= 92.7
            self.new.show(on)
            if on:
                self.new.pose(t)
        self.sam_pose(t)
        self.hall.open_door(self.evening.pose(t))
        self.hall.flex(3, 1 - ss(t, 29.2, 29.7) * (1 - ss(t, 32.35, 32.75)))     # (it would hang across Sam's name)
        self.light(t)

    def pose_old(self, t):
        if self.drive:
            self.drive.pose(t)
        if self.old:
            self.old.pose(t, hide=(1000, self.SM.SLOT_A, self.SM.SLOT_B, self.SM.SLOT_B + 1, self.SM.SLOT_B + 2))   # (1000: Sam's place on the climbing belt)
            if self.PR is not None and 45 < t < 57:
                self.PR.rattle(self.old, t)   # the blow goes through every tile on the line
        if self.phone:
            on = t < 47 or 66 < t < 97
            self.phone.show(on)
            if on:
                self.phone.pose(t)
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
        self.sam.hide_render = not on
        self.sam.location, self.sam.rotation_quaternion = p, q
        # Its shoe: under it wherever a belt carries it.
        s = t < 32.3 or 43.0 < t < 62.0
        self.shoe.hide_render = not s
        if s:
            up = L.quat_rot(q, np.array([0, 0, 1.0]))
            self.shoe.location = p - up * 0.275
            self.shoe.rotation_quaternion = q

    def sam_storm(self, t):
        """Sam's goes up with the rest, passes close by the lens, and comes down where the new line will lift it."""
        import storm as ST

        p0, q0 = self.SM.at(ST.SHAKE)
        end = 95.4
        if self.new is None or t >= end:
            return p0, q0, False
        import newline as NL

        P1, H1 = NL.sam_at(end)
        P1 = np.array(P1, float).reshape(-1)[:3]
        a = ST.LIFT + 0.5
        # A wide spiral in to the person, once round, and away to the left end of the line.
        u = np.clip((t - a) / (end - a), 0, 1)
        k0, k1 = float(ST.ss(u, 0.0, 0.34)), float(ST.s5((u - 0.62) / 0.38))
        r = 8.6 - 2.6 * math.sin(math.pi * np.clip((u - 0.15) / 0.55, 0, 1))
        th = math.radians(-20 + 400 * u)
        z = 3.4 + 7.0 * u
        W = np.array([ST.CX + r * math.cos(th), ST.CY + r * math.sin(th), z])
        up = np.array([p0[0], p0[1], p0[2] + 3.0 * float(ST.ss(u, 0, 0.25))])
        p = up + (W - up) * k0
        land = np.array([P1[0], P1[1], 0.92 + 1.6 * (1 - k1)])
        p = p + (land - p) * k1
        yaw = math.atan2(math.cos(th), -math.sin(th))
        q = L.quat_mul(L.quat_axis([0, 0, 1.0], np.array(yaw)), L.quat_axis([1.0, 0, 0], np.array(1.2 * (t - a))))
        q = L.slerp(np.asarray(q0, float), q, k0)
        q = L.slerp(q, TL.FLAT_UP, float(ST.ss(u, 0.66, 0.94)))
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
