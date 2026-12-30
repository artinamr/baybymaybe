"""Which cells of 96 have all their plates at home: python -B cells/whichcells.py"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import farm
last = farm.length() - 1
have = {f.name[:-4] for f in (farm.FINAL / "plates").glob("*.jxl")}
for k in range(-(-(farm.LEAD + last + 1) // farm.CELL)):
    ps = farm.pictures(k, last)
    n = sum(farm.name(p) in have for p in ps)
    if n > len(ps) * .3:
        print(k, farm.name(ps[0]), farm.name(ps[-1]), n, "of", len(ps))
