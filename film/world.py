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
    (34.6, "8:15 PM", 0),
    (35.4, "10:02 PM", 0),
    (36.0, "12:47 AM", 0),
    (36.5, "2:26 AM", 0),
    (37.0, "4:31 AM", 0),
    (37.6, "6:50 AM", 0),
    (38.4, "8:44 AM", 0),
    (39.2, "9:13 AM", 0),
    (46.6, "ONCE", 0),
    (50.1, "TWICE", 0),
    (53.6, "3 TIMES", 0),
    (55.3, "PAID", 0),
    (59.0, "", 0),
    (64.6, "A YEAR LATER", 0),
    (70.0, "11:47 PM", 0),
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

    # ------------------------------------------------------------------
    def pose(self, t):
        T = TM
        o = self.o
        self.board.pose(t)
        old = t < 96.0
        if self.drive:
            self.drive.pose(t)
        if self.old:
            self.old.pose(t, hide=(self.SM.SLOT_A, self.SM.SLOT_B, self.SM.SLOT_B + 1, self.SM.SLOT_B + 2))
        if self.phone:
            on = t < 47 or 66 < t < 97
            self.phone.show(on)
            if on:
                self.phone.pose(t)
        if self.inbox:
            self.inbox.pose(t)
        if self.presses:
            self.presses.pose(t)
        if self.lost:
            self.lost_pose(t)
        if self.person:
            self.person_pose(t)
        if self.new:
            on = t >= 92.6
            self.new.show(on)
            if on:
                self.new.pose(t)
        self.sam_pose(t)
        self.light(t)

    def lost_pose(self, t):
        pass

    def person_pose(self, t):
        import person as PE

        self.person.pose(PE.helm(float(TM.wheel(t))))

    def sam_pose(self, t):
        if t < 98:
            p, q = self.SM.at(t)
            on = True
            if self.PR is not None:
                dz, rock = self.PR.hop(t, float(p[0])) if 45 < t < 57 else (0.0, 0.0)
                p = p + np.array([0, 0, dz])
                if rock:
                    q = L.quat_mul(np.array([math.cos(rock / 2), 0, math.sin(rock / 2), 0]), q)
        self.sam.location, self.sam.rotation_quaternion = p, q
        # Its shoe: under it wherever a belt carries it.
        s = t < 32.3 or 43.0 < t < 62.0
        self.shoe.hide_render = not s
        if s:
            up = L.quat_rot(q, np.array([0, 0, 1.0]))
            self.shoe.location = p - up * 0.275
            self.shoe.rotation_quaternion = q

    # ------------------------------------------------------------------
    def light(self, t):
        import look

        self.grade, self.sun, self.air = look.at(t, self)
