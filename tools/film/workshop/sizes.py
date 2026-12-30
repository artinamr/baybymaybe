import os, sys
root = "C:/Nerodyn/story-film/player"
tot = {}
seen = set()
for d, _, fs in os.walk(root):
    top = os.path.relpath(d, root).replace("\\", "/").split("/")
    key = "/".join(top[:2]) if top[0] in ("p3", "critic", "door", "standin", "cells") else top[0]
    for f in fs:
        try: s = os.stat(os.path.join(d, f))
        except OSError: continue
        t = tot.setdefault(key, [0, 0, 0])
        t[0] += 1
        if s.st_nlink > 1: t[2] += s.st_size
        else: t[1] += s.st_size
own = 0
for k, (n, a, b) in sorted(tot.items(), key=lambda x: -x[1][1] - x[1][2]):
    own += a
    if a + b > 1e6: print(f"{k:28s} {n:6d} files  {a/1e6:7.1f} MB own  {b/1e6:7.1f} MB linked")
print(f"own in all: {own/1e6:.0f} MB")
