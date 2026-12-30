"""The seven rests of the day scenes, plain and with the page's words, and one sheet of them.   rests.py newest-folder older-folder"""
import importlib.util, os, shutil, sys
from PIL import Image
sys.argv, av = [sys.argv[0]], sys.argv[1:]
sp = importlib.util.spec_from_file_location("words", "C:/Nerodyn/wt/farm-day/tools/words.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
O = "C:/Nerodyn/story-film/out/day/rests/"; os.makedirs(O, exist_ok=True)
T = [116.217, 118.3, 121.933, 125.617, 129.783, 148.2, 154.583]; ims = []
for t in T:
    n = "%06d.jpg" % round(t * 1000)
    for d in av:
        p = "C:/Nerodyn/story-film/farm/" + d + "/" + n
        if os.path.exists(p) and Image.open(p).size[0] == 1440: break
    else: print("missing", t); continue
    shutil.copyfile(p, O + n)
    im = W.lay(Image.open(p), t); im.save(O + n[:-4] + "-words.jpg", quality=93); ims.append(im); print("%.3f  %s  words: %s" % (t, d, "; ".join(c[4] for c in W.K.on(t)) or "none"))
w, h = 1000, 562
s = Image.new("RGB", (2 * w, h * -(-len(ims) // 2)), (240, 239, 236))
for i, im in enumerate(ims): s.paste(im.resize((w, h), Image.LANCZOS), (i % 2 * w, i // 2 * h))
s.save(O + "all-with-words.jpg", quality=92); print(s.size, O)
