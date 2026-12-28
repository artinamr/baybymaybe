"""The lamp's calculated place on the real pictures: its middle, a metre along it and a metre up it, and the box round it that the page moves."""
import sys, importlib.util, json, math
from PIL import Image, ImageDraw
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
def quat(eye, at):
    import numpy as np
    f = np.array(at, float) - np.array(eye, float); f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    m = np.array([r, u, -f]).T
    w = math.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    return [(m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w]
across = float(sys.argv[1]) if len(sys.argv) > 1 else 53
eye, at = (5.4, -15.6, 2.1), (-3.6, 1.3, 4.75)
fov = math.degrees(2 * math.atan(math.tan(math.radians(across) / 2) * 9 / 16))
T = E.door_track({"pivot": [0, -2.3, 19.0], "hang": 11.5}, [*eye, *quat(eye, at), fov], 65, 16)
D = "C:/Nerodyn/story-film/door-test/"
cells = []
for i in [0, 8, 16, 24, 32, 40, 48, 56, 64]:
    im = Image.open(f"{D}{i:05d}.jpg").convert("RGB"); W, H = im.size
    d = ImageDraw.Draw(im)
    u, v, ux, vx, uy, vy = T[i]
    P = lambda x, y: ((u + ux * x + uy * y) * W, (v + vx * x + vy * y) * H)
    d.line([P(-0.66, -0.4), P(0.66, -0.4), P(0.66, 0.62), P(-0.66, 0.62), P(-0.66, -0.4)], fill=(80, 255, 120))
    d.line([P(0, 0.4), P(0, 3)], fill=(80, 180, 255))
    x, y = P(0, 0)
    c = im.crop((int(x) - 130, 0, int(x) + 130, 190)).resize((520, 380), Image.LANCZOS)
    ImageDraw.Draw(c).text((6, 360), f"{i}  u {u:.3f} v {v:.3f}", fill=(255, 255, 255))
    cells.append(c)
s = Image.new("RGB", (520 * 3, 380 * 3))
for k, c in enumerate(cells): s.paste(c, (k % 3 * 520, k // 3 * 380))
s.save("C:/Nerodyn/story-film/player/shots/track.jpg", quality=90)
