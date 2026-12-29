"""compare.py <picture numbers..>: the page's lamp against the studio's model, on the page's own picture; a sheet of each: without, model, page, how far apart (eight times)."""
import glob, gzip, json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools"); sys.path.append("C:/Nerodyn/tools/pylib")
import handlamp as H, cv2, numpy as np
from PIL import Image
D = "C:/Nerodyn/story-film/player/lamp/cmp/"
def load(name):
    j = json.load(open(D + name + ".json")); a = np.frombuffer(gzip.open(D + name + ".rgba.gz").read(), np.uint8).reshape(j["h"], j["w"], 4)[..., :3].astype(np.float32) / 255
    return a, j
def back(a, j, w=1440, h=810):
    """the window's picture as the film's (1440 x 810)"""
    v = j["view"]; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    q = ((x + .5) / w - v["cx"]) / v["hx"] * .5 + .5, ((y + .5) / h - v["cy"]) / v["hy"] * .5 + .5
    return cv2.remap(a, q[0] * j["w"] - .5, q[1] * j["h"] - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), (q[0] > 0) & (q[0] < 1) & (q[1] > 0) & (q[1] < 1)
for num in sys.argv[1:]:
    n = f"{int(num):05d}"; t = int(num) / 60
    base, j = load(n + "-base"); b, ok = back(base, j)
    Image.fromarray(np.uint8(np.clip(b, 0, 1) * 255 + .5)).save(D + n + "-pic.png")
    s = H.Scene(D + n + "-pic.png", f"C:/Nerodyn/story-film/surfaces/rests/{n}.g.jxl", t)
    rows = []
    for f in sorted(glob.glob(D + n + "-?.at")):
        name = f.replace("\\", "/").split("/")[-1][:-3]
        x, y = map(float, open(f).read().split(","))
        page, q = back(*load(name)); model = s.lit(x, y)
        e = np.abs(page - model) * 255; e0 = np.abs(b - model) * 255
        print(f"{n} at {x:.2f} {y:.2f}: the light adds {e0[ok].mean():5.1f} of 255; page and model are {e[ok].mean():.2f} apart (95% {np.quantile(e[ok], .95):.1f}, 99% {np.quantile(e[ok], .99):.1f}); where the light adds over 8: page/model {float((page - b)[ok][e0[ok] > 8].sum() / (model - b)[ok][e0[ok] > 8].sum()):.3f};  what is pointed at: {s.depth(x, y):.2f} m, the page {j and json.load(open(D + name + '.json'))['lens'][2]:.2f}", flush=True)
        rows.append(np.concatenate([np.clip(k, 0, 1) for k in (model, page, np.repeat(e.mean(-1, keepdims=True), 3, -1) * 8 / 255)], 1))
    sheet = np.concatenate(rows); Image.fromarray(np.uint8(sheet * 255)).resize((2400, 2400 * sheet.shape[0] // sheet.shape[1]), Image.LANCZOS).save(D + n + "-sheet.jpg", quality=92)
