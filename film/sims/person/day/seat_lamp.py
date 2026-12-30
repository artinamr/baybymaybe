"""The seat of the trousers at the lamp through the film's lens, large: as it is and drawn even.   seat_lamp.py out.jpg wide t,t,t [way way]"""
from elbow_lamp import *
def spic(t, wide, way, S=330):
    return epic(t, wide, way, S, at="pelvis" if "pelvis" in g.i else list(g.i)[0], sh=(0, 0, -0.10), lamp=(-1.7, -2.4, 1.5), key=1.5)
if __name__ == "__main__":
    out, wide, ts, ways = av[0], float(av[1]), [float(x) for x in av[2].split(",")], av[3:] or ["asis", "both"]
    o = Image.new("RGB", (330 * len(ts), 330 * len(ways)))
    for j, w in enumerate(ways):
        for i, t in enumerate(ts): o.paste(spic(t, wide, w), (330 * i, 330 * j))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
