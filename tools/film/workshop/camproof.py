"""camproof.py <film.meta.json>: the camera as the page gets it from that file, and the studio's own beside it, for camproof.mjs."""
import json, math, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import meta as M

P = "C:/Nerodyn/story-film/player/"
keys = json.load(open(sys.argv[1], encoding="utf-8"))["camera"]
open(P + "cam-keys.bin", "wb").write(b"".join(struct.pack("<9f", *map(float, k)) for k in keys))
print(len(keys), "keys")
truth = {}
for k in range(-240, 9601):
    e, r, u, d, f = M.basis(k / 60)
    truth[k] = [*map(float, (*e, *r, *u, *d)), math.tan(math.radians(f) / 2)]
json.dump(truth, open(P + "cam-truth.json", "w"))
