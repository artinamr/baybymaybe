"""The words laid over frames, where the page puts them: python tools/words.py <dir> <out.jpg> <cols> <width> <t,t,...|from:to:step>"""
import os, sys
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import cards as K
F = os.path.join(HERE, "..", "film", "fonts")
W, H = 1440, 810
def font(px, wght):
    return ImageFont.truetype(os.path.join(F, "InterDisplay-Medium.ttf" if px > 28 else "Inter-Regular.ttf"), int(px))
def wrap(d, s, f, most):
    out, cur = [], ""
    for w in s.split(" "):  # (not at a gap that never breaks)
        n = (cur + " " + w).strip()
        if d.textlength(n, font=f) > most and cur: out.append(cur); cur = w
        else: cur = n
    return out + [cur]
def balance(d, s, f, most):
    n = len(wrap(d, s, f, most)); lo, hi = most * 0.4, most
    for _ in range(12):
        m = (lo + hi) / 2
        if len(wrap(d, s, f, m)) > n: lo = m
        else: hi = m
    return wrap(d, s, f, hi)
def title(d, s, f, most):
    """A title as the page sets it: each of its sentences begins a row of its own."""
    return [r for q in s.replace(". ", ".\n").split("\n") for r in balance(d, q, f, most)]
def lay(im, t, shade=True):
    im = im.convert("RGB").resize((W, H), Image.LANCZOS)
    cs = K.on(t)
    if not cs: return im
    lt = K.light(t); fg = (10, 11, 16) if lt else (246, 245, 242)
    if shade:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        mid = any(c[0] == "turn" and c[1] == "beat" for c in cs)
        low = any((c[0], c[1]) in K.LOW for c in cs)
        r = np.hypot((x - 0.05 * W) / (0.50 * W), (y - (0.74 if low else 0.26) * H) / (0.52 * H)) if not mid else np.hypot((x - W / 2) / (0.6 * W), (y - 0.9 * H) / (0.3 * H))
        a = np.interp(r, [0, .42, .66, .86, 1], [.5, .46, .30, .10, 0])[..., None]
        if mid: a = (np.interp(np.abs(x / W - 0.52), [0.05, 0.13], [0, 0.25]) * np.interp(H - y, [60, 112, 148, 230], [0, 1, 1, 0]))[..., None]
        bg = np.array([240, 239, 236] if lt else [5, 5, 7], np.float32)
        im = Image.fromarray(np.uint8(np.asarray(im, np.float32) * (1 - a) + bg * a))
    d = ImageDraw.Draw(im)
    for c in cs:
        if c[0] == "turn" and c[1] == "beat":
            # On both sides of the person, as the page does it.
            i = c[4].index(" No gaps"); l, r = c[4][:i], c[4][i + 1:]
            ft = font(int(round(0.0292 * W)), 500); y = H - 104 - 1.02 * 0.0292 * W
            d.text((0.444 * W - d.textlength(l, font=ft), y), l, font=ft, fill=fg); d.text((0.604 * W, y), r, font=ft, fill=fg)
            continue
        big = c[0] == "turn" and c[1] == "main"
        ft = font(95 if big else 55, 500); fl = font(19, 400)
        T = title(d, c[4], ft, (4.6 if big else 9.4 if c[1] == "main" else 10.6) * (95 if big else 55))
        L = wrap(d, c[5], fl, 380) if c[5] else []
        lh = (0.96 * 95 if big else 1.02 * 55); h = len(T) * lh + (18 + 28 * len(L) if L else 0)
        mid = c[0] == "turn" and c[1] == "beat"
        if mid: T = [c[4]]; h = lh
        y = H - 104 - h if mid else (0.83 * H - h if c[5] else 0.64 * H) if (c[0], c[1]) in K.LOW else 122
        for s in T: d.text(((W - d.textlength(s, font=ft)) / 2 if mid else 40, y), s, font=ft, fill=fg); y += lh
        y += 18
        for s in L: d.text((40, y), s, font=fl, fill=fg); y += 28
    return im
if __name__ == "__main__":
    dr, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    s = sys.argv[5]
    if ":" in s: a, b, st = map(float, s.split(":")); ts = list(np.arange(a, b + 1e-6, st))
    else: ts = [float(x) for x in s.split(",")]
    h = w * 9 // 16; ims = []
    for t in ts:
        p = os.path.join(dr, f"{int(round(t * 1000)):06d}.jpg")
        if not os.path.exists(p): p = os.path.join(dr, f"{int(round(t * 30)):05d}.jpg")      # (a moving preview: 30 a second)
        if not os.path.exists(p): continue
        im = lay(Image.open(p), t).resize((w, h), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), f"{t:g}", font=ImageFont.truetype("arial.ttf", max(12, w // 26)), fill=(255, 150, 40), stroke_width=2, stroke_fill=(0, 0, 0)); ims.append(im)
    rows = (len(ims) + cols - 1) // cols
    o = Image.new("RGB", (cols * w, rows * h))
    for i, a in enumerate(ims): o.paste(a, ((i % cols) * w, (i // cols) * h))
    o.save(out, quality=90); print(len(ims), o.size)
