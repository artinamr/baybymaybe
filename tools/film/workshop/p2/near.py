"""near.py: when does a cell count as done? With all its plates and the three on either side of it; and what does its stamp notice?"""
import os, shutil, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
src, base = "C:/Nerodyn/story-film/player/p2/plates/", "C:/Nerodyn/story-film/player/p2/near/"
count = [0]
def deal(gone=(), touch=(), more=()):
    count[0] += 1; dst = f"{base}{os.getpid()}-{count[0]}/"; os.makedirs(dst)
    for f in os.listdir(src):
        if f.split(".")[0] in gone: continue
        if f.split(".")[0] in touch: shutil.copy(src + f, dst + f); os.utime(dst + f, (time.time() - 500, time.time() - 500))
        else: os.link(src + f, dst + f)
    got = {}
    def choose(self, names):
        got["real"] = [(leg.at + a - self.lead, n, leg.pic.stamp(a, n)[:8]) for leg, a, n in self.parts if not leg.rough]
        got["of"] = len(self.parts)
        raise SystemExit
    E.Job.choose = choose
    sys.argv = ["encode.py", "--frames", "plates:" + dst[:-1], "--develop", "C:/Nerodyn/wt/farm/tools/develop.py", "--filler", "C:/Nerodyn/story-film/farm/m2", "--meta", "C:/Nerodyn/story-film/film.meta.json",
                "--count", "192", "--only", "hevc", "--out", dst + "site", "--work", dst + "work"]
    out = sys.stdout; sys.stdout = open(os.devnull, "w")
    try: E.main()
    except SystemExit: pass
    finally: sys.stdout = out
    return got
for say, kw in (("all of them", {}), ("without the third after it", {"gone": ["00098"]}), ("without the one before it, in the way in", {"gone": ["n00017"]}), ("without one of its own", {"gone": ["00040"]}),
                ("a neighbour drawn again", {"touch": ["00097"]}), ("one of its own drawn again", {"touch": ["00040"]})):
    print(f"{say:45s}", deal(**kw))
