import re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import numpy as np
import crowd
C = crowd.Crowd()
off = np.sort(C.off[C.go]).round(2)
src = open("C:/Nerodyn/wt/story/components/story/film/tally.ts", encoding="utf-8").read()
mine = np.array([float(x) for x in re.findall(r"\d+\.\d+", src[src.index("const LEAVE"):src.index("].map(at);")])])
print(len(off), len(mine), "largest difference", np.abs(off - mine).max() if len(off) == len(mine) else "-")
print("first gives up", C.when[C.go].min().round(2), "over the edge", off[0], "...", off[-1])
print(off.tolist())
