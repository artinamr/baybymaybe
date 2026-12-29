"""codecs.py <P> <codec> <codec> ... : those pictures of codecs.mjs against the first: light, colour, and how far apart once the grain is taken off."""
import sys
import numpy as np
from PIL import Image
P = sys.argv[1]; names = sys.argv[2:]
load = lambda c: np.asarray(Image.open(f"C:/Nerodyn/story-film/player/shots/codec-{c}-{P}.png").convert("RGB"), np.float64)
def soft(a, k=9):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :w].reshape(h // k, k, w // k, k, 3).mean((1, 3))
one = load(names[0])
for c in names:
    a = load(c); d = np.abs(soft(a) - soft(one))
    print(f"P {P} {c:5s} mean {a.mean((0, 1)).round(2)}  against {names[0]}: {d.mean():.3f}, worst patch {d.max():.2f}")
