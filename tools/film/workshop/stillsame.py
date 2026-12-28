import importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
S = "C:/Nerodyn/story-film/player/shots/"
for i in range(4):
    try: a, b = (np.asarray(Image.open(f"{S}same-{i}-{k}.png").convert("RGB"), np.float32) for k in ("film", "still"))
    except FileNotFoundError: continue
    h, w, _ = a.shape
    m = np.ones((h, w), bool); m[int(h * .9):, int(w * .78):] = False       # (without the mark)
    d = (b - a)
    s = lambda x: x[:h // 20 * 20, :w // 20 * 20].reshape(h // 20, 20, w // 20, 20, 3).mean((1, 3))
    q = s(b) - s(a)
    g = np.array([0.2126, 0.7152, 0.0722])
    A, B = (np.asarray(Image.fromarray(np.uint8(x @ g)).resize((960, 540), Image.BOX), np.float32) for x in (a, b))
    print(f"{i}: {w}x{h}, pixel by pixel {np.abs(d)[m].mean():.2f} of 255; 20 px patches {np.abs(q).mean():.2f}, 99% {np.percentile(np.abs(q), 99):.2f}; brightness {(a @ g)[m].mean():.2f} -> {(b @ g)[m].mean():.2f}; colour {a[m].mean(0).round(2)} -> {b[m].mean(0).round(2)}; beside {E.beside(A, B):.2f} px")
