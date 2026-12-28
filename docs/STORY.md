# The story (/story/): "The quiet leak"

Story mode is its own page at `/story/`. A small business is shown as one
production line in a dark hall. Every tile on it is a job someone wants
done. We follow one tile, Sam's (a new deck, 20 square metres), past the
places where jobs fall off: a slow website, a full inbox, the same details
typed three times, and no follow-up. One person turns the whole line by
hand. Then they let go of the wheel, the hall turns over, and the same
evening runs again on a line with no gaps.

Keep the order of decisions: **the problem, the route, the words, then the
effects.** The factory came back on request (December 2026), after the
marble machine of round 22 was rejected ("the roller coaster thingy …
doesn't have spreadsheet or reply automation … too far of a metaphor and
too complicated for the target audience"). So the factory follows three
rules that the machine broke:

- **Every station is the real thing, at giant size.** The gate is a phone
  with a page that will not load. The hopper is a black in-tray marked Inbox,
  with a red badge that counts. The presses are iron rubber stamps marked
  Spreadsheet, Quote and Invoice, and what they print is a filled-in form. The assistant is a speech bubble with
  its actual reply in it. Nobody should need the metaphor explained.
- **One line, left to right, one tile to follow.** Sam's is the only one
  with an amber edge. No loops, no marbles, no branching tracks. The camera
  goes where Sam goes.
- **The new line stands where the old one stood.** The same phone, the
  bubble over the in-tray's place, a sheet for each stamp, a bend where the
  belt ended, a table and a lamp where the wheel was. The comparison makes
  itself.

The words live in `content/story.ts`. The film, the progress controls, the
part labels and the transcript all use it. `docs/BLOG-GUIDE.md` applies:
plain New Zealand English, no em dashes, facts checked and cited, no
invented clients or business results. The client asked for no fluff: each
title says what happens, in the fewest plain words. Text drawn inside the
film (`components/story/film/faces.ts`) follows the same rules: first names
only, `sam@example.com`, `yourbusiness.example`, no phone numbers.

## The route (thirteen chapters)

Chapter IDs are stable (the clock, the camera, the score and the overlay
refer to them). Timings: `components/story/timeline.ts` (chapter spans, card
windows, composed rests) and `components/story/film/script.ts` (every beat,
the clock, and where Sam's tile is).

| Chapter | P | What happens |
|---|---|---|
| open | 0–2.4 | The whole hall under its lamps, "The quiet leak" on the back wall in letters five metres high, and round the line, out into the mist, every tile it has ever dropped. Down to the tiles coming in, and to Sam's. |
| website | 2.4–5.0 | A phone the height of a house, a shutter where its button should be, a spinner. The wall counts 1s, 2s, 3s. Then 53 of a hundred tiles tip off the belt, one after another, into the ones already lying there. The shutter lifts for Sam. |
| inbox | 5.0–7.8 | Up a climb and down between the rods of the in-tray. The night passes on the wall (7:40pm, 8pm, 11pm, 2am, 4am, 8am, a moon going over) while the pile grows taller than anyone thought it would need to be: the badge stops at 128. 9:13am: Sam's comes out of the bottom. |
| admin | 7.8–10.6 | Three presses, one frame three times: Spreadsheet, Quote, Invoice. Each types name, job and email again; each blow is felt in the tiles around it. The wall counts Once, Twice, 3 times. Claws carry the tile between them and drop others. PAID comes down. |
| followup | 10.6–12.8 | The last belt climbs and stops in mid-air. Sam's tile teeters, goes over, and lands on a heap of finished, paid jobs. |
| you | 12.8–15.0 | Back along the line to one white figure turning an iron wheel twice their height. Out to the whole hall: 11:47pm, and the count of what was lost where. |
| turn | 15.0–18.0 | They let go. The wheel runs down, the lamps go out from the ends in, silence; one light stays, over them. Every tile lifts: a small round of floor is laid under their feet, and the rest go round them in one great bowl. Then the day spreads from where they stand, and the tiles lay themselves down as the new floor. When it clears the hall is white and it is 7:38pm again. |
| new-website | 18.0–19.8 | The same phone, open: a photo of a deck and one indigo button, which is the doorway. Straight through. "Sent 7:40pm". |
| new-ai | 19.8–21.8 | The bubble answers at 7:41pm with three times; Sam picks Wednesday. The hall goes dark for 3:12am with only the bubble lit: Aroha asks about council consent, it says a person will reply by 10am, and her tile goes on the shelf marked For you. |
| new-platform | 21.8–23.8 | Booking, Quote, Invoice: three boards that fill themselves in as Sam's tile passes. Accepted. Paid online. |
| new-followup | 23.8–25.8 | The line bends round and carries on. Five stars. One year on, a reminder; Sam books the oil. |
| new-you | 25.8–28.0 | Evening: a low warm sun, long cool shadows, a small table where the wheel stood. The lamp off, the wall says 6:00pm, the figure walks out, stops halfway to look up at it, and goes. The line keeps moving. |
| end | 28.0–29.6 | Up, until the pale wall is all there is, and it is the page. "Find your leaks." and the free audit. |

## An illustrative story, with one research finding

The business, its customers, timings and outcomes belong to the film. The
transcript says so and the counters are labelled as film counters. Do not
imply that a real business will keep every customer, answer every enquiry
immediately or let every owner leave at six.

One research finding is used, in the website chapter: Google's 2016 global
data put likely abandonment at 53% when a mobile page took over three
seconds. The film shows it literally (53 of 100 tiles tip off the belt, and the
wall reads 53%). It is
historical context, not a current New Zealand benchmark or a measurement of
the reader's website.

Source: Alex Shellhammer and Juliette Neel, "The need for mobile speed",
Google, 8 September 2016,
https://blog.google/products/admanager/the-need-for-mobile-speed/.
The page and its footnote for this finding were read on 12 October 2026.

The HBR record stays in `SOURCES` for compatibility; the transcript lists
only sources a chapter cites.

## What the effects mean

| Picture | Meaning |
|---|---|
| A tile with a name and a job on it | One customer's job. |
| The amber edge | Sam's: the one to follow. The only warm colour in the new half. |
| The sea of tiles | Every job this line has ever dropped. It was there before the film began. |
| A tile falling into it | A customer lost, and where. They stay there; the counter counts these. |
| The phone's shutter | A page that has not loaded: nobody gets through. |
| The tray's growing stack | The inbox overnight, the oldest at the bottom. |
| Three stamps, the same three lines | The same details typed three times. |
| A claw that drops one | A job that slips between two tools. |
| The belt that ends in the air | No follow-up after the job. |
| The heap under it | Paid customers nobody spoke to again. |
| The wheel | The owner drives all of it by hand. When they stop, it stops. |
| The wall of plates | The time, and the few numbers that matter. |
| Lamps in the dark, then daylight | After hours; then not. |
| The storm, and the floor it lays | The lost jobs are what the new business stands on: nothing is moved in from somewhere else. |
| Indigo | Work the system does (the button, the reply, the ticks, the light in the rail). |
| The shelf marked For you | What still needs a person. |
| The loop | The line has no end: a finished job is the start of the next. |

## The look

Almost no colour, so the few that are there mean something. **Old:** black
enamel, iron and brass, ivory tiles, pools of warm light from lamps hung in
mist. The only accents are Sam's amber edge and the red badge. **New:** the
same hall in daylight. Porcelain, pale metal, one line of indigo light inside
a rail; the sun comes through the roof's long windows and lies in slanted
panes. At six it is low and warm, and the shade goes cool (`uShade`).

One light casts shadows in each half, masked in the shader (`atmos.ts`
`poolMask`): the lamps' pools by night, the roof's windows by day, and at the
turn the day spreading out from the owner. A quarter-size pass walks the view
through the same mask and the same shadow map, so light stands in the air
where it really falls (`post.ts`, the shafts). Everything takes the air
between it and the lens (`airTo`), so far things are drawn in tone and
nothing falls into plain black.

The figure is white and blank, with no face or hair and no gender
(`figure.ts`). It is a real body in plain clothes, modelled from the CC0
MakeHuman base (an even mix of the library's woman and man, a plain egg for
a head, a flat chest) with a draped jumper and trousers. The print on a tile
is matt and holds back from white under a lamp, so a name can always be read
(`jobs.ts` `PRINT_LIT`).

Rejected, never revive: marbles, tracks and roller coasters; wires or halo
rings in the air; a system of light over a town; the drop of liquid glass
(rounds 22 to 26). They are in the git history.

## Rules the film keeps

- **The words come first.** They stand bottom left, title over one line, on a
  ground of the hall's own dark or pale (`story.css` `.st-cards`); a research
  finding takes the line's place, so nothing moves when it arrives. The
  compositions keep the subject clear of them, and what the wall says stays
  clear of both. Every word is checked against what is behind it through the
  whole film: `story-words.mjs`, 4.5 to 1, or 3 to 1 for large type.
- **Nothing appears, vanishes or jumps in view.** Check with
  `story-pops.mjs`.
- **A held frame still lives**: the wheel turns, the lamps dip, the tiles
  come, the camera breathes. All of it is a function of `P` and the time, so
  any moment looks the same when you come back to it.
- **The scroll drives, the loop runs.** In the two wide views of the new
  line the loop also runs on its own.

## Reading and control

**You steer, it keeps its pace** (`clock.ts`, `timeline.ts` `capAt`): the
film runs no faster than about 2.6 times its own playing pace whatever the
wheel does (the turn slower still), and the page is held no more than a
screen ahead of the film, so a hard flick runs it briskly, never past what
can be seen, and when you stop it coasts for a moment and settles on a
composed frame. A full flick-through takes about seventy seconds. Measured
with a synthetic wheel: a hard flick that used to carry 1.8 screens at 1.5
screens a second now runs at 0.5 and lands on the next rest.

The film must make sense with sound off. The full words and scene
descriptions are server-rendered in `Transcript.tsx`, in the order they
appear in the film. Reduced motion and unavailable WebGL still reach the
text.

Scrolling sets the film clock `P`, in screens. Play, the arrow keys and
chapter selection use the same positions. Move the pointer over the wall and
its plates stir, over the tiles and they lift; hover a part to read what it is in a business; "Send an
enquiry" drops a tile of your own on the line (it may not make it, the old
way). `lib/storyLength.ts` works out the length the home page quotes ("a
five-minute film") from the rests: check it after changing them.

## The parts (components/story/film)

`world.ts` runs the script: light, camera, people, what the wall says, the
grade. `line.ts` has every place on both lines (belts, beds, the loop, the
lamps). `sea.ts` is every tile already lost: 26,866 of them, laid one on
another on a map of heights, their storm at the turn, and the places they
take in the new floor. `jobs.ts` is the tiles on the line: where each is at
any `P`, Sam's, and yours. `oldline.ts` and `newline.ts` move the two lines.
`wall.ts` is the back wall (plates that turn over; the letters are printed on
them at a finer grain than the plates). `floor.ts` is the new floor and its
reflection. `atmos.ts` is the light and the air. `faces.ts` draws everything
printed; `ui.ts` its type. `figure.ts` and `people.ts` are the figure and its
poses. `camera.ts` is the shot list (Hermite keys, holds at every rest,
smoothed). `script.ts` is the beats and the clock. `mats.ts`, `model.ts`,
`build.ts`, `envs.ts`, `post.ts`, `audio.ts`, `clock.ts`, `dom.ts`,
`Film.tsx` as named.

**The models** (`public/story/line.bin`, `figure.bin`, 1.1 MB, fetched behind
the door with the film) are made by `tools/story3d`: Blender's Python module
builds the machines (`old.py`, `new.py` on `kit.py`) and the figure
(`figure.py`), bakes their shading into the corners, and `pack.py` writes the
two files that `pack.ts` reads. `make.sh <python with bpy> <mpfb2 data dir>
<work dir> "old:wheel figure"` rebuilds the parts named. The body's data is
MakeHuman's (CC0), as packed in the `anny` wheel on PyPI.

## What a frame costs, and how it is kept down

Each of these was proved against the finished picture (the same pixels, or
differences too small to see). Keep them when changing the hall:

- **A tile's flight is worked out once a frame** (`sea.ts` `step`), into a
  small texture of places and turns, and read from there by every corner of
  every tile in every pass. Not at all while the tiles lie still. (A card that
  cannot write 32-bit numbers to a texture does the sum at each corner.)
- **What is on top is drawn first**: in each patch of the sea the tiles that
  lie on others, and the nearest patch before the rest; in the storm, where
  they are many deep, a pass for depth alone settles which one is in front.
  Only patches in the shot are drawn, the near ones with their full shape.
- **The tiles on the line** are handed over each frame by `Jobs.cull`: those
  in the shot, then those in the reflection or the shadow map's box.
- **Only light that arrives is worked out.** `poolMask` skips the lamps by
  day, the windows by night, and lamps that are out; a face turned from the
  light skips both and the shadow map.
- **The dear shaders go last.** Floor and wall draw after what stands on and
  in front of them (`renderOrder` 2 to 4), so hidden parts are never shaded.
- **The scene is placed once a frame** (`matrixWorldAutoUpdate` off), not
  once for each pass.
- **The scene is drawn at the size the machine can hold** (`Film.tsx` `Fit`,
  `post.ts` `setScale`): four heavy moments are timed behind the door, once,
  and the sharpest scene that fits is kept for the film (down to 0.6 of the
  screen's pixels each way; slower still, the light in the air goes too). It
  is timed by drawing, never by the gaps between frames: a browser saving the
  battery looks just like a slow card. In the film only a machine that has
  clearly slowed gives way, and only downward.
- Nothing is drawn under the paper at the end, while reading, or once the
  page is left.

Drawing time against the version before (round 35 as first published), on a
software renderer: the new half costs about half
as much (18.36: 56% less, 26.24: 39% less); the old half costs more, for what
is in it now (2.9: 29%, 14.42: 72%), and the storm about twice. Not measured: a real graphics card, a phone.

**Never black, never blurred** (the client's verdict on the first published
version: "blurred … a lot of black cutoffs"). Both came from one thing: the
canvas itself was given a new size to keep up with a slow machine. A canvas
given a size is emptied, and if that happens after the frame is drawn the
browser shows it black; and at 0.7 of CSS pixels, stretched, everything was
soft. So:

- The canvas keeps the screen's own pixels. Only the scene's target behind it
  changes size (`setScale`), and it is brought back up along its edges (FSR 1:
  EASU, then RCAS) instead of being stretched. Never call `setDpr`.
- When the window changes size the film is drawn again in the same task
  (`Film.tsx`, the store subscription), before the browser can show the empty
  canvas.
- Nothing is out of focus: there is no depth of field, no colour fringe, no
  trail. The letters on the wall are cut at their true edge (`wall.ts`
  `letter`), shadows have an even edge (`mats.ts` `soften`, no noise), and the
  half-size passes use a four-by-four pattern that a four-by-four blur removes
  whole. There is no screen-space contact shade: it smudged white things and
  drew dark halos round cards; the models carry their own.
- Black enamel is read by what it reflects (`mats.ts` `LACQUER`, the strips in
  `envs.ts`); without it the machines are holes in the picture.
- The hall never goes dark as a whole: when the lamps go out at the turn the
  one over the owner stays on.

Traps: three shades every point light at every pixel (the light cull in
`mats.ts` skips dark ones); uploading a canvas texture with `flipY` stalls the
frame (`Board` draws upside down instead); and the canvas needs its `shadows`
prop, or R3F switches the shadow map off after the warm-up and every shadow
freezes where it was.

## Checking it

- Look-dev: `/story/?at=<P>&freeze=1&hud=0`; `q=low|high`; `?cam=x,y,z,ax,ay,az,fov`;
  `?perf=1`; `window.__story` exposes `jump`, `frames`, `state`, `bench`, `world`.
- `node tools/qa/story.mjs <base> [1|2|3]` uses the page: the door, scroll,
  rests, keys, sending an enquiry, hover labels, play, the end; no WebGL;
  reading. The three parts can run side by side.
- `node tools/qa/story-camera.mjs [step] [--phone]` (no browser) flies the
  film's camera through the built hall and fails on any surface within
  0.2 m of the lens, a tile within 0.25 m, or an eye under the floor or
  behind the wall.
- `node tools/qa/story-pops.mjs [step]` (no browser) lists anything that
  turns on or off, or jumps, in the frame. Expected: emails falling fast into
  the tray at night, the storm rising and settling, and the spare tiles going
  under the new floor at P 17.5.
- `node tools/qa/story-flow.mjs` (no browser) lists where the picture moves
  fastest or changes speed abruptly.
- `node tools/qa/story-words.mjs <base>` measures the contrast of every word on
  the page against the picture behind it, through the whole film.
- `node tools/qa/story-black.mjs <base>` plays the page and reads the canvas
  back after every frame: no frame may be empty, whatever size the scene is
  drawn at and while the window is being resized. (Screenshots, and copying the
  canvas on to another one, miss it.)
- `node tools/qa/story-dark.mjs <base> [from] [to] [step]` steps through the
  film and fails where the picture goes mostly black for a moment.
- `node tools/qa/story-gpu.mjs <base> <out dir> [WxH] [dpr]` is for a machine
  with a real graphics card: each part's time, the film in real time, stills.
- `node tools/qa/story-jolts.mjs <base> [from] [to]` plays the page frame by
  frame and lists any frame that differs far more from the last than its
  neighbours do: a cut, a flash, a layer or a word that snaps. The whole film in
  two halves is about ten minutes on a software renderer. Nothing on this page
  may change in one frame: words, badges and shades fade (a gradient cannot, so
  two are crossed), the bubble is printed part by part, a lamp dies away.
- `node tools/qa/story-stills.mjs`, `storycard.mjs` (the share card).
- Judge motion in motion (recordings), not only from stills.
