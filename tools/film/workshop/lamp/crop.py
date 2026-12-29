"""crop.py <number> <place> x,y,w,h [zoom] : model over page, at true size (of the window's 1440)"""
import sys, glob
sys.dont_write_bytecode = True
sys.argv, args = [sys.argv[0]], sys.argv[1:]
exec(open("C:/Nerodyn/story-film/player/lamp/compare.py").read().split("for num in")[0])
n = f"{int(args[0]):05d}"; k = args[1]; x, y, w, h = map(int, args[2].split(",")); z = int(args[3]) if len(args) > 3 else 2
s = H.Scene(D + n + "-pic.png", f"C:/Nerodyn/story-film/surfaces/rests/{n}.g.jxl", int(n) / 60)
X, Y = map(float, open(D + f"{n}-{k}.at").read().split(","))
page, _ = back(*load(f"{n}-{k}")); m = s.lit(X, Y)
a = np.concatenate([np.clip(q[y:y+h, x:x+w], 0, 1) for q in (m, page)], 0 if w > h * 1.4 else 1)
Image.fromarray(np.uint8(a * 255)).resize((a.shape[1] * z, a.shape[0] * z), Image.NEAREST).save(D + "crop.png")
