p = "C:/Nerodyn/story-film/player/edit29.py"
s = open(p, encoding="utf-8").read()
s = s.replace("""('''  t = ''', '''  /** How much of the page's paper lies over the picture (0..1). */
  paper = 0;
  t = '''),""", """('''  t = 0;
''', '''  t = 0;
  /** How much of the page's paper lies over the picture (0..1). */
  paper = 0;
'''),""")
s = s.replace("""edit("components/story/film/posters.ts", [
""", """edit("components/story/film/run.ts", [
('''    tally.t = player.t;
''', '''    tally.t = player.t;
    tally.paper = player.paper;
'''),
])
edit("components/story/film/posters.ts", [
('import type { Picture, Slot } from "./picture";\\n', 'import { share } from "./creep";\\nimport type { Picture, Slot } from "./picture";\\n'),
""")
open(p, "w", encoding="utf-8").write(s)
