# restlist.py: the stills of the final film (sixty a second), by the encoder's own sums: the film's millisecond and its picture's number
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
meta = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
fps, n = 60, 9601
sec = n / fps
table = meta.get("map") or E.default_map((n - 1) / fps)
table = [[round(float(p), 4), round(min(float(t), sec), 4)] for p, t in table]
road = E.Road(table)
stops, _ = E.timeline()
out = []
for P in stops:
    t = min(sec - 1 / fps, road.at(P))
    k = min(n - 1, round(t * fps))
    out.append((P, t, k, round(k / fps * 1000)))
for P, t, k, ms in out:
    print(f"P {P:5.2f}  t {t:8.4f}  picture {k:5d}  {ms:6d}.png")
print(len(out), " ".join(str(o[3]) for o in out))
