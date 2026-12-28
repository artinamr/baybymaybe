# THE QUIET LEAK: how the film is made

A path-traced film (Blender 5.3 Cycles) for nerodyn.com/story, pre-rendered and played back by scroll.
The owner rejected the last version as "simple mathematical things rather than actual models". The bar is
Site of the Year: every object must look designed by a studio and photographed, never "primitives with materials".

## The story in one paragraph
A business is one production line in a vast dark hall. Every tile on it is a job someone wants done (a first
name, a job, a time, printed on ivory china). We follow Sam's tile (amber edge) past a slow website, a full
inbox, three presses that type the same details three times, and off the end of a broken line. One person turns
all of it by hand. They let go. Every tile ever lost lifts, storms round them, and lies down as a new floor in
evening sunlight. The same evening runs again on a white line with no gaps, that needs no wheel.

## The two worlds
NIGHT (old): black stove-enamel lacquer, oiled cast iron, aged brass, soot-dark board-marked concrete, tungsten
lamps (2650 to 2750 K). The ivory china tiles are the only bright things. Machines are 1910s to 1930s print-shop
and station engineering: Heidelberg, Linotype, Solari boards. Few, large, calm forms with exquisite details
(fillets, bosses, ribs, hex bolts, rivets, oilers, engraved brass plates). NOT steampunk clutter.
DAY (new): the same hall opened up. Golden low evening sun (7:38pm, New Zealand summer), white porcelain, white
plaster, frosted glass, one accent: electric indigo #5B3DF0, as light inside glass. Braun, Apple, Teenage
Engineering calm. Sam's amber edge is the only warm accent.
Never: clutter, cables everywhere, wires or rings in the air, marbles, roller coasters, liquid glass, blur,
depth of field, motion blur, lens dirt, fake HDR glow, purple night light.

## Conventions
Metres, Z up. The line runs along +X. The camera looks towards +Y. Back wall at y=+15, roof at z=19.
Read `film/lib.py` (toolbox: slab, lathe, tube, extrude, sweep, box, join, Copies, Path, gear, bolts, Mat, light,
cycles...), `film/mats.py` (materials: lacquer, iron, brass, steel, leather, planks, plate, china, sam_face, amber),
`film/hall.py` (the room, the split-flap Board), `film/timeline.py` (the clock and where stations stand),
`film/prints.py` (2D prints, Pillow, Inter typeface in film/fonts).
- NO keyframes, no drivers, no baked .blend files: a set piece is a Python class that builds its geometry once in
  `__init__` and has `pose(t)`, which sets everything for the moment t (seconds of film) from t alone. Same t, same
  picture, in any order: frames are rendered on many machines.
- Moving parts are separate objects (set matrices); many copies use `lib.Copies` (arrays). Everything that never
  moves is one or a few joined static meshes. Keep it light: under ~1.5 M triangles a set piece, instanced.
- Put your objects in your own collection; have `show(on)` that hides them from render.
- Real thickness everywhere, every edge rounded (bevel 3 to 15 mm at this scale) so it catches light. Fillets
  where a casting would have them. Bolts sit on bosses or washers. Nothing floats: everything is held by something.
- Letters are Inter (film/fonts). Plain New Zealand English. No em dashes anywhere. First names only.

## Where things are (timeline.py)
Old deck top z=0.9 (y from -4.2 to 2.6, ends at x=24.5), the belt runs at y=0.75 with its top at z=2.2.
A tile is 0.72 wide x 0.50 high x 0.056 thick, stands on its long edge in a small brass shoe, print facing the
camera (-Y); its middle rides at z=2.47. Tiles are 1.10 m apart.
Phone at x=-20 (screen facing -X, towards the queue), inbox at x=-9, helm at x=0 (y=-1.6, person on its near side
with their back to us), presses at x=7.5, 13, 18.5, then a ramp that ends in mid-air at x=27.4, a heap below.
New floor at z=0.9 everywhere, new line overhead (tile middle at z=3.62), stations at the same x as the old ones.

## Running Blender on this laptop
Always through `python tools/bl.py film/<script>.py -- <args>` (it queues: two at a time, and waits for memory).
Preview at 640x360 or 960x540, 12 to 32 samples with the denoiser. The laptop has 8 cores and little free memory.
Write pictures to `C:/Nerodyn/story-film/out/<your name>/`. LOOK at every picture you make, at full size, and
judge it hard: would this pass in a studio's reel? If not, name what is wrong and fix it before going on.
Shell notes (Windows, Git Bash): write scripts to files (never `python -c` with long code), cd in each command.
