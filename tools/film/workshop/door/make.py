"""A stand-in for the start screen: 65 angles of the lamp and 96 pictures of the way in, 960x540."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film"); sys.dont_write_bytecode = True
import encode as E
HERE = Path("C:/Nerodyn/story-film/player/door")
W, H = 960, 540
def quat(eye, at):
    f = np.array(at, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f)
    m = np.stack([r, u, -f], 1); w = math.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    if w > 1e-4: q = ((m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w)
    return q
eye, at, fovh = (5.4, -15.6, 2.1), (-3.6, 1.3, 4.75), 53
fov = math.degrees(2 * math.atan(math.tan(math.radians(fovh) / 2) * 9 / 16))
cam = [*eye, *quat(np.array(eye), at), fov]
lamp = {"pivot": [0, -2.3, 19.0], "hang": 11.5}
track = E.door_track(lamp, cam, 65, 16)
print("lamp at", [[round(v, 3) for v in track[i]] for i in (0, 16, 32, 48, 64)])
base = np.asarray(Image.open("C:/Nerodyn/story-film/out/door3/n03200.jpg").convert("RGB").resize((W, H), Image.LANCZOS), float) / 255
yy, xx = np.mgrid[0:H, 0:W]
(HERE / "pics").mkdir(exist_ok=True); (HERE / "way").mkdir(exist_ok=True)
def pic(i):
    u, v, ux, vx, uy, vy = track[i]
    a = math.radians(-16 + i * .5)
    cx = (0.60 + 0.62 * math.tan(a)) * W
    r = ((xx - cx) / 210) ** 2 + ((yy - 0.62 * H) / 150) ** 2
    light = np.exp(-r)
    # three posts' shadows that swing the other way
    for k in (-1, 0, 1):
        sx = (0.6 + .09 * k - 0.35 * math.tan(a)) * W + (yy - .55 * H) * (.4 * k - 1.2 * math.tan(a))
        light *= 1 - .75 * np.clip(1.4 - np.abs(xx - sx) / 9, 0, 1) * (yy > .5 * H)
    im = base * .5 + base * light[..., None] * np.array([1.5, 1.15, .75]) + light[..., None] * np.array([.05, .035, .015])
    im = Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).resize((W * 2, H * 2), Image.BICUBIC)
    d = ImageDraw.Draw(im); P = lambda al, up: ((u + ux * al + uy * up) * W * 2, (v + vx * al + vy * up) * H * 2)
    d.rectangle((0.5 * W * 2, 0, .72 * W * 2, .1 * H * 2), fill=(14, 14, 20)) if False else None
    d.line([P(0, .5), P(0, 8)], fill=(20, 18, 18), width=4)
    d.polygon([P(-.61, -.08), P(-.42, .18), P(-.12, .4), P(.12, .4), P(.42, .18), P(.61, -.08)], fill=(9, 11, 13))
    d.polygon([P(-.6, -.09), P(.6, -.09), P(.5, -.02), P(-.5, -.02)], fill=(255, 226, 180))
    return im.resize((W, H), Image.LANCZOS)
for i in range(65): pic(i).save(HERE / "pics" / f"{i:05d}.jpg", quality=93)
first = Image.open("C:/Nerodyn/story-film/m1/c/00000.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
a0 = pic(32)
for k in range(96):
    t = k / 96; e = t * t * (3 - 2 * t); z = 1 + 2.2 * e
    w, h = W / z, H / z; cx, cy = W * (.5 + .1 * e), H * (.5 - .25 * e)
    cx = min(W - w / 2, max(w / 2, cx)); cy = min(H - h / 2, max(h / 2, cy))
    im = a0.resize((W, H), Image.BICUBIC, box=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    Image.blend(im, first, min(1, max(0, (t - .45) / .5))).save(HERE / "way" / f"n{round((96 - k) * 1000 / 30):05d}.jpg", quality=93)
m = json.load(open("C:/Nerodyn/story-film/film.meta.json"))
m["door"] = {"reach": 16, "focus": [0.6, 0.42], "lamp": lamp, "camera": cam}
json.dump(m, open(HERE / "meta.json", "w"))
