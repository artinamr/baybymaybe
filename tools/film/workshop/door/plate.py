"""plate.py <n ...>: plates of the start screen as the encoder develops them (at t = -4), beside the old preview of the same angle"""
import sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import numpy as np
from PIL import Image
import encode as E
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 3)
for n in map(int, sys.argv[1:]):
    f = f"C:/Nerodyn/story-film/final/door/{n:05d}.jxl"
    t = time.time(); a = dev.picture(f, -4.0); s = time.time() - t
    b = dev.picture(f, 0.0)
    old = np.asarray(Image.open(f"C:/Nerodyn/story-film/door-test/{n:05d}.jpg").convert("RGB").resize((960, 540), Image.LANCZOS), np.float32) / 255
    small = np.asarray(Image.fromarray(np.uint8(a * 255 + .5)).resize((960, 540), Image.LANCZOS), np.float32) / 255
    print(n, a.shape, f"{s:.1f} s; mean at -4 {a.mean():.4f}, developed at 0 {b.mean():.4f}, the old preview {old.mean():.4f}")
    Image.fromarray(np.uint8(np.concatenate([small, old], 1) * 255)).save(f"C:/Nerodyn/story-film/player/door/plates/{n:05d}.jpg", quality=92)
