import sys
g = "C:/Nerodyn/story-film/player/harness/ground.mjs"
s = open(g, encoding="utf-8").read()
def r(a, b):
    global s
    if s.count(a) != 1: sys.exit(f"{s.count(a)} x {a[:80]}")
    s = s.replace(a, b)
r("box: [Math.min(...q.map((c) => c.x)), Math.min(...q.map((c) => c.y)), Math.max(...q.map((c) => c.right)), Math.max(...q.map((c) => c.bottom))]", "boxes: q.map((c) => [c.x, c.y, c.right, c.bottom])")
r('''          const x = Math.max(0, Math.floor(w.box[0])), y = Math.max(0, Math.floor(w.box[1]));
          const d = g.getImageData(x, y, Math.ceil(w.box[2] - x), Math.ceil(w.box[3] - y)).data;
          const all = [];
          for (let i = 0; i < d.length; i += 4) {
            const u = lum(d[i], d[i + 1], d[i + 2]);
            const k = lum(...w.c.map((v, j) => v * w.a + d[i + j] * (1 - w.a)));
            all.push((Math.max(u, k) + 0.05) / (Math.min(u, k) + 0.05));
          }
''', '''          const all = [];
          for (const [x0, y0, x1, y1] of w.boxes) {
            const x = Math.max(0, Math.floor(x0)), y = Math.max(0, Math.floor(y0));
            const d = g.getImageData(x, y, Math.ceil(x1 - x), Math.ceil(y1 - y)).data;
            for (let i = 0; i < d.length; i += 4) {
              const u = lum(d[i], d[i + 1], d[i + 2]);
              const k = lum(...w.c.map((v, j) => v * w.a + d[i + j] * (1 - w.a)));
              all.push((Math.max(u, k) + 0.05) / (Math.min(u, k) + 0.05));
            }
          }
''')
open(g, "w", encoding="utf-8", newline="").write(s)
