"""Is a mix of two neighbouring lamp pictures enough? The middle picture of three, guessed from its two neighbours (a whole
degree apart: twice what the page has to bridge), against the real one: plainly mixed, and with the lamp itself moved."""
import sys, importlib.util, math
import numpy as np
from PIL import Image, ImageDraw
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
def quat(eye, at):
    f = np.array(at, float) - np.array(eye, float); f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    m = np.array([r, u, -f]).T
    w = math.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    return [(m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w]
fov = math.degrees(2 * math.atan(math.tan(math.radians(53) / 2) * 9 / 16))
T = np.array(E.door_track({"pivot": [0, -2.3, 19.0], "hang": 11.5}, [5.4, -15.6, 2.1, *quat((5.4, -15.6, 2.1), (-3.6, 1.3, 4.75)), fov], 65, 16))
D = sys.argv[1] if len(sys.argv) > 1 else "C:/Nerodyn/story-film/door-test/"
load = lambda i: np.asarray(Image.open(f"{D}{i:05d}.jpg").convert("RGB"), np.float32) / 255
def sample(im, u, v):
    H, W, _ = im.shape
    x = np.clip(u * W - 0.5, 0, W - 1.001); y = np.clip(v * H - 0.5, 0, H - 1.001)
    i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (im[j, i] * (1 - fx) + im[j, i + 1] * fx) * (1 - fy) + (im[j + 1, i] * (1 - fx) + im[j + 1, i + 1] * fx) * fy
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def warped(a, b, ta, tb, t, mix, wide):
    H, W, _ = a.shape
    v, u = np.mgrid[0:H, 0:W]; u = (u + 0.5) / W; v = (v + 0.5) / H
    U, V, ux, vx, uy, vy = t
    d = ux * vy - uy * vx
    qx = (vy * (u - U) - uy * (v - V)) / d; qy = (-vx * (u - U) + ux * (v - V)) / d
    shade = (1 - ss(0.66, 0.66 + wide, abs(qx))) * ss(-0.42 - wide, -0.42, qy) * (1 - ss(0.62, 0.62 + wide, qy))
    cable = (1 - ss(0.03, 0.03 + 0.7 * wide, abs(qx))) * ss(0.3, 0.6, qy)
    w = np.maximum(shade, cable)
    def at(q): return u + (q[0] + q[2] * qx + q[4] * qy - u) * w, v + (q[1] + q[3] * qx + q[5] * qy - v) * w
    return sample(a, *at(ta)) * (1 - mix) + sample(b, *at(tb)) * mix
if __name__ == "__main__":
    rows = []
    for mid in (32, 20, 44, 10, 54):
        a, m, b = load(mid - 1), load(mid), load(mid + 1)
        plain = (a + b) / 2
        hung = warped(a, b, T[mid - 1], T[mid + 1], T[mid], 0.5, 0.32)
        H, W, _ = a.shape
        U, V = T[mid][:2]
        x, y = int(U * W), int(V * H)
        lamp = np.zeros((H, W), bool); lamp[max(0, y - 70):y + 50, max(0, x - 110):x + 110] = True
        say = lambda im, k: math.sqrt(float(((im - m)[k] ** 2).mean())) * 255
        big = lambda im, k: float(np.percentile(np.abs(im - m).max(-1)[k], 99.9)) * 255
        print(f"{mid}: at the lamp, rms {say(plain, lamp):.1f} mixed, {say(hung, lamp):.1f} moved (99.9%: {big(plain, lamp):.0f}, {big(hung, lamp):.0f}); elsewhere rms {say(plain, ~lamp):.2f} (99.9%: {big(plain, ~lamp):.0f}); neighbours differ there by rms {math.sqrt(float(((a - b)[~lamp] ** 2).mean())) * 255:.2f}")
        for im, n in ((plain, "mixed"), (hung, "moved"), (m, "real")):
            c = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).crop((x - 110, 0, x + 110, 130)).resize((660, 390), Image.LANCZOS)
            ImageDraw.Draw(c).text((6, 372), f"{mid} {n}", fill=(255, 255, 255)); rows.append(c)
        e = np.abs(hung - m).max(-1)
        if mid in (32, 20): Image.fromarray(np.uint8(np.clip(e * 8, 0, 1) * 255)).save(f"C:/Nerodyn/story-film/player/shots/err{mid}.png")
    s = Image.new("RGB", (660 * 3, 390 * 5))
    for k, c in enumerate(rows): s.paste(c, (k % 3 * 660, k // 3 * 390))
    s.save("C:/Nerodyn/story-film/player/shots/blend.jpg", quality=90)
