from PIL import Image
T = "C:/Nerodyn/wt/farm-day/film/tex/new/"
a = [Image.open(T + n) for n in ("aroha.png", "aroha-done.png")]
print([x.size for x in a], [x.mode for x in a])
b = [x.convert("RGB").resize((900, int(900 * x.size[1] / x.size[0]))) for x in a]
im = Image.new("RGB", (1820, b[0].size[1]), (90, 90, 90))
im.paste(b[0], (0, 0)); im.paste(b[1], (920, 0))
im.save("C:/Nerodyn/story-film/out/day/tx.jpg")
