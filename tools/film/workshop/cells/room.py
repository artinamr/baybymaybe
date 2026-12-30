"""How much my folder holds, by folder (hard links to other people's pictures counted apart: they cost nothing)."""
import os
R = "C:/Nerodyn/story-film/player"
rows = []
def walk(d):
    own = linked = n = 0
    st = [d]
    while st:
        q = st.pop()
        for e in os.scandir(q):
            if e.is_symlink() or e.is_junction():
                continue
            if e.is_dir(follow_symlinks=False): st.append(e.path); continue
            s = os.stat(e.path); n += 1
            if s.st_nlink > 1: linked += s.st_size
            else: own += s.st_size
    return own, linked, n
total = 0
loose = 0
for e in os.scandir(R):
    if e.is_symlink() or e.is_junction(): print("link:", e.name); continue
    if e.is_file(): loose += e.stat().st_size; continue
    o, l, n = walk(e.path); total += o
    rows.append((o, l, n, e.name))
for o, l, n, name in sorted(rows, reverse=True):
    print(f"{o / 1e6:8.0f} MB own {l / 1e6:7.0f} linked {n:6d} files  {name}")
print(f"{loose / 1e6:8.0f} MB loose files;  all of my own: {(total + loose) / 1e6:.0f} MB")
