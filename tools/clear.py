"""
ROOM ON THE LAPTOP: throws away named folders of our own old trials, and nothing else.

    python tools/clear.py <folder under C:/Nerodyn/story-film> ...        says what would go
    python tools/clear.py go <folder> ...                                 does it

Refuses anything outside story-film, anything on the list of what must stay (or that holds it, or lies in it), and any folder
with a junction or link in it (a delete could follow it into another folder).
"""
import os
import shutil
import sys

ROOT = "C:/Nerodyn/story-film"
KEEP = ["final", "farm/p3", "surfaces", "tree", "assets", "safari", "save", "person/work/final", "person/work/set1355", "person/work/set1616", "person/lab", "person/dev", "sound/out", "sound/BRIEF.md"]
go = "go" in sys.argv[1:]
total = 0
for a in [x for x in sys.argv[1:] if x != "go"]:
    p = os.path.normcase(os.path.abspath(os.path.join(ROOT, a)))
    root = os.path.normcase(os.path.abspath(ROOT))
    if not p.startswith(root + os.sep) or not os.path.isdir(p):
        print("no such folder of ours:", a)
        continue
    held = [k for k in KEEP for q in [os.path.normcase(os.path.abspath(os.path.join(ROOT, k)))] if q == p or q.startswith(p + os.sep) or p.startswith(q + os.sep)]
    if held:
        print("STAYS:", a, "(", ", ".join(held), ")")
        continue
    n = b = 0
    link = os.path.isjunction(p) or os.path.islink(p)
    st = [p]
    while st and not link:
        with os.scandir(st.pop()) as it:
            for e in it:
                if e.is_symlink() or os.path.isjunction(e.path):
                    link = True
                    break
                if e.is_dir(follow_symlinks=False):
                    st.append(e.path)
                else:
                    n += 1
                    b += e.stat(follow_symlinks=False).st_size
    if link:
        print("STAYS: a link or junction in", a)
        continue
    total += b
    if go:
        shutil.rmtree(p)
    print(("gone " if go else "would go ") + f"{b / 1e9:6.2f} GB {n:6d} files  {a}")
print(f"{total / 1e9:.2f} GB in all")
