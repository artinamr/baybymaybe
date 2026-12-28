"""A stand-in for the four second way in: the 97 drafts of 3.2 s, slowed down, 60 pictures a second, named like the final ones."""
import glob, os, sys
import numpy as np
from PIL import Image
SRC = "C:/Nerodyn/story-film/door-test/way/"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
names = {}
for f in glob.glob(SRC + "*.jpg"):
    n = os.path.basename(f)[:-4]
    names[-int(n[1:]) / 1000 if n[0] == "n" else int(n) / 1000] = f
t = np.array(sorted(names))
print(len(t), t[0], t[-1])
have = {}
def pic(i):
    if i not in have:
        for k in [k for k in have if k < i - 2]: del have[k]
        have[i] = np.asarray(Image.open(names[t[i]]).convert("RGB"), np.float32)
    return have[i]
N = 240
for k in range(N):
    s = -4.0 + k / 60
    x = np.interp(s * 0.8, t, np.arange(len(t)))
    i = int(min(x, len(t) - 2)); f = x - i
    a = pic(i) * (1 - f) + pic(i + 1) * f
    Image.fromarray((a + 0.5).astype(np.uint8)).save(f"{OUT}/n{round(-s * 1000):05d}.jpg", quality=93, subsampling=0)
print(sorted(os.listdir(OUT))[:2], sorted(os.listdir(OUT))[-2:], len(os.listdir(OUT)))
