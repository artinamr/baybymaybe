"""
The words of the sheets, laid by the page's own rules (wt/story app/story/story.css) at a window's size over the film's pictures: how well
they can be read, how far they are from the nearest sheet.   pagewords.py <dir> <WxH> <from> <to> [out.jpg t]
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.argv, ARG = sys.argv[:1], sys.argv[1:]
from base import *
import cards as K, newline as NL
from plan import View, cam_of
F = "C:/Nerodyn/wt/farm-day/film/fonts/"
clamp = lambda a, x, b: max(a, min(x, b))
GROUND, BG, INK = 0.34, np.array([240, 239, 236], float), np.array([10, 11, 16], float)
def lum(a):
    a = np.asarray(a, float) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return a @ np.array([0.2126, 0.7152, 0.0722])
def layout(W, H):
    vw, vh = W / 100, H / 100
    pic, g = max(vw, 1.7778 * vh), clamp(20, 4 * vw, 72)
    title = clamp(34, min(3.85 * vw, 7.1 * vh), 76)
    room = 50 * vw - 20.6 * pic - g - 34
    ft, fl = min(title, room / 5.98), clamp(17, min(1.32 * vw, 2.45 * vh), 21)
    return dict(pic=pic, g=g, top=clamp(92, 15 * vh, 170), ft=ft, fl=fl, room=room, gap=clamp(14, 1.25 * vw, 22), wide=min(46 * vw, 760))
def lines(d, W, H):
    """[(x, y, text, font, size)]"""
    L = layout(W, H)
    T, U = ImageFont.truetype(F + "InterDisplay-Medium.ttf", L["ft"]), ImageFont.truetype(F + "Inter-Regular.ttf", L["fl"])
    ls = -0.038 * L["ft"]
    c = next(c for c in K.CARDS if c[:2] == ("new-platform", "main"))
    wide = lambda s, f, k=0.0: d.textlength(s, font=f) + k * len(s)
    def wrap(s, f, most, k=0.0):
        out, cur = [], ""
        for w in s.split():
            n = (cur + " " + w).strip()
            if wide(n, f, k) > most and cur: out.append(cur); cur = w
            else: cur = n
        return out + [cur]
    def balance(s, f, most, k=0.0):
        n = len(wrap(s, f, most, k)); lo, hi = most * 0.35, most
        for _ in range(14):
            m = (lo + hi) / 2
            if len(wrap(s, f, m, k)) > n: lo = m
            else: hi = m
        return wrap(s, f, hi, k)
    most = min(17 * d.textlength("0", font=T), L["wide"])
    most = min(most, L["room"] * 1.02)
    y = L["top"]; out = []
    for s in balance(c[4], T, most, ls):
        out.append((L["g"], y, s, T, L["ft"], wide(s, T, ls), ls)); y += 1.02 * L["ft"]
    y += L["gap"]
    m2 = min(16.3 * L["fl"], L["room"])
    for sent in c[5].replace(". ", ".|").split("|"):
        for s in (balance(sent, U, m2) if wide(sent, U) > m2 else [sent]):
            out.append((L["g"], y + 0.23 * L["fl"], s, U, L["fl"], wide(s, U), 0.0)); y += 1.46 * L["fl"]
    return out, y
def crop(im, W, H, fx=0.6, fy=0.42):
    """The window onto the picture (film/picture.ts frameUp)."""
    give = 0.0055
    film, win = 16 / 9, W / H
    wide, tall = min(1, win / film), min(1, film / win)
    hx, hy = 0.5 * (1 - 2.2 * give) * wide, 0.5 * (1 - 2.2 * give) * tall
    def about(f, seen, half):
        m = half + 1.05 * give
        best = min(1 - m, max(m, f))
        return 0.5 + (best - 0.5) * (1 - (1 - min(1, max(0, (1 - seen - 0.06) / 0.19))))
    cx, cy = about(fx, wide, hx), about(fy, tall, hy)
    a, b = im.size
    return im.crop((int((cx - hx) * a), int((cy - hy) * b), int((cx + hx) * a), int((cy + hy) * b))).resize((W, H), Image.LANCZOS), (cx - hx, cy - hy, 2 * hx, 2 * hy)
def veil(im, W, H):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((x - 0.05 * W) / (0.48 * W), (y - 0.26 * H) / (0.54 * H))
    a = GROUND * np.interp(r, [0, .42, .52, .60, .68, .76, .84, .92, 1], [1, 1, .97, .87, .71, .51, .30, .11, 0])[..., None]
    return np.asarray(im, np.float32) * (1 - a) + BG * a
def sheets_left(t):
    v = View(cam_of(t), 1600, 900)
    x = [v.px(v.to(np.array([[cx - 1.45, 2.35, z]])))[0] / [1600, 900] for cx in (8.6, 11.92, 15.24) for z in (3.81, 6.73)]
    return min(q[0] for q in x)
if __name__ == "__main__":
    dr, size, a, b = ARG[0], ARG[1], float(ARG[2]), float(ARG[3])
    W, H = (int(x) for x in size.split("x"))
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    L, end = lines(d, W, H)
    print(f"{W} x {H}: title {L[0][4]:.0f} px in {sum(1 for q in L if q[4] == L[0][4])} lines, text {L[-1][4]:.1f} px; ends at x {max(q[0] + q[5] for q in L):.0f}, y {end:.0f}")
    worst = (99, 0, "")
    near = (9e9, 0)
    for p in sorted(glob.glob(os.path.join(dr, "*.jpg"))):
        n = os.path.basename(p)[:-4]
        if not n.isdigit() or not a <= int(n) / 1000 <= b: continue
        t = int(n) / 1000
        im, (x0, y0, w, h) = crop(Image.open(p).convert("RGB"), W, H)
        A = veil(im, W, H)
        r = []
        for x, y, s, f, px, wd, ls in L:
            q = lum(A[int(y):int(y + 1.05 * px), int(x):int(x + wd)])
            dark = np.percentile(q, 3)
            r.append(((dark + 0.05) / (lum(INK) + 0.05), s))
        m = min(r)
        left = (sheets_left(t) - x0) / w * W
        gap = left - max(q[0] + q[5] for q in L)
        if m[0] < worst[0]: worst = (m[0], t, m[1])
        if gap < near[0]: near = (gap, t)
        if len(ARG) > 4 and ARG[4] == "all": print(f"  {t:7.2f}  least contrast {m[0]:5.1f} ({m[1][:28]})   nearest sheet begins {gap:5.0f} px after the words")
    print("  least contrast of all %.1f at %.2f (%s); the nearest sheet is %.0f px from the words, at %.2f" % (*worst, *near))
    if len(ARG) > 5:
        t = float(ARG[5]); im, _ = crop(Image.open(os.path.join(dr, "%06d.jpg" % round(t * 1000))).convert("RGB"), W, H)
        im = Image.fromarray(np.uint8(veil(im, W, H).clip(0, 255))); D = ImageDraw.Draw(im)
        for x, y, s, f, px, wd, ls in L:
            if ls:
                for ch in s: D.text((x, y), ch, font=f, fill=(10, 11, 16)); x += d.textlength(ch, font=f) + ls
            else: D.text((x, y), s, font=f, fill=(10, 11, 16))
        im.save(ARG[4], quality=92)
