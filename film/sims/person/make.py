"""
The person, from the source data to the four files of film/data/person, step by step and in order.

    python make.py list                 every step: what it does, what it writes, when that was last written
    python make.py from=B               the clothes again through the whole part, and everything after (25 minutes)
    python make.py from=E to=splice     some of it
    python make.py only=fall,A,bake     just these, in this order

If a run is cut off: "list" shows which files are new; go on with from=<the first step that is missing>. Every step
writes its file beside the old one first and renames it when it is finished, so a cut never leaves half a file.

NEW      the folder with the person.py that is being worked on and its data/person (default story-film/person/lab)
WORKDIR  the folder for the large files on the way (default story-film/person/work/final); each step's own words go to
         WORKDIR/log/<step>.txt

Steps marked "kept" are not run unless they are named with only=: what they found was looked at and accepted, and is kept
as it is (kept/moves.npz, kept/dressed.npz). Running them again finds something slightly different.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
E = dict(os.environ)
E.setdefault("NEW", "C:/Nerodyn/story-film/person/lab")
E.setdefault("WORKDIR", "C:/Nerodyn/story-film/person/work/final/")
W, N = E["WORKDIR"], E["NEW"] + "/data/person/"
# name, command, what it writes, what it does, kept
STEPS = [
    ("body", "body.py", [W + "body.npz", N + "rig.npz"], "MakeHuman's base body (CC0), made ordinary and neither man nor woman; its 74 bones", 0),
    ("hand", "hand.py", [W + "grip.npz"], "where a bar lies in the closed hand", 0),
    ("savegrip", "savegrip.py", [N + "rig.npz"], "puts that place into the bones' file", 0),
    ("boots", "boots.py", [W + "boots.npz"], "the work boots, built round the foot", 0),
    ("head", "head.py", [W + "head.npz"], "the skull and neck without a face", 0),
    ("garments", "garments.py", [W + "garb.npz"], "the clothes as flat panels, sewn", 0),
    ("dress", "take.py dress", [W + "dressed.npz"], "the clothes let fall on the resting body", 1),
    ("figure", "figure.py", [W + "cloth_w.npy", N + "figure.npz"], "all parts with their weights, seams, pockets, belt, hands", 0),
    ("helm", "opt_helm.py", [N + "moves.npz"], "the body's way through the stroke at the wheel (searched)", 1),
    ("start", "start_fit.py", [N + "moves.npz"], "the lunge the film opens with", 1),
    ("fall", "fall.py save", [N + "moves.npz"], "the arms' fall after letting go (a simulated pair of arms). Again after any change of _letting, HANG, RIDE, BACK, GONE or _watch_state in person.py", 0),
    ("B", "chain.py B", [W + "take_start.npy"], "clothes: the start, -4 to 0 s", 0),
    ("A", "chain.py A", [W + "take_helm.npy", W + "take_off.npy"], "clothes: once round at the wheel, letting go, the storm, to 98.8 s", 0),
    ("E", "chain.py E", [W + "take_end.npy"], "clothes: the lamp and the way out, from just before P.END_AT (145 s) to 160.3 s", 0),
    ("steps", "first_step.py d70 0.70 160.3 0.4", [W + "try_d70.npy"], "the same from 151.2 on with rougher, softer trouser legs (they then break over the boots)", 0),
    ("splice", "splice.py try_d70", [W + "take_end.npy"], "puts the two together", 0),
    ("walk", "keep_walk.py set1355 150.3 151.2 153.0 153.8", [W + "take_end.npy"], "eases the lamp's clothes into those of the walk as it was accepted (needs WORKDIR/set1355/take_end.npy and person/work/set1355; without them the walk simply keeps the clothes of E and steps)", 1),
    ("S", "chain.py S", [W + "take_stand.npy"], "clothes: standing, one round of it", 0),
    ("bake", "bake.py 400", [N + "folds.npz"], "all folds taken back to the resting body and packed", 0),
    ("left", "left_patch.py C:/Nerodyn/story-film/person/work/set1616 40", [N + "folds.npz"], "the left sleeve's folds for the letting go, hung on behind an older set (left_all.sh makes them): only needed to change that arm and nothing else; A has them already", 1),
]


def when(f):
    return time.strftime("%d %b %H:%M", time.localtime(os.path.getmtime(f))) + " %7.1f MB" % (os.path.getsize(f) / 1e6) if os.path.exists(f) else "not there"


if __name__ == "__main__":
    A = dict(a.split("=", 1) if "=" in a else (a, "") for a in sys.argv[1:])
    names = [s[0] for s in STEPS]
    if "list" in A or not A:
        print("person.py of", N[:-12], "| large files in", W)
        for n, c, out, say, kept in STEPS:
            print("%-9s %-34s %s%s" % (n, c, say, " (kept)" if kept else ""))
            for f in out:
                print("%-9s     %-60s %s" % ("", f.replace("C:/Nerodyn/story-film/person/", ""), when(f)))
        sys.exit()
    if "only" in A:
        todo = [STEPS[names.index(n)] for n in A["only"].split(",")]
    else:
        a, b = names.index(A.get("from", names[0])), names.index(A.get("to", names[-1]))
        todo = [s for s in STEPS[a:b + 1] if not s[4]]
    os.makedirs(W + "log", exist_ok=True)
    os.makedirs(N, exist_ok=True)
    for n, c, out, say, kept in todo:
        t0 = time.time()
        if n == "splice":
            for f in ("take_end_before.npy", "take_end_before_t.npy"):
                if os.path.exists(W + f):
                    os.remove(W + f)
        with open(W + f"log/{n}.txt", "w") as f:
            r = subprocess.run([sys.executable, *c.split()], cwd=HERE, env=E, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
        line = "%-9s %s, %.0f s (%s)" % (n, "done" if r.returncode == 0 else "FAILED: see log/%s.txt" % n, time.time() - t0, time.strftime("%H:%M"))
        print(line, flush=True)
        open(W + "log/all.txt", "a").write(line + "\n")
        if r.returncode:
            sys.exit(1)
