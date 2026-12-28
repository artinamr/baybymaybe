"""The two joins of the start screen: lamp picture 32 against the way in's first; its last against the film's first."""
import importlib.util, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
T = "C:/Nerodyn/story-film/door-test/"
W = sorted(Path(T + "way").iterdir())
print(len(W), W[0].name, W[1].name, W[-1].name)
load = lambda f, s=(960, 540): np.asarray(Image.open(f).convert("RGB").resize(s, Image.LANCZOS), np.float32)
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
def say(name, a, b):
    d = np.abs(a - b)
    soft = lambda x: np.asarray(Image.fromarray(np.uint8(x)).resize((240, 135), Image.BOX), np.float32)
    s = np.abs(soft(a) - soft(b))
    print(f"{name}: mean {d.mean():.2f}, 99% {np.percentile(d, 99):.0f} of 255; without the noise mean {s.mean():.2f}, 99% {np.percentile(s, 99):.0f}, most {s.max():.0f}; beside {E.beside(a @ L, b @ L):.2f} px; brightness {(a @ L).mean():.2f} and {(b @ L).mean():.2f}; colour {a.mean((0, 1)).round(1)} and {b.mean((0, 1)).round(1)}")
    return d
a, b = load(T + "00032.jpg"), load(T + "way/n03200.jpg")
d1 = say("lamp 32 -> way in's first", a, b)
c, d = load(T + "way/000000.jpg"), load("C:/Nerodyn/story-film/m1/c/00000.jpg")
d2 = say("way in's last -> film's first", c, d)
say("way in n00033 -> 000000", load(T + "way/n00033.jpg"), c)
say("film 0 -> film 1", d, load("C:/Nerodyn/story-film/m1/c/00001.jpg"))
s = Image.new("RGB", (960 * 3 // 2, 540 * 2 // 2 + 30))
def put(x, y, im, t):
    q = Image.fromarray(np.uint8(np.clip(im, 0, 255))).resize((480, 270), Image.LANCZOS); ImageDraw.Draw(q).text((6, 4), t, fill=(255, 220, 160)); s.paste(q, (x, y))
put(0, 0, a, "lamp 32"); put(480, 0, b, "n03200"); put(960, 0, d1 * 6, "difference x6")
put(0, 285, c, "000000"); put(480, 285, d, "film's first"); put(960, 285, d2 * 6, "difference x6")
s.save("C:/Nerodyn/story-film/player/shots/joins.jpg", quality=92)
# how fast the picture changes along the way: frame to frame, and the speed of the camera by phase
fs = [f for f in sorted(Path(T + "way").glob("n*.jpg"), reverse=True)] + [Path(T + "way/000000.jpg")]
g = [np.asarray(Image.open(f).convert("L").resize((480, 270), Image.BOX), np.float32) for f in fs]
print("change from one to the next (mean of 255), every 0.2 s:", " ".join(f"{np.abs(g[i + 1] - g[i]).mean():.1f}" for i in range(0, 96, 6)))
