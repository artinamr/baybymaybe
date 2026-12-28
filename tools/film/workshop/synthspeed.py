import sys, time
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import standin as S
f = S.Film(9600, 60)
from PIL import Image
for i in (400, 5520, 9450):
    pic, dep = f.frame(i)
    Image.fromarray(pic).save(f"C:/Nerodyn/story-film/player/synth/still-{i}.png")
Image.fromarray(dep).save("C:/Nerodyn/story-film/player/synth/dep.png")
t = time.time()
for i in range(1000, 1040): f.frame(i)
print("ms a frame", (time.time() - t) / 40 * 1000)
