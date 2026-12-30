"""Which whole runs of the film are there (plates with depth), and how many of each step."""
import os
S = "C:/Nerodyn/story-film/final/plates"
got = sorted(int(f[:-4]) for f in os.listdir(S) if f.endswith(".jxl") and f[0] != "n")
way = sorted(int(f[1:-4]) for f in os.listdir(S) if f.endswith(".jxl") and f[0] == "n")
runs = []
for k in got:
    if runs and runs[-1][1] == k - 1: runs[-1][1] = k
    else: runs.append([k, k])
print(len(got), "of the film,", len(way), "of the way in")
print("runs:", [(a, b) for a, b in runs if b > a])
print("every twelfth:", sum(1 for k in got if k % 12 == 0), "of 801")
